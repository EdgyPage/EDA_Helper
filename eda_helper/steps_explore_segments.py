"""explore's `segments_and_leads` step finds Segments, compares the leading models in
each and reports Leads when the Confirmation part can't test their persistence.
`steps_explore_confirmation` reuses the discovery model and the models with Segment tables.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

from . import intervals, segments_survival, survival
from .artifacts import artifact_id_of, artifact_of
from .cache import read_column_index
from .checkpoints import inner_parts
from .clean_dataset import (LEFT_OUT_COLUMN, PART_COLUMN, VALIDATION, eligible_part_rows,
                            open_clean_dataset)
from .leads import GAP_CLOSED_WORDS, Lead, lead_sentence_of, leads_of
from .records import ArtifactData, Sample, StepInputs, StepResult
from .run_file import smallest_difference_of
from .refusals import refuse
from .run_plan import add_result, is_period_set
from .run_summary import gathered_sizes, segment_sizes_of
from .segments import (
    BEST_MODELS_PREFIX, PeriodReader, Segment, best_models_of, cluster_segments_of,
    interaction_misses_of, large_misses_of, naive_segments_of, ranked_rows_of, scan_segments_of,
    segment_tables_of, segment_tests_of, tree_segments_of, unusual_segment_of,
    winners_curse_sentence,
)
from .steps_explore import (
    MEASURE_TYPES, MODELS_PROFILE, NOT_COMPARED_ROWS, SEED, SEGMENTS_PROFILE,
    UNUSUAL_ROWS_ID, WITH_INTERACTIONS, YEARS_TO_TEST_PERSISTENCE, _opened_columns,
    _event_words_of, _for_each_target, _profile_of, _segment_columns_of, _table_artifact,
    _whose_of,
)
from .steps_explore_dataset import _persistence_profile
from .steps_explore_model_rows import FitCheckpoints, _part_positions_of, _units_at
from .steps_explore_model_replay import _rows_and_fits_again_of
from .suite_models import CLASS_TYPES, NUMBER_TYPES, ModelFits, ModelRows, predictions_of
from .text import number_text
from .wording import joined_as_list


INTERACTION_SEGMENTS = "table:interaction-segments"
# Each Validation Leaderboard supplies its own models, regardless of how many slots it shows.
SEGMENT_MODEL_LIMIT = 5
# A time-to-event Target's Segment table, by its part: how long until the event in each.
TIME_TO_EVENT_SEGMENTS = "table:time-to-event-segments"
# The Leads table's columns.
LEAD_COLUMNS = ["segment", "sentence", "error_here", "error_overall", "gap_closed_by_columns",
                "not_passed", "data_problems"]


def segments_and_leads(inputs: StepInputs, *, saved: FitCheckpoints | None = None
                       ) -> StepResult:
    """Segments and Leads, with the best model per Segment."""
    return _for_each_target(inputs, partial(_segments_of_kind, saved=saved))


# --- Segments and Leads -----------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _View:
    """What one best model is chosen for: the whole Target, or one class against the rest.
    `label` is the class, or "" for the whole Target; `actual` each row's Target (0 or 1 for
    a class); `predicted` each compared model's predictions on the same rows; `yes_no` whether
    they are chances of a yes."""

    label: str
    actual: np.ndarray
    predicted: dict[str, np.ndarray]
    yes_no: bool


@dataclass(frozen=True, kw_only=True)
class _PartRows:
    """One part's complete rows, as the Segments read them: `table` holds the Predictors, the
    Grouping columns and the date; `positions` are the rows' positions in the Clean dataset,
    `units` each row's Unit, `periods` each row's date (or None), `time_column` the date's
    name, and `period_columns` the readers of the named columns from Period sets."""

    table: pd.DataFrame
    positions: np.ndarray
    units: np.ndarray
    periods: np.ndarray | None
    time_column: str | None
    period_columns: dict[str, PeriodReader]
    unusual: Segment | None = None


def _segments_of_kind(inputs: StepInputs, target: str, *, saved: FitCheckpoints | None
                      ) -> StepResult:
    """One Target's Segments, read by its kind: by the compared models' misses
    (`_segments_of`), or for a time-to-event Target, by how long until the event happens in
    each (`_time_to_event_segments_of`)."""
    profile = _profile_of(inputs.earlier, target)
    if profile["time_to_event"] is None:
        return _segments_of(inputs, target, saved)
    grouping = _grouping_of(inputs.run_file, profile)
    segments = _time_to_event_segments_of(inputs, profile, VALIDATION, grouping)
    return StepResult(artifacts=[_segment_profile_of(target, grouping, {}, segments.n),
                                 segments], sizes={"K": 1})


def _segments_of(inputs: StepInputs, target: str, saved: FitCheckpoints | None) -> StepResult:
    """Find Segments before limiting their tables and Leads to each Leaderboard's top fits."""
    profile = _persistence_profile(inputs, _profile_of(inputs.earlier, target))
    rows, fits = _rows_and_fits_again_of(inputs, profile, saved)
    validation, grouping, period_columns = _validation_segment_rows_of(inputs, profile, rows)
    setup = artifact_of(inputs.earlier["models"], artifact_id_of(MODELS_PROFILE, target)).data
    discovery = _segment_profile_of(target, grouping, period_columns, len(validation.positions))
    result = StepResult(artifacts=[discovery])
    met = [{"K": max(1, len(rows.classes))}]
    smallest = smallest_difference_of(inputs.run_file["objective"], target)
    for view in inner_parts(target, _segments_part(rows),
                            _views_of(rows, fits, validation.positions)):
        board = _ranked_leaderboard_of(inputs, target, view.label)
        ranked = [name for name in board["model"] if name in view.predicted]
        best = ranked[0]
        kept = set(setup.get("interaction_models", []))
        augmented = [name for name in ranked if name in kept]
        interaction_best = augmented[0] if augmented else None
        discovery_model = best if interaction_best is None else interaction_best
        discovery.data["discovery_models"][view.label] = discovery_model
        found, sample = _found_segments_of(
            validation, view, discovery_model, profile, grouping)
        if sample is not None:
            result.samples.append(sample)
        selected = ranked[:SEGMENT_MODEL_LIMIT]
        discovery.data["compared_models"][view.label] = selected
        compared = {name: view.predicted[name] for name in _models_in_fit_order(view, selected)}
        met.append(segment_sizes_of(found, len(compared)))
        tables = segment_tables_of(found, view.actual, compared, validation.units,
                                   validation.periods, yes_no=view.yes_no, seed=SEED,
                                   level=rows.level, smallest_difference=smallest)
        interaction = _interaction_segments_of(
            setup, view, found, validation, interaction_best, rows.level)
        if interaction is not None:
            result.artifacts.append(interaction)
            if interaction_best in tables:
                tables[interaction_best] = tables[interaction_best].merge(
                    interaction.data, on="segment", how="left")
        result.artifacts.extend(_segment_artifacts(target, view, tables, best, rows.level))
        for name, table in tables.items():
            table_id = artifact_id_of("table:segments", target, view.label, name)
            add_result(result, segment_tests_of(table, table_id, target, name, "Validation"))
        if len(tables) >= 2 and profile["years_of_history"] < YEARS_TO_TEST_PERSISTENCE:
            leads = leads_of(found, tables, validation.table, view.actual,
                             view.predicted[best], validation.units, profile["predictors"],
                             years_of_history=profile["years_of_history"], later_tables=None,
                             seed=SEED, level=rows.level)
            result.artifacts.append(_leads_artifact(profile, view, leads, selected))
    return replace(result, sizes=gathered_sizes(met))


