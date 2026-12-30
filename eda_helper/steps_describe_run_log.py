"""describe's rows of the run log (`run_log`): what each of its steps read, chose and left out,
from what the step itself worked out, with the values a script needs to do the same again. Each
function adds its rows to the `log` it is given, a step's `log_rows`, and names as evidence the
Artifact that holds the same result."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .associations import strength_sentence_of
from .collinearity import FLAG_VIF, PRUNE_VIF
from .graphical_models import GaussianGraphicalModel
from .outliers import UnusualRows
from .records import ArtifactData, LogRow
from .run_log import record_action
from .run_log.actions import PERSON, TOOLBOX
from .suite_control_charts import ControlChart
from .suite_distributions import DistributionFits
from .text import number_text, percent_text
from .wording import count_of, joined_as_list


@dataclass(frozen=True, kw_only=True)
class PairLeftOut:
    """A pair the Report doesn't lead with though it is stronger than one it does: its
    `position` among the strongest pairs, its columns, and why: `is_made_together` where they go
    together by how they were made; else it has no interval (`has_interval` False), or one that
    doesn't hold its estimate."""

    position: int
    first: str
    second: str
    is_made_together: bool
    has_interval: bool


@dataclass(frozen=True, kw_only=True)
class HeadlinePairs:
    """The rows of the pairs the Report leads with, strongest first, and the stronger ones it
    leaves out; every strongest pair where it leads with none."""

    leading: pd.DataFrame
    left_out: list[PairLeftOut]


# --- What was read ----------------------------------------------------------------------------


def log_columns_described(log: list[LogRow], dataset: str, parts: list[str], rows: int,
                          types: dict[str, str], evidence: str) -> None:
    """Add a row for the columns of the Clean dataset, by their `types`, and the `rows` of the
    Split's `parts` describe reads."""
    reason = ("The Run file names this Clean dataset, and describe reads its Training rows "
              "unless the Run file asks for every part.")
    record_action(log, "columns_described", by=PERSON, dataset=dataset, evidence=evidence,
                  reason=reason, parameters={"parts": parts, "rows": rows, "types": types})


# --- Distributions ----------------------------------------------------------------------------


def log_distribution(log: list[LogRow], column: str, fits: DistributionFits, seed: int,
                     evidence: str) -> None:
    """Add a row for the distribution that fits a measure best, with its parameters at every
    digit, the others it was compared with, and why each one not fitted wasn't."""
    kept = {fit.distribution: {"parameters": fit.parameters, "aic": fit.aic}
            for fit in fits.fits if fits.aic_ranks[fit.distribution] == 1}
    others = [fit.distribution for fit in fits.fits if fit.distribution not in kept]
    if kept:
        reason = (f"{joined_as_list(list(kept))} had the lowest AIC of the "
                  f"{count_of(len(fits.fits), 'distribution')} fitted by maximum likelihood.")
        if len(kept) > 1:
            reason = (f"{joined_as_list(list(kept))} each had the lowest AIC of their kind, "
                      "continuous or counts. The two kinds' AICs can't be compared.")
        reason += " The lowest AIC is the best of those tried, which can still fit badly."
    else:
        why = " ".join(f"{name}: {reason}." for name, reason in fits.not_fitted.items())
        reason = f"No distribution was fitted. {why}"
    record_action(log, "distribution_chosen", column=column, evidence=evidence, reason=reason,
                  parameters={"kept": kept, "compared_with": others,
                              "not_fitted": fits.not_fitted,
                              "rows_read": fits.fits[0].n if fits.fits else 0,
                              "sample_rows": fits.sample.size, "skew": fits.skew,
                              "seed": seed})


# --- Pairs and Headlines ----------------------------------------------------------------------


