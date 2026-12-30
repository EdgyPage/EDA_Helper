"""Publish the saved Effects evidence under six Topics.

Keep contradictions beside estimates and requested scenarios. Show independent
checks of the estimates in Confirmation.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import pandas as pd

from . import page, report, report_shared_topics
from .artifacts import artifact_id_of
from .charts_findings import CSS as CHART_CSS
from .charts_findings import causal_graph_chart
from .effects_models import EVERY_UNIT, YES_NO_UNITS
from .graph import CausalGraph, columns_of, is_searched
from .records import ArtifactData, LineageEntry, StepInputs
from .refusals import refuse
from .report import (
    ReportLinks, ReportPlan, citation_chips, guide_link, links_of, predictor_link,
    target_anchor_of, target_sections,
)
from .report_claims import MOST_FINDINGS, NumberClaim, findings_left_out_text
from .report_effects_checks import (
    GRAPH_CHECK_ENTRY, SEARCH_ENTRY, _check_sentence_html, _checks_html, _search_html,
)
from .report_effects_findings import _estimates_found, _first_on_target, _principal_findings
from .report_effects_read import (
    _Read, _event_contrasts_text, _graph_version_id_of, _keys_are_written_two_ways,
    _late_starters_text, _read_of, _reason_text, _rows_dropped_of,
    _some_units_are_unmatched, _unmatched_units_seem,
)
from .report_effects_targets import (
    EFFECT_ENTRY, _confirmation_figure_html, _confirmation_html, _contradicted_html,
    _drawn_ledger_ids, _effects_figure_html, _evaluation_html, _network_html, _target_html,
    _what_if_html,
)
from .report_figures import add_figure, artifact_table_html, drawn_from, requested_graphs
from .report_pages import Section, nothing_to_draw_note
from .report_results import decision_of, exposure_scopes, ledger_entries_of, steps_lineage
from .report_shared_topics import Part
from .report_statements import proposal_html
from .report_topics import setting_reason
from .rules import sentence_of
from .steps_effects import (
    ADJUSTMENT_SETS_ID, BEST_LEVEL_ENTRY, CHECK_METHOD, DRAWN_GRAPH_ID, GRAPH_CHECK_ID,
    GRAPHS_READ_ID, ROBUSTNESS_ID, SEARCH_METHOD, WHAT_IF_ID,
)
from .suite_models import model_row
from .text import number_text, percent_text
from .units import EDGES_ARTIFACT_ID, MAKE_KEYS_ALIKE, NODES_ARTIFACT_ID, REACHED_THE_END
from .wording import count_of, graph_conditional_sentence, joined_as_list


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
# units.py's table of each edge against the times: its columns of the Units first at the
# edge's second Node, and their share.
EDGE_AGAINST = "Units at 'to' first, beyond the leeway"
EDGE_AGAINST_SHARE = "share at 'to' first, beyond the leeway"
# How a Node's box marks an estimate under a graph with no path from it to the Target.
CHECK_MARK = "(a check)"


def effects_report(inputs: StepInputs) -> ReportPlan:
    """Plan the Effects Topics and record the held-out evidence made available."""
    lineage = steps_lineage(inputs)
    links = links_of(inputs, _predictors_of(inputs, lineage))
    read = _read_of(inputs, links)
    graphs, notices, seconds = requested_graphs(inputs, links)
    previews = exposure_scopes(
        inputs, dict.fromkeys(read.record["clean_datasets"], read.targets))
    findings = _principal_findings(read, links)
    scope = f"Effects compares estimates under the drawn graphs. {_graph_scope_text(read)}"
    reasons = {}
    if not inputs.run_file["effects"]["what_if"]:
        reasons["what_if_analysis"] = setting_reason(
            "No what-if scenarios were requested.", "effects.what_if", "Name one")
    return report.plan_of(
        inputs, links, scope, notices, graph_seconds=seconds, graphs=graphs, previews=previews,
        inapplicable=reasons, lineage=lineage, method_entries=_method_entries_of(inputs),
        rows_dropped=_rows_dropped_of(read, links), data_names=_data_names_of(read),
        css=list(CHART_CSS), findings=tuple(findings[:MOST_FINDINGS]),
        findings_left_out=findings_left_out_text(
            len(findings), "estimates over every Unit and dependences found",
            "effect_estimation"))


def _graph_scope_text(read: _Read) -> str:
    """What the checks of the graphs leave open: that a graph can pass them and be wrong, and
    which graphs the data had nothing to check against."""
    unchecked = [graph.version for graph in read.graphs
                 if not read.artifacts[_graph_version_id_of(GRAPH_CHECK_ID, graph.version)
                                       ].data["tested"]]
    said = []
    if len(unchecked) < len(read.graphs):
        said.append("A graph that passes its checks can still be wrong or incomplete.")
    if unchecked:
        said.append(f"The data had nothing to check {joined_as_list(unchecked)} against, so "
                    "nothing here shows whether it is right and complete.")
    return " ".join(said)


@dataclass(frozen=True, kw_only=True)
class _Lead:
    """What leads a Target's section: its Headline, None where it has none, and its graph."""

    headline: NumberClaim | None
    graph: str


