"""periods' steps, in the order its Workflow (`workflows`) lists them: each a plain function
from `StepInputs` to `StepResult` that writes nothing; the runner writes what it returns, the
Derived set included.

**What periods searches.** A search is one Clean dataset, along one of its date columns (the
Run file's `columns.period_columns`), from one Target's Predictors: on every row, and on the
rows of each named Segment apart, each group of a Grouping column the Run file names, such as
"site = north". A Segment no Run file names is never searched. The search reads
the date and the Predictors only, never a Target. It finds Periods in the data. A Period may
also be named by the person, or left out, and need not be seasonal. By default a
dataset is one Period.

1. `run_plan_proposal` is the Run plan, `run_plan.run_plan_result`.
2. `dated_clean_dataset` opens each Clean dataset (with each Derived set made from it that
   the Run file names), lists every search in its `plan:period-searches` Artifact, which the
   later steps read to find them again, and makes the naive Grouping column × week grid: each
   group's rows week by week, and its Leads, from the always-run models of each Target scored
   on the Validation part (`leads.leads_of`).
3. `weekly_distances` measures how far apart each week's Predictors are distributed
   (`period_search.distances_of`), keeps each week's quantile bands, and charts each measured,
   counted or yes/no Predictor week by week (control charts, a measure as each week's mean
   on an I-MR chart, `MEASURED_CHARTS`).
4. `found_periods` finds the Periods along the timeline, recurring from year to year, and
   (at day grain) by day of the week (`period_search`).
5. `held_out_tests` tests them (`period_tests`): the timeline's by the block permutation test
   that re-runs the search, the gate to one Period; recurring ones on a held-out year,
   proposed only where the timeline's test kept Periods; day groups on held-out weeks; and
   measures the in-sample effects of the Periods kept.
6. `period_column_proposal` proposes a Period column for each kept search (a Decision); once
   accepted, it hands the runner a Derived set, `periods-<dataset>-<n>`, row for row with its
   Clean dataset, and shows each Target per Period, only then.

Steps 2 to 5 add to the run log what each searched, found, kept and left out
(`steps_periods_run_log`).
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import intervals, leads, period_search, period_tests, segments, suite_models
from .artifacts import artifact_id_of, artifact_of, json_number_of
from .cache import read_column_index
from .charts_findings import CONTROL_CHART_WORDS, no_value_sentence
from .checkpoints import inner_part
from .clean_dataset import eligible_part_rows, open_clean_dataset
from .run_log.lineage import decision_in, read_lineage, stands
from .paths import RUN_FILE, derived_set_names
from .records import (
    ArtifactData,
    ChangeRecord,
    Claim,
    DerivedSetToWrite,
    LedgerEntry,
    LogRow,
    Proposal,
    StepInputs,
    StepResult,
)
from .refusals import refuse
from .run_file import read_run_file, smallest_difference_of
from .run_plan import LEADS_MODEL_TYPES, PERIOD_SET_KIND, column_types_of
from .run_plan import run_plan_result, unit_keys_of
from .run_summary import MODEL_FITS, gathered_sizes, model_sizes_of, segment_sizes_of
from .steps_explore_run_log import log_clean_datasets, log_columns_read, log_versions
from .steps_periods_run_log import (
    LeadBasis, lead_basis_of, log_changes, log_leads, log_leads_not_sought, log_not_searched,
    log_period_count, log_search_chart, log_searches, log_test,
)
from .steps_prepare import LEFT_OUT_COLUMN
from .suite_control_charts import (
    CHARTS, ControlChart, chart_of_weeks, charts_for, day_count_columns_of, i_mr_chart_of_means,
    missing_weeks_sentence,
)
from .suite_tests import ledger_id_of
from .period_search import (MISSING_DAY, OUTSIDE, PeriodSearch, TimeTable, days_of,
                            id_name_of_parts, percentile_column_of, searches_of,
                            timeline_period_column)
from .period_tests import PeriodEffect
from .text import duration_text, number_text, p_value_text, percent_text
from .wording import count_of

# The seed of every test and model fit periods makes, stated wherever it is used.
SEED = 2026
# The list of every search, its id `period_search`'s, which reads it back.
SEARCHES_ID = period_search.SEARCHES_ID
DATED_DATA_ID = "table:dated-data"
PERIOD_COLUMNS_ID = "table:period-columns"
PROPOSAL_STEP = "period_column_proposal"
# The charts a measured Predictor takes (`charts_for`), each drawn instead as each week's mean
# on an I-MR chart, its limits from the spread between weeks: an X-bar chart's come from the
# spread within weeks, which many rows a week make so narrow that, wherever weeks differ, most
# weeks fall outside them.
MEASURED_CHARTS = ("i_mr", "xbar_r", "xbar_s")
# The quantiles each measured Predictor's weekly band shows, from the 100 stored a week.
BAND_QUANTILES = (0.05, 0.25, 0.5, 0.75, 0.95)
# Each kind of Period column, by the start of its name.
COLUMN_STARTS = {"timeline": "period", "recurring": "recurring_period",
                 "day_group": "day_group"}
# The type of a yes or no Target, whose misses are read as how far each row's chance of a yes
# lies from its 0 or 1. Leads are found for the types `run_plan.LEADS_MODEL_TYPES` lists.
YES_NO_TARGETS = ("boolean",)
# Each kind of Period column in a Proposal's words: what it gives each row, from what, and
# which rows it leaves "outside".
KIND_WORDS = {
    "timeline": ("Period", "its date",
                 'A date outside the weeks searched, or missing, is "outside".'),
    "recurring": ("Period", "its date's ISO week (weeks start on Monday), in any year",
                  'A missing date is "outside".'),
    "day_group": ("group", "its date's day of the week", 'A missing date is "outside".')}
DAYS_IN_A_YEAR = 365.25
# What accepting a recurring Period column seen in only two years means, said in its Proposal.
EXPLORATORY_COLUMN_WORDS = (
    "Seen in only two years, these Periods were never tested on a year they weren't found on, "
    "so they are exploratory only: accepting writes the column all the same, for a later run "
    "to compare its Targets across, but nothing that run finds by this column is a primary "
    "finding, an answer to the Objective.")
# Why a search whose timeline test kept no Period proposes no recurring Period either: its
# rows are one Period, the default, and a recurring Period is Periods along the same timeline.
NO_TIMELINE_PERIOD_WORDS = (
    "No recurring Period is proposed, though: the block permutation test along the timeline "
    "kept no Period here, so these rows are taken as one Period, recurring or not.")


@dataclass(frozen=True, kw_only=True)
class _Dataset:
    """One Clean dataset, opened: its folder's name; the Derived sets made from it that the
    Run file names; its columns and theirs, mapped from their files; each column's type; its
    rows; and its Unit key, as prepare marked it, or None."""

    name: str
    derived_sets: list[str]
    columns: dict[str, pd.Series]
    types: dict[str, str]
    rows: int
    unit_key: str | None


def _no_rows() -> np.ndarray:
    """No row positions: what a Target without Leads holds."""
    return np.empty(0, dtype=np.int64)


@dataclass(frozen=True, kw_only=True)
class _Misses:
    """What a Target's Leads read: its always-run models' predictions for the complete
    Validation rows, at `positions` among the Clean dataset's rows; each row's Target
    (`actual`) and Unit; whether it is a yes or no; and the models' names, the first the
    baseline. `why_none` says why there are none, where there are none. `sizes` are the
    sizes the models met (`run_summary.model_sizes_of`), empty where none was fitted."""

    positions: np.ndarray = field(default_factory=_no_rows)
    actual: np.ndarray = field(default_factory=_no_rows)
    units: np.ndarray = field(default_factory=_no_rows)
    predicted: dict[str, np.ndarray] = field(default_factory=dict)
    yes_no: bool = False
    why_none: str = ""
    sizes: dict[str, float] = field(default_factory=dict)


# --- The steps --------------------------------------------------------------------------------


def run_plan_proposal(inputs: StepInputs) -> StepResult:
    """The Run plan (a Decision); no later step runs before its Decision."""
    return run_plan_result(inputs, "periods")


def dated_clean_dataset(inputs: StepInputs) -> StepResult:
    """Open each dated Clean dataset the Run file names, list every search (each Target's
    Predictors along each date column, on every row and in each named Segment apart), and
    make the naive Grouping column × week grid: each group's rows week by week, and its
    Leads. Refused without a Clean dataset or a date column to search along (the Run file
    itself refuses a Target offered no Predictor)."""
    run_file = inputs.run_file
    if len(run_file["inputs"]["clean_datasets"]) == 0:
        refuse("This periods run names no Clean dataset, so there is nothing to search. Name "
               'one in the Run file\'s inputs.clean_datasets, such as "clean-orders-3", and '
               "call run.go() again.")
    targets = run_file["objective"]["targets"]
    result = StepResult()
    log_clean_datasets(result.log_rows, inputs)
    searches = []
    read_rows = []
    met: list[dict[str, float]] = [{**dict.fromkeys(MODEL_FITS, 0), "compared_fits": 0}]
    for name in run_file["inputs"]["clean_datasets"]:
        dataset = _opened_dataset(inputs.study_folder, name, run_file["inputs"]["derived_sets"])
        dates = _date_columns_of(dataset, run_file["columns"]["period_columns"])
        grouping = [column for column in run_file["columns"]["grouping_columns"]
                    if column in dataset.columns]
        searches += _searches_in(dataset, dates, targets, grouping)
        read_rows += [_dated_row(dataset, date) for date in dates]
        for date in dates:
            result.artifacts.extend(_grid_artifact(dataset, date, column)
                                    for column in grouping)
        years = _years_of_history(dataset.columns, dates)
        met += _add_leads(result, dataset, run_file["objective"], grouping, years,
                          intervals.confidence_of(run_file))
        for target in targets:
            log_columns_read(result.log_rows, inputs.study_folder / name,
                             [str(target["target"])],
                             _why_read(dataset, target, dates, grouping))
    log_versions(result.log_rows, [str(target["target"]) for target in targets])
    log_searches(result.log_rows, searches)
    result.artifacts[:0] = [_searches_artifact(_with_unique_stems(searches)),
                            _dated_data_artifact(read_rows)]
    return replace(result, sizes=gathered_sizes(met))


def weekly_distances(inputs: StepInputs) -> StepResult:
    """For each search, how far apart every two weeks' Predictors are distributed (days at
    day grain), the summed Wasserstein distance, and each week's quantile bands and level
    shares; and, on every row of each dataset, a control chart of each measured, counted or
    yes/no Predictor, week by week."""
    grain = inputs.run_file["periods"]["grain"]
    artifacts = []
    log: list[LogRow] = []
    charted = set()
    searches = searches_of(inputs.earlier)
    met = []
    for search in searches:
        table = _time_table_of(inputs.study_folder, search, grain)
        met.append(_table_sizes_of(table))
        artifacts += [_distances_artifact(search, table), _bands_artifact(search, table)]
        along = (search.clean_dataset, search.date_column)
        if search.segment is None:
            for predictor in search.predictors:
                if (*along, predictor) not in charted:
                    charted.add((*along, predictor))
                    for table, chart in _control_charts_of(inputs.study_folder, search,
                                                           predictor):
                        artifacts.append(table)
                        log_search_chart(log, search, predictor, chart, table.id)
    return StepResult(artifacts=artifacts, log_rows=log,
                      sizes=gathered_sizes(met) | {"searches": len(searches)})


def found_periods(inputs: StepInputs) -> StepResult:
    """For each search: the Periods along the timeline (`period_search.timeline_periods`),
    every count's cost and boundaries, how many at the cost curve's bend, the runner-up and
    the modified BIC's marker; the Periods that recur from year to year, week by week; and,
    at day grain, the groups of days of the week. A search with too few weeks to search is
    listed as not searched."""
    grain = inputs.run_file["periods"]["grain"]
    artifacts = []
    log: list[LogRow] = []
    met = []
    for search in searches_of(inputs.earlier):
        table = _time_table_of(inputs.study_folder, search, grain)
        why_not = _too_short_sentence(table)
        if why_not != "":
            log_not_searched(log, search, table, why_not)
            continue
        found = period_search.timeline_periods(table)
        artifacts.append(_search_artifact(search, table, found))
        log_period_count(log, search, table, found, artifacts[-1].id)
        weekly = _weekly_table_of(inputs.study_folder, search, table)
        recurring = period_search.recurring_periods(weekly)
        artifacts.append(_recurring_artifact(search, weekly, recurring))
        if grain == "day":
            artifacts.append(_day_groups_artifact(search, table,
                                                  period_search.day_of_week_groups(table)))
        met.append({"W": len(table.starts), "years": len(recurring.years)})
    return StepResult(artifacts=artifacts, log_rows=log,
                      sizes=gathered_sizes(met) | {"searches": len(met)})


def held_out_tests(inputs: StepInputs) -> StepResult:
    """Test each search's Periods (`period_tests`): the timeline's by the block permutation
    test that re-runs the search, which keeps them or takes the data as one Period, with the
    in-sample effects of those kept; recurring Periods on a held-out year, proposed only
    where the timeline's test kept Periods; and, at day grain, day-of-week groups on held-out
    weeks. Each test is a claim and a Test ledger entry, judged at the run's confidence
    level. Each search's tests are one line inside the step's piece."""
    grain = inputs.run_file["periods"]["grain"]
    level = intervals.confidence_of(inputs.run_file)
    result = StepResult()
    met = []
    searches = searches_of(inputs.earlier)
    for k, search in enumerate(searches, start=1):
        table = _time_table_of(inputs.study_folder, search, grain)
        if _too_short_sentence(table) != "":
            continue
        met.append(_table_sizes_of(table))
        with inner_part(search.target, "Periods tested", k, len(searches)):
            found = period_search.timeline_periods(table)
            _add_timeline_test(result, search, table, found, level)
            timeline_kept = artifact_of(result, _timeline_id(search)).data["kept"]
            weekly = _weekly_table_of(inputs.study_folder, search, table)
            _add_recurring_test(result, search, weekly, timeline_kept, level)
            if grain == "day":
                _add_day_groups_test(result, search, table, level)
    return replace(result, sizes=gathered_sizes(met) | {"searches": len(met)})


def period_column_proposal(inputs: StepInputs) -> StepResult:
    """Propose a Period column (a Decision) for each search whose Periods its tests kept: the
    timeline Periods, the recurring ones, and the day-of-week groups, each its own column. Once
    a Decision accepts one, put it in `inputs.columns` with its change record, show each
    Target per Period (only now, after the Periods were found from the Predictors alone),
    and hand the runner one Derived set for each Clean dataset, row for row with it."""
    decisions = inputs.run_file["decisions"]
    result = StepResult(sizes={"searches": len(searches_of(inputs.earlier))})
    summary_rows = []
    accepted: dict[str, list[str]] = {}
    for search in searches_of(inputs.earlier):
        proposed = []
        for proposal, column in _proposals_of(inputs, search):
            result.proposals.append(proposal)
            proposed.append(column.name)
            if _is_accepted(proposal.id, decisions):
                inputs.columns[column.name] = column
                tested = artifact_of(inputs.earlier["held_out_tests"], proposal.artifact_ids[0])
                result.change_records.append(_change_record(proposal, search, tested))
                result.artifacts.append(_targets_artifact(inputs.study_folder, search, column))
                accepted.setdefault(search.clean_dataset, []).append(column.name)
        summary_rows.append(_summary_row(inputs.earlier, search, proposed))
    names = derived_set_names(inputs.study_folder, PERIOD_SET_KIND, list(accepted))
    result.study_items.extend(DerivedSetToWrite(name=names[dataset], clean_dataset=dataset,
                                                columns=columns)
                              for dataset, columns in accepted.items())
    result.artifacts.append(_summary_artifact(summary_rows))
    if len(result.proposals) == 0:
        result.claims.append(Claim(
            text="No Period column is proposed: every search here takes its data as one "
                 "Period, so this run writes no Derived set.",
            n=sum(row["rows"] for row in summary_rows), primary=False,
            citations=[PERIOD_COLUMNS_ID], guide_entries=["block-permutation-test"]))
    return result


# --- What the run reads -----------------------------------------------------------------------


def _opened_dataset(study_folder: Path, name: str, derived_sets: list[str]) -> _Dataset:
    """The Clean dataset `name`, opened, with the columns of each of `derived_sets` made from
    it, and its Unit key."""
    folder = study_folder / name
    columns = open_clean_dataset(folder)
    types = column_types_of(read_column_index(folder))
    made_from_it = []
    for derived in derived_sets:
        if read_column_index(study_folder / derived).get("clean_dataset") == name:
            made_from_it.append(derived)
            columns.update(open_clean_dataset(study_folder / derived))
            types.update(column_types_of(read_column_index(study_folder / derived)))
    held_keys = [key for key in unit_keys_of(read_run_file(folder / RUN_FILE))
                 if key in columns]
    unit_key = None
    if len(held_keys) > 0:
        unit_key = held_keys[0]
    return _Dataset(name=name, derived_sets=made_from_it, columns=columns, types=types,
                    rows=read_column_index(folder)["rows"], unit_key=unit_key)


def _why_read(dataset: _Dataset, target: dict[str, object], dates: list[str],
              grouping: list[str]) -> dict[str, str]:
    """Why periods reads each column of `dataset` for one `target`, as a sentence."""
    reasons = {}
    if dataset.unit_key is not None and grouping:
        reasons[dataset.unit_key] = ("It is the Unit key. A Lead's intervals draw whole Units "
                                     "again.")
    if grouping:
        reasons[str(target["target"])] = ("It is the Target. Only the models that look for "
                                          "Leads read it, never a search.")
    reasons |= dict.fromkeys(grouping, "Each of its groups is searched apart, and can be a "
                                       "Lead.")
    reasons |= dict.fromkeys(target["predictors"], "The Periods are found from it.")
    reasons |= dict.fromkeys(dates, "The Periods are searched for along it.")
    reasons.setdefault(str(target["target"]), "It is the Target. No search reads it.")
    return {name: reason for name, reason in reasons.items() if name in dataset.columns}


def _date_columns_of(dataset: _Dataset, period_columns: list[str]) -> list[str]:
    """The Period columns of `dataset` periods searches along: its dates. Refused when it
    holds none, or holds one that isn't a date."""
    held = [column for column in period_columns if column in dataset.columns]
    for column in held:
        if dataset.types[column] not in ("date", "timestamp"):
            refuse(f"{column} is a Period column in the Run file, and periods searches along a "
                   f"date: {column} is typed {dataset.types[column]}. A Period column from "
                   "a Derived set is read by explore and effects; name a date column in "
                   "columns.period_columns for periods.")
    if len(held) == 0:
        dates = [name for name, kind in dataset.types.items() if kind in ("date", "timestamp")]
        such_as = "none"
        if len(dates) > 0:
            such_as = ", ".join(dates)
        refuse(f"periods finds Periods along a date column, and the Run file's "
               f"columns.period_columns names none of {dataset.name}'s (its dates: "
               f"{such_as}). Name one there, and call run.go() again.")
    return held


