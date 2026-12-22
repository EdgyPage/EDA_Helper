"""Describe's Population structure, Data stability and Process performance sections."""

from __future__ import annotations

import dataclasses

from . import page, report
from .artifacts import artifact_id_of, artifact_of
from .charts_distributions import level_counts_chart_of_counts
from .charts_findings import BEYOND_THE_LIMITS, control_chart, stability_index_chart
from .charts_quality import capability_chart
from .records import ArtifactData, StepInputs
from .report_describe_shared import (
    CHARTS_DRAWN, MISSING_IDS, ROW_GROUPS_ID, artifacts_with_prefix, clean_dataset_of,
)
from .report_explore_control_charts import (
    CONTROL_CHART_ENTRIES, control_chart_of, unusual_weeks_html,
)
from .report_figures import drawn_from, figure_drawn_from, table_or_collapsed_html
from .report_pages import nothing_to_draw_note
from .run_summary import DRIFT_READ_ID
from .steps_describe import (
    CAPABILITY_ID, CAPABILITY_READ_ID, TOP_TERMS_ID, _capability_reading_of,
)
from .steps_explore import PSI_PARTS_ID
from .text import number_text
from .wording import count_of, joined_as_list

ROW_GROUP_ENTRIES = ("segment-clusters",)
CAPABILITY_ENTRIES = ("process-capability",)
TOP_TERMS_ENTRIES = ("top-terms",)
CHART_PREFIX = "table:control-chart-"
GRAPH_PREFIX = "graph:control-chart"
CAPABILITY_GRAPH_PREFIX = "graph:capability"
# The steps whose results the parts read.
WEEKLY_STEP = "weekly_charts"
ROW_GROUPS_STEP = "row_groups"
# The weekly_charts step's size that counts the weeks its date holds.
WEEKS_SIZE = "W"
ROW_GROUPS_GRAPH_ID = "graph:group-sizes"
STABILITY_GRAPH_ID = "graph:stability-index"


# --- Groups of rows alike ---------------------------------------------------------------------


def row_groups_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """Each group of rows alike, with its rows, then its medians against the other rows';
    then the top terms of each free-text column by each Grouping column's levels."""
    return "\n".join([_groups_alike_html(links), *_top_terms_html(inputs, links)])


def _groups_alike_html(links: report.ReportLinks) -> str:
    """Each group of rows alike, with its rows, then its medians against the other rows'."""
    shown = [f"<p>Groups of selected rows alike in their measures, each told by its median of "
             "each measure against the other rows'. A group describes the rows; it is never "
             f"tested. {report.guide_links(ROW_GROUP_ENTRIES, links)}</p>"]
    if ROW_GROUPS_ID not in links.artifacts:
        shown.append("<p>No groups of rows alike in their measures were found.</p>")
        return "\n".join(shown)
    groups = links.artifacts[ROW_GROUPS_ID]
    sizes = groups.data.drop_duplicates("group")
    items = "".join(f"<li>Group {number_text(int(row['group']))}: "
                    f"{count_of(int(row['rows']), 'row')}.</li>"
                    for row in sizes.to_dict("records"))
    shown += [f"<ul>{items}</ul>",
              "<p>What sets each group apart is in the table below: each group's median of "
              "each measure beside the other rows'.</p>",
              report.evidence_html([ROW_GROUPS_ID], links), table_or_collapsed_html(groups)]
    return "\n".join(shown)


def row_groups_figure(links: report.ReportLinks) -> str:
    """Each group of rows alike drawn by its rows, most first; nothing where none was found.
    Its loops are over the groups, `segments.CLUSTERS` at most, as `_groups_alike_html`'s
    are. The selected rows missing a measure are in no group, so the graph counts them as
    left out."""
    groups = links.artifacts.get(ROW_GROUPS_ID)
    if groups is None:
        return ""
    sizes = groups.data.drop_duplicates("group")
    rows = [int(count) for count in sizes["rows"]]
    names = [f"Group {number_text(int(group))}" for group in sizes["group"]]
    in_no_group = max(links.artifacts[MISSING_IDS[0]].n - groups.n, 0)
    chart = level_counts_chart_of_counts(
        rows, names, in_no_group, "group", ROW_GROUPS_GRAPH_ID,
        drawn_for=drawn_from(links, ROW_GROUPS_ID), title="Rows in each group",
        counted="the rows in one group of rows alike",
        added_caption=("They are the rows missing a measure, which are in no group."
                       if in_no_group else ""))
    return figure_drawn_from(chart, groups, links)


def _top_terms_html(inputs: StepInputs, links: report.ReportLinks) -> list[str]:
    """The top terms of each free-text column by each Grouping column's levels, each table
    with its caption; nothing where the run found none to read."""
    tables = artifacts_with_prefix(inputs, ROW_GROUPS_STEP, TOP_TERMS_ID)
    if not tables:
        return []
    shown = ["<p>The words of each free-text column that set the rows of one level of a "
             "Grouping column apart from the rest, on the selected rows. Each describes the "
             "rows. None is a significance test. "
             f"{report.available_guide_links(TOP_TERMS_ENTRIES, links)}</p>"]
    for table in tables:
        # A table with no word shows its caption, which says so, in place of an empty table.
        shown += [report.evidence_html([table.id], links),
                  table_or_collapsed_html(table) if len(table.data)
                  else f"<p>{page.escaped_text(table.caption)}</p>"]
    return shown


# --- Drift -----------------------------------------------------------------------------------


