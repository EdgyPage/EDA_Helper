"""The Dashboard's Causal graph panel and its Run plan panel (build ticket 39), on the page
`eda_helper/dashboard.py` builds.

The page draws a Causal graph, refuses a loop as it is drawn, and saves the graph as the
Study's next `causal-graph-<n>.json`, by `graph.py`'s rules. The Run plan panel reads a CSV
snippet's header and up to 20 rows, writes only column names and their roles into the Run
file, and draws the plan's shape as `run_plan.py` would from the Run file alone.

The tests read the page `dashboard.py` builds. What its script does was run in Node.js 22
on the same page, from a harness in a scratchpad, on the cases this file builds; the values
Node.js printed are held here as fixed values (the PAGE_ names), as `test_dashboard.py` holds
them (the user's answer: no `ALLOWED` entry for running Node.js in a test). A test beside
each holds it to graph.py's or run_plan.py's own answer; when the script changes, run the
harness again."""

from __future__ import annotations

import csv
import dataclasses
import io
import json
import re
from collections.abc import Callable
from pathlib import Path

import pytest

import offline_policy
from eda_helper import charts_findings, clean_dataset, column_types, dashboard, graph, page
from eda_helper import run_file, run_plan, steps_effects
from eda_helper import wording
from eda_helper.records import StepInputs
from eda_helper.refusals import Refused

BUILT = dashboard.dashboard_page()
DATA_SCRIPT = re.compile(r'<script type="application/json" id="dashboard-data">(.*?)</script>',
                         re.DOTALL)
CODE_SCRIPT = re.compile(r"<script>\n(.*?)\n</script>", re.DOTALL)


def page_data() -> dict[str, object]:
    """The data the built page embeds for its script."""
    return json.loads(DATA_SCRIPT.search(BUILT).group(1))


def page_script() -> str:
    """The built page's own script."""
    return CODE_SCRIPT.search(BUILT).group(1)


# --- The page --------------------------------------------------------------------------------

def test_the_page_draws_the_graph_with_the_page_module_s_graph_css() -> None:
    assert page.CAUSAL_GRAPH_CSS in BUILT
    for element in ('id="graph-drawing"', 'id="graph-picker"', 'id="snippet-picker"',
                    'id="snippet-text"', 'id="dataset-picker"', 'id="plan-panel"'):
        assert element in BUILT


def test_the_script_names_no_address_for_its_drawing() -> None:
    """An SVG element is made in the namespace of the drawing the page already holds, so the
    script writes no address, which the offline policy would refuse."""
    assert "createElementNS(" in page_script()
    assert offline_policy.URL.search(page_script()) is None


def test_the_page_lays_nodes_out_as_the_report_draws_them() -> None:
    """Build 24's note: the Report's graph and the page's place each Node's box alike."""
    for page_name, report_size in [("NODE_WIDTH", charts_findings.NODE_WIDTH),
                                   ("NODE_GAP", charts_findings.NODE_GAP),
                                   ("DRAWING_MARGIN", charts_findings.NODE_MARGIN),
                                   ("LONGEST_LABEL", charts_findings.LONGEST_NODE_NAME)]:
        assert f"const {page_name} = {report_size};" in page_script()


def test_the_edge_being_dragged_lets_the_pointer_through_to_the_node_under_it() -> None:
    """The dragged edge ends at the pointer, so without this the button is let go on the
    edge itself, not on the Node, and no edge is drawn: found driving the page."""
    assert re.search(r"\.edge\.drag\{[^}]*pointer-events:none", dashboard.DASHBOARD_CSS)


# --- One source: graph.py's and run_plan.py's rules, embedded ------------------------------

def test_the_page_writes_a_graph_s_keys_in_graph_py_s_order() -> None:
    data = page_data()["rules"]["graph"]
    assert data["keys"] == {"graph": list(graph.GRAPH_KEYS), "node": list(graph.NODE_KEYS),
                            "dataset": list(graph.DATASET_KEYS),
                            "edge": list(graph.EDGE_KEYS)}
    assert data["version_pattern"] == graph.VERSION_PATTERN.pattern
    assert data["sentences"]["again"] == graph.AGAIN
    assert page_data()["graph"] == {"search_step": steps_effects.graph_search.__name__,
                                    "searched_notes": steps_effects.SEARCHED_GRAPH_NOTES,
                                    "duration_dates": steps_effects.DURATION_DATES,
                                    "duration_unread": steps_effects.DURATION_UNREAD}


def test_the_page_offers_the_columns_made_from_a_node_s_events_by_the_toolbox_s_names(
) -> None:
    assert page_data()["rules"]["graph"]["event_columns"] == {
        "count": "{node}: count", "happened": "{node}: happened",
        "duration": "{node}: duration in hours"}
    assert "GRAPH_RULES.event_columns" in page_script()


def test_the_page_reads_a_clean_dataset_s_columns_as_the_toolbox_writes_them() -> None:
    data = page_data()["clean_dataset"]
    assert data == {"name_pattern": clean_dataset.CLEAN_NAME.pattern,
                    "kind": clean_dataset.CLEAN_KIND, "part_column": clean_dataset.PART_COLUMN}


def test_the_page_plans_with_run_plan_py_s_sections_and_captions() -> None:
    data = page_data()["run_plan"]
    shape = run_plan.run_plan_result(
        StepInputs(run_file=dashboard.SHAPE_RUN_FILE), "explore").artifacts[0]
    shape_rules = page_data()["rules"]["run_plan"]
    assert shape_rules["workflows"] == list(run_plan.WORKFLOWS)
    assert shape_rules["makes"] == run_plan.MAKES
    assert shape_rules["counts"] == list(run_plan.COUNTS)
    assert data["proposal_id"] == run_file.RUN_PLAN_ID
    assert data["table_id"] == run_plan.PLAN_ARTIFACT_ID
    assert data["table_columns"] == list(shape.data.columns)
    assert data["shape_caption"] == shape.caption
    assert set(data["counted_captions"]) == set(run_plan.WORKFLOWS)
    assert data["snippet_rows"] == 20
    assert data["snippet_bytes"] == dashboard.SNIPPET_BYTES == 1_048_576


# Column names `column_types.is_identifier` reads as an identifier by name, and not.
NAMES = ["id", "ID", "order_id", "Order ID", "orderId", "OrderID", "site.id", "store-id",
         "paid", "valid", "idle", "identity", "site", "aid", "Id", "squid", "order id",
         "orderid", "rapid_ID", "_id", "x_Id", "XID", "dId", "ordersID"]


