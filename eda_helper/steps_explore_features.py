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
import math
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import encodings, features, group_features, intervals, locations, text_features
from .artifacts import artifact_id_of, json_number_of
from .branch import Branch
from .clean_dataset import (CONFIRMATION, LEFT_OUT_COLUMN, PART_COLUMN, PARTS, TRAINING,
                            VALIDATION, read_profile)
from .collinearity import PRUNE_VIF
from .leakage import after_outcome_findings
from .run_log.lineage import decision_in, is_open, stands
from .missing_data import fitted_fill
from .model_cards import (
    RoteFeature, RoteInputs, replay_rote_feature, target_signal, text_units, tfidf_fit_of,
    tfidf_scores_of,
)
from .paths import RUN_FILE
from .records import ArtifactData, Decision, LineageEntry, Proposal, StepInputs, StepResult
from .refusals import Refused, refuse
from .run_file import read_run_file
from .run_plan import may_have_kept_copies, prepared_split_unit
from .steps_explore import (
    CATEGORY_TYPES, DATE_TYPES, MEASURE_TYPES, MODELS_PROFILE, SEED,
    YES_NO_TYPES,
    _every_predictor_in, _feature_origins, _left_out_of, _opened_columns, _rote_unit_codes,
)
from .steps_explore_model_rows import (_left_out_column_of, _model_rows_from,
                                       _unvarying_sentence)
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
# Every bins and spline check of a Target, those that proposed nothing or couldn't run too.
FEATURE_CHECKS = "table:feature-checks"
TOP_TERMS = "table:top-terms"
# Each location's views and Validation's check against Training's places, then the two tables
# its views are drawn from.
PLACES = "test:places"
PLACE_HEXAGONS = "table:place-hexagons"
TARGET_BY_DISTANCE = "table:target-by-distance"


def _with_source_fill(feature: RoteFeature, value: float | None) -> RoteFeature:
    """Keep the model's fitted source fill for application of the feature and its replay."""
    if value is None:
        return feature
    return replace(feature, parameters=feature.parameters | {"source_fill": value})


@dataclass(frozen=True, kw_only=True)
class _RoteResult:
    features: list[RoteFeature]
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
_PROPOSED = "proposed"
_NOT_PROPOSED = "not proposed"
_NOT_RUN = "not run"
# What the checks' table says of an independent check of each shape: a pick on Validation is
# a nomination, and no step here tests it on rows the pick never saw.
_UNCHECKED = "unchecked"


def _rote_features_of(inputs: StepInputs, profile: dict[str, object], branch: Branch,
                      sets: dict[str, list[str]], columns: dict[str, pd.Series], *,
                      chosen: list[str] | None, added: list[str],
                      fills: dict[str, str]) -> _RoteResult:
    """Fit catalog features on the branch's Training rows, which `columns` mark, from the
    columns it may read, and add only defaults, requests and accepted choices."""
    config = inputs.run_file["columns"].get("features", {})
    sources = _feature_sources(inputs, profile, branch, _every_predictor_in(sets))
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