def drift_read_html(links: report.ReportLinks) -> str:
    """State in the Summary which parts supplied Predictor values to the drift checks."""
    read = links.artifacts.get(DRIFT_READ_ID)
    if read is None or not read.data.get("parts"):
        return ""
    parts = joined_as_list([part.capitalize() for part in read.data["parts"]], "and")
    shown = (f"<p>The drift checks read measured column values from {page.escaped_text(parts)}."
             " These columns serve as Predictors for comparing the Split parts.")
    return f"{shown}</p>{report.evidence_html([DRIFT_READ_ID], links)}"


def stability_figure(links: report.ReportLinks) -> str:
    """Each Predictor's PSI between the Training part and each later part; a line saying why
    there is nothing to draw where no Predictor was compared."""
    table = links.artifacts.get(PSI_PARTS_ID)
    if table is None or table.data.empty:
        return nothing_to_draw_note("No Predictor was compared between the Split parts, so "
                                    "there is no PSI to draw.")
    chart = stability_index_chart(table.data, table.n, STABILITY_GRAPH_ID,
                                  drawn_for=drawn_from(links, table.id))
    return figure_drawn_from(chart, table, links)


# --- Each measure week by week ----------------------------------------------------------------


def weekly_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """Each weekly control chart, the first `CHARTS_DRAWN` drawn from their tables, with a
    sentence for each week beyond its limits; a sentence saying why there is none where there
    is none."""
    tables = artifacts_with_prefix(inputs, WEEKLY_STEP, CHART_PREFIX)
    reads = artifacts_with_prefix(inputs, WEEKLY_STEP, f"{CAPABILITY_READ_ID}-")
    requests = {str(artifact.data["column"]): artifact.data for artifact in reads}
    charted = [table.title.removesuffix(" week by week") for table in tables]
    shown = []
    if requests:
        shown.append("<p>Capability alone cannot establish process stability. "
                     "You can report the fraction outside specification for the rows observed. "
                     "Before using capability to predict future performance, check that the "
                     "process is stable on a control chart for that measure.</p>")
    if not tables:
        why = ("no column the Run file's period_columns names is a date of the Clean "
               "dataset, so nothing is charted week by week")
        if inputs.earlier[WEEKLY_STEP].sizes.get(WEEKS_SIZE, 0):
            why = ("no measure or yes/no column holds values in 2 or more weeks of its date, "
                   "so none is charted week by week")
        shown.append(f"<p>There is no weekly chart: {why}.</p>")
    if len(tables) > CHARTS_DRAWN:
        shown.append(f"<p>Of the {count_of(len(tables), 'weekly chart')}, the first "
                     f"{number_text(CHARTS_DRAWN)} are drawn. Each of the others is told by "
                     "its weeks beyond the limits, and its Citation chip opens its table's "
                     "Data packet file, which holds every week.</p>")
    for drawn_so_far, (table, name) in enumerate(zip(tables, charted, strict=True)):
        chart = control_chart_of(_with_weeks_beyond_the_limits(table))
        shown.append(f"<p>{page.escaped_text(table.caption)} "
                     f"{report.guide_links(CONTROL_CHART_ENTRIES, links)}</p>")
        if drawn_so_far < CHARTS_DRAWN:
            graph_id = artifact_id_of(GRAPH_PREFIX, table.id.removeprefix(CHART_PREFIX))
            drawn = control_chart(chart, name, graph_id,
                                  drawn_for=drawn_from(links, table.id))
            shown.append(figure_drawn_from(drawn, table, links))
        shown.append(report.evidence_html([table.id], links))
        shown.append(unusual_weeks_html(chart, name))
        if name in requests:
            shown.append(_capability_html(requests[name], inputs, links))
    shown += [_capability_html(request, inputs, links)
              for column, request in requests.items() if column not in charted]
    return "\n".join(shown)


def _capability_html(request: dict[str, object], inputs: StepInputs,
                     links: report.ReportLinks) -> str:
    """A measure's capability against its spec limits, as the capability request `request`
    (a `CAPABILITY_READ_ID` Artifact's data) asked for it: its wording, the share outside
    spec first, its graph, drawn from the values the step read, and its table."""
    column = str(request["column"])
    table = artifact_of(inputs.earlier[WEEKLY_STEP], artifact_id_of(CAPABILITY_ID, column))
    values, reading = _capability_reading_of(
        inputs.study_folder / clean_dataset_of(links), request, links.level)
    chart = capability_chart(values, reading, column,
                             artifact_id_of(CAPABILITY_GRAPH_PREFIX, column),
                             drawn_for=drawn_from(links, table.id))
    guide = report.available_guide_links(CAPABILITY_ENTRIES, links)
    return "\n".join([f"<p>{guide}</p>" if guide else "",
                      figure_drawn_from(chart, table, links),
                      report.evidence_html([table.id], links), table_or_collapsed_html(table)])


def _with_weeks_beyond_the_limits(table: ArtifactData) -> ArtifactData:
    """A weekly chart's table, each week whose point (the first panel's) lies beyond the
    limits the table holds for it flagged, as the chart draws it: describe's step tabulates
    the points and limits, not the flags."""
    data = table.data.copy()
    statistic = next(column for column in data.columns if f"{column} centre" in data.columns)
    points = data[statistic].to_numpy(dtype=float)
    data[BEYOND_THE_LIMITS] = ((points > data[f"{statistic} upper limit"].to_numpy(dtype=float))
                               | (points < data[f"{statistic} lower limit"]
                                  .to_numpy(dtype=float)))
    return dataclasses.replace(table, data=data)
