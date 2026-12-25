"""explore's second step, `clean_dataset_and_objective`: for each Target, the Clean
dataset that holds it and its Predictors, and its profile (`profile:explore-<target>`): the
dataset, each column's type, the Unit key and the date prepare's Split used, the transforms
prepare made, the top levels prepare's Decisions kept and the years of history; the Target's
spread in the Training part; the Objective's hypotheses checked; and one
Gaussian graphical model of each Clean dataset's number Targets and kept number Predictors
(`steps_explore` describes the Workflow whole).

Where no one Clean dataset holds a Target and every Predictor offered for it, the first that
holds the Target gives the rows, and each Predictor it lacks is read onto them from the dataset
that holds it, by its link (`links.py`): the last value known before the row's cutoff. The rows,
their order and their Split parts don't change. The columns read are written as a Derived set,
`links-<dataset>-<n>`, and `record:links-<dataset>` says what each link shows.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from itertools import chain
from pathlib import Path

import numpy as np
import pandas as pd

from . import survival
from .artifacts import artifact_id_of
from .cache import exact_quantiles
from .clean_dataset import (CONFIRMATION, LEFT_OUT_COLUMN, PART_COLUMN, PARTS, TRAINING,
                            VALIDATION, eligible_part_rows, open_clean_dataset, rows_in_parts)
from .features import PLACE_TYPES, TEXT_TYPE
from .graphical_models import gaussian_graphical_model_of
from .lineage import decision_in, read_lineage, stands
from .links import Link, LinkEvidence, cutoffs_of, evidence_of, link_of, matches_of
from .model_cards import with_top_levels
from .paths import RUN_FILE, dataset_name_of, derived_set_names
from .records import (ArtifactData, DerivedSetToWrite, LineageEntry, Proposal, StepInputs,
                      StepResult)
from .refusals import refuse
from .run_file import read_run_file, target_name, target_units_of
from .run_plan import LEAVE_OUT_PREFIX, may_have_kept_copies, prepared_split_unit, unit_keys_of
from .steps_explore import (
    BOX_NAMES, BOX_QUANTILES, DATE_TYPES, MEASURE_TYPES, PROFILE, SEED,
    STEP_TWO, _analysis_columns, _check_types, _column_types_of,
    TIME_TO_EVENT_TYPE, _feature_origins, _left_out_of, _objective_as_read, _opened_columns,
    _raw_columns_of,
    _rote_unit_codes, _target_columns_of, _targets_of, _time_to_event_of,
)
from .steps_prepare import SPLIT_PROPOSAL_ID, WEIGHT_COLUMN, _kept_change
from .suite_transforms import numbers_of
from .units import SECONDS
from .wording import count_of, joined_as_list, sample_size_text


NUMBER_GRAPH_FIT = "record:number-graph"
LINKS_RECORD = "record:links"
# What a Derived set of columns read from linked datasets is named, before its dataset's name.
LINKED_SET_KIND = "links"
# The dtypes a Derived set writes as these types; a column's own dtype gives any other.
DERIVED_DTYPES = {"boolean": "boolean", "integer": "Int64"}
DAYS_A_YEAR = 365.25


@dataclass(frozen=True, kw_only=True)
class _CleanDataset:
    """A Clean dataset named in the Run file, with each column's type, the Derived sets named
    that were made from it and each column's source (`_column_types_of`)."""

    name: str
    types: dict[str, str]
    derived: list[str]
    sources: dict[str, str]


@dataclass(frozen=True, kw_only=True)
class _Home:
    """The Clean dataset that gives a Target its rows, `clean`, and the Predictors offered for
    the Target that it lacks."""

    clean: _CleanDataset
    lacking: list[str]


@dataclass(frozen=True, kw_only=True)
class _TargetRows:
    """The rows that linked columns are read onto: the `table` of their keys and times, each
    row's cutoff in `cutoffs`, and whether they have an outcome time to read before."""

    table: pd.DataFrame
    cutoffs: np.ndarray
    has_outcome: bool


