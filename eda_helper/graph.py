"""A Causal graph in pure Python: its Nodes and edges, `causal-graph-<n>.json` read and
written, loops refused, d-separation, the backdoor check, each exposure's adjustment set, the
independences a graph implies, a Calendar Node proposed, Nodes matched across graphs by name,
and the columns a Target may use (`usable_columns_of`).

**A Causal graph** is the person's drawing of which business quantities cause which. Each
Node is one business quantity, with the Clean datasets attached to it, the columns of each
that measure it and each dataset's Unit key, if it has one. The Nodes are listed in time order,
left to right as the Dashboard draws them, and the last holds the Target, so no edge leaves it;
other edges aren't held to the list's order, since where a dataset's times run against an edge
the Report warns, never refuses.
An edge (cause, effect) says the cause affects the effect. A Node for a cause that can't be
measured, such as market conditions, is drawn with no dataset. A Node also lists its
`exposures`, the columns whose effect on the Target an effects run estimates, one at a time,
and the columns `recorded_before_exposure`, its columns known to be recorded before any of
its exposures.

**A Node's events.** A Node whose datasets have a Unit key may also name, among its columns,
what an effects run makes from each Unit's events there: "<Node>: count", how many;
"<Node>: happened", whether any did; and "<Node>: duration in hours", from the first start to
the last end. They are named as a measured column is, so the file has no key for them. The
count and whether any happened are one exposure told two ways, so a Node naming both is
refused, as is the last Node naming any.

**The file.** A Causal graph is the Study's `causal-graph-<n>.json`, never changed once
written: a change is saved as the next version. It is JSON, indented by two spaces, in a fixed
key order: `nodes` (each `name`, `can_be_measured`, `datasets` (each `dataset`, by its
version name, `columns` and `unit_key`, null for none), `exposures`,
`recorded_before_exposure`, `notes`), `edges` (each `cause` and `effect`, by Node name) and
`notes`. A loop, a Node named twice, an edge drawn twice or to a Node not drawn, an edge
leaving the last Node, or a Node's column it doesn't hold is refused as read and as written.

**What it answers**, each by Node name:

- whether two lists of Nodes are d-separated given a third: whether the graph says the first
  carry no information about the second once the third are known (Lauritzen et al. 1990,
  through the moral graph of their ancestors);
- whether a list of Nodes passes Pearl's backdoor check for an exposure's Node: holding them
  fixed takes out every other route by which the exposure's Node and the Target are linked,
  and none of them is caused by the exposure's Node (Pearl 2009, Def. 3.3.1);
- each exposure's adjustment set, the Nodes whose columns its effect model holds fixed:
  Henckel, Perkovic and Maathuis's (2022) O-set, the most precise set the graph allows,
  cross-checked by a minimal set pruned from it one Node at a time. Columns from the
  exposure's own Node are left out, unless marked as recorded before the exposure, since the
  graph doesn't say which came first. Where the O-set needs a Node that can't be measured, the
  measured Nodes that can stand in for it are used; where none can, the result says the
  effect can't be estimated and why;
- whether an exposure's effect may be estimated within one level of another column, a Segment:
  not where that would hold fixed something the exposure may change or the Target's own Node, or
  open a route between the exposure and the Target;
- the independences the graph implies, for the graph check (`graph_data.graph_check`) to test
  against the data: one for each pair of Nodes with no edge between them, given both Nodes'
  causes (their parents) (Shipley 2000's basis set);
- a Calendar Node, proposed and never added, when a Node has no Unit key and joins each Unit
  by day, since trend, time of year and weekday move such a Node and the Target together;
- each Node across a list of graphs, matched by name: graphs are compared side by side, never
  composed into one.
"""

from __future__ import annotations

import itertools
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import NoReturn

from .records import Proposal
from .refusals import refuse
from .rules import RULES, sentence_of
from .wording import joined_as_list

# The Causal graph's rule data, from the shared rule data (`rules.py`), which the Dashboard's
# Causal graph panel reads too: its version name, its file's keys, what its file's refusals
# call each part of the file, and the sentences of its check and its file's reader.
GRAPH_RULES = RULES["graph"]
GRAPH_VERSION_STEM = "causal-graph"
# How a Causal graph the search found opens its notes (graph_data's Proposal writes them so).
SEARCHED_GRAPH_NOTES = "Found by the tiered PC-stable search"
# A Causal graph's version name, such as "causal-graph-2", whose file is causal-graph-2.json.
VERSION_PATTERN = re.compile(GRAPH_RULES["version_pattern"])
# The keys of the graph's file, of each Node, each attached dataset and each edge, in order.
GRAPH_KEYS = tuple(GRAPH_RULES["keys"]["graph"])
NODE_KEYS = tuple(GRAPH_RULES["keys"]["node"])
DATASET_KEYS = tuple(GRAPH_RULES["keys"]["dataset"])
EDGE_KEYS = tuple(GRAPH_RULES["keys"]["edge"])
# What a refusal of a file of the wrong shape calls each part of it, such as "Each edge".
FILE_PARTS = GRAPH_RULES["parts"]
# The Node a Calendar Node proposal names, and what it measures.
CALENDAR = "Calendar"
# The fix every refusal of a file of the wrong shape ends with.
AGAIN = sentence_of("graph", "again")
CALENDAR_MEASURES = ("trend", "time of year", "weekday")
# The columns made from a Node's events, by what each holds, and each one's name on the graph,
# such as "{node}: count".
COUNT = "count"
HAPPENED = "happened"
DURATION = "duration"
EVENT_COLUMNS = GRAPH_RULES["event_columns"]
# How a claim says such a column moves, and how a sentence names it.
EVENT_STEPS = {COUNT: "each further visit to {node}", HAPPENED: "having been to {node}",
               DURATION: "each further hour from first start to last end at {node}"}
EVENT_WORDS = {COUNT: "the number of visits to {node}",
               HAPPENED: "whether the Unit had been to {node}",
               DURATION: "the hours at {node}"}


# The rules that keep an exposure from being estimated within a column's levels.
MAY_BE_CHANGED = "the exposure may change the column"
AT_THE_TARGET = "the column is at the Target's own Node"
OPENS_A_ROUTE = "looking within the column opens a route"


@dataclass(frozen=True, kw_only=True)
class AttachedDataset:
    """A Clean dataset attached to a Node: its version name, such as "clean-orders-3", the
    columns of it that measure the Node, and its Unit key column, None where it has none."""

    dataset: str
    columns: list[str]
    unit_key: str | None = None


@dataclass(frozen=True, kw_only=True)
class Node:
    """One business quantity in a Causal graph. A Node that can't be measured has no dataset.
    `exposures` are the columns whose effect on the Target is estimated, one at a time;
    `recorded_before_exposure` are the Node's columns known to be recorded before them."""

    name: str
    can_be_measured: bool = True
    datasets: list[AttachedDataset] = field(default_factory=list)
    exposures: list[str] = field(default_factory=list)
    recorded_before_exposure: list[str] = field(default_factory=list)
    notes: str = ""