@pytest.mark.parametrize("name", NAMES)
def test_the_page_marks_an_identifier_by_name_as_column_types_does(name: str) -> None:
    patterns = page_data()["run_plan"]["identifier_name_patterns"]
    flags = {"": 0, "i": re.IGNORECASE}
    by_page = any(re.search(pattern, name, flags[flag]) for pattern, flag in patterns)
    assert by_page == column_types.is_identifier(name, 0.0, 0)


# --- The Causal graph: what the page saves ---------------------------------------------------

def drawn_graph() -> dict[str, object]:
    """What the harness drew on the page: four Nodes added left to right, an unmeasured one
    first; datasets attached from two Clean datasets' column lists; four edges dragged."""
    return {
        "nodes": [
            {"name": "Market conditions", "can_be_measured": False, "datasets": [],
             "exposures": [], "recorded_before_exposure": [], "notes": "Not in the data."},
            {"name": "Staffing", "can_be_measured": True,
             "datasets": [{"dataset": "clean-staffing-2", "columns": ["staff_on_shift"],
                           "unit_key": None}],
             "exposures": ["staff_on_shift"], "recorded_before_exposure": [], "notes": ""},
            {"name": "Order", "can_be_measured": True,
             "datasets": [{"dataset": "clean-orders-3", "columns": ["order_value", "channel"],
                           "unit_key": "order_id"}],
             "exposures": ["channel"], "recorded_before_exposure": ["order_value"],
             "notes": ""},
            {"name": "Delivery", "can_be_measured": True,
             "datasets": [{"dataset": "clean-orders-3", "columns": ["delivery_days"],
                           "unit_key": "order_id"}],
             "exposures": [], "recorded_before_exposure": [], "notes": ""},
        ],
        "edges": [{"cause": "Market conditions", "effect": "Staffing"},
                  {"cause": "Market conditions", "effect": "Delivery"},
                  {"cause": "Staffing", "effect": "Delivery"},
                  {"cause": "Order", "effect": "Delivery"}],
        "notes": "First drawing — before the Q3 change.",
    }


# The name and text of the file the page saved for `drawn_graph` in Node.js 22, after it opened
# causal-graph-1 to causal-graph-3: its `graphFileName` and `graphText`.
PAGE_GRAPH_FILE_NAME = 'causal-graph-4.json'
PAGE_GRAPH_TEXT = (
    '{\n'
    '  "nodes": [\n'
    '    {\n'
    '      "name": "Market conditions",\n'
    '      "can_be_measured": false,\n'
    '      "datasets": [],\n'
    '      "exposures": [],\n'
    '      "recorded_before_exposure": [],\n'
    '      "notes": "Not in the data."\n'
    '    },\n'
    '    {\n'
    '      "name": "Staffing",\n'
    '      "can_be_measured": true,\n'
    '      "datasets": [\n'
    '        {\n'
    '          "dataset": "clean-staffing-2",\n'
    '          "columns": [\n'
    '            "staff_on_shift"\n'
    '          ],\n'
    '          "unit_key": null\n'
    '        }\n'
    '      ],\n'
    '      "exposures": [\n'
    '        "staff_on_shift"\n'
    '      ],\n'
    '      "recorded_before_exposure": [],\n'
    '      "notes": ""\n'
    '    },\n'
    '    {\n'
    '      "name": "Order",\n'
    '      "can_be_measured": true,\n'
    '      "datasets": [\n'
    '        {\n'
    '          "dataset": "clean-orders-3",\n'
    '          "columns": [\n'
    '            "order_value",\n'
    '            "channel"\n'
    '          ],\n'
    '          "unit_key": "order_id"\n'
    '        }\n'
    '      ],\n'
    '      "exposures": [\n'
    '        "channel"\n'
    '      ],\n'
    '      "recorded_before_exposure": [\n'
    '        "order_value"\n'
    '      ],\n'
    '      "notes": ""\n'
    '    },\n'
    '    {\n'
    '      "name": "Delivery",\n'
    '      "can_be_measured": true,\n'
    '      "datasets": [\n'
    '        {\n'
    '          "dataset": "clean-orders-3",\n'
    '          "columns": [\n'
    '            "delivery_days"\n'
    '          ],\n'
    '          "unit_key": "order_id"\n'
    '        }\n'
    '      ],\n'
    '      "exposures": [],\n'
    '      "recorded_before_exposure": [],\n'
    '      "notes": ""\n'
    '    }\n'
    '  ],\n'
    '  "edges": [\n'
    '    {\n'
    '      "cause": "Market conditions",\n'
    '      "effect": "Staffing"\n'
    '    },\n'
    '    {\n'
    '      "cause": "Market conditions",\n'
    '      "effect": "Delivery"\n'
    '    },\n'
    '    {\n'
    '      "cause": "Staffing",\n'
    '      "effect": "Delivery"\n'
    '    },\n'
    '    {\n'
    '      "cause": "Order",\n'
    '      "effect": "Delivery"\n'
    '    }\n'
    '  ],\n'
    '  "notes": "First drawing — before the Q3 change."\n'
    '}\n'
)


def test_the_page_saves_the_study_s_next_version() -> None:
    """After opening causal-graph-1 to causal-graph-3, the page saves the next, a name
    graph.py reads as a version."""
    version = PAGE_GRAPH_FILE_NAME.removesuffix(".json")
    assert graph.VERSION_PATTERN.fullmatch(version)
    assert version == "causal-graph-4"


def test_a_graph_the_page_saves_reads_back_through_graph_py(tmp_path: Path) -> None:
    (tmp_path / "causal-graph-4.json").write_text(PAGE_GRAPH_TEXT, encoding="utf-8")
    read = graph.read_causal_graph(tmp_path, "causal-graph-4")
    assert graph.causal_graph_text(read) == PAGE_GRAPH_TEXT
    assert json.loads(PAGE_GRAPH_TEXT) == drawn_graph()
    assert graph.node_names_of(read) == ["Market conditions", "Staffing", "Order", "Delivery"]
    assert read.nodes[2].datasets[0].unit_key == "order_id"
    assert read.nodes[1].datasets[0].unit_key is None


def test_graph_py_writes_the_same_file_the_page_saves(tmp_path: Path) -> None:
    (tmp_path / "causal-graph-4.json").write_text(PAGE_GRAPH_TEXT, encoding="utf-8")
    read = graph.read_causal_graph(tmp_path, "causal-graph-4")
    read = dataclasses.replace(read, version="causal-graph-5")
    graph.write_causal_graph(read, tmp_path)
    assert (tmp_path / "causal-graph-5.json").read_text(encoding="utf-8") == PAGE_GRAPH_TEXT


