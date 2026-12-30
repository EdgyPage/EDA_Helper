"""Week by week in periods' Report: the Grouping column's group sizes and Leads, and each
Predictor's control chart with the weeks beyond its limits and the calendar's spikes the data
can't explain.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import page, report
from .report_figures import add_figure, artifact_table_html, chart_notes_of, drawn_from
from .report_statements import claim_html
from .artifacts import artifact_id_of
from .charts_findings import BEYOND_THE_LIMITS, control_chart, segment_gaps_chart
from .period_search import SHORTEST_WEEKS, PeriodSearch
from .period_search import id_name_of_parts
from .records import ArtifactData, StepInputs
from .report_explore_control_charts import day_counts_html
from .report_periods_shared import _artifact, _artifacts_starting, _claims_citing
from .report_results import folder_lineage
from .suite_control_charts import (
    CHARTS, ChartPanel, ControlChart, day_count_columns_of, week_places,
)
from .text import number_text
from .wording import count_of


LEADS_ENTRY = "leads"


MISSES_ENTRY = "segment-error-measures"


UNIT_INTERVAL_ENTRY = "unit-resampled-interval"


RUN_RULES_ENTRY = "western-electric-rules"


# The measures of a Segment table drawn as dots, a number's then a yes or no's, where the
# table has them.
MISS_MEASURES = ("median_error", "p90_error", "large_miss_share", "auc")


# The panel of an I-MR chart that measures each jump from one week to the next.
MOVING_RANGE = "moving range"


MANY_BEYOND = 4  # more than one week in this many beyond the limits is many


# --- The Grouping column week by week, and its Leads ------------------------------------------


def _grid_html(inputs: StepInputs, links: report.ReportLinks, searches: list[PeriodSearch],
               targets: list[str]) -> str:
    """Each Grouping column's groups week by week, with each group's size, and each Target's
    misses and Leads among them."""
    grids = _artifacts_starting(links, "table:grid-")
    if not grids:
        return ("<p>The Run file names no Grouping column, so there is no grid of groups "
                "week by week, and no Lead.</p>")
    shown = [f"<p>Beside the Periods, the groups of each Grouping column week by week, each "
             "with its size, and the groups where the models miss more, on the Validation "
             "part: Leads, pointers for qualitative research, never findings. A Lead's gap "
             "must persist into later data to pass every check. With under three years of "
             "history that can't be tested, so a Lead here is partial. With three or more "
             "years it is tested only on the Confirmation part, which a periods run never "
             "opens, so a periods run on three or more years raises no Lead, and explore "
             "raises it instead. "
             f"{report.guide_links([LEADS_ENTRY, MISSES_ENTRY], links)}</p>"]
    for grid in grids:
        shown.append(_group_sizes_html(grid, links))
    for target in targets:
        for name in _leads_names_of(searches, target):
            shown.append(_leads_html(inputs, links, name, target))
    return "\n".join(shown)


def _leads_names_of(searches: list[PeriodSearch], target: str) -> list[str]:
    """The name of each Leads table of `target`, one for each Clean dataset and Grouping
    column searched apart, as step 2 names it, such as `clean-shifts-1-staffing-site`."""
    names = [id_name_of_parts(search.clean_dataset, target, search.grouping_column)
             for search in searches
             if search.target == target and search.grouping_column is not None]
    return list(dict.fromkeys(names))


def _group_sizes_html(grid: ArtifactData, links: report.ReportLinks) -> str:
    """Each group's rows, Validation rows and weeks with rows, summed from the grid, then the
    whole grid, collapsed."""
    data = grid.data
    sizes = data.groupby("group", sort=False).agg(
        rows=("rows", "sum"), validation_rows=("validation_rows", "sum"),
        weeks_with_rows=("week", "count")).reset_index()
    collapsed = page.collapsed(
        f"{grid.title}: {count_of(len(data), 'table row')}, open to read",
        artifact_table_html(grid))
    return (f'<div class="numbers"><p><b>{page.escaped_text(grid.title)}</b>: each group\'s '
            f'size over every week (<span class="n">n = {number_text(grid.n)}</span> rows '
            f"with a date). Evidence: {report.citation_chips([grid.id], links)}</p>"
            f'<div class="table-scroll">{page.data_table(sizes)}</div></div>{collapsed}')


def _leads_html(inputs: StepInputs, links: report.ReportLinks, name: str, target: str) -> str:
    """One Target's misses in each group of a Grouping column, drawn as dots, and its Leads,
    each claim repeated; `name` names both tables."""
    leads = links.artifacts[artifact_id_of("table:leads", name)]
    shown = [f"<h3>{page.escaped_text(leads.title)}, for {page.escaped_text(target)}</h3>"]
    misses = _artifact(links, artifact_id_of("table:segment-misses", name))
    if misses is not None:
        measures = [measure for measure in MISS_MEASURES
                    if f"{measure}_low" in misses.data.columns]
        chart = segment_gaps_chart(misses.data, measures, target,
                                   artifact_id_of("graph:segment-misses", name),
                                   drawn_for=drawn_from(links, misses.id))
        caption = f"{misses.caption} {chart.artifact.caption}"
        figure = add_figure(chart, links, sources=[misses], caption=caption)
        guides = report.guide_links([MISSES_ENTRY, UNIT_INTERVAL_ENTRY], links)
        shown.append(f"<p>{guides}</p>{figure}")
    shown += [claim_html(claim, links) for claim in _claims_citing(inputs, [leads.id])]
    shown.append(artifact_table_html(leads))
    return "\n".join(shown)


def calendar_effect_sentence(span: str, seen: str) -> str:
    """The plain sentence for a calendar effect the data can't explain: `span`
    names when (such as "the weeks of 23 and 30 December 2024") and `seen` what the data show
    then (such as "minutes ran 40% above the rest of the year"). It is named, never modelled
    away."""
    return (f"Not explained by the data: {span}, when {seen}. No column in this run accounts "
            f"for it; its rows stay in every result above. What it was, such as a holiday "
            f"or a staffing change, is yours to judge.")


# --- Each Predictor week by week, and the weeks the data can't explain -----------------------


def _control_charts_of(links: report.ReportLinks, searches: list[PeriodSearch]
                       ) -> list[tuple[str, ArtifactData]]:
    """Each control chart step 3 made, with its Predictor, from the searches of every row."""
    charts = {}
    for search in searches:
        if search.segment is not None:
            continue
        for predictor in search.predictors:
            name = artifact_id_of("table:control-chart", search.clean_dataset,
                                  search.date_column, predictor)
            start = f"{name}-"
            for artifact in _artifacts_starting(links, start):
                charts[artifact.id] = (predictor, artifact)
    return list(charts.values())


def _chart_of(artifact: ArtifactData, chart_name: str) -> ControlChart:
    """A control chart as step 3's table holds it, one row per week and panel."""
    data = artifact.data
    panels = []
    for statistic, rows in data.groupby("panel", sort=False):
        flagged = rows["flagged"].fillna("").astype(str).tolist()
        signals: dict[str, list[int]] = {}
        for position, rules in enumerate(flagged):
            for rule in rules.split():
                signals.setdefault(rule, []).append(position)
        panels.append(ChartPanel(statistic=str(statistic),
                                 points=rows["point"].to_numpy(dtype=float),
                                 center=rows["center"].to_numpy(dtype=float),
                                 lower=rows["lower"].to_numpy(dtype=float),
                                 upper=rows["upper"].to_numpy(dtype=float), signals=signals))
    first = data[data["panel"] == panels[0].statistic]
    rows_missing, notes = chart_notes_of(first)
    weeks = first["week"].astype(str).to_numpy()
    return ControlChart(chart=chart_name, subgroups=weeks, places=week_places(weeks),
                        sizes=first["rows"].to_numpy(dtype=np.int64), panels=panels,
                        n=artifact.n, rows_missing=rows_missing, notes=notes)