def _grouping_of(run_file: dict[str, object], profile: dict[str, object]) -> list[str]:
    """The Grouping columns the Run file names that aren't also Period columns, and that may
    make Segments of the Target of `profile`."""
    columns = run_file["columns"]
    return [name for name in _segment_columns_of(profile, columns["grouping_columns"])
            if name not in columns["period_columns"]]


def _time_to_event_segments_of(inputs: StepInputs, profile: dict[str, object], part: str,
                               grouping: list[str]) -> ArtifactData:
    """A time-to-event Target's Segments, read by their follow-up rather than a model's
    misses: one for each level of each of `grouping`, on the rows of the `part` part the
    Split didn't leave out (VALIDATION, or CONFIRMATION when the last step reads them again),
    each with how long until its event happens (`segments_survival.segment_table_of`), one row
    per Unit followed, its first of those."""
    target = str(profile["target"])
    level = intervals.confidence_of(inputs.run_file)
    split = open_clean_dataset(inputs.study_folder / profile["dataset"],
                               [PART_COLUMN, LEFT_OUT_COLUMN])
    positions = np.flatnonzero(eligible_part_rows(split, part))
    unit = profile["unit_key"]
    names = [*profile["time_to_event"].values(), *grouping, *([unit] if unit else [])]
    table = pd.DataFrame(_opened_columns(inputs.study_folder, profile, names, positions))
    durations = survival.durations_of(table, profile["time_to_event"], unit=unit)
    found = [(segment.name, segment.kind, segment.positions)
             for segment in naive_segments_of(table, grouping, None)]
    segments = segments_survival.segment_table_of(
        found, durations, event=_event_words_of(profile["time_to_event"]), level=level)
    title = part.capitalize()
    return ArtifactData(
        id=artifact_id_of(TIME_TO_EVENT_SEGMENTS, target, part), kind="table",
        title=f"How long until the event in each {title} Segment of {target}",
        caption=(f"Each Segment of the {title} rows, one for each level of a Grouping column: "
                 "its Units followed, those whose event was seen and those censored at the "
                 "data's end, its median days to the event and its restricted mean days "
                 f"without it in {segments_survival.RESTRICTED_SPAN}, each "
                 f"with its {intervals.level_text(level)} interval."),
        n=len(durations.time), data=segments)