# --- The Causal graph: a loop refused as it is drawn ----------------------------------------

def four_measured_nodes() -> list[dict[str, object]]:
    """Nodes A to D, each measured by one column, as the harness drew them."""
    return [{"name": name, "can_be_measured": True,
             "datasets": [{"dataset": "clean-orders-3", "columns": [name.lower()],
                           "unit_key": None}],
             "exposures": [], "recorded_before_exposure": [], "notes": ""}
            for name in ("A", "B", "C", "D")]


# The edges the harness dragged, one after another, in a graph of `four_measured_nodes`
# saved as causal-graph-2; an edge the page refused isn't kept.
EDGES_DRAWN = [("A", "B"), ("B", "C"), ("C", "A"), ("A", "B"), ("D", "A"), ("C", "D"),
               ("B", "B"), ("A", "C"), ("C", "B"), ("B", "D")]
# What the page said as each was drawn, in Node.js 22: None where it drew the edge.
PAGE_EDGE_REFUSALS = [
    None,
    None,
    ("causal-graph-2 has a loop: A → B → C → A. A Causal graph's edges follow time, so one "
     "Node can't lead back to itself, even through others. Remove one of these edges."),
    'causal-graph-2 draws the edge from "A" to "B" twice. Each edge is drawn once: remove one.',
    ('causal-graph-2 has an edge from "D", its last Node, to "A". The last Node holds the '
     "Target, and nothing drawn comes after it: remove the edge, or move the Target's Node "
     'to the end.'),
    None,
    ("causal-graph-2 has a loop: B → B. A Causal graph's edges follow time, so one Node "
     "can't lead back to itself, even through others. Remove one of these edges."),
    None,
    ("causal-graph-2 has a loop: B → C → B. A Causal graph's edges follow time, so one Node "
     "can't lead back to itself, even through others. Remove one of these edges."),
    None,
]


def _node(values: dict[str, object]) -> graph.Node:
    """The Node a file's values hold."""
    datasets = [graph.AttachedDataset(**dataset) for dataset in values["datasets"]]
    return graph.Node(**{**values, "datasets": datasets})


def test_a_loop_is_refused_as_it_is_drawn_exactly_where_graph_py_refuses() -> None:
    edges: list[tuple[str, str]] = []
    said = []
    for edge in EDGES_DRAWN:
        drawn = graph.CausalGraph(version="causal-graph-2", edges=[*edges, edge],
                                  nodes=[_node(values) for values in four_measured_nodes()])
        try:
            graph.check_causal_graph(drawn)
        except Refused as refused:
            said.append(str(refused))
            continue
        said.append(None)
        edges.append(edge)
    assert said == PAGE_EDGE_REFUSALS
    assert sum(sentence is not None for sentence in said) >= 5


def test_the_page_refuses_a_loop_in_graph_py_s_words() -> None:
    assert any("has a loop: A → B → C → A" in sentence
               for sentence in PAGE_EDGE_REFUSALS if sentence is not None)


# --- The Causal graph: what opening a file refuses -------------------------------------------

def changed_graph(change: Callable[[dict[str, object]], None]) -> str:
    """The text of `drawn_graph`'s file, with `change` made to its values."""
    values = drawn_graph()
    change(values)
    return json.dumps(values, indent=2)


def node_set(index: int, key: str, value: object) -> Callable[[dict[str, object]], None]:
    """A change setting the Node at `index`'s `key` to `value`."""
    def change(values: dict[str, object]) -> None:
        values["nodes"][index][key] = value
    return change


def graph_set(key: str, value: object) -> Callable[[dict[str, object]], None]:
    """A change setting the graph's `key` to `value`."""
    def change(values: dict[str, object]) -> None:
        values[key] = value
    return change


def without_notes(values: dict[str, object]) -> None:
    """A change taking the graph's notes out."""
    del values["notes"]


def events_named(index: int, columns: list[str], unit_key: str | None
                 ) -> Callable[[dict[str, object]], None]:
    """A change by which the Node at `index` attaches one dataset with `unit_key`, naming
    `columns`, made from its events."""
    def change(values: dict[str, object]) -> None:
        values["nodes"][index] |= {
            "exposures": [], "recorded_before_exposure": [],
            "datasets": [{"dataset": "clean-events-1", "columns": columns,
                          "unit_key": unit_key}]}
    return change


def graph_file_cases() -> list[tuple[str, str]]:
    """Files the harness opened, each a file name and its text: one of each shape and rule
    `graph.read_causal_graph` refuses, then one it reads."""
    order_to_delivery = {"cause": "Order", "effect": "Delivery"}
    return [
        ("causal-graph-2 (1).json", changed_graph(graph_set("notes", ""))),
        ("causal-graph-2.json", "{not json"),
        ("causal-graph-2.json", json.dumps([1, 2])),
        ("causal-graph-2.json", changed_graph(without_notes)),
        ("causal-graph-2.json", changed_graph(graph_set("nodes", {}))),
        ("causal-graph-2.json", changed_graph(node_set(0, "can_be_measured", "no"))),
        ("causal-graph-2.json", changed_graph(node_set(1, "datasets", [{"dataset": "x"}]))),
        ("causal-graph-2.json", changed_graph(node_set(1, "datasets", [
            {"dataset": "clean-staffing-2", "columns": ["staff"], "unit_key": 7}]))),
        ("causal-graph-2.json", changed_graph(node_set(1, "datasets", [
            {"dataset": "clean-staffing-2", "columns": [3], "unit_key": None}]))),
        ("causal-graph-2.json", changed_graph(node_set(2, "name", None))),
        ("causal-graph-2.json", changed_graph(node_set(2, "exposures", "channel"))),
        ("causal-graph-2.json", changed_graph(node_set(2, "notes", ["a"]))),
        ("causal-graph-2.json", changed_graph(graph_set("edges", [{"cause": "Order"}]))),
        ("causal-graph-2.json", changed_graph(graph_set("edges", [
            {"cause": "Order", "effect": 4}]))),
        ("causal-graph-2.json", changed_graph(graph_set("notes", None))),
        ("causal-graph-2.json", changed_graph(graph_set("nodes", []))),
        ("causal-graph-2.json", changed_graph(node_set(3, "name", "Staffing"))),
        ("causal-graph-2.json", changed_graph(graph_set("edges", [
            {"cause": "Order", "effect": "Pricing"}]))),
        ("causal-graph-2.json", changed_graph(graph_set("edges", [
            {"cause": "Delivery", "effect": "Order"}]))),
        ("causal-graph-2.json", changed_graph(graph_set("edges", [order_to_delivery,
                                                                  order_to_delivery]))),
        ("causal-graph-2.json", changed_graph(node_set(3, "can_be_measured", False))),
        ("causal-graph-2.json", changed_graph(node_set(0, "datasets", [
            {"dataset": "clean-market-1", "columns": ["index"], "unit_key": None}]))),
        ("causal-graph-2.json", changed_graph(node_set(1, "datasets", []))),
        ("causal-graph-2.json", changed_graph(node_set(2, "exposures", ["price"]))),
        ("causal-graph-2.json", changed_graph(node_set(2, "recorded_before_exposure",
                                                       ["price"]))),
        ("causal-graph-2.json", changed_graph(graph_set("edges", [
            {"cause": "Staffing", "effect": "Order"},
            {"cause": "Order", "effect": "Staffing"}]))),
        ("causal-graph-2.json", changed_graph(events_named(3, ["Delivery: count"], "order"))),
        ("causal-graph-2.json", changed_graph(events_named(1, ["Staffing: happened"], None))),
        ("causal-graph-2.json", changed_graph(events_named(
            2, ["Order: count", "Order: happened"], "order"))),
        ("causal-graph-2.json", changed_graph(graph_set("notes", ""))),
    ]


