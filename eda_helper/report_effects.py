"""Publish the saved Effects evidence under six Topics.

Keep contradictions beside estimates and requested scenarios. Show independent
checks of the estimates in Confirmation.
"""

from __future__ import annotations

from dataclasses import replace

import pandas as pd

from . import page, report, report_shared_topics
from .artifacts import artifact_id_of
from .charts_findings import CSS as CHART_CSS
from .charts_findings import causal_graph_chart
from .effects_models import EVERY_UNIT, YES_NO_UNITS
from .graph import CausalGraph, columns_of
from .records import ArtifactData, LineageEntry, StepInputs
from .refusals import refuse
from .report import (
    ReportLinks, ReportPlan, artifact_table_html, citation_chips, decision_of, drawn_from,
    add_figure, guide_link, ledger_entries_of, links_of, predictor_link, proposal_html,
    target_sections,
)
from .report_effects_checks import (
    GRAPH_CHECK_ENTRY, SEARCH_ENTRY, _check_sentence_html, _checks_html, _search_html,
)
from .report_effects_read import _Read, _graph_version_id_of, _read_of
from .report_effects_targets import (
    EFFECT_ENTRY, _confirmation_html, _contradicted_html, _drawn_ledger_ids, _evaluation_html,
    _network_html, _reason_text, _target_html, _what_if_html,
)
from .report_pages import Section
from .report_shared_topics import Part
from .rules import sentence_of
from .steps_effects import (
    ADJUSTMENT_SETS_ID, BEST_LEVEL_ENTRY, CHECK_METHOD, DRAWN_GRAPH_ID, GRAPHS_READ_ID,
    ROBUSTNESS_ID, SEARCH_METHOD, WHAT_IF_ID, _is_searched,
)
from .suite_models import model_row
from .text import number_text, percent_text
from .units import EDGES_ARTIFACT_ID, NODES_ARTIFACT_ID, REACHED_THE_END
from .wording import count_of, graph_conditional_sentence


# The Workflow's own sections, by anchor and heading, in the page's order.
RUN_PLAN = ("run-plan", "The Run plan")
UNITS = ("units", "The Units, followed across the Nodes")
CHECKS = ("graph-checks", "Each Causal graph checked against the data")
SEARCH = ("graph-search", "The graph the data suggest")
ESTIMATES = ("estimates", "How each estimate is made")
ROBUSTNESS = ("robustness", "How sturdy each estimate is")
ADJUSTMENT_ENTRY = "adjustment-sets"
CONTRAST_ENTRY = "percentile-contrast"
CONDITIONAL_ENTRY = "if-the-drawn-graph-is-right"
SENSITIVITY_ENTRIES = ("e-value", "robustness-value")
# How the effects step's Test ledger methods open ("total-effect model (OLS)" and the rest).
EFFECT_METHOD = "total-effect model"
# The column of the Units table counting each Node's Units with an event.
UNITS_COUNTED = "Units with an event counted"
# units.py's table of each edge against the times: its columns of the Units first at the
# edge's second Node, and their share.
EDGE_AGAINST = "Units at 'to' first, beyond the leeway"
EDGE_AGAINST_SHARE = "share at 'to' first, beyond the leeway"
# How a Node's box marks an estimate under a graph with no path from it to the Target.
CHECK_MARK = "(a check)"


def effects_report(inputs: StepInputs) -> ReportPlan:
    """Plan the Effects Topics and record the held-out evidence made available."""
    lineage = report.steps_lineage(inputs)
    links = links_of(inputs, _predictors_of(inputs, lineage))
    read = _read_of(inputs, links)
    graphs, notices, seconds = report.requested_graphs(inputs, links)
    previews = report.exposure_scopes(
        inputs, dict.fromkeys(read.record["clean_datasets"], read.targets))
    scope = ("Effects compares estimates under the drawn graphs. Passing the checks "
             "leaves open whether the graph is right and complete.")
    reasons = {}
    if not inputs.run_file["effects"]["what_if"]:
        reasons["what_if_analysis"] = "No what-if scenarios were requested."
    return report.plan_of(
        inputs, links, scope, notices, graph_seconds=seconds, graphs=graphs, previews=previews,
        inapplicable=reasons, lineage=lineage, method_entries=_method_entries_of(inputs),
        rows_dropped=_rows_dropped_of(read, links), data_names=_data_names_of(read),
        css=list(CHART_CSS))