def _searches_in(dataset: _Dataset, dates: list[str], targets: list[dict[str, object]],
                 grouping: list[str]) -> list[PeriodSearch]:
    """Every search in `dataset`: each Target's Predictors along each date column, on every
    row, then in each named Segment (each group of each Grouping column) apart."""
    named = {column: _named_segments_of(dataset, column) for column in grouping}
    searches = []
    for date in dates:
        for target in targets:
            searches.append(_search_of(dataset, date, target, None, None))
            for column in grouping:
                searches += [_search_of(dataset, date, target, column, segment)
                             for segment in named[column]]
    return searches


def _named_segments_of(dataset: _Dataset, column: str) -> list[segments.Segment]:
    """The named Segments of a Grouping column: one for each of its values, over every row,
    named as `segments.naive_segments_of` names them, such as "site = north"."""
    table = pd.DataFrame({column: dataset.columns[column]})
    return segments.naive_segments_of(table, [column], None)


def _search_of(dataset: _Dataset, date: str, target: dict[str, object], column: str | None,
               segment: segments.Segment | None) -> PeriodSearch:
    """One search, as the later steps read it: where, from which Predictors, on which rows."""
    parts = [dataset.name, date, str(target["target"])]
    stem = parts[2]
    segment_name = None
    rows = dataset.rows
    if segment is not None:
        segment_name = segment.name
        parts.append(segment.name)
        stem += f"_{column}_{segment.name.removeprefix(f'{column} = ')}"
        rows = len(segment.rows)
    predictors = list(target["predictors"])
    return PeriodSearch(key=id_name_of_parts(*parts), clean_dataset=dataset.name,
                   derived_sets=dataset.derived_sets, date_column=date, target=parts[2],
                   predictors=predictors,
                   types={name: dataset.types[name] for name in predictors},
                   grouping_column=column, segment=segment_name, rows=rows,
                   column_stem=_column_name_part(stem))