# What the page said on opening each of `graph_file_cases`, in Node.js 22: None where it opened
# the file.
PAGE_FILE_REFUSALS = [
    ('"causal-graph-2 (1)" isn\'t a Causal graph\'s version name. A version is named '
     'causal-graph-<n>, such as causal-graph-2, and saved as causal-graph-2.json.'),
    ("causal-graph-2.json isn't valid JSON, so it can't be read. Save the graph again from "
     'the Dashboard, as the next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: The file must be an object "
     'holding exactly nodes, edges, notes. Save the graph again from the Dashboard, as the '
     'next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: The file must be an object "
     'holding exactly nodes, edges, notes. Save the graph again from the Dashboard, as the '
     'next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: nodes must be a list. Save the "
     'graph again from the Dashboard, as the next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: a Node's can_be_measured must be "
     'true or false. Save the graph again from the Dashboard, as the next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: Each attached dataset must be an "
     'object holding exactly dataset, columns, unit_key. Save the graph again from the '
     'Dashboard, as the next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: A dataset's unit_key must be "
     'text. Save the graph again from the Dashboard, as the next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: each of A dataset's columns must "
     'be text. Save the graph again from the Dashboard, as the next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: A Node's name must be text. Save "
     'the graph again from the Dashboard, as the next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: A Node's exposures must be a "
     'list. Save the graph again from the Dashboard, as the next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: A Node's notes must be text. "
     'Save the graph again from the Dashboard, as the next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: Each edge must be an object "
     'holding exactly cause, effect. Save the graph again from the Dashboard, as the next '
     'version.'),
    ("causal-graph-2.json can't be read as a Causal graph: An edge's effect must be text. "
     'Save the graph again from the Dashboard, as the next version.'),
    ("causal-graph-2.json can't be read as a Causal graph: notes must be text. Save the "
     'graph again from the Dashboard, as the next version.'),
    ('causal-graph-2 has no Node. A Causal graph needs at least one, the last holding the '
     'Target.'),
    ('causal-graph-2 draws the Node "Staffing" twice. Each Node is drawn once; rename one, '
     'or join them into one Node.'),
    ('causal-graph-2 has an edge from "Order" to "Pricing", but no Node named "Pricing". '
     'Draw the Node, or remove the edge.'),
    ('causal-graph-2 has an edge from "Delivery", its last Node, to "Order". The last Node '
     'holds the Target, and nothing drawn comes after it: remove the edge, or move the '
     "Target's Node to the end."),
    ('causal-graph-2 draws the edge from "Order" to "Delivery" twice. Each edge is drawn '
     'once: remove one.'),
    ('"Delivery", the last Node of causal-graph-2, holds the Target, so it must be '
     'measured: attach the Clean dataset that holds the Target to it.'),
    ('In causal-graph-2, "Market conditions" is marked as a Node that can\'t be measured, '
     'but has datasets attached. Remove them, or mark it as measured.'),
    ('In causal-graph-2, "Staffing" has no columns attached. Attach the columns of a Clean '
     "dataset that measure it, or mark it as a Node that can't be measured."),
    ('In causal-graph-2, "Order" names "price" as a column whose influence on the Target to '
     "estimate, but it isn't one of the Node's columns. Attach the dataset that holds it, "
     'or remove the name.'),
    ('In causal-graph-2, "Order" names "price" as recorded before those columns, but it '
     "isn't one of the Node's columns. Attach the dataset that holds it, or remove the name."),
    ("causal-graph-2 has a loop: Staffing → Order → Staffing. A Causal graph's edges follow "
     "time, so one Node can't lead back to itself, even through others. Remove one of these "
     'edges.'),
    ('In causal-graph-2, "Delivery", the last Node, names "Delivery: count". The last Node '
     'holds the Target, so no column is made from its events. Untick or remove that name.'),
    ('In causal-graph-2, "Staffing" names "Staffing: happened", which is made from each '
     "Unit's events there, but clean-events-1 has no Unit key. Choose its Unit key, or untick "
     'or remove that name.'),
    ('In causal-graph-2, "Order" names both "Order: count" and "Order: happened". They tell '
     'one thing two ways, how many times a Unit was there and whether it was there at all, so '
     'neither can be estimated apart from the other. Keep one and remove the other.'),
    None,
]


def test_the_page_refuses_a_file_exactly_where_graph_py_refuses(tmp_path: Path) -> None:
    said = []
    for file_name, text in graph_file_cases():
        version = file_name.removesuffix(".json")
        (tmp_path / file_name).write_text(text, encoding="utf-8")
        try:
            graph.read_causal_graph(tmp_path, version)
        except Refused as refused:
            said.append(str(refused))
            continue
        said.append(None)
    assert said == PAGE_FILE_REFUSALS
    assert said[-1] is None
    assert None not in said[:-1]