@dataclass(frozen=True, kw_only=True)
class _LinkedColumns:
    """The columns read from other datasets onto one Clean dataset's rows, for the Derived set
    `derived_set`: `columns` and their `types`, by the name each was given; `names`, that name
    by the one offered; their `lineage`; and the `record` of what each link shows."""

    derived_set: str
    record: ArtifactData
    columns: dict[str, pd.Series] = field(default_factory=dict)
    types: dict[str, str] = field(default_factory=dict)
    names: dict[str, str] = field(default_factory=dict)
    lineage: list[LineageEntry] = field(default_factory=list)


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
    datasets = _clean_datasets_of(inputs)
    homes = {target: _home_of(inputs, target, datasets) for target in _targets_of(inputs)}
    linked = _linked_by_dataset(inputs, list(homes.values()), datasets)
    for columns in linked.values():
        result.artifacts.append(columns.record)
        result.lineage_entries.extend(columns.lineage)
    by_dataset: dict[str, list[dict[str, object]]] = {}
    for target, home in homes.items():
        profile = _profile_of_target(inputs, target, home, linked.get(home.clean.name))
        by_dataset.setdefault(profile["dataset"], []).append(profile)
        objective = _objective_as_read(inputs.run_file["objective"], profile)
        _check_hypotheses(inputs.run_file | {"objective": objective}, target,
                          profile["predictors"])
        result.artifacts.append(ArtifactData(
            id=artifact_id_of(PROFILE, target), kind="test result",
            title=f"What explore reads for {target}",
            caption=(f"{_holding_text(profile)}; each column's type, the Unit key, the "
                     "date and the years of history the later steps read."),
            n=profile["rows"], data=profile))
        result.artifacts.append(_target_by_part_artifact(inputs.study_folder, profile))
        result.lineage_entries.extend(_top_levels_entries(profile))
    for dataset, profiles in by_dataset.items():
        read = linked[dataset].columns if dataset in linked else {}
        fit = _number_graph_fit(inputs.study_folder, profiles, read)
        result.artifacts.append(fit)
        result.lineage_entries.extend(_number_graph_lineage(inputs.study_folder, fit, read))
    for dataset, columns in linked.items():
        # Named only now: until this step ends, the runner hasn't written the Derived set.
        for profile in by_dataset[dataset]:
            if "linked_columns" in profile:
                profile["derived_sets"] = [*profile["derived_sets"], columns.derived_set]
        result.study_items.append(DerivedSetToWrite(
            name=columns.derived_set, clean_dataset=dataset, columns=[],
            linked_columns=columns.columns))
    return result


def _holding_text(profile: dict[str, object]) -> str:
    """Which dataset holds the profile's Target and Predictors, as its caption opens."""
    target, dataset = profile["target"], profile["dataset"]
    if "linked_columns" not in profile:
        return f"The Clean dataset {dataset} holds {target} and its Predictors"
    return (f"The Clean dataset {dataset} holds {target}, and the Predictors it lacks are read "
            "onto its rows from linked datasets")


def _number_graph_fit(study_folder: Path, profiles: list[dict[str, object]],
                      linked: dict[str, pd.Series]) -> ArtifactData:
    """Fit the number columns offered across the Targets sharing one Clean dataset, those read
    from other datasets among them (`linked`, by name)."""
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
        columns = _opened_columns(study_folder, profile, [
            name for name in sources if name not in linked], training)
        columns |= {name: linked[name].iloc[training] for name in sources if name in linked}
        # Each column on the eligible Training rows alone, numbered from 0, with their Units.
        numbers = {name: numbers_of(columns.pop(name)) for name in sources}
        fit = gaussian_graphical_model_of(numbers, unit_codes=units[training], seed=SEED)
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


def _number_graph_lineage(study_folder: Path, fit: ArtifactData,
                          linked: dict[str, pd.Series]) -> list[LineageEntry]:
    """Attach evidence for named Derived sets that supply fitted number columns. A `linked`
    column has its own entry already, which says where it was read from."""
    dataset = fit.data["dataset"]
    by_source: dict[str, list[str]] = {}
    for name in fit.data["columns"]:
        source = fit.data["column_sources"][name]
        if source != dataset and name not in linked:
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


