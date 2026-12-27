"""periods' rows of the run log (`run_log`): what each of its steps searched, found, kept and
left out, from what the step itself worked out, with the values a script needs to do the same
again.
Each function adds its rows to the `log` it is given, a step's `log_rows`, and names as evidence
the Artifact that holds the same result."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .leads import Lead, is_measurably_worse
from .period_search import SEARCHES_ID, PeriodSearch, TimelinePeriods, TimeTable
from .period_tests import PERMUTATIONS
from .records import ArtifactData, LogRow
from .run_log import record_action
from .run_log.actions import PERSON
from .segments import floors_missed_text
from .steps_describe_run_log import log_chart
from .suite_control_charts import ControlChart
from .wording import count_of, joined_as_list

# The name each kind of test's Artifact gives to whether the Periods (or groups) were kept.
_KEPT_NAME_OF_TEST = {"timeline": "kept", "recurring": "proposed", "day_group": "holds"}
# What a test's row holds where its Artifact does, by the Artifact's name for it, with the
# row's name for it.
_TEST_VALUES = {name: name for name in (
    "share_removed", "p_value", "block_length", "seed", "periods", "first_weeks", "years",
    "held_out_year", "exploratory_only")} | {"groups": "day_groups"}


def _search_parameters(search: PeriodSearch) -> dict[str, object]:
    """The parameters that say which search a row is about."""
    return {"search": search.key, "segment": search.segment}


# --- What was searched ------------------------------------------------------------------------


def log_searches(log: list[LogRow], searches: list[PeriodSearch]) -> None:
    """Add a row for each of `searches`, which the Run file's datasets, dates, Targets and
    Grouping columns settle."""
    for search in searches:
        reason = ("The Run file names this Clean dataset, this date, and these Predictors for "
                  f"{search.target}.")
        if search.segment is not None:
            reason += (f" It names {search.grouping_column} as a Grouping column, so each of "
                       "its groups is searched apart too.")
        record_action(log, "periods_searched", by=PERSON, target=search.target,
                      dataset=search.clean_dataset, evidence=SEARCHES_ID, reason=reason,
                      parameters=_search_parameters(search) | {
                          "date_column": search.date_column, "predictors": search.predictors,
                          "grouping_column": search.grouping_column,
                          "derived_sets": search.derived_sets, "rows": search.rows})


def log_not_searched(log: list[LogRow], search: PeriodSearch, table: TimeTable, why: str
                     ) -> None:
    """Add a row for a search whose time `table` is too short to find Periods in, and `why`."""
    record_action(log, "periods_not_searched", target=search.target, evidence=SEARCHES_ID,
                  reason=why, parameters=_search_parameters(search) | {"grain": table.grain,
                                                           "weeks": len(table.starts)})


def log_search_chart(log: list[LogRow], search: PeriodSearch, predictor: str,
                     chart: ControlChart, evidence: str) -> None:
    """Add a row for one control `chart` of a Predictor, drawn on every row of the search's
    Clean dataset."""
    log_chart(log, search.clean_dataset, predictor, chart, search.date_column, evidence,
              why=f"The chart suits how {predictor} is typed ({search.types[predictor]}).")


# --- The Periods found and tested -------------------------------------------------------------


def log_period_count(log: list[LogRow], search: PeriodSearch, table: TimeTable,
                     found: TimelinePeriods, evidence: str) -> None:
    """Add a row for how many Periods the timeline's search found, and where each begins."""
    first_steps = [str(table.starts[step]) for step in found.starts[found.count]]
    reason = (f"Past {count_of(found.count, 'Period')}, one more makes the {table.grain}s "
              "inside each Period little more alike.")
    if found.fragile:
        reason += (f" Grouping neighbouring {table.grain}s another way puts some first days "
                   f"more than one {table.grain} away, so read those as uncertain.")
    record_action(log, "period_count_chosen", target=search.target, evidence=evidence,
                  reason=reason, parameters=_search_parameters(search) | {
                      "grain": table.grain, "count": found.count,
                      "runner_up": found.runner_up, "marked_by_bic": found.marked_count,
                      "first_steps": first_steps,
                      "uncertain_first_steps": [str(table.starts[step])
                                                for step in found.fragile]})


def log_test(log: list[LogRow], search: PeriodSearch, kind: str, test: ArtifactData,
             level: float) -> None:
    """Add a row for one `test` of what a search found, by its `kind`: "timeline", "recurring"
    or "day_group", judged at confidence `level`."""
    values = {in_row: test.data[name] for name, in_row in _TEST_VALUES.items()
              if name in test.data}
    sentences = (test.data["sentences"] if "sentences" in test.data
                 else [test.data["sentence"]])
    record_action(log, "periods_tested", target=search.target, evidence=test.id,
                  reason=" ".join(sentences),
                  parameters=_search_parameters(search) | {
                      "kind": kind, "tested": test.data["p_value"] is not None,
                      "kept": test.data[_KEPT_NAME_OF_TEST[kind]], "shuffles": PERMUTATIONS,
                      "confidence": level} | values)