# Why the page says an effects run would refuse a graph whose Picking Node names its duration,
# by the date columns ticked, once clean-picks-1's columns.json is read: pick_start, pick_end
# and packed_at are its dates and order_id its Unit key. None where the page finds nothing to
# fix. Such a graph still opens, as graph.py reads it, since its file holds no column's type.
PAGE_DURATION_REFUSALS = {
    (): ('"Picking" names "Picking: duration in hours", the hours from the first start to the '
         'last end, so it needs exactly two date columns attached, the start and the end (it '
         'has none). Attach those two dates and no other, or untick or remove that name, then '
         'save the graph as its next version.'),
    ("pick_start",): (
        '"Picking" names "Picking: duration in hours", the hours from the first start to the '
        'last end, so it needs exactly two date columns attached, the start and the end (it '
        'has pick_start). Attach those two dates and no other, or untick or remove that name, '
        'then save the graph as its next version.'),
    ("pick_start", "pick_end"): None,
    ("pick_start", "pick_end", "packed_at"): (
        '"Picking" names "Picking: duration in hours", the hours from the first start to the '
        'last end, so it needs exactly two date columns attached, the start and the end (it '
        'has pick_start, pick_end, packed_at). Attach those two dates and no other, or untick '
        'or remove that name, then save the graph as its next version.'),
}


def test_the_page_asks_a_duration_for_the_two_dates_an_effects_run_does() -> None:
    """74's beginner reader, stop 3. `test_steps_effects.py` holds the embedded sentence to
    the refusal an effects run gives."""
    said = page_data()["graph"]["duration_dates"]
    script = page_script()
    check = script[script.index("function durationRefusal("):]
    check = check[:check.index("\n}\n")]
    assert "dates.length !== 2" in check and "'duration_dates'" in check
    refresh = script[script.index("function refreshGraph("):]
    refresh = refresh[:refresh.index("\n}\n")]
    assert "durationRefusal(drawing.graph)" in refresh, "the page asks as the graph is drawn"
    for dates, refusal in PAGE_DURATION_REFUSALS.items():
        expected = None
        if len(dates) != 2:
            expected = said.format(name="Picking", duration="Picking: duration in hours",
                                   held=", ".join(dates) or "none")
        assert refusal == expected, dates


def test_the_page_says_events_count_up_to_the_outcome_only_where_its_time_is_named() -> None:
    # 74's beginner reader, stop 9.
    script = re.sub(r"'\s*\+\s*'", "", page_script())
    start = script.index("An effects run can also read each Unit")
    assert "outcome time" in script[start:start + 1_200]


# --- The Run plan: its shape, from the Run file alone ---------------------------------------

def planned_run_file(targets: dict[str, list[str]], grouping: list[str],
                     periods: list[str], kinds: dict[str, str]) -> dict[str, object]:
    """A Run file naming `targets` with their Predictors, Grouping and Period columns, and the
    columns' tagged kinds, with no Clean dataset named."""
    planned = run_file.starting_run_file("explore")
    planned["objective"]["targets"] = [{"target": target, "predictors": predictors,
                                        "notes": ""} for target, predictors in targets.items()]
    planned["columns"]["grouping_columns"] = grouping
    planned["columns"]["period_columns"] = periods
    planned["columns"]["kinds"] = [{"column": column, "kind": kind}
                                   for column, kind in kinds.items()]
    return planned


def plan_cases() -> list[tuple[str, dict[str, object]]]:
    """The Workflows and Run files the harness drew the plan's shape of."""
    with_periods = planned_run_file({"revenue": ["staff", "site"]}, ["site", "period"],
                                    ["period", "order_date"], {"order_date": "date"})
    with_periods["inputs"]["derived_sets"] = ["periods-weekly-1"]
    return [
        ("explore", planned_run_file({"revenue": ["staff", "site"]}, ["site"], ["order_date"],
                                     {"order_date": "date", "site": "category"})),
        ("effects", planned_run_file({"revenue": ["staff"], "late": ["staff"]},
                                     ["site", "region"], ["week"], {})),
        ("periods", planned_run_file({"revenue": ["staff"]}, [], ["order_date"], {})),
        ("explore", planned_run_file(
            {"revenue": ["staff"]}, ["revenue", "staff", "site_id", "OrderID", "paid"],
            ["site", "when", "order_date"],
            {"staff": "number", "site": "category", "when": "number", "order_date": "date"})),
        ("explore", planned_run_file({}, ["site"], [], {})),
        ("explore", with_periods),
    ]