def _validation_segment_rows_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows
                                ) -> tuple[_PartRows, list[str], dict[str, str]]:
    """Open Validation rows with the Grouping, Period and unusual-row marks for discovery."""
    columns = inputs.run_file["columns"]
    periods = _named_period_columns_of(
        inputs.study_folder, profile, _segment_columns_of(profile, columns["period_columns"]))
    grouping = [name for name in _segment_columns_of(profile, columns["grouping_columns"])
                if name not in periods]
    unusual = _unusual_row_numbers(inputs, profile)
    validation = _part_rows_of(inputs.study_folder, profile, rows, VALIDATION,
                               grouping, periods, unusual_rows=unusual)
    return validation, grouping, periods


def _segment_profile_of(target: str, grouping: list[str], period_columns: dict[str, str], n: int
                        ) -> ArtifactData:
    """Record the columns and discovery models Confirmation reuses to form Segments, and
    the models each view's Segment tables were written for, which the Report cites."""
    data: dict[str, object] = {"target": target, "grouping": grouping, "discovery_models": {},
                               "compared_models": {}}
    title = f"The Grouping columns {target}'s Segments read"
    caption = ("The Grouping columns the naive Segments were formed on, which the last step "
               "reads to form them again.")
    if period_columns:
        data["period_columns"] = period_columns
        title = f"The Grouping and Period columns {target}'s Segments read"
        caption = ("The Grouping and Period columns that form the naive Segments. "
                   "The last step reads them again to re-form the Segments it checks.")
    return ArtifactData(id=artifact_id_of(SEGMENTS_PROFILE, target), kind="test result",
                        title=title, caption=caption, n=n, data=data)


