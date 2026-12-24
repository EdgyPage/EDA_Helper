"""Publish the saved Effects evidence under six Topics.

Keep contradictions beside estimates and requested scenarios. Show independent
checks of the estimates in Confirmation.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import pandas as pd

from . import page, report, report_claims, report_shared_topics
from .artifacts import artifact_id_of, packet_path_of
from .charts_findings import CSS as CHART_CSS
from .charts_findings import causal_graph_chart
from .effects_models import EVERY_UNIT, YES_NO_UNITS
from .graph import CausalGraph, column_text, columns_of, event_column_named
from .paths import PACKET_FOLDER
from .records import ArtifactData, LineageEntry, StepInputs
from .refusals import refuse
from .report import (
    ReportLinks, ReportPlan, citation_chips, guide_link, links_of, predictor_link,
    target_anchor_of, target_sections,
)
from .report_figures import add_figure, artifact_table_html, drawn_from, requested_graphs
from .report_overview import Finding
from .report_results import decision_of, exposure_scopes, ledger_entries_of, steps_lineage
from .report_statements import proposal_html
from .report_effects_checks import (
    GRAPH_CHECK_ENTRY, SEARCH_ENTRY, _check_sentence_html, _checks_html, _search_html,
)
from .report_effects_read import (
    _Read, _event_contrasts_text, _graph_version_id_of, _keys_are_written_two_ways, _read_of,
    _some_units_are_unmatched, _unmatched_units_seem,
)
from .report_claims import MOST_FINDINGS, NumberClaim, Pointer
from .report_effects_targets import (
    EFFECT_ENTRY, _confirmation_figure_html, _confirmation_html, _contradicted_html,
    _drawn_ledger_ids, _evaluation_html, _effects_figure_html, _every_unit_row, _is_written,
    _nearly_alike_warnings_of, _network_html, _reason_text, _target_html, _unit_of,
    _what_if_html, _written_cells,
)
from .report_pages import Section, nothing_to_draw_note
from .report_shared_topics import Part
from .report_topics import setting_reason
from .rules import sentence_of
from .run_plan import is_searched
from .steps_effects import (
    ADJUSTMENT_SETS_ID, BEST_LEVEL_ENTRY, CHECK_METHOD, CONSISTENT, DRAWN_GRAPH_ID,
    GRAPH_CHECK_ID, GRAPHS_READ_ID, ROBUSTNESS_ID, SEARCH_METHOD, WHAT_IF_ID,
)
from .suite_models import model_row
from .text import number_text, percent_text
from .units import (
    EDGES_ARTIFACT_ID, MAKE_KEYS_ALIKE, NODES_ARTIFACT_ID, REACHED_THE_END,
    they_are,
)
from .wording import count_of, graph_conditional_sentence, sentence_start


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
# Why an estimate on the Training and Validation parts wasn't checked on the rows set aside.
WHY_NOT_CHECKED = ("it wasn't estimated again on the Confirmation part, the rows set aside for "
                  "checking")


def effects_report(inputs: StepInputs) -> ReportPlan:
    """Plan the Effects Topics and record the held-out evidence made available."""
    lineage = steps_lineage(inputs)
    links = links_of(inputs, _predictors_of(inputs, lineage))
    read = _read_of(inputs, links)
    graphs, notices, seconds = requested_graphs(inputs, links)
    previews = exposure_scopes(
        inputs, dict.fromkeys(read.record["clean_datasets"], read.targets))
    scope = ("Effects compares estimates under the drawn graphs. Passing the checks "
             "leaves open whether the graph is right and complete.")
    reasons = {}
    if not inputs.run_file["effects"]["what_if"]:
        reasons["what_if_analysis"] = setting_reason(
            "No what-if scenarios were requested.", "effects.what_if", "Name one")
    return report.plan_of(
        inputs, links, scope, notices, graph_seconds=seconds, graphs=graphs, previews=previews,
        inapplicable=reasons, lineage=lineage, method_entries=_method_entries_of(inputs),
        rows_dropped=_rows_dropped_of(read, links), data_names=_data_names_of(read),
        css=list(CHART_CSS), findings=tuple(_principal_findings(read, links)))


def _principal_findings(read: _Read, links: ReportLinks) -> list[Finding]:
    """The overview's Principal findings: the first `MOST_FINDINGS` every-Unit estimates
    under the drawn graphs (`_estimates_found`), those made again on the Confirmation part
    first, each stating what that part gave; however few, the overview says so under 1 or 2
    (D44). This is effects' side of the seam where what leads a Report is chosen (D45)."""
    return [estimated.finding for estimated in _estimates_found(read, links)[:MOST_FINDINGS]]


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