# What the page's `shapeOnlyPlan` drew for each of `plan_cases` in Node.js 22: each section's
# name and what it makes, then the plan's refusals and warnings. Explore offers a section
# for a named Period set's column, with dates and duplicate roles left out.
PAGE_PLANS = [
    {
        'sections':
            [
                [
                    'revenue',
                    ("each column's distribution; each Predictor tested against the Target; "
                     'how much the Predictors overlap, and which to prune; the models, '
                     'ranked on the Validation part; the Segments the models predict worse, '
                     'and Leads; the best models scored once on the Confirmation part'),
                ],
                [
                    'revenue by site',
                    ('models ranked in each group; the gaps between groups, drawn as dots '
                     'with intervals; Leads'),
                ],
            ],
        'refuse': [],
        'warn': [],
    },
    {
        'sections':
            [
                [
                    'revenue',
                    ('each Causal graph checked against the data; a graph searched from the '
                     "data; the columns each Node's estimate must hold fixed (its "
                     'adjustment set); how much each Node affects the Target, if the drawn '
                     'graph is right and complete; how strong a hidden influence on both '
                     'would have to be to explain each estimate away; the estimates checked '
                     'again on the Confirmation part'),
                ],
                [
                    'revenue by site',
                    ('how much each Node affects the Target in each group, adjusted for '
                     'testing many groups at once (Benjamini-Hochberg)'),
                ],
                [
                    'revenue by region',
                    ('how much each Node affects the Target in each group, adjusted for '
                     'testing many groups at once (Benjamini-Hochberg)'),
                ],
                [
                    'revenue by week',
                    ('how much each Node affects the Target in each Period, adjusted for '
                     'testing many Periods at once (Benjamini-Hochberg)'),
                ],
                [
                    'revenue by site within week',
                    ('how much each Node affects the Target in each group within each '
                     'Period, adjusted for testing many at once (Benjamini-Hochberg)'),
                ],
                [
                    'revenue by region within week',
                    ('how much each Node affects the Target in each group within each '
                     'Period, adjusted for testing many at once (Benjamini-Hochberg)'),
                ],
                [
                    'late',
                    ('each Causal graph checked against the data; a graph searched from the '
                     "data; the columns each Node's estimate must hold fixed (its "
                     'adjustment set); how much each Node affects the Target, if the drawn '
                     'graph is right and complete; how strong a hidden influence on both '
                     'would have to be to explain each estimate away; the estimates checked '
                     'again on the Confirmation part'),
                ],
                [
                    'late by site',
                    ('how much each Node affects the Target in each group, adjusted for '
                     'testing many groups at once (Benjamini-Hochberg)'),
                ],
                [
                    'late by region',
                    ('how much each Node affects the Target in each group, adjusted for '
                     'testing many groups at once (Benjamini-Hochberg)'),
                ],
                [
                    'late by week',
                    ('how much each Node affects the Target in each Period, adjusted for '
                     'testing many Periods at once (Benjamini-Hochberg)'),
                ],
                [
                    'late by site within week',
                    ('how much each Node affects the Target in each group within each '
                     'Period, adjusted for testing many at once (Benjamini-Hochberg)'),
                ],
                [
                    'late by region within week',
                    ('how much each Node affects the Target in each group within each '
                     'Period, adjusted for testing many at once (Benjamini-Hochberg)'),
                ],
            ],
        'refuse': [],
        'warn': [],
    },
    {
        'sections':
            [
                [
                    'revenue',
                    ("how far apart the Predictors' distributions are, week by week; the "
                     'Periods found; each tested against shuffled weeks or on held-out time; a '
                     'Period column proposed for later runs'),
                ],
                [
                    'revenue by order_date',
                    ('Periods found along this column, each tested against shuffled weeks or '
                     'on held-out time'),
                ],
            ],
        'refuse': [],
        'warn': [],
    },
    {
        'sections':
            [
                [
                    'revenue',
                    ("each column's distribution; each Predictor tested against the Target; "
                     'how much the Predictors overlap, and which to prune; the models, '
                     'ranked on the Validation part; the Segments the models predict worse, '
                     'and Leads; the best models scored once on the Confirmation part'),
                ],
                [
                    'revenue by revenue',
                    ('models ranked in each group; the gaps between groups, drawn as dots '
                     'with intervals; Leads'),
                ],
                [
                    'revenue by staff',
                    ('models ranked in each group; the gaps between groups, drawn as dots '
                     'with intervals; Leads'),
                ],
                [
                    'revenue by site_id',
                    ('models ranked in each group; the gaps between groups, drawn as dots '
                     'with intervals; Leads'),
                ],
                [
                    'revenue by OrderID',
                    ('models ranked in each group; the gaps between groups, drawn as dots '
                     'with intervals; Leads'),
                ],
                [
                    'revenue by paid',
                    ('models ranked in each group; the gaps between groups, drawn as dots '
                     'with intervals; Leads'),
                ],
            ],
        'refuse':
            [
                ("revenue can't be a Grouping column: it is a Target of this run, and a run "
                 "never groups by what it explains. Remove it from the Run file's "
                 'grouping_columns, or from its Targets.'),
                ("site can't be a Period column: it is tagged category, neither a date nor "
                 'a column of a Period set (a Derived set a periods run wrote, such as '
                 "periods-weekly-2). Name a date column, or a Period set's column, in the "
                 "Run file's period_columns."),
                ("when can't be a Period column: it is tagged number, neither a date nor a "
                 'column of a Period set (a Derived set a periods run wrote, such as '
                 "periods-weekly-2). Name a date column, or a Period set's column, in the "
                 "Run file's period_columns."),
            ],
        'warn':
            [
                ('staff is a number column used as a Grouping column: each of its values '
                 'becomes a group of its own, and values next to each other, such as 7 and '
                 '8, count as no closer than any other two. Group by it only if its numbers '
                 'are codes for categories; otherwise offer it as a Predictor.'),
                ("site_id's name marks it as an identifier, which can't be a Grouping "
                 'column. If prepare types it as an identifier, the Run plan will refuse '
                 'it; if its values are categories, such as site codes, type it categorical '
                 'in prepare.'),
                ("OrderID's name marks it as an identifier, which can't be a Grouping "
                 'column. If prepare types it as an identifier, the Run plan will refuse '
                 'it; if its values are categories, such as site codes, type it categorical '
                 'in prepare.'),
            ],
    },
    {'sections': [], 'refuse': [], 'warn': []},
    {
        'sections': [
            [
                'revenue',
                ("each column's distribution; each Predictor tested against the Target; "
                 'how much the Predictors overlap, and which to prune; the models, '
                 'ranked on the Validation part; the Segments the models predict worse, '
                 'and Leads; the best models scored once on the Confirmation part'),
            ],
            [
                'revenue by site',
                ('models ranked in each group; the gaps between groups, drawn as dots '
                 'with intervals; Leads'),
            ],
            [
                'revenue by period',
                ('the fitted models scored in the Segments for this Period column; '
                 'the gaps drawn as dots with intervals'),
            ],
        ],
        'refuse': [],
        'warn': [],
    },
]


def toolbox_plan(workflow: str, planned: dict[str, object]) -> dict[str, object]:
    """What `run_plan.run_plan_result` plans for `planned` with no Clean dataset named, in the
    shape the harness printed the page's plan."""
    result = run_plan.run_plan_result(StepInputs(run_file=planned), workflow)
    [proposal] = result.proposals
    table = result.artifacts[0].data
    return {"sections": [[section, makes] for section, makes in
                         zip(table["section"], table["makes"], strict=True)],
            "refuse": proposal.refuse, "warn": proposal.warn}


def test_the_page_s_shape_only_plan_is_the_toolbox_s() -> None:
    assert [toolbox_plan(workflow, planned) for workflow, planned in plan_cases()] == PAGE_PLANS


def test_the_plans_checked_hold_every_check_the_run_file_alone_allows() -> None:
    every = [sentence for plan in PAGE_PLANS for sentence in plan["refuse"] + plan["warn"]]
    for words in ("is a Target of this run", "is tagged number", "is tagged category",
                  "is a number column", "name marks it as an identifier"):
        assert any(words in sentence for sentence in every), words


# --- The Run plan: a snippet's rows stay in the page ----------------------------------------

# A CSV snippet the harness read: a quoted comma and quote, a line break inside quotes, an
# empty value, Windows line ends, a byte-order mark, a blank line, and more than 20 rows.
SNIPPET_ROWS = ['ORD-7781,"Harbour, North",2025-03-04,129.50,4',
                'ORD-7782,"Quay ""East""",2025-03-04,,6',
                'ORD-7783,"Line one\nline two",2025-03-05,88.10,5',
                *[f"ORD-{7800 + number},Inland,2025-04-{number:02d},{50 + number}.25,3"
                  for number in range(1, 22)]]
SNIPPET = "\ufefforder_id,site,order_date,revenue,staff\r\n" + "\r\n".join(
    [*SNIPPET_ROWS[:2], "", *SNIPPET_ROWS[2:]]) + "\r\n"
