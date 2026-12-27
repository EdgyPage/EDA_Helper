"""The steps of a Replay script of periods, kept here as ordinary code to be read and tested.
`replay_script.write_script` copies those a script needs into its functions file, with all they
read in turn: each week's distributions, each test and each Lead are made by the Toolbox's own
functions, letter for letter. Nothing in the Toolbox calls these functions to make a result.

The search along the timeline isn't made again: the script is given where each Period begins. It
hands these on from step to step: `columns`, each column by its name; `searched`, each search's
time tables (`TablesSearched`); and `numbers` and `tables` (`replay_tables`).
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, PARTS
from .leads import leads_of
from .period_search import TimeTable, cost_of_groups, distances_of, time_table
from .period_tests import (PeriodEffect, _block_length_of, _share_removed, day_groups_test,
                           in_sample_effects, recurring_test)
from .refusals import Refused
from .replay_tables import add_numbers
from .segments import best_models_of, measured_segment_tables_of, naive_segments_of
from .steps_periods import _effects_table_of, _timeline_labels_of, _years_of_history
from .steps_periods_run_log import lead_basis_of
from .suite_models import (FittedModel, ModelRows, _chunks_of, fit_baseline,
                           fit_gradient_boosting, fit_logit, fit_ols, fit_poisson,
                           fit_quantile_median, fit_quantile_p90, fit_shallow_tree,
                           model_rows_of, predict_baseline, predict_gradient_boosting,
                           predict_log_link, predict_logit, predict_ols, predict_quantile,
                           predict_shallow_tree)

# What the result calls the rows of a search, those of a held-out year, and those the Leads
# are found on.
EVERY_ROW, HELD_OUT_YEAR, ON_VALIDATION = "every row", "held-out year", "validation"
# How each model that looks for Leads is fitted and predicts: its row of
# `suite_models.MODEL_CODE`, as a test holds it to. That table itself would copy every model
# into the script.
LEADS_MODELS = {
    "baseline": (fit_baseline, predict_baseline), "ols": (fit_ols, predict_ols),
    "logit": (fit_logit, predict_logit), "poisson": (fit_poisson, predict_log_link),
    "gradient_boosting": (fit_gradient_boosting, predict_gradient_boosting),
    "shallow_tree": (fit_shallow_tree, predict_shallow_tree),
    "quantile_median": (fit_quantile_median, predict_quantile),
    "quantile_p90": (fit_quantile_p90, predict_quantile)}


@dataclass(frozen=True, kw_only=True)
class TablesSearched:
    """One search's Predictors, step by step at the grain searched (`table`) and week by week
    (`weekly`), the same table where weeks were searched."""

    table: TimeTable
    weekly: TimeTable


def start_searches() -> tuple[dict[str, TablesSearched], dict[str, dict[str, dict[str, float]]],
                              dict[str, pd.DataFrame]]:
    """An empty place for each search's time tables, the numbers and the tables."""
    return {}, {}, {}


# --- The Periods ------------------------------------------------------------------------------


def build_time_table(columns: dict[str, pd.Series], searched: dict[str, TablesSearched], *,
                     search: str, date: str, predictors: list[str], grain: str,
                     segment: str | None = None, grouping: str | None = None) -> None:
    """Add to `searched` each of the `predictors` distributed step by step along `date`, on
    every row, or on those of the group `segment` of `grouping`."""
    read = {name: columns[name] for name in [date, *predictors]}
    if segment is not None:
        rows = rows_of_segment(columns, grouping, segment)
        read = {name: values.iloc[rows].reset_index(drop=True) for name, values in read.items()}
    table = weekly = time_table(read, date, predictors, grain=grain)
    if grain != "week":
        weekly = time_table(read, date, predictors, grain="week")
    searched[search] = TablesSearched(table=table, weekly=weekly)


def rows_of_segment(columns: dict[str, pd.Series], grouping: str, segment: str) -> np.ndarray:
    """The rows of the group `segment` of the column `grouping`."""
    for each in naive_segments_of(pd.DataFrame({grouping: columns[grouping]}), [grouping],
                                  None):
        if each.name == segment:
            return each.rows
    raise ValueError(f"No row is in {segment} here, and the run searched its rows.")


