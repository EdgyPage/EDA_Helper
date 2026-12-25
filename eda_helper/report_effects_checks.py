"""The checks and the search in effects' Report: each graph's checks with their Proposals,
and the search's proposed graph, its depth, and the nodes it couldn't support.
"""

from __future__ import annotations

from dataclasses import replace

import pandas as pd

from . import page
from .artifacts import artifact_id_of
from .charts_findings import causal_graph_chart
from .effects_models import EVERY_UNIT
from .graph import CausalGraph, Node
from .graph_data import FLOORS_IN_A_THRESHOLD, LOOKED_FOR, THRESHOLD
from .records import Proposal, StepInputs
from .report import ReportLinks, citation_chips, guide_link
from .report_figures import add_figure, artifact_table_html, drawn_from
from .report_results import decision_of
from .report_statements import proposal_html
from .report_effects_dependences import ITEMS_SHOWN, _rest_of_items_html
from .report_effects_read import _Read, _graph_version_id_of, _written_cells
from .steps_effects import (GRAPH_CHECK_ID, GRAPH_CHECKS_ID, GRAPH_QUESTIONS_ID,
                            GRAPH_SEARCH_ID, SEARCH_LINKS_ID)
from .text import number_text
from .wording import count_of


# The Statistics guide entries the sections link, beyond those each claim carries.
GRAPH_CHECK_ENTRY = "graph-check"


STRENGTH_ENTRY = "binned-partial-correlation"


SEARCH_ENTRY = "pc-stable-search"


# How a graph check judges a pair, from graph_data's own numbers.
THRESHOLD_TEXT = (f"<p>A pair counts as related when its strength reaches its threshold: "
                  f"{THRESHOLD}, or {FLOORS_IN_A_THRESHOLD} times the noise floor (what chance "
                  "alone reaches at that many rows) where that is higher. A strength below "
                  "its threshold, even with an interval above 0, is too weak to tell from "
                  "chance at that many rows, so it doesn't contradict the graph; it doesn't "
                  "show the pair unrelated either.</p>")


# How to read what the data ask of a graph, and why a relation alone doesn't settle it.
QUESTIONS_TEXT = (
    "<p>Where the data and a graph disagree in a way that bears on an estimate, a question is "
    "listed under that graph. The graph's own estimate comes first. Beside it, where the times "
    "allow it, is the one that also holds the column in question fixed. What you know of the "
    "process answers the question. Until you answer, use the graph's estimate, and give the "
    "other beside it. The one exception is where the times leave neither usable, which the "
    "question then says. The Toolbox never changes your graph.</p>"
    "<p>Don't hold a column fixed only because the data relates it to the Target. Where the "
    "exposure changed the column, or where two other things both changed it, holding it fixed "
    "can create bias. For example, rush orders raise the oven's temperature and get more "
    "rechecks, and poor material gets more rechecks and more scrap. Among orders with the same "
    "number of rechecks, those that weren't rushed more often had poor material. So "
    "temperature and scrap look linked there, even if neither acts on the other.</p>")


# How the Proposals no step waits on are acted on.
GRAPH_PROPOSAL_NOTE = ("No step of this run waits on this Proposal: to take it, draw the "
                       "graph's next version in the Dashboard and name it in a later run.")


def _check_sentence_html(read: _Read, version: str, links: ReportLinks) -> str:
    """A graph's check against the data in its step's sentence, with its Citation chip."""
    check_id = _graph_version_id_of(GRAPH_CHECK_ID, version)
    sentence = read.artifacts[check_id].data["sentence"]
    return f"{page.escaped_text(sentence)} {citation_chips([check_id], links)}"


def _looked_for_text(read: _Read, version: str) -> str:
    """What the data were searched for before a graph is called not contradicted: the check's
    links and, where any were tried under it, the pairs asked whether an effect depends on
    another column; "" for a graph the check contradicts or couldn't test."""
    check = read.artifacts[_graph_version_id_of(GRAPH_CHECK_ID, version)].data
    if check["contradicted"] or not check["tested"]:
        return ""
    looked_for = LOOKED_FOR
    under = read.pairs[read.pairs["graph"] == version]
    tried = under[~_written_cells(under["note"])]
    if len(tried):
        found = int(tried["found"].astype(bool).sum())
        looked_for += (" A separate check asked whether an effect depends on another column, "
                       "so a graph this one doesn't contradict can still be asked about. The "
                       f"number of pairs tried under this graph is {number_text(len(tried))}, "
                       f"and the number found to depend is {number_text(found)}: the Effect "
                       "estimation page gives each.")
    return looked_for


