"""A column's distribution on its card in prepare's Report: a category's levels (the 10 with
the most rows, then "Other") drawn from its profile, and a number's or a date's histogram
drawn from its bins.
"""

from __future__ import annotations

import numpy as np

from . import page, report
from .artifacts import artifact_id_of
from .cache import Histogram
from .charts_distributions import MOST_LEVELS, histogram_chart_of, level_counts_chart_of_counts
from .lineage import stands
from .records import StepInputs
from .report_prepare_shared import _summary_rows
from .steps_prepare import DATE_COLUMNS_ID, HISTOGRAMS_ID, POWER_TRANSFORMS_ID, PROFILE_ID
from .text import number_text
from .wording import count_of


# The decided types whose levels a card draws from the column's profile.
LEVEL_TYPES = ("categorical", "ordinal", "boolean")


SKEW_ENTRY = "skew-and-qq-correlation"


# The guide entry on a histogram's bins, which `cache.histogram_of` chooses by the
# Freedman–Diaconis rule, its `rule` saying so.
HISTOGRAM_ENTRY = "freedman-diaconis-bins"


FREEDMAN_DIACONIS = "Freedman–Diaconis"


def _distribution_html(inputs: StepInputs, links: report.ReportLinks,
                       profile: dict[str, object], position: int) -> str:
    """What the column's values look like, from what the Data packet holds of them: its
    first different values as read; a category's rows at each level, drawn from its
    profile; a number's or a date's histogram, drawn from the bins the transform step
    counted; a number's skew; a date's first and last day."""
    column = str(profile["column"])
    decided = str(_summary_rows(links)[column]["decided_type"])
    examples = "; ".join(str(value) for value in profile["examples"])
    shown = (f"<p>The first different values it holds, as read: "
             f"{page.escaped_text(examples)}.</p>")
    if decided in LEVEL_TYPES and profile["values"] > 0:
        return f"{shown}{_levels_figure(inputs, links, profile, decided, position)}"
    shown += _histogram_figure(links, profile, position)
    measured = _row_for_column(links, POWER_TRANSFORMS_ID, "predictor", column)
    if measured is not None:
        shown += (f'<p class="numbers">Its skew is {number_text(measured["skew"])}, and the '
                  "correlation of its normal Q–Q plot is "
                  f'{number_text(measured["qq_correlation"])}, where 1 is a straight line '
                  f'(<span class="n">n = {number_text(int(measured["rows"]))}</span>; '
                  f'<span class="method">{report.guide_link(SKEW_ENTRY, links)}</span>). '
                  f'{page.escaped_text(str(measured["reason"]))} Evidence: '
                  f"{report.citation_chips([POWER_TRANSFORMS_ID], links)}</p>")
    dated = _row_for_column(links, DATE_COLUMNS_ID, "column", column)
    if dated is not None:
        shown += (f'<p class="numbers">Its dates run from '
                  f'{page.escaped_text(str(dated["first_date"]))} to '
                  f'{page.escaped_text(str(dated["last_date"]))} (<span class="n">n = '
                  f'{number_text(int(dated["rows_present"]))}</span> rows with a date). '
                  "Evidence: "
                  f"{report.citation_chips([DATE_COLUMNS_ID], links)}</p>")
    return shown


def _row_for_column(links: report.ReportLinks, artifact_id: str, key: str,
                    column: str) -> dict[str, object] | None:
    """The row of the table Artifact `artifact_id` whose `key` is `column`; None where the
    run made no such table or it has no such row."""
    if artifact_id not in links.artifacts:
        return None
    for row in links.artifacts[artifact_id].data.to_dict("records"):
        if row[key] == column:
            return row
    return None


def _levels_figure(inputs: StepInputs, links: report.ReportLinks, profile: dict[str, object],
                   decided: str, position: int) -> str:
    """A category's rows at each level, as `level_counts_chart_of_counts` draws them, from
    the counts its profile keeps. Where the profile counts every level, the chart draws them all
    (its 10 with the most rows, then the rest as Other); where it keeps only its levels with
    the most rows, the 10 with the most rows are drawn and every other value present is one
    Other bar, its rows the values present less those counted. The graph's data is the
    profile, so its caption links that file."""
    column = str(profile["column"])
    levels, rows, method = _levels_and_rows(inputs, profile, decided)
    no_value = int(profile["rows_checked"]) - int(profile["values"])
    chart = level_counts_chart_of_counts(
        rows, levels, no_value, column, artifact_id_of("graph:levels", str(position)),
        drawn_for=report.drawn_from(links, PROFILE_ID), ordered=method != "",
        added_caption=(f"Each level is a value as read, after any Cleaning script. Counts "
                       f"from {PROFILE_ID}, linked here after the graph's own files."))
    if method == "":
        method = chart.method
    return report.add_figure(chart, links, sources=[links.artifacts[PROFILE_ID]],
                             method=method)