def _interaction_segments_of(setup: dict[str, object], view: _View, found: list[Segment],
                             validation: _PartRows, best: str | None, level: float
                             ) -> ArtifactData | None:
    """Compare the best augmented fit with its plain fit in each Segment."""
    if best is None:
        return None
    plain = best.replace(f"({WITH_INTERACTIONS})", "(full)")
    table = interaction_misses_of(found, view.actual, view.predicted[plain],
                                  view.predicted[best], validation.units,
                                  seed=SEED, level=level)
    description = []
    for names in dict.fromkeys(tuple(item["columns"]) for item in setup["interactions"]):
        description.append(joined_as_list(list(names)))
    table["interaction_predictors"] = joined_as_list(description)
    table["interaction_groups"] = len(description)
    target = setup["target"]
    meaning = ""
    if view.yes_no:
        meaning = (" A miss is the absolute difference between the chance of yes "
                   "and the 0/1 answer.")
    return ArtifactData(
        id=artifact_id_of(INTERACTION_SEGMENTS, target, view.label), kind="table",
        title=f"Validation Segment misses with and without interactions for {target}",
        caption=(f"The same Validation rows scored by {plain} and {best}. "
                 "The interval compares the two median misses on paired Unit resamples. "
                 "A Lead marks a measured improvement and at least half of the Segment's "
                 f"excess over the overall median miss going away.{meaning}"),
        n=len(validation.positions), data=table)


def _named_period_columns_of(study_folder: Path, profile: dict[str, object],
                            named: list[str]) -> dict[str, str]:
    """The Period set that supplies each named Period column for this Target."""
    if not named:
        return {}
    held = {}
    for derived in profile["derived_sets"]:
        if is_period_set(derived):
            index = read_column_index(study_folder / derived)
            held.update({entry["name"]: derived for entry in index["columns"]})
    return {name: held[name] for name in named if name in held}


def _part_rows_of(study_folder: Path, profile: dict[str, object], rows: ModelRows,
                  part: str, grouping: list[str], period_columns: dict[str, str], *,
                  unusual_rows: np.ndarray | None = None) -> _PartRows:
    """The complete rows of one part of the Split, with the columns the Segments read."""
    held = _dataset_columns_of(study_folder, profile)
    absent = [name for name in grouping if name not in held]
    if absent:
        refuse(f"The Run file's grouping columns name {', '.join(absent)}, which the Clean "
               f"dataset {profile['dataset']} doesn't hold. Name its columns in "
               "columns.grouping_columns.")
    positions = _part_positions_of(rows, part)
    date = profile["date_column"]
    names = [*profile["predictors"], *grouping]
    if date is not None:
        names.append(date)
    table = pd.DataFrame(_opened_columns(study_folder, profile, names, positions))
    readers = {name: partial(_period_values_at, study_folder / derived, name, positions)
               for name, derived in period_columns.items()}
    units = _units_at(rows, positions)
    periods = None
    if date is not None:
        periods = table[date].to_numpy()
        if not _segment_columns_of(profile, [date]):
            # The rows' order in time still counts, but no Segment is made from the date.
            date = None
    unusual = None
    if unusual_rows is not None:
        unusual = unusual_segment_of(np.flatnonzero(np.isin(positions + 1, unusual_rows)))
    return _PartRows(table=table, positions=positions, units=units, periods=periods,
                     time_column=date, period_columns=readers, unusual=unusual)


def _unusual_row_numbers(inputs: StepInputs, profile: dict[str, object]) -> np.ndarray | None:
    """Read the saved scorer marks for the Target's Clean dataset."""
    step = inputs.earlier.get("unusual_rows_and_drift")
    if step is None:
        return None
    wanted = artifact_id_of(UNUSUAL_ROWS_ID, profile["dataset"])
    for item in step.artifacts:
        if item.id == wanted:
            return item.data["row number"].to_numpy()
    return None


def _period_values_at(folder: Path, name: str, positions: np.ndarray,
                      selected: np.ndarray | None) -> pd.Series:
    """Read the selected positions within a Split part, or the whole part when None."""
    if selected is not None:
        positions = positions[selected]
    return open_clean_dataset(folder, [name])[name].iloc[positions]


