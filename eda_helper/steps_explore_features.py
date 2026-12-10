"""The features explore's `models` step makes (the rote features): those the Run file and the
defaults name, made on the Training part and replayed on the other parts from their saved
recipes, the history and group features, and the feature Proposals (`feature:<target>:...`)
the step scores on the Validation part, each with its Lineage.

A free-text Predictor is read only through its features, never its values: its characters,
words and whether it is empty or missing, always; its bag of words once a Decision accepts its
Proposal; its TF-IDF components where `columns.features.tfidf` names it; and, for a yes/no
Target, its top terms (`table:top-terms`), found on the Training part, each term past the
privacy floor.

A latitude or longitude is read only through the features of the location `columns.locations`
pairs it in, never as a number: the distance between each two locations, always; with the
Study's sites file, the nearest site and its distance once a Decision accepts its Proposal,
and the sites within `columns.features.radius_km` where it is named; the grid cell once a
Decision accepts its Proposal; and the clusters `columns.features.location_clusters` names.
Each location also gets the inputs of its two views (`table:place-hexagons`,
`table:target-by-distance`): its Training rows in hexagons of at least 10 rows, by rows and by
the Target's mean, and the Target by distance to the nearest site; and the check of
Validation's rows against Training's places (`test:places`). No row's coordinate is kept in
any Artifact.
"""

from __future__ import annotations

import itertools
import json
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import encodings, features, group_features, intervals, locations, text_features
from .artifacts import artifact_id_of, json_number_of
from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, PARTS
from .collinearity import PRUNE_VIF
from .leakage import after_outcome_findings
from .lineage import decision_in, stands
from .missing_data import fitted_fill
from .paths import RUN_FILE
from .records import ArtifactData, LineageEntry, Proposal, StepInputs, StepResult
from .refusals import Refused, refuse
from .run_file import read_run_file
from .run_plan import may_have_kept_copies, prepared_split_unit
from .steps_explore import (
    CATEGORY_TYPES, CONFIRMATION, DATE_TYPES, MEASURE_TYPES, MODELS_PROFILE, SEED, TRAINING,
    VALIDATION, YES_NO_TYPES,
    _every_predictor_in, _feature_origins, _left_out_of, _opened_columns, _rote_unit_codes,
)
from .steps_explore_model_rows import _left_out_column_of, _model_rows_from
from .steps_prepare import WAS_MISSING_SHARE
from .suite_models import (
    CLASS_TYPES, EXPLANATORY_ROWS, NUMBER_TYPES, FeatureValidation,
    compare_feature_on_validation, feature_validation_of, fill_training_rows_of, model_row,
    rows_for, target_numbers_of,
)
from .text import number_text, percent_text
from .wording import count_of, joined_as_list


FEATURE_PROPOSAL_PREFIX = "feature:"
FEATURE_TABLE = "table:made-features"
TOP_TERMS = "table:top-terms"
# Each location's views and Validation's check against Training's places, then the two tables
# its views are drawn from.
PLACES = "test:places"
PLACE_HEXAGONS = "table:place-hexagons"
TARGET_BY_DISTANCE = "table:target-by-distance"


@dataclass(frozen=True, kw_only=True)
class _RoteFeature:
    """A fitted catalog feature, with the original columns and the names models read."""

    kind: str
    sources: tuple[str, ...]
    names: tuple[str, ...]
    parameters: dict[str, object]

    def saved(self) -> dict[str, object]:
        """The stored recipe, sharing the parameter payload until it is written."""
        return {"kind": self.kind, "sources": self.sources, "names": self.names,
                "parameters": self.parameters}


def _with_source_fill(feature: _RoteFeature, value: float | None) -> _RoteFeature:
    """Keep the model's fitted source fill for application of the feature and its replay."""
    if value is None:
        return feature
    return replace(feature, parameters=feature.parameters | {"source_fill": value})


def _saved_feature_recipes(setup: dict[str, object]) -> list[_RoteFeature]:
    """Read feature recipes from a models profile, including profiles from older runs."""
    return [_RoteFeature(kind=item["kind"], sources=tuple(item["sources"]),
                         names=tuple(item["names"]), parameters=item["parameters"])
            for item in setup.get("features", [])]


@dataclass(frozen=True, kw_only=True)
class _RoteInputs:
    """Row-aligned source columns and masks shared by catalog feature fits."""

    columns: dict[str, pd.Series]
    profile: dict[str, object]
    training: np.ndarray
    eligible: np.ndarray
    units: np.ndarray | None
    bin_units: np.ndarray | pd.arrays.IntegerArray | None = None


@dataclass(frozen=True, kw_only=True)
class _RoteResult:
    features: list[_RoteFeature]
    result: StepResult


@dataclass(frozen=True, kw_only=True)
class _Location:
    """A location `columns.locations` names: its name and its latitude and longitude columns."""

    name: str
    lat: str
    lon: str


@dataclass(frozen=True, kw_only=True)
class _FeatureSources:
    predictors: list[str]
    dates: list[str]
    pairs: list[tuple[str, str]]
    groups: list[str]
    history: list[str]
    identifiers: list[str]
    free_text: list[str]
    places: list[str]
    located: list[_Location]
    outcome_date: str | None

    def columns(self, *, include_outcome: bool = True) -> list[str]:
        """Every source the models step needs to open for the catalog."""
        names = [*self.predictors, *self.dates, *self.groups, *self.history, *self.identifiers,
                 *self.free_text, *self.places]
        if include_outcome and self.outcome_date is not None:
            names.append(self.outcome_date)
        return list(dict.fromkeys(names))


_FEATURE_CATALOG = {item.name: item for item in features.FEATURE_CATALOG}
_BIN_CANDIDATE_COUNTS = (2, 3, 4, 6, 8)


def _rote_features_of(inputs: StepInputs, profile: dict[str, object],
                      sets: dict[str, list[str]], columns: dict[str, pd.Series], *,
                      chosen: list[str] | None, added: list[str],
                      fills: dict[str, str]) -> _RoteResult:
    """Fit catalog features on Training and add only defaults, requests and accepted choices."""
    config = inputs.run_file["columns"].get("features", {})
    sources = _feature_sources(inputs, profile, _every_predictor_in(sets))
    context = _rote_inputs(inputs.study_folder, profile, columns, sources.columns())
    _check_feature_sources(context, sources.pairs, sources.history)
    result = _RoteResult(features=[], result=StepResult())
    sources = _traceable_feature_sources(context, result, sources)
    blocked = _blocked_feature_dates(context, result, sources.dates, sources.outcome_date)
    dates = [date for date in sources.dates if date not in blocked]
    pairs = [pair for pair in sources.pairs if not blocked.intersection(pair)]
    calendar = None
    if config.get("holidays") is not None:
        calendar = features.read_holidays(inputs.study_folder, config["holidays"])
    _add_default_features(context, result, columns, sources.predictors, dates, pairs,
                          sources.groups, calendar)
    if profile.get("split_date") not in blocked:
        _add_history_features(inputs.study_folder, context, result, columns, sources.history)
    _feature_proposals(inputs, context, result, columns, sources.predictors, sources.groups,
                       sources.identifiers, chosen=chosen, added=added, fills=fills)
    for name in sources.free_text:
        _add_free_text_features(inputs, context, result, columns, name)
    _add_location_features(inputs, context, result, columns, sources.places, sources.located)
    _record_made_features(context, result)
    return result


def _traceable_feature_sources(context: _RoteInputs, result: _RoteResult,
                               sources: _FeatureSources) -> _FeatureSources:
    """Keep supplied legacy columns available while requiring Raw Lineage for new features."""
    origins = context.profile["raw_columns"]
    missing = {name for name in sources.columns(include_outcome=False)
               if origins.get(name) == []}
    if not missing:
        return sources
    for name in sorted(missing):
        _feature_warning(context, result, f"Catalog features that read {name} need Raw data "
                         "Lineage from its Derived set. The run keeps the supplied column "
                         "wherever it was offered.")

    def traced(names: list[str]) -> list[str]:
        return [name for name in names if name not in missing]

    return replace(sources, predictors=traced(sources.predictors), dates=traced(sources.dates),
                   pairs=[pair for pair in sources.pairs if not missing.intersection(pair)],
                   groups=traced(sources.groups), history=traced(sources.history),
                   identifiers=traced(sources.identifiers),
                   free_text=traced(sources.free_text), places=traced(sources.places),
                   located=[location for location in sources.located
                            if not missing.intersection((location.lat, location.lon))])


def _feature_sources(inputs: StepInputs, profile: dict[str, object], predictors: list[str]
                     ) -> _FeatureSources:
    """Select explicit catalog roles after applying the Target's Run-plan Decisions."""
    run = inputs.run_file
    config = run["columns"].get("features", {})
    blocked = _left_out_of(run, profile["target"])
    pairs = [tuple(pair) for pair in config.get("date_pairs", [])
             if not blocked.intersection(pair)]
    dates = _configured_feature_dates(run, profile)
    for pair in pairs:
        dates.extend(pair)
    groups = [name for name in run["columns"].get("grouping_columns", [])
              if name != profile["target"] and name not in blocked]
    requested = list(dict.fromkeys(config.get("lags", [])))
    unit = profile.get("split_unit")
    date = profile.get("split_date")
    history = [] if {unit, date}.intersection(blocked) else [
        name for name in requested if name not in blocked]
    source_types = profile.get("feature_types", profile["types"])
    identifiers = [name for name, kind in source_types.items()
                   if kind == "identifier" and name != unit and name not in blocked]
    free_text = [name for name in profile.get("text_predictors", []) if name not in blocked]
    places = [name for name in profile.get("place_predictors", []) if name not in blocked]
    located = [_Location(name=item["name"], lat=item["lat"], lon=item["lon"])
               for item in run["columns"].get("locations", [])
               if item["lat"] in places and item["lon"] in places]
    return _FeatureSources(predictors=[name for name in predictors if name not in blocked],
                           dates=[name for name in dates if name not in blocked], pairs=pairs,
                           groups=groups, history=history, identifiers=identifiers,
                           free_text=free_text, places=places, located=located,
                           outcome_date=run.get("effects", {}).get("outcome_time_column"))