def _histogram_figure(links: report.ReportLinks, profile: dict[str, object],
                      position: int) -> str:
    """A number's or a date's histogram, as `histogram_chart_of` draws it, from the bins
    the transform step counted over every row (a date's as days since its first day), whose
    file its caption links, then the guide entry on its bins where the Freedman–Diaconis rule
    chose them; nothing for a column it has no bins for."""
    if HISTOGRAMS_ID not in links.artifacts:
        return ""
    column = str(profile["column"])
    bins = links.artifacts[HISTOGRAMS_ID].data
    rows = bins[bins["column"] == column]
    if len(rows) == 0:
        return ""
    edges = np.append(rows["bin start"].to_numpy(dtype=float),
                      float(rows["bin end"].iloc[-1]))
    counts = rows["rows"].to_numpy(dtype=np.int64)
    histogram = Histogram(edges=edges, counts=counts, n=int(counts.sum()),
                          rule=str(rows["bins"].iloc[0]))
    chart = histogram_chart_of(
        histogram, int(profile["rows"]), column,
        artifact_id_of("graph:histogram", str(position)),
        drawn_for=report.drawn_from(links, HISTOGRAMS_ID),
        x_title=str(rows["measured as"].iloc[0]),
        added_caption=f"Bins from {HISTOGRAMS_ID}, linked here after the graph's own "
                      "files.")
    figure = report.add_figure(chart, links, sources=[links.artifacts[HISTOGRAMS_ID]])
    if not histogram.rule.startswith(FREEDMAN_DIACONIS):
        return figure
    return (f'{figure}<p><span class="method">The Statistics guide explains its bins: '
            f"{report.guide_link(HISTOGRAM_ENTRY, links)}</span>.</p>")


def _levels_and_rows(inputs: StepInputs, profile: dict[str, object], decided: str
                     ) -> tuple[list[str], list[int], str]:
    """The levels to draw, their rows, and the method where it isn't the chart's own (empty
    where it is). An ordinal's levels keep their decided order. A column with more levels
    than its profile counts one by one gets its MOST_LEVELS levels with the most rows, then
    one "Other" level holding every other value present, in that order."""
    counts = profile["top_levels"]
    order = _order_of(inputs, profile, decided)
    levels = [level for level in order if level in counts]
    levels += [level for level in counts if level not in levels]
    rows = [int(counts[level]) for level in levels]
    rows_left = int(profile["values"]) - sum(rows)
    if rows_left == 0:
        method = ""
        if len(order) > 0:
            method = "Every level, in the levels' own order"
        return levels, rows, method
    levels_left = int(profile["distinct"]) - MOST_LEVELS
    other = f"Other ({count_of(levels_left, 'level')})"
    if not profile["distinct_is_exact"]:
        other = f"Other ({number_text(levels_left)} or more levels)"
    kept_rows = rows[:MOST_LEVELS]
    return ([*levels[:MOST_LEVELS], other],
            [*kept_rows, int(profile["values"]) - sum(kept_rows)],
            f"The {MOST_LEVELS} levels with the most rows, most rows first, then every other "
            "value present as Other: its rows are the values present less those of the "
            f"levels the profile counts one by one")


def _order_of(inputs: StepInputs, profile: dict[str, object], decided: str) -> list[str]:
    """An ordinal's levels in their decided order: the order its type Decision gave, or else
    the one proposed; empty for any other type."""
    if decided != "ordinal":
        return []
    order = list(profile["change"].get("order", []))
    decision = report.decision_of(f"type:{profile['column']}", inputs)
    if stands(decision, ("change",)):
        if isinstance(decision.new_value, list):
            order = list(decision.new_value)
        elif isinstance(decision.new_value, dict):
            order = list(decision.new_value.get("order", order))
    return [str(level) for level in order]