def _with_unique_stems(searches: list[PeriodSearch]) -> list[PeriodSearch]:
    """`searches`, each column stem followed by its date column where two searches of one
    Clean dataset would otherwise name their columns alike."""
    seen: dict[tuple[str, str], int] = {}
    for search in searches:
        stem = (search.clean_dataset, search.column_stem)
        seen[stem] = seen.get(stem, 0) + 1
    unique = []
    for search in searches:
        if seen[(search.clean_dataset, search.column_stem)] > 1:
            date = _column_name_part(search.date_column)
            search = replace(search, column_stem=f"{search.column_stem}_{date}")
        unique.append(search)
    return unique


def _column_name_part(text: str) -> str:
    """`text` as part of a Period column's name: each run of anything but letters, digits and
    `_` made one `_`, and none at either end."""
    return re.sub(r"\W+", "_", text).strip("_")


def _search_columns(study_folder: Path, search: PeriodSearch,
                    names: list[str]) -> dict[str, pd.Series]:
    """The columns `names` of a search's Clean dataset and its Derived sets, on the search's
    rows only: every row, or its named Segment's."""
    wanted = list(dict.fromkeys([*names, search.grouping_column]))
    columns: dict[str, pd.Series] = {}
    for folder in [search.clean_dataset, *search.derived_sets]:
        columns.update(open_clean_dataset(study_folder / folder, wanted))
    if search.segment is None:
        return {name: columns[name] for name in names}
    rows = _segment_rows(columns[search.grouping_column], search)
    return {name: columns[name].iloc[rows].reset_index(drop=True) for name in names}


def _segment_rows(values: pd.Series, search: PeriodSearch) -> np.ndarray:
    """The rows of the search's named Segment among `values`, its Grouping column."""
    table = pd.DataFrame({search.grouping_column: values})
    for segment in segments.naive_segments_of(table, [search.grouping_column], None):
        if segment.name == search.segment:
            return segment.rows
    refuse(f"{search.segment} is no longer among the rows of {search.clean_dataset}. "
           "Delete the run's checkpoints folder, and call run.go() again.")


def _time_table_of(study_folder: Path, search: PeriodSearch,
                   grain: str) -> period_search.TimeTable:
    """The search's time table at `grain`: its Predictors week by week (or day by day)."""
    names = [search.date_column, *search.predictors]
    columns = _search_columns(study_folder, search, names)
    return period_search.time_table(columns, search.date_column, search.predictors,
                                    grain=grain)


def _table_sizes_of(table: period_search.TimeTable) -> dict[str, float]:
    """The sizes of a search's time table `table`: its time steps (`W`), what it compares
    step by step (`series`: each measure, and each level of each category), and the
    measures among its Predictors (`p_m`)."""
    series = sum(len(table.levels.get(name, [name])) for name in table.predictors)
    return {"W": len(table.starts), "series": series, "p_m": len(table.quantiles)}


def _weekly_table_of(study_folder: Path, search: PeriodSearch,
                     table: period_search.TimeTable) -> period_search.TimeTable:
    """The search's weekly time table, which recurring Periods read: `table` itself at week
    grain."""
    if table.grain == "week":
        return table
    return _time_table_of(study_folder, search, "week")


def _too_short_sentence(table: period_search.TimeTable) -> str:
    """Why a search isn't searched, too few weeks (or days) for the cost curve to show a
    bend; empty where it is."""
    fewest = 3 * period_search.shortest_steps(table.grain)
    if len(table.starts) >= fewest:
        return ""
    return (f"Not searched: finding Periods needs at least {count_of(fewest, table.grain)} "
            f"with rows, three of the shortest Period, and these rows have "
            f"{len(table.starts)}, so they are taken as one Period.")


def _where(search: PeriodSearch) -> str:
    """Where a search looked, in words: "In clean-orders-3, along order_date, from
    revenue's Predictors (staff, site), at site = north"."""
    words = (f"In {search.clean_dataset}, along {search.date_column}, from "
             f"{search.target}'s Predictors ({', '.join(search.predictors)})")
    if search.segment is not None:
        words += f", at {search.segment}"
    return words


def _day_text(day: int) -> str:
    """A day number as a date, such as 2024-01-01."""
    return str(np.datetime64(int(day), "D"))


# --- Step 2: the dated data, the searches and the grid ---------------------------------------


def _dated_row(dataset: _Dataset, date: str) -> dict[str, object]:
    """What one date column of a Clean dataset holds: its rows, those with a date, and the
    first and last date."""
    days = period_search.days_of(dataset.columns[date], date)
    dated = days[days != MISSING_DAY]
    first = None
    last = None
    if len(dated) > 0:
        first, last = _day_text(dated.min()), _day_text(dated.max())
    return {"clean_dataset": dataset.name, "date_column": date, "rows": dataset.rows,
            "rows_with_a_date": len(dated), "first_date": first, "last_date": last}


def _dated_data_artifact(rows: list[dict[str, object]]) -> ArtifactData:
    """Step 2's table of each Clean dataset's date columns read."""
    return ArtifactData(
        id=DATED_DATA_ID, kind="table", title="The dated data read",
        caption="Each Clean dataset the run reads, by each date column it searches along: its "
                "rows, those with a date, and its first and last date.",
        n=sum(row["rows"] for row in rows), data=pd.DataFrame(rows))


