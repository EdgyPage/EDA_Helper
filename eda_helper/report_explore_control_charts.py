"""The weekly control charts of explore's Report (drawn), with a sentence for each week
outside its limits; describe's Report draws its charts with them too. Beside each column's
chart, its process capability where the suite asks for it: its wording, its graph against the
spec limits, drawn from the values the step read, and its table.
"""

from __future__ import annotations

import numpy as np

from . import page, report
from .report_figures import (
    chart_notes_of, drawn_from, figure_drawn_from, table_or_collapsed_html,
)
from .artifacts import artifact_id_of
from .capability import Capability
from .charts_findings import BEYOND_THE_LIMITS, CONTROL_CHART_WORDS, control_chart
from .charts_quality import capability_chart
from .records import ArtifactData, StepInputs
from .report_explore_shared import DISTRIBUTIONS, _artifacts_from, _number_of
from .steps_explore import _analysis_columns
from .steps_explore_control_charts import (
    CapabilityAsked, _capabilities_asked, _capability_of, _capability_units,
    _uncharted_day_counts,
)
from .suite_control_charts import (
    RUN_RULES, ChartPanel, ControlChart, flag_column_of, week_places,
)
from .wording import count_of, joined_as_list, unusual_point_sentence


# The Statistics guide's entries this part links.
CONTROL_CHART_ENTRIES = ("i-mr-chart", "western-electric-rules")
CAPABILITY_ENTRIES = ("process-capability",)
# What a page says of capability where the run was given nothing to measure it against.
NO_SPECIFICATION_HTML = (
    "<p>This run was given no specification limits, so whether the process is capable of "
    "meeting them wasn't measured. To measure it, add a measure's lower and upper limits to "
    "the Run file's <code>suite.add</code>. For a measure named <code>fill_time</code> with a "
    "lower limit of 7 and an upper limit of 13, add "
    "<code>capability:fill_time:7:13</code>.</p>")
# What a flagged moving range is, said above the weeks flagged for one.
JUMP_HTML = (
    "<p>A moving range is how far a week's mean is from the mean of the week before. One "
    "outside its limits is a jump: the two weeks differ by more than neighbouring weeks "
    "usually do.</p>")


def _control_charts_html(inputs: StepInputs, links: report.ReportLinks,
                         profile: dict[str, object]) -> list[str]:
    """Each weekly control chart, drawn from its table, and a sentence for each week beyond
    its limits; after each, its column's capability where the suite asks for it, and then
    each capability with no chart (with no date, none is charted). Then what isn't charted,
    and, where the suite asks for no capability, that none was measured."""
    target = str(profile["target"])
    added = inputs.run_file["suite"]["add"]
    asked = {request.column: request
             for request in _capabilities_asked(added, profile)}
    not_measured = "" if asked else NO_SPECIFICATION_HTML
    units = None
    if asked:
        units = _capability_units(inputs.study_folder, profile)
    shown = []
    for table in _artifacts_from(inputs, DISTRIBUTIONS, artifact_id_of("table:control-chart",
                                                                       target)):
        name = table.title.removesuffix(" week by week")
        chart = control_chart_of(table)
        drawn = control_chart(chart, name, table.id.replace("table:", "graph:", 1),
                              drawn_for=drawn_from(links, table.id),
                              reference_preview=True)
        shown.append(f"<p>{page.escaped_text(table.caption)} "
                     f"{report.guide_links(CONTROL_CHART_ENTRIES, links)}</p>")
        shown.append(figure_drawn_from(drawn, table, links))
        shown.append(unusual_weeks_html(chart, name))
        if name in asked:
            shown.append(_capability_html(asked.pop(name), inputs, links, profile, units))
    shown += [_capability_html(request, inputs, links, profile, units)
              for request in asked.values()]
    not_charted = day_counts_html(_uncharted_day_counts(added, profile, inputs.study_folder))
    if not_charted:
        shown.append(not_charted)
    if shown and not_measured:
        shown.append(not_measured)
    return shown


def day_counts_html(names: list[str]) -> str:
    """Why the columns `names`, which count the days since a date's first, have no weekly
    chart; empty for none."""
    if not names:
        return ""
    words = page.escaped_text(joined_as_list(names))
    counts, rises = ("counts", "it rises") if len(names) == 1 else ("count", "they rise")
    return (f"<p>There is no weekly chart of {words}, which only {counts} the days since the "
            f"first date in a date column: {rises} with the calendar whatever the process "
            "does.</p>")