def log_pairs(log: list[LogRow], table: pd.DataFrame, left_out: dict[str, str], *,
              with_intervals: int, interval_rows: int, level: float, seed: int,
              evidence: str) -> None:
    """Add a row for how the pairs of the ranked associations `table` were measured and ranked,
    with why each column `left_out` is in none."""
    pairs = table.drop_duplicates(["first", "second"])
    record_action(log, "pairs_ranked", evidence=evidence,
                  reason="The pairs are ranked by the size of their measure, whichever way it "
                         "points, and never by a p-value, which many rows make small for any "
                         "pair.",
                  parameters={"columns": list(dict.fromkeys([*pairs["first"],
                                                             *pairs["second"]])),
                              "left_out": left_out, "pairs": len(pairs),
                              "with_intervals": with_intervals,
                              "interval_rows": interval_rows, "confidence": level,
                              "seed": seed})


def log_headlines(log: list[LogRow], pairs: HeadlinePairs, level: float, evidence: str) -> None:
    """Add a row for each pair the Report leads with, and one for each stronger pair it leaves
    out, with why."""
    for place, row in enumerate(pairs.leading.to_dict("records"), start=1):
        record_action(log, "headline_chosen", evidence=evidence,
                      reason=f"It is number {number_text(place)} of the strongest pairs whose "
                             "interval holds their estimate and whose columns don't go "
                             "together by how they were made, as far as the Lineage says. "
                             + strength_sentence_of(row["estimate"], row["low"], row["high"]),
                      parameters={"place": place, "first": row["first"],
                                  "second": row["second"], "measure": row["measure"],
                                  "estimate": row["estimate"], "low": row["low"],
                                  "high": row["high"], "rows_read": row["n"],
                                  "confidence": level})
    for pair in pairs.left_out:
        reason = "It has no interval, so the Report doesn't lead with it."
        if pair.has_interval:
            reason = ("Its interval doesn't hold its estimate, so the Report doesn't lead with "
                      "it, however large it is. That can happen where the interval is made on "
                      "a sample of the rows and the estimate on all of them.")
        if pair.is_made_together:
            reason = ("Its columns go together by how they were made, such as a column and the "
                      "one made from it, so its strength says little new.")
        record_action(log, "headline_left_out", evidence=evidence, reason=reason,
                      parameters={"first": pair.first, "second": pair.second})


# --- Overlap, the adjusted graph and the groups -----------------------------------------------


def log_overlap(log: list[LogRow], columns: list[str], left_out: dict[str, str],
                clusters: list[list[str]], rows_read: int, evidence: str) -> None:
    """Add a row for how much `columns` overlap: the `clusters` found, and why each column
    `left_out` wasn't measured."""
    reason = "No column's VIF is high enough to make a cluster."
    if clusters:
        reason = (f"Each cluster is around a column whose VIF is {PRUNE_VIF} or more, with "
                  f"those over {FLAG_VIF} that overlap it.")
    record_action(log, "collinearity_measured", evidence=evidence, reason=reason,
                  parameters={"columns": columns, "left_out": left_out, "clusters": clusters,
                              "rows_read": rows_read})


def log_adjusted_graph(log: list[LogRow], fit: GaussianGraphicalModel, seed: int, evidence: str
                       ) -> None:
    """Add a row for the graph of the number columns, or why it wasn't fitted."""
    reason = fit.why_not_fitted
    if reason is None:
        reason = (f"Cross-validation tried {count_of(fit.penalties_tried, 'penalty setting')} "
                  f"and chose {number_text(fit.penalty, pastable=True)}.")
    record_action(log, "adjusted_graph_fitted", evidence=evidence, reason=reason,
                  parameters={"columns": fit.columns, "rows_read": fit.rows,
                              "sample_rows": fit.sample.size, "penalty": fit.penalty,
                              "links": len(fit.edges), "seed": seed})


def log_row_groups(log: list[LogRow], measures: list[str], group_rows: list[int],
                   sample_rows: int, seed: int, evidence: str) -> None:
    """Add a row for the groups of rows alike in `measures`, by how many rows each has."""
    reason = ("How many groups to look for is fixed, not chosen from the data, and a row with "
              "no value in any one measure is in none.")
    if not group_rows:
        reason = "Too few rows have a value in every measure to group them."
    record_action(log, "row_groups_found", evidence=evidence, reason=reason,
                  parameters={"columns": measures, "group_rows": group_rows,
                              "sample_rows": sample_rows, "seed": seed})