def _chart_name_of(artifact: ArtifactData) -> str:
    """A control chart's name, the end of its Artifact's id: "i_mr"."""
    return artifact.id.rsplit("-", 1)[1]


def _day_counts_html(study_folder: Path, searches: list[PeriodSearch]) -> str:
    """Which Predictors of `searches` aren't charted for counting the days since a date's
    first, and why."""
    names: dict[str, None] = {}
    for search in searches:
        day_counts = day_count_columns_of(folder_lineage([study_folder / search.clean_dataset]))
        names |= dict.fromkeys(name for name in search.predictors if name in day_counts)
    return day_counts_html(list(names))


def _week_by_week_html(links: report.ReportLinks, searches: list[PeriodSearch],
                       study_folder: Path) -> str:
    """Each measured, counted or yes/no Predictor's control chart, week by week, on every
    row, and why a count of days has none."""
    charts = _control_charts_of(links, searches)
    not_charted = _day_counts_html(study_folder, searches)
    if not charts and not_charted:
        return not_charted
    if not charts:
        return ("<p>No Predictor here is measured, counted or a yes or no with values that "
                "vary, so none is charted week by week.</p>")
    guides = {row.name: row.guide for row in CHARTS}
    shown = ["<p>Each Predictor that is measured, counted or a yes or no, week by week on "
             "every row, as a control chart: a week beyond its limits is unusual against "
             "this process's own spread, a week to look at, never a verdict.</p>"]
    for predictor, artifact in charts:
        name = _chart_name_of(artifact)
        chart = control_chart(_chart_of(artifact, name), predictor,
                              artifact.id.replace("table:", "graph:", 1),
                              drawn_for=drawn_from(links, artifact.id))
        figure = add_figure(chart, links, sources=[artifact],
                            caption=artifact.caption)
        shown.append(f"<p>{report.predictor_link(predictor)}: "
                     f"{_beyond_html(artifact.data)} "
                     f"{report.guide_links([guides[name], RUN_RULES_ENTRY], links)}</p>"
                     f"{figure}")
    return "\n".join([*shown, not_charted])