# Values that must never reach the Run file, from the snippet's rows.
SNIPPET_VALUES = ["ORD-7781", "Harbour, North", "129.50", 'Quay "East"', "88.10",
                  "Line one", "2025-03-04", "ORD-7801", "Inland", "51.25"]

# What the page's `snippetOf` read from SNIPPET, in Node.js 22: its columns, and its rows.
PAGE_SNIPPET = {
    'columns': ['order_id', 'site', 'order_date', 'revenue', 'staff'],
    'rows':
        [
            ['ORD-7781', 'Harbour, North', '2025-03-04', '129.50', '4'],
            ['ORD-7782', 'Quay "East"', '2025-03-04', '', '6'],
            ['ORD-7783', 'Line one\nline two', '2025-03-05', '88.10', '5'],
            ['ORD-7801', 'Inland', '2025-04-01', '51.25', '3'],
            ['ORD-7802', 'Inland', '2025-04-02', '52.25', '3'],
            ['ORD-7803', 'Inland', '2025-04-03', '53.25', '3'],
            ['ORD-7804', 'Inland', '2025-04-04', '54.25', '3'],
            ['ORD-7805', 'Inland', '2025-04-05', '55.25', '3'],
            ['ORD-7806', 'Inland', '2025-04-06', '56.25', '3'],
            ['ORD-7807', 'Inland', '2025-04-07', '57.25', '3'],
            ['ORD-7808', 'Inland', '2025-04-08', '58.25', '3'],
            ['ORD-7809', 'Inland', '2025-04-09', '59.25', '3'],
            ['ORD-7810', 'Inland', '2025-04-10', '60.25', '3'],
            ['ORD-7811', 'Inland', '2025-04-11', '61.25', '3'],
            ['ORD-7812', 'Inland', '2025-04-12', '62.25', '3'],
            ['ORD-7813', 'Inland', '2025-04-13', '63.25', '3'],
            ['ORD-7814', 'Inland', '2025-04-14', '64.25', '3'],
            ['ORD-7815', 'Inland', '2025-04-15', '65.25', '3'],
            ['ORD-7816', 'Inland', '2025-04-16', '66.25', '3'],
            ['ORD-7817', 'Inland', '2025-04-17', '67.25', '3'],
        ],
}
# The Run file the page wrote, in Node.js 22, after reading SNIPPET into a new explore Run file
# and ticking: revenue a Target; staff and site Predictors; site a Grouping column; order_date
# a Period column; order_date tagged date and staff number. Then site's Predictor box
# unticked, and ticked again. Its 0.3 and 0.4 keys are at their defaults; re-recorded through
# the built page's runFileText when 0.4's 36 added suite.interaction_models, and given
# suite.routing by 0.7's 13, where runFileText writes it.
PAGE_RUN_FILE_TEXT = (
    '{\n'
    '  "workflow": "explore",\n'
    '  "objective": {\n'
    '    "question": "",\n'
    '    "targets": [\n'
    '      {\n'
    '        "target": "revenue",\n'
    '        "predictors": [\n'
    '          "staff",\n'
    '          "site"\n'
    '        ],\n'
    '        "notes": ""\n'
    '      }\n'
    '    ],\n'
    '    "hypotheses": [],\n'
    '    "confidence": 0.95,\n'
    '    "costs": {},\n'
    '    "notes": ""\n'
    '  },\n'
    '  "inputs": {\n'
    '    "clean_datasets": [],\n'
    '    "raw_data_sources": [],\n'
    '    "batch_folders": [],\n'
    '    "derived_sets": [],\n'
    '    "causal_graphs": [],\n'
    '    "notes": ""\n'
    '  },\n'
    '  "links": {\n'
    '    "cutoff_column": null,\n'
    '    "datasets": [],\n'
    '    "notes": ""\n'
    '  },\n'
    '  "columns": {\n'
    '    "grouping_columns": [\n'
    '      "site"\n'
    '    ],\n'
    '    "period_columns": [\n'
    '      "order_date"\n'
    '    ],\n'
    '    "kinds": [\n'
    '      {\n'
    '        "column": "order_date",\n'
    '        "kind": "date"\n'
    '      },\n'
    '      {\n'
    '        "column": "staff",\n'
    '        "kind": "number"\n'
    '      }\n'
    '    ],\n'
    '    "fills": {},\n'
    '    "features": {},\n'
    '    "locations": [],\n'
    '    "keep_levels": {},\n'
    '    "notes": ""\n'
    '  },\n'
    '  "split": {\n'
    '    "method": "auto",\n'
    '    "shares": [\n'
    '      0.6,\n'
    '      0.2,\n'
    '      0.2\n'
    '    ],\n'
    '    "date_column": null,\n'
    '    "cycle": "year",\n'
    '    "min_cycles_forward": 3,\n'
    '    "block": "week",\n'
    '    "buffer_days": null,\n'
    '    "held_out_run": 1,\n'
    '    "unit_key": null,\n'
    '    "hold_out_units": false,\n'
    '    "strata": null,\n'
    '    "cluster_strata": null,\n'
    '    "min_stratum_blocks": 5,\n'
    '    "floors": {\n'
    '      "rows": 100,\n'
    '      "units": 5\n'
    '    },\n'
    '    "seed": null,\n'
    '    "rebalance": {\n'
    '      "max_draws": 20,\n'
    '      "floors_met": true,\n'
    '      "max_abs_smd": 0.1,\n'
    '      "max_share_gap": 0.01\n'
    '    },\n'
    '    "partition_column": null,\n'
    '    "partition_map": null,\n'
    '    "notes": ""\n'
    '  },\n'
    '  "suite": {\n'
    '    "add": [],\n'
    '    "only": null,\n'
    '    "settings": {},\n'
    '    "leaderboard": 10,\n'
    '    "winner_min_first_share": 0.5,\n'
    '    "winner_max_lead_share": 0.5,\n'
    '    "winner_small_bin_share": 0.2,\n'
    '    "winner_min_distinct": 5,\n'
    '    "search": "default",\n'
    '    "rounds": "one",\n'
    '    "pin": {},\n'
    '    "budget": null,\n'
    '    "fit_weights": null,\n'
    '    "interactions": 10,\n'
    '    "interaction_models": 3,\n'
    '    "coverage": 0.9,\n'
    '    "routing": "auto",\n'
    '    "notes": ""\n'
    '  },\n'
    '  "combinations": [],\n'
    '  "effects": {\n'
    '    "outcome_time_column": null,\n'
    '    "follow_up_days": null,\n'
    '    "keyless_lag_days": 0,\n'
    '    "search_time_limit_minutes": 10,\n'
    '    "what_if": [],\n'
    '    "notes": ""\n'
    '  },\n'
    '  "periods": {\n'
    '    "grain": "week",\n'
    '    "notes": ""\n'
    '  },\n'
    '  "experiment": {\n'
    '    "factors": [],\n'
    '    "planned_shares": null,\n'
    '    "balance_columns": [],\n'
    '    "randomized_by": null,\n'
    '    "compliance": null,\n'
    '    "three_way": [],\n'
    '    "notes": ""\n'
    '  },\n'
    '  "forecast": {\n'
    '    "date": null,\n'
    '    "measures": [],\n'
    '    "group": null,\n'
    '    "horizon": 13,\n'
    '    "notes": ""\n'
    '  },\n'
    '  "cleaning_scripts": [],\n'
    '  "quality_rules": [],\n'
    '  "graphs": [],\n'
    '  "compare_with": null,\n'
    '  "analysis": {\n'
    '    "explore": "full",\n'
    '    "describe": "training",\n'
    '    "compare_preparation": false\n'
    '  },\n'
    '  "report": {\n'
    '    "topics": null,\n'
    '    "export_topics": null,\n'
    '    "preferred_page_mib": 5,\n'
    '    "warning_page_mib": 10,\n'
    '    "memory_share": 0.25,\n'
    '    "reader_notes": true\n'
    '  },\n'
    '  "proposals": [],\n'
    '  "decisions": {}\n'
    '}\n'
)


