"""explore's second step, `clean_dataset_and_objective`: for each Target, the Clean
dataset that holds it and its Predictors, and its profile (`profile:explore-<target>`): the
dataset, each column's type, the Unit key and the date prepare's Split used, the transforms
prepare made, the top levels prepare's Decisions kept and the years of history; the Target's
spread in the Training part; the Objective's hypotheses checked; and one
Gaussian graphical model of each Clean dataset's number Targets and kept number Predictors
(`steps_explore` describes the Workflow whole).
"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from . import survival
from .artifacts import artifact_id_of
from .cache import exact_quantiles
from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, eligible_part_rows, open_clean_dataset
from .features import PLACE_TYPES, TEXT_TYPE
from .graphical_models import gaussian_graphical_model_of
from .lineage import decision_in, read_lineage, stands
from .paths import RUN_FILE
from .records import ArtifactData, LineageEntry, Proposal, StepInputs, StepResult
from .refusals import refuse
from .run_file import read_run_file, target_name, target_units_of
from .run_plan import LEAVE_OUT_PREFIX, may_have_kept_copies, prepared_split_unit, unit_keys_of
from .steps_explore import (
    BOX_NAMES, BOX_QUANTILES, CONFIRMATION, DATE_TYPES, MEASURE_TYPES, PROFILE, SEED,
    STEP_TWO, TRAINING, VALIDATION, _analysis_columns, _check_types, _column_types_of,
    TIME_TO_EVENT_TYPE, _feature_origins, _left_out_of, _opened_columns, _raw_columns_of,
    _rote_unit_codes, _target_columns_of, _targets_of, _time_to_event_of,
)
from .steps_prepare import SPLIT_PROPOSAL_ID, _kept_change
from .suite_transforms import numbers_of
from .wording import count_of, sample_size_text


NUMBER_GRAPH_FIT = "record:number-graph"
DAYS_A_YEAR = 365.25


def clean_dataset_and_objective(inputs: StepInputs) -> StepResult:
    """Read the Clean dataset and the Objective: for each Target, the Clean dataset holding
    it and its Predictors, each column's type, its Unit key, date and transforms, and the
    Target's spread in the Training part. Fit one Gaussian graphical model
    for the number columns used in each Clean dataset."""
    clean_datasets = inputs.run_file["inputs"]["clean_datasets"]
    if len(clean_datasets) == 0:
        refuse("This explore run names no Clean dataset, so there is nothing to read. Name "
               'one in the Run file\'s inputs.clean_datasets, such as "clean-orders-1", and '
               "call run.go() again.")
    result = StepResult()
    by_dataset: dict[str, list[dict[str, object]]] = {}
    for target in _targets_of(inputs):
        profile = _profile_of_target(inputs, target)
        by_dataset.setdefault(profile["dataset"], []).append(profile)
        _check_hypotheses(inputs.run_file, target, profile["predictors"])
        result.artifacts.append(ArtifactData(
            id=artifact_id_of(PROFILE, target), kind="test result",
            title=f"What explore reads for {target}",
            caption=(f"The Clean dataset {profile['dataset']} holds {target} and its "
                     "Predictors; each column's type, the Unit key, the date and the years of "
                     "history the later steps read."),
            n=profile["rows"], data=profile))
        result.artifacts.append(_target_by_part_artifact(inputs.study_folder, profile))
        result.lineage_entries.extend(_top_levels_entries(profile))
    for profiles in by_dataset.values():
        fit = _number_graph_fit(inputs.study_folder, profiles)
        result.artifacts.append(fit)
        result.lineage_entries.extend(_number_graph_lineage(inputs.study_folder, fit))
    return result


def _number_graph_fit(study_folder: Path, profiles: list[dict[str, object]]) -> ArtifactData:
    """Fit the number columns offered across the Targets sharing one Clean dataset."""
    profile = profiles[0]
    dataset = profile["dataset"]
    sources: dict[str, str] = {}
    for item in profiles:
        for name in [item["target"], *item["predictors"]]:
            if item["types"][name] in MEASURE_TYPES:
                sources[name] = item["column_sources"][name]
    unit = profile["split_unit"]
    split_names = [PART_COLUMN, LEFT_OUT_COLUMN]
    if unit is not None:
        split_names.append(unit)
    folder = study_folder / dataset
    split = open_clean_dataset(folder, split_names)
    training = np.flatnonzero(eligible_part_rows(split, TRAINING))
    units, _ = _rote_unit_codes(folder, profile, split, unit, len(split[PART_COLUMN]))
    data = {"dataset": dataset, "first_target": profile["target"], "column_sources": sources,
            "marked_left_out": int((split[PART_COLUMN] == TRAINING).sum()) - len(training)}
    rows = 0
    if units is None:
        data.update(columns=[], edges=[], penalty=None, sample=None,
                    unsampled=None, incomplete=None,
                    why_not_fitted=("The graph needs the saved Unit groups for the Training "
                                    "rows. Export the Clean dataset again from Prepare to "
                                    "save them."))
    else:
        columns = _opened_columns(study_folder, profile, list(sources), training)
        # The graph takes original row positions. Fill only the eligible slots.
        aligned = {}
        for name in sources:
            values = np.full(len(units), np.nan)
            values[training] = numbers_of(columns.pop(name))
            aligned[name] = values
        fit = gaussian_graphical_model_of(
            aligned, training=training, unit_codes=units, seed=SEED)
        rows = fit.rows
        data.update(columns=fit.columns, edges=[asdict(edge) for edge in fit.edges],
                    penalty=fit.penalty, unsampled=fit.sample.population - fit.sample.size,
                    incomplete=fit.sample.size - rows, sample=sample_size_text(fit.sample),
                    why_not_fitted=fit.why_not_fitted)
    return ArtifactData(
        id=artifact_id_of(NUMBER_GRAPH_FIT, dataset), kind="test result",
        title=f"Gaussian graphical model for {dataset}",
        caption="Adjusted relationships between number columns on the Training sample.",
        n=rows, data=data)


def _number_graph_lineage(study_folder: Path, fit: ArtifactData) -> list[LineageEntry]:
    """Attach evidence for named Derived sets that supply fitted number columns."""
    dataset = fit.data["dataset"]
    by_source: dict[str, list[str]] = {}
    for name in fit.data["columns"]:
        source = fit.data["column_sources"][name]
        if source != dataset:
            by_source.setdefault(source, []).append(name)
    lineage = []
    for source, names in by_source.items():
        raw = _feature_origins(study_folder, study_folder / dataset, [source], names)
        for name in names:
            if not raw[name]:
                continue
            lineage.append(LineageEntry(
                column=name, step=STEP_TWO, raw_columns=raw[name], artifact_id=fit.id,
                reason=f"The number graph read this column from {source}", left_as_it_was=True))
    return lineage


def _predictors_named(run_file: dict[str, object], target: str) -> list[str]:
    """The Predictors the Objective offers `target`, less each one a Decision left out."""
    left_out = _left_out_of(run_file, target)
    for entry in run_file["objective"]["targets"]:
        if target_name(entry["target"]) == target:
            return [name for name in entry["predictors"] if name not in left_out]
    refuse(f"The Objective has no Target named {target!r}. Check the Target's name in the Run "
           "file's objective.targets.")


def _profile_of_target(inputs: StepInputs, target: str) -> dict[str, object]:
    """What explore reads for `target`: the first Clean dataset named that holds it and every
    Predictor offered, each column's type, its Unit key, date, transforms, top levels and raw
    columns, its rows by part, its years of history, and the units the Objective names for it
    ("" for none), with its free-text Predictors apart in `text_predictors` and its latitudes
    and longitudes in `place_predictors`, since only the models step reads them, through
    their features, and a time-to-event Target's columns in `time_to_event` (None for a
    column Target); refused where no dataset holds them all, or where a column's type can't
    take its role."""
    predictors = _predictors_named(inputs.run_file, target)
    time_to_event = _time_to_event_of(inputs.run_file, target)
    names = [*_target_columns_of(target, time_to_event), *predictors]
    named = inputs.run_file["inputs"]
    for dataset in named["clean_datasets"]:
        types, derived, sources = _column_types_of(
            inputs.study_folder, dataset, named["derived_sets"])
        if all(name in types for name in names):
            _check_types(target, predictors, types, time_to_event)
            text = [name for name in predictors if types[name] == TEXT_TYPE]
            places = [name for name in predictors if types[name] in PLACE_TYPES]
            read = [name for name in predictors if name not in (*text, *places)]
            profile = _profile_of_dataset(inputs.study_folder, dataset, derived, target,
                                          read, types, time_to_event, sources=sources)
            profile["text_predictors"] = text
            profile["place_predictors"] = places
            profile["feature_types"] = types
            profile["column_sources"] = {name: sources[name] for name in names}
            profile["units"] = target_units_of(inputs.run_file["objective"]).get(target, "")
            return profile
    refuse(f"No Clean dataset named in the Run file holds {target} and every Predictor offered "
           f"for it ({', '.join(predictors)}). Check their names against the Clean dataset's "
           "columns, or name the Clean dataset that holds them in inputs.clean_datasets.")


def _profile_of_dataset(study_folder: Path, dataset: str, derived: list[str], target: str,
                        predictors: list[str], types: dict[str, str],
                        time_to_event: dict[str, str] | None, *,
                        sources: dict[str, str]
                        ) -> dict[str, object]:
    """`_profile_made`'s profile, from the Clean dataset `dataset` that holds the Target."""
    folder = study_folder / dataset
    prepare_run_file = read_run_file(folder / RUN_FILE)
    lineage, _ = read_lineage(folder)
    columns = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
    unit_keys = [key for key in unit_keys_of(prepare_run_file) if key in types]
    unit_key = None
    if unit_keys:
        unit_key = unit_keys[0]
    split_unit, known_split_unit = prepared_split_unit(prepare_run_file)
    if known_split_unit and split_unit in types:
        unit_key = split_unit
    date_column = _date_column_of(prepare_run_file, types)
    names = [*_target_columns_of(target, time_to_event), *predictors]
    transforms = _transforms_of(lineage, names)
    if date_column is not None:
        date_folder = study_folder / sources[date_column]
        dates = open_clean_dataset(date_folder, [date_column])[date_column]
        columns[date_column] = dates.iloc[np.flatnonzero(eligible_part_rows(columns, TRAINING))]
    parts = pd.Series(columns[PART_COLUMN]).value_counts()
    read_types = {name: types[name] for name in [*names, *transforms] if name in types}
    if time_to_event:
        read_types[target] = TIME_TO_EVENT_TYPE
    return {"target": target, "dataset": dataset, "derived_sets": derived,
            "target_type": read_types[target],
            "time_to_event": time_to_event, "predictors": predictors,
            "types": read_types,
            "unit_key": unit_key, "date_column": date_column,
            "split_date": prepare_run_file["split"]["date_column"],
            "split_unit": split_unit,
            "known_split_unit": known_split_unit,
            "split_method": _prepared_split_method(prepare_run_file),
            "minimum_bin_units": (prepare_run_file["split"].get("floors") or {}).get(
                "units", 1),
            "kept_copies": may_have_kept_copies(prepare_run_file),
            "years_of_history": _years_of(columns, date_column),
            "transforms": {name: other for name, other in transforms.items()
                           if other in types},
            "transform_changes": _transform_changes_of(prepare_run_file, lineage),
            "top_levels": _top_levels_of(prepare_run_file, predictors),
            "raw_columns": {name: _raw_columns_of(lineage, name) for name in names},
            "rows": len(columns[PART_COLUMN]),
            "eligible_training": int(eligible_part_rows(columns, TRAINING).sum()),
            "rows_by_part": {part: int(parts.get(part, 0))
                             for part in (TRAINING, VALIDATION, CONFIRMATION)}}