# --- The Principal findings -------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Estimated:
    """An exposure's every-Unit estimate on a Target under a drawn graph: as a Principal
    finding (`finding`), with what the Confirmation part gave where the estimate was made
    again there; and that estimate on the Confirmation part (`again`), the Headline of the
    Target's Confirmation section, None where it wasn't made again."""

    finding: Finding
    again: NumberClaim | None


def _first_on_target(estimates: list[_Estimated], target: str) -> _Estimated | None:
    """The first of `estimates` on `target`, None where none is."""
    for estimated in estimates:
        if estimated.finding.targets == (target,):
            return estimated
    return None


def _estimates_found(read: _Read, links: ReportLinks) -> list[_Estimated]:
    """Each exposure's every-Unit estimate on each Target, under the first drawn graph that
    made it with its interval, as `_Estimated`: those made again on the Confirmation part
    first, then the rest, each in the order of the Targets read, then of node_effects. A
    check of a graph, an estimate under a graph the search found, and one within a Segment
    are left out."""
    drawn = [graph.version for graph in read.graphs if not is_searched(graph)]
    rows = read.effects[(read.effects["segment"] == EVERY_UNIT)
                        & read.effects["graph"].isin(drawn)
                        & read.effects["reaches_target"].astype(bool)
                        & ~_written_cells(read.effects["note"])]
    found = {}
    for row in rows.to_dict("records"):
        key = (row["target"], row["node"], row["exposure"])
        if key not in found and _has_interval(row):
            found[key] = _estimate_of(read, row, links)
    return sorted(found.values(), key=lambda estimated: (
        estimated.again is None, read.targets.index(estimated.finding.targets[0])))


def _has_interval(row: dict[str, object]) -> bool:
    """Whether an estimate's `row` holds an estimate and interval that pass
    `report_claims.check_estimate`, so a finding can state them."""
    return report_claims.is_stateable(float(row["estimate"]),
                                      (float(row["low"]), float(row["high"])))


def _estimate_of(read: _Read, row: dict[str, object], links: ReportLinks) -> _Estimated:
    """The node_effects `row`'s estimate as `_Estimated`, a change, pointing at its own row,
    the figure it states: checked by its estimate made again on the Confirmation part, where
    one was, that estimate pointing at its own result; else not checked."""
    unit = _unit_of(row)
    drawn = {graph.version: graph for graph in read.graphs}[str(row["graph"])]
    pointer = _row_pointer(read.artifacts[str(row["artifact_id"])], row)
    how_sure = report_claims.not_checked(WHY_NOT_CHECKED)
    again = None
    made_again = _every_unit_row(read.confirmation, row)
    if (made_again is not None and _is_written(made_again["verdict"])
            and _has_interval(made_again)):
        number = float(made_again["estimate"])
        interval = (float(made_again["low"]), float(made_again["high"]))
        checked = (report_claims.held if made_again["verdict"] == CONSISTENT
                   else report_claims.did_not_hold)
        how_sure = checked(number, interval)
        again = NumberClaim(what=_estimate_clause_of(row, drawn, "on the Confirmation part"),
                            number=number, interval=interval, unit=unit, level=links.level,
                            pointer=_row_pointer(read.artifacts[str(made_again["artifact_id"])],
                                                 made_again),
                            how_sure=report_claims.measured(number, interval))
    version = str(row["graph"])
    warnings = _nearly_alike_warnings_of(row)
    if read.artifacts[_graph_version_id_of(GRAPH_CHECK_ID, version)].data["contradicted"]:
        warnings += (f"The data contradict {version}, so this estimate rests on a graph the "
                     "data disagree with: read it as a check of the graph.",)
    finding = Finding(
        topic="effect_estimation", evidence=str(row["artifact_id"]),
        targets=(str(row["target"]),),
        measure=f"{column_text(drawn, row['exposure'])} (Node \"{row['node']}\")",
        difference=True,
        what=_estimate_clause_of(row, drawn, "on the Training and Validation parts"),
        number=float(row["estimate"]), interval=(float(row["low"]), float(row["high"])),
        unit=unit, level=links.level, pointer=pointer, how_sure=how_sure, warnings=warnings)
    return _Estimated(finding=finding, again=again)