@dataclass(frozen=True, kw_only=True)
class CausalGraph:
    """A Causal graph: its version name, its Nodes in time order (the last holding the
    Target), and its edges, each a (cause, effect) pair of Node names."""

    version: str
    nodes: list[Node]
    edges: list[tuple[str, str]]
    notes: str = ""


@dataclass(frozen=True, kw_only=True)
class AdjustmentSet:
    """What an exposure's effect model holds fixed, read from the graph.

    `nodes` is the O-set (or the measured Nodes standing in for it) and `minimal_nodes` the
    minimal set pruned from it, each in the graph's order; `columns` and `minimal_columns` are
    their columns, followed by the exposure's own Node's columns marked as recorded before it.
    `same_node_columns_left_out` are the exposure's Node's other columns, left out.
    `reaches_target` is False where the graph draws no path from the exposure's Node to the
    Target's. `why_not_estimable` is None, or the plain sentences saying why the effect can't
    be estimated, and then every list is empty. `notes` are plain sentences a Report shows.
    """

    exposure_node: str
    exposure_column: str
    target_node: str
    nodes: list[str]
    minimal_nodes: list[str]
    columns: list[str]
    minimal_columns: list[str]
    same_node_columns_left_out: list[str]
    reaches_target: bool
    why_not_estimable: str | None
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True, kw_only=True)
class ImpliedIndependence:
    """One independence a graph implies: two Nodes with no edge between them carry no
    information about each other once `given_nodes`, both Nodes' parents, are known.
    `why_not_testable` is None, or says which of them can't be measured."""

    first_node: str
    second_node: str
    given_nodes: list[str]
    why_not_testable: str | None


@dataclass(frozen=True, kw_only=True)
class GraphColumn:
    """A column as a Causal graph places it: its `name`, the Clean `dataset` it is a column of,
    and the columns it was `made_from`, none for one that holds its own values."""

    name: str
    dataset: str
    made_from: tuple[GraphColumn, ...] = ()


@dataclass(frozen=True, kw_only=True)
class UsableColumns:
    """The columns of those offered that a Target may use by its Causal graphs: their `names`,
    in the order offered; why each other one is `left_out`, by its name; and `warnings` of
    what the graphs don't say. `nodes` gives, by each graph's version, the Nodes each usable
    column is read at; a graph that places the Target nowhere isn't there."""

    names: list[str]
    left_out: dict[str, str]
    warnings: list[str]
    nodes: dict[str, dict[str, list[str]]] = field(default_factory=dict)


# --- Nodes ---------------------------------------------------------------------------------

def node_named(graph: CausalGraph, name: str) -> Node:
    """The Node of `graph` named `name`; refuses where the graph draws none."""
    for node in graph.nodes:
        if node.name == name:
            return node
    names = ", ".join(f'"{node.name}"' for node in graph.nodes)
    refuse(f'{graph.version} has no Node named "{name}". Its Nodes are {names}.')


def node_names_of(graph: CausalGraph) -> list[str]:
    """The names of the graph's Nodes, in its order."""
    return [node.name for node in graph.nodes]


def columns_of(node: Node) -> list[str]:
    """Every column attached to `node`, each once, in the order its datasets list them."""
    found = []
    for dataset in node.datasets:
        for column in dataset.columns:
            if column not in found:
                found.append(column)
    return found


@dataclass(frozen=True, kw_only=True)
class EventColumn:
    """A column made from the events of the Node `node`: `holds` is COUNT, HAPPENED or
    DURATION."""

    node: str
    holds: str


def event_columns_of(node_name: str) -> dict[str, str]:
    """The name of each column that can be made from the events of the Node `node_name`, by
    what it holds: {"count": "Picking: count", ...}."""
    return {holds: name.format(node=node_name) for holds, name in EVENT_COLUMNS.items()}


def event_columns_among(node_name: str, columns: Iterable[str]) -> dict[str, str]:
    """Those of `columns` made from the events of the Node `node_name`, each with what it
    holds: {"Picking: count": "count"}. The measured ones are left out."""
    return {name: holds for holds, name in event_columns_of(node_name).items()
            if name in columns}


def event_column_named(graph: CausalGraph, column: str) -> EventColumn | None:
    """What `column` holds where a Node of `graph` names it as made from its events; None for
    a measured column."""
    for node in graph.nodes:
        holds = event_columns_among(node.name, columns_of(node)).get(column)
        if holds is not None:
            return EventColumn(node=node.name, holds=holds)
    return None


def has_event_exposure(graphs: list[CausalGraph]) -> bool:
    """Whether any of `graphs` names a column made from a Node's events as an exposure."""
    for graph in graphs:
        for node in graph.nodes:
            if any(event_column_named(graph, exposure) for exposure in node.exposures):
                return True
    return False


def event_step_text(column: EventColumn) -> str:
    """How a claim says `column` moves: "each further visit to Picking"."""
    return EVENT_STEPS[column.holds].format(node=column.node)


def column_text(graph: CausalGraph, column: str) -> str:
    """`column` as a sentence names it: a measured column by its name, one made from a Node's
    events in words, such as "the number of visits to Picking"."""
    event_column = event_column_named(graph, column)
    if event_column is None:
        return column
    return EVENT_WORDS[event_column.holds].format(node=event_column.node)


def is_searched(graph: CausalGraph) -> bool:
    """Whether the graph search found `graph`: its notes open as the search's Proposal writes
    them."""
    return graph.notes.startswith(SEARCHED_GRAPH_NOTES)


def nodes_matched_by_name(graphs: list[CausalGraph]) -> dict[str, list[str]]:
    """Each Node name drawn in any of `graphs`, in the order first drawn, with the version of
    each graph that draws it. Graphs are matched by name and compared, never composed."""
    matched: dict[str, list[str]] = {}
    for drawn in graphs:
        for node in drawn.nodes:
            matched.setdefault(node.name, []).append(drawn.version)
    return matched


# --- The check -----------------------------------------------------------------------------

def check_causal_graph(graph: CausalGraph) -> None:
    """Refuse a graph that can't be drawn: a version not named causal-graph-<n>, no Node, a
    Node named twice, an edge to a Node not drawn or leaving the last Node, a last Node that
    can't be measured, a Node's columns out of step with it, a column made from events where
    none can be, or a loop."""
    _check_version(graph.version)
    if not graph.nodes:
        refuse(_sentence("no_node", version=graph.version))
    names = node_names_of(graph)
    for name in names:
        if names.count(name) > 1:
            refuse(_sentence("node_twice", version=graph.version, name=name))
    _check_edges(graph, names)
    target = graph.nodes[-1]
    if not target.can_be_measured:
        refuse(_sentence("last_node_unmeasured", version=graph.version, name=target.name))
    for node in graph.nodes:
        _check_node(graph.version, node)
        _check_event_columns(graph.version, node, is_last=node is target)
    loop = _loop_in(graph)
    if loop:
        refuse(_sentence("loop", version=graph.version, loop=" → ".join(loop)))


def _sentence(name: str, /, **values: object) -> str:
    """The graph rules' sentence `name`, from the shared rule data, filled from `values`."""
    return sentence_of("graph", name, **values)