def _target_parts(bodies: list[tuple[str, str]]) -> list[Part]:
    return [Part.of(section)
            for section in target_sections(bodies)]


def causal_structure(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    return [report.section("drawn-graphs", "The drawn graphs", _opening_html(read, links)),
            report.section(*RUN_PLAN, _run_plan_html(inputs, links)),
            report.section(*UNITS, _units_html(read, links)),
            report.section(*SEARCH, _search_html(read, inputs, links))]


def graph_evaluation(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    return [report.section(*CHECKS, _checks_html(read, inputs, links)),
            *target_sections([(target, _evaluation_html(read, target, links))
                               for target in read.targets])]


def effect_estimation(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    return report_shared_topics.effect_estimation([
        Part(key=ESTIMATES[0], heading=ESTIMATES[1], body=_estimates_html(read, links)),
        *_target_parts([(target, _target_html(read, target, links))
                        for target in read.targets])])


def robustness_and_sensitivity(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    return [report.section(*ROBUSTNESS, _robustness_html(links))]


def what_if_analysis(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    drawn = [graph for graph in read.graphs if not _is_searched(graph)]
    bodies = []
    for target in read.record["targets"]:
        shown = []
        for graph in drawn:
            version = graph.version
            shown.append(f"<h3>Under {page.escaped_text(version)}</h3>")
            shown += _contradicted_html(read, version, links)
            shown += _network_html(version, target, links)
            questions = links.artifacts.get(artifact_id_of(WHAT_IF_ID, version, target))
            if questions is None:
                refuse(sentence_of("report_publish", "missing_evidence",
                                   topic="what_if_analysis", steps='"node_effects"'))
            shown += _what_if_html(questions, target, links)
        bodies.append((target, "".join(shown)))
    return target_sections(bodies)


def confirmation(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    return report_shared_topics.confirmation(
        _target_parts([(target, "".join(_confirmation_html(read, target, links)))
                       for target in read.targets]))


# --- What the Evidence library reads ----------------------------------------------------------


def _predictors_of(inputs: StepInputs, lineage: list[LineageEntry]) -> list[str]:
    """The columns the estimates read, each with its Lineage on the page: each graph column
    the Unit table made, then any Predictor the Objective names beyond them."""
    predictors = [entry.column for entry in lineage]
    for target in inputs.run_file["objective"]["targets"]:
        predictors += target["predictors"]
    return list(dict.fromkeys(predictors))


def _method_entries_of(inputs: StepInputs) -> dict[str, str]:
    """The Statistics guide entry of each Test ledger method the steps name."""
    entries = {CHECK_METHOD: GRAPH_CHECK_ENTRY, SEARCH_METHOD: SEARCH_ENTRY}
    for entry in ledger_entries_of(inputs):
        if entry.method.startswith(EFFECT_METHOD):
            entries[entry.method] = EFFECT_ENTRY
    return entries


def _rows_dropped_of(read: _Read, links: ReportLinks) -> list[tuple[str, int, int, str]]:
    """The Units that never reached the last Node, which no estimate on a Target holds."""
    last = read.graphs[0].nodes[-1].name
    nodes = read.artifacts[NODES_ARTIFACT_ID].data
    reached = int(nodes.loc[nodes["Node"] == last, UNITS_COUNTED].iloc[0])
    step = links.step_titles.get("graphs_and_units", "graphs and units")
    return [(step, int(read.record["units"]), reached,
             f"Units that hadn't reached {last}, the last Node, have no Target value; "
             f"{REACHED_THE_END} is estimated for every Unit")]


def _data_names_of(read: _Read) -> list[str]:
    """The names from the person's data and graphs the page shows: each graph's version, its
    Nodes and their columns, and each named Segment."""
    names = []
    for graph in read.graphs:
        names.append(graph.version)
        for node in graph.nodes:
            names += [node.name, *columns_of(node)]
    names += list(read.effects["segment"])
    return list(dict.fromkeys(names))


# --- The opening: the Causal graphs -----------------------------------------------------------


def _opening_html(read: _Read, links: ReportLinks) -> str:
    """Each Causal graph the run read, each Node carrying its estimates under it, beside the
    sentence every number sits inside and the graph's check."""
    claim = ("each number in a Node's box is how much a Target would change as that Node's "
             "exposure moves from its 25th to its 75th percentile (or from no to yes), for "
             "every Unit, on the Training and Validation parts, in the Target's units, or in "
             "percentage points for a yes/no Target")
    shown = [f"<p>{page.escaped_text(graph_conditional_sentence(claim))} But a number marked "
             f"{CHECK_MARK} is under a graph that draws no path from that Node to the Target: "
             f"it is not an effect but a check of that graph: if the graph is right, the "
             f"number should stay near 0. Each "
             f"estimate is set out with its interval and n in Effect estimation. Read "
             f"it with {guide_link(CONDITIONAL_ENTRY, links)}.</p>"]
    for graph in read.graphs:
        rows = read.effects[(read.effects["graph"] == graph.version)
                            & (read.effects["segment"] == EVERY_UNIT)
                            & read.effects["node"].isin(node.name for node in graph.nodes)]
        findings = _findings_of(rows, graph)
        ledger_ids = _drawn_ledger_ids(rows, links)
        drawn_id = _graph_version_id_of(DRAWN_GRAPH_ID, graph.version)
        chart = causal_graph_chart(graph, findings, drawn_id,
                                   drawn_for=drawn_from(links, GRAPHS_READ_ID,
                                                        ledger_ids=ledger_ids))
        shown.append(add_figure(chart, links))
        shown.append(f"<p>{_check_sentence_html(read, graph.version, links)}</p>")
    return "\n".join(shown)


def _findings_of(rows: pd.DataFrame, graph: CausalGraph) -> dict[str, list[str]]:
    """Each Node's short lines under `graph`: each exposure's every-Unit estimate on each
    Target, marked as a check where the graph draws no path from the Node to the Target, "no
    estimate" where none was made."""
    findings = {}
    for node in graph.nodes:
        lines = []
        for row in rows[rows["node"] == node.name].to_dict("records"):
            label = row["target"]
            if len(node.exposures) > 1:
                label = f"{row['exposure']}, {row['target']}"
            if row["note"]:
                lines.append(f"{label}: no estimate")
            elif not row["reaches_target"]:
                lines.append(f"{label}: {number_text(row['estimate'])} {CHECK_MARK}")
            else:
                lines.append(f"{label}: {number_text(row['estimate'])}")
        if lines:
            findings[node.name] = lines
    return findings


# --- The Run plan and the Units ---------------------------------------------------------------


def _run_plan_html(inputs: StepInputs, links: ReportLinks) -> str:
    """The Run plan's Proposal, with its Decision, and its tables."""
    plan = inputs.earlier["run_plan_proposal"]
    shown = [proposal_html(proposal, decision_of(proposal.id, inputs), links)
             for proposal in plan.proposals]
    tables = "".join(artifact_table_html(artifact) for artifact in plan.artifacts
                     if artifact.kind == "table")
    shown.append(page.collapsed("The Run plan's tables", tables))
    return "\n".join(shown)


def _units_html(read: _Read, links: ReportLinks) -> str:
    """The Units followed from Node to Node: how many, the share that never reached the last
    Node, those started too late to follow, each warning about the data's times, and each
    edge's Units whose times run against it."""
    record = read.record
    units = int(record["units"])
    last = read.graphs[0].nodes[-1].name
    shown = [f"<p>The run followed {count_of(units, 'Unit')} across the Nodes. "
             f"{percent_text(record['dropped_out_share'])} of the "
             f"{number_text(units)} Units hadn't reached "
             f"{page.escaped_text(last)}, the last Node, by the data's last time, so they have "
             f"no Target value: each estimate on a Target holds for the Units that reached it, "
             f"and {REACHED_THE_END} is estimated as a Target of its own. "
             f"{citation_chips([GRAPHS_READ_ID], links)}</p>"]
    if record["units_left_out"]:
        shown.append(f"<p>{count_of(int(record['units_left_out']), 'Unit')} started too late "
                     "to be followed for the whole follow-up, and are left out.</p>")
    warnings = "".join(f"<li>{page.escaped_text(warning)}</li>"
                       for warning in record["warnings"])
    if warnings:
        shown.append(f"<p>Warnings about the data's times:</p><ul>{warnings}</ul>")
    else:
        shown.append("<p>No warning about the data's times.</p>")
    shown.append(_edges_against_html(read.artifacts[EDGES_ARTIFACT_ID].data))
    shown.append(artifact_table_html(read.artifacts[EDGES_ARTIFACT_ID]))
    shown.append(artifact_table_html(read.artifacts[NODES_ARTIFACT_ID]))
    return "\n".join(shown)


def _edges_against_html(edge_orders: pd.DataFrame) -> str:
    """Each edge whose Units' times run against it, or that none does, from units.py's table
    of each edge against the times."""
    against = edge_orders[edge_orders[EDGE_AGAINST] > 0]
    sentences = [f"{count_of(int(row[EDGE_AGAINST]), 'Unit')} "
                 f"({percent_text(row[EDGE_AGAINST_SHARE])} of those with a time at "
                 "both) were at "
                 f"{page.escaped_text(row['to'])} first, before "
                 f"{page.escaped_text(row['from'])}, beyond the leeway: their times run "
                 f"against the edge {page.escaped_text(row['from'])} → "
                 f"{page.escaped_text(row['to'])}."
                 for row in against.to_dict("records")]
    if not sentences:
        sentences = ["No Unit's times run against an edge beyond the leeway, where an edge "
                     "could be checked Unit by Unit."]
    return (f"<p>Each edge runs forward in time: a Unit is at the edge's first Node before "
            f"its second. {' '.join(sentences)} The table counts, for each edge, the Units "
            f"whose times run against it.</p>")


# --- How each estimate is made ----------------------------------------------------------------


def _estimates_html(read: _Read, links: ReportLinks) -> str:
    """The models' terms in plain words, the columns the estimates read, and each exposure's
    adjustment set."""
    columns = ", ".join(predictor_link(column) for column in links.predictors)
    adjustment_sets = _adjustment_sets_for_page(read.artifacts[ADJUSTMENT_SETS_ID])
    return (f"<p>Each exposure's estimate comes from a model of its own, "
            f"{guide_link(EFFECT_ENTRY, links)}, holding fixed its adjustment set "
            f"({guide_link(ADJUSTMENT_ENTRY, links)}): the columns the graph says take out "
            f"every other route linking the exposure and the Target. A numeric Target gets "
            f"OLS, least squares regression ({guide_link(model_row('ols').guide_entry, links)}"
            f"); a yes/no Target gets a Logit, logistic regression "
            f"({guide_link(model_row('logit').guide_entry, links)}), whose estimate is the "
            f"change in the share of Units with the Target yes, in {YES_NO_UNITS}. Their "
            f"standard errors allow the spread of the misses to change from row to row: HC3 "
            f"for OLS and HC0 for the Logit. Where a Node has no Unit key, every Unit on one "
            f"day shares that day's values, so the standard errors are clustered by day: the "
            f"Units of one day count together, and the interval rests on the number of days, "
            f"not of Units. A numeric exposure moves from its 25th to its 75th percentile "
            f"({guide_link(CONTRAST_ENTRY, links)}), a yes/no one from no to yes. A category "
            f"exposure's levels are each compared with the best level "
            f"({guide_link(BEST_LEVEL_ENTRY, links, fallback='comparison with the best level')}"
            f"), in the direction the Objective names "
            f"as better, on the Target with what the adjustment set explains taken out by "
            f"least squares (with no direction better, each level is compared with the level "
            f"with the most rows). Its estimate is the difference between that level and the "
            f"level furthest from it, and its intervals are made wider so that all of them "
            f"hold together, not just each one alone. Where a "
            f"graph draws no path from a Node to the Target, the estimate under it is a check "
            f"of that graph: if the graph is right it should stay near 0, so it is given as a "
            f"check, never as an effect.</p>"
            f"<p>The columns these estimates read, each linking its Lineage: {columns}.</p>"
            f"{artifact_table_html(adjustment_sets)}")


def _adjustment_sets_for_page(artifact: ArtifactData) -> ArtifactData:
    """The adjustment sets' table as the page shows it: each reason and note as
    `_reason_text` shows it. Its file in the Data packet keeps them as written."""
    data = artifact.data.copy()
    for column in ("why_not_estimated", "notes"):
        data[column] = [_reason_text(text, artifact.id) for text in data[column]]
    return replace(artifact, data=data)


# --- How sturdy each estimate is ------------------------------------------------------------


def _robustness_html(links: ReportLinks) -> str:
    """Each estimate's E-value or robustness value, in one table, with their guide entries."""
    entries = " and ".join(guide_link(entry, links) for entry in SENSITIVITY_ENTRIES)
    return (f'<p>How strong something unmeasured would have to be to bring each estimate to '
            f'zero: <span class="method">Method: {entries}</span>. A larger value means '
            'a sturdier estimate within the same method. E-values and robustness percentages '
            'use different scales.</p>'
            f"{artifact_table_html(links.artifacts[ROBUSTNESS_ID])}")