def log_changes(log: list[LogRow], search: PeriodSearch, table: ArtifactData, level: float
                ) -> None:
    """Add a row for each change of a Predictor between two Periods in a row, from their
    published `table`, with its interval at confidence `level`."""
    for change in table.data.to_dict("records"):
        record_action(log, "period_change_measured", target=search.target,
                      column=change["predictor"], evidence=table.id,
                      reason=(f"Period {change['later']} is compared with the one before it, "
                              f"Period {change['earlier']}. Its label says which weeks the "
                              "change was measured on, and so whether it was tested."),
                      parameters=_search_parameters(search) | {
                          "low": change["interval_low"], "high": change["interval_high"],
                          "rows_read": change["rows"], "confidence": level}
                      | {name: change[name] for name in (
                          "earlier", "later", "measure", "estimate", "interval_method",
                          "weeks_or_days", "label", "p_value", "adjusted_p_value")})


# --- The Leads --------------------------------------------------------------------------------


def log_leads_not_sought(log: list[LogRow], target: str, column: str, why: str, evidence: str
                         ) -> None:
    """Add a row for a Grouping column no group of which could be a Lead, and `why`."""
    record_action(log, "leads_not_sought", target=target, column=column, evidence=evidence,
                  reason=why)


@dataclass(frozen=True, kw_only=True)
class LeadBasis:
    """What says that the models miss a Lead's group measurably more: the `share` of its rows
    that are large misses for the model shown, past its 90th-percentile error over every row,
    with its interval at confidence `level`; the same share `overall`; and the largest over the
    models of the adjusted p-values that the group's share is above it."""

    share: float
    low: float
    high: float
    overall: float
    largest_p_value: float
    level: float


def lead_basis_of(segment: str, tables: dict[str, pd.DataFrame], shown: str, level: float
                  ) -> LeadBasis:
    """What a Lead's group `segment` rests on, from every model's Segment table in `tables`, the
    model `shown` among them."""
    by_model = {model: table.set_index("segment") for model, table in tables.items()}
    row = by_model[shown].loc[segment]
    return LeadBasis(
        share=float(row["large_miss_share"]), low=float(row["large_miss_share_low"]),
        high=float(row["large_miss_share_high"]),
        overall=float(by_model[shown].at["overall", "large_miss_share"]),
        largest_p_value=float(max(table.at[segment, "bh_adjusted_p_value"]
                                  for table in by_model.values())), level=level)


def log_leads(log: list[LogRow], target: str, column: str, tables: dict[str, pd.DataFrame],
              found: dict[str, tuple[Lead, LeadBasis, str]], level: float, evidence: str, *,
              unit_key: str | None, seed: int) -> None:
    """Add a row for each group of a Grouping `column`, from every model's Segment table in
    `tables`: the Leads `found`, each with what it rests on and its sentence, by its group, and
    each group left out, with why, judged at confidence `level`. `unit_key` is the column whose
    Units each interval draws whole, by the `seed`."""
    by_model = {model: table.set_index("segment") for model, table in tables.items()}
    first = next(iter(by_model.values()))
    for segment in first.index.drop("overall"):
        about = {"segment": segment, "models": list(tables),
                 "rows_read": first.at[segment, "rows"], "confidence": level}
        if segment not in found:
            record_action(log, "lead_left_out", target=target, column=column,
                          evidence=evidence, parameters=about,
                          reason=_why_no_lead(segment, by_model, level))
            continue
        lead, basis, sentence = found[segment]
        record_action(log, "lead_offered", target=target, column=column, evidence=evidence,
                      reason=sentence,
                      parameters=about | {
                          "unit_key": unit_key, "seed": seed, "error_here": lead.error_here,
                          "error_overall": lead.error_overall,
                          "large_miss_share": basis.share, "low": basis.low,
                          "high": basis.high, "large_miss_share_overall": basis.overall,
                          "largest_adjusted_p_value": basis.largest_p_value,
                          "gap_closed_by_columns": lead.gap_closed_by_columns,
                          "not_passed": lead.not_passed, "data_problems": lead.data_problems})


def _why_no_lead(segment: str, by_model: dict[str, pd.DataFrame], level: float) -> str:
    """Why a group isn't a Lead: too small to rank, or the models that don't miss it measurably
    more than overall."""
    rows = {model: table.loc[segment] for model, table in by_model.items()}
    if not all(row["ranked"] for row in rows.values()):
        row = next(iter(rows.values()))
        missed = floors_missed_text(int(row["rows"]), int(row["units"]))
        return ("It is too small to say whether the models miss it more than overall. "
                f"{missed}.")
    fewer = [model for model, row in rows.items() if not is_measurably_worse(row, level)]
    if not fewer:
        return ("Every model misses it measurably more than overall, but its rows are the same "
                "as another Lead's, which stands for both.")
    if len(fewer) == len(rows):
        return "No model misses it measurably more than overall."
    verb = "do"
    if len(fewer) == 1:
        verb = "does"
    return ("Not every model misses it measurably more than overall: "
            f"{joined_as_list(fewer)} {verb} not.")