def measure_timeline(searched: dict[str, TablesSearched],
                     numbers: dict[str, dict[str, dict[str, float]]],
                     tables: dict[str, pd.DataFrame], *, search: str, first_steps: list[str],
                     kept: bool, seed: int, confidence: float, table: str | None) -> None:
    """Work out how clear the Periods that begin at `first_steps` are: how much less the steps'
    mean distance to those of their own Period is than to all of them. Where the run `kept`
    them, print each and measure each Predictor's change from one to the next, the packet's
    `table`."""
    read = searched[search].table
    labels = [str(start) for start in read.starts]
    absent = [step for step in first_steps if step not in labels]
    if absent:
        raise ValueError(f"The run began a Period of {search} on {absent[0]}, and these rows "
                         f"have no {read.grain} that starts then.")
    starts = [labels.index(step) for step in first_steps]
    share = 0.0
    # With too few steps to shuffle in blocks, nothing is tested and the run gives 0.
    if len(starts) > 1 and _block_length_of(read) is not None:
        distances = distances_of(read)
        ends = [*starts[1:], len(labels)]
        periods = [np.arange(start, end) for start, end in zip(starts, ends, strict=True)]
        costs = {1: cost_of_groups(distances, [np.arange(len(labels))]),
                 len(starts): cost_of_groups(distances, periods)}
        share = _share_removed(costs, len(starts))
    add_numbers(numbers, EVERY_ROW, timeline_name_of(search), {"share_removed": share})
    if not kept:
        rejected = ""
        if len(starts) > 1:
            rejected = f"didn't keep the {len(starts)} Periods its search put here, so it "
        print(f"{search}: the run {rejected}took these rows as one Period.")
        return
    print(f"{search}: {'; '.join(_timeline_labels_of(read, starts))}.")
    effects = in_sample_effects(read, starts, seed, confidence)
    add_changes(numbers, EVERY_ROW, search, effects)
    tables[table] = _effects_table_of(effects)


def find_recurring(searched: dict[str, TablesSearched],
                   numbers: dict[str, dict[str, dict[str, float]]],
                   tables: dict[str, pd.DataFrame], *, search: str, seed: int,
                   confidence: float, table: str | None) -> None:
    """Find the Periods that recur each year again, by the Toolbox's own `recurring_test`, and
    the week of the year each begins in. With three full years or more, they are found on every
    year but the last and tested on that one, with each Predictor's change there, the packet's
    `table`; with two, they are found on both and not tested."""
    test = recurring_test(searched[search].weekly, seed, confidence)
    first_weeks = test.recurring.first_weeks
    for number, week in enumerate(first_weeks, start=1):
        add_numbers(numbers, EVERY_ROW, recurring_period_name_of(search, number,
                                                                 len(first_weeks)),
                    {"first_weeks": week})
    tested = f"tested on {test.held_out_year}" if test.tested else "not tested"
    print(f"{search}: Periods that begin in the weeks {', '.join(map(str, first_weeks))} of a "
          f"year, {tested}.")
    if not test.tested:
        return
    add_numbers(numbers, HELD_OUT_YEAR, recurring_name_of(search),
                {"share_removed": test.share_removed, "p_value": test.p_value})
    add_changes(numbers, HELD_OUT_YEAR, search, test.effects)
    if table is not None:
        tables[table] = _effects_table_of(test.effects)


def group_days(searched: dict[str, TablesSearched],
               numbers: dict[str, dict[str, dict[str, float]]], *, search: str, seed: int,
               confidence: float) -> None:
    """Group the days of the week again, by the Toolbox's own `day_groups_test`: found on the
    earlier half of the weeks and tested on the later. Each day's number is its group's."""
    test = day_groups_test(searched[search].table, seed, confidence)
    if not test.tested:
        return
    groups = "; ".join(", ".join(group) for group in test.found.groups)
    print(f"{search}: the days of the week in groups, {groups}.")
    for day, number in group_numbers_of(test.found.groups).items():
        add_numbers(numbers, EVERY_ROW, day_name_of(search, day), {"day_groups": number})
    add_numbers(numbers, EVERY_ROW, day_groups_name_of(search),
                {"share_removed": test.share_removed, "p_value": test.p_value})


def add_changes(numbers: dict[str, dict[str, dict[str, float]]], part: str, search: str,
                effects: list[PeriodEffect]) -> None:
    """Add each change between two Periods, as measured on `part`."""
    for each in effects:
        found = {"estimate": each.effect.estimate, "low": each.effect.interval[0],
                 "high": each.effect.interval[1]}
        if each.p_value is not None:
            found |= {"p_value": each.p_value, "adjusted_p_value": each.adjusted_p_value}
        add_numbers(numbers, part, change_name_of(search, each.predictor, each.earlier,
                                                  each.later, each.effect.measure), found)


# --- The Leads --------------------------------------------------------------------------------