def _traceable_feature_sources(context: RoteInputs, result: _RoteResult,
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


def _feature_sources(inputs: StepInputs, profile: dict[str, object], branch: Branch,
                     predictors: list[str]) -> _FeatureSources:
    """Select explicit catalog roles after applying the Target's Run-plan Decisions, each
    from the columns `branch` may read. Every branch has the Unit key."""
    run = inputs.run_file
    config = run["columns"].get("features", {})
    blocked = _left_out_of(run, profile["target"])
    source_types = profile.get("feature_types", profile["types"])
    unit = profile.get("split_unit")
    blocked.update(name for name in source_types if name != unit and not branch.may_read(name))
    pairs = [tuple(pair) for pair in config.get("date_pairs", [])
             if not blocked.intersection(pair)]
    dates = _configured_feature_dates(run, profile)
    for pair in pairs:
        dates.extend(pair)
    groups = [name for name in run["columns"].get("grouping_columns", [])
              if name != profile["target"] and name not in blocked]
    requested = list(dict.fromkeys(config.get("lags", [])))
    date = profile.get("split_date")
    history = [] if {unit, date}.intersection(blocked) else [
        name for name in requested if name not in blocked]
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


def _blocked_feature_dates(context: RoteInputs, result: _RoteResult, names: list[str],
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
                 columns: dict[str, pd.Series], sources: list[str]) -> RoteInputs:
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
    return RoteInputs(columns=raw, profile=profile, training=training, eligible=eligible,
                      units=units, bin_units=bin_units)


def _check_feature_sources(context: RoteInputs, pairs: list[tuple[str, str]],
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


def _add_default_features(context: RoteInputs, result: _RoteResult,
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
        _add_rote_feature(context, result, columns, RoteFeature(
            kind="frequency encoding", sources=(name,), names=(f"{name}_frequency",),
            parameters={"training_counts": level_counts}))
        if types[name] == "ordinal":
            _add_rote_feature(context, result, columns, RoteFeature(
                kind="ordered codes", sources=(name,), names=(f"{name}_ordered_code",),
                parameters={"order": source.cat.categories.tolist()}))
    for group in groups:
        if group not in context.columns:
            continue
        counts = _level_payload(_level_counts(
            context.columns[group], context.training, missing=False))
        _add_rote_feature(context, result, columns, RoteFeature(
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


def _fitted_rote_feature(feature: features.FittedFeature) -> RoteFeature:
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
    return RoteFeature(kind=feature.name, sources=feature.columns, names=names,
                       parameters=parameters)


def _add_rote_feature(context: RoteInputs, result: _RoteResult,
                      columns: dict[str, pd.Series], feature: RoteFeature, *,
                      proposal: Proposal | None = None,
                      decision: Decision | None = None,
                      made: dict[str, pd.Series] | None = None) -> None:
    """Add a model feature and its Lineage, preserving any existing column of that name: its
    columns `made` where the fit made them, else replayed from its recipe."""
    if any(name in columns or name in context.profile.get("feature_types", {})
           for name in feature.names):
        return
    values = replay_rote_feature(context, feature) if made is None else made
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
            accepted_in_bulk=decision is not None and decision.made_in_bulk))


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


def _record_made_features(context: RoteInputs, made: _RoteResult) -> None:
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


def _with_rote_features(sets: dict[str, list[str]], features_made: list[RoteFeature]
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


def _add_history_features(study_folder: Path, context: RoteInputs, result: _RoteResult,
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
    saved = read_profile(folder)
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
        feature = RoteFeature(
            kind="lags and rolling windows", sources=(value, unit, date), names=tuple(names),
            parameters={"days": days, "cuts": cuts})
        _add_rote_feature(context, result, columns, feature)


def _history_cuts(context: RoteInputs, saved: dict[str, object],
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


def _feature_warning(context: RoteInputs, result: _RoteResult, sentence: str, *,
                     title: str = "A catalog feature was left out") -> None:
    """Keep a catalog warning available in the models section of the Report."""
    result.result.artifacts.append(ArtifactData(
        id=artifact_id_of("test:feature-warning", context.profile["target"],
                          str(len(result.result.artifacts))), kind="test result",
        title=title, caption=sentence,
        n=int(context.training.sum()), data={"warning": sentence}))


def _feature_proposals(inputs: StepInputs, context: RoteInputs, result: _RoteResult,
                       columns: dict[str, pd.Series], predictors: list[str], groups: list[str],
                       identifiers: list[str], *, chosen: list[str] | None,
                       added: list[str], fills: dict[str, str]) -> None:
    """Make the feature checks' Proposals, with a Training or Validation Artifact each."""
    types = context.profile.get("feature_types", context.profile["types"])
    model = _explanatory_model_of(context.profile["target_type"], chosen, added)
    level = intervals.confidence_of(inputs.run_file)
    source_fills = _numeric_feature_fills(columns, context.profile, predictors, fills)
    checks: list[dict[str, object]] = []
    comparison = _feature_comparison_of(inputs, context, result, columns, predictors, model,
                                        level, fills, checks)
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
    if checks:
        result.result.artifacts.append(_feature_checks_artifact(context, checks))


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


def _number_feature_options(context: RoteInputs, name: str,
                            comparison: _FeatureComparison | None, fill_value: float | None
                            ) -> Iterator[tuple[RoteFeature, str, pd.DataFrame, int]]:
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
    if comparison is not None and name in comparison.numbers and "quantile bins" in options:
        yield from _validation_feature_options(context, name, comparison, fill_value)


def _fitted_number_rote(context: RoteInputs, name: str, kind: str, *,
                        bin_count: int | None = None,
                        fill_value: float | None = None) -> RoteFeature | None:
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

    feature: RoteFeature
    count: int
    plain: tuple[float, ...]
    changed: tuple[float, ...]
    interval: tuple[float, float]
    gain_interval: tuple[float, float]

    @property
    def gain(self) -> float:
        """How much smaller, so better, the leading score is with the feature."""
        return self.plain[0] - self.changed[0]


@dataclass(frozen=True, kw_only=True)
class _FeatureComparison:
    """The same base model design for each optional numeric addition. `numbers` are the number
    Predictors whose shapes are checked, and `checks` takes a row for each check."""

    plain: FeatureValidation
    numbers: list[str]
    checks: list[dict[str, object]]
    columns: dict[str, pd.Series]
    predictors: list[str]
    fills: dict[str, str]
    settings: dict[str, object]
    generated: frozenset[str]
    level: float

    def family_level(self, fits: int) -> float:
        """The confidence of one gain's interval where each number Predictor has `fits` fits of
        one kind tried: the run's 1 minus level is shared among them all (Bonferroni), so
        the chance that any of them clears 0 by luck stays within it."""
        tests = fits * len(self.numbers)
        return 1 - intervals.significance_level_of(self.level) / tests


def _feature_comparison_of(
        inputs: StepInputs, context: RoteInputs, result: _RoteResult,
        columns: dict[str, pd.Series], predictors: list[str], model: str | None,
        level: float, fills: dict[str, str], checks: list[dict[str, object]]
        ) -> _FeatureComparison | None:
    """Fit the unbinned explanatory model with the offered, default and named terms.

    Where it can't be fitted and a number Predictor holds one value for each level of a
    category, that number is left out and the rest are checked. A Predictor left unchecked
    gets its rows in `checks`, and a warning says so."""
    types = context.profile.get("feature_types", context.profile["types"])
    numbers = [name for name in predictors if types.get(name) in MEASURE_TYPES]
    if model is None or not numbers:
        return None
    if context.units is None:
        _leave_unchecked(context, result, checks, dict.fromkeys(
            numbers, "Which rows share a Unit isn't known, so no gain can have an interval. "
                     "Export this Clean dataset again in Prepare to save the Units."),
            tried=len(numbers))
        return None
    names = set()
    for item in result.features:
        names.update(item.names)
    generated = frozenset(names)
    settings = inputs.run_file["suite"]["settings"]
    base = _with_confirmation_left_out(columns)

    def comparison_without(left_out: dict[str, str]) -> _FeatureComparison:
        kept = [name for name in predictors if name not in left_out]
        listed = _with_rote_features({"full": kept}, result.features)["full"]
        rows = _model_rows_from(base, context.profile, {"full": listed}, level, settings,
                                fills, seed=SEED, generated=generated)
        return _FeatureComparison(
            plain=feature_validation_of(rows, model, context.units),
            numbers=[name for name in numbers if name not in left_out], checks=checks,
            columns=base, predictors=listed, fills=fills, settings=settings,
            generated=generated, level=level)

    try:
        return comparison_without({})
    except (Refused, ValueError) as failure:
        why = str(failure)
    repeating = _numbers_repeating_a_category(context, columns, predictors, numbers, fills)
    if repeating and len(repeating) < len(numbers):
        try:
            comparison = comparison_without(repeating)
        except (Refused, ValueError):
            comparison = None
        if comparison is not None:
            _leave_unchecked(context, result, checks, {
                name: f"On the Training rows each {category} has one value of such a number, "
                      f"so the model can't tell the number and {category} apart. To check the "
                      f"number, leave {category} out of the Predictors in a trial run."
                for name, category in repeating.items()}, tried=len(comparison.numbers))
            return comparison
    _leave_unchecked(context, result, checks, dict.fromkeys(numbers, why), tried=len(numbers))
    return None


def _with_confirmation_left_out(columns: dict[str, pd.Series]) -> dict[str, pd.Series]:
    """The columns with the Confirmation rows marked as left out too: the choice of a shape
    scores only Validation."""
    held = columns[PART_COLUMN].eq(CONFIRMATION)
    if LEFT_OUT_COLUMN in columns:
        held |= columns[LEFT_OUT_COLUMN].isin([True])
    return columns | {LEFT_OUT_COLUMN: held}


def _numbers_repeating_a_category(context: RoteInputs, columns: dict[str, pd.Series],
                                  predictors: list[str], numbers: list[str],
                                  fills: dict[str, str]) -> dict[str, str]:
    """Each number Predictor that holds one value for each level of a category Predictor on
    the Training rows, as a store's size does, with that category."""
    types = context.profile.get("feature_types", context.profile["types"])
    categories = [name for name in predictors if types.get(name) in CATEGORY_TYPES]
    repeating = {}
    for number in numbers:
        for category in categories:
            pairs = pd.DataFrame({"level": columns[category].to_numpy()[context.training],
                                  "value": columns[number].to_numpy()[context.training]})
            if number not in fills:
                pairs = pairs.dropna(subset="value")
            levels = pairs["level"].nunique(dropna=False)
            if levels < len(pairs) and len(pairs.drop_duplicates()) == levels:
                repeating[number] = category
                break
    return repeating


def _leave_unchecked(context: RoteInputs, result: _RoteResult, checks: list[dict[str, object]],
                     reasons: dict[str, str], *, tried: int) -> None:
    """Record that no shape of these number Predictors was checked, each with its reason, and
    warn once for each reason."""
    names_by_reason: dict[str, list[str]] = {}
    for name, reason in reasons.items():
        names_by_reason.setdefault(reason, []).append(name)
        for kind in ("quantile bins", "splines"):
            checks.append({"predictor": name, "feature": kind, "Predictors tried": tried,
                           "outcome": _NOT_RUN, "reason": reason})
    for reason, names in names_by_reason.items():
        _feature_warning(context, result, "Whether quantile bins or a spline would help wasn't "
                         f"checked for {joined_as_list(names)}. {reason}",
                         title="Bins and splines weren't checked")


def _feature_checks_artifact(context: RoteInputs, checks: list[dict[str, object]]
                             ) -> ArtifactData:
    """Every bins and spline check of the Target in one table, whatever came of it."""
    target = context.profile["target"]
    table = pd.DataFrame(checks, columns=[
        "predictor", "feature", "bins", "rows", "Units", "unbinned score", "candidate score",
        "gain", "gain low", "gain high", "level", "Predictors tried", "outcome", "reason"])
    for name in ("bins", "rows", "Units"):
        table[name] = table[name].astype("Int64")
    table["independent check"] = _UNCHECKED
    return ArtifactData(
        id=artifact_id_of(FEATURE_CHECKS, target), kind="table",
        title=f"Every check of bins and splines for {target}",
        caption="Each row adds one shape of a number Predictor to the same model and scores "
                "both fits on the same Validation rows. "
                f"{_feature_score_rule(context.profile['target_type'])} The gain is the "
                "unbinned score less the candidate's. Its interval resamples whole Units, at "
                "the level given, which rises with the Predictors tried. A gain of 0 or less "
                "has no interval. A shape is proposed only where the whole interval is above "
                "0. Where several numbers of bins pass, those whose score's interval overlaps "
                "the best score's count as tied, and the fewest bins win the tie. The "
                "independent check is \"unchecked\" because no shape was tested again on data "
                "that the choice never saw.",
        n=int(context.training.sum()), data=table)


def _check_shape(context: RoteInputs, name: str, comparison: _FeatureComparison, kind: str,
                 count: int | None, fill_value: float | None, gain_level: float
                 ) -> _FeatureScore | None:
    """Score one shape of a number Predictor, or record why it couldn't be."""
    candidate = _fitted_number_rote(context, name, kind, bin_count=count,
                                    fill_value=fill_value)
    reason = ("Its Training values repeat too often, or come from too few Units, to make "
              "this shape.")
    if candidate is not None:
        try:
            return _score_numeric_feature(context, comparison, candidate, count or 0,
                                          gain_level)
        except (Refused, ValueError) as failure:
            reason = str(failure)
    comparison.checks.append({
        "predictor": name, "feature": kind, "bins": count, "level": gain_level,
        "Predictors tried": len(comparison.numbers), "outcome": _NOT_RUN, "reason": reason})
    return None


def _record_scored(comparison: _FeatureComparison, name: str, scores: list[_FeatureScore],
                   chosen: _FeatureScore | None, gain_level: float) -> None:
    """Record each scored shape of a number Predictor, and whether it was `chosen`."""
    units = len(np.unique(comparison.plain.units))
    for item in scores:
        low, high = item.gain_interval
        outcome, reason = _NOT_PROPOSED, "The gain's interval isn't wholly above 0."
        if item is chosen:
            outcome, reason = _PROPOSED, ""
        elif item.changed >= item.plain:
            reason = "The model scored no better with it."
        elif not math.isfinite(low):
            reason = ("The gain has no interval: some resamples of the Units hold rows of one "
                      "class only, which can't be scored.")
            if units < 2:
                reason = "The gain has no interval: one Unit can't be resampled."
        elif low > 0:
            reason = ("Its gain passed too, but of the numbers of bins tied with the best, the "
                      "fewest were chosen.")
        comparison.checks.append({
            "predictor": name, "feature": item.feature.kind, "bins": item.count or None,
            "rows": len(comparison.plain.positions),
            "Units": units,
            "unbinned score": item.plain[0], "candidate score": item.changed[0],
            "gain": item.gain, "gain low": low, "gain high": high, "level": gain_level,
            "Predictors tried": len(comparison.numbers), "outcome": outcome, "reason": reason})


def _gain_sentence(target_type: str, comparison: _FeatureComparison, score: _FeatureScore,
                   fits: int = 1) -> str:
    """A chosen shape's gain, with its interval and what the interval allows for: `fits` fits
    for each number Predictor."""
    low, high = (number_text(end) for end in score.gain_interval)
    share = percent_text(intervals.significance_level_of(comparison.level), whole_bare=True)
    moved = "The log loss fell"
    if target_type in NUMBER_TYPES:
        moved = "The mean absolute error fell"
    elif target_type == "boolean":
        moved = "The AUC rose"
    each = f", with {number_text(fits)} numbers of bins tried for each" if fits > 1 else ""
    return (f"{moved} by {number_text(score.gain)} "
            f"({intervals.level_text(comparison.family_level(fits))} interval {low} to {high}, "
            "resampling whole Units). "
            f"{count_of(len(comparison.numbers), 'Predictor')} had this check{each}, and the "
            "interval is widened so that the chance of any false find among them stays within "
            f"{share}.")


def _validation_feature_options(context: RoteInputs, name: str, comparison: _FeatureComparison,
                                fill_value: float | None
                                ) -> Iterator[tuple[RoteFeature, str, pd.DataFrame, int]]:
    """Find a supported bin count and a spline whose gain on the unbinned design has its whole
    interval above 0, at a level that counts every fit tried."""
    target = context.profile["target"]
    model = comparison.plain.model.name
    validation_n = len(comparison.plain.positions)
    target_type = context.profile["target_type"]
    score_rule = _feature_score_rule(target_type)
    gain_level = comparison.family_level(len(_BIN_CANDIDATE_COUNTS))
    scored = []
    for count in _BIN_CANDIDATE_COUNTS:
        score = _check_shape(context, name, comparison, "quantile bins", count, fill_value,
                             gain_level)
        if score is not None:
            scored.append(score)
    best = _fewest_bins(scored)
    _record_scored(comparison, name, scored, best, gain_level)
    if best is not None:
        floor = context.profile.get("minimum_bin_units", 1)
        support = count_of(floor, "Training Unit")
        gain = _gain_sentence(target_type, comparison, best, len(_BIN_CANDIDATE_COUNTS))
        yield (best.feature, f"Adding {best.count} bins beside the original Predictor "
               "improved on the unbinned fit when both were scored on the same Validation "
               f"rows. {gain} {score_rule} Of the numbers of bins whose gain has its whole "
               "interval above 0, those whose score's interval overlaps the best score's "
               "count as tied, and the fewest bins win the tie. Each bin has at least "
               f"{support}.",
               _feature_scores_table(model, target, scored), validation_n)
    gain_level = comparison.family_level(1)
    score = _check_shape(context, name, comparison, "splines", None, fill_value, gain_level)
    if score is None:
        return
    options = features.proposed_number_features(
        context.columns[name].to_numpy(), context.training, linearity_gain=score.gain,
        linearity_interval=score.gain_interval)
    chosen = score if "splines" in options else None
    _record_scored(comparison, name, [score], chosen, gain_level)
    if chosen is not None:
        yield (score.feature, "Adding a four-knot spline beside the straight term improved "
               "the score on the same Validation rows. "
               f"{_gain_sentence(target_type, comparison, score)} {score_rule}",
               _feature_scores_table(model, target, [score]), validation_n)


def _feature_score_rule(target_type: str) -> str:
    """Explain how to read the smaller-is-better scores in the comparison table."""
    if target_type in NUMBER_TYPES:
        return ("The table compares mean absolute error. Lower is better. Differences at "
                "rounding precision count as ties.")
    if target_type == "boolean":
        return ("The table shows the AUC with a minus sign, then the absolute calibration "
                "error, so lower is better for both.")
    return "The table compares log loss. Lower is better."


def _score_numeric_feature(context: RoteInputs, design: _FeatureComparison,
                           candidate: RoteFeature, count: int, gain_level: float
                           ) -> _FeatureScore:
    """Compare one feature and release its design before the next candidate is made. Refused,
    with the reason, where it can't be scored."""
    values = replay_rote_feature(context, candidate)
    unpooled = frozenset(values) if candidate.kind == "quantile bins" else frozenset()
    sets = {"full": [*design.predictors, *values]}
    rows = _model_rows_from(design.columns | values, context.profile, sets,
                            design.level, design.settings, design.fills, seed=SEED,
                            generated=design.generated.union(values), unpooled=unpooled)
    made = f"{number_text(count)} {candidate.kind}" if count else candidate.kind
    plain, changed, interval, gain_interval = compare_feature_on_validation(
        design.plain, rows, f"{made} of {joined_as_list(candidate.sources)}",
        gain_level=gain_level)
    return _FeatureScore(feature=candidate, count=count, plain=tuple(plain),
                         changed=tuple(changed), interval=interval,
                         gain_interval=gain_interval)


def _fewest_bins(scores: list[_FeatureScore]) -> _FeatureScore | None:
    """Keep the fewest bins whose gain has its whole interval above 0 and whose leading score
    interval overlaps the best's."""
    improved = [item for item in scores if item.gain_interval[0] > 0]
    if not improved:
        return None
    best = min(improved, key=lambda item: item.changed)
    low, high = best.interval
    tied = [item for item in improved if item.interval[0] <= high and item.interval[1] >= low]
    return min([best, *tied], key=lambda item: item.count)


def _feature_scores_table(model: str, target: str, scores: list[_FeatureScore]) -> pd.DataFrame:
    """Keep each candidate's ranking and paired tie evidence with the Proposal."""
    table = pd.DataFrame([
        {"model": model, "target": target, "feature": item.feature.kind, "bins": item.count,
         "unbinned score": item.plain[0], "candidate score": item.changed[0],
         "candidate low": item.interval[0], "candidate high": item.interval[1],
         "gain low": item.gain_interval[0], "gain high": item.gain_interval[1],
         "settings": json.dumps(item.feature.parameters)}
        for item in scores])
    # A yes/no Target alone has a second key, which orders fits whose scores tie.
    if all(len(item.plain) > 1 for item in scores):
        table["unbinned tie breaker"] = [item.plain[1] for item in scores]
        table["candidate tie breaker"] = [item.changed[1] for item in scores]
    return table


def _propose_group_features(inputs: StepInputs, context: RoteInputs, result: _RoteResult,
                            columns: dict[str, pd.Series], name: str, group: str,
                            fill_value: float | None) -> None:
    """Propose the Training mean, deviation and percentile rank for a named group."""
    observed = context.training & context.columns[group].notna().to_numpy()
    observed &= np.isfinite(context.columns[name].to_numpy())
    if not observed.any():
        return
    stem = f"{name}_by_{group}"
    counts = _level_counts(context.columns[group], observed, missing=False)
    feature = RoteFeature(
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


def _propose_feature(inputs: StepInputs, context: RoteInputs, result: _RoteResult,
                     columns: dict[str, pd.Series], feature: RoteFeature, evidence: str,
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
    decision = decision_in(inputs.run_file.get("decisions", {}), proposal_id)
    if is_open(decision):
        return
    if decision.answer == "reject":
        result.result.lineage_entries.append(LineageEntry(
            column=feature.sources[0], step="models",
            reason=f"The Decision declined {feature.kind} for this Predictor.",
            raw_columns=_feature_raw_columns(context.profile, feature.sources),
            artifact_id=artifact_id, decision_id=proposal_id, left_as_it_was=True))
        return
    if decision.answer == "change":
        feature = _changed_rote_feature(context, result, feature, decision.new_value)
        if feature is None:
            return
    _add_rote_feature(context, result, columns, feature, proposal=proposal, decision=decision)


def _changed_rote_feature(context: RoteInputs, result: _RoteResult, feature: RoteFeature,
                          changed: object) -> RoteFeature | None:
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


def _propose_category_features(inputs: StepInputs, context: RoteInputs, result: _RoteResult,
                               columns: dict[str, pd.Series], name: str, kind: str) -> None:
    """Check ordered thresholds and the number of Training levels for target encoding."""
    source = context.columns[name]
    observed = _level_counts(source, context.training, missing=False)
    n = int(observed.sum())
    if kind == "ordinal" and len(observed) >= 2:
        ordered = source.cat.categories[source.cat.categories.isin(observed.index)]
        threshold = ordered[len(ordered) // 2]
        feature = RoteFeature(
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


def _propose_target_encoding(inputs: StepInputs, context: RoteInputs, result: _RoteResult,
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
        signal = target_signal(numbers, code)
        mapping, evidence = _target_encoding_fit(
            context, name, signal, eligible, save_mapping=save_mapping)
        mappings.append({"class_code": code, "class": label, **mapping})
        term = f"{name}_target_mean"
        names.append(term if code is None else f"{term}_{code + 1}")
        rows += [{"target signal": label, **row} for row in evidence]
    feature = RoteFeature(
        kind="target encoding", sources=(name,), names=tuple(names),
        parameters={"training_levels": levels, "mapping": mappings})
    _propose_feature(inputs, context, result, columns, feature,
                     f"{name} has {number_text(levels)} levels in Training. "
                     "For each eligible Training row, support counts other Training Units "
                     "at that row's level. The table shows the minimum and maximum across "
                     "those rows and counts the rows that use a fallback.", pd.DataFrame(rows),
                     int(eligible.sum()))


def _target_encoding_fit(context: RoteInputs, name: str, signal: np.ndarray,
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


def _propose_identifier_features(inputs: StepInputs, context: RoteInputs,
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
        length = RoteFeature(kind="length", sources=(name,), names=(f"{name}_length",),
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
        prefix = RoteFeature(kind="prefix", sources=(name,), names=(f"{name}_prefix",),
                             parameters={"length": 1})
        table = prefixes.value_counts().rename_axis("prefix").reset_index(name="rows")
        _propose_feature(inputs, context, result, columns, prefix,
                         "Several Training values share the same first character. Use the "
                         "first character that will be available at prediction time.",
                         table, len(observed))


# --- Free text, read only through its features ------------------------------------------------


def _add_free_text_features(inputs: StepInputs, context: RoteInputs, result: _RoteResult,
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
        text, text_units(context), training, terms=config.get("terms", text_features.TERMS),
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
        _feature_warning(context, result,
                         _unvarying_sentence(_text_part_columns(name, constant)))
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


def _add_text_part(context: RoteInputs, result: _RoteResult, columns: dict[str, pd.Series],
                   name: str, part: str, values: np.ndarray) -> None:
    """Add one of a free-text Predictor's parts, `values`, with its Lineage."""
    [column] = _text_part_columns(name, [part])
    _add_rote_feature(context, result, columns,
                      RoteFeature(kind=part, sources=(name,), names=(column,), parameters={}),
                      made={column: pd.Series(values, name=column, copy=False)})


def _propose_bag_of_words(inputs: StepInputs, context: RoteInputs, result: _RoteResult,
                          columns: dict[str, pd.Series], name: str,
                          bag: text_features.BagOfWords) -> None:
    """Propose a 0 or 1 column for each term the bag of words keeps."""
    feature = RoteFeature(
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


def _add_tfidf(context: RoteInputs, result: _RoteResult, columns: dict[str, pd.Series],
               name: str, stop_words: tuple[str, ...]) -> None:
    """Add the TF-IDF components the Run file names, or warn where too few words pass the
    privacy floor."""
    stem = RoteFeature(kind=features.TFIDF, sources=(name,), names=(),
                       parameters={"stop_words": list(stop_words)})
    try:
        fit = tfidf_fit_of(context, stem)
    except Refused as problem:
        _feature_warning(context, result, str(problem))
        return
    feature = replace(stem, names=tuple(f"{name}_{component}" for component in fit.components),
                      parameters=stem.parameters | {"loadings": _loadings_record_of(fit)})
    _add_rote_feature(context, result, columns, feature,
                      made=tfidf_scores_of(context.columns, feature, fit))


def _loadings_record_of(fit: text_features.TfidfFit) -> dict[str, object]:
    """The TF-IDF components' loadings, which the Model card of a model reading them holds:
    the terms, and each component's loading on each term in their order. The replay fits the
    components again on the same seeded Training sample, so it reads none of them."""
    table = fit.loadings
    by_component = dict(list(table.groupby("component", sort=False)))
    return {"terms": by_component[fit.components[0]]["level"].tolist(),
            "components": {component: by_component[component]["loading"].astype(float).tolist()
                           for component in fit.components}}


def _add_top_terms(context: RoteInputs, result: _RoteResult, name: str,
                   stop_words: tuple[str, ...], level: float) -> None:
    """The words of a free-text Predictor that set each level of a yes/no Target apart on the
    Training part, with intervals at `level`, each past the privacy floor
    (`text_features.PRIVACY_ROWS` rows of `PRIVACY_UNITS` Units); no text value is kept."""
    target = context.profile["target"]
    table = text_features.top_terms_of(
        context.columns[name].astype(object), context.columns[target], text_units(context),
        np.flatnonzero(context.training), level=level, stop_words=stop_words)
    if table.empty:
        return
    table["group"] = table["group"].astype(str)
    result.result.artifacts.append(ArtifactData(
        id=artifact_id_of(TOP_TERMS, target, name), kind="table",
        title=f"The words of {name} that set the levels of {target} apart",
        caption=(f"For each level of {target}, the words of {name} its Training rows hold more "
                 "often than the other level's: the log-odds ratio with its "
                 f"{intervals.level_text(level)} interval, at most "
                 f"{number_text(text_features.TERMS_PER_LEVEL)} a level. "
                 f"{text_features.TOP_TERM_RATIOS} A word held by fewer "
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


def _add_location_features(inputs: StepInputs, context: RoteInputs, result: _RoteResult,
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
        _add_rote_feature(context, result, columns, RoteFeature(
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
                _add_rote_feature(context, result, columns, RoteFeature(
                    kind=features.SITES_WITHIN, sources=(location.lat, location.lon),
                    names=(f"{location.name}_sites_within_{radius}_km",),
                    parameters={"radius_km": radius, "sites": _sites_saved(sites)}))
        _propose_grid_cell(inputs, context, result, columns, location, placed)
        if location.name in clusters:
            _add_location_clusters(context, result, columns, location, placed,
                                   clusters[location.name])
        _add_place_views(context, result, location, placed, sites)


def _warn_unpaired(context: RoteInputs, result: _RoteResult, places: list[str],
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


def _placed_rows(context: RoteInputs, location: _Location) -> _Placed:
    """A location's places on every row, the rows that hold both coordinates, and the
    Training rows among them."""
    lat = context.columns[location.lat].to_numpy(dtype=np.float64)
    lon = context.columns[location.lon].to_numpy(dtype=np.float64)
    present = np.isfinite(lat) & np.isfinite(lon)
    return _Placed(lat=lat, lon=lon, present=present, training=context.training & present)


def _sites_saved(sites: pd.DataFrame) -> list[list[object]]:
    """The Study's sites as a feature's settings save them: each site's name, lat and lon."""
    return sites[locations.SITE_COLUMNS].astype({"name": str}).to_numpy(dtype=object).tolist()


def _propose_nearest_site(inputs: StepInputs, context: RoteInputs, result: _RoteResult,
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
    feature = RoteFeature(
        kind=features.NEAREST_SITE, sources=(location.lat, location.lon),
        names=(f"{location.name}_nearest_site", f"{location.name}_nearest_site_km"),
        parameters={"sites": _sites_saved(sites)})
    _propose_feature(inputs, context, result, columns, feature,
                     f"The Study's sites file lists {count_of(len(sites), 'site')}. Give each "
                     f"row the site nearest its {location.name} and the distance to it in km, "
                     "from its own place.", table, int(placed.training.sum()))


def _propose_grid_cell(inputs: StepInputs, context: RoteInputs, result: _RoteResult,
                       columns: dict[str, pd.Series], location: _Location,
                       placed: _Placed) -> None:
    """Propose each row's grid cell where the location's Training rows fall in two or more,
    with each cell's Training rows."""
    cells = pd.Series(locations.grid_cells(*placed.training_places())).value_counts()
    if len(cells) < 2:
        return
    feature = RoteFeature(kind=features.GRID_CELL, sources=(location.lat, location.lon),
                           names=(f"{location.name}_grid_cell",),
                           parameters={"cell_km": locations.GRID_CELL_KM})
    _propose_feature(inputs, context, result, columns, feature,
                     f"The Training rows' {location.name} places fall in "
                     f"{count_of(len(cells), 'grid cell')} of "
                     f"{number_text(locations.GRID_CELL_KM)} km. Give each row its cell, a "
                     "category made from its own place.",
                     cells.rename_axis("grid cell").reset_index(name="Training rows"),
                     int(placed.training.sum()))


def _add_location_clusters(context: RoteInputs, result: _RoteResult,
                           columns: dict[str, pd.Series], location: _Location, placed: _Placed,
                           count: int) -> None:
    """Add the location's clusters the Run file names, `count` of them at most, fitted on
    the Training rows' places."""
    if not placed.training.any():
        return
    fitted = locations.fit_location_clusters(*placed.training_places(), count, seed=SEED)
    _add_rote_feature(context, result, columns, RoteFeature(
        kind=features.LOCATION_CLUSTERS, sources=(location.lat, location.lon),
        names=(f"{location.name}_cluster",), parameters={"centres": fitted.centres.tolist()}))


def _add_place_views(context: RoteInputs, result: _RoteResult, location: _Location,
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
