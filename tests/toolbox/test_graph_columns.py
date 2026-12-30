"""The Causal graph says which columns a Target may use: those of its own Node and of every Node
upstream of it. The rule is one function of `graph`, tested on graphs written out here. Then one
planted Study is planned and run, to show that the plan, the search, the Data packet and the
Report all read the names the rule gives.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import (graph, steps_explore_dataset, steps_explore_model_intervals,
                        steps_explore_models, steps_explore_search, steps_explore_segments)
from eda_helper.graph import AttachedDataset, CausalGraph, GraphColumn, Node
from eda_helper.records import StepInputs, StepResult
from eda_helper.run import Run
from eda_helper.steps_explore import STEP_TWO
from eda_helper.steps_explore_model_time_to_event import _time_to_event_models_of

from explore_walks import fewer_resamples
from test_branch import check_same_search, region_study, two_regions
from test_run_plan import known_times_of, left_out_proposals
from test_steps_explore_features import STAFF_BY_SITE
from test_steps_explore_links import (BAKES, HOUR, IDENTIFIER, NUMBER, ORDERS, TIMESTAMP,
                                      order_ids, report_words, run_plan_of, shipped_hourly,
                                      write_clean)
from test_steps_explore_node_gains import (MIXES, ORDER_COUNT, ROWS_BY_PART, finished_run,
                                           packet_table)
from test_steps_explore_time_to_event import CLEAN, explored_visits, visits


# --- The rule ---------------------------------------------------------------------------------

SHIPMENTS, DEPOTS, WEATHER = "clean-shipments-1", "clean-depots-1", "clean-weather-1"
# Dispatch causes Transit, Transit causes Delivery, and Dispatch causes Loading, which is to the
# side of Delivery. Traffic causes both Transit and Delivery. Delivery causes Invoice, and
# Invoice causes Complaint.
EDGES = [("Dispatch", "Transit"), ("Transit", "Delivery"), ("Dispatch", "Loading"),
         ("Traffic", "Transit"), ("Traffic", "Delivery"), ("Delivery", "Invoice"),
         ("Invoice", "Complaint")]
COLUMNS = {"Dispatch": ["wait"], "Loading": ["pallets"], "Traffic": ["jam"],
           "Transit": ["miles"], "Delivery": ["hours", "driver"], "Invoice": ["billed"],
           "Complaint": ["angry"]}


def drawn(columns: dict[str, list[str]] = COLUMNS, edges: list[tuple[str, str]] = EDGES, *,
          version: str = "causal-graph-1") -> CausalGraph:
    """A graph whose Nodes are all measured by the shipments, but for Dispatch, which the
    depots alone measure."""
    return CausalGraph(version=version, edges=edges, nodes=[
        Node(name=name, datasets=[AttachedDataset(
            dataset=DEPOTS if name == "Dispatch" else SHIPMENTS, columns=listed)])
        for name, listed in columns.items()])


def column(name: str, dataset: str = SHIPMENTS, *made_from: GraphColumn) -> GraphColumn:
    return GraphColumn(name=name, dataset=dataset, made_from=made_from)


def usable(*offered: GraphColumn, graphs: list[CausalGraph] | None = None,
           target: GraphColumn = column("hours")) -> graph.UsableColumns:
    return graph.usable_columns_of([drawn()] if graphs is None else graphs, target=target,
                                   offered=list(offered))


@pytest.mark.parametrize("offered", [
    pytest.param(column("driver"), id="its own Node"),
    pytest.param(column("miles"), id="a parent"),
    pytest.param(column("wait", DEPOTS), id="a grandparent"),
    pytest.param(column("jam"), id="a common cause"),
])
def test_a_column_of_the_target_s_node_or_of_one_upstream_may_be_used(offered: GraphColumn
                                                                      ) -> None:
    found = usable(offered)
    assert found.names == [offered.name]
    assert found.left_out == {} and found.warnings == []


@pytest.mark.parametrize(("name", "node"), [
    pytest.param("billed", "Invoice", id="a child"),
    pytest.param("angry", "Complaint", id="a grandchild"),
    pytest.param("pallets", "Loading", id="to the side"),
])
def test_a_column_of_any_other_node_is_left_out_with_why(name: str, node: str) -> None:
    found = usable(column("driver"), column(name), column("miles"))
    assert found.names == ["driver", "miles"]
    assert list(found.left_out) == [name]
    for words in (name, node, "hours", "Delivery", "causal-graph-1"):
        assert words in found.left_out[name]
    assert found.warnings == []


def test_a_node_downstream_and_one_to_the_side_are_told_apart() -> None:
    why = usable(column("angry"), column("pallets")).left_out
    assert "downstream" in why["angry"]
    assert "downstream" not in why["pallets"]


def test_a_common_effect_of_the_target_and_another_node_is_left_out() -> None:
    edges = [("Delivery", "Invoice"), ("Loading", "Invoice")]
    found = usable(column("billed"), column("pallets"), graphs=[drawn(edges=edges)])
    assert found.names == [] and set(found.left_out) == {"billed", "pallets"}


@pytest.mark.parametrize(("second", "is_usable"), [
    ("Transit", True), ("Invoice", False), ("Loading", False)])
def test_a_column_on_two_nodes_needs_both_to_be_allowed(second: str, is_usable: bool) -> None:
    columns = COLUMNS | {"Delivery": ["hours", "code"], second: ["code"]}
    found = usable(column("code"), graphs=[drawn(columns)])
    assert found.names == (["code"] if is_usable else [])
    if not is_usable:
        assert second in found.left_out["code"]


def test_a_node_lists_a_column_of_its_own_dataset_alone() -> None:
    # Invoice is measured by the shipments' `wait`, and Dispatch by the depots'.
    graphs = [drawn(COLUMNS | {"Invoice": ["wait"]})]
    assert usable(column("wait", DEPOTS), graphs=graphs).names == ["wait"]
    assert usable(column("wait"), graphs=graphs).names == []


# --- A column no Node lists -------------------------------------------------------------------


def test_an_unlisted_column_takes_its_dataset_s_one_node() -> None:
    found = usable(column("dock", DEPOTS))
    assert found.names == ["dock"]
    assert found.left_out == {} and found.warnings == []


def test_an_unlisted_column_of_a_dataset_on_one_downstream_node_is_left_out() -> None:
    edges = [("Transit", "Delivery"), ("Delivery", "Dispatch")]
    found = usable(column("dock", DEPOTS), graphs=[drawn(edges=edges)])
    assert found.names == []
    assert "dock" in found.left_out["dock"] and "Dispatch" in found.left_out["dock"]


def test_an_unlisted_column_of_the_target_s_own_dataset_is_used_with_a_warning() -> None:
    found = usable(column("driver"), column("lane"))
    assert found.names == ["driver", "lane"] and found.left_out == {}
    [warning] = found.warnings
    for words in ("lane", SHIPMENTS, "causal-graph-1"):
        assert words in warning
    assert "driver" not in warning


def test_an_unlisted_column_of_another_dataset_on_several_nodes_is_left_out() -> None:
    # The Target is the depots' own, so the shipments, on six Nodes, are another dataset.
    found = usable(column("lane"), target=column("wait", DEPOTS))
    assert found.names == [] and found.warnings == []
    assert "lane" in found.left_out["lane"] and SHIPMENTS in found.left_out["lane"]


def test_a_column_of_a_dataset_on_no_node_is_left_out_and_named() -> None:
    found = usable(column("rain", WEATHER))
    assert found.names == [] and found.warnings == []
    for words in ("rain", WEATHER, "causal-graph-1"):
        assert words in found.left_out["rain"]


def test_an_unlisted_target_takes_its_dataset_s_one_node() -> None:
    found = usable(column("miles"), column("wait", DEPOTS), target=column("dock", DEPOTS))
    assert found.names == ["wait"] and list(found.left_out) == ["miles"]


# --- A made column ----------------------------------------------------------------------------


def test_a_made_column_goes_where_every_column_it_was_made_from_may_go() -> None:
    wait, miles, billed = column("wait", DEPOTS), column("miles"), column("billed")
    share = column("share", SHIPMENTS, wait, billed)
    found = usable(column("speed", SHIPMENTS, wait, miles), share,
                   column("log_share", SHIPMENTS, share))
    assert found.names == ["speed"] and found.warnings == []
    assert list(found.left_out) == ["share", "log_share"]
    for name, why in found.left_out.items():
        assert name in why and "billed" in why and "Invoice" in why


def test_a_made_column_listed_on_an_allowed_node_still_follows_its_sources() -> None:
    late = column("driver", SHIPMENTS, column("billed"))
    assert usable(late).names == []


def test_a_column_made_from_an_unlisted_one_is_warned_of_by_name() -> None:
    found = usable(column("weekend", SHIPMENTS, column("day")))
    assert found.names == ["weekend"]
    [warning] = found.warnings
    assert "weekend" in warning and "day" in warning


# --- Several graphs, and none -----------------------------------------------------------------


@pytest.mark.parametrize("reverse", [False, True])
def test_where_two_graphs_disagree_a_column_needs_both_to_allow_it(reverse: bool) -> None:
    turned = [("Delivery", "Transit") if edge == ("Transit", "Delivery") else edge
              for edge in EDGES if edge != ("Dispatch", "Loading")]
    graphs = [drawn(), drawn(edges=[*turned, ("Loading", "Delivery")],
                             version="causal-graph-2")]
    found = usable(column("driver"), column("miles"), column("pallets"),
                   graphs=graphs[::-1] if reverse else graphs)
    assert found.names == ["driver"]
    # Each is left out by one graph alone, and that graph is the one named.
    for name, by, other in (("miles", "causal-graph-2", "causal-graph-1"),
                            ("pallets", "causal-graph-1", "causal-graph-2")):
        assert by in found.left_out[name] and other not in found.left_out[name]


def test_a_graph_that_places_the_target_nowhere_limits_nothing() -> None:
    offered = [column("billed"), column("miles"), column("rain", WEATHER)]
    elsewhere = column("sales", "clean-sales-1")
    found = usable(*offered, target=elsewhere)
    assert found.names == ["billed", "miles", "rain"] and found.left_out == {}
    [warning] = found.warnings
    assert "sales" in warning and "causal-graph-1" in warning


def test_with_no_graph_every_column_may_be_used() -> None:
    found = usable(column("billed"), column("rain", WEATHER), graphs=[])
    assert found.names == ["billed", "rain"]
    assert found.left_out == {} and found.warnings == []


# --- The search -------------------------------------------------------------------------------


def models_search_of(inputs: StepInputs, monkeypatch: pytest.MonkeyPatch
                     ) -> steps_explore_search.SearchedBranch:
    """The one search the models step makes for `inputs`, its profile read anew."""
    searches = []

    def noted(*args: object, **options: object) -> steps_explore_search.SearchedBranch:
        searches.append(steps_explore_search.search_branch(*args, **options))
        return searches[-1]

    inputs.earlier[STEP_TWO] = steps_explore_dataset.clean_dataset_and_objective(inputs)
    with monkeypatch.context() as patched, fewer_resamples():
        patched.setattr(steps_explore_models, "search_branch", noted)
        steps_explore_models.models(inputs)
    [searched] = searches
    return searched


def test_no_move_of_the_search_is_offered_a_downstream_column(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # `orders` and `amount` are recorded from the Target. The graph's search is the one a Run
    # file that never offers them gets, though a named combination asks for `amount`.
    table, east = two_regions()
    rng = np.random.default_rng(42)
    for name in ("orders", "amount"):
        table[name] = table["value"] + rng.normal(scale=4, size=len(table))
    limited = region_study(tmp_path / "limited", table, rows=east)
    limited.run_file["combinations"] = [STAFF_BY_SITE | {
        "name": "amount by site", "columns": ["amount", "site"]}]
    graph.write_causal_graph(CausalGraph(
        version="causal-graph-1",
        nodes=[Node(name=name, datasets=[AttachedDataset(dataset=ORDERS, columns=listed)])
               for name, listed in (("Staffing", ["staff"]), ("Sale", ["value", "site"]),
                                    ("Invoice", ["orders"]), ("Payment", ["amount"]))],
        edges=[("Staffing", "Sale"), ("Sale", "Invoice"), ("Invoice", "Payment")]),
        limited.study_folder)
    limited.run_file["inputs"]["causal_graphs"] = ["causal-graph-1"]
    named = region_study(tmp_path / "named", table, rows=east, predictors=["staff", "site"])
    found = models_search_of(limited, monkeypatch)
    alone = models_search_of(named, monkeypatch)
    read = {name for fit in found.fits.fits for name in fit.predictors}
    assert not [name for name in read | set(found.rows.predictors)
                if "amount" in name or "orders" in name]
    # The upstream column's own slope at each site, which the Target follows, is found.
    assert [name for name in read if "staff" in name and "site" in name]
    check_same_search(found, alone, np.arange(east.sum()))


def test_with_no_graph_the_branch_may_read_every_column(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    table, _ = two_regions()
    inputs = region_study(tmp_path / "study", table)
    inputs.run_file["suite"]["search"] = "off"
    assert models_search_of(inputs, monkeypatch).branch.columns is None


# --- The planted Study ------------------------------------------------------------------------

# What the graph below lets `value` use, by the name offered, and what it doesn't.
USED = ["amount", "priority", "oven_temp", "moisture", "mix_time"]
LEFT_OUT = {"invoice": "Invoice", "refund": "Refund", "leaflets": "Marketing",
            "net_billed": "invoice", "rainfall": WEATHER}
OFFERED = [*USED, *LEFT_OUT]
DATASETS = [ORDERS, MIXES, BAKES, WEATHER]


def write_study(study: Path) -> Path:
    """Orders whose `value` follows their own `amount` and their bake's `oven_temp`. Baking
    comes before Mixing, and Mixing before the Order. The `invoice` and the `refund` are made
    from `value`, so each nearly gives it away. `net_billed` was made from the invoice, and
    `leaflets` follow the bake alone. No Node lists `priority`, `net_billed` or `mix_time`, and
    the weather is on no Node."""
    eh.new_study(study)
    rng = np.random.default_rng(42)
    keys, shipped = order_ids(ORDER_COUNT), shipped_hourly(ORDER_COUNT)

    def noise(mean: float, spread: float) -> np.ndarray:
        return rng.normal(mean, spread, ORDER_COUNT)

    amount, oven_temp = noise(50, 10), noise(20, 10)
    value = amount + oven_temp + noise(0, 8)
    invoice = value + noise(0, 8)
    orders = pd.DataFrame({
        "order_id": keys, "shipped": shipped, "amount": amount, "value": value,
        "priority": noise(5, 1), "invoice": invoice, "refund": invoice + noise(0, 8),
        "leaflets": oven_temp + noise(0, 5), "net_billed": invoice - amount})
    write_clean(study, ORDERS, orders,
                dict.fromkeys(orders, NUMBER) | {"order_id": IDENTIFIER,
                                                 "shipped": TIMESTAMP},
                unit_key="order_id", date_column="shipped", parts=ROWS_BY_PART)
    lineage = study / ORDERS / "lineage.json"
    kept = json.loads(lineage.read_text(encoding="utf-8"))
    kept["entries"] = [{"column": "net_billed", "step": "transform",
                        "reason": "The invoice less the amount.",
                        "raw_columns": ["invoice", "amount"]}]
    lineage.write_text(json.dumps(kept), encoding="utf-8")
    for name, known_at, hours, columns in (
            (BAKES, "baked_at", 48, {"oven_temp": oven_temp}),
            (MIXES, "mixed_at", 6, {"moisture": noise(30, 5), "mix_time": noise(9, 2)}),
            (WEATHER, "measured_at", 3, {"rainfall": noise(4, 1)})):
        write_clean(study, name,
                    pd.DataFrame({"order_id": keys, known_at: shipped - hours * HOUR,
                                  **columns}),
                    {"order_id": IDENTIFIER, known_at: TIMESTAMP,
                     **dict.fromkeys(columns, NUMBER)},
                    unit_key="order_id", date_column=known_at)
    nodes = [Node(name=name, datasets=[AttachedDataset(dataset=dataset, unit_key="order_id",
                                                       columns=columns)])
             for name, dataset, columns in (
                 ("Baking", BAKES, ["oven_temp"]), ("Marketing", ORDERS, ["leaflets"]),
                 ("Mixing", MIXES, ["moisture"]), ("Order", ORDERS, ["amount", "value"]),
                 ("Invoice", ORDERS, ["invoice"]), ("Refund", ORDERS, ["refund"]))]
    graph.write_causal_graph(CausalGraph(
        version="causal-graph-1", nodes=nodes,
        edges=[("Baking", "Mixing"), ("Mixing", "Order"), ("Baking", "Marketing"),
               ("Order", "Invoice"), ("Invoice", "Refund")]), study)
    return study


def name_the_graph(content: dict[str, object]) -> None:
    content["inputs"]["causal_graphs"] = ["causal-graph-1"]


def planned(folder: Path, predictors: list[str] = OFFERED, *,
            change: Callable[[dict[str, object]], None] = name_the_graph) -> StepResult:
    return run_plan_of(write_study(folder / "study"), predictors, datasets=DATASETS,
                       scope="full", change=change)


@pytest.fixture(scope="module")
def graphed_run(tmp_path_factory: pytest.TempPathFactory) -> Run:
    """`value` by least squares over the planted Study, with the graph named."""
    return finished_run(write_study(tmp_path_factory.mktemp("graphed") / "study"), OFFERED,
                        datasets=DATASETS, change=name_the_graph)


# --- The Run plan -----------------------------------------------------------------------------


def test_the_run_plan_names_each_column_the_graph_leaves_out_and_why(tmp_path: Path) -> None:
    result = planned(tmp_path)
    plan = result.proposals[0]
    assert plan.refuse == []
    said = [plan.evidence, *plan.warn]
    for name, why in LEFT_OUT.items():
        assert any(name in text and why in text and "causal-graph-1" in text for text in said)
    assert any("priority" in text and "causal-graph-1" in text for text in plan.warn)


def test_the_run_plan_checks_and_links_only_what_the_graph_allows(tmp_path: Path) -> None:
    result = planned(tmp_path)
    assert set(known_times_of(result)) == set(USED)
    assert result.proposals[0].change["linked_predictors"] == {
        "oven_temp": BAKES, "moisture": MIXES, "mix_time": MIXES}
    for name in LEFT_OUT:
        assert left_out_proposals(result, name) == []


def test_a_target_whose_every_predictor_the_graph_leaves_out_is_refused(tmp_path: Path) -> None:
    [refusal] = planned(tmp_path, ["invoice"]).proposals[0].refuse
    for words in ("value", "invoice", "causal-graph-1"):
        assert words in refusal


def test_with_no_graph_named_the_run_plan_says_nothing_of_one(tmp_path: Path) -> None:
    result = planned(tmp_path, change=lambda content: None)
    assert set(known_times_of(result)) == set(OFFERED)
    plan = result.proposals[0]
    assert "causal-graph-1" not in " ".join([plan.evidence, *plan.warn])


# --- The run and its Report -------------------------------------------------------------------


def test_the_run_keeps_what_the_graph_said_of_each_column_offered(graphed_run: Run) -> None:
    table = packet_table(graphed_run, "graph-columns-value").set_index("column")
    assert table["used"].to_dict() == {name: "yes" if name in USED else "no"
                                       for name in OFFERED}
    for name, why in LEFT_OUT.items():
        assert why in table.loc[name, "why"]


def test_no_page_shows_a_column_the_search_never_had(graphed_run: Run) -> None:
    folder = graphed_run._folder / "packet"
    held = {}
    for path in [*folder.glob("table/*.csv"), *folder.glob("graph/*.csv")]:
        if path.stem.startswith(("graph-columns-", "run-plan")):
            continue
        text = path.read_text(encoding="utf-8")
        named = [name for name in LEFT_OUT if name in text]
        if named:
            held[path.name] = named
    assert held == {}


def test_the_upstream_column_that_matters_is_found(graphed_run: Run) -> None:
    table = packet_table(graphed_run, "graph-nodes-value").set_index("node")
    # The Order's own Node, its parent and its grandparent, and no other.
    assert set(table.index) == {"Baking", "Mixing", "Order"}
    assert "oven_temp" in table.loc["Baking", "columns"]
    assert "moisture" in table.loc["Mixing", "columns"]
    assert "mix_time" in table.loc["Mixing", "columns"]
    assert table["helped"].to_dict() == {"Baking": "yes", "Mixing": "not shown",
                                         "Order": "yes"}


def test_the_report_says_which_nodes_are_read_and_what_was_left_out(graphed_run: Run) -> None:
    words = html.unescape(report_words(graphed_run))
    for name, why in LEFT_OUT.items():
        assert re.search(rf"\b{name}\b.{{0,300}}\b{why}\b", words), name
    # The Nodes the model reads, with the one that isn't shown to help.
    assert "Baking" in words and "Order" in words
    assert re.search(r"\bMixing\b.{0,300}\bnot shown\b", words)


# --- Grouping columns, dates and a time-to-event Target ---------------------------------------


def test_no_segment_is_made_from_a_grouping_column_the_graph_leaves_out(tmp_path: Path) -> None:
    table, _ = two_regions()
    inputs = region_study(tmp_path / "study", table, predictors=["staff", "orders"])
    asked = inputs.run_file["columns"]["grouping_columns"]
    assert asked == ["site"]
    for site_at, made in (("Sale", ["site"]), ("Invoice", [])):
        nodes = [Node(name=name, datasets=[AttachedDataset(
            dataset=ORDERS, columns=[*listed, *(["site"] if name == site_at else [])])])
            for name, listed in (("Sale", ["staff", "value", "orders"]),
                                 ("Invoice", ["amount"]))]
        version = f"causal-graph-{1 if made else 2}"
        graph.write_causal_graph(CausalGraph(version=version, nodes=nodes,
                                             edges=[("Sale", "Invoice")]), inputs.study_folder)
        inputs.run_file["inputs"]["causal_graphs"] = [version]
        [profile] = [artifact.data for artifact in
                     steps_explore_dataset.clean_dataset_and_objective(inputs).artifacts
                     if artifact.id.startswith("profile:explore-")]
        assert steps_explore_segments._grouping_of(inputs.run_file, profile) == made
        assert steps_explore_model_intervals._interval_grouping_of(inputs, profile) == made


def test_the_run_plan_plans_no_section_by_a_grouping_column_left_out(tmp_path: Path) -> None:
    def group_by_the_invoice(content: dict[str, object]) -> None:
        name_the_graph(content)
        content["columns"]["grouping_columns"] = ["invoice", "priority"]

    result = planned(tmp_path, USED, change=group_by_the_invoice)
    [plan] = [artifact.data for artifact in result.artifacts if artifact.id == "table:run-plan"]
    assert set(plan["grouping_column"].dropna()) == {"priority"}
    assert re.search(r"No feature or Segment for value is made from invoice\b.*\bInvoice\b",
                     result.proposals[0].evidence)


def test_an_unlisted_date_that_makes_features_is_warned_of(tmp_path: Path) -> None:
    # `shipped` is prepare's Split date. No Node lists it, and it isn't offered.
    [warning] = [text for text in planned(tmp_path).proposals[0].warn if "No Node of" in text]
    assert "shipped" in warning and "priority" in warning
    # `order_id` has no role here, so nothing reads it.
    assert "order_id" not in warning


def test_a_time_to_event_target_shows_the_nodes_its_model_reads(tmp_path: Path) -> None:
    study = tmp_path / "study"
    inputs, _ = explored_visits(study, *visits())
    graph.write_causal_graph(CausalGraph(
        version="causal-graph-1", edges=[("Signup", "Churn"), ("Churn", "Billing")],
        nodes=[Node(name=name, datasets=[AttachedDataset(dataset=CLEAN, columns=listed)])
               for name, listed in (("Signup", ["region", "signup_date"]),
                                    ("Churn", ["churn_date"]),
                                    ("Billing", ["monthly_spend"]))]), study)
    inputs.run_file["inputs"]["causal_graphs"] = ["causal-graph-1"]
    inputs.earlier[STEP_TWO] = steps_explore_dataset.clean_dataset_and_objective(inputs)
    [profile] = [artifact.data for artifact in inputs.earlier[STEP_TWO].artifacts
                 if artifact.id.startswith("profile:explore-")]
    assert profile["predictors"] == ["region"]
    with fewer_resamples():
        result = _time_to_event_models_of(inputs, profile, {"full": ["region"]}, [], None)
    [table] = [artifact.data for artifact in result.artifacts
               if artifact.id.startswith("table:graph-nodes-")]
    assert table[["node", "read", "helped"]].to_dict("records") == [
        {"node": "Signup", "read": "region", "helped": "not measured"}]