def _check_edges(graph: CausalGraph, names: list[str]) -> None:
    """Refuse an edge to or from a Node not drawn, one drawn twice, or one out of the last
    Node."""
    for cause, effect in graph.edges:
        if graph.edges.count((cause, effect)) > 1:
            refuse(_sentence("edge_twice", version=graph.version, cause=cause, effect=effect))
        for end in (cause, effect):
            if end not in names:
                refuse(_sentence("edge_to_no_node", version=graph.version, cause=cause,
                                 effect=effect, end=end))
        if cause == names[-1]:
            refuse(_sentence("edge_from_last_node", version=graph.version, cause=cause,
                             effect=effect))


def _check_version(version: str) -> None:
    """Refuse a version name not of the form causal-graph-<n>."""
    if not VERSION_PATTERN.fullmatch(version):
        refuse(_sentence("version_name", version=version))


def _check_node(version: str, node: Node) -> None:
    """Refuse a Node whose datasets don't fit whether it can be measured, or that lists an
    exposure or a column recorded before it that isn't one of its columns."""
    if not node.can_be_measured and node.datasets:
        refuse(_sentence("unmeasured_with_datasets", version=version, name=node.name))
    columns = columns_of(node)
    if node.can_be_measured and not columns:
        refuse(_sentence("no_columns", version=version, name=node.name))
    listed = [(node.exposures, _sentence("as_exposure")),
              (node.recorded_before_exposure, _sentence("as_recorded_before"))]
    for names, as_what in listed:
        for column in names:
            if column not in columns:
                refuse(_sentence("column_not_held", version=version, name=node.name,
                                 column=column, as_what=as_what))


def _check_event_columns(version: str, node: Node, *, is_last: bool) -> None:
    """Refuse a column made from `node`'s events on the last Node or beside a dataset with no
    Unit key, and a Node naming both its count and whether any happened."""
    named = event_columns_among(node.name, columns_of(node))
    if not named:
        return
    first_named = next(iter(named))
    if is_last:
        refuse(_sentence("event_column_on_last_node", version=version, name=node.name,
                         column=first_named))
    for dataset in node.datasets:
        if dataset.unit_key is None:
            refuse(_sentence("event_column_no_unit_key", version=version, name=node.name,
                             column=first_named, dataset=dataset.dataset))
    if {COUNT, HAPPENED} <= set(named.values()):
        names = event_columns_of(node.name)
        refuse(_sentence("event_columns_both", version=version, name=node.name,
                         count=names[COUNT], happened=names[HAPPENED]))


def _loop_in(graph: CausalGraph) -> list[str]:
    """A loop in the graph's edges as the Nodes along it, cause first, the first Node again
    at the end, such as ["A", "B", "A"]; empty where there is none.

    Kahn's sort: Nodes with no cause left are taken away until none is. Every Node still left
    has a cause still left, so walking from cause to cause must come back to a Node."""
    parents = parents_of(graph)
    left = node_names_of(graph)
    taken_one = True
    while taken_one:
        taken_one = False
        for name in list(left):
            if not parents[name] & set(left):
                left.remove(name)
                taken_one = True
    if not left:
        return []
    walk = [left[0]]
    while True:
        cause = _first_in_order(left, parents[walk[-1]])
        if cause in walk:
            return [cause, *reversed(walk[walk.index(cause):])]
        walk.append(cause)


def _first_in_order(order: list[str], names: set[str]) -> str:
    """The first name of `order` that is in `names`."""
    for name in order:
        if name in names:
            return name
    # Never reached: `_loop_in` asks only for a Node still left, whose causes include one.
    raise ValueError("no name of the order is in the set")


# --- The file ------------------------------------------------------------------------------

def causal_graph_files(study_folder: Path) -> list[Path]:
    """The Study's Causal graph files in version order."""
    paths = [path for path in study_folder.glob(f"{GRAPH_VERSION_STEM}-*.json")
             if VERSION_PATTERN.fullmatch(path.stem) is not None]
    return sorted(paths, key=_file_version)


def _file_version(path: Path) -> int:
    """The version number of a Causal graph's file."""
    return version_number_of(path.stem)


def version_number_of(version: str) -> int:
    """The number of a Causal graph's version, such as 2 for causal-graph-2."""
    return int(version.removeprefix(f"{GRAPH_VERSION_STEM}-"))


def read_causal_graph(study_folder: Path, version: str) -> CausalGraph:
    """Read the Study's Causal graph `version`, such as "causal-graph-2", from its file,
    `causal-graph-2.json`; refuses a file that is missing, of the wrong shape, or holds a graph
    `check_causal_graph` refuses."""
    _check_version(version)
    path = study_folder / f"{version}.json"
    if not path.is_file():
        refuse(f"The Study has no {version}.json, so {version} can't be read. Name a version "
               "the Study holds, such as causal-graph-1.")
    try:
        values = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        refuse(_sentence("not_json", version=version, again=AGAIN))
    drawn = _graph_from_values(values, version)
    check_causal_graph(drawn)
    return drawn


def write_causal_graph(graph: CausalGraph, study_folder: Path) -> None:
    """Write `graph` into the Study as its version's file, such as `causal-graph-2.json`;
    refuses a graph `check_causal_graph` refuses, and a version the Study already holds, since
    a Causal graph is never changed once written."""
    check_causal_graph(graph)
    path = study_folder / f"{graph.version}.json"
    if path.exists():
        refuse(f"The Study already holds {graph.version}.json, and a Causal graph is never "
               "changed once written. Save the change as the next version.")
    path.write_text(causal_graph_text(graph), encoding="utf-8", newline="\n")


def causal_graph_text(graph: CausalGraph) -> str:
    """The text of the graph's file: JSON indented by two spaces, in the fixed key order, and
    a newline, as JavaScript's `JSON.stringify(values, null, 2)` writes it."""
    nodes = []
    for node in graph.nodes:
        datasets = [{"dataset": dataset.dataset, "columns": dataset.columns,
                     "unit_key": dataset.unit_key} for dataset in node.datasets]
        nodes.append({"name": node.name, "can_be_measured": node.can_be_measured,
                      "datasets": datasets, "exposures": node.exposures,
                      "recorded_before_exposure": node.recorded_before_exposure,
                      "notes": node.notes})
    edges = [{"cause": cause, "effect": effect} for cause, effect in graph.edges]
    values = {"nodes": nodes, "edges": edges, "notes": graph.notes}
    return f"{json.dumps(values, indent=2, ensure_ascii=False)}\n"


def _graph_from_values(values: object, version: str) -> CausalGraph:
    """The graph a file's JSON values hold; refuses values of the wrong shape."""
    source = f"{version}.json"
    graph_values = _checked_object(values, GRAPH_KEYS, FILE_PARTS["file"], source)
    nodes = [_node_from_values(each, source)
             for each in _checked_list(graph_values["nodes"], FILE_PARTS["nodes"], source)]
    edges = []
    for each in _checked_list(graph_values["edges"], FILE_PARTS["edges"], source):
        edge = _checked_object(each, EDGE_KEYS, FILE_PARTS["edge"], source)
        edges.append((_checked_text(edge["cause"], FILE_PARTS["cause"], source),
                      _checked_text(edge["effect"], FILE_PARTS["effect"], source)))
    notes = _checked_text(graph_values["notes"], FILE_PARTS["notes"], source)
    return CausalGraph(version=version, nodes=nodes, edges=edges, notes=notes)