def _prepared_split_method(prepare: dict[str, object]) -> str:
    """The method Prepare used when it is recorded on the saved Split Proposal."""
    for item in prepare["proposals"]:
        if item["id"] == SPLIT_PROPOSAL_ID:
            return item["change"]["method"]
    return prepare["split"]["method"]


def _date_column_of(prepare_run_file: dict[str, object], types: dict[str, str]) -> str | None:
    """The date the Clean dataset's Split cut on, or else its first date column, or None."""
    date_column = prepare_run_file["split"]["date_column"]
    if date_column in types:
        return date_column
    dates = [name for name, column_type in types.items() if column_type in DATE_TYPES]
    if dates:
        return dates[0]
    return None


def _persistence_profile(inputs: StepInputs, profile: dict[str, object]) -> dict[str, object]:
    """Extend the date span to all eligible parts for the later test of persistence."""
    date = profile["date_column"]
    if date is None:
        return profile
    folder = inputs.study_folder / profile["dataset"]
    split = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
    eligible = np.logical_or.reduce([eligible_part_rows(split, part)
                                     for part in (TRAINING, VALIDATION, CONFIRMATION)])
    columns = _opened_columns(inputs.study_folder, profile, [date], np.flatnonzero(eligible))
    return profile | {"years_of_history": _years_of(columns, date)}