def _target_parts(bodies: list[tuple[str, str]], leads: dict[str, _Lead]) -> list[Part]:
    """A Part for each Target's `(target, body)` after their index, each given the `_Lead`
    `leads` holds under its Target's anchor (the index has none)."""
    parts = []
    for section in target_sections(bodies):
        lead = leads.get(section.key, _Lead(headline=None, graph=""))
        parts.append(replace(Part.of(section), headline=lead.headline, graph=lead.graph))
    return parts


def causal_structure(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    return [report.section("drawn-graphs", "The drawn graphs", _opening_html(read, links)),
            report.section(*RUN_PLAN, _run_plan_html(inputs, links)),
            report.section(*UNITS, _units_html(read, links)),
            report.section(*SEARCH, _search_html(read, inputs, links))]


def graph_evaluation(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    checks = replace(report.section(*CHECKS, _checks_html(read, inputs, links)),
                     graph=nothing_to_draw_note(
                         "This section draws no graph: each check says whether a pair of "
                         "Nodes is related past its threshold, listed above, and each Causal "
                         "graph is drawn in the Topic \"Proposed causal graph\"."))
    return [checks, *target_sections([(target, _evaluation_html(read, target, links))
                                      for target in read.targets])]


def effect_estimation(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    estimates = _estimates_found(read, links)
    leads = {}
    for target in read.targets:
        first = _first_on_target(estimates, target)
        headline = None if first is None else first.finding
        every_unit = read.effects[(read.effects["target"] == target)
                                  & (read.effects["segment"] == EVERY_UNIT)]
        leads[target_anchor_of(target)] = _Lead(
            headline=headline,
            graph=_effects_figure_html(read, every_unit, target, links, headline))
    return report_shared_topics.effect_estimation([
        Part(key=ESTIMATES[0], heading=ESTIMATES[1], body=_estimates_html(read, links)),
        *_target_parts([(target, _target_html(read, target, links))
                        for target in read.targets], leads)])


def robustness_and_sensitivity(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    return [replace(report.section(*ROBUSTNESS, _robustness_html(links)),
                    graph=nothing_to_draw_note(
                        "This section draws no graph. Each estimate has an E-value or "
                        "robustness value, and a second for its interval to reach no "
                        "change. Neither value has an interval, and the two kinds are on "
                        "different scales, so the table above compares them."))]


def what_if_analysis(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    drawn = [graph for graph in read.graphs if not is_searched(graph)]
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
    no_graph = nothing_to_draw_note(
        "This section draws no graph: each scenario is listed above under the graph it was "
        "simulated on, with its simulated value and interval, or why it couldn't be "
        "simulated.")
    return [section if section.key == "targets" else replace(section, graph=no_graph)
            for section in target_sections(bodies)]


def confirmation(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    estimates = _estimates_found(read, links)
    leads = {}
    for target in read.targets:
        made_again = [estimated for estimated in estimates if estimated.again is not None]
        first = _first_on_target(made_again, target)
        headline = None if first is None else first.again
        graph = _confirmation_figure_html(read, target, links, headline)
        if not graph:
            graph = nothing_to_draw_note(f"No estimate on {target} was made again on the "
                                         "Confirmation part beside an earlier one, so there "
                                         "is nothing to draw.")
        leads[target_anchor_of(target)] = _Lead(headline=headline, graph=graph)
    return report_shared_topics.confirmation(
        _target_parts([(target, "".join(_confirmation_html(read, target, links)))
                       for target in read.targets], leads))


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
    shown = [f"<p>{page.escaped_text(graph_conditional_sentence(claim))}"
             f" But a number marked "
             f"{CHECK_MARK} is under a graph that draws no path from that Node to the Target: "
             f"it is not an effect but a check of that graph: if the graph is right, the "
             f"number should stay near 0."
             f"{page.escaped_text(_event_contrasts_text(read))} Each "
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
    Node (or may not have been matched to it), those left out for starting too late to follow
    or for an outcome with no time, each warning about the data's times,
    and each edge's Units whose times run against it."""
    record = read.record
    units = int(record["units"])
    last = read.graphs[0].nodes[-1].name
    share = (f"{percent_text(record['dropped_out_share'])} of the "
             f"{number_text(units)} Units")
    last_node = f"{page.escaped_text(last)}, the last Node"
    warned_of = "the data's times"
    if _keys_are_written_two_ways(read):
        warned_of = "the data's Unit keys and times"
    if _some_units_are_unmatched(read):
        without_target = (
            f"{share} have no Target value. Not all of them are known to have stopped before "
            f"{last_node}: {_unmatched_units_seem(read)} to be there under another spelling of "
            f"the Unit key, as the warnings below say. If those are the same Units, the "
            f"{number_text(units)} counts each of them twice: {MAKE_KEYS_ALIKE}. "
            f"Until then each estimate on a Target leaves them out, and "
            f'"{REACHED_THE_END}", estimated as a Target of its own, counts them as Units that '
            f"didn't.")
    else:
        without_target = (
            f"{share} hadn't reached {last_node}, by the data's last time, so they have "
            f"no Target value: each estimate on a Target holds for the Units that reached it, "
            f"and {REACHED_THE_END} is estimated as a Target of its own.")
    shown = [f"<p>The run followed {count_of(units, 'Unit')} across the Nodes. "
             f"{without_target} {citation_chips([GRAPHS_READ_ID], links)}</p>"]
    if record["units_left_out"]:
        shown.append(f"<p>{_late_starters_text(int(record['units_left_out']))}. They are left "
                     "out, so the count above doesn't include them.</p>")
    any_other = "No"
    untimed = record["untimed_outcomes_warning"]
    if untimed:
        # Also among the warnings, so left out of their list below.
        any_other = "No other"
        shown.append(f"<p>{page.escaped_text(untimed)} The count above doesn't include them."
                     "</p>")
    warnings = "".join(f"<li>{page.escaped_text(warning)}</li>"
                       for warning in record["warnings"] if warning != untimed)
    if warnings:
        shown.append(f"<p>Warnings about {warned_of}:</p><ul>{warnings}</ul>")
    else:
        shown.append(f"<p>{any_other} warning about the data's times.</p>")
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
    return (f"<p>Each exposure's estimate comes from a model of its own "
            f"({guide_link(EFFECT_ENTRY, links)}), holding fixed its adjustment set "
            f"({guide_link(ADJUSTMENT_ENTRY, links)}): the columns the graph says take out "
            f"every other route linking the exposure and the Target. A numeric Target gets "
            f"OLS, least squares regression ({guide_link(model_row('ols').guide_entry, links)}"
            f"); a yes/no Target gets a Logit, logistic regression "
            f"({guide_link(model_row('logit').guide_entry, links)}), whose estimate is the "
            f"change in the share of Units with the Target yes, in {YES_NO_UNITS}. Their "
            f"standard errors allow the spread of the misses to change from row to row: HC3 "
            f"for OLS and HC0 for the Logit. Units can share one row of a Node's dataset: "
            f"where the Node has no Unit key, or the Run file's links join its dataset by "
            f"other key columns, such as site and day. Where the exposure's Node or one held "
            f"fixed is such a Node, the standard errors are clustered by day, the day whose "
            f"row each Unit read, or, for a dataset with no times, by the row itself. The "
            f"Units of one day, or of one row, count together, and the interval rests on the "
            f"number of days or rows, not of Units. A numeric exposure moves from its 25th to "
            f"its 75th percentile ({guide_link(CONTRAST_ENTRY, links)}), a yes/no one from no "
            f"to yes."
            f"{page.escaped_text(_event_contrasts_text(read))} A category "
            f"exposure's levels are each compared with the best level "
            f"({guide_link(BEST_LEVEL_ENTRY, links, fallback='comparison with the best level')}"
            f"), in the direction the Objective names "
            f"as better, on the Target with what the adjustment set explains taken out by "
            f"least squares (with no direction better, each level is compared with the level "
            f"with the most rows). Its estimate is the difference between that level and the "
            f"level furthest from it, and its intervals are made wider so that all of them "
            f"hold together, not just each one alone. They take every Unit as independent and "
            f"aren't clustered, so where Units share a row they can be too narrow. Where a "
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