def _node_from_values(values: object, source: str) -> Node:
    """The Node a file's JSON values hold; refuses values of the wrong shape."""
    node = _checked_object(values, NODE_KEYS, FILE_PARTS["node"], source)
    if not isinstance(node["can_be_measured"], bool):
        _refuse_file(source, _sentence("must_be_true_or_false"))
    datasets = []
    for each in _checked_list(node["datasets"], FILE_PARTS["datasets"], source):
        dataset = _checked_object(each, DATASET_KEYS, FILE_PARTS["dataset"], source)
        unit_key = dataset["unit_key"]
        if unit_key is not None:
            unit_key = _checked_text(unit_key, FILE_PARTS["unit_key"], source)
        datasets.append(AttachedDataset(
            dataset=_checked_text(dataset["dataset"], FILE_PARTS["dataset_name"], source),
            columns=_checked_texts(dataset["columns"], FILE_PARTS["dataset_columns"], source),
            unit_key=unit_key))
    return Node(name=_checked_text(node["name"], FILE_PARTS["node_name"], source),
                can_be_measured=node["can_be_measured"], datasets=datasets,
                exposures=_checked_texts(node["exposures"], FILE_PARTS["exposures"], source),
                recorded_before_exposure=_checked_texts(
                    node["recorded_before_exposure"], FILE_PARTS["recorded_before_exposure"],
                    source),
                notes=_checked_text(node["notes"], FILE_PARTS["node_notes"], source))


def _refuse_file(source: str, what_is_wrong: str) -> NoReturn:
    """Refuse the file `source` as a Causal graph's, saying `what_is_wrong` with it and how
    to fix it."""
    refuse(_sentence("file_refused", source=source, what=what_is_wrong, again=AGAIN))


def _checked_object(value: object, keys: tuple[str, ...], what: str,
                    source: str) -> dict[str, object]:
    """`value`, refused unless it is a JSON object holding exactly `keys`."""
    if not isinstance(value, dict) or set(value) != set(keys):
        _refuse_file(source, _sentence("must_be_object", what=what, keys=", ".join(keys)))
    return value


def _checked_list(value: object, what: str, source: str) -> list[object]:
    """`value`, refused unless it is a JSON list."""
    if not isinstance(value, list):
        _refuse_file(source, _sentence("must_be_list", what=what))
    return value


def _checked_text(value: object, what: str, source: str) -> str:
    """`value`, refused unless it is text."""
    if not isinstance(value, str):
        _refuse_file(source, _sentence("must_be_text", what=what))
    return value


def _checked_texts(value: object, what: str, source: str) -> list[str]:
    """`value`, refused unless it is a list of texts."""
    values = _checked_list(value, what, source)
    for each in values:
        _checked_text(each, _sentence("each_of", what=what), source)
    return values


# --- d-separation and the backdoor check ---------------------------------------------------

def is_d_separated(graph: CausalGraph, first: list[str], second: list[str],
                   given: list[str]) -> bool:
    """Whether the graph says the Nodes `first` carry no information about the Nodes
    `second` once the Nodes `given` are known (they are d-separated given them)."""
    check_causal_graph(graph)
    for name in [*first, *second, *given]:
        node_named(graph, name)
    return _is_separated(parents_of(graph), set(first), set(second), set(given))


def is_valid_adjustment(graph: CausalGraph, exposure_node: str, nodes: list[str]) -> bool:
    """Whether holding the Nodes `nodes` fixed passes Pearl's backdoor check for an exposure
    in `exposure_node`, against the Target's Node: no Node of them is caused by the exposure's
    Node, and they take out every other route linking it to the Target's Node."""
    check_causal_graph(graph)
    _check_exposure_node(graph, exposure_node)
    for name in nodes:
        node_named(graph, name)
    return _is_backdoor_set(parents_of(graph), exposure_node, graph.nodes[-1].name, set(nodes))


def parents_of(graph: CausalGraph) -> dict[str, set[str]]:
    """Each Node's parents, the Nodes with an edge into it, by Node name."""
    parents: dict[str, set[str]] = {node.name: set() for node in graph.nodes}
    for cause, effect in graph.edges:
        parents[effect].add(cause)
    return parents


def _ancestors_of(parents: dict[str, set[str]], names: set[str]) -> set[str]:
    """`names` and every Node with a path of edges into one of them."""
    found = set(names)
    stack = list(names)
    while stack:
        for parent in parents[stack.pop()]:
            if parent not in found:
                found.add(parent)
                stack.append(parent)
    return found


def _descendants_of(parents: dict[str, set[str]], names: set[str]) -> set[str]:
    """`names` and every Node with a path of edges from one of them."""
    children: dict[str, set[str]] = {name: set() for name in parents}
    for child, its_parents in parents.items():
        for parent in its_parents:
            children[parent].add(child)
    return _ancestors_of(children, names)


def _is_separated(parents: dict[str, set[str]], first: set[str], second: set[str],
               given: set[str]) -> bool:
    """Whether `first` and `second` are d-separated given `given` (Lauritzen et al. 1990):
    they are when no line joins them, outside `given`, in the moral graph of their ancestors,
    which links each Node to its parents and each two parents of one Node to each other."""
    if first & second:
        return False
    kept = _ancestors_of(parents, first | second | given)
    linked: dict[str, set[str]] = {name: set() for name in kept}
    for child in kept:
        for parent in parents[child]:
            linked[child].add(parent)
            linked[parent].add(child)
        for one, other in itertools.combinations(sorted(parents[child]), 2):
            linked[one].add(other)
            linked[other].add(one)
    reached = first - given
    stack = list(reached)
    while stack:
        for name in linked[stack.pop()] - given:
            if name in second:
                return False
            if name not in reached:
                reached.add(name)
                stack.append(name)
    return True


def _is_backdoor_set(parents: dict[str, set[str]], exposure: str, target: str,
                     nodes: set[str]) -> bool:
    """Whether `nodes` passes Pearl's backdoor check (2009, Def. 3.3.1): none of them is the
    exposure's Node or caused by it, and they d-separate it from the Target's Node once the
    edges out of the exposure's Node are taken away."""
    if nodes & _descendants_of(parents, {exposure}):
        return False
    return _is_separated(_without_edges_out_of(parents, exposure), {exposure}, {target}, nodes)


def _without_edges_out_of(parents: dict[str, set[str]], name: str) -> dict[str, set[str]]:
    """`parents` with every edge out of the Node `name` taken away."""
    return {child: its_parents - {name} for child, its_parents in parents.items()}


# --- The adjustment set --------------------------------------------------------------------