def _questions_html(read: _Read, version: str, links: ReportLinks) -> list[str]:
    """What the data ask of the graph `version`, each question with its estimates; nothing where
    they ask nothing."""
    under = read.questions[read.questions["graph"] == version]
    shown = []
    for table_id, rows in under.groupby("artifact_id", sort=False):
        items = "".join(f"<li>{page.escaped_text(sentence)} {citation_chips([table_id], links)}"
                        "</li>" for sentence in rows["sentence"].head(ITEMS_SHOWN))
        shown += [f"<ul>{items}</ul>",
                  _rest_of_items_html(len(rows), "questions", table_id, links)]
    if shown:
        shown.insert(0, f"<h4>{page.escaped_text(_questions_heading(version))}</h4>")
    return shown


def _unasked_text(read: _Read, version: str) -> str:
    """Why each link the data show against the graph `version` that no question covers has
    none; "" where every one is asked about."""
    checks = read.artifacts[GRAPH_CHECKS_ID].data
    contradicted = checks[(checks["graph"] == version) & checks["contradicted"].astype(bool)]
    estimated = read.effects[(read.effects["graph"] == version)
                             & (read.effects["segment"] == EVERY_UNIT)
                             & ~_written_cells(read.effects["note"])]
    exposed = set(estimated["node"])
    if exposed:
        drawn = {graph.version: graph for graph in read.graphs}[version]
        exposed.add(drawn.nodes[-1].name)
    asked = read.questions[read.questions["graph"] == version]
    reasons = []
    for row in contradicted.to_dict("records"):
        pair = {row["first_node"], row["second_node"]}
        if any(node in pair and pair - {node} <= exposed for node in asked["node"]):
            continue
        named = f'"{row["first_node"]}" and "{row["second_node"]}"'
        why = f"no estimate under {version} was made that it bears on"
        if exposed and not pair & exposed:
            why = ("neither is the Target's Node, or the Node of an exposure estimated here. "
                   "The link can still change which columns an estimate should hold fixed, so "
                   "check that part of the graph too")
        reasons.append(f"The link between {named} has no question, since {why}.")
    return " ".join(reasons)


def _open_questions_text(read: _Read, row: dict[str, object]) -> str:
    """Beside an every-Unit estimate's or a pair's `row`: each question open about it, with the
    second estimate and which to use until it is answered, or that the data contradict its graph
    where none is; "" where the data don't disagree with it."""
    version = str(row["graph"])
    asked = read.questions[
        (read.questions["graph"] == version) & (read.questions["exposure"] == row["exposure"])
        & (read.questions["artifact_id"] == artifact_id_of(GRAPH_QUESTIONS_ID,
                                                           str(row["target"])))]
    if len(asked):
        beside = " ".join(dict.fromkeys(
            f"{each['question']} {each['beside_estimate']}"
            for each in asked.to_dict("records")))
        return (f"{count_of(len(asked), 'open question')} about {version}, given in full under "
                f"\"{_questions_heading(version)}\" on the Graph checks page: {beside}")
    if not read.artifacts[_graph_version_id_of(GRAPH_CHECK_ID, version)].data["contradicted"]:
        return ""
    return (f"The data contradict {version}, so this estimate rests on a graph the data "
            "disagree with. No question is open about it: use it, and say beside it that the "
            "data contradict its graph.")


def _questions_heading(version: str) -> str:
    """The heading of the questions about the graph `version`, which its estimates point to."""
    return f"Questions about {version}"


def _checks_html(read: _Read, inputs: StepInputs, links: ReportLinks) -> str:
    """Each graph's check on the Validation part: its sentence, each pair of Nodes it leaves
    unjoined, and each it couldn't test, then what the data ask of it; the table of every
    pair, where there is one; each Calendar Node Proposal."""
    shown = [f'<p>Each graph says some pairs of Nodes are unrelated once the Nodes drawn into '
             f"them are held fixed; the check measures each such pair on the Validation part. "
             f'<span class="method">Method: {guide_link(GRAPH_CHECK_ENTRY, links)}, '
             f"{guide_link(STRENGTH_ENTRY, links)}</span>.</p>", THRESHOLD_TEXT]
    if len(read.questions):
        shown.append(QUESTIONS_TEXT)
    for graph in read.graphs:
        check = read.artifacts[_graph_version_id_of(GRAPH_CHECK_ID, graph.version)].data
        pairs = "".join(f"<li>{page.escaped_text(sentence)}</li>"
                        for sentence in [*check["independences"], *check["untested"]])
        shown.append(f"<h3>{page.escaped_text(graph.version)}</h3>"
                     f"<p>{_check_sentence_html(read, graph.version, links)}</p>")
        looked_for = _looked_for_text(read, graph.version)
        if looked_for:
            shown.append(f"<p>{page.escaped_text(looked_for)}</p>")
        if pairs:
            shown.append(f"<ul>{pairs}</ul>")
        shown += _questions_html(read, graph.version, links)
        unasked = _unasked_text(read, graph.version)
        if unasked:
            shown.append(f"<p>{page.escaped_text(unasked)}</p>")
    checks = read.artifacts[GRAPH_CHECKS_ID]
    if not checks.data.empty:
        shown.append(artifact_table_html(checks))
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