def _beyond_html(data: pd.DataFrame) -> str:
    """How many weeks lie beyond the limits of a control chart's first panel, and what many
    of them mean; then how many lie beyond another panel's, where any does; or that the chart
    has no limits."""
    first = data[data["panel"] == data["panel"].iloc[0]]
    if first["upper"].isna().all():
        return ("It has no limits, so no week can be said to lie beyond them.")
    beyond = int(_beyond_the_limits(first).sum())
    said = (f"{number_text(beyond)} of its {count_of(len(first), 'week')} lie beyond the "
            f"limits of its {page.escaped_text(str(first['panel'].iloc[0]))} panel.")
    if beyond * MANY_BEYOND > len(first):
        said = (f"{said} That many weeks beyond the limits means the weeks differ by more "
                "than their own week-to-week spread, as Periods would make them.")
    for statistic, panel in list(data.groupby("panel", sort=False))[1:]:
        count = int(_beyond_the_limits(panel).sum())
        if count:
            said += (f" {count_of(count, 'week')} {'lies' if count == 1 else 'lie'} beyond the "
                     f"limits of its {page.escaped_text(str(statistic))} panel.")
    return said


def _calendar_html(links: report.ReportLinks, searches: list[PeriodSearch]) -> str:
    """Each spike on an I-MR chart: a run of one or two weeks beyond its limits, too short to
    be a Period, whose jump in and jump back its moving range both flag; named plainly as a
    calendar effect the data can't explain."""
    named = []
    for predictor, artifact in _control_charts_of(links, searches):
        named += _spikes_html(predictor, artifact, links)
    opening = (f"<p>A Period is at least {count_of(SHORTEST_WEEKS, 'week')} long, so a week "
               "or two that jumps beyond a control chart's limits and straight back can't be "
               "one: such as a holiday week. Each such spike on an I-MR chart, whose moving "
               "range flags both the jump in and the jump back, is named here rather than "
               "modelled away. A single week just beyond the limits, which the moving range "
               "doesn't flag, isn't named: with Periods in the data, the limits drawn over "
               "every week put some ordinary weeks of a high or low Period beyond them.</p>")
    if not named:
        return f"{opening}<p>No I-MR chart here has such a spike, so no week is named.</p>"
    spikes = "\n".join(named)
    return f"{opening}{spikes}"


def _spikes_html(predictor: str, artifact: ArtifactData, links: report.ReportLinks
                 ) -> list[str]:
    """Each spike on a control chart with a moving range panel, as its sentence: a run of
    fewer than SHORTEST_WEEKS neighbouring weeks its first panel flags beyond the limits,
    where the moving range also flags the jump into its first week and the jump out after its
    last; none for a chart with no moving range."""
    panels = {str(statistic): rows.reset_index(drop=True)
              for statistic, rows in artifact.data.groupby("panel", sort=False)}
    if MOVING_RANGE not in panels:
        return []
    location = list(panels.values())[0]
    beyond = _beyond_the_limits(location)
    jumps = _beyond_the_limits(panels[MOVING_RANGE])
    shown = []
    for run in _runs_of(beyond, week_places(location["week"].astype(str).to_numpy())):
        after = run[-1] + 1
        if len(run) >= SHORTEST_WEEKS or after == len(jumps):
            continue
        if not (jumps[run[0]] and jumps[after]):
            continue
        weeks = location.iloc[run]
        span = f"the week of {weeks['week'].iloc[0]}"
        if len(run) > 1:
            span = f"the weeks of {' and '.join(weeks['week'].astype(str))}"
        points = " and ".join(number_text(float(point)) for point in weeks["point"])
        seen = (f"{predictor} stood at {points} on its control chart, beyond its limits of "
                f"{number_text(float(weeks['lower'].iloc[0]))} to "
                f"{number_text(float(weeks['upper'].iloc[0]))}")
        shown.append(f'<p class="numbers">'
                     f"{page.escaped_text(calendar_effect_sentence(span, seen))} "
                     f'<span class="n">n = {number_text(int(weeks["rows"].sum()))}</span> '
                     "rows. "
                     f"Evidence: {report.citation_chips([artifact.id], links)}</p>")
    return shown


def _beyond_the_limits(panel: pd.DataFrame) -> np.ndarray:
    """Whether each week of a control chart's panel lies beyond its limits (run rule 1): its
    `flagged` rules, each set apart by a space, name it."""
    named = rf"(?:^|\s){re.escape(BEYOND_THE_LIMITS)}(?:\s|$)"
    flagged = panel["flagged"].fillna("").astype(str)
    return flagged.str.contains(named, regex=True).to_numpy(dtype=bool)


def _runs_of(flags: np.ndarray, places: np.ndarray) -> list[list[int]]:
    """The positions of `flags` that are set, in runs whose weeks, by their `places`, follow
    one another."""
    runs: list[list[int]] = []
    for position in np.flatnonzero(flags):
        if runs and places[runs[-1][-1]] == places[position] - 1:
            runs[-1].append(int(position))
        else:
            runs.append([int(position)])
    return runs