def _estimate_clause_of(row: dict[str, object], drawn: CausalGraph, part: str) -> str:
    """What an every-Unit estimate's `row` under the graph `drawn` measures, on the `part` it
    was made on, inside the clause every effects claim sits in. The contrast of an exposure
    made from its Node's events names it in plain words already."""
    moved = f"{row['exposure']} (Node \"{row['node']}\") {row['contrast']}"
    if event_column_named(drawn, row["exposure"]) is not None:
        moved = row["contrast"]
    return (f"if the drawn graph is right and complete ({row['graph']}), the change in "
            f"{row['target']} with {moved}, {part}")


def _row_pointer(table: ArtifactData, row: dict[str, object]) -> Pointer:
    """Where an estimate's detail is: its row of `table`'s file in the Data packet, named by
    its graph, Node and exposure."""
    return Pointer(file=packet_path_of(table, PACKET_FOLDER)[-1],
                   row=f"{row['graph']}, {row['node']}, {row['exposure']}")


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
    """The Units with no event counted at the last Node, which no estimate on a Target holds:
    they never reached it or, where keys are written two ways, may not have been matched."""
    last = read.graphs[0].nodes[-1].name
    nodes = read.artifacts[NODES_ARTIFACT_ID].data
    reached = int(nodes.loc[nodes["Node"] == last, UNITS_COUNTED].iloc[0])
    step = links.step_titles.get("graphs_and_units", "graphs and units")
    why = f"Units that hadn't reached {last}, the last Node, have no Target value"
    if _some_units_are_unmatched(read):
        why = (f"Units that hadn't reached {last}, the last Node, or weren't matched to it "
               f"because their keys seem to be written another way there, have no Target value")
    return [(step, int(read.record["units"]), reached,
             f"{why}; {REACHED_THE_END} is estimated for every Unit")]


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
        shown.append(f"<p>{count_of(int(record['units_left_out']), 'Unit')} started too late "
                     "to be followed for the whole follow-up. They are left out, so the count "
                     "above doesn't include them.</p>")
    units_without_outcome_time = int(record["units_without_outcome_time"])
    if units_without_outcome_time:
        column = page.escaped_text(record["effects"]["outcome_time_column"])
        shown.append(f"<p>{count_of(units_without_outcome_time, 'Unit')} reached "
                     f"{last_node}, with no time in {column}, so no event can be shown to "
                     "come before the outcome. "
                     f"{sentence_start(they_are(units_without_outcome_time))} left out, so "
                     "the count above doesn't include them.</p>")
    warnings = "".join(f"<li>{page.escaped_text(warning)}</li>"
                       for warning in record["warnings"])
    if warnings:
        shown.append(f"<p>Warnings about {warned_of}:</p><ul>{warnings}</ul>")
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
            f"({guide_link(CONTRAST_ENTRY, links)}), a yes/no one from no to yes."
            f"{page.escaped_text(_event_contrasts_text(read))} A category "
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