def _configured_feature_dates(run_file: dict[str, object], profile: dict[str, object]
                              ) -> list[str]:
    """Read calendar dates from explicit Split and Period roles."""
    types = profile.get("feature_types", profile["types"])
    names = [profile.get("split_date"), *run_file["columns"].get("period_columns", [])]
    return [name for name in names if types.get(name) in DATE_TYPES]


def _blocked_feature_dates(context: _RoteInputs, result: _RoteResult, names: list[str],
                            outcome_date: str | None) -> set[str]:
    """Apply the existing after-outcome check to newly made calendar Predictors."""
    if outcome_date is None or outcome_date not in context.columns:
        return set()
    types = context.profile.get("feature_types", context.profile["types"])
    findings = after_outcome_findings(
        context.columns, types, target=context.profile["target"],
        predictors=list(dict.fromkeys(names)), outcome_time_column=outcome_date,
        in_training=context.training)
    blocked = {item.column for item in findings}
    for item in findings:
        _feature_warning(context, result, item.sentence)
    if outcome_date in names:
        blocked.add(outcome_date)
        _feature_warning(context, result, f"Calendar features omit {outcome_date}, which "
                         "records the outcome time.")
    return blocked


def _rote_inputs(study_folder: Path, profile: dict[str, object],
                 columns: dict[str, pd.Series], sources: list[str]) -> _RoteInputs:
    """Open catalog sources before top-level pooling, with the Split's exact Unit identity."""
    folder = study_folder / profile["dataset"]
    if "known_split_unit" not in profile:
        prepare = read_run_file(folder / RUN_FILE)
        unit, known = prepared_split_unit(prepare)
        profile = profile | {"split_unit": unit, "known_split_unit": known,
                             "kept_copies": may_have_kept_copies(prepare)}
    unit = profile["split_unit"]
    named = sources if unit is None else [*sources, unit]
    unavailable = [name for name in named
                   if name not in columns or name in profile["top_levels"]]
    raw_profile = profile | {"top_levels": {}}
    raw = columns | _opened_columns(study_folder, raw_profile, unavailable)
    derived = profile["derived_sets"]
    if unavailable or derived:
        traced = list(dict.fromkeys([*unavailable, *sources])) if derived else unavailable
        origins = _feature_origins(study_folder, folder, derived, traced)
        profile = profile | {"raw_columns": profile["raw_columns"] | origins}
    eligible = raw[PART_COLUMN].notna().to_numpy()
    if LEFT_OUT_COLUMN in raw:
        # Not &=: pandas 3 hands back a read-only array.
        eligible = eligible & ~raw[LEFT_OUT_COLUMN].isin([True]).to_numpy()
    training = eligible & (raw[PART_COLUMN] == TRAINING).to_numpy()
    units, bin_units = _rote_unit_codes(folder, profile, raw, unit, len(training))
    return _RoteInputs(columns=raw, profile=profile, training=training, eligible=eligible,
                       units=units, bin_units=bin_units)


def _check_feature_sources(context: _RoteInputs, pairs: list[tuple[str, str]],
                           lags: list[str]) -> None:
    """Check explicitly named source columns against their roles."""
    types = context.profile.get("feature_types", context.profile["types"])
    for start, end in pairs:
        for name in (start, end):
            if types.get(name) not in DATE_TYPES:
                refuse(f"Choose a date or timestamp for {name!r} in "
                       "columns.features.date_pairs.")
    for name in lags:
        if types.get(name) not in MEASURE_TYPES or name == context.profile["target"]:
            refuse(f"Choose a number Predictor for {name!r} in columns.features.lags.")


def _add_default_features(context: _RoteInputs, result: _RoteResult,
                          columns: dict[str, pd.Series], predictors: list[str],
                          dates: list[str], pairs: list[tuple[str, str]], groups: list[str],
                          calendar: tuple[str, ...] | None) -> None:
    """Add the catalog defaults and the named date features."""
    types = context.profile.get("feature_types", context.profile["types"])
    numeric = [name for name in predictors if types.get(name) in MEASURE_TYPES]
    names = list(dict.fromkeys([*dates, *numeric]))
    sources = {name: context.columns[name].to_numpy() for name in names}
    for feature in features.fit_features(sources, types, context.training,
                                         missing_share=WAS_MISSING_SHARE,
                                         date_pairs=pairs, holidays=calendar):
        _add_rote_feature(context, result, columns, _fitted_rote_feature(feature))
    for name in predictors:
        source = context.columns[name]
        if types.get(name) not in CATEGORY_TYPES:
            continue
        level_counts = _level_payload(_level_counts(source, context.training))
        _add_rote_feature(context, result, columns, _RoteFeature(
            kind="frequency encoding", sources=(name,), names=(f"{name}_frequency",),
            parameters={"training_counts": level_counts}))
        if types[name] == "ordinal":
            _add_rote_feature(context, result, columns, _RoteFeature(
                kind="ordered codes", sources=(name,), names=(f"{name}_ordered_code",),
                parameters={"order": source.cat.categories.tolist()}))
    for group in groups:
        if group not in context.columns:
            continue
        counts = _level_payload(_level_counts(
            context.columns[group], context.training, missing=False))
        _add_rote_feature(context, result, columns, _RoteFeature(
            kind="group count", sources=(group,), names=(f"{group}_count",),
            parameters={"training_counts": counts}))