def test_the_page_reads_a_snippet_s_header_and_rows_as_a_csv_reader_does() -> None:
    rows = [row for row in csv.reader(io.StringIO(SNIPPET.removeprefix("\ufeff"), newline=""))
            if row]
    assert PAGE_SNIPPET["columns"] == rows[0]
    assert PAGE_SNIPPET["rows"] == rows[1:21]


def test_a_run_file_written_after_reading_a_snippet_holds_no_snippet_rows() -> None:
    for value in SNIPPET_VALUES:
        assert value not in PAGE_RUN_FILE_TEXT, value


def test_the_run_file_holds_the_column_names_and_their_roles() -> None:
    written = json.loads(PAGE_RUN_FILE_TEXT)
    assert run_file.problems_in_run_file(written) == []
    assert written["objective"]["targets"] == [
        {"target": "revenue", "predictors": ["staff", "site"], "notes": ""}]
    assert written["columns"]["grouping_columns"] == ["site"]
    assert written["columns"]["period_columns"] == ["order_date"]
    assert written["columns"]["kinds"] == [{"column": "order_date", "kind": "date"},
                                           {"column": "staff", "kind": "number"}]
    expected = run_file.starting_run_file("explore")
    expected["objective"] = written["objective"]
    expected["columns"] = written["columns"]
    assert written == expected
    assert PAGE_RUN_FILE_TEXT == json.dumps(expected, indent=2, ensure_ascii=False) + "\n"


# --- What a user reads --------------------------------------------------------------------

def test_the_new_panels_words_pass_the_banned_wording_check() -> None:
    """Held as an effects run's text outside "If the drawn graph is right", the strictest
    reading, as `test_dashboard.py` holds the rest of the page."""
    words = [re.sub(r"<[^>]+>", "", dashboard.BODY)]
    words += re.findall(r"'([^'\n]{25,})'", page_script())
    # A template's ${...} is code, such as edge.cause, not words a user reads.
    words += [re.sub(r"\$\{[^}]*\}", "X", text)
              for text in re.findall(r"`([^`\n]{25,})`", page_script())]
    for text in words:
        found = wording.banned_phrases_in(text, is_effects=True, inside_conditional=False)
        assert found == [], text


# --- The graph the search found: drawn to be saved, its notes kept --------------------------

# The search's Proposal the harness drew (`drawFoundGraph`), after drawing a graph whose one
# Node, Staffing, has its data attached, and opening causal-graph-1 and -2.
FOUND_PROPOSAL_NOTES = ("Found by the tiered PC-stable search on the training part: a link "
                        "kept ...")
# What Node.js 22 printed of the panel after drawing it: the graph, the version box and the
# message (build 43's note on ticket 39: saving the search's Proposal keeps its notes).
PAGE_FOUND_GRAPH = {
    "nodes": [{"name": "Staffing", "can_be_measured": True,
               "datasets": [{"dataset": "clean-orders-1", "columns": ["staff"],
                             "unit_key": None}],
               "exposures": ["staff"], "recorded_before_exposure": [], "notes": "mine"},
              {"name": "Delivery", "can_be_measured": True, "datasets": [], "exposures": [],
               "recorded_before_exposure": [], "notes": ""}],
    "edges": [{"cause": "Staffing", "effect": "Delivery"}],
    "notes": FOUND_PROPOSAL_NOTES,
}
PAGE_FOUND_VERSION = "3"
PAGE_FOUND_MESSAGE = ("Drew the graph the search found, with its notes as the search wrote "
                      "them. Attach the data of Delivery in the side panel: the graph drawn "
                      "here had no such Node.")


def test_the_page_knows_the_search_s_proposal_and_how_a_searched_graph_s_notes_open() -> None:
    data = page_data()["graph"]
    assert data["search_step"] == steps_effects.graph_search.__name__
    assert data["searched_notes"] == steps_effects.SEARCHED_GRAPH_NOTES
    assert "function drawFoundGraph(proposal)" in page_script()
    assert "proposal.step === GRAPH.search_step" in page_script()


def test_the_found_graph_drawn_to_save_keeps_its_notes_so_effects_knows_it_was_searched(
        ) -> None:
    assert PAGE_FOUND_GRAPH["notes"] == FOUND_PROPOSAL_NOTES
    assert PAGE_FOUND_GRAPH["notes"].startswith(steps_effects.SEARCHED_GRAPH_NOTES)
    assert PAGE_FOUND_GRAPH["nodes"][0]["datasets"][0]["dataset"] == "clean-orders-1"
    assert PAGE_FOUND_VERSION == "3"
    assert "Delivery" in PAGE_FOUND_MESSAGE


def test_the_page_says_when_it_could_not_check_a_duration_s_dates() -> None:
    """77's beginner reader, stop 2 (0.5 build ticket 66): with the dataset's columns.json
    unread the page said nothing, which reads as nothing to fix."""
    said = page_data()["graph"]["duration_unread"]
    filled = said.format(name="Picking", dataset="clean-picks-1")
    assert "Picking" in filled and "clean-picks-1" in filled
    assert "columns.json" in filled and "date" in filled
    assert "'duration_unread'" in page_script()