def _years_of(columns: dict[str, pd.Series], date_column: str | None) -> float:
    """The years the date column spans, from its first day to its last; 0 without one."""
    if date_column is None:
        return 0.0
    days = columns[date_column].to_numpy().astype("datetime64[D]")
    days = days[~np.isnat(days)]
    if len(days) == 0:
        return 0.0
    return round(float((days.max() - days.min()).astype(int) + 1) / DAYS_A_YEAR, 3)


def _transforms_of(lineage: list[LineageEntry], names: list[str]) -> dict[str, str]:
    """For each of `names` that is a transform prepare made, or that prepare transformed, the
    other column of the pair: the before beside the after."""
    pairs = {}
    for entry in lineage:
        if entry.decision_id is not None and entry.decision_id.startswith("transform:"):
            raw = entry.decision_id.removeprefix("transform:")
            if entry.column in names or raw in names:
                pairs[entry.column] = raw
                pairs[raw] = entry.column
    return pairs


def _transform_changes_of(prepare_run_file: dict[str, object],
                          lineage: list[LineageEntry]) -> dict[str, dict[str, object]]:
    """The change each transform prepare made kept, by the column it made: its Proposal's,
    or as its Decision changed it, such as `{"transform": "box_cox", "lambda": 0.0}`, which a
    Model card shows beside the Predictor."""
    proposals = {entry["id"]: entry for entry in prepare_run_file["proposals"]}
    changes = {}
    for entry in lineage:
        made = (entry.decision_id is not None and entry.decision_id.startswith("transform:")
                and not entry.left_as_it_was and entry.decision_id in proposals)
        if not made:
            continue
        decision = decision_in(prepare_run_file["decisions"], entry.decision_id)
        if decision is not None:
            changes[entry.column] = _kept_change(Proposal(**proposals[entry.decision_id]),
                                                 decision)
    return changes