def _level_counts(series: pd.Series, training: np.ndarray, *,
                  missing: bool = True) -> pd.Series:
    """The observed Training counts, in stable order and with their original level types."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        codes = series.cat.codes.to_numpy()[training]
        seen, counts = np.unique(codes, return_counts=True)
        labels = series.cat.categories.take(seen[seen >= 0])
        observed = pd.Series(counts[seen >= 0], index=labels).sort_index()
        if missing and seen.size and seen[0] == -1:
            observed.loc[None] = counts[0]
        return observed
    observed = series.iloc[np.flatnonzero(training)].value_counts(dropna=not missing)
    return observed[observed > 0].sort_index()


def _level_payload(series: pd.Series) -> dict[str, object]:
    """Separate the missing level from the parallel level and value vectors."""
    missing = series.index.isna()
    nonmissing = series[~missing]
    missing_value = None
    if missing.any():
        missing_value = json_number_of(series[missing].iloc[0])
    values = nonmissing
    if values.isna().any():
        values = values.astype(object).where(values.notna(), None)
    return {"levels": nonmissing.index.tolist(), "values": values.tolist(),
            "missing": missing_value, "has_missing": bool(missing.any())}


def _fitted_rote_feature(feature: features.FittedFeature) -> _RoteFeature:
    """Give a fitted date or number feature its model column names."""
    name = feature.columns[0]
    if feature.name == "days between dates":
        name = f"{name}_to_{feature.columns[1]}_days"
    elif feature.name == "missing indicator":
        name = f"{name}_was_missing"
    else:
        name = f"{name}_{feature.name.replace(' ', '_')}"
    names = (name,)
    if feature.name == "splines":
        names = tuple(f"{name}_{index}" for index in range(1, 6))
    parameters = json.loads(json.dumps(feature.parameters))
    return _RoteFeature(kind=feature.name, sources=feature.columns, names=names,
                        parameters=parameters)


def _add_rote_feature(context: _RoteInputs, result: _RoteResult,
                      columns: dict[str, pd.Series], feature: _RoteFeature, *,
                      proposal: Proposal | None = None,
                      decision: dict[str, object] | None = None,
                      made: dict[str, pd.Series] | None = None) -> None:
    """Add a model feature and its Lineage, preserving any existing column of that name: its
    columns `made` where the fit made them, else replayed from its recipe."""
    if any(name in columns or name in context.profile.get("feature_types", {})
           for name in feature.names):
        return
    values = _replay_rote_feature(context, feature) if made is None else made
    if not all(series.iloc[context.training].notna().any() for series in values.values()):
        _feature_warning(context, result, f"{feature.kind.capitalize()} for "
                         f"{feature.sources[0]} had no observed Training values in one of "
                         "its model columns.")
        return
    if feature.kind == "group aggregates":
        mean = values[feature.names[0]]
        group = context.columns[feature.sources[1]]
        observed = context.training & group.notna().to_numpy() & mean.notna().to_numpy()
        fitted_means = pd.DataFrame({"group": group[observed], "mean": mean[observed]})
        means = fitted_means.drop_duplicates("group").set_index("group")["mean"]
        params = feature.parameters | {"training_means": _level_payload(means.sort_index())}
        feature = replace(feature, parameters=params)
    columns.update(values)
    result.features.append(feature)
    entry = _FEATURE_CATALOG[feature.kind]
    reason = f"{feature.kind.capitalize()}. {entry.leakage_rule}"
    fitted = _fitted_values_text(feature.parameters)
    if fitted:
        reason += f" Saved fitted values {fitted}."
    for name in feature.names:
        result.result.lineage_entries.append(LineageEntry(
            column=name, step="models", reason=reason,
            raw_columns=_feature_raw_columns(context.profile, feature.sources),
            artifact_id=artifact_id_of(MODELS_PROFILE, context.profile["target"]),
            decision_id=None if proposal is None else proposal.id,
            accepted_in_bulk=bool(decision and decision["made_in_bulk"])))


def _feature_raw_columns(profile: dict[str, object], sources: tuple[str, ...]) -> list[str]:
    """The distinct Raw columns used by a catalog feature."""
    raw = []
    for source in sources:
        raw.extend(profile["raw_columns"].get(source, [source]))
    return list(dict.fromkeys(raw))


def _fitted_values_text(parameters: dict[str, object]) -> str:
    """Summarize high-cardinality fits, citing their exact saved vectors."""
    small = {}
    for name, value in parameters.items():
        if name == "mapping":
            small[name] = f"{number_text(len(value))} Target signals in the saved settings"
        elif isinstance(value, dict) and "levels" in value:
            size = len(value["levels"]) + int(value.get("has_missing", False))
            small[name] = f"{number_text(size)} levels in the saved settings"
        elif isinstance(value, (list, tuple)) and len(value) > 5:
            small[name] = f"{number_text(len(value))} values in the saved settings"
        else:
            small[name] = value
    return json.dumps(small, ensure_ascii=False) if small else ""


def _replay_rote_feature(context: _RoteInputs, feature: _RoteFeature) -> dict[str, pd.Series]:
    """Make one saved feature on these rows."""
    if feature.kind == "group aggregates":
        return _replay_group_aggregates(context, feature)
    if feature.kind == "lags and rolling windows":
        return _replay_history(context, feature)
    if feature.kind == "target encoding":
        return _replay_target_encoding(context, feature)
    if feature.kind == features.TFIDF:
        return _tfidf_columns(context, feature)
    return _pointwise_feature_columns(context.columns, feature)


def _pointwise_feature_columns(columns: dict[str, pd.Series], feature: _RoteFeature
                               ) -> dict[str, pd.Series]:
    """Use saved Training parameters to make a feature on independent new rows."""
    source = columns[feature.sources[0]]
    kind = feature.kind
    if kind in ("frequency encoding", "group count"):
        counts = feature.parameters["training_counts"]
        values = _replay_level_counts(source, counts, missing=kind == "frequency encoding")
    elif kind == "ordered codes":
        values = encodings.ordered_codes_of(source)
    elif kind == "threshold indicators":
        values = encodings.threshold_indicator_of(source, feature.parameters["threshold"])
    elif kind == "length":
        values = encodings.identifier_length_of(source)
    elif kind == "prefix":
        prefix = encodings.identifier_prefix_of(source, feature.parameters["length"])
        values = pd.Categorical(prefix)
    elif kind == "target encoding":
        return _target_mapping_columns(source, feature)
    elif kind in features.TEXT_PARTS:
        parts = text_features.basic_features_of(source.astype(object))
        values = parts[kind.replace(" ", "_")].to_numpy()
    elif kind == features.BAG_OF_WORDS:
        return _bag_of_words_columns(source, feature)
    elif kind in _LOCATION_REPLAYS:
        return _location_columns(columns, feature)
    else:
        return _replay_catalog_feature(columns, feature)
    return _single_feature_series(feature.names[0], values)


def _replay_catalog_feature(columns: dict[str, pd.Series], feature: _RoteFeature
                            ) -> dict[str, pd.Series]:
    """Replay one fitted date or numeric feature as its model columns."""
    fitted = features.FittedFeature(name=feature.kind, columns=feature.sources,
                                    parameters=feature.parameters)
    arrays = {name: columns[name].to_numpy() for name in feature.sources}
    if "source_fill" in feature.parameters:
        source = feature.sources[0]
        values = arrays[source]
        missing = np.isnan(values)
        if missing.any():
            arrays[source] = np.where(missing, feature.parameters["source_fill"], values)
    values = features.apply_feature(fitted, arrays)
    if feature.kind == "quantile bins":
        levels = [str(index) for index in range(len(feature.parameters["edges"]) - 1)]
        codes = np.where(np.isfinite(values), values, -1).astype(np.int64)
        values = pd.Categorical.from_codes(codes, levels, ordered=True)
    if feature.kind == "splines":
        return {name: pd.Series(values[:, index].copy(), name=name)
                for index, name in enumerate(feature.names)}
    return _single_feature_series(feature.names[0], values)


def _single_feature_series(name: str, values: pd.Series | pd.Categorical | np.ndarray
                           ) -> dict[str, pd.Series]:
    """A model-ready column, with numeric features represented as float arrays."""
    if not isinstance(values, pd.Categorical):
        values = np.asarray(values, dtype=float)
    return {name: pd.Series(values, name=name, copy=False)}


def _replay_level_counts(
        values: pd.Series, counts: dict[str, object] | list[dict[str, object]], *,
        missing: bool) -> np.ndarray:
    """Map saved Training counts to rows, with zero for a level Training never saw."""
    fitted, missing_count = _decode_level_payload(counts, "rows")
    if not missing:
        missing_count = np.nan
    return _level_values_from(values, fitted, fallback=0, missing=missing_count)


def _decode_level_payload(payload: dict[str, object] | list[dict[str, object]], value_key: str
                          ) -> tuple[pd.Series, float | None]:
    """Read parallel vectors or the older list of level records."""
    if isinstance(payload, list):
        table = pd.DataFrame(payload, columns=["level", value_key])
        missing = table["level"].isna()
        missing_value = None if not missing.any() else table.loc[missing, value_key].iloc[0]
        return table.loc[~missing].set_index("level")[value_key], missing_value
    levels = pd.Index(payload["levels"])
    missing_value = payload["missing"]
    if missing_value is None and payload.get("has_missing"):
        missing_value = np.nan
    return pd.Series(payload["values"], index=levels, dtype=float), missing_value


def _level_values_from(values: pd.Series, fitted: pd.Series, *,
                       fallback: float | None, missing: float | None) -> np.ndarray:
    """Read a saved numeric value per level, including values for missing and unseen levels."""
    if isinstance(values.dtype, pd.CategoricalDtype):
        codes, levels = values.cat.codes.to_numpy(), values.cat.categories
    else:
        codes, levels = pd.factorize(values)
    mapped = fitted.reindex(levels, fill_value=fallback)
    if missing is None:
        missing = fallback if fallback is not None else np.nan
    mapped = mapped.to_numpy(dtype=float)
    return np.append(mapped, missing)[codes]


def _record_made_features(context: _RoteInputs, made: _RoteResult) -> None:
    """Keep each model feature's settings and leakage rule in the Data packet."""
    if not made.features:
        return
    target = context.profile["target"]
    made.result.artifacts.append(ArtifactData(
        id=artifact_id_of(FEATURE_TABLE, target), kind="table",
        title=f"Features made for the models of {target}",
        caption="Catalog features and a summary of their settings. The models profile "
                "gives the exact fitted values. The count is the eligible Training rows.",
        n=int(context.training.sum()), data=pd.DataFrame([
            {"predictors": ", ".join(item.names), "feature": item.kind,
             "sources": ", ".join(item.sources),
             "settings": _fitted_values_text(item.parameters),
             "leakage rule": _FEATURE_CATALOG[item.kind].leakage_rule}
            for item in made.features])))


def _with_rote_features(sets: dict[str, list[str]], features_made: list[_RoteFeature]
                        ) -> dict[str, list[str]]:
    """Include common features and keep features of pruned Predictors out of pruned fits."""
    original = set(_every_predictor_in(sets))
    used = {}
    for name, predictors in sets.items():
        listed = list(predictors)
        pruned = original - set(predictors)
        for feature in features_made:
            if feature.kind != "group count" and pruned.intersection(feature.sources):
                continue
            listed.extend(feature.names)
        used[name] = listed
    return used


def _add_history_features(study_folder: Path, context: _RoteInputs, result: _RoteResult,
                          columns: dict[str, pd.Series], requested: list[str]) -> None:
    """Add only requested history, with the same forward cuts when it is replayed."""
    if not requested:
        return
    unit = context.profile.get("split_unit")
    date = context.profile.get("split_date")
    if unit not in context.columns or date not in context.columns:
        _feature_warning(context, result, "History needs a Unit key and a date named in "
                         "the Clean dataset's Split.")
        return
    folder = study_folder / context.profile["dataset"]
    saved = json.loads((folder / "profile.json").read_text(encoding="utf-8"))
    cuts = _history_cuts(context, saved, date)
    if cuts is None:
        _feature_warning(context, result, "History needs the calendar cuts from the original "
                         "Split. Export the Clean dataset again from Prepare to save the cuts.")
        return
    days = group_features.ROLLING_WINDOW_DAYS
    for value in requested:
        names = [f"{value}_lag"]
        for day in days:
            names.extend((f"{value}_rolling_{day}d", f"{value}_rolling_{day}d_count"))
        feature = _RoteFeature(
            kind="lags and rolling windows", sources=(value, unit, date), names=tuple(names),
            parameters={"days": days, "cuts": cuts})
        _add_rote_feature(context, result, columns, feature)


def _history_cuts(context: _RoteInputs, saved: dict[str, object],
                  date: str) -> list[str] | None:
    """Use recorded forward cuts, or the separate date ranges of an older forward Split."""
    cut_dates = saved.get("split_cut_dates")
    if cut_dates is not None:
        return [cut_dates[key] for key in ("validation_from", "confirmation_from")
                if key in cut_dates]
    if context.profile.get("split_method") not in ("auto", "forward_cycles"):
        return []
    column = context.columns[date]
    part = context.columns[PART_COLUMN]
    cuts = []
    latest = None
    for name in PARTS:
        observed = column[(part == name) & column.notna()]
        if observed.empty:
            continue
        first = observed.min()
        if latest is not None:
            if first <= latest:
                return None
            cuts.append(first.isoformat())
        latest = observed.max()
    return cuts