def _searches_artifact(searches: list[PeriodSearch]) -> ArtifactData:
    """Step 2's list of every search, which the later steps read."""
    return ArtifactData(
        id=SEARCHES_ID, kind="test result", title="Every search for Periods",
        caption="Each search for Periods this run makes: a Clean dataset, a date column to "
                "search along, a Target whose Predictors (never the Target itself) the "
                "Periods are found from, and its rows: every row, or one named Segment's, a "
                "group of a Grouping column the Run file names. No other Segment is searched.",
        n=sum(search.rows for search in searches if search.segment is None),
        data={"searches": [asdict(search) for search in searches]})


def _years_of_history(columns: dict[str, pd.Series], dates: list[str]) -> float:
    """The years of history the data holds: the longest span of its `dates`, the date columns
    searched."""
    spans = []
    for date in dates:
        days = days_of(columns[date], date)
        dated = days[days != MISSING_DAY]
        if len(dated) > 0:
            spans.append((dated.max() - dated.min() + 1) / DAYS_IN_A_YEAR)
    return float(max(spans, default=0.0))


def _grid_artifact(dataset: _Dataset, date: str, column: str) -> ArtifactData:
    """The naive Grouping column × week grid: each group's rows in each week (Monday first),
    in all and among the Validation rows the Split didn't leave out, which its Leads are
    measured on, and its Units where there is a Unit key."""
    days = period_search.days_of(dataset.columns[date], date)
    dated = days != MISSING_DAY
    groups = _named_segments_of(dataset, column)
    group_of_row = np.full(dataset.rows, -1)
    for code, segment in enumerate(groups):
        group_of_row[segment.rows] = code
    weeks, week_of_row = np.unique(period_search.mondays_of(days[dated]),
                                     return_inverse=True)
    cell = group_of_row[dated] * len(weeks) + week_of_row
    size = len(groups) * len(weeks)
    rows = np.bincount(cell, minlength=size)
    in_validation = eligible_part_rows(dataset.columns, "validation")[dated]
    validation_rows = np.bincount(cell, weights=in_validation, minlength=size)
    table = pd.DataFrame({
        "group": np.repeat([segment.name.removeprefix(f"{column} = ") for segment in groups],
                           len(weeks)),
        "week": np.tile([_day_text(week) for week in weeks], len(groups)),
        "rows": rows, "validation_rows": validation_rows.astype(np.int64)})
    if dataset.unit_key is not None:
        units = pd.factorize(dataset.columns[dataset.unit_key])[0][dated]
        pairs = np.unique(np.column_stack([cell, units])[units >= 0], axis=0)
        table["units"] = np.bincount(pairs[:, 0], minlength=size)
    table = table[table["rows"] > 0].reset_index(drop=True)
    return ArtifactData(
        id=artifact_id_of("table:grid", dataset.name, date, column), kind="table",
        title=f"Each {column} week by week",
        caption=f"Each group of the Grouping column {column}, week by week along {date} (weeks "
                "start on Monday): its rows, those in the Validation part that the Split "
                "didn't leave out (where its Leads are measured), and its Units where the data "
                "has a Unit key. A week with no "
                f"rows of a group is left out, and so are the "
                f"{count_of(int((~dated).sum()), 'row')} with no date.",
        n=int(dated.sum()), data=table)


def _add_leads(result: StepResult, dataset: _Dataset, objective: dict[str, object],
               grouping: list[str], years: float, level: float) -> list[dict[str, float]]:
    """Add to `result` each of the `objective`'s Targets' Leads by each Grouping column: the
    groups where every always-run model misses measurably more, on the Validation part, at
    confidence `level`.
    Gives the sizes each Target's models and each Grouping column's Segments met."""
    met: list[dict[str, float]] = []
    if len(grouping) == 0:
        return met
    for target in objective["targets"]:
        misses = _misses_of(dataset, str(target["target"]), list(target["predictors"]),
                            level)
        met.append(misses.sizes)
        for column in grouping:
            met.append(_add_column_leads(result, dataset, target, column, misses, years,
                                         level, smallest_difference_of(
                                             objective, str(target["target"]))))
    return met


def _misses_of(dataset: _Dataset, target: str, predictors: list[str],
               level: float) -> _Misses:
    """The always-run models of `target` fitted on the Training part from `predictors`, and
    their predictions for the complete Validation rows, the rows the Split left out
    (`split_left_out`, where the Clean dataset has it) taken out, as explore's models take
    them out; or why there are none."""
    target_type = dataset.types[target]
    if target_type not in LEADS_MODEL_TYPES:
        return _Misses(why_none=f"Leads are found for a Target that is a number or a yes or "
                                f"no, and {target} is typed {target_type}.")
    left_out = None
    if LEFT_OUT_COLUMN in dataset.columns:
        left_out = LEFT_OUT_COLUMN
    rows = suite_models.model_rows_of(dataset.columns, target, target_type,
                                      {"full": predictors}, unit_key=dataset.unit_key,
                                      seed=SEED, level=level, left_out=left_out)
    fits = suite_models.fitted_models_of(rows).fits
    positions = np.flatnonzero(rows.part == suite_models.VALIDATION)
    sizes = model_sizes_of(rows, fits)
    if len(fits) < 2 or len(positions) == 0:
        return _Misses(why_none=f"Leads need at least two models of {target} scored on "
                                f"complete Validation rows; this data gives "
                                f"{count_of(len(fits), 'model')} and "
                                f"{count_of(len(positions), 'such row')}.", sizes=sizes)
    units = positions
    if rows.units is not None:
        units = rows.units[positions]
    predicted = {fit.name: suite_models.predictions_of(fit, rows, positions) for fit in fits}
    return _Misses(positions=positions, actual=rows.values[positions], units=units,
                   predicted=predicted, yes_no=target_type in YES_NO_TARGETS, sizes=sizes)


def _add_column_leads(result: StepResult, dataset: _Dataset, target: dict[str, object],
                      column: str, misses: _Misses, years: float,
                      level: float, smallest_difference: float | None) -> dict[str, float]:
    """Add to `result` the Leads of one Target among the groups of one Grouping column: each
    model's misses in each group, the Leads table, a claim for each Lead and a Test ledger
    entry for each group each model ranks, each interval and test at confidence `level`, each
    group marked against the Objective's `smallest_difference`. Gives the sizes its Segments
    met (`run_summary.segment_sizes_of`), none where there are no misses to compare."""
    name = id_name_of_parts(dataset.name, str(target["target"]), column)
    leads_id = artifact_id_of("table:leads", name)
    found: list[tuple[leads.Lead, LeadBasis]] = []
    sentence = misses.why_none
    rows_of: dict[str, int] = {}
    tables: dict[str, pd.DataFrame] = {}
    sizes: dict[str, float] = {}
    if sentence == "":
        predictors = list(target["predictors"])
        validation = pd.DataFrame({
            name_here: dataset.columns[name_here].iloc[misses.positions].reset_index(drop=True)
            for name_here in dict.fromkeys([*predictors, column])})
        named = segments.naive_segments_of(validation, [column], None)
        rows_of = {segment.name: len(segment.rows) for segment in named}
        sizes = segment_sizes_of(named, len(misses.predicted))
        tables = {model: segments.segment_table_of(named, misses.actual, predicted,
                                                   misses.units, None, yes_no=misses.yes_no,
                                                   seed=SEED, level=level,
                                                   smallest_difference=smallest_difference)
                  for model, predicted in misses.predicted.items()}
        best = segments.best_models_of(tables, yes_no=misses.yes_no)
        overall = str(best.loc[best["segment"] == "overall", "best_model"].iloc[0])
        result.artifacts.append(_misses_artifact(name, column, overall, tables[overall],
                                                 level))
        result.ledger_entries.extend(_segment_ledger_entries(tables, target, column,
                                                             leads_id))
        sentence = _no_lead_sentence(years)
        if sentence == "":
            found = [(lead, lead_basis_of(lead.segment, tables, overall, level))
                     for lead in leads.leads_of(
                         named, tables, validation, misses.actual, misses.predicted[overall],
                         misses.units, predictors, years_of_history=years, later_tables=None,
                         seed=SEED, level=level)]
    result.artifacts.append(_leads_artifact(leads_id, column, target, found, sentence,
                                            len(misses.positions)))
    if sentence != "":
        log_leads_not_sought(result.log_rows, str(target["target"]), column, sentence, leads_id)
    else:
        log_leads(result.log_rows, str(target["target"]), column, tables,
                  {lead.segment: (lead, basis, _lead_text(lead, basis))
                   for lead, basis in found}, level, leads_id,
                  unit_key=dataset.unit_key, seed=SEED)
    for lead, basis in found:
        result.claims.append(Claim(
            text=_lead_text(lead, basis), n=rows_of[lead.segment], primary=False,
            citations=[leads_id], target=str(target["target"]), guide_entries=["leads"]))
    return sizes