def adjustment_set(graph: CausalGraph, exposure_node: str,
                   exposure_column: str) -> AdjustmentSet:
    """The Nodes and columns an effect model for `exposure_column`, in the Node
    `exposure_node`, holds fixed: the O-set, or the measured Nodes standing in for it, and a
    minimal set as a cross-check; or, where a Node that can't be measured leaves no valid
    choice, why the effect can't be estimated."""
    check_causal_graph(graph)
    _check_exposure_node(graph, exposure_node)
    node = node_named(graph, exposure_node)
    if exposure_column not in columns_of(node):
        refuse(f'"{exposure_column}" isn\'t one of the columns attached to "{exposure_node}" '
               f"({', '.join(columns_of(node))}), so its effect can't be estimated there.")
    parents = parents_of(graph)
    order = node_names_of(graph)
    target = order[-1]
    measured = {each.name for each in graph.nodes if each.can_be_measured}
    reaches_target = target in _descendants_of(parents, {exposure_node})
    o_set = _o_set(parents, exposure_node, target)
    stand_in = _stand_in_set(parents, exposure_node, target, measured)
    # With no path to the Target there is no O-set, and the stand-in set is used: valid
    # whenever any set of measured Nodes is.
    if o_set is not None and o_set <= measured:
        chosen = o_set
    elif _is_backdoor_set(parents, exposure_node, target, stand_in):
        chosen = stand_in
    else:
        blocking = _unmeasured_blocking(parents, exposure_node, target, measured, order)
        return AdjustmentSet(
            exposure_node=exposure_node, exposure_column=exposure_column, target_node=target,
            nodes=[], minimal_nodes=[], columns=[], minimal_columns=[],
            same_node_columns_left_out=[],
            reaches_target=reaches_target,
            why_not_estimable=_why_not_estimable(graph, exposure_node, exposure_column,
                                                 blocking))
    minimal = _pruned(parents, exposure_node, target, chosen, order)
    same_node_kept = [column for column in node.recorded_before_exposure
                      if column != exposure_column]
    left_out = [column for column in columns_of(node)
                if column not in [exposure_column, *same_node_kept]]
    notes = _adjustment_notes(graph, exposure_node, exposure_column, left_out)
    if o_set is None:
        notes.append(f'The graph draws no path from "{exposure_node}" to "{target}", the '
                     f"Target's Node, so the graph says {exposure_column} does not affect "
                     "the Target. The run still estimates it, as a check: an "
                     "estimate whose interval leaves out 0 suggests the graph is missing a "
                     "path.")
    elif chosen is not o_set:
        notes.append(_stand_in_note(graph, exposure_column, o_set - measured, chosen))
    return AdjustmentSet(
        exposure_node=exposure_node, exposure_column=exposure_column, target_node=target,
        nodes=_in_order(order, chosen), minimal_nodes=_in_order(order, minimal),
        columns=_columns_of_nodes(graph, chosen) + same_node_kept,
        minimal_columns=_columns_of_nodes(graph, minimal) + same_node_kept,
        same_node_columns_left_out=left_out, reaches_target=reaches_target,
        why_not_estimable=None, notes=notes)


def _check_exposure_node(graph: CausalGraph, name: str) -> None:
    """Refuse the Node `name` as the exposure's where it holds the Target or can't be
    measured, since then the graph can't give an effect of its columns."""
    node = node_named(graph, name)
    if node is graph.nodes[-1]:
        refuse(f'"{name}" is the last Node of {graph.version}, which holds the Target, so the '
               "graph can't say what its own columns do to the Target. Pick the column "
               "whose influence on the Target to estimate from a Node before it.")
    if not node.can_be_measured:
        refuse(f'"{name}" is a Node that can\'t be measured, so it has no column whose effect '
               "can be estimated. Pick one from a Node with columns attached.")


def _o_set(parents: dict[str, set[str]], exposure: str, target: str) -> set[str] | None:
    """Henckel, Perkovic and Maathuis's (2022) O-set: the parents of the Nodes on a path from
    the exposure's Node to the Target's, less the exposure's Node and every Node those cause;
    None where the graph draws no such path."""
    on_the_way = ((_descendants_of(parents, {exposure}) - {exposure})
                  & _ancestors_of(parents, {target}))
    if not on_the_way:
        return None
    found: set[str] = set()
    for name in on_the_way:
        found |= parents[name]
    return found - _descendants_of(parents, on_the_way) - {exposure}


def _stand_in_set(parents: dict[str, set[str]], exposure: str, target: str,
                  measured: set[str]) -> set[str]:
    """The measured Nodes, not caused by the exposure's Node, with a path into it or into the
    Target's Node once the edges out of the exposure's Node are taken away. Where any set of
    measured Nodes passes the backdoor check, this one does (van der Zander, Liśkiewicz and
    Textor 2019)."""
    allowed = measured - _descendants_of(parents, {exposure}) - {target}
    cut = _without_edges_out_of(parents, exposure)
    return _ancestors_of(cut, {exposure, target}) & allowed


def _unmeasured_blocking(parents: dict[str, set[str]], exposure: str, target: str,
                         measured: set[str], order: list[str]) -> list[str]:
    """The Nodes that can't be measured whose absence leaves no valid set: from every Node
    the stand-in set would hold were all measured, each such Node is dropped, in the graph's
    order, while what is left still passes the backdoor check."""
    every = _stand_in_set(parents, exposure, target, set(parents))
    kept = set(every)
    for name in order:
        if name in every - measured and _is_backdoor_set(parents, exposure, target,
                                                         kept - {name}):
            kept.remove(name)
    return _in_order(order, kept - measured)


def _pruned(parents: dict[str, set[str]], exposure: str, target: str, nodes: set[str],
            order: list[str]) -> set[str]:
    """A minimal set within `nodes` (Tian, Paz and Pearl 1998): each Node is dropped, in the
    graph's order and again until none drops, while what is left passes the backdoor check."""
    kept = set(nodes)
    dropped_one = True
    while dropped_one:
        dropped_one = False
        for name in order:
            if name in kept and _is_backdoor_set(parents, exposure, target, kept - {name}):
                kept.remove(name)
                dropped_one = True
    return kept


def _in_order(order: list[str], names: set[str]) -> list[str]:
    """`names` in the graph's order."""
    return [name for name in order if name in names]


def _columns_of_nodes(graph: CausalGraph, names: set[str]) -> list[str]:
    """The columns of the Nodes `names`, Node by Node in the graph's order."""
    found = []
    for node in graph.nodes:
        if node.name in names:
            found += columns_of(node)
    return found


def _quoted(names: list[str]) -> str:
    """Node names in quotes, joined as a sentence lists them: "A", "A" and "B", or
    "A", "B" and "C"."""
    if not names:
        return ""
    return joined_as_list([f'"{name}"' for name in names])


def _adjustment_notes(graph: CausalGraph, exposure_node: str, exposure_column: str,
                      left_out: list[str]) -> list[str]:
    """The note on the exposure's own Node's columns left out, where any are."""
    if not left_out:
        return []
    it = _agreeing_word(left_out, "it", "them")
    also_held = joined_as_list([column_text(graph, column) for column in left_out])
    exposure_column = column_text(graph, exposure_column)
    return [f'"{exposure_node}" also holds {also_held}, beside '
            f"{exposure_column}. {graph.version} doesn't mark {it} as recorded before "
            f"{exposure_column}, so {_agreeing_word(left_out, 'it is', 'they are')} left out "
            f"of the effect model rather than held fixed in it beside {exposure_column}: if "
            f"{exposure_column} changed {it}, holding {it} fixed could hide part of how "
            f"{exposure_column} affects the Target."]