def _clean_datasets_of(inputs: StepInputs) -> dict[str, _CleanDataset]:
    """Each Clean dataset named in the Run file, by its name and in its order."""
    named = inputs.run_file["inputs"]
    datasets = {}
    for name in named["clean_datasets"]:
        types, derived, sources = _column_types_of(inputs.study_folder, name,
                                                   named["derived_sets"])
        datasets[name] = _CleanDataset(name=name, types=types, derived=derived,
                                       sources=sources)
    return datasets


def _home_of(inputs: StepInputs, target: str, datasets: dict[str, _CleanDataset]) -> _Home:
    """The first of `datasets` that holds `target` and every Predictor offered for it, or,
    where none does, the first that holds `target`; refused where none holds it."""
    predictors = _predictors_named(inputs.run_file, target)
    target_columns = _target_columns_of(target, _time_to_event_of(inputs.run_file, target))
    first = None
    for clean in datasets.values():
        if not all(name in clean.types for name in target_columns):
            continue
        home = _Home(clean=clean,
                     lacking=[name for name in predictors if name not in clean.types])
        if not home.lacking:
            return home
        if first is None:
            first = home
    if first is None:
        refuse("No Clean dataset named in the Run file holds "
               f"{joined_as_list(target_columns)}. Check the Target's name against the "
               "Clean dataset's columns, or name the Clean dataset that holds it in "
               "inputs.clean_datasets.")
    return first


def _profile_of_target(inputs: StepInputs, target: str, home: _Home,
                       linked: _LinkedColumns | None) -> dict[str, object]:
    """What explore reads for `target` from `home`, its Clean dataset: each column's type, its
    Unit key, date, transforms, top levels and raw columns, its rows by part, its years of
    history, and the units the Objective names for it
    ("" for none), with its free-text Predictors apart in `text_predictors` and its latitudes
    and longitudes in `place_predictors`, since only the models step reads them, through
    their features, and a time-to-event Target's columns in `time_to_event` (None for a
    column Target); refused where a column's type can't take its role. A Predictor that `home`
    lacks is read from `linked`, under the name it was given there, which `linked_columns`
    keeps by the name offered."""
    predictors = _predictors_named(inputs.run_file, target)
    types, sources = home.clean.types, home.clean.sources
    if home.lacking:
        predictors = [linked.names.get(name, name) for name in predictors]
        types = types | linked.types
        sources = sources | dict.fromkeys(linked.types, linked.derived_set)
    time_to_event = _time_to_event_of(inputs.run_file, target)
    names = [*_target_columns_of(target, time_to_event), *predictors]
    _check_types(target, predictors, types, time_to_event)
    text = [name for name in predictors if types[name] == TEXT_TYPE]
    places = [name for name in predictors if types[name] in PLACE_TYPES]
    read = [name for name in predictors if name not in (*text, *places)]
    profile = _profile_of_dataset(inputs.study_folder, home.clean.name, home.clean.derived,
                                  target, read, types, time_to_event, sources=sources)
    profile["text_predictors"] = text
    profile["place_predictors"] = places
    profile["feature_types"] = types
    profile["column_sources"] = {name: sources[name] for name in names}
    profile["units"] = target_units_of(inputs.run_file["objective"]).get(target, "")
    if home.lacking:
        profile["linked_columns"] = {name: linked.names[name] for name in home.lacking}
        profile["raw_columns"] |= {linked.names[name]: [name] for name in home.lacking}
    return profile


# --- The columns of linked datasets -----------------------------------------------------------


def _linked_by_dataset(inputs: StepInputs, homes: list[_Home],
                       datasets: dict[str, _CleanDataset]) -> dict[str, _LinkedColumns]:
    """For each Clean dataset of `homes` that lacks a Predictor offered for a Target read from
    it, those Predictors, read from the other datasets onto its rows."""
    lacking: dict[str, dict[str, None]] = {}
    for home in homes:
        if home.lacking:
            lacking.setdefault(home.clean.name, {}).update(dict.fromkeys(home.lacking))
    names = derived_set_names(inputs.study_folder, LINKED_SET_KIND, list(lacking))
    return {name: _linked_onto(inputs, datasets[name], datasets, list(offered), names[name])
            for name, offered in lacking.items()}