def _no_lead_sentence(years: float) -> str:
    """Why periods raises no Lead with this much history, or empty where it does: from 3
    years, whether a gap persisted is tested on the Confirmation part, which only explore's
    and effects' confirmation step opens."""
    if years < leads.YEARS_TO_TEST_PERSISTENCE:
        return ""
    return (f"With {duration_text(years, 'year')} of history, a Lead's gap must be shown to "
            "persist on the Confirmation part, which a periods run never opens (only the "
            "confirmation step of explore does), so no Lead is raised here: the groups' "
            "misses are shown, and explore raises the Leads.")


def _lead_text(lead: leads.Lead, basis: LeadBasis) -> str:
    """A Lead's sentence, its misses written as `number_text` writes a number, in the
    Target's units, then the interval and the p-value it rests on."""
    sentence = leads.lead_sentence_of(lead, number_text(lead.error_here),
                                      number_text(lead.error_overall))
    return (f"{sentence} By the model shown, {percent_text(basis.share)} of its rows are "
            f"missed by more than that overall error ({intervals.level_text(basis.level)} "
            f"interval {percent_text(basis.low)} to {percent_text(basis.high)}), against "
            f"{percent_text(basis.overall)} of all rows. The largest of the models' adjusted "
            f"p-values for that is {p_value_text(basis.largest_p_value, label=False)}.")


def _misses_artifact(name: str, column: str, model: str, table: pd.DataFrame,
                     level: float) -> ArtifactData:
    """The best model's Segment table over a Grouping column's groups, its intervals at
    confidence `level`."""
    return ArtifactData(
        id=artifact_id_of("table:segment-misses", name), kind="table",
        title=f"How the best model misses in each {column}",
        caption=f"The model chosen best overall on the Validation part, {model}, one of the "
                "always-run models fitted here only to find Leads: how far it "
                f"misses overall and in each group of {column}, each measure with a "
                f"{intervals.level_text(level)} interval that resamples whole Units (seed "
                f"{SEED}), and whether the group "
                "meets the floors to be ranked.",
        n=int(table.loc[0, "rows"]), data=table)


def _leads_artifact(artifact_id: str, column: str, target: dict[str, object],
                    found: list[tuple[leads.Lead, LeadBasis]], sentence: str, rows: int
                    ) -> ArtifactData:
    """The Leads among a Grouping column's groups, each with its sentence."""
    table = pd.DataFrame(
        [{"segment": lead.segment, "sentence": _lead_text(lead, basis),
          "error_here": lead.error_here, "error_overall": lead.error_overall,
          "gap_closed_by_columns": lead.gap_closed_by_columns,
          "not_passed": "; ".join(lead.not_passed),
          "data_problems": " ".join(lead.data_problems)} for lead, basis in found],
        columns=["segment", "sentence", "error_here", "error_overall",
                 "gap_closed_by_columns", "not_passed", "data_problems"])
    caption = (f"The Leads among the groups of {column} for {target['target']}: a group where "
               "every always-run model misses measurably more than overall on the Validation "
               "part, a pointer for qualitative research, never a finding. Each says which "
               f"checks it didn't pass. {leads.GAP_CLOSED_WORDS}")
    if sentence != "":
        caption += f" {sentence}"
    elif len(found) == 0:
        caption += " No group is a Lead."
    return ArtifactData(id=artifact_id, kind="table", title=f"Leads by {column}",
                        caption=caption, n=rows, data=table)


def _segment_ledger_entries(tables: dict[str, pd.DataFrame], target: dict[str, object],
                            column: str, artifact_id: str) -> list[LedgerEntry]:
    """A Test ledger entry for each group each model ranks: its share of large misses tested
    against the share overall."""
    entries = []
    for model, table in tables.items():
        ranked = table.loc[table["ranked"], ["segment", "rows", "p_value",
                                             "bh_adjusted_p_value"]]
        entries += [LedgerEntry(
            method=segments.SEGMENT_TEST_METHOD, family="exploratory",
            shown=True, target=str(target["target"]), columns=[column], n=int(row["rows"]),
            p_value=json_number_of(row["p_value"]),
            adjusted_p_value=json_number_of(row["bh_adjusted_p_value"]),
            artifact_id=artifact_id, note=f"{model} at {row['segment']}")
            for row in ranked.to_dict("records")]
    return entries


# --- Step 3: distances, bands and control charts week by week -------------------------------


def _step_labels(table: period_search.TimeTable) -> list[str]:
    """Each step of `table` as its first day, such as 2024-01-01."""
    return [str(start) for start in table.starts]


def _dropped_words(table: period_search.TimeTable) -> str:
    """The weeks left out for being cut short by the first or last date, in words."""
    if len(table.dropped) == 0:
        return ""
    weeks = ", ".join(str(week) for week in table.dropped)
    return f" The weeks starting {weeks} are cut short by the first or last date, so left out."


def _distances_artifact(search: PeriodSearch,
                        table: period_search.TimeTable) -> ArtifactData:
    """How far apart every two steps of a search are distributed."""
    labels = _step_labels(table)
    data = pd.DataFrame(np.round(period_search.distances_of(table), 4), columns=labels)
    data.insert(0, table.grain, labels)
    return ArtifactData(
        id=artifact_id_of("table:distances", search.key), kind="table",
        title=f"How far apart each two {table.grain}s are",
        caption=f"{_where(search)}: how differently every two {table.grain}s' Predictors are "
                "distributed: for each Predictor, the Wasserstein distance (how far its values "
                "must move to match; a measure scaled by its own spread, a category compared "
                "by its share of each level), summed across the Predictors. 0 is alike."
                f"{_dropped_words(table)}",
        n=int(table.rows.sum()), data=data)


def _bands_artifact(search: PeriodSearch, table: period_search.TimeTable) -> ArtifactData:
    """Each step's rows, each measured Predictor's quantile band in its own units, and each
    category's level shares, in time order: the trend, shown and never removed."""
    data = pd.DataFrame({table.grain: _step_labels(table), "rows": table.rows})
    for name in table.predictors:
        if name in table.quantiles:
            quantiles = table.quantiles[name] * table.scales[name]
            for probability in BAND_QUANTILES:
                data[f"{name} {percentile_column_of(probability)}"] = [
                    np.interp(probability, period_search.QUANTILE_PROBABILITIES, row)
                    for row in quantiles]
        else:
            for code, level in enumerate(table.levels[name]):
                data[f"{name} share {level}"] = table.shares[name][:, code]
    return ArtifactData(
        id=artifact_id_of("table:bands", search.key), kind="table",
        title=f"Each Predictor {period_tests.EVERY_STEP[table.grain]}",
        caption=f"{_where(search)}: each {table.grain}'s rows; each measured Predictor's 5th, "
                "25th, 50th, 75th and 95th percentiles in its own units, estimated from the "
                f"100 quantiles stored for each {table.grain}; and each category's share of "
                f"each level. Empty where a {table.grain} has no value.{_dropped_words(table)}",
        n=int(table.rows.sum()), data=data)


def _control_charts_of(study_folder: Path, search: PeriodSearch, predictor: str
                       ) -> list[tuple[ArtifactData, ControlChart]]:
    """A control chart of `predictor` week by week, as its table and as drawn, on every row of
    the search's dataset, for each chart its type takes; none for a category, a Predictor that
    never varies, or one that counts the days since a date's first."""
    if predictor in day_count_columns_of(read_lineage(study_folder / search.clean_dataset)[0]):
        return []
    columns = _search_columns(study_folder, search, [search.date_column, predictor])
    days = period_search.days_of(columns[search.date_column], search.date_column)
    dated = days != MISSING_DAY
    values = _chart_values(columns[predictor])[dated]
    mondays = period_search.mondays_of(days[dated])
    if np.isnan(values).all() or np.nanstd(values) == 0:
        return []
    charts = []
    for chart_name in charts_for(search.types[predictor], values, mondays):
        chart, rows = _chart_of(chart_name, values, mondays)
        if chart is not None:
            charts.append((_chart_artifact(search, predictor, chart, rows), chart))
    return charts