def _top_levels_of(prepare_run_file: dict[str, object],
                   predictors: list[str]) -> dict[str, dict[str, object]]:
    """Each Predictor whose `top_levels:` Proposal prepare's Decision accepted or changed: the
    levels kept, and the level the rest are read as."""
    proposals = {entry["id"]: entry for entry in prepare_run_file["proposals"]}
    kept = {}
    for name in predictors:
        proposal_id = f"top_levels:{name}"
        decision = decision_in(prepare_run_file["decisions"], proposal_id)
        if proposal_id not in proposals or not stands(decision):
            continue
        change = proposals[proposal_id]["change"]
        if decision.answer == "change" and isinstance(decision.new_value, dict):
            change = change | decision.new_value
        if decision.answer == "change" and isinstance(decision.new_value, list):
            change = change | {"top_levels": decision.new_value}
        kept[name] = {"levels": [str(level) for level in change["top_levels"]],
                      "other": str(change["other"]), "decision": proposal_id,
                      "in_bulk": decision.made_in_bulk}
    return kept


def _top_levels_entries(profile: dict[str, object]) -> list[LineageEntry]:
    """A Lineage entry for each Predictor read with only its top levels, for this Target."""
    entries = []
    for name, kept in profile["top_levels"].items():
        entries.append(LineageEntry(
            column=name, step=STEP_TWO,
            reason=(f"Read with its {count_of(len(kept['levels']), 'most common level')} and "
                    f"the rest as \"{kept['other']}\" in {profile['target']}'s tests and "
                    f"models, as prepare's Decision on {kept['decision']} kept them; the Clean "
                    "dataset keeps every level."),
            raw_columns=profile["raw_columns"][name],
            artifact_id=artifact_id_of(PROFILE, profile["target"]),
            decision_id=kept["decision"],
            accepted_in_bulk=kept["in_bulk"]))
    return entries