def find_leads(columns: dict[str, pd.Series], split: dict[str, object],
               numbers: dict[str, dict[str, dict[str, float]]],
               tables: dict[str, pd.DataFrame], *, target: str, target_type: str,
               predictors: list[str], grouping: str, unit_key: str | None, dates: list[str],
               models: list[str], seed: int, confidence: float, table: str) -> None:
    """Fit each of the `models` of `target` on the Training rows, and find the groups of
    `grouping` that every one of them misses measurably more than overall on the Validation
    rows, the packet's `table`."""
    # The models know each column by the name on it.
    read = {name: values.rename(name) for name, values in columns.items()} | {
        PART_COLUMN: pd.Series(pd.Categorical.from_codes(split["part"], PARTS)),
        LEFT_OUT_COLUMN: pd.Series(split["left_out"])}
    rows = model_rows_of(read, target, target_type, {"full": predictors}, unit_key=unit_key,
                         seed=seed, level=confidence, left_out=LEFT_OUT_COLUMN)
    positions = np.flatnonzero(rows.part == PARTS.index("validation"))
    actual = rows.values[positions]
    units = positions if rows.units is None else rows.units[positions]
    predicted = {model: predictions_by(model, rows, positions) for model in models}
    validation = pd.DataFrame({
        name: columns[name].iloc[positions].reset_index(drop=True)
        for name in dict.fromkeys([*predictors, grouping])})
    groups = naive_segments_of(validation, [grouping], None)
    is_yes_no = target_type == "boolean"
    measured = measured_segment_tables_of(groups, actual, predicted, units, None,
                                          yes_no=is_yes_no, seed=seed, level=confidence)
    best = best_models_of(measured, yes_no=is_yes_no).set_index("segment")
    shown = str(best.at["overall", "best_model"])
    found = leads_of(groups, measured, validation, actual, predicted[shown], units, predictors,
                     years_of_history=_years_of_history(columns, dates), later_tables=None,
                     seed=seed, level=confidence)
    rows_of_table = []
    for lead in found:
        basis = lead_basis_of(lead.segment, measured, shown, confidence)
        misses = {"error_here": lead.error_here, "error_overall": lead.error_overall,
                  "gap_closed_by_columns": lead.gap_closed_by_columns}
        add_numbers(numbers, ON_VALIDATION, lead_name_of(target, lead.segment), misses | {
            "large_miss_share": basis.share, "low": basis.low, "high": basis.high,
            "large_miss_share_overall": basis.overall,
            "largest_adjusted_p_value": basis.largest_p_value})
        rows_of_table.append({"segment": lead.segment} | misses | {
            "not_passed": "; ".join(lead.not_passed),
            "data_problems": " ".join(lead.data_problems)})
    tables[table] = pd.DataFrame(rows_of_table, columns=[
        "segment", "error_here", "error_overall", "gap_closed_by_columns", "not_passed",
        "data_problems"])


def predictions_by(model: str, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """The predictions of `model`, such as "ols (full)", for the rows at `positions`, once it is
    fitted on the Training rows."""
    fit, predict = LEADS_MODELS[model.partition(" ")[0]]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            fitted: FittedModel = fit(rows, "full")
        except (Refused, np.linalg.LinAlgError) as error:
            raise ValueError(f"{model} couldn't be fitted again: {error}")
        return np.concatenate([predict(fitted, rows, some) for some in _chunks_of(positions)])


# --- Beside what the run published ------------------------------------------------------------


def timeline_name_of(search: str) -> str:
    """What the result calls the timeline's Periods of a search."""
    return f"{search}: Periods along the timeline"


def recurring_name_of(search: str) -> str:
    """What the result calls the Periods of a search that recur each year."""
    return f"{search}: Periods that recur each year"


def recurring_period_name_of(search: str, number: int, count: int) -> str:
    """What the result calls the Period `number` of the `count` of a search that recur."""
    return f"{search}: Period {number} of {count} that recur each year"


def day_name_of(search: str, day: str) -> str:
    """What the result calls a day of the week of a search, by the group it is in."""
    return f"{search}: the group of {day}"


def group_numbers_of(groups: list[list[str]]) -> dict[str, int]:
    """Each day of the week, with the number of the one of `groups` it is in."""
    numbers: dict[str, int] = {}
    for number, group in enumerate(groups, start=1):
        numbers.update(dict.fromkeys(group, number))
    return numbers


def day_groups_name_of(search: str) -> str:
    """What the result calls the groups of days of a search."""
    return f"{search}: groups of days of the week"


def change_name_of(search: str, predictor: str, earlier: int, later: int, measure: str) -> str:
    """What the result calls the change of `predictor` between two Periods, by what it is in."""
    return f"{search}: {predictor}, Period {later} less Period {earlier}, {measure}"


def lead_name_of(target: str, segment: str) -> str:
    """What the result calls the group `segment`, a Lead for `target`."""
    return f"{target}: {segment}"