def _chart_values(series: pd.Series) -> np.ndarray:
    """A Predictor's values as numbers to chart: a yes/no as 1 for yes and 0 for no, NaN
    where missing."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        codes = series.cat.codes.to_numpy().astype(float)
        codes[codes < 0] = np.nan
        return codes
    return series.to_numpy(dtype=float, na_value=np.nan)


def _chart_of(chart_name: str, values: np.ndarray,
              mondays: np.ndarray) -> tuple[ControlChart | None, np.ndarray]:
    """The chart `chart_name` of `values` by week, each row's week by its Monday's day number
    in `mondays`, and each week's rows. A chart for a
    measure, one of `MEASURED_CHARTS`, is drawn as an I-MR chart of each week's mean. None
    where the weekly means never vary."""
    present = ~np.isnan(values)
    weeks, week_of_row = np.unique(mondays[present], return_inverse=True)
    rows = np.bincount(week_of_row)
    if chart_name in MEASURED_CHARTS:
        means = np.bincount(week_of_row, weights=values[present]) / rows
        if np.ptp(means) == 0:
            return None, rows
        return chart_of_weeks(i_mr_chart_of_means(values, mondays, [],
                                                  step=period_search.DAYS_IN_WEEK)), rows
    (row,) = [row for row in CHARTS if row.name == chart_name]
    return chart_of_weeks(row.function(values, mondays, [])), rows


def _chart_artifact(search: PeriodSearch, predictor: str, chart: ControlChart,
                    rows: np.ndarray) -> ArtifactData:
    """A control chart as a table: one row per week and panel, its point, centre line and
    limits, the week's rows, and the run rules that flag it; with, on every row, the rows
    left out for having no value (`rows_missing`) and what a reader must know to read the
    limits (`notes`), as the chart holds them."""
    pieces = []
    for panel in chart.panels:
        flagged = [""] * len(chart.subgroups)
        for rule, positions in panel.signals.items():
            for position in positions:
                flagged[position] = f"{flagged[position]} {rule}".strip()
        pieces.append(pd.DataFrame({
            "panel": panel.statistic, "week": [str(label) for label in chart.subgroups],
            "rows": rows, "point": panel.points, "center": panel.center,
            "lower": panel.lower, "upper": panel.upper, "flagged": flagged,
            "rows_missing": chart.rows_missing, "notes": " ".join(chart.notes)}))
    how = f"each week's rows as one subgroup, on the {CONTROL_CHART_WORDS[chart.chart]}"
    if chart.chart == "i_mr" and rows.max() > 1:
        how = ("each week's mean as one value on an I-MR chart, its limits from how far the "
               "weekly means move from one week to the next. An X-bar chart's limits come from "
               "the spread within weeks only, narrower the more rows a week holds (here up "
               f"to {number_text(rows.max())}), so weeks that differ from one another can "
               "fall outside them")
    limits = ""
    if chart.has_limits:
        limits = ("A point beyond its limits is unusual against this process's own spread, a "
                  "week to look at, never a verdict. The limits are drawn over every week, "
                  "whatever Periods are found, so a whole Period can fall beyond them.")
    caption = " ".join(filter(None, [
        f"In {search.clean_dataset}, {predictor} along {search.date_column}, weeks starting "
        f"on Monday: {how}.",
        limits, *chart.notes, missing_weeks_sentence(chart), no_value_sentence(chart)]))
    return ArtifactData(
        id=artifact_id_of("table:control-chart", search.clean_dataset, search.date_column,
                          predictor, chart.chart),
        kind="table", title=f"{predictor} week by week, as a control chart",
        caption=caption, n=chart.n, data=pd.concat(pieces, ignore_index=True))


# --- Step 4: the Periods found ----------------------------------------------------------------


def _search_artifact(search: PeriodSearch, table: period_search.TimeTable,
                     found: period_search.TimelinePeriods) -> ArtifactData:
    """Every count of Periods the timeline search tried: its cost and each Period's first
    step, with the count at the bend, the runner-up and the modified BIC's marker."""
    labels = _step_labels(table)
    fragile_steps = _first_steps(labels, found.fragile)
    rows = [{"periods": count, "cost": round(cost, 4),
             "first_steps": _first_steps(labels, found.starts[count]),
             "at_the_bend": count == found.count, "runner_up": count == found.runner_up,
             "modified_bic": count == found.marked_count,
             "fragile_first_steps": fragile_steps if count == found.count else ""}
            for count, cost in found.costs.items()]
    fragile = ""
    if len(found.fragile) > 0:
        fragile = (f" The cross-check by clustering neighbouring {table.grain}s puts these "
                   f"boundaries more than one {table.grain} away, so read them as uncertain: "
                   f"{fragile_steps}.")
    return ArtifactData(
        id=artifact_id_of("table:period-search", search.key), kind="table",
        title="The Periods found along the timeline, by how many",
        caption=f"{_where(search)}: the exact search's best Periods for each count from 1 to "
                f"{period_search.MOST_PERIODS}, each at least "
                f"{count_of(period_search.shortest_steps(table.grain), table.grain)} long; the "
                f"cost is how far apart the {table.grain}s within its Periods still "
                "are. The count at the cost curve's bend is proposed, the runner-up kept, and "
                "the count a modified BIC picks (a score that weighs how far the cost falls "
                "against how many boundaries it takes) marked, for comparison only. Whether "
                f"the Periods are real is the next step's test.{fragile}",
        n=int(table.rows.sum()), data=pd.DataFrame(rows))


def _recurring_artifact(search: PeriodSearch, weekly: period_search.TimeTable,
                        recurring: period_search.RecurringPeriods) -> ArtifactData:
    """The Periods each full year found on its own, and those that recur."""
    return ArtifactData(
        id=artifact_id_of("test:recurring", search.key), kind="test result",
        title="Periods that recur from year to year",
        caption=f"{_where(search)}: each full year (ISO weeks, starting Monday) searched on "
                "its own, and the Periods proposed as recurring only where two or more full "
                "years find them with boundaries within 2 weeks. The next step tests them.",
        n=int(weekly.rows.sum()),
        data={"years": recurring.years,
              "first_weeks_by_year": {str(year): weeks for year, weeks
                                      in recurring.first_weeks_by_year.items()},
              "proposed": recurring.proposed, "first_weeks": recurring.first_weeks,
              "note": recurring.note})


def _day_groups_artifact(search: PeriodSearch, table: period_search.TimeTable,
                         groups: period_search.DayGroups) -> ArtifactData:
    """The days of the week grouped by how alike their Predictors are distributed."""
    return ArtifactData(
        id=artifact_id_of("test:day-groups-found", search.key), kind="test result",
        title="Days of the week grouped",
        caption=f"{_where(search)}: the days of the week whose Predictors are distributed "
                "alike, each two days compared within the same weeks, grouped by clustering, "
                "how many at the cost curve's bend. The next step tests them on later weeks.",
        n=int(table.rows.sum()),
        data={"days": groups.days, "groups": groups.groups, "count": groups.count,
              "runner_up": groups.runner_up,
              "costs": {str(count): round(cost, 6) for count, cost in groups.costs.items()}})


def _first_steps(labels: list[str], starts: list[int]) -> str:
    """The first step of each Period beginning at `starts`, such as "2024-01-01, 2024-07-29"."""
    return ", ".join(labels[start] for start in starts)


# --- Step 5: the tests ------------------------------------------------------------------------


def _timeline_id(search: PeriodSearch) -> str:
    """The id of a search's timeline test Artifact."""
    return artifact_id_of("test:timeline", search.key)


def _recurring_test_id(search: PeriodSearch) -> str:
    """The id of a search's held-out-year test Artifact."""
    return artifact_id_of("test:recurring-test", search.key)


def _day_groups_test_id(search: PeriodSearch) -> str:
    """The id of a search's held-out-weeks test of its day-of-week groups."""
    return artifact_id_of("test:day-groups", search.key)


def _add_timeline_test(result: StepResult, search: PeriodSearch,
                       table: period_search.TimeTable,
                       found: period_search.TimelinePeriods, level: float) -> None:
    """Add to `result` the block permutation test of a search's timeline Periods, its claim
    and Test ledger entry, and the in-sample effects of the Periods it keeps, each judged at
    confidence `level`."""
    test = period_tests.timeline_test(table, found, SEED, level)
    artifact_id = _timeline_id(search)
    labels = []
    if test.kept:
        labels = _timeline_labels_of(table, found.starts[test.count])
    result.artifacts.append(ArtifactData(
        id=artifact_id, kind="test result", title="Are the Periods along the timeline real?",
        caption=f"{_where(search)}: the block permutation test, which shuffles the "
                f"{table.grain}s in blocks and re-runs the whole search on each shuffle, "
                "keeping the Periods found only when the p-value is at most "
                f"{period_tests.one_in_text(level)}; otherwise the data are one Period.",
        n=int(table.rows.sum()),
        data={"grain": table.grain, "found_count": test.found_count, "count": test.count,
              "kept": test.kept, "share_removed": json_number_of(test.share_removed),
              "p_value": json_number_of(test.p_value), "block_length": test.block_length,
              "permutations": test.permutations, "seed": test.seed,
              "sentence": test.sentence, "periods": labels,
              "fragile_first_steps": [str(table.starts[step]) for step in found.fragile],
              "cut_short_weeks": [str(week) for week in table.dropped]}))
    log_test(result.log_rows, search, "timeline", result.artifacts[-1], level)
    result.claims.append(Claim(text=f"{_where(search)}: {test.sentence}",
                               n=int(table.rows.sum()), primary=False,
                               citations=[artifact_id],
                               guide_entries=["block-permutation-test"],
                               ledger_id=artifact_id if test.p_value is not None else None))
    if test.p_value is not None:
        result.ledger_entries.append(LedgerEntry(
            method="block permutation test (period_tests.timeline_test)",
            family="exploratory", shown=True, columns=list(search.predictors),
            n=int(table.rows.sum()), p_value=test.p_value, artifact_id=artifact_id,
            note=test.sentence))
    if test.kept:
        effects = period_tests.in_sample_effects(table, found.starts[test.count], SEED, level)
        result.artifacts.append(_effects_artifact(
            artifact_id_of("table:in-sample-effects", search.key), search, effects,
            int(table.rows.sum()), level))
        log_changes(result.log_rows, search, result.artifacts[-1], level)