def _check_hypotheses(run_file: dict[str, object], target: str,
                      predictors: list[str]) -> None:
    """Refuse a declared hypothesis on `target` naming a Predictor a Decision left out or it
    isn't offered, and two declared hypotheses naming one Predictor in different directions."""
    directions: dict[str, set[str]] = {}
    left_out = _left_out_of(run_file, target)
    for hypothesis in run_file["objective"]["hypotheses"]:
        if hypothesis["target"] != target:
            continue
        dropped = [name for name in hypothesis["predictors"] if name in left_out]
        if dropped:
            refuse(f"The declared hypothesis \"{hypothesis['claim']}\" names "
                   f"{', '.join(dropped)}, which a Decision on the Run plan left out of "
                   f"{target}'s Predictors. Take {', '.join(dropped)} out of the hypothesis, "
                   f"or keep it by rejecting the Proposal "
                   f"{LEAVE_OUT_PREFIX}{target}:{dropped[0]}, and call run.go() again.")
        absent = [name for name in hypothesis["predictors"] if name not in predictors]
        if absent:
            refuse(f"The declared hypothesis \"{hypothesis['claim']}\" names Predictors "
                   f"{target} isn't offered: {', '.join(absent)}. Offer them for {target}, "
                   "or take them out of the hypothesis.")
        for name in hypothesis["predictors"]:
            directions.setdefault(name, set()).add(hypothesis["direction"])
    for name, named in directions.items():
        if len(named) > 1:
            refuse(f"The declared hypotheses on {target} name {name} in different directions: "
                   f"{', '.join(sorted(named))}. Give {name} one direction in every "
                   "hypothesis that names it.")


def _target_by_part_artifact(study_folder: Path, profile: dict[str, object]) -> ArtifactData:
    """The Target's spread or follow-up on eligible Training rows."""
    target = profile["target"]
    time_to_event = profile["time_to_event"]
    names = _target_columns_of(target, time_to_event)
    columns = _analysis_columns(study_folder, profile, names)
    what = "quantiles (or each level's share)"
    if time_to_event is not None:
        summary = _follow_up_summary(pd.DataFrame(columns), time_to_event)
        what = "follow-up (its rows with an event, those censored, and the days followed)"
    else:
        summary = _summary_of(columns[target], profile["target_type"])
    return ArtifactData(
        id=artifact_id_of("table:target-by-part", target), kind="table",
        title=f"{target} in the Training part",
        caption=(f"{target}'s {what} on eligible Training rows."),
        n=len(columns[names[0]]), data=pd.DataFrame([{"part": TRAINING} | summary]))


def _follow_up_summary(table: pd.DataFrame, time_to_event: dict[str, str]) -> dict[str, object]:
    """Eligible Training follow-up, with events, censoring and days followed."""
    durations = survival.durations_of(table, time_to_event)
    events = int(durations.event.sum())
    days = exact_quantiles(durations.time, BOX_QUANTILES)
    return {"rows": len(table), "missing": len(table) - len(durations.rows),
            "events": events, "censored": len(durations.rows) - events,
            **{f"days {box}": day for box, day in zip(BOX_NAMES, days, strict=True)}}


def _summary_of(series: pd.Series, column_type: str) -> dict[str, object]:
    """A column's rows, missing values, and its five quantiles (a measure) or each level's
    share of the rows with a value (any other type)."""
    summary = {"rows": len(series), "missing": int(series.isna().sum())}
    if column_type in MEASURE_TYPES:
        quantiles = exact_quantiles(numbers_of(series), BOX_QUANTILES)
        return summary | dict(zip(BOX_NAMES, quantiles, strict=True))
    shares = series.value_counts(normalize=True, sort=False)
    return summary | {f"share {level}": float(share) for level, share in shares.items()}