def _stand_in_note(graph: CausalGraph, exposure_column: str, unmeasured: set[str],
                   chosen: set[str]) -> str:
    """The note saying which measured Nodes stand in for the Nodes that can't be measured."""
    order = node_names_of(graph)
    exposure_column = column_text(graph, exposure_column)
    names = _in_order(order, unmeasured)
    stand_ins = _in_order(order, chosen)
    if stand_ins:
        instead = (f"{_quoted(stand_ins)} {_agreeing_word(stand_ins, 'is', 'are')} held fixed "
                   "instead")
    else:
        instead = "nothing needs to be held fixed instead"
    return (f"Holding {_quoted(names)} fixed (putting {_agreeing_word(names, 'it', 'them')} "
            f"in the effect model beside {exposure_column}) would give the most precise "
            f"estimate, but {_agreeing_word(names, 'it', 'they')} can't be measured, so "
            f"{instead}. If the graph is right, that still closes every other route between "
            f"{exposure_column} and the Target (each way the graph links the two, other than "
            f"{exposure_column}'s own effect), and what is lost is precision.")


def _why_not_estimable(graph: CausalGraph, exposure_node: str, exposure_column: str,
                       blocking: list[str]) -> str:
    """Why the effect of `exposure_column` can't be estimated: the Nodes that can't be
    measured, and what would let it be estimated."""
    names = _quoted(blocking)
    target = graph.nodes[-1].name
    it = _agreeing_word(blocking, "it", "them")
    event_column = event_column_named(graph, exposure_column)
    if event_column is not None:
        exposure_column = event_step_text(event_column)
    return (f'How {exposure_column} (Node "{exposure_node}") affects the Target can\'t '
            f"be estimated from {graph.version}. The graph links {names}, which can't be "
            f'measured, to both "{exposure_node}" and "{target}", the Target\'s Node, and no '
            "measured Node sits between them to hold fixed. So a difference in the Target "
            f"could come from {names} rather than from {exposure_column}. To estimate the "
            f'effect, measure {names}, or a Node between {it} and "{exposure_node}" or '
            f'"{target}", and attach its columns in the next version of the graph.')


# --- An effect within a Segment ------------------------------------------------------------

def ruled_out_by(graph: CausalGraph, adjustment: AdjustmentSet,
                 column: str) -> tuple[str, str] | None:
    """Which rule keeps the exposure of `adjustment` from being estimated within one level of
    `column`, and the Node of that column it applies to; None where it can be. Looking within
    a level holds the column's Node fixed beside the adjustment set, so it can't be where the
    exposure's Node leads to that Node (MAY_BE_CHANGED), where that Node is the Target's
    (AT_THE_TARGET), or where the set passes the backdoor check without that Node and no
    longer does with it (OPENS_A_ROUTE).

    A column at the exposure's own Node can (`order_not_drawn_note` says what to watch for),
    and so can one no Node of `graph` holds, since the graph says nothing of it."""
    exposure_node = adjustment.exposure_node
    after = _descendants_of(parents_of(graph), {exposure_node})
    held = adjustment.nodes
    for name in _nodes_holding(graph, column):
        if name == exposure_node:
            continue
        if name in after:
            return MAY_BE_CHANGED, name
        if name == adjustment.target_node:
            return AT_THE_TARGET, name
        if (is_valid_adjustment(graph, exposure_node, held)
                and not is_valid_adjustment(graph, exposure_node, [*held, name])):
            return OPENS_A_ROUTE, name
    return None


def why_no_estimate_within(graph: CausalGraph, adjustment: AdjustmentSet, column: str) -> str:
    """Why the exposure of `adjustment` can't be estimated within one level of `column`, in
    plain sentences, or "" where it can (`ruled_out_by`)."""
    ruled_out = ruled_out_by(graph, adjustment, column)
    if ruled_out is None:
        return ""
    rule, name = ruled_out
    exposure = column_text(graph, adjustment.exposure_column)
    drawn = f"the drawn graph, {graph.version}"
    could_mislead = (f"Comparing only Units with the same {column} could show a difference "
                     f"that {exposure} doesn't make, or hide one it does.")
    if rule == MAY_BE_CHANGED:
        where = ""
        if name == adjustment.target_node:
            where = f' {column} is at "{name}", the Target\'s own Node.'
        return (f"{exposure} comes before {column} in {drawn}, and may change it."
                f"{where} {could_mislead}")
    if rule == AT_THE_TARGET:
        return (f'{column} is at "{name}", the Target\'s own Node in {drawn}, so it may '
                f"move with the Target. {could_mislead}")
    behind_exposure, behind_target = _nodes_behind(graph, adjustment, name)
    return (f"In {drawn}, {exposure} is linked to {_quoted(behind_exposure)} and the Target "
            f"to {_quoted(behind_target)}, and each of these leads to {column}, so looking "
            f"within {column} ties the two together, {exposure} and the Target. "
            f"{could_mislead}")


def _nodes_behind(graph: CausalGraph, adjustment: AdjustmentSet,
                  name: str) -> tuple[list[str], list[str]]:
    """The Nodes leading to the Node `name` that are linked to the exposure alone, and those
    linked to the Target alone, whose routes holding `name` fixed joins: of each, the last
    before the two meet, in the graph's order."""
    exposure_node, target = adjustment.exposure_node, adjustment.target_node
    held = set(adjustment.nodes)
    cut = _without_edges_out_of(parents_of(graph), exposure_node)
    leading = _ancestors_of(cut, {name}) - held
    by_exposure = {each for each in leading
                   if not _is_separated(cut, {each}, {exposure_node}, held)}
    by_target = {each for each in leading if not _is_separated(cut, {each}, {target}, held)}
    meeting = (by_exposure & by_target) | {name}
    before_meeting: set[str] = set()
    for each in meeting:
        before_meeting |= cut[each]
    order = node_names_of(graph)
    return (_in_order(order, (by_exposure - meeting) & before_meeting),
            _in_order(order, (by_target - meeting) & before_meeting))


def columns_ruled_out(graph: CausalGraph, adjustment: AdjustmentSet,
                      columns: list[str]) -> dict[str, str]:
    """Each of `columns` the exposure of `adjustment` can't be estimated within the levels of,
    and why (`why_no_estimate_within`)."""
    ruled_out = {}
    for column in columns:
        why = why_no_estimate_within(graph, adjustment, column)
        if why:
            ruled_out[column] = why
    return ruled_out


def order_not_drawn_note(graph: CausalGraph, adjustment: AdjustmentSet, column: str) -> str:
    """The sentence after an estimate within one level of `column`, where the column is at the
    exposure's own Node and so the graph doesn't say which came first; "" where it is at
    another Node, is the exposure itself, or is marked as recorded before the exposure."""
    node = node_named(graph, adjustment.exposure_node)
    if (column not in columns_of(node) or column == adjustment.exposure_column
            or column in node.recorded_before_exposure):
        return ""
    exposure = column_text(graph, adjustment.exposure_column)
    return (f"{graph.version} doesn't say which of {exposure} and {column} came first, since "
            f'both are at "{node.name}": if {exposure} can change {column}, this estimate '
            "could mislead.")