def _timeline_labels_of(table: TimeTable, starts: list[int]) -> list[str]:
    """The timeline Periods beginning at the steps `starts` of `table`, as their column
    labels them, such as "Period 2 (2024-02-05 to 2024-02-25)"."""
    column = timeline_period_column(pd.Series(table.starts.astype("datetime64[ns]")), table,
                                    starts)
    return [str(label) for label in column.cat.categories if label != OUTSIDE]


def _effects_artifact(artifact_id: str, search: PeriodSearch,
                      effects: list[period_tests.PeriodEffect], rows_in_periods: int,
                      level: float) -> ArtifactData:
    """Each Predictor's change between neighbouring Periods, with its interval at confidence
    `level` and its label; `rows_in_periods` is the rows of every Period compared, each
    counted once."""
    return ArtifactData(
        id=artifact_id, kind="table", title="How each Predictor changes from Period to Period",
        caption=f"{_where(search)}: each Predictor's change from one Period to the next, later "
                f"less earlier, in its own units, with its {intervals.level_text(level)} "
                "interval and how it was made. "
                "Its label says whether it is in-sample (optimistic: the same data found the "
                "Periods) or held out. An interval rests on the weeks or days counted, not on "
                "the rows; rows and weeks_or_days count the two Periods compared together.",
        n=rows_in_periods, data=_effects_table_of(effects))


def _effects_table_of(effects: list[PeriodEffect]) -> pd.DataFrame:
    """Each change between two Periods, a row each."""
    return pd.DataFrame([
        {"predictor": effect.predictor, "earlier": effect.earlier, "later": effect.later,
         "measure": effect.effect.measure, "estimate": effect.effect.estimate,
         "interval_low": effect.effect.interval[0],
         "interval_high": effect.effect.interval[1],
         "interval_method": effect.effect.interval_method, "rows": effect.effect.n,
         "weeks_or_days": effect.weeks_or_days, "label": effect.label,
         "p_value": effect.p_value, "adjusted_p_value": effect.adjusted_p_value}
        for effect in effects])


def _add_recurring_test(result: StepResult, search: PeriodSearch,
                        weekly: period_search.TimeTable, timeline_kept: bool,
                        level: float) -> None:
    """Add to `result` the held-out-year test of a search's recurring Periods, judged at
    confidence `level`, a claim for each sentence, and its Test ledger entries. Where the
    search's timeline test kept no Period (`timeline_kept` False), its rows are one Period,
    so no recurring Period is proposed either, and the last sentence says why."""
    test = period_tests.recurring_test(weekly, SEED, level)
    if test.proposed and not timeline_kept:
        test = replace(test, proposed=False, exploratory_only=False,
                       sentences=[*test.sentences, NO_TIMELINE_PERIOD_WORDS])
    artifact_id = _recurring_test_id(search)
    result.artifacts.append(ArtifactData(
        id=artifact_id, kind="test result", title="Do the Periods recur from year to year?",
        caption=f"{_where(search)}: with three or more full years, the recurring Periods are "
                "found on every year but the last and tested on it; with two, a Period seen "
                "in both years is never tested, so it is exploratory only: its column may be "
                "accepted for later runs, but nothing found by it is a primary finding.",
        n=int(weekly.rows.sum()),
        data={"years": test.years, "held_out_year": test.held_out_year, "tested": test.tested,
              "proposed": test.proposed, "exploratory_only": test.exploratory_only,
              "first_weeks": test.recurring.first_weeks,
              "held_out_first_weeks": test.held_out_first_weeks,
              "share_removed": json_number_of(test.share_removed),
              "p_value": json_number_of(test.p_value), "block_length": test.block_length,
              "seed": test.seed, "sentences": test.sentences}))
    log_test(result.log_rows, search, "recurring", result.artifacts[-1], level)
    result.claims.extend(Claim(text=f"{_where(search)}: {sentence}",
                               n=int(weekly.rows.sum()), primary=False,
                               citations=[artifact_id], guide_entries=["held-out-year-test"],
                               ledger_id=artifact_id if test.tested and index == 0 else None)
                         for index, sentence in enumerate(test.sentences))
    if test.tested:
        result.ledger_entries.append(LedgerEntry(
            method="held-out-year test (period_tests.recurring_test)", family="exploratory",
            shown=True, columns=list(search.predictors), n=int(weekly.rows.sum()),
            p_value=test.p_value, artifact_id=artifact_id, note=" ".join(test.sentences)))
    if len(test.effects) > 0:
        effects_id = artifact_id_of("table:held-out-effects", search.key)
        held_out_year = period_search.iso_years_and_weeks(
            weekly.starts.astype(np.int64))[0] == test.held_out_year
        result.artifacts.append(_effects_artifact(effects_id, search, test.effects,
                                                  int(weekly.rows[held_out_year].sum()),
                                                  level))
        log_changes(result.log_rows, search, result.artifacts[-1], level)
        for effect in test.effects:
            _add_held_out_effect(result, search, effect, effects_id)


def _add_held_out_effect(result: StepResult, search: PeriodSearch,
                         effect: period_tests.PeriodEffect, table_id: str) -> None:
    """Record one held-out Period comparison, with a Claim where it gave a p-value."""
    comparison = f"{effect.predictor}, Period {effect.later} against Period {effect.earlier}"
    estimate = json_number_of(effect.effect.estimate)
    interval = None
    low, high = effect.effect.interval
    if estimate is not None and np.isfinite([low, high]).all():
        interval = (low, high)
    p_value = json_number_of(effect.p_value)
    result.ledger_entries.append(LedgerEntry(
        method="block permutation test of a held-out effect (period_tests.recurring_test)",
        family="exploratory", shown=True, columns=[effect.predictor], n=effect.effect.n,
        estimate=estimate, interval=interval, p_value=p_value,
        adjusted_p_value=json_number_of(effect.adjusted_p_value),
        artifact_id=table_id, note=comparison))
    if p_value is not None:
        result.claims.append(Claim(
            text=f"{_where(search)}: {comparison} in the held-out year, "
                 f"{effect.effect.measure}.",
            n=effect.effect.n, primary=False, citations=[table_id],
            estimate=estimate, interval=interval, effect_in_units=estimate,
            guide_entries=["block-permutation-test", "benjamini-hochberg"],
            ledger_id=ledger_id_of(table_id, comparison)))


def _add_day_groups_test(result: StepResult, search: PeriodSearch,
                         table: period_search.TimeTable, level: float) -> None:
    """Add to `result` the held-out-weeks test of a search's day-of-week groups, judged at
    confidence `level`, its claim and Test ledger entry."""
    test = period_tests.day_groups_test(table, SEED, level)
    artifact_id = _day_groups_test_id(search)
    result.artifacts.append(ArtifactData(
        id=artifact_id, kind="test result", title="Do the days of the week group?",
        caption=f"{_where(search)}: day-of-week groups found on the earlier half of the weeks "
                "and tested on the later half, by shuffling which day is which within each "
                "week.",
        n=int(table.rows.sum()),
        data={"groups": test.found.groups, "earlier_weeks": test.earlier_weeks,
              "later_weeks": test.later_weeks, "tested": test.tested, "holds": test.holds,
              "later_groups": test.later_groups,
              "share_removed": json_number_of(test.share_removed),
              "p_value": json_number_of(test.p_value), "seed": test.seed,
              "sentence": test.sentence}))
    log_test(result.log_rows, search, "day_group", result.artifacts[-1], level)
    result.claims.append(Claim(text=f"{_where(search)}: {test.sentence}",
                               n=int(table.rows.sum()), primary=False,
                               citations=[artifact_id], guide_entries=["held-out-year-test"],
                               ledger_id=artifact_id if test.tested else None))
    if test.tested:
        result.ledger_entries.append(LedgerEntry(
            method="day-of-week groups on held-out weeks (period_tests.day_groups_test)",
            family="exploratory", shown=True, columns=list(search.predictors),
            n=int(table.rows.sum()), p_value=test.p_value, artifact_id=artifact_id,
            note=test.sentence))


# --- Step 6: the Period columns ---------------------------------------------------------------