def _capability_html(request: CapabilityAsked, inputs: StepInputs, links: report.ReportLinks,
                     profile: dict[str, object], units: np.ndarray | None) -> str:
    """A measure's capability against its spec limits, as `request` asks for it, drawn from
    the values the step read (the Training and Validation rows, with `units` their Units)."""
    table = links.artifacts[request.table_id]
    date = profile["date_column"]
    names = [request.column]
    if date is not None:
        names.append(date)
    columns = _analysis_columns(inputs.study_folder, profile, names)
    values, capability = _capability_of(request, columns, units, date, links.level)
    return capability_reading_html(values, capability, request.column, request.graph_id, table,
                                   links)


def capability_reading_html(values: np.ndarray, capability: Capability, column: str,
                            graph_id: str, table: ArtifactData, links: report.ReportLinks
                            ) -> str:
    """The `capability` of the measure `column`: its guide link; its graph against the spec
    limits, drawn from `values`, the values it was read on, under the id `graph_id`; its
    Citation chip; and `table`, the step's table of it, whose caption gives its wording, the
    share outside spec first."""
    chart = capability_chart(values, capability, column, graph_id,
                             drawn_for=drawn_from(links, table.id))
    guide = report.available_guide_links(CAPABILITY_ENTRIES, links)
    return "\n".join([f"<p>{guide}</p>" if guide else "",
                      figure_drawn_from(chart, table, links),
                      report.evidence_html([table.id], links), table_or_collapsed_html(table)])


def control_chart_of(table: ArtifactData) -> ControlChart:
    """The weekly control chart a step's table holds (one row a week: its rows, each panel's
    point, centre line and limits, and each run rule's flags; on every row, the rows with no
    value and the chart's notes), to be drawn. Every such chart is an I-MR chart
    (`suite_control_charts.weekly_chart_of`); its n is the rows behind its weeks."""
    data = table.data
    statistics = [column for column in data.columns if f"{column} centre" in data.columns]
    panels = []
    for position, statistic in enumerate(statistics):
        signals = {}
        for rule in RUN_RULES:
            flags = flag_column_of(position, statistic, rule.name)
            if flags in data.columns:
                signals[rule.name] = np.flatnonzero(data[flags].to_numpy(dtype=bool)).tolist()
        panels.append(ChartPanel(
            statistic=statistic, points=data[statistic].to_numpy(dtype=np.float64),
            center=data[f"{statistic} centre"].to_numpy(dtype=np.float64),
            lower=data[f"{statistic} lower limit"].to_numpy(dtype=np.float64),
            upper=data[f"{statistic} upper limit"].to_numpy(dtype=np.float64),
            signals=signals))
    sizes = data["rows"].to_numpy(dtype=np.int64)
    rows_missing, notes = chart_notes_of(data)
    weeks = data["week"].astype(str).to_numpy()
    return ControlChart(chart="i_mr", subgroups=weeks, places=week_places(weeks),
                        sizes=sizes, panels=panels, n=int(sizes.sum()),
                        rows_missing=rows_missing, notes=notes)


def unusual_weeks_html(chart: ControlChart, name: str) -> str:
    """A sentence for each week whose mean, or whose moving range, lies beyond its limits
    (wording's), collapsed behind a count of them; and a sentence that names the panels no week
    lies beyond the limits of. Where the chart has no limits, that alone."""
    column = page.escaped_text(name)
    if not chart.has_limits:
        return (f"<p>The chart of {column} has no limits, so no week can be called unusual on "
                "it.</p>")
    weeks = count_of(len(chart.subgroups), "week")
    shown = []
    within = []
    for position, panel in enumerate(chart.panels):
        # The first panel's values are the weeks' means.
        statistic = "mean" if position == 0 else panel.statistic
        beyond = panel.signals.get(BEYOND_THE_LIMITS, [])
        if not beyond:
            within.append(statistic)
            continue
        items = []
        for week in beyond:
            limits = (_number_of(panel.lower[week]), _number_of(panel.upper[week]))
            sentence = unusual_point_sentence(
                f"the {statistic} of the week of {chart.subgroups[week]}",
                _number_of(panel.points[week]), CONTROL_CHART_WORDS[chart.chart], limits)
            items.append(f"<li>{page.escaped_text(sentence)}</li>")
        if position > 0:
            shown.append(JUMP_HTML)
        verb = "has" if len(beyond) == 1 else "have"
        shown.append(page.collapsed(f"{len(beyond)} of {name}'s {weeks} {verb} a {statistic} "
                                    "outside its limits: open for each",
                                    f"<ul>{''.join(items)}</ul>"))
    if within:
        shown.append(f"<p>No week of {column}'s {weeks} has a {' or a '.join(within)} outside "
                     "its limits.</p>")
    return "\n".join(shown)