def _linked_onto(inputs: StepInputs, home: _CleanDataset, datasets: dict[str, _CleanDataset],
                 offered: list[str], derived_set: str) -> _LinkedColumns:
    """The columns `offered`, each read from the one other dataset that holds it onto the rows
    of `home`: its last value known before the row's cutoff. Every link's evidence is kept in
    the record."""
    run_file = _with_unit_key(inputs, home)
    links_of = {dataset: link_of(run_file, dataset)
                for dataset in _datasets_holding(offered, home, datasets)}
    cutoff_column = run_file["links"]["cutoff_column"]
    outcome, cutoff_text = _outcome_time_of(inputs, home, cutoff_column)
    keys = chain.from_iterable(link.keys for link in links_of.values())
    keys_and_times = [name for name in (*keys, outcome, cutoff_column) if name in home.types]
    targets = _table_of(inputs.study_folder, home.sources, keys_and_times)
    if outcome is None:
        # Only datasets with no times are read, so every row can read them.
        cutoffs = np.zeros(len(targets), dtype=SECONDS)
    else:
        cutoffs = cutoffs_of(targets, outcome, cutoff_column)
    record = ArtifactData(
        id=artifact_id_of(LINKS_RECORD, home.name), kind="test result",
        title=f"The columns read onto the rows of {home.name} from other datasets",
        caption=("For each linked dataset, how its rows were matched, how many rows read "
                 "nothing and why, and what shows that the link can be trusted."),
        n=len(targets), data={"dataset": home.name, "derived_set": derived_set,
                              "cutoff": cutoff_text,
                              "reads_split_date": outcome is not None and run_file["effects"][
                                  "outcome_time_column"] is None,
                              "links": []})
    linked = _LinkedColumns(derived_set=derived_set, record=record)
    target_rows = _TargetRows(table=targets, cutoffs=cutoffs, has_outcome=outcome is not None)
    for dataset, link in links_of.items():
        _read_link(inputs, datasets[dataset], link, offered, target_rows, linked)
    already_there = sorted(home.types.keys() & linked.types.keys())
    if already_there:
        refuse(f"{home.name} or a Derived set named with it already has the columns that "
               f"explore would read from other datasets: {joined_as_list(already_there)}. "
               "Offer those names as Predictors instead, or take that Derived set out of "
               "inputs.derived_sets.")
    return linked


def _with_unit_key(inputs: StepInputs, home: _CleanDataset) -> dict[str, object]:
    """The Run file with, where it names no Unit key, the one prepare used for `home`."""
    if inputs.run_file["split"]["unit_key"] is not None:
        return inputs.run_file
    prepare = read_run_file(inputs.study_folder / home.name / RUN_FILE)
    return inputs.run_file | {"split": {"unit_key": _unit_key_of(prepare, home.types)}}


def _datasets_holding(offered: list[str], home: _CleanDataset,
                      datasets: dict[str, _CleanDataset]) -> list[str]:
    """Those of `datasets`, `home` aside, that hold the columns `offered`; refused where
    none or several hold one of them."""
    found = {}
    for name in offered:
        holding = [clean.name for clean in datasets.values()
                   if clean is not home and name in clean.types]
        if not holding:
            refuse(f"No Clean dataset named in the Run file holds the Predictor {name}. Check "
                   "its name against the Clean datasets' columns, or name the Clean dataset "
                   "that holds it in inputs.clean_datasets.")
        if len(holding) > 1:
            refuse(f"The Predictor {name} is a column of {joined_as_list(holding)}, so which "
                   "one to read isn't clear. Keep the one you mean in inputs.clean_datasets, "
                   "or give the columns different names in a Cleaning script.")
        found[holding[0]] = None
    return list(found)