def _nodes_holding(graph: CausalGraph, column: str, dataset: str | None = None) -> list[str]:
    """The names of the Nodes `column` is attached to, in the graph's order; with a `dataset`,
    only those that list it among that dataset's columns."""
    found = []
    for node in graph.nodes:
        listed = [attached.columns for attached in node.datasets
                  if dataset in (None, attached.dataset)]
        if column in itertools.chain.from_iterable(listed):
            found.append(node.name)
    return found


# --- The columns a Target may use ------------------------------------------------------------

def usable_columns_of(graphs: list[CausalGraph], *, target: GraphColumn,
                      offered: list[GraphColumn]) -> UsableColumns:
    """Which of the columns `offered` may predict `target`: those of its own Node in each of
    `graphs` and of the Nodes upstream of it. Where the graphs disagree, a column needs every
    graph that places the Target to allow it. A graph that doesn't place it limits nothing.

    - A column on several Nodes needs each of them to be allowed.
    - A column no Node lists takes its dataset's one Node. Where its dataset is on several, it
      is used, with a warning, if that is the Target's own dataset. Any other is left out.
    - A made column needs every column it was made from to be allowed, wherever it is listed.
    """
    left_out: dict[str, str] = {}
    warnings = []
    unplaced_by_graph: dict[str, dict[str, list[str]]] = {}
    nodes: dict[str, dict[str, list[str]]] = {}
    for graph in graphs:
        limit = _limit_of(graph, target)
        if limit is None:
            warnings.append(
                f"{graph.version} doesn't say which columns {target.name} may use: no Node "
                f"lists {target.name}, and its dataset, {target.dataset}, isn't on one Node "
                "alone. So that graph limits nothing. To have it choose the columns, list "
                f"{target.name} at the Node it measures.")
            continue
        placed = nodes.setdefault(graph.version, {})
        unplaced = unplaced_by_graph.setdefault(graph.version, {})
        for column in offered:
            if column.name in left_out:
                continue
            found = _place_of(limit, column)
            if found.why is not None:
                left_out[column.name] = found.why
                continue
            placed[column.name] = _in_order(node_names_of(graph), set(found.nodes))
            if found.unplaced:
                unplaced[column.name] = found.unplaced
    for version, unplaced in unplaced_by_graph.items():
        texts = [_unplaced_text(name, sources) for name, sources in unplaced.items()
                 if name not in left_out]
        if texts:
            warnings.append(_unplaced_warning(version, texts, target))
    for version, name in itertools.product(nodes, left_out):
        # A column one graph placed may be left out by a later one.
        nodes[version].pop(name, None)
    return UsableColumns(
        names=[column.name for column in offered if column.name not in left_out],
        warnings=warnings, nodes=nodes,
        left_out={column.name: left_out[column.name] for column in offered
                  if column.name in left_out})


@dataclass(frozen=True, kw_only=True)
class _TargetLimit:
    """What `graph` lets `target`, measured at `target_nodes`, use: the columns of the Nodes
    `allowed`. `downstream` are the Nodes the Target's lead to."""

    graph: CausalGraph
    target: GraphColumn
    target_nodes: list[str]
    allowed: set[str]
    downstream: set[str]


@dataclass(frozen=True, kw_only=True)
class _Place:
    """The `nodes` a column is read at, or `why` it may not be read; and those of the columns it
    holds that are read at the Target's Node though the graph places them at none
    (`unplaced`)."""

    nodes: list[str] = field(default_factory=list)
    unplaced: list[str] = field(default_factory=list)
    why: str | None = None


def _limit_of(graph: CausalGraph, target: GraphColumn) -> _TargetLimit | None:
    """What `graph` lets `target` use; None where it doesn't place it."""
    parents = parents_of(graph)
    nodes = _nodes_holding(graph, target.name, target.dataset)
    if not nodes:
        # A made Target is settled at the last of the Nodes its columns are measured at.
        made_at: set[str] = set()
        for source in _first_columns_of(target):
            made_at.update(_nodes_holding(graph, source.name, source.dataset))
        earlier = {name for name in made_at
                   if (_descendants_of(parents, {name}) - {name}) & made_at}
        nodes = _in_order(node_names_of(graph), made_at - earlier)
    if not nodes:
        nodes = _nodes_with(graph, target.dataset)
        if len(nodes) != 1:
            return None
    allowed = set.intersection(*(_ancestors_of(parents, {name}) for name in nodes))
    return _TargetLimit(graph=graph, target=target, target_nodes=nodes, allowed=allowed,
                        downstream=_descendants_of(parents, set(nodes)) - set(nodes))


def _place_of(limit: _TargetLimit, column: GraphColumn) -> _Place:
    """Where `column` is read by `limit`, or why it may not be."""
    graph, target = limit.graph, limit.target
    nodes: list[str] = []
    unplaced = []
    for source in _first_columns_of(column):
        opening = source.name
        if source != column:
            opening = f"{column.name} was made from {source.name}, which"
        found = _nodes_holding(graph, source.name, source.dataset)
        measures = "measures"
        if not found:
            found = _nodes_with(graph, source.dataset)
            if len(found) > 1 and source.dataset == target.dataset:
                nodes += limit.target_nodes
                unplaced.append(source.name)
                continue
            if len(found) != 1:
                where = f"on several Nodes, {_quoted(found)}, so nothing says which it measures"
                if not found:
                    where = "on no Node of it"
                return _Place(why=f"{opening} isn't listed at any Node of {graph.version}, and "
                                  f"its dataset, {source.dataset}, is {where}.")
            measures = f"is a column of {source.dataset}, which measures"
        barred = [name for name in found if name not in limit.allowed]
        if barred:
            return _Place(why=f"{opening} {measures} {_barred_text(limit, barred[0])}")
        nodes += found
    return _Place(nodes=nodes, unplaced=unplaced)


def _barred_text(limit: _TargetLimit, node: str) -> str:
    """Why the columns of `node` may not be read, for a sentence that ends with it."""
    version, target = limit.graph.version, limit.target.name
    own = f"{target}'s Node, {_quoted(limit.target_nodes)}"
    if len(limit.target_nodes) > 1:
        own = f"{target}'s Nodes, {_quoted(limit.target_nodes)}"
    if node in limit.downstream:
        return (f'the Node "{node}". {version} draws that Node downstream of {own}, so '
                f"{target} may change it, and it can give the answer away.")
    if node in limit.target_nodes:
        return (f'the Node "{node}". {version} doesn\'t draw that Node upstream of every one '
                f"of {own}.")
    return f'the Node "{node}". {version} draws no path of arrows from that Node to {own}.'


def _first_columns_of(column: GraphColumn) -> list[GraphColumn]:
    """The columns `column` was made from, through any made between them, each once; itself
    where it holds its own values."""
    if not column.made_from:
        return [column]
    firsts: list[GraphColumn] = []
    for source in column.made_from:
        firsts += _first_columns_of(source)
    return list(dict.fromkeys(firsts))


