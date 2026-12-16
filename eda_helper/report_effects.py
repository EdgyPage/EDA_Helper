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
from .charts_findings import causal_graph_chart, effects_chart
from .effects_models import EVERY_UNIT, YES_NO_UNITS, effects_table_of
from .graph import CausalGraph, Node, columns_of, read_causal_graph
from .graph_data import FLOORS_IN_A_THRESHOLD, THRESHOLD
from .intervals import level_text
from .records import ArtifactData, Claim, LineageEntry, Proposal, StepInputs
from .report import (
    ReportLinks,
    ReportPlan,
    artifact_table_html,
    citation_chips,
    claim_html,
    claims_of,
    decision_of,
    drawn_from,
    effect_ledger_id_of,
    add_figure,
    guide_link,
    ledger_entries_of,
    links_of,
    predictor_link,
    proposal_html,
    target_anchor_of,
    target_sections,
)
from .report_pages import Section
from .report_shared_topics import Part
from .steps_effects import (
    ADJUSTMENT_SETS_ID,
    BEST_LEVEL_ENTRY,
    BLANKETS_ID,
    CHECK_METHOD,
    CONFIRMATION_ID,
    DRAWN_GRAPH_ID,
    GRAPH_CHECK_ID,
    GRAPH_CHECKS_ID,
    GRAPH_SEARCH_ID,
    GRAPHS_READ_ID,
    CONSISTENT,
    NETWORK_CARD_ID,
    NETWORK_SCORE_ID,
    NODE_EFFECTS_ID,
    ROBUSTNESS_ID,
    SEARCH_LINKS_ID,
    SEARCH_METHOD,
    GRAPH_VERSION_STEM,
    WHAT_IF_ID,
    _is_searched,
)
from .suite_models import model_row
from .text import number_text, percent_text
from .units import EDGES_ARTIFACT_ID, NODES_ARTIFACT_ID, REACHED_THE_END
from .wording import banned_phrases_in, count_of, graph_conditional_sentence, level_words

# The Workflow's own sections, by anchor and heading, in the page's order.
RUN_PLAN = ("run-plan", "The Run plan")
UNITS = ("units", "The Units, followed across the Nodes")
CHECKS = ("graph-checks", "Each Causal graph checked against the data")
SEARCH = ("graph-search", "The graph the data suggest")
ESTIMATES = ("estimates", "How each estimate is made")
ROBUSTNESS = ("robustness", "How sturdy each estimate is")
# The Statistics guide entries the sections link, beyond those each claim carries.
GRAPH_CHECK_ENTRY = "graph-check"
STRENGTH_ENTRY = "binned-partial-correlation"
SEARCH_ENTRY = "pc-stable-search"
BLANKET_ENTRY = "markov-blanket"
NETWORK_ENTRY = "bayesian-network-on-the-drawn-graph"
WHAT_IF_ENTRY = "what-if"
WHAT_IF_ROWS_SHOWN = 20
EFFECT_ENTRY = "total-effect-model"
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
# How a graph check judges a pair, from graph_data's own numbers.
THRESHOLD_TEXT = (f"<p>A pair counts as related when its strength reaches its threshold: "
                  f"{THRESHOLD}, or {FLOORS_IN_A_THRESHOLD} times the noise floor (what chance "
                  "alone reaches at that many rows) where that is higher. A strength below "
                  "its threshold, even with an interval above 0, is too weak to tell from "
                  "chance at that many rows, so it doesn't contradict the graph; it doesn't "
                  "show the pair unrelated either.</p>")
# How a Node's box marks an estimate under a graph with no path from it to the Target.
CHECK_MARK = "(a check)"
# How the Proposals no step waits on are acted on.
GRAPH_PROPOSAL_NOTE = ("No step of this run waits on this Proposal: to take it, draw the "
                       "graph's next version in the Dashboard and name it in a later run.")


def effects_report(inputs: StepInputs) -> ReportPlan:
    """Plan the Effects Topics and record the held-out evidence made available."""
    lineage = _lineage_of(inputs)
    links = links_of(inputs, _predictors_of(inputs, lineage))
    read = _read_of(inputs, links)
    graphs, notices, seconds = report.requested_graphs(inputs, links)
    previews = report.exposure_scopes(
        inputs, dict.fromkeys(read.record["clean_datasets"], read.targets))
    scope = ("Effects compares estimates under the drawn graphs. Passing the checks "
             "leaves open whether the graph is right and complete.")
    context = f"<p>{scope}</p>"
    reasons = {}
    if not inputs.run_file["effects"]["what_if"]:
        reasons["what_if_analysis"] = "No what-if scenarios were requested."
    return ReportPlan(
        graph_seconds=seconds, qualifications=(scope,),
        context=context, opening=f"{context}{report.topic_notices(inputs, links)}{notices}",
        links=links, graphs=graphs, previews=previews, inapplicable=reasons, lineage=lineage,
        method_entries=_method_entries_of(inputs), rows_dropped=_rows_dropped_of(read, links),
        data_names=_data_names_of(read), css=list(CHART_CSS))