def _proposals_of(inputs: StepInputs, search: PeriodSearch
                  ) -> list[tuple[Proposal, pd.Series]]:
    """Each Period column a search's tests keep, with its Proposal: the timeline Periods kept
    by the permutation test, the recurring Periods proposed, and the day groups that hold."""
    earlier = inputs.earlier
    tests = earlier["held_out_tests"]
    timeline = artifact_of(tests, _timeline_id(search), missing_ok=True)
    if timeline is None:
        return []
    grain = timeline.data["grain"]
    dates = _dates_of(inputs.study_folder, search)
    in_segment = _rows_in_segment(inputs.study_folder, search)
    made = []
    table = _time_table_of(inputs.study_folder, search, grain)
    if timeline.data["kept"]:
        found = period_search.timeline_periods(table)
        column = period_search.timeline_period_column(dates, table,
                                                      found.starts[timeline.data["count"]])
        made.append(("timeline", column, timeline.id, timeline.data["sentence"]))
    recurring = artifact_of(tests, _recurring_test_id(search))
    if recurring.data["proposed"]:
        weekly = _weekly_table_of(inputs.study_folder, search, table)
        tested = period_tests.recurring_test(weekly, SEED, intervals.confidence_of(
            inputs.run_file))
        column = period_search.recurring_period_column(dates, tested.recurring)
        sentence = " ".join(recurring.data["sentences"])
        if recurring.data["exploratory_only"]:
            sentence += f" {EXPLORATORY_COLUMN_WORDS}"
        made.append(("recurring", column, recurring.id, sentence))
    day_groups = artifact_of(tests, _day_groups_test_id(search), missing_ok=True)
    if day_groups is not None and day_groups.data["holds"]:
        tested = period_tests.day_groups_test(table, SEED,
                                              intervals.confidence_of(inputs.run_file))
        column = period_search.day_group_column(dates, tested.found)
        made.append(("day_group", column, day_groups.id, day_groups.data["sentence"]))
    return [_proposal_and_column(search, kind, column.where(in_segment, period_search.OUTSIDE),
                                 artifact_id, sentence)
            for kind, column, artifact_id, sentence in made]


def _dates_of(study_folder: Path, search: PeriodSearch) -> pd.Series:
    """The search's date column on every row of its Clean dataset, which a Period column
    labels row for row."""
    date = search.date_column
    for folder in [search.clean_dataset, *search.derived_sets]:
        opened = open_clean_dataset(study_folder / folder, [date])
        if date in opened:
            return opened[date]
    refuse(f"{date} is no longer in {search.clean_dataset}. Delete the run's checkpoints "
           "folder, and call run.go() again.")


def _rows_in_segment(study_folder: Path, search: PeriodSearch) -> np.ndarray:
    """Whether each row of the search's Clean dataset is in its named Segment: every row
    where it searched every row."""
    rows = read_column_index(study_folder / search.clean_dataset)["rows"]
    if search.segment is None:
        return np.ones(rows, dtype=bool)
    column = search.grouping_column
    values = _search_columns(study_folder, replace(search, segment=None), [column])[column]
    in_segment = np.zeros(rows, dtype=bool)
    in_segment[_segment_rows(values, search)] = True
    return in_segment


def _proposal_and_column(search: PeriodSearch, kind: str, column: pd.Series,
                         artifact_id: str, sentence: str) -> tuple[Proposal, pd.Series]:
    """A Period column of `kind`, named for its search, and the Proposal to write it."""
    name = f"{COLUMN_STARTS[kind]}_{search.column_stem}"
    column = column.rename(name)
    labels = [str(label) for label in column.cat.categories if label != period_search.OUTSIDE]
    labelled, from_what, outside = KIND_WORDS[kind]
    if search.segment is not None:
        outside += (f' Only the rows of {search.segment} are labelled; every other row is '
                    '"outside".')
    evidence = (f"{_where(search)}: {sentence} Accepting writes {name}, each row's "
                f"{labelled} from {from_what} "
                f"({count_of(len(labels), 'label')}: {'; '.join(labels)}), as a column of a "
                f"Derived set beside {search.clean_dataset}, which a later run reads by "
                "naming the Derived set in inputs.derived_sets and the column in "
                f"columns.period_columns. {outside}")
    columns = [search.date_column]
    if search.grouping_column is not None:
        columns.append(search.grouping_column)
    proposal = Proposal(
        id=f"period_column:{name}", step=PROPOSAL_STEP, columns=columns,
        change={"column": name, "kind": kind, "clean_dataset": search.clean_dataset,
                "date_column": search.date_column, "segment": search.segment,
                "periods": labels},
        evidence=evidence, artifact_ids=[artifact_id])
    return proposal, column


def _is_accepted(proposal_id: str, decisions: dict[str, dict[str, object]]) -> bool:
    """Whether a Decision that isn't stale accepted the Proposal `proposal_id`; refused for a
    changed one, since a Period column is accepted or rejected, never changed."""
    decision = decision_in(decisions, proposal_id)
    if decision is None:
        return False
    if decision.answer == "change":
        refuse(f"{proposal_id} was changed, and a Period column is accepted or rejected, never "
               f'changed. Decide it again with run.decide("{proposal_id}", "accept") or '
               '"reject", and call run.go() again.')
    return stands(decision, ("accept",))


def _change_record(proposal: Proposal, search: PeriodSearch,
                   tested: ArtifactData) -> ChangeRecord:
    """The change record of an accepted Period column, saying how `tested`, its test's
    Artifact, kept its Periods (or groups)."""
    kind = str(proposal.change["kind"])
    labelled = KIND_WORDS[kind][0]
    return ChangeRecord(
        column=str(proposal.change["column"]), raw_columns=list(proposal.columns),
        artifact_id=proposal.artifact_ids[0], proposal_id=proposal.id,
        reason=f"Each row's {kind.replace('_', ' ')} {labelled} from {search.date_column}, "
               f"the {labelled}s found from {search.target}'s Predictors "
               f"({', '.join(search.predictors)}) and {_kept_how(kind, tested)}.")


def _kept_how(kind: str, tested: ArtifactData) -> str:
    """How a Period column's test kept its Periods (or groups), in words: a recurring Period
    seen in only two years was never tested, and is said so."""
    if kind == "timeline":
        return "kept by the block permutation test"
    if kind == "day_group":
        return "held on later weeks they were not found on"
    if tested.data["exploratory_only"]:
        return ("seen in both of two years but never tested on a held-out year, so "
                "exploratory only")
    return "held on a held-out year they were not found on"


def _targets_artifact(study_folder: Path, search: PeriodSearch,
                      column: pd.Series) -> ArtifactData:
    """The search's Target in each Period of an accepted column, shown only now, after the
    Periods were found from the Predictors alone."""
    target = search.target
    values = _search_columns(study_folder, replace(search, segment=None), [target])[target]
    shown = period_tests.targets_by_period({target: values}, column)
    rows = []
    for in_period in shown[target]:
        row = {"target": target, "period": in_period.period, "rows": in_period.rows}
        for probability, value in (in_period.quantiles or {}).items():
            row[percentile_column_of(probability)] = value
        for level, share in (in_period.shares or {}).items():
            row[f"share {level}"] = share
        rows.append(row)
    return ArtifactData(
        id=artifact_id_of("table:targets-by-period", str(column.name)), kind="table",
        title=f"{target} in each Period of {column.name}",
        caption=f"{target} in each Period of {column.name}, with the rows outside them: its "
                "5th, 25th, 50th, 75th and 95th percentiles, or its share of each level. "
                "Shown only once the column was accepted: the Periods were found from the "
                "Predictors alone, so no Target shaped where they begin. The differences "
                "shown are in-sample: the same weeks found the Periods.",
        n=len(values), data=pd.DataFrame(rows))


def _summary_row(earlier: dict[str, StepResult], search: PeriodSearch,
                 proposed: list[str]) -> dict[str, object]:
    """One search's row of the summary: what its timeline test said, or why it wasn't
    searched, and each column proposed."""
    distances = artifact_of(earlier["weekly_distances"],
                            artifact_id_of("table:distances", search.key))
    grain = distances.data.columns[0]
    timeline = artifact_of(earlier["held_out_tests"], _timeline_id(search), missing_ok=True)
    sentence = (f"Not searched: too few {grain}s with rows for the cost curve to show a "
                "bend, so these rows are taken as one Period.")
    if timeline is not None:
        sentence = timeline.data["sentence"]
    return {"search": search.key, "clean_dataset": search.clean_dataset,
            "date_column": search.date_column, "target": search.target,
            "segment": search.segment, "rows": search.rows, "sentence": sentence,
            "proposed": ", ".join(proposed)}


def _summary_artifact(rows: list[dict[str, object]]) -> ArtifactData:
    """Every search, what its test said, and the Period columns proposed."""
    return ArtifactData(
        id=PERIOD_COLUMNS_ID, kind="table", title="The Period columns proposed",
        caption="Each search for Periods: what the timeline's test said (a search whose "
                "Periods aren't kept is one Period, by default) and each Period column "
                "proposed from it; empty where none is.",
        n=sum(row["rows"] for row in rows if row["segment"] is None),
        data=pd.DataFrame(rows, columns=["search", "clean_dataset", "date_column", "target",
                                         "segment", "rows", "sentence", "proposed"]))