def _dataset_columns_of(study_folder: Path, profile: dict[str, object]) -> list[str]:
    """Every column of the Target's Clean dataset and its Derived sets."""
    names = []
    for folder in [profile["dataset"], *profile["derived_sets"]]:
        index = read_column_index(study_folder / folder)
        names += [entry["name"] for entry in index["columns"]]
    return names


def _views_of(rows: ModelRows, fits: ModelFits, positions: np.ndarray) -> list[_View]:
    """What a best model is chosen for, on the rows at `positions`: the whole Target, or for
    a Target of several classes each class against the rest. Every model is compared but the
    90th-percentile quantile regression."""
    predicted = _compared_predictions_of(fits, rows, positions)
    return _views_from_predictions_of(rows, positions, predicted)


def _compared_predictions_of(fits: ModelFits, rows: ModelRows,
                             positions: np.ndarray) -> dict[str, np.ndarray]:
    """Each compared model's predictions on these rows."""
    return {fit.name: predictions_of(fit, rows, positions) for fit in fits.fits
            if fit.row not in NOT_COMPARED_ROWS}


def _segments_part(rows: ModelRows) -> str:
    """What a Progress line of the Segments search counts: each class of a Target of several,
    else the one whole Target."""
    return "Segments for each class" if rows.target_type in CLASS_TYPES else "Segments"


def _views_from_predictions_of(rows: ModelRows, positions: np.ndarray,
                               predicted: dict[str, np.ndarray]) -> list[_View]:
    """The ordinary or per-class views of predictions on a part."""
    actual = rows.values[positions]
    if rows.target_type not in CLASS_TYPES:
        return [_View(label="", actual=actual, predicted=predicted,
                      yes_no=rows.target_type not in NUMBER_TYPES)]
    return _class_views_of(rows, actual, predicted)


def _class_views_of(rows: ModelRows, actual: np.ndarray,
                    predicted: dict[str, np.ndarray]) -> list[_View]:
    """One view for each class of the Target against the rest, from each model's chances of
    every class."""
    views = []
    for code, name in enumerate(rows.classes):
        views.append(_View(label=name, actual=(actual == code).astype(np.float64),
                           predicted={model: chances[:, code]
                                      for model, chances in predicted.items()},
                           yes_no=True))
    return views


def _ranked_leaderboard_of(inputs: StepInputs, target: str, label: str) -> pd.DataFrame:
    """The Validation Leaderboard in rank order, leaving out refused fits without a slot."""
    board = artifact_of(inputs.earlier["models"],
                        artifact_id_of("table:leaderboard", target, label)).data
    return ranked_rows_of(board)


def _models_in_fit_order(view: _View, selected: list[str]) -> list[str]:
    """Keep the original fit order for Segment score ties and the order of shared Leads."""
    return [name for name in view.predicted if name in selected]


def _found_segments_of(validation: _PartRows, view: _View, best: str,
                       profile: dict[str, object],
                       grouping: list[str]) -> tuple[list[Segment], Sample | None]:
    """The Segments of the Validation rows: the naive ones first, then the tree's and the
    scan's on the large misses of the discovery model, then the clusters of the
    measured Predictors, with the sample they were found on."""
    is_large = large_misses_of(view.actual, view.predicted[best])
    columns = [name for name in dict.fromkeys([*profile["predictors"], *grouping])
               if name not in validation.period_columns]
    found = naive_segments_of(validation.table, grouping, validation.time_column,
                              period_columns=validation.period_columns)
    if validation.unusual is not None:
        found.append(validation.unusual)
    if columns:
        found += tree_segments_of(validation.table, columns, is_large, SEED)
        found += scan_segments_of(validation.table, columns, is_large, validation.units)
    measured = [name for name in profile["predictors"]
                if profile["types"][name] in MEASURE_TYPES]
    if not measured:
        return found, None
    clusters, sample = cluster_segments_of(validation.table, measured, SEED)
    return found + clusters, sample