def _replay_history(context: _RoteInputs, feature: _RoteFeature) -> dict[str, pd.Series]:
    """Replay a saved history calculation on the row-aligned Clean dataset."""
    value, unit, date = feature.sources
    frame = pd.DataFrame({name: context.columns[name] for name in feature.sources}, copy=False)
    cuts = [pd.Timestamp(day) for day in feature.parameters["cuts"]]
    observed = group_features.lagged_features(frame, unit=unit, date=date, values=[value],
                                              eligible_rows=context.eligible, cuts=cuts)
    return {name: observed[name] for name in feature.names}


def _replay_group_aggregates(context: _RoteInputs, feature: _RoteFeature
                             ) -> dict[str, pd.Series]:
    """Replay numeric summaries against this Clean dataset's observed Training values."""
    value, group = feature.sources
    frame = pd.DataFrame({name: context.columns[name] for name in feature.sources}, copy=False)
    fills = {}
    if "source_fill" in feature.parameters:
        fills[value] = feature.parameters["source_fill"]
    observed = group_features.group_aggregates(
        frame, group=group, values=[value], training_rows=context.training,
        include_proposed=True, application_fills=fills)
    return {name: observed[name] for name in feature.names}


def _feature_warning(context: _RoteInputs, result: _RoteResult, sentence: str) -> None:
    """Keep a catalog warning available in the models section of the Report."""
    result.result.artifacts.append(ArtifactData(
        id=artifact_id_of("test:feature-warning", context.profile["target"],
                          str(len(result.result.artifacts))), kind="test result",
        title="A catalog feature was left out", caption=sentence,
        n=int(context.training.sum()), data={"warning": sentence}))


def _feature_proposals(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                       columns: dict[str, pd.Series], predictors: list[str], groups: list[str],
                       identifiers: list[str], *, chosen: list[str] | None,
                       added: list[str], fills: dict[str, str]) -> None:
    """Make the feature checks' Proposals, with a Training or Validation Artifact each."""
    types = context.profile.get("feature_types", context.profile["types"])
    model = _explanatory_model_of(context.profile["target_type"], chosen, added)
    level = intervals.confidence_of(inputs.run_file)
    source_fills = _numeric_feature_fills(columns, context.profile, predictors, fills)
    comparison = _feature_comparison_of(inputs, context, result, columns, predictors, model,
                                        level, fills)
    for name in predictors:
        kind = types.get(name)
        if kind in MEASURE_TYPES:
            for feature, evidence, table, n in _number_feature_options(
                    context, name, comparison, source_fills.get(name)):
                _propose_feature(inputs, context, result, columns, feature, evidence, table, n)
            for group in groups:
                if group in context.columns:
                    _propose_group_features(inputs, context, result, columns, name, group,
                                            source_fills.get(name))
        if kind in CATEGORY_TYPES:
            _propose_category_features(inputs, context, result, columns, name, kind)
    for name in identifiers:
        _propose_identifier_features(inputs, context, result, columns, name)


def _numeric_feature_fills(columns: dict[str, pd.Series], profile: dict[str, object],
                          predictors: list[str], fills: dict[str, str]) -> dict[str, float]:
    """Fit each numeric source fill on the same Training rows the model uses for fills."""
    types = profile.get("feature_types", profile["types"])
    names = [name for name in predictors if name in fills and types.get(name) in MEASURE_TYPES]
    if not names:
        return {}
    training = fill_training_rows_of(columns, profile["target"], unit_key=profile["unit_key"],
                                     left_out=_left_out_column_of(columns))
    return {name: float(fitted_fill(columns[name], fills[name], training).value)
            for name in names}


def _explanatory_model_of(target_type: str, chosen: list[str] | None,
                          added: list[str]) -> str | None:
    """The Target's explanatory model when a linear model enters its plain fit."""
    names = [row.name for row in rows_for(target_type, added)] if chosen is None else [
        *chosen, *added]
    if not any(model_row(name).family in ("linear", "generalized linear") for name in names):
        return None
    return EXPLANATORY_ROWS[target_type]


def _number_feature_options(context: _RoteInputs, name: str,
                            comparison: _FeatureComparison | None, fill_value: float | None
                            ) -> Iterator[tuple[_RoteFeature, str, pd.DataFrame, int]]:
    """Screen a numerical Predictor once and compare its viable shapes on Validation."""
    source = context.columns[name].to_numpy()
    seen = context.training & np.isfinite(source)
    options = list(features.proposed_number_features(source, context.training,
                                                    linear_model=comparison is not None))
    if "clipping" in options:
        feature = _fitted_number_rote(context, name, "clipping", fill_value=fill_value)
        bounds = feature.parameters["bounds"]
        yield (feature, "More than 1% of the observed Training values are beyond the outlier "
               "fences. Add a copy clipped at the 1st and 99th Training percentiles.",
               pd.DataFrame({"lower": [bounds[0]], "upper": [bounds[1]]}), int(seen.sum()))
    if comparison is not None and "quantile bins" in options:
        yield from _validation_feature_options(context, name, comparison, fill_value)


def _fitted_number_rote(context: _RoteInputs, name: str, kind: str, *,
                        bin_count: int | None = None,
                        fill_value: float | None = None) -> _RoteFeature | None:
    """Fit a Training-only numeric candidate using the catalog's feasibility checks."""
    source = context.columns[name].to_numpy()
    types = context.profile.get("feature_types", context.profile["types"])
    if bin_count is not None and context.bin_units is None:
        return None
    fitted = features.fit_features(
        {name: source}, types, context.training, missing_share=WAS_MISSING_SHARE,
        selected={name: [kind]}, quantile_bins=bin_count, units=context.bin_units,
        minimum_bin_units=context.profile.get("minimum_bin_units", 1))
    for item in fitted:
        if item.name == kind:
            return _with_source_fill(_fitted_rote_feature(item), fill_value)
    return None


@dataclass(frozen=True, kw_only=True)
class _FeatureScore:
    """A candidate's Validation evidence alongside the unbinned fit."""

    feature: _RoteFeature
    count: int
    plain: tuple[float, ...]
    changed: tuple[float, ...]
    interval: tuple[float, float]
    improvement: tuple[float, float]


@dataclass(frozen=True, kw_only=True)
class _FeatureComparison:
    """The same base model design for each optional numeric addition."""

    plain: FeatureValidation
    columns: dict[str, pd.Series]
    predictors: list[str]
    fills: dict[str, str]
    settings: dict[str, object]
    generated: frozenset[str]
    level: float


def _feature_comparison_of(
        inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
        columns: dict[str, pd.Series], predictors: list[str], model: str | None,
        level: float, fills: dict[str, str]) -> _FeatureComparison | None:
    """Fit the unbinned explanatory model with the offered, default and named terms."""
    types = context.profile.get("feature_types", context.profile["types"])
    if model is None or context.units is None or not any(
            types.get(name) in MEASURE_TYPES for name in predictors):
        return None
    sets = _with_rote_features({"full": predictors}, result.features)
    names = set()
    for item in result.features:
        names.update(item.names)
    generated = frozenset(names)
    settings = inputs.run_file["suite"]["settings"]
    # The choice scores only Validation. Its design marks Confirmation as unavailable.
    held = columns[PART_COLUMN].eq(CONFIRMATION)
    if LEFT_OUT_COLUMN in columns:
        held |= columns[LEFT_OUT_COLUMN].isin([True])
    base = columns | {LEFT_OUT_COLUMN: held}
    try:
        rows = _model_rows_from(base, context.profile, sets, level, settings, fills,
                                seed=SEED, generated=generated)
        plain = feature_validation_of(rows, model, context.units)
    except (Refused, ValueError):
        return None
    if plain is None:
        return None
    return _FeatureComparison(plain=plain, columns=base, predictors=sets["full"], fills=fills,
                              settings=settings, generated=generated, level=level)


def _validation_feature_options(context: _RoteInputs, name: str, comparison: _FeatureComparison,
                                fill_value: float | None
                                ) -> Iterator[tuple[_RoteFeature, str, pd.DataFrame, int]]:
    """Find a supported bin count and a spline that improve on the unbinned design."""
    target = context.profile["target"]
    model = comparison.plain.model.name
    validation_n = len(comparison.plain.positions)
    scored = []
    for count in _BIN_CANDIDATE_COUNTS:
        candidate = _fitted_number_rote(context, name, "quantile bins", bin_count=count,
                                        fill_value=fill_value)
        score = _score_numeric_feature(context, comparison, candidate, count)
        if score is not None:
            scored.append(score)
    best = _fewest_bins(scored)
    if best is not None:
        table = _feature_scores_table(model, target, scored)
        floor = context.profile.get("minimum_bin_units", 1)
        support = count_of(floor, "Training Unit")
        score_rule = _feature_score_rule(context.profile["target_type"])
        yield (best.feature, f"Adding {best.count} bins beside the original Predictor "
               "improved on the unbinned fit when both were scored on the same Validation "
               "rows. "
               f"{score_rule} The fewest bins win among improvements whose score interval "
               "overlaps the best score's interval. The intervals resample whole Validation "
               f"Units. Each bin has at least {support}.",
               table, validation_n)
    splines = _fitted_number_rote(context, name, "splines", fill_value=fill_value)
    score = _score_numeric_feature(context, comparison, splines, 0)
    if score is None:
        return
    gain = score.plain[0] - score.changed[0]
    options = features.proposed_number_features(
        context.columns[name].to_numpy(), context.training, linearity_gain=gain,
        linearity_interval=score.improvement)
    if "splines" in options:
        yield (score.feature, "Adding a four-knot spline beside the straight term improved "
               "the score on the same Validation rows. "
               f"{_feature_score_rule(context.profile['target_type'])} "
               "Its paired improvement interval from resampling whole Units is above zero.",
               _feature_scores_table(model, target, [score]), validation_n)


