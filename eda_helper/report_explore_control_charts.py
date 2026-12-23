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
)
from .suite_control_charts import CHARTS, RUN_RULES, ChartPanel, ControlChart
from .wording import count_of, unusual_point_sentence


# The Statistics guide's entries this part links.
CONTROL_CHART_ENTRIES = ("i-mr-chart", "western-electric-rules")
CAPABILITY_ENTRIES = ("process-capability",)


def _control_charts_html(inputs: StepInputs, links: report.ReportLinks,
                         profile: dict[str, object]) -> list[str]:
    """Each weekly control chart, drawn from its table, and a sentence for each week beyond
    its limits; after each, its column's capability where the suite asks for it, and then
    each capability with no chart (with no date, none is charted)."""
    target = str(profile["target"])
    asked = {request.column: request
             for request in _capabilities_asked(inputs.run_file["suite"]["add"], profile)}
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
    return shown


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
    value and the chart's notes), to be drawn. Its chart is the one its caption names; its n
    the rows behind its weeks."""
    data = table.data
    chart_names = [row.name for row in CHARTS if f"on the {row.name} chart" in table.caption]
    if len(chart_names) != 1:
        raise ValueError(f"The caption of {table.id} no longer names its chart as \"on the "
                         "<chart> chart\", so the Report can't draw it.")
    rules = [rule.name for rule in RUN_RULES if rule.name in data.columns]
    signals = {rule: np.flatnonzero(data[rule].to_numpy(dtype=bool)).tolist()
               for rule in rules}
    statistics = [column for column in data.columns if f"{column} centre" in data.columns]
    panels = []
    for position, statistic in enumerate(statistics):
        panel_signals = {}
        if position == 0:
            panel_signals = signals
        panels.append(ChartPanel(
            statistic=statistic, points=data[statistic].to_numpy(dtype=np.float64),
            center=data[f"{statistic} centre"].to_numpy(dtype=np.float64),
            lower=data[f"{statistic} lower limit"].to_numpy(dtype=np.float64),
            upper=data[f"{statistic} upper limit"].to_numpy(dtype=np.float64),
            signals=panel_signals))
    sizes = data["rows"].to_numpy(dtype=np.int64)
    rows_missing, notes = chart_notes_of(data)
    return ControlChart(chart=chart_names[0], subgroups=data["week"].astype(str).to_numpy(),
                        sizes=sizes, panels=panels, n=int(sizes.sum()),
                        rows_missing=rows_missing, notes=notes)


def unusual_weeks_html(chart: ControlChart, name: str) -> str:
    """A sentence for each week whose point lies beyond its limits (wording's), collapsed
    behind a count of them; a sentence saying so where none does."""
    panel = chart.panels[0]
    beyond = panel.signals.get(BEYOND_THE_LIMITS, [])
    weeks = count_of(len(chart.subgroups), "week")
    if not beyond:
        return f"<p>No week of {page.escaped_text(name)}'s {weeks} lies outside its limits.</p>"
    words = CONTROL_CHART_WORDS.get(chart.chart, chart.chart)
    items = []
    for week in beyond:
        limits = (_number_of(panel.lower[week]), _number_of(panel.upper[week]))
        sentence = unusual_point_sentence(f"the week of {chart.subgroups[week]}",
                                          _number_of(panel.points[week]), words, limits)
        items.append(f"<li>{page.escaped_text(sentence)}</li>")
    return page.collapsed(f"{len(beyond)} of {name}'s {weeks} lie outside their limits: "
                          "open for each", f"<ul>{''.join(items)}</ul>")