def _nodes_with(graph: CausalGraph, dataset: str) -> list[str]:
    """The Nodes `dataset` is attached to, in the graph's order."""
    found = []
    for node in graph.nodes:
        if any(attached.dataset == dataset for attached in node.datasets):
            found.append(node.name)
    return found


def _unplaced_warning(version: str, texts: list[str], target: GraphColumn) -> str:
    """The warning that the columns `texts` say, of `target`'s own dataset, are used though the
    graph `version` places them at no Node."""
    return (f"No Node of {version} lists {joined_as_list(texts)}. The dataset, "
            f"{target.dataset}, is on several Nodes, so the graph doesn't say where in the "
            f"process {_agreeing_word(texts, 'it is', 'they are')} measured. The run uses "
            f"{_agreeing_word(texts, 'it', 'them')} to predict {target.name}, which is "
            f"in that dataset too. Check that {_agreeing_word(texts, 'it is', 'each is')} "
            f"known before {target.name}, and list {_agreeing_word(texts, 'it', 'each')} at "
            "its Node.")


def _unplaced_text(name: str, sources: list[str]) -> str:
    """The column `name` with the unlisted columns it was made from, `sources`."""
    if sources == [name]:
        return name
    return f"{joined_as_list(sources)}, which {name} was made from"


# --- Whether an effect depends on another column --------------------------------------------

def comes_before(graph: CausalGraph, first_node: str, second_node: str) -> bool:
    """Whether the graph draws a path of arrows from the Node `first_node` to another Node,
    `second_node`, so that the first comes before the second and may change it."""
    return (first_node != second_node
            and second_node in _descendants_of(parents_of(graph), {first_node}))


def reaches_target_without(graph: CausalGraph, node: str, skipped: str) -> bool:
    """Whether the graph draws a path from the Node `node` to the Target's Node that doesn't
    pass through the Node `skipped`."""
    parents = {child: its_parents - {skipped}
               for child, its_parents in parents_of(graph).items()}
    return graph.nodes[-1].name in _descendants_of(parents, {node})


def adjustment_set_with(graph: CausalGraph, exposure_node: str, exposure_column: str,
                        modifier_node: str, modifier: str) -> AdjustmentSet:
    """What a model holds fixed to test whether the effect of `exposure_column` depends on
    `modifier`, a column of the Node `modifier_node` that the exposure can't have changed.

    That is the exposure's adjustment set and the modifier. Where holding the modifier too opens
    a route to the Target, it is instead every measured Node that leads to the exposure, the
    Target or the modifier and that the exposure doesn't change. Where that leaves one open too,
    no measured Nodes close every route, and `why_not_estimable` says so."""
    usual = adjustment_set(graph, exposure_node, exposure_column)
    if usual.why_not_estimable is not None or modifier in usual.columns:
        return usual
    order = node_names_of(graph)
    nodes = {*usual.nodes, modifier_node}
    if is_valid_adjustment(graph, exposure_node, _in_order(order, nodes)):
        return replace(usual, nodes=_in_order(order, nodes), columns=[*usual.columns, modifier])
    parents = parents_of(graph)
    target = graph.nodes[-1].name
    measured = {node.name for node in graph.nodes if node.can_be_measured}
    leading = _ancestors_of(_without_edges_out_of(parents, exposure_node),
                            {exposure_node, target, modifier_node})
    wider = (leading & measured) - _descendants_of(parents, {exposure_node}) - {target}
    if not _is_backdoor_set(parents, exposure_node, target, wider):
        return replace(usual, nodes=[], columns=[],
                       why_not_estimable=why_no_estimate_within(graph, usual, modifier))
    own = [column for column in node_named(graph, exposure_node).recorded_before_exposure
           if column != exposure_column]
    return replace(usual, nodes=_in_order(order, wider),
                   columns=_columns_of_nodes(graph, wider) + own)


# --- The independences a graph implies -----------------------------------------------------

def implied_independences(graph: CausalGraph) -> list[ImpliedIndependence]:
    """The independences the graph implies, for the graph check to test: one for each pair of
    Nodes with no edge between them, in the graph's order, given both Nodes' parents (Shipley
    2000's basis set). One that needs a Node that can't be measured says it can't be tested."""
    check_causal_graph(graph)
    parents = parents_of(graph)
    order = node_names_of(graph)
    unmeasured = [node.name for node in graph.nodes if not node.can_be_measured]
    found = []
    for index, first in enumerate(order):
        for second in order[index + 1:]:
            if first in parents[second] or second in parents[first]:
                continue
            given = _in_order(order, parents[first] | parents[second])
            needed = [name for name in [first, second, *given] if name in unmeasured]
            why_not_testable = None
            if needed:
                why_not_testable = (f"{_quoted(needed)} can't be measured, so the graph's "
                                    f'claim that "{first}" and "{second}" are unrelated, once '
                                    "the Nodes drawn into them are known, can't be "
                                    "tested against the data.")
            found.append(ImpliedIndependence(first_node=first, second_node=second,
                                             given_nodes=given,
                                             why_not_testable=why_not_testable))
    return found


# --- A Calendar Node -----------------------------------------------------------------------

def calendar_node_proposals(graph: CausalGraph) -> list[Proposal]:
    """A Proposal to draw a Calendar Node, causing each measured Node with no Unit key and
    the Target's Node, in the graph's next version, where the graph has such a Node and no
    Node named Calendar; none otherwise. The Target's Node is always among its effects, since
    trend, time of year and weekday move the Target as well as the keyless Node, which is what
    makes them a shared cause. The graph itself is never changed."""
    check_causal_graph(graph)
    names = node_names_of(graph)
    if CALENDAR.casefold() in [name.casefold() for name in names]:
        return []
    keyless = [node.name for node in graph.nodes if _is_keyless(node)]
    if not keyless:
        return []
    target = names[-1]
    effects = [name for name in keyless if name != target] + [target]
    edges = [{"cause": CALENDAR, "effect": name} for name in effects]
    evidence = (f"{_quoted(keyless)} {_agreeing_word(keyless, 'has', 'have')} no Unit key, so "
                f"each Unit takes {_agreeing_word(keyless, 'its', 'their')} value for the day "
                "the Unit went through. Trend, time of year and weekday can move that value "
                "and the Target together; without a Calendar Node, the effects run could count "
                f"that shared movement as {_quoted(keyless)} "
                "affecting the Target. Draw a Calendar "
                f"Node with edges to {_quoted(effects)} in the graph's next version to "
                "separate the two.")
    return [Proposal(id=f"calendar_node:{graph.version}", step="graph_checks", columns=[],
                     change={"node": CALENDAR, "measures": list(CALENDAR_MEASURES),
                             "edges": edges},
                     evidence=evidence)]


def _is_keyless(node: Node) -> bool:
    """Whether a measured Node's datasets all lack a Unit key. One dataset with the Unit key is
    enough to measure the Unit at the Node, so such a Node is never keyless."""
    return node.can_be_measured and all(dataset.unit_key is None for dataset in node.datasets)


def _agreeing_word(names: list[str], one: str, more: str) -> str:
    """The word `one` agreeing with one name, or `more` with more, such as "is" or "are"."""
    if len(names) == 1:
        return one
    return more