def _outcome_time_of(inputs: StepInputs, home: _CleanDataset,
                     cutoff_column: str | None) -> tuple[str | None, str]:
    """The column of `home` read as each row's outcome time: the one the Run file names, else
    the date prepare split on, else None. With it, what each row's cutoff is, in words."""
    named = inputs.run_file["effects"]["outcome_time_column"]
    for key, column in (("effects.outcome_time_column", named),
                        ("links.cutoff_column", cutoff_column)):
        if column is not None and home.types.get(column) not in DATE_TYPES:
            refuse(f"The Run file's {key} names {column}, which isn't a date or a timestamp "
                   f"column of {home.name}, the dataset that holds the Target. Name one of "
                   "its date columns, or null.")
    outcome, text = named, f"the row's outcome time, `{named}`"
    if outcome is None:
        prepare = read_run_file(inputs.study_folder / home.name / RUN_FILE)
        outcome = prepare["split"]["date_column"]
        text = (f"the row's `{outcome}` (the date that prepare split the data on, used as the "
                "outcome time because effects.outcome_time_column names none)")
        if home.types.get(outcome) not in DATE_TYPES:
            outcome, text = None, ""
    if outcome is None and cutoff_column is not None:
        refuse(f"The Run file's links.cutoff_column gives an earlier time than the outcome's, "
               f"and {home.name} has no outcome time. Name it in "
               "effects.outcome_time_column.")
    if cutoff_column is not None:
        text += f", or its `{cutoff_column}` where that is earlier"
    return outcome, text


def _read_link(inputs: StepInputs, clean: _CleanDataset, link: Link, offered: list[str],
               target_rows: _TargetRows, linked: _LinkedColumns) -> None:
    """Read the columns `offered` that `clean`, `link`'s dataset, holds onto `target_rows`, and
    add to `linked` each column, its Lineage and what the link shows."""
    types = clean.types
    prepare = read_run_file(inputs.study_folder / clean.name / RUN_FILE)
    known_at = link.known_at
    if known_at is None:
        known_at = _date_column_of(prepare, types)
    elif known_at in types and types[known_at] not in DATE_TYPES:
        refuse(f"The Run file's links.datasets says that the rows of {link.dataset} were known "
               f"at {known_at}, which is a {types[known_at]} column. Name a date or a "
               "timestamp column.")
    if known_at is not None and not target_rows.has_outcome:
        refuse(f"The rows of {link.dataset} have times, and the Target's dataset has no "
               "outcome time to read them before. Name its column in "
               "effects.outcome_time_column.")
    # The Split's columns say how prepare divided the rows, nothing of what the rows hold.
    table = _table_of(inputs.study_folder, clean.sources, [
        name for name in types if name not in (PART_COLUMN, LEFT_OUT_COLUMN, WEIGHT_COLUMN)])
    matches = matches_of(link, target_rows.table, table, target_rows.cutoffs,
                         time_column=known_at)
    read = [name for name in offered if name in types]
    if matches.left_out:
        refuse(f"{joined_as_list(read)} can't be read. {matches.left_out}")
    rows = matches.last_rows
    del matches
    evidence = evidence_of(link, target_rows.table, table, target_rows.cutoffs, seed=SEED,
                           time_column=known_at)
    top_levels = _top_levels_of(prepare, read)
    new_names = {}
    for name in read:
        column = _linked_name(link, name, is_timed=known_at is not None)
        new_names[name] = column
        linked.names[name] = column
        linked.types[column] = types[name]
        linked.columns[column] = _values_at(table[name], rows, types[name],
                                            top_levels.get(name)).rename(column)
        linked.lineage.append(LineageEntry(
            column=column, step=STEP_TWO, raw_columns=[name], artifact_id=linked.record.id,
            reason=_linked_reason(link, name, known_at, evidence, top_levels.get(name))))
    linked.record.data["links"].append(
        _link_record_of(link, new_names, known_at, types, evidence, rows))


def _linked_name(link: Link, column: str, *, is_timed: bool) -> str:
    """What a column read from another dataset is called on the Target's rows: its dataset, its
    own name, its rule and its link, such as `bakes_oven_temp_last_by_order_id`."""
    rule = "_last" if is_timed else ""
    dataset = re.sub(r"\W+", "_", dataset_name_of(link.dataset))
    return f"{dataset}_{column}{rule}_by_{'_and_'.join(link.keys)}"