def _feature_score_rule(target_type: str) -> str:
    """Explain how to read the smaller-is-better scores in the comparison table."""
    if target_type in NUMBER_TYPES:
        return ("The table compares median absolute error, then 90th-percentile absolute "
                "error. Lower is better. Differences at rounding precision count as ties.")
    if target_type == "boolean":
        return ("The table compares negative AUC, then absolute calibration error. "
                "Lower is better for both table values.")
    return "The table compares log loss. Lower is better."


def _score_numeric_feature(context: _RoteInputs, design: _FeatureComparison,
                           candidate: _RoteFeature | None, count: int
                           ) -> _FeatureScore | None:
    """Compare one feature and release its design before the next candidate is made."""
    if candidate is None:
        return None
    values = _replay_rote_feature(context, candidate)
    try:
        unpooled = frozenset(values) if candidate.kind == "quantile bins" else frozenset()
        sets = {"full": [*design.predictors, *values]}
        rows = _model_rows_from(design.columns | values, context.profile, sets,
                                design.level, design.settings, design.fills, seed=SEED,
                                generated=design.generated.union(values), unpooled=unpooled)
        comparison = compare_feature_on_validation(design.plain, rows)
    except (Refused, ValueError):
        return None
    if comparison is None:
        return None
    plain, changed, interval, improvement = comparison
    return _FeatureScore(feature=candidate, count=count, plain=tuple(plain),
                         changed=tuple(changed), interval=interval, improvement=improvement)


def _fewest_bins(scores: list[_FeatureScore]) -> _FeatureScore | None:
    """Keep the fewest improved bins whose leading score interval overlaps the best."""
    improved = [item for item in scores if item.changed < item.plain]
    if not improved:
        return None
    best = min(improved, key=lambda item: item.changed)
    low, high = best.interval
    tied = [item for item in improved if item.interval[0] <= high and item.interval[1] >= low]
    return min([best, *tied], key=lambda item: item.count)


def _feature_scores_table(model: str, target: str, scores: list[_FeatureScore]) -> pd.DataFrame:
    """Keep each candidate's ranking and paired tie evidence with the Proposal."""
    return pd.DataFrame([
        {"model": model, "target": target, "feature": item.feature.kind, "bins": item.count,
         "unbinned score": item.plain[0], "unbinned tie breaker": item.plain[1],
         "candidate score": item.changed[0], "candidate tie breaker": item.changed[1],
         "candidate low": item.interval[0], "candidate high": item.interval[1],
         "improvement low": item.improvement[0], "improvement high": item.improvement[1],
         "settings": json.dumps(item.feature.parameters)}
        for item in scores])


def _propose_group_features(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                            columns: dict[str, pd.Series], name: str, group: str,
                            fill_value: float | None) -> None:
    """Propose the Training mean, deviation and percentile rank for a named group."""
    observed = context.training & context.columns[group].notna().to_numpy()
    observed &= np.isfinite(context.columns[name].to_numpy())
    if not observed.any():
        return
    stem = f"{name}_by_{group}"
    counts = _level_counts(context.columns[group], observed, missing=False)
    feature = _RoteFeature(
        kind="group aggregates", sources=(name, group),
        names=(f"{stem}_mean", f"{stem}_deviation", f"{stem}_rank"),
        parameters={"training_reference": TRAINING, "training_counts": _level_payload(counts)})
    support = pd.DataFrame({"Training groups": [len(counts)],
                            "fewest observed rows": [int(counts.min())],
                            "most observed rows": [int(counts.max())]})
    _propose_feature(inputs, context, result, columns, _with_source_fill(feature, fill_value),
                     f"The named Grouping column {group} has observed Training values for "
                     f"{name}. Use the group's Training mean, deviation and percentile rank.",
                     support, int(observed.sum()))


def _feature_proposal_id(target: str, kind: str, sources: tuple[str, ...]) -> str:
    """The stable Proposal id for a Target, kind and source list."""
    stem = ":".join([kind.replace(" ", "_"), *sources])
    return f"{FEATURE_PROPOSAL_PREFIX}{target}:{stem}"


def _propose_feature(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                     columns: dict[str, pd.Series], feature: _RoteFeature, evidence: str,
                     table: pd.DataFrame, n: int) -> None:
    """Record a feature Proposal and honor its current Decision."""
    target = context.profile["target"]
    key = feature.kind.replace(" ", "_")
    stem = ":".join([key, *feature.sources])
    proposal_id = _feature_proposal_id(target, feature.kind, feature.sources)
    artifact_id = artifact_id_of("table:feature-check", target, stem)
    settings = {name: value for name, value in feature.parameters.items()
                if name not in ("mapping", "training_counts", "source_fill")}
    proposal = Proposal(id=proposal_id, step="models", columns=list(feature.sources),
                        change={"feature": feature.kind, **settings},
                        evidence=evidence, artifact_ids=[artifact_id])
    result.result.artifacts.append(ArtifactData(
        id=artifact_id, kind="table",
        title=f"{feature.kind.capitalize()} for {feature.sources[0]}",
        caption=evidence, n=n, data=table))
    result.result.proposals.append(proposal)
    decision = inputs.run_file.get("decisions", {}).get(proposal_id)
    if decision is None or decision["stale"]:
        return
    if decision["answer"] == "reject":
        result.result.lineage_entries.append(LineageEntry(
            column=feature.sources[0], step="models",
            reason=f"The Decision declined {feature.kind} for this Predictor.",
            raw_columns=_feature_raw_columns(context.profile, feature.sources),
            artifact_id=artifact_id, decision_id=proposal_id, left_as_it_was=True))
        return
    if decision["answer"] == "change":
        feature = _changed_rote_feature(context, result, feature, decision.get("new_value"))
        if feature is None:
            return
    _add_rote_feature(context, result, columns, feature, proposal=proposal, decision=decision)


def _changed_rote_feature(context: _RoteInputs, result: _RoteResult, feature: _RoteFeature,
                          changed: object) -> _RoteFeature | None:
    """Allow changes to a prefix length or threshold while preserving the checked fit."""
    if isinstance(changed, dict):
        if feature.kind == "prefix" and set(changed) == {"length"}:
            length = changed["length"]
            if type(length) is int and length > 0:
                return replace(feature, parameters={"length": length})
        if feature.kind == "threshold indicators" and set(changed) == {"threshold"}:
            levels = context.columns[feature.sources[0]].cat.categories
            if changed["threshold"] in levels:
                return replace(feature, parameters=changed)
    _feature_warning(context, result, f"The change to {feature.kind} did not match the "
                     "settings this feature accepts. Accept the checked settings or reject "
                     "the Proposal.")
    return None