def _part(section: tuple[str, str], body: str) -> Part:
    key, heading = section
    return Part(key=key, heading=heading, body=body)


def _section(section: tuple[str, str], body: str) -> Section:
    return _part(section, body).section()


def _target_parts(bodies: list[tuple[str, str]]) -> list[Part]:
    return [Part(key=key, heading=heading, body=body)
            for key, heading, body in target_sections(bodies)]


def _target_sections(bodies: list[tuple[str, str]]) -> list[Section]:
    return [part.section() for part in _target_parts(bodies)]


def causal_structure(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    return [_section(("drawn-graphs", "The drawn graphs"), _opening_html(read, links)),
            _section(RUN_PLAN, _run_plan_html(inputs, links)),
            _section(UNITS, _units_html(read, links)),
            _section(SEARCH, _search_html(read, inputs, links))]


def graph_evaluation(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    return [_section(CHECKS, _checks_html(read, inputs, links)),
            *_target_sections([(target, _evaluation_html(read, target, links))
                               for target in read.targets])]


def effect_estimation(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    return report_shared_topics.effect_estimation([
        _part(ESTIMATES, _estimates_html(read, links)),
        *_target_parts([(target, _target_html(read, target, links))
                        for target in read.targets])])


def robustness_and_sensitivity(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    return [_section(ROBUSTNESS, _robustness_html(links))]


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
                raise ValueError(
                    f"Missing evidence for Topic what_if_analysis. The scenario table for "
                    f"{target} under {version} is missing. Check the node_effects results "
                    "and call run.go() again. Any previous Report remains available.")
            shown += _what_if_html(questions, target, links)
        bodies.append((target, "".join(shown)))
    return _target_sections(bodies)


def confirmation(inputs: StepInputs, links: ReportLinks) -> list[Section]:
    read = _read_of(inputs, links)
    return report_shared_topics.confirmation(
        _target_parts([(target, "".join(_confirmation_html(read, target, links)))
                       for target in read.targets]))


# --- What the steps returned ------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Read:
    """What the Report reads from the steps' results, gathered once.

    - `artifacts`: every Artifact, by its id;
    - `record`: what `graphs_and_units` read (`record:graphs-read`);
    - `graphs`: each Causal graph the run read, in the Run file's order;
    - `targets`: the Objective's Targets, then "reached the end" where it was estimated;
    - `effects`: every row of node_effects' tables, one under another, each with its
      Artifact's id in `artifact_id`; `confirmation`: the same of confirmation's;
    - `claims`: every claim, keyed by its Test ledger ID where present, and by its Artifact
      and text for older and untested Claims."""

    artifacts: dict[str, ArtifactData]
    record: dict[str, object]
    graphs: list[CausalGraph]
    targets: list[str]
    effects: pd.DataFrame
    confirmation: pd.DataFrame
    claims: dict[str | tuple[str, str], Claim]


def _read_of(inputs: StepInputs, links: ReportLinks) -> _Read:
    """Gather the saved evidence for a Topic."""
    artifacts = links.artifacts
    record = artifacts[GRAPHS_READ_ID].data
    effects = _tables_of(artifacts, NODE_EFFECTS_ID)
    targets = list(record["targets"])
    if REACHED_THE_END in set(effects["target"]):
        targets.append(REACHED_THE_END)
    claims = {}
    for claim in claims_of(inputs):
        claims[(claim.citations[0], claim.text)] = claim
        if claim.ledger_id is not None:
            claims[claim.ledger_id] = claim
    return _Read(artifacts=artifacts, record=record,
                 graphs=[read_causal_graph(inputs.study_folder, version)
                         for version in record["causal_graphs"]],
                 targets=targets, effects=effects,
                 confirmation=_tables_of(artifacts, CONFIRMATION_ID),
                 claims=claims)


def _tables_of(artifacts: dict[str, ArtifactData], prefix: str) -> pd.DataFrame:
    """Every table Artifact whose id opens with `prefix`, one under another, each row with its
    Artifact's id in `artifact_id`; an empty table with the effects' columns where none is."""
    tables = [artifact.data.assign(artifact_id=artifact_id)
              for artifact_id, artifact in artifacts.items() if artifact_id.startswith(prefix)]
    if not tables:
        return effects_table_of([]).assign(artifact_id="", claim="", sentences="")
    return pd.concat(tables, ignore_index=True)


def _lineage_of(inputs: StepInputs) -> list[LineageEntry]:
    """Every Lineage entry the steps returned, in step order."""
    entries = []
    for result in inputs.earlier.values():
        entries += result.lineage_entries
    return entries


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


def _graph_version_id_of(prefix: str, version: str) -> str:
    """The id of an Artifact named for the Causal graph `version`: `prefix`, `DRAWN_GRAPH_ID`
    or `GRAPH_CHECK_ID`, then the version's number, such as "check:causal-graph-1"."""
    return artifact_id_of(prefix, version.removeprefix(f"{GRAPH_VERSION_STEM}-"))


def _check_sentence_html(read: _Read, version: str, links: ReportLinks) -> str:
    """A graph's check against the data in its step's sentence, with its Citation chip."""
    check_id = _graph_version_id_of(GRAPH_CHECK_ID, version)
    sentence = read.artifacts[check_id].data["sentence"]
    return f"{page.escaped_text(sentence)} {citation_chips([check_id], links)}"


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


# --- The checks and the search ----------------------------------------------------------------


def _checks_html(read: _Read, inputs: StepInputs, links: ReportLinks) -> str:
    """Each graph's check on the Validation part: its sentence, each pair of Nodes it leaves
    unjoined, and each it couldn't test; the table of every pair; each Calendar Node
    Proposal."""
    shown = [f'<p>Each graph says some pairs of Nodes are unrelated once the Nodes drawn into '
             f"them are held fixed; the check measures each such pair on the Validation part. "
             f'<span class="method">Method: {guide_link(GRAPH_CHECK_ENTRY, links)}, '
             f"{guide_link(STRENGTH_ENTRY, links)}</span>.</p>", THRESHOLD_TEXT]
    for graph in read.graphs:
        check = read.artifacts[_graph_version_id_of(GRAPH_CHECK_ID, graph.version)].data
        pairs = "".join(f"<li>{page.escaped_text(sentence)}</li>"
                        for sentence in [*check["independences"], *check["untested"]])
        shown.append(f"<h3>{page.escaped_text(graph.version)}</h3>"
                     f"<p>{_check_sentence_html(read, graph.version, links)}</p>")
        if pairs:
            shown.append(f"<ul>{pairs}</ul>")
    shown.append(artifact_table_html(read.artifacts[GRAPH_CHECKS_ID]))
    shown += _proposals_html(inputs, "graph_checks", links)
    return "\n".join(shown)


def _proposals_html(inputs: StepInputs, step: str, links: ReportLinks) -> list[str]:
    """Each Proposal of `step`, a graph's next version that no step waits on, as
    `_proposal_for_page` shows it, citing its evidence, and how to take it."""
    shown = [proposal_html(_proposal_for_page(proposal), decision_of(proposal.id, inputs),
                           links) for proposal in inputs.earlier[step].proposals]
    return [f'{proposal}<p class="muted">{GRAPH_PROPOSAL_NOTE}</p>' for proposal in shown]


def _proposal_for_page(proposal: Proposal) -> Proposal:
    """A graph's Proposal as the page shows it: each edge written "from → to", since the
    graph file's own keys name its ends "cause" and "effect", words a Report keeps inside
    "If the drawn graph is right"."""
    change = dict(proposal.change)
    if "edges" in change:
        change["edges"] = [f"{edge['cause']} → {edge['effect']}" for edge in change["edges"]]
    return replace(proposal, change=change)


def _search_html(read: _Read, inputs: StepInputs, links: ReportLinks) -> str:
    """The search on the Training part: how deep it got, each edge found, each link inside one
    Node, each drawn edge the data don't support, and the graph it proposes, drawn."""
    record = read.artifacts[GRAPH_SEARCH_ID].data
    shown = [f'<p>{_depth_text(record)} <span class="method">Method: '
             f"{guide_link(SEARCH_ENTRY, links)}</span>. "
             f"{citation_chips([GRAPH_SEARCH_ID], links)}</p>"]
    shown += [f"<p>{page.escaped_text(sentence)}</p>" for sentence in record["sentences"]]
    found = "".join(f"<li>{page.escaped_text(sentence)}</li>"
                    for sentence in record["found_edges"])
    if found:
        shown.append(f"<ul>{found}</ul>")
    else:
        shown.append("<p>The search found no link between two Nodes.</p>")
    shown += _inside_node_html(read.artifacts[SEARCH_LINKS_ID].data)
    shown += _not_supported_html(record["not_supported"])
    shown.append(artifact_table_html(read.artifacts[SEARCH_LINKS_ID]))
    for proposal in inputs.earlier["graph_search"].proposals:
        shown.append(_proposed_graph_html(read, proposal.change, links))
    shown += _proposals_html(inputs, "graph_search", links)
    return "\n".join(shown)


def _depth_text(record: dict[str, object]) -> str:
    """How deep the search got, where it ran to its end; its own sentences say where it
    stopped early or didn't run."""
    if not record["ran"] or record["stopped_early"]:
        return "The search on the Training part didn't run to its end, as said below."
    largest = int(record["largest_set_tested"])
    fixed_phrase = f"sets of up to {largest} other columns held fixed"
    if largest == 0:
        fixed_phrase = "no other column held fixed"
    return (f"The search ran to its end on the Training part, within its time limit: "
            f"{count_of(int(record['tests']), 'test')}, trying {fixed_phrase}.")


def _inside_node_html(search_links: pd.DataFrame) -> list[str]:
    """Each link the search kept between two columns of one Node, which has no direction."""
    inside = search_links[~search_links["between_nodes"].astype(bool)]
    return [f"<p>{page.escaped_text(row['first'])} and {page.escaped_text(row['second'])}, "
            f"both of {page.escaped_text(row['first_node'])}, are linked with no direction "
            f"(strength {number_text(row['strength'])}): a link inside one Node has no time "
            "order, so the search can't say which way it runs, and proposes no edge.</p>"
            for row in inside.to_dict("records")]


def _not_supported_html(not_supported: dict[str, list[str]]) -> list[str]:
    """Each drawn edge the data don't support, under its graph; a sentence for a graph with
    none."""
    shown = []
    for version, sentences in not_supported.items():
        if not sentences:
            shown.append(f"<p>Under {page.escaped_text(version)}, the search found no drawn "
                         "edge that the data don't support.</p>")
        for sentence in sentences:
            shown.append(f"<p>Under {page.escaped_text(version)}: "
                         f"{page.escaped_text(sentence)}</p>")
    return shown


def _proposed_graph_html(read: _Read, change: dict[str, object], links: ReportLinks) -> str:
    """The graph the search proposes, drawn as a Causal graph, each Node carrying the strength
    of each link found into it, beside what its numbers are."""
    nodes = {}
    for graph in read.graphs:
        for node in graph.nodes:
            nodes.setdefault(node.name, node)
    edges = [(edge["cause"], edge["effect"]) for edge in change["edges"]]
    proposed = CausalGraph(version=change["version"],
                           nodes=[_node_without_exposures(nodes[name])
                                  for name in change["nodes"]],
                           edges=edges, notes=change["notes"])
    findings: dict[str, list[str]] = {}
    search_links = read.artifacts[SEARCH_LINKS_ID].data
    for row in search_links[search_links["between_nodes"].astype(bool)].to_dict("records"):
        findings.setdefault(row["second_node"], []).append(
            f"from {row['first_node']}: {number_text(row['strength'])}")
    chart = causal_graph_chart(proposed, findings,
                               artifact_id_of("graph:proposed", str(change["version"])),
                               drawn_for=drawn_from(links, SEARCH_LINKS_ID))
    return (f"<p>The graph the search proposes, {page.escaped_text(change['version'])}, is "
            "not one of this run's drawn graphs: each arrow is a link found in the data, "
            "which may run as drawn or come from something unmeasured. Each number in a box "
            "is the strength of a link found into that Node, at its weakest over the sets "
            "of other columns held fixed, on the Training part.</p>"
            f"{add_figure(chart, links, sources=[read.artifacts[SEARCH_LINKS_ID]])}")


def _node_without_exposures(node: Node) -> Node:
    """`node` as a proposed graph draws it: no exposure is estimated under it in this run."""
    return Node(name=node.name, can_be_measured=node.can_be_measured,
                datasets=list(node.datasets), notes=node.notes)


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


# --- Each Target ------------------------------------------------------------------------------


def _target_html(read: _Read, target: str, links: ReportLinks) -> str:
    """Compare estimates across graphs and named Segments for one Target."""
    rows = read.effects[read.effects["target"] == target]
    every_unit = rows[rows["segment"] == EVERY_UNIT]
    shown = []
    if target == REACHED_THE_END:
        last = read.graphs[0].nodes[-1].name
        shown.append(f"<p>Every effects run also estimates {REACHED_THE_END}: whether a Unit "
                     f"reached {page.escaped_text(last)}, the last Node, as a yes/no Target "
                     "of its own, so the Units that dropped out are studied, not only left "
                     "out.</p>")
    if len(every_unit):
        shown.append(_effects_figure_html(every_unit, target, links))
    for graph in read.graphs:
        shown.append(f"<h3>Under {page.escaped_text(graph.version)}</h3>")
        shown += _contradicted_html(read, graph.version, links)
        shown += _estimates_under(read, every_unit[every_unit["graph"] == graph.version], links)
    segments = rows[rows["segment"] != EVERY_UNIT]
    segment_parts = []
    for graph in read.graphs:
        under = _estimates_under(read, segments[segments["graph"] == graph.version], links)
        if under:
            segment_parts += [f"<h4>Under {page.escaped_text(graph.version)}</h4>",
                              *_contradicted_html(read, graph.version, links), *under]
    if not segment_parts:
        segment_parts = ["<p>The Run plan names no Grouping or Period column a Node holds, so "
                         "there is no named Segment here.</p>"]
    shown.append(page.collapsed("Within each named Segment", "".join(segment_parts)))
    return "\n".join(shown)


def _evaluation_html(read: _Read, target: str, links: ReportLinks) -> str:
    """Compare each graph with the measured relationships on Validation."""
    shown = []
    blanket = {}
    measurement_anchor = f"{target_anchor_of(target)}-blanket-validation"
    record = read.artifacts.get(BLANKETS_ID)
    if record is not None:
        blanket = record.data["targets"].get(target, {})
        if blanket:
            shown.append(_blanket_measurements_html(
                blanket, measurement_anchor, record.data["confidence"], links))
    for graph in read.graphs:
        shown.append(f"<h3>Under {page.escaped_text(graph.version)}</h3>")
        shown += _contradicted_html(read, graph.version, links)
        shown += _blanket_comparison_html(blanket, graph.version, measurement_anchor, links)
        shown += _network_html(graph.version, target, links)
    return "\n".join(shown)


def _network_html(version: str, target: str, links: ReportLinks) -> list[str]:
    """Show the held-out score for this graph and Target."""
    score_id = artifact_id_of(NETWORK_SCORE_ID, version, target)
    score = links.artifacts.get(score_id)
    if score is None:
        return []
    card_id = artifact_id_of(NETWORK_CARD_ID, version, target)
    cited = [score_id]
    if card_id in links.artifacts:
        cited.append(card_id)
    row = score.data.iloc[0]
    summary = row["reason"]
    if isinstance(summary, str) and summary:
        summary = f"Bayesian network on Validation. {summary}"
    else:
        score_text = number_text(row["score"])
        unit = links.units.get(target)
        if row["measure"] == "mean absolute error" and unit:
            score_text += f" {unit}"
        summary = (f"On Validation, the Bayesian network's {row['measure']} was "
                   f"{score_text} over {count_of(score.n, 'Unit')}.")
        if row["measure"] == "log loss":
            summary += " Log loss penalizes low predicted probabilities for the observed class."
        summary += (" Lower is better at predicting the Target from its observed parents."
                    " The graph's checks against the data are shown separately.")
    guide = _network_guide(NETWORK_ENTRY, links)
    return [f"<p>{page.escaped_text(summary)} {citation_chips(cited, links)}{guide}</p>"]


def _network_guide(entry: str, links: ReportLinks) -> str:
    """Link an entry only when it is present in the Statistics guide."""
    if entry not in links.guide_titles:
        return ""
    return f" {guide_link(entry, links)}."


def _what_if_html(questions: ArtifactData, target: str, links: ReportLinks) -> list[str]:
    """Bound the inline answers and cite the Data packet with all requested settings."""
    citation = citation_chips([questions.id], links)
    guide = _network_guide(WHAT_IF_ENTRY, links)
    intro = ("Each interval shows how the result varies when we resample the simulated Units."
             " It holds the drawn graph and fitted regressions fixed.")
    if len(questions.data) > WHAT_IF_ROWS_SHOWN:
        intro += (f" The Report shows the first {WHAT_IF_ROWS_SHOWN} rows. "
                  "Open the Data packet for the full table.")
    shown = [f"<h4>What if</h4><p>{intro} {citation}{guide}</p>"]
    for row in questions.data.head(WHAT_IF_ROWS_SHOWN).to_dict("records"):
        shown.append(_what_if_row_html(row, target, links))
    return shown


def _what_if_row_html(row: dict[str, object], target: str, links: ReportLinks) -> str:
    """Give the conditional scenario and its interval, or give its warning alone."""
    value = row["value"]
    label = number_text(value) if isinstance(value, (float, int)) else str(value)
    warning = row["warning"]
    if isinstance(warning, str) and warning:
        text = f"What if {row['node']} were set to {label}? {warning}"
        return f'<p class="muted unavailable">{page.escaped_text(text)}</p>'
    result = _what_if_result_text(row, target, links)
    estimate = f"if {row['node']} were set to {label} for every Unit, {result}"
    return f"<p>{page.escaped_text(graph_conditional_sentence(estimate))}</p>"


def _what_if_result_text(row: dict[str, object], target: str, links: ReportLinks) -> str:
    """Render the simulated mean or rate in the Target's own units."""
    quantity = f"the mean of {target}"
    units = links.units.get(target, "")
    formatter = number_text
    if row["target_type"] == "boolean":
        quantity = f"the yes rate for {target}"
        units = ""
        formatter = percent_text
    if row["target_type"] in ("categorical", "ordinal"):
        quantity = f"the rate of {row['class']} for {target}"
        units = ""
        formatter = percent_text
    value = formatter(row["mean"])
    if units:
        value += f" {units}"
    if pd.notna(row["low"]) and pd.notna(row["high"]):
        bounds = f"{formatter(row['low'])} to {formatter(row['high'])}"
        value += f" ({level_words(row['confidence'], 'interval')} {bounds})"
    return f"{quantity} would be {value}, from {count_of(row['units'], 'simulated Unit')}"


def _blanket_comparison_html(blanket: dict[str, object], version: str,
                             measurement_anchor: str, links: ReportLinks) -> list[str]:
    """Show the saved membership under this graph, with a link to the shared measurements."""
    if version not in blanket.get("comparisons", {}):
        return []
    guide = guide_link(BLANKET_ENTRY, links, fallback="Markov blanket")
    citation = citation_chips([BLANKETS_ID], links)
    compared = blanket["comparisons"][version]
    categories = [("In both", compared["both"]),
                  ("Only in the graph", compared["only_in_graph"]),
                  ("Only in the data", compared["only_in_data"])]
    members = "".join(f"<li><b>{label}</b> – {_blanket_columns(columns, links)}.</li>"
                      for label, columns in categories)
    sentence = page.escaped_text(compared["sentence"])
    return [f"<p>{guide}. The drawn blanket includes columns from the Target Node's "
            "parents, children and the children's other parents. See this Target's shared "
            f'<a href="#{measurement_anchor}">Validation measurements</a>. '
            f"{citation}</p><ul>{members}</ul><p>{sentence}</p>"]


def _blanket_measurements_html(blanket: dict[str, object], anchor: str, level: float,
                               links: ReportLinks) -> str:
    """Show the Target's shared Validation measurements at the link from each graph."""
    if "why_not_searched" in blanket:
        why = page.escaped_text(blanket["why_not_searched"])
        return f"<p>Markov blanket. {why} {citation_chips([BLANKETS_ID], links)}</p>"
    parts = ["<p>The Markov blanket search looks for a small set of Predictors that together "
             "tell us as much about the Target as all the Predictors do. On Training, it "
             "used the Target's named Predictors in the Unit table. A link found by this "
             "search is an association. "
             "Each drawn graph for this Target links to the same Validation measurements.</p>"]
    missing = blanket["missing_predictors"]
    if missing:
        parts.append(f"<p>The Unit table doesn't hold {_blanket_columns(missing, links)}.</p>")
    parts.append(_blanket_table_html(blanket["validation"], level, links))
    return f'<div id="{anchor}">{"".join(parts)}</div>'


def _blanket_columns(columns: list[str], links: ReportLinks) -> str:
    """Names of blanket columns, linking any Predictor's Lineage."""
    if not columns:
        return "None"
    return ", ".join(_blanket_column(name, links) for name in columns)


def _blanket_column(name: str, links: ReportLinks) -> str:
    """A blanket column name with its Lineage link where one is available."""
    if name in links.predictors:
        return predictor_link(name)
    return page.escaped_text(name)


def _blanket_table_html(measurements: list[dict[str, object]], level: float,
                        links: ReportLinks) -> str:
    """The saved Validation strengths, intervals and sample sizes of Training members."""
    if not measurements:
        return "<p>The Training search selected no Predictors for the blanket.</p>"
    rows = []
    for measurement in measurements:
        name = measurement["column"]
        rows.append({"Column": page.HtmlCell(html=_blanket_column(name, links)),
                     "Strength": measurement["strength"], "Interval low": measurement["low"],
                     "Interval high": measurement["high"],
                     "Rows measured": measurement["measured_on"], "Note": measurement["note"]})
    table = page.data_table(
        pd.DataFrame(rows),
        note=(f"Validation strengths and {level_text(level)} confidence intervals, "
              "adjusting for the other columns selected on Training. "
              "Strength ranges from 0 to 1 and has no sign or units. "
              "The sample size is a count of days or Units, as shown under Rows measured."))
    return f'<div class="table-scroll">{table}</div>'


def _contradicted_html(read: _Read, version: str, links: ReportLinks) -> list[str]:
    """Where the data contradict the graph `version`, that its estimates rest on it."""
    check_id = _graph_version_id_of(GRAPH_CHECK_ID, version)
    if not read.artifacts[check_id].data["contradicted"]:
        return []
    return [f'<p class="muted">The data contradict {page.escaped_text(version)} '
            f"{citation_chips([check_id], links)}, so each estimate under it rests "
            "on a graph the data disagree with: read it as a check of the graph.</p>"]


def _effects_figure_html(every_unit: pd.DataFrame, target: str, links: ReportLinks) -> str:
    """Each Node's every-Unit estimate on `target` under each graph, side by side on one axis,
    with the Citation of the table it is read from."""
    unit = f"the units of {target}"
    # A table read back from its file holds NaN where the units were "".
    units_written = every_unit["units"].dropna().astype(str)
    units_written = units_written[units_written != ""].tolist()
    if units_written:
        # Percentage points for a yes/no Target, or the units the Run file names.
        unit = units_written[0]
    columns = [name for name in effects_table_of([]).columns
               if name not in page.P_VALUE_COLUMNS]
    drawn = every_unit[columns].reset_index(drop=True)
    rows = every_unit.to_dict("records")
    drawn["note"] = [_dot_note(row) for row in rows]
    ledger_ids = _drawn_ledger_ids(every_unit, links)
    cited = list(dict.fromkeys(every_unit["artifact_id"]))
    chart = effects_chart(drawn, target, unit, artifact_id_of("graph:effects", target),
                          drawn_for=drawn_from(links, str(cited[0]), ledger_ids=ledger_ids))
    return (f"{add_figure(chart, links)}"
            f"<p>Read from {citation_chips(cited, links)}, which holds every estimate with "
            "its model, its p-values and what it held fixed.</p>")


def _drawn_ledger_ids(rows: pd.DataFrame, links: ReportLinks) -> list[str]:
    """The Test ledger IDs of tested effects among the rows a graph draws."""
    ledger_ids = [effect_ledger_id_of(row, row["artifact_id"], links)
                  for row in rows.to_dict("records")]
    return [ledger_id for ledger_id in ledger_ids if ledger_id is not None]


def _dot_note(row: dict[str, object]) -> str:
    """What an estimate's dot in the effects graph says after its contrast: why it wasn't
    estimated, as `_reason_text` shows it; that it is a check of its graph, where the graph
    draws no path from its Node to the Target; or nothing."""
    if row["note"]:
        return _reason_text(row["note"], row["artifact_id"])
    if not row["reaches_target"]:
        return (f"A check of {row['graph']}, which draws no path from {row['node']} to the "
                f"Target: if {row['graph']} is right, this estimate should stay near 0.")
    return ""


def _estimates_under(read: _Read, rows: pd.DataFrame, links: ReportLinks) -> list[str]:
    """Each estimate of `rows`, node_effects' rows: its claim with the sentences after it, or
    that it wasn't estimated, and why."""
    shown = []
    for row in rows.to_dict("records"):
        if row["note"]:
            shown.append(f"<p>{_no_estimate_text(row)}</p>")
            continue
        claim = _effect_claim_of(read, row, row["claim"], links)
        shown.append(claim_html(claim, links))
        if row["sentences"]:
            shown.append(f'<p class="muted">{page.escaped_text(row["sentences"])}</p>')
    return shown


def _no_estimate_text(row: dict[str, object]) -> str:
    """The sentence, escaped, for an estimate of a node_effects or confirmation row that
    wasn't made, with its reason."""
    return (f"No estimate for {page.escaped_text(row['exposure'])} at "
            f"{page.escaped_text(row['node'])} ({page.escaped_text(row['segment'])}): "
            f"{page.escaped_text(_reason_text(row['note'], row['artifact_id']))}")


def _effect_claim_of(read: _Read, row: dict[str, object], text: str,
                     links: ReportLinks) -> Claim:
    """Find a tested effect by its ledger row, or an untested effect by its sentence."""
    artifact_id = row["artifact_id"]
    ledger_id = effect_ledger_id_of(row, artifact_id, links)
    if ledger_id is not None:
        return read.claims[ledger_id]
    return read.claims[(artifact_id, text)]


def _adjustment_sets_for_page(artifact: ArtifactData) -> ArtifactData:
    """The adjustment sets' table as the page shows it: each reason and note as
    `_reason_text` shows it. Its file in the Data packet keeps them as written."""
    data = artifact.data.copy()
    for column in ("why_not_estimated", "notes"):
        data[column] = [_reason_text(text, artifact.id) for text in data[column]]
    return replace(artifact, data=data)


def _reason_text(reason: str, artifact_id: str) -> str:
    """A step's reason why an effect wasn't estimated, as the page shows it: as written, or,
    where it holds wording banned outside "If the drawn graph is right" (graph.py's
    refusals may describe the drawn graph in causal words), where to read it instead."""
    if banned_phrases_in(reason, is_effects=True, inside_conditional=False):
        return f"its reason is in {artifact_id}, in the Data packet."
    return reason


def _confirmation_html(read: _Read, target: str, links: ReportLinks) -> list[str]:
    """How many of the estimates made again on the Confirmation part are consistent with the
    earlier estimate, then each, under
    its graph, beside its estimate on the Training and Validation parts."""
    rows = read.confirmation[read.confirmation["target"] == target]
    if not len(rows):
        return ["<p>No estimate on this Target was made on the Confirmation part.</p>"]
    shown = ["<h3>On the Confirmation part</h3>", _consistency_html(rows, target, links)]
    for graph in read.graphs:
        under = rows[rows["graph"] == graph.version].to_dict("records")
        if under:
            shown.append(f"<p>Under {page.escaped_text(graph.version)}:</p>")
        for row in under:
            if row["note"]:
                shown.append(f"<p>{_no_estimate_text(row)}</p>")
                continue
            claim = _effect_claim_of(read, row, f"{row['claim']} {row['sentence']}", links)
            shown.append(claim_html(claim, links))
    cited = list(dict.fromkeys(rows["artifact_id"]))
    shown.append(f"<p>Every estimate made again: {citation_chips(cited, links)}</p>")
    return shown


def _consistency_html(rows: pd.DataFrame, target: str, links: ReportLinks) -> str:
    """How many of the effects on `target` made again on the Confirmation part, with an
    earlier estimate to compare, are consistent with it there (by the confirmation step's
    verdicts), and what consistent means. Checks of a graph are counted apart, since their
    estimates aren't effects: how many of them show no measurable change."""
    with_verdict = rows[rows["verdict"] != ""]
    is_effect = with_verdict["reaches_target"].astype(bool)
    effects = with_verdict[is_effect]
    checks = with_verdict[~is_effect]
    if not len(with_verdict):
        return (f"<p>No estimate on {page.escaped_text(target)} made again on the Confirmation "
                "part has an earlier estimate to compare, so none has a verdict.</p>")
    consistent = int((effects["verdict"] == CONSISTENT).sum())
    sentence = (f"Of the {count_of(len(effects), 'estimate')} on {page.escaped_text(target)} "
                "made again on Confirmation with an earlier estimate from Training and "
                f"Validation to compare, {number_text(consistent)} are consistent with it "
                f"and {number_text(len(effects) - consistent)} are not. An "
                "estimate is consistent with the earlier estimate where the "
                f"{level_words(links.level, 'interval')} of the difference (the "
                "Confirmation estimate less the earlier one) holds 0: over the same step of "
                "the exposure, the two differ by no more than chance alone gives with this "
                "many Units in each part. Consistent says the two don't differ measurably, "
                "not that the Confirmation part shows the estimate on its own "
                f"({guide_link(EFFECT_ENTRY, links)}).")
    if len(checks):
        unchanged = int((checks["verdict"] == CONSISTENT).sum())
        sentence += (f" Of the {count_of(len(checks), 'check')} of a graph made again, "
                     f"{number_text(unchanged)} show no measurable change from their "
                     "estimates on the Training and Validation parts, by the same "
                     f"{level_words(links.level, 'interval')} of the difference.")
    return f"<p>{sentence}</p>"


# --- How sturdy each estimate is ------------------------------------------------------------


def _robustness_html(links: ReportLinks) -> str:
    """Each estimate's E-value or robustness value, in one table, with their guide entries."""
    entries = " and ".join(guide_link(entry, links) for entry in SENSITIVITY_ENTRIES)
    return (f'<p>How strong something unmeasured would have to be to bring each estimate to '
            f'zero: <span class="method">Method: {entries}</span>. A larger value means '
            'a sturdier estimate within the same method. E-values and robustness percentages '
            'use different scales.</p>'
            f"{artifact_table_html(links.artifacts[ROBUSTNESS_ID])}")