def _linked_reason(link: Link, column: str, known_at: str | None, evidence: LinkEvidence,
                   kept: dict[str, object] | None) -> str:
    """Why the linked column holds what it does: its dataset, link and rule."""
    keys = joined_as_list(link.keys)
    if known_at is not None:
        reason = (f"The last value of {column} in {link.dataset} known before the row's "
                  f"cutoff, by its {known_at}, among the rows with the same {keys}.")
    else:
        reason = (f"The value of {column} in {link.dataset} at the row with the same {keys}. "
                  "The Run file says that its values never change.")
        if evidence.rows_per_key_most > 1:
            reason += " Where several rows have the same key, it is the last one listed."
    if kept is not None:
        reason += (f" Read with its {count_of(len(kept['levels']), 'most common level')} and "
                   f"the rest as \"{kept['other']}\", as prepare's Decision on "
                   f"{kept['decision']} kept them.")
    return reason


def _values_at(column: pd.Series, rows: np.ndarray, column_type: str,
               kept: dict[str, object] | None) -> pd.Series:
    """`column` at `rows`, missing where a row is -1, with only its top levels where prepare's
    Decision kept those, and of a dtype a Derived set writes as `column_type`."""
    values = column.array
    if not isinstance(column.dtype, pd.CategoricalDtype):
        values = column.to_numpy()
    taken = pd.Series(pd.api.extensions.take(values, rows, allow_fill=True))
    if kept is not None:
        return with_top_levels(taken, kept["levels"], kept["other"])
    return taken.astype(DERIVED_DTYPES.get(column_type, taken.dtype))


def _link_record_of(link: Link, new_names: dict[str, str], known_at: str | None,
                    types: dict[str, str], evidence: LinkEvidence,
                    rows: np.ndarray) -> dict[str, object]:
    """What the Report says of one link: the columns read by it, each by the name it was given,
    why some rows read nothing, how many different rows were read, and its evidence."""
    other_times = []
    if link.known_at is None:
        other_times = [name for name, column_type in types.items()
                       if column_type in DATE_TYPES and name != known_at]
    return {"dataset": link.dataset, "keys": link.keys, "known_at": known_at,
            "other_times": other_times, "columns": new_names,
            "target_rows": evidence.target_rows, "no_key": evidence.rows_without_key,
            "no_match": (evidence.target_rows - evidence.rows_without_key
                         - evidence.rows_matched),
            "no_cutoff": evidence.rows_without_cutoff,
            "only_after_cutoff": (evidence.rows_matched - evidence.rows_without_cutoff
                                  - evidence.rows_known_before),
            "rows_that_read": evidence.rows_known_before,
            "distinct_rows_read": int(np.count_nonzero(np.bincount(rows[rows >= 0]))),
            "marks": [mark.text for mark in evidence.marks], "evidence": evidence.text}


def _table_of(study_folder: Path, sources: dict[str, str], names: list[str]) -> pd.DataFrame:
    """The columns `names`, each mapped from the Clean dataset or Derived set that `sources`
    says holds it, as one table that copies none of them."""
    by_folder: dict[str, list[str]] = {}
    for name in names:
        by_folder.setdefault(sources[name], []).append(name)
    columns: dict[str, pd.Series] = {}
    for folder, names_there in by_folder.items():
        columns |= open_clean_dataset(study_folder / folder, names_there)
    return pd.DataFrame(columns, copy=False)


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
    split_unit, known_split_unit = prepared_split_unit(prepare_run_file)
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
            "unit_key": _unit_key_of(prepare_run_file, types), "date_column": date_column,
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


def _unit_key_of(prepare_run_file: dict[str, object], types: dict[str, str]) -> str | None:
    """The Unit key of the Clean dataset, whose columns are of `types`: the one its Split used,
    else the first prepare accepted; None where it holds neither."""
    split_unit, is_known = prepared_split_unit(prepare_run_file)
    if is_known and split_unit in types:
        return split_unit
    unit_keys = [key for key in unit_keys_of(prepare_run_file) if key in types]
    return unit_keys[0] if unit_keys else None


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
    eligible = rows_in_parts(split, PARTS)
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