def _propose_category_features(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                               columns: dict[str, pd.Series], name: str, kind: str) -> None:
    """Check ordered thresholds and the number of Training levels for target encoding."""
    source = context.columns[name]
    observed = _level_counts(source, context.training, missing=False)
    n = int(observed.sum())
    if kind == "ordinal" and len(observed) >= 2:
        ordered = source.cat.categories[source.cat.categories.isin(observed.index)]
        threshold = ordered[len(ordered) // 2]
        feature = _RoteFeature(
            kind="threshold indicators", sources=(name,), names=(f"{name}_at_or_above",),
            parameters={"threshold": threshold})
        _propose_feature(inputs, context, result, columns, feature,
                         f"The Training values include levels on each side of {threshold!r} "
                         "in the decided order. Make an indicator at or above that level.",
                         observed.rename("rows").rename_axis("level").reset_index(), n)
    if not encodings.uses_target_encoding(len(observed), model="", search=False):
        return
    if context.units is None:
        _feature_warning(context, result, f"Target encoding for {name} needs the exact Split "
                         "Units. Export this Clean dataset again in Prepare to save them.")
        return
    _propose_target_encoding(inputs, context, result, columns, name, len(observed))


def _propose_target_encoding(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                             columns: dict[str, pd.Series], name: str, levels: int) -> None:
    """Keep the Training mapping and the support and fallback checks for each Target signal."""
    target = context.profile["target"]
    kind = context.profile["target_type"]
    numbers, classes = target_numbers_of(context.columns[target], kind)
    eligible = context.training & np.isfinite(numbers)
    if not eligible.any():
        return
    rows = []
    names = []
    mappings = []
    proposal_id = _feature_proposal_id(target, "target encoding", (name,))
    decision = decision_in(inputs.run_file.get("decisions", {}), proposal_id)
    save_mapping = stands(decision, ("accept",))
    signals = list(enumerate(classes)) if kind in CLASS_TYPES else [(None, target)]
    for code, label in signals:
        signal = _target_signal(numbers, code)
        mapping, evidence = _target_encoding_fit(
            context, name, signal, eligible, save_mapping=save_mapping)
        mappings.append({"class_code": code, "class": label, **mapping})
        term = f"{name}_target_mean"
        names.append(term if code is None else f"{term}_{code + 1}")
        rows += [{"target signal": label, **row} for row in evidence]
    feature = _RoteFeature(
        kind="target encoding", sources=(name,), names=tuple(names),
        parameters={"training_levels": levels, "mapping": mappings})
    _propose_feature(inputs, context, result, columns, feature,
                     f"{name} has {number_text(levels)} levels in Training. "
                     "For each eligible Training row, support counts other Training Units "
                     "at that row's level. The table shows the minimum and maximum across "
                     "those rows and counts the rows that use a fallback.", pd.DataFrame(rows),
                     int(eligible.sum()))


def _target_signal(numbers: np.ndarray, code: int | None) -> np.ndarray:
    """Use the numeric Target, or a separate yes/no signal for one Target class."""
    if code is None:
        return numbers
    return np.where(np.isfinite(numbers), numbers == code, np.nan)


def _target_encoding_fit(context: _RoteInputs, name: str, signal: np.ndarray,
                         eligible: np.ndarray, *, save_mapping: bool
                         ) -> tuple[dict[str, object], list[dict[str, object]]]:
    """Fit the persisted mapping with fresh Units and count support on real rows only."""
    source = context.columns[name]
    if save_mapping:
        mapping, encoding = _fit_target_mapping(source, signal, eligible, context.units)
    else:
        mapping = {}
        encoding = encodings.target_encoding_evidence_of(
            source, signal, eligible, units=context.units)
    support = encoding.support[:len(source)][eligible]
    used_fallback = encoding.used_fallback[:len(source)][eligible]
    observed = encoding.values[:len(source)][eligible]
    evidence = [{"training rows": int(eligible.sum()),
                 "minimum outside Unit support": int(support.min()),
                 "maximum outside Unit support": int(support.max()),
                 "rows using fallback": int(used_fallback.sum()),
                 "rows with no outside Target": int((~np.isfinite(observed)).sum())}]
    return mapping, evidence


def _fit_target_mapping(source: pd.Series, signal: np.ndarray, eligible: np.ndarray,
                        units: np.ndarray
                        ) -> tuple[dict[str, object], encodings._TargetEncodingEvidence]:
    """Fit a saved mapping on fresh Units while scoring the real rows once."""
    training_codes = np.unique(source.cat.codes.to_numpy()[eligible])
    # A fresh Unit exposes the full Training mapping. Its probes never supply a Target.
    unknown = len(source.cat.categories)
    probes = np.r_[training_codes, unknown]
    original_codes = source.cat.codes.to_numpy()
    categories = source.cat.categories.append(pd.Index([object()]))
    extended = pd.Series(pd.Categorical.from_codes(np.r_[original_codes, probes], categories))
    extended_units = np.r_[units, units.max() + 1 + np.arange(len(probes), dtype=np.int64)]
    encoding = encodings.target_encoding_evidence_of(
        extended, np.r_[signal, np.full(len(probes), np.nan)],
        np.r_[eligible, np.zeros(len(probes), dtype=bool)], units=extended_units)
    values = encoding.values[len(source):]
    keyed = training_codes >= 0
    fitted = pd.Series(values[:-1][keyed], index=categories.take(training_codes[keyed]))
    payload = _level_payload(fitted)
    if not keyed.all():
        payload["missing"] = json_number_of(values[0])
        payload["has_missing"] = True
    mapping = {"level_values": payload, "unseen level fallback": json_number_of(values[-1])}
    return mapping, encoding


def _replay_target_encoding(context: _RoteInputs, feature: _RoteFeature
                            ) -> dict[str, pd.Series]:
    """Recreate each row's Unit-excluded encoding on its original Clean dataset."""
    if context.units is None:
        refuse("Replaying target encoding needs the original Split Units. Export the "
               "Clean dataset again in Prepare to save them.")
    target = context.profile["target"]
    kind = context.profile["target_type"]
    numbers, _ = target_numbers_of(context.columns[target], kind)
    eligible = context.training & np.isfinite(numbers)
    source = context.columns[feature.sources[0]]
    seen_unit = np.isin(context.units, np.unique(context.units[eligible]))
    positions = np.flatnonzero(seen_unit)
    values = _target_mapping_columns(source, feature)
    for name, mapping in zip(feature.names, feature.parameters["mapping"], strict=True):
        signal = _target_signal(numbers, mapping["class_code"])
        if positions.size:
            values[name].iloc[positions] = encodings.target_encoding_of(
                source.iloc[positions], signal[positions], eligible[positions],
                units=context.units[positions])
    return values


def _target_mapping_columns(source: pd.Series, feature: _RoteFeature) -> dict[str, pd.Series]:
    """Each Target signal's saved mean by level and fallback on new Units."""
    values = {}
    for name, mapping in zip(feature.names, feature.parameters["mapping"], strict=True):
        payload = mapping["level_values"] if "level_values" in mapping else mapping["levels"]
        levels, missing = _decode_level_payload(payload, "value")
        fallback = mapping["unseen level fallback"]
        encoded = _level_values_from(source, levels, fallback=fallback, missing=missing)
        values[name] = pd.Series(encoded, name=name, copy=False)
    return values


def _propose_identifier_features(inputs: StepInputs, context: _RoteInputs,
                                 result: _RoteResult, columns: dict[str, pd.Series],
                                 name: str) -> None:
    """Offer an identifier's length and prefix where its Training values vary, leaving its
    values out."""
    values = context.columns[name].iloc[np.flatnonzero(context.training)]
    observed = values.dropna()
    if observed.empty:
        return
    lengths = encodings.identifier_length_of(observed)
    if lengths.nunique() > 1:
        length = _RoteFeature(kind="length", sources=(name,), names=(f"{name}_length",),
                              parameters={})
        table = pd.DataFrame({"shortest": [int(lengths.min())],
                              "longest": [int(lengths.max())]})
        _propose_feature(inputs, context, result, columns, length,
                         "The observed Training values vary in length. Count the characters "
                         "that will be available for each row at prediction time.",
                         table, len(observed))
    prefixes = encodings.identifier_prefix_of(observed, 1)
    distinct = prefixes.nunique()
    if 1 < distinct < observed.nunique() and distinct <= encodings.TARGET_ENCODING_LEVELS:
        prefix = _RoteFeature(kind="prefix", sources=(name,), names=(f"{name}_prefix",),
                              parameters={"length": 1})
        table = prefixes.value_counts().rename_axis("prefix").reset_index(name="rows")
        _propose_feature(inputs, context, result, columns, prefix,
                         "Several Training values share the same first character. Use the "
                         "first character that will be available at prediction time.",
                         table, len(observed))


# --- Free text, read only through its features ------------------------------------------------


def _add_free_text_features(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                            columns: dict[str, pd.Series], name: str) -> None:
    """A free-text Predictor's features: its bag of words, proposed, with each term the terms
    held by more rows don't nearly make; its characters, words and whether it is empty or
    missing, less any that never varies on Training or that its accepted terms nearly make,
    each left out with a warning; its TF-IDF components where the Run file names them; and
    its top terms for a yes/no Target."""
    config = inputs.run_file["columns"].get("features", {})
    stop_words = text_features.stop_words_of(inputs.study_folder)
    text = context.columns[name].astype(object)
    training = np.flatnonzero(context.training)
    parts = text_features.basic_features_of(text).to_numpy(np.float64)
    bag = text_features.fit_bag_of_words(
        text, _text_units(context), training, terms=config.get("terms", text_features.TERMS),
        pairs=name in config.get("word_pairs", []), stop_words=stop_words)
    # The design's columns, by index: 0 the ones, then each term, then each part.
    design = features.term_cross_products_of(bag, text, training, parts)
    term_columns = range(1, len(bag.terms) + 1)
    part_columns = range(len(bag.terms) + 1, len(design))
    distinct = features.distinct_columns_of(design, [0], term_columns)
    bag = replace(bag, terms=tuple(bag.terms[column - 1] for column in distinct[1:]))
    if bag.terms:
        _propose_bag_of_words(inputs, context, result, columns, name, bag)
    if any(feature.kind == features.BAG_OF_WORDS and feature.sources == (name,)
           for feature in result.features):
        distinct = features.distinct_columns_of(design, distinct, part_columns)
    else:
        distinct = [*distinct, *part_columns]
    constant, made_by_bag = [], []
    for index, part in enumerate(features.TEXT_PARTS):
        if len(np.unique(parts[training, index])) < 2:
            constant.append(part)
        elif part_columns[index] not in distinct:
            made_by_bag.append(part)
        else:
            _add_text_part(context, result, columns, name, part, parts[:, index])
    if constant:
        _feature_warning(context, result, "Left out, since each never varies on the Training "
                         "part and so tells a model nothing: "
                         f"{joined_as_list(_text_part_columns(name, constant))}.")
    if made_by_bag:
        _feature_warning(context, result, "Left out, since the accepted word columns of "
                         f"{name} predict each one nearly exactly (a variance inflation "
                         f"factor of {number_text(PRUNE_VIF)} or more), and a model can't tell "
                         "columns that close apart: "
                         f"{joined_as_list(_text_part_columns(name, made_by_bag))}.")
    if name in config.get("tfidf", []):
        _add_tfidf(context, result, columns, name, stop_words)
    if context.profile["target_type"] in YES_NO_TYPES:
        _add_top_terms(context, result, name, stop_words,
                       intervals.confidence_of(inputs.run_file))


def _text_part_columns(name: str, parts: list[str]) -> list[str]:
    """The column names of the free-text Predictor `name`'s `parts`."""
    return [f"{name}_{part.replace(' ', '_')}" for part in parts]


def _add_text_part(context: _RoteInputs, result: _RoteResult, columns: dict[str, pd.Series],
                   name: str, part: str, values: np.ndarray) -> None:
    """Add one of a free-text Predictor's parts, `values`, with its Lineage."""
    [column] = _text_part_columns(name, [part])
    _add_rote_feature(context, result, columns,
                      _RoteFeature(kind=part, sources=(name,), names=(column,), parameters={}),
                      made={column: pd.Series(values, name=column, copy=False)})


def _text_units(context: _RoteInputs) -> np.ndarray:
    """Each row's Split Unit, or each row a Unit of its own where the Split saved none."""
    if context.units is None:
        return np.arange(len(context.training))
    return context.units


def _propose_bag_of_words(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                          columns: dict[str, pd.Series], name: str,
                          bag: text_features.BagOfWords) -> None:
    """Propose a 0 or 1 column for each term the bag of words keeps."""
    feature = _RoteFeature(
        kind=features.BAG_OF_WORDS, sources=(name,),
        names=tuple(f"{name}_term_{term.replace(' ', '_')}" for term in bag.terms),
        parameters={"terms": list(bag.terms), "pairs": bag.pairs,
                    "stop_words": list(bag.stop_words), "sample_rows": bag.sample_rows})
    evidence = (f"{count_of(len(bag.terms), 'word')} of {name} are each held by at least "
                f"{number_text(text_features.TERM_FLOOR_ROWS)} Training rows of "
                f"{number_text(text_features.TERM_FLOOR_UNITS)} Units, read from "
                f"{count_of(bag.sample_rows, 'Training row')}, less each word that nearly "
                "always comes with words held by more rows, which a model can't tell apart "
                "from them. Make a 0 or 1 column for each. "
                "A word written after the outcome can give the Target away, so accept this "
                "only for text written before it.")
    _propose_feature(inputs, context, result, columns, feature, evidence,
                     pd.DataFrame({"term": bag.terms}), int(context.training.sum()))


def _bag_of_words_columns(source: pd.Series, feature: _RoteFeature) -> dict[str, pd.Series]:
    """Replay a saved bag of words: a 0 or 1 column for each of its terms."""
    settings = feature.parameters
    bag = text_features.BagOfWords(terms=tuple(settings["terms"]), pairs=settings["pairs"],
                                   stop_words=tuple(settings["stop_words"]),
                                   sample_rows=settings["sample_rows"])
    made = bag.transform(source.astype(object))
    return {name: pd.Series(made[term].to_numpy(dtype=float), name=name, copy=False)
            for name, term in zip(feature.names, bag.terms, strict=True)}


def _add_tfidf(context: _RoteInputs, result: _RoteResult, columns: dict[str, pd.Series],
               name: str, stop_words: tuple[str, ...]) -> None:
    """Add the TF-IDF components the Run file names, or warn where too few words pass the
    privacy floor."""
    stem = _RoteFeature(kind=features.TFIDF, sources=(name,), names=(),
                        parameters={"stop_words": list(stop_words)})
    try:
        fit = _tfidf_fit_of(context, stem)
    except Refused as problem:
        _feature_warning(context, result, str(problem))
        return
    feature = replace(stem, names=tuple(f"{name}_{component}" for component in fit.components))
    _add_rote_feature(context, result, columns, feature,
                      made=_tfidf_scores_of(context, feature, fit))


def _tfidf_fit_of(context: _RoteInputs, feature: _RoteFeature) -> text_features.TfidfFit:
    """The TF-IDF fit of the feature's text on its Training sample. The sample and the
    reduction are seeded, so fitting again replays the same components."""
    name = feature.sources[0]
    return text_features.fit_tfidf(
        context.columns[name].astype(object), _text_units(context),
        np.flatnonzero(context.training), stop_words=tuple(feature.parameters["stop_words"]))


def _tfidf_scores_of(context: _RoteInputs, feature: _RoteFeature,
                     fit: text_features.TfidfFit) -> dict[str, pd.Series]:
    """Each row's score on each TF-IDF component, as the feature's columns."""
    name = feature.sources[0]
    scores = fit.transform({name: context.columns[name].astype(object)},
                           np.arange(len(context.training)))
    return {column: pd.Series(scores[component].to_numpy(), name=column, copy=False)
            for column, component in zip(feature.names, fit.components, strict=True)}


def _tfidf_columns(context: _RoteInputs, feature: _RoteFeature) -> dict[str, pd.Series]:
    """Replay saved TF-IDF components by fitting them again on the same Training sample."""
    return _tfidf_scores_of(context, feature, _tfidf_fit_of(context, feature))


def _add_top_terms(context: _RoteInputs, result: _RoteResult, name: str,
                   stop_words: tuple[str, ...], level: float) -> None:
    """The words of a free-text Predictor that set each level of a yes/no Target apart on the
    Training part, with intervals at `level`, each past the privacy floor
    (`text_features.PRIVACY_ROWS` rows of `PRIVACY_UNITS` Units); no text value is kept."""
    target = context.profile["target"]
    table = text_features.top_terms_of(
        context.columns[name].astype(object), context.columns[target], _text_units(context),
        np.flatnonzero(context.training), np.array([], dtype=np.int64), level=level,
        stop_words=stop_words)
    if table.empty:
        return
    table = table.drop(columns="confirmation_log_odds")
    table["group"] = table["group"].astype(str)
    result.result.artifacts.append(ArtifactData(
        id=artifact_id_of(TOP_TERMS, target, name), kind="table",
        title=f"The words of {name} that set the levels of {target} apart",
        caption=(f"For each level of {target}, the words of {name} its Training rows hold more "
                 "often than the other level's: the log-odds ratio with its "
                 f"{intervals.level_text(level)} interval, at most "
                 f"{number_text(text_features.TERMS_PER_LEVEL)} a level. A word held by fewer "
                 f"than {number_text(text_features.PRIVACY_ROWS)} rows of "
                 f"{number_text(text_features.PRIVACY_UNITS)} Units is never shown."),
        n=int(context.training.sum()), data=table))


# --- Locations, read only through their features ----------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Placed:
    """A location's latitude and longitude on every row, the rows that hold both, and the
    Training rows among them."""

    lat: np.ndarray
    lon: np.ndarray
    present: np.ndarray
    training: np.ndarray

    def training_places(self) -> tuple[np.ndarray, np.ndarray]:
        """The Training rows' latitudes and longitudes."""
        return self.lat[self.training], self.lon[self.training]


def _add_location_features(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                           columns: dict[str, pd.Series], places: list[str],
                           located: list[_Location]) -> None:
    """The features of each location `located` names and its views' inputs."""
    _warn_unpaired(context, result, places, located)
    if not located:
        return
    _check_locations(context.profile["feature_types"], located)
    config = inputs.run_file["columns"].get("features", {})
    sites = locations.read_sites(inputs.study_folder)
    for first, second in itertools.combinations(located, 2):
        _add_rote_feature(context, result, columns, _RoteFeature(
            kind=features.DISTANCE_BETWEEN,
            sources=(first.lat, first.lon, second.lat, second.lon),
            names=(f"{first.name}_to_{second.name}_km",), parameters={}))
    radius = config.get("radius_km")
    if radius is not None and sites is None:
        _feature_warning(context, result, "Sites within radius needs the Study's sites file, "
                         "and the Study has none, so no location gets it.")
    clusters = config.get("location_clusters", {})
    for location in located:
        placed = _placed_rows(context, location)
        if sites is not None:
            _propose_nearest_site(inputs, context, result, columns, location, placed, sites)
            if radius is not None:
                _add_rote_feature(context, result, columns, _RoteFeature(
                    kind=features.SITES_WITHIN, sources=(location.lat, location.lon),
                    names=(f"{location.name}_sites_within_{radius}_km",),
                    parameters={"radius_km": radius, "sites": _sites_saved(sites)}))
        _propose_grid_cell(inputs, context, result, columns, location, placed)
        if location.name in clusters:
            _add_location_clusters(context, result, columns, location, placed,
                                   clusters[location.name])
        _add_place_views(context, result, location, placed, sites)


def _warn_unpaired(context: _RoteInputs, result: _RoteResult, places: list[str],
                   located: list[_Location]) -> None:
    """Warn of each latitude or longitude offered that no location pairs, which no model
    reads."""
    paired = {location.lat for location in located} | {location.lon for location in located}
    unpaired = [name for name in places if name not in paired]
    if unpaired:
        _feature_warning(context, result, f"No model reads {joined_as_list(unpaired)}: a "
                         "latitude or longitude is read only through its location's "
                         "features, and columns.locations pairs none of them. Pair each "
                         "latitude with its longitude there.")


def _check_locations(types: dict[str, str], located: list[_Location]) -> None:
    """Refuse a location that doesn't pair a latitude column with a longitude column."""
    for location in located:
        if types[location.lat] != "latitude" or types[location.lon] != "longitude":
            refuse(f"The location {location.name!r} in columns.locations pairs "
                   f"{location.lat} ({types[location.lat]}) with {location.lon} "
                   f"({types[location.lon]}). Give its lat a latitude column and its lon a "
                   "longitude column.")


def _placed_rows(context: _RoteInputs, location: _Location) -> _Placed:
    """A location's places on every row, the rows that hold both coordinates, and the
    Training rows among them."""
    lat = context.columns[location.lat].to_numpy(dtype=np.float64)
    lon = context.columns[location.lon].to_numpy(dtype=np.float64)
    present = np.isfinite(lat) & np.isfinite(lon)
    return _Placed(lat=lat, lon=lon, present=present, training=context.training & present)


def _sites_saved(sites: pd.DataFrame) -> list[list[object]]:
    """The Study's sites as a feature's settings save them: each site's name, lat and lon."""
    return sites[locations.SITE_COLUMNS].astype({"name": str}).to_numpy(dtype=object).tolist()


def _sites_of(settings: dict[str, object]) -> pd.DataFrame:
    """The sites a feature's settings saved, as `locations.read_sites` reads them."""
    return pd.DataFrame(settings["sites"], columns=locations.SITE_COLUMNS)


def _propose_nearest_site(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                          columns: dict[str, pd.Series], location: _Location, placed: _Placed,
                          sites: pd.DataFrame) -> None:
    """Propose each row's nearest site and its distance, with each site's Training rows."""
    if not placed.training.any():
        return
    nearest = locations.nearest_sites(*placed.training_places(), sites)
    table = (pd.DataFrame({"site": nearest.site, "km": nearest.distance_km})
             .groupby("site", sort=False)
             .agg(**{"Training rows": ("km", "size"), "median km": ("km", "median")})
             .reindex(sites["name"].astype(str)).dropna().reset_index())
    feature = _RoteFeature(
        kind=features.NEAREST_SITE, sources=(location.lat, location.lon),
        names=(f"{location.name}_nearest_site", f"{location.name}_nearest_site_km"),
        parameters={"sites": _sites_saved(sites)})
    _propose_feature(inputs, context, result, columns, feature,
                     f"The Study's sites file lists {count_of(len(sites), 'site')}. Give each "
                     f"row the site nearest its {location.name} and the distance to it in km, "
                     "from its own place.", table, int(placed.training.sum()))


def _propose_grid_cell(inputs: StepInputs, context: _RoteInputs, result: _RoteResult,
                       columns: dict[str, pd.Series], location: _Location,
                       placed: _Placed) -> None:
    """Propose each row's grid cell where the location's Training rows fall in two or more,
    with each cell's Training rows."""
    cells = pd.Series(locations.grid_cells(*placed.training_places())).value_counts()
    if len(cells) < 2:
        return
    feature = _RoteFeature(kind=features.GRID_CELL, sources=(location.lat, location.lon),
                           names=(f"{location.name}_grid_cell",),
                           parameters={"cell_km": locations.GRID_CELL_KM})
    _propose_feature(inputs, context, result, columns, feature,
                     f"The Training rows' {location.name} places fall in "
                     f"{count_of(len(cells), 'grid cell')} of "
                     f"{number_text(locations.GRID_CELL_KM)} km. Give each row its cell, a "
                     "category made from its own place.",
                     cells.rename_axis("grid cell").reset_index(name="Training rows"),
                     int(placed.training.sum()))


def _add_location_clusters(context: _RoteInputs, result: _RoteResult,
                           columns: dict[str, pd.Series], location: _Location, placed: _Placed,
                           count: int) -> None:
    """Add the location's clusters the Run file names, `count` of them at most, fitted on
    the Training rows' places."""
    if not placed.training.any():
        return
    fitted = locations.fit_location_clusters(*placed.training_places(), count, seed=SEED)
    _add_rote_feature(context, result, columns, _RoteFeature(
        kind=features.LOCATION_CLUSTERS, sources=(location.lat, location.lon),
        names=(f"{location.name}_cluster",), parameters={"centres": fitted.centres.tolist()}))


# Each location feature's replay: from its placed rows' coordinates, in its sources' order,
# and its saved settings, its columns' values and, for a category, its levels.
_Replayed = tuple[list[np.ndarray], list[str] | None]


def _replay_distance_between(places: list[np.ndarray], settings: dict[str, object]
                             ) -> _Replayed:
    """The distance in km between the row's two locations."""
    return [locations.haversine_km(*places)], None


def _replay_grid_cell(places: list[np.ndarray], settings: dict[str, object]) -> _Replayed:
    """The row's grid cell, a category of the cells these rows fall in."""
    cells = locations.grid_cells(*places)
    return [cells], sorted(set(cells))


def _replay_location_clusters(places: list[np.ndarray], settings: dict[str, object]
                              ) -> _Replayed:
    """The row's nearest saved cluster centre, a category of every centre."""
    clusters = locations.LocationClusters(centres=np.asarray(settings["centres"]))
    return ([clusters.assign(*places).astype(str)],
            [str(number) for number in range(len(clusters.centres))])


def _replay_nearest_site(places: list[np.ndarray], settings: dict[str, object]) -> _Replayed:
    """The row's nearest saved site, a category of every site, and its distance in km."""
    nearest = _nearest_saved_sites(places, settings, radius_km=None)
    return [nearest.site, nearest.distance_km], _sites_of(settings)["name"].tolist()


def _replay_sites_within(places: list[np.ndarray], settings: dict[str, object]) -> _Replayed:
    """How many saved sites lie within the saved radius of the row."""
    return [_nearest_saved_sites(places, settings, settings["radius_km"]).within_radius], None


def _nearest_saved_sites(places: list[np.ndarray], settings: dict[str, object],
                         radius_km: float | None) -> locations.NearestSites:
    """The rows' nearest sites among those the settings saved; none where no row is placed."""
    if len(places[0]) == 0:
        return locations.NearestSites(site=np.array([], dtype=object),
                                      distance_km=np.array([]), within_radius=np.array([]))
    return locations.nearest_sites(*places, _sites_of(settings), radius_km)


_LOCATION_REPLAYS = {
    features.DISTANCE_BETWEEN: _replay_distance_between,
    features.NEAREST_SITE: _replay_nearest_site,
    features.SITES_WITHIN: _replay_sites_within,
    features.GRID_CELL: _replay_grid_cell,
    features.LOCATION_CLUSTERS: _replay_location_clusters,
}


def _location_columns(columns: dict[str, pd.Series], feature: _RoteFeature
                      ) -> dict[str, pd.Series]:
    """Replay a saved location feature on these rows from each row's own place and the
    feature's saved settings; a row missing a coordinate gets a missing value."""
    coordinates = [columns[name].to_numpy(dtype=np.float64) for name in feature.sources]
    present = np.logical_and.reduce([np.isfinite(values) for values in coordinates])
    replay = _LOCATION_REPLAYS[feature.kind]
    values_by_column, levels = replay([values[present] for values in coordinates],
                                      feature.parameters)
    return {name: _placed_values_filled_in(name, values, present, levels)
            for name, values in zip(feature.names, values_by_column, strict=True)}


def _placed_values_filled_in(name: str, values: np.ndarray, present: np.ndarray,
                             levels: list[str] | None) -> pd.Series:
    """A replayed column on every row: the placed rows' `values`, missing on the rest."""
    if values.dtype.kind in "fiu":
        filled = np.full(len(present), np.nan)
        filled[present] = values
        return pd.Series(filled, name=name, copy=False)
    codes = np.full(len(present), -1, dtype=np.int64)
    codes[present] = pd.Index(levels).get_indexer(values)
    return pd.Series(pd.Categorical.from_codes(codes, levels), name=name)


def _add_place_views(context: _RoteInputs, result: _RoteResult, location: _Location,
                     placed: _Placed, sites: pd.DataFrame | None) -> None:
    """The inputs of the location's two views, from its Training rows: the hexagons, and,
    where the Target is a measure or a yes/no, the Target's mean in each and, where the Study
    has sites, the Target by distance to the nearest site; and Validation's check against
    Training's places. No row's coordinate is kept."""
    target = context.profile["target"]
    validation = (context.eligible & placed.present
                  & (context.columns[PART_COLUMN] == VALIDATION).to_numpy())
    numbers, classes = target_numbers_of(context.columns[target],
                                         context.profile["target_type"])
    # The Training rows' Target as numbers to average, or None for a Target of many classes.
    target_means_of = None if len(classes) > 2 else numbers[placed.training]
    placed_training_rows = int(placed.training.sum())
    cells = locations.hexagon_cells(*placed.training_places(), target_means_of)
    its_mean = "" if target_means_of is None else f" and its mean {target}"
    result.result.artifacts.append(ArtifactData(
        id=artifact_id_of(PLACE_HEXAGONS, target, location.name), kind="table",
        title=f"{location.name}'s Training rows in hexagons",
        caption=(f"The Training rows gathered in hexagons by {location.lat} and "
                 f"{location.lon}: each hexagon's centre (x, the longitude times the "
                 "cosine of the mean latitude, so a step across covers as many km as a step "
                 f"up, and y, the latitude), its rows{its_mean}. A hexagon of fewer than "
                 f"{number_text(locations.HEXAGON_FLOOR_ROWS)} rows is left out, so no one "
                 "row's place is kept."),
        n=placed_training_rows, data=cells))
    if sites is not None and target_means_of is not None and placed_training_rows > 0:
        nearest = locations.nearest_sites(*placed.training_places(), sites)
        result.result.artifacts.append(ArtifactData(
            id=artifact_id_of(TARGET_BY_DISTANCE, target, location.name), kind="table",
            title=f"Mean {target} by {location.name}'s distance to the nearest site",
            caption=(f"The Training rows' mean {target} in "
                     f"{number_text(locations.DISTANCE_BINS)} bins of their {location.name}'s "
                     "distance to the nearest site, each holding about as many rows as the "
                     "others: each bin's mean distance in km, its rows and its mean."),
            n=placed_training_rows,
            data=locations.target_by_distance(nearest.distance_km, target_means_of)))
    overlap = locations.place_overlap(*placed.training_places(), placed.lat[validation],
                                      placed.lon[validation])
    result.result.artifacts.append(ArtifactData(
        id=artifact_id_of(PLACES, target, location.name), kind="test result",
        title=f"Validation's rows near Training's {location.name} places",
        caption=(f"{location.name}'s hexagons leave out "
                 f"{count_of(placed_training_rows - int(cells['rows'].sum()), 'Training row')} "
                 f"placed in a hexagon of fewer than "
                 f"{number_text(locations.HEXAGON_FLOOR_ROWS)} rows. "
                 f"{percent_text(overlap.near_share)} of Validation's rows sit within "
                 f"{number_text(locations.NEAR_KM)} km of a Training row."),
        n=int(validation.sum()),
        data={"location": location.name, "latitude": location.lat,
              "longitude": location.lon, "near_share": overlap.near_share,
              "warning": overlap.warning}))