def log_top_terms(log: list[LogRow], text: str, grouping: str, table: ArtifactData, level: float
                  ) -> None:
    """Add a row for the top terms of a text column by a Grouping column, from their published
    `table`: how many, and none of them, since each is a word of the data."""
    record_action(log, "top_terms_found", column=text, evidence=table.id,
                  reason="The Run file names this Grouping column. A word counts only where "
                         "its interval lies above 0 and enough rows and Units hold it.",
                  parameters={"grouping_column": grouping, "rows_read": table.n,
                              "confidence": level, "terms": len(table.data)})


# --- Unusual rows, drift, charts and capability -----------------------------------------------


def log_unusual_rows(log: list[LogRow], found: UnusualRows, method: str, *, is_named: bool,
                     seed: int, evidence: str) -> None:
    """Add a row for the unusual rows `found` by `method`: how many, and never which. Where the
    Run file names the method (`is_named`), it is the person's."""
    by, reason = TOOLBOX, "The Run file names no method, so the default one is used."
    if is_named:
        by, reason = PERSON, "The Run file names this method."
    if found.note:
        reason += f" {found.note}"
    record_action(log, "unusual_rows_marked", by=by, evidence=evidence, reason=reason,
                  parameters={"method": method, "columns": found.predictors,
                              "rows_scored": found.scored_rows,
                              "rows_left_out": found.left_out_rows,
                              "rows_marked": len(found.rows),
                              "seed": seed})


def log_drift(log: list[LogRow], by_part: ArtifactData, parts: list[str], date: str | None,
              seed: int, level: float) -> None:
    """Add a row for what drift compared, from its published table `by_part`, with each
    interval at confidence `level`."""
    record_action(log, "drift_compared", evidence=by_part.id,
                  reason="The Run file asks for the whole population, so every part can be "
                         "compared with Training.",
                  parameters={"columns": list(by_part.data["predictor"].unique()),
                              "parts": parts, "date_column": date, "seed": seed,
                              "confidence": level})


def log_chart(log: list[LogRow], dataset: str, column: str, chart: ControlChart, date: str,
              evidence: str, *, why: str = "") -> None:
    """Add a row for one weekly control `chart` of a column, along `date`, which periods' steps
    add too: `why` the chart was chosen, where there was a choice, and, for an I-MR chart of
    each week's mean, how many of this column's weeks limits from the spread within weeks would
    leave out."""
    reasons = [why] if why else []
    if chart.chart == "i_mr":
        outside, weeks = chart.outside_within_limits, len(chart.subgroups)
        reasons.append("Each week's mean is one value, and the limits come from how far the "
                       "means move from week to week.")
        if outside is None:
            reasons.append(f"The values of {column} don't differ within any week, so no limits "
                           "could come from the spread there.")
        else:
            reasons.append("Limits from the spread within weeks get narrower the more rows a "
                           f"week has. For {column}, they would leave {number_text(outside)} "
                           f"of its {count_of(weeks, 'week')} "
                           f"({percent_text(outside / weeks)}) outside.")
    record_action(log, "column_charted", column=column, dataset=dataset, evidence=evidence,
                  reason=" ".join(reasons),
                  parameters={"chart": chart.chart, "date_column": date, "rows_read": chart.n,
                              "outside_within_limits": chart.outside_within_limits})


def log_capability(log: list[LogRow], table: ArtifactData, request: dict[str, object],
                   level: float, seed: int, *, has_split_units: bool) -> None:
    """Add a row for the capability of the measure a `request` names, from its published
    `table`, with each interval at confidence `level`, and whether one resamples the Split's
    Units (`has_split_units`)."""
    readings = table.data[["measure", "method", "estimate", "low", "high"]].to_dict("records")
    record_action(log, "capability_read", by=PERSON, column=str(request["column"]),
                  evidence=table.id,
                  reason="The Run file's suite.add asks for this measure against these limits.",
                  parameters={"lower": request["lower"], "upper": request["upper"],
                              "target": request["target"], "date_column": request["date"],
                              "rows_read": table.n, "readings": readings, "confidence": level,
                              "seed": seed, "has_split_units": has_split_units})