def _segment_artifacts(target: str, view: _View, tables: dict[str, pd.DataFrame],
                       winner: str, level: float) -> list[ArtifactData]:
    """Each model's Segment table, its intervals at confidence `level`, and the best model in
    each Segment, with a caution on the worst-looking Segment of the Leaderboard's `winner`,
    the one Confirmation scores again."""
    whose = _whose_of(target, view.label)
    artifacts = []
    for name, table in tables.items():
        artifacts.append(_table_artifact(
                artifact_id_of("table:segments", target, view.label, name),
                f"Where {name} misses {whose}", table,
                f"{name}'s error measures in each Segment of the Validation "
                f"rows, with {intervals.level_text(level)} intervals resampling whole Units "
                f"(seed {SEED})."))
    best = best_models_of(tables, yes_no=view.yes_no)
    worst = _worst_segment_sentence(tables[winner], winner, whose)
    caution = winners_curse_sentence(tables[winner])
    compared = joined_as_list(list(tables))
    artifacts.append(_table_artifact(
            artifact_id_of(BEST_MODELS_PREFIX, target, view.label),
            f"The best model of {whose} by unweighted Segment scores", best,
            " ".join([f"The overall row and each ranked Segment use unweighted Validation "
                      f"scores from the models with Segment tables ({compared}).",
                      worst, caution]).strip()))
    return artifacts


def _worst_segment_sentence(table: pd.DataFrame, winner: str, whose: str) -> str:
    """Which Segment is the worst-looking and by which model, from the Validation Segment
    `table` of the Leaderboard's `winner` for `whose`, the Target or one class of it
    (`_whose_of`): the Segments page and Confirmation both say it, so they name one Segment.
    Empty where none is ranked."""
    worst = table.loc[table["worst_looking"], "segment"]
    if worst.empty:
        return ""
    return (f"The Segment that looked worst for {whose} on Validation is {worst.iloc[0]}, by "
            f"the scores of {winner}. That model's scores are read here because it is first on "
            "the Validation Leaderboard and Confirmation scores its Segments again. Another "
            "model can miss a different Segment most.")


def _leads_artifact(profile: dict[str, object], view: _View, leads: list[Lead],
                    compared: list[str]) -> ArtifactData:
    """The shared Leads and the models they cover, with `compared` in Validation rank order."""
    target = str(profile["target"])
    units = str(profile["units"])
    rows = []
    for lead in leads:
        rows.append({"segment": lead.segment,
                     "sentence": lead_sentence_of(
                         lead, _in_units(lead.error_here, target, units, view.yes_no),
                         _in_units(lead.error_overall, target, units, view.yes_no),
                         models_with_tables=len(compared)),
                     "error_here": lead.error_here, "error_overall": lead.error_overall,
                     "gap_closed_by_columns": lead.gap_closed_by_columns,
                     "not_passed": "; ".join(lead.not_passed),
                     "data_problems": " ".join(lead.data_problems)})
    whose = _whose_of(target, view.label)
    persistence = ""
    if profile["years_of_history"] >= YEARS_TO_TEST_PERSISTENCE:
        persistence = " The same models were checked on Confirmation."
    return _table_artifact(
            artifact_id_of("table:leads", target, view.label), f"Leads for {whose}",
            pd.DataFrame(rows, columns=LEAD_COLUMNS),
            f"Segments where each model with a Segment table ({joined_as_list(compared)}) "
            f"misses {whose} by more than overall on Validation.{persistence} The errors "
            f"shown are for {compared[0]}, first on the Validation Leaderboard. "
            "Each Lead names the checks it didn't pass. "
            f"{GAP_CLOSED_WORDS}")


def _in_units(value: float, target: str, units: str, yes_no: bool) -> str:
    """A miss written in the Target's `units`, as the Run file names them, such as "41.2
    dollars"; where it names none, by the Target's name, "41.2 in order_value's units"; for a
    yes/no Target, as a chance."""
    number = number_text(value)
    if yes_no:
        return f"{number} in chance of a yes"
    if units != "":
        return f"{number} {units}"
    return f"{number} in {target}'s units"
