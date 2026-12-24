"""Causal graph rules, `eda_helper/graph.py`: Nodes and edges, the graph's file read and
written, a loop refused, d-separation, the backdoor check, each exposure's adjustment set (the
O-set, cross-checked by a minimal set), the independences a graph implies, a Calendar Node
proposed, and Nodes matched across graphs by name.

Every graph here is made by the test. The textbook cases are the confounder, the mediator, the
collider, M-bias and a chain of five Nodes (research v1-22, section 2), and the test graph of
that research: context C causes A, B and T; A causes B and T; B causes Ship, Ship causes T;
region R causes Ship and T. The research's prose leaves out A -> T, but its table
(O(B, T) = {A, C, R}, minimal {A, C}) holds only with it.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from eda_helper import graph
from eda_helper.graph import AttachedDataset, CausalGraph, Node
from eda_helper.refusals import Refused


def node(name: str, *, can_be_measured: bool = True, unit_key: str | None = "order_id",
         columns: list[str] | None = None, exposures: list[str] | None = None,
         recorded_before_exposure: list[str] | None = None) -> Node:
    """A Node measured by one Clean dataset, by default one column named for the Node in lower
    case, which is also its one exposure; a Node that can't be measured has no dataset."""
    if not can_be_measured:
        return Node(name=name, can_be_measured=False)
    if columns is None:
        columns = [name.lower()]
    if exposures is None:
        exposures = [columns[0]]
    if recorded_before_exposure is None:
        recorded_before_exposure = []
    dataset = AttachedDataset(dataset="clean-orders-1", columns=columns, unit_key=unit_key)
    return Node(name=name, datasets=[dataset], exposures=exposures,
                recorded_before_exposure=recorded_before_exposure)


def graph_of(names: list[str], edges: list[tuple[str, str]], *,
             unmeasured: tuple[str, ...] = (), version: str = "causal-graph-1") -> CausalGraph:
    """A Causal graph of the Nodes `names`, in time order, the last holding the Target, each
    edge a (cause, effect) pair; the Nodes in `unmeasured` can't be measured."""
    nodes = [node(name, can_be_measured=name not in unmeasured) for name in names]
    return CausalGraph(version=version, nodes=nodes, edges=edges)


def research_graph() -> CausalGraph:
    """Research v1-22's test graph."""
    return graph_of(["C", "R", "A", "B", "Ship", "T"],
                    [("C", "A"), ("C", "B"), ("C", "T"), ("A", "B"), ("A", "T"),
                     ("B", "Ship"), ("Ship", "T"), ("R", "Ship"), ("R", "T")])


def m_bias_graph() -> CausalGraph:
    """M-bias: A causes X and M, B causes M and Y, and X causes Y; M is a collider."""
    return graph_of(["A", "B", "M", "X", "Y"],
                    [("A", "X"), ("A", "M"), ("B", "M"), ("B", "Y"), ("X", "Y")])


def chain_of_five() -> CausalGraph:
    """A chain of five Nodes, N1 to N5, each causing the next."""
    return graph_of(["N1", "N2", "N3", "N4", "N5"],
                    [("N1", "N2"), ("N2", "N3"), ("N3", "N4"), ("N4", "N5")])


# --- d-separation ---------------------------------------------------------------------------

def test_a_confounder_links_its_two_effects_until_it_is_known() -> None:
    confounded = graph_of(["C", "X", "Y"], [("C", "X"), ("C", "Y")])
    assert not graph.is_d_separated(confounded, ["X"], ["Y"], [])
    assert graph.is_d_separated(confounded, ["X"], ["Y"], ["C"])


def test_a_mediator_known_cuts_the_chain() -> None:
    mediated = graph_of(["X", "M", "Y"], [("X", "M"), ("M", "Y")])
    assert not graph.is_d_separated(mediated, ["X"], ["Y"], [])
    assert graph.is_d_separated(mediated, ["X"], ["Y"], ["M"])


def test_a_collider_known_links_its_two_causes() -> None:
    collided = graph_of(["X", "Y", "K"], [("X", "K"), ("Y", "K")])
    assert graph.is_d_separated(collided, ["X"], ["Y"], [])
    assert not graph.is_d_separated(collided, ["X"], ["Y"], ["K"])


def test_a_collider_s_descendant_known_links_its_causes_too() -> None:
    collided = graph_of(["X", "Y", "K", "D"], [("X", "K"), ("Y", "K"), ("K", "D")])
    assert not graph.is_d_separated(collided, ["X"], ["Y"], ["D"])


def test_a_chain_of_five_is_cut_by_any_Node_inside_it() -> None:
    chain = chain_of_five()
    assert not graph.is_d_separated(chain, ["N1"], ["N5"], [])
    for middle in ["N2", "N3", "N4"]:
        assert graph.is_d_separated(chain, ["N1"], ["N5"], [middle])


def test_m_bias_is_closed_until_its_collider_is_known() -> None:
    m_bias = m_bias_graph()
    assert graph.is_d_separated(m_bias, ["A"], ["B"], [])
    assert not graph.is_d_separated(m_bias, ["A"], ["B"], ["M"])
    assert graph.is_d_separated(m_bias, ["A"], ["B"], ["M", "A"]) is True


def test_d_separation_takes_lists_of_Nodes() -> None:
    two_causes = graph_of(["A", "B", "Y"], [("A", "Y"), ("B", "Y")])
    assert graph.is_d_separated(two_causes, ["A"], ["B"], [])
    assert not graph.is_d_separated(two_causes, ["A", "B"], ["Y"], [])


def test_d_separation_refuses_a_Node_the_graph_does_not_draw() -> None:
    with pytest.raises(Refused, match="Packing"):
        graph.is_d_separated(chain_of_five(), ["N1"], ["Packing"], [])


# --- The backdoor check --------------------------------------------------------------------

def test_the_backdoor_check_needs_the_confounder() -> None:
    confounded = graph_of(["C", "X", "Y"], [("C", "X"), ("C", "Y"), ("X", "Y")])
    assert graph.is_valid_adjustment(confounded, "X", ["C"])
    assert not graph.is_valid_adjustment(confounded, "X", [])


def test_the_backdoor_check_never_takes_a_mediator() -> None:
    mediated = graph_of(["X", "M", "Y"], [("X", "M"), ("M", "Y")])
    assert graph.is_valid_adjustment(mediated, "X", [])
    assert not graph.is_valid_adjustment(mediated, "X", ["M"])


def test_the_backdoor_check_never_takes_a_collider() -> None:
    collided = graph_of(["X", "W", "K", "Y"],
                        [("X", "K"), ("W", "K"), ("W", "Y"), ("X", "Y")])
    assert graph.is_valid_adjustment(collided, "X", [])
    assert not graph.is_valid_adjustment(collided, "X", ["K"])
    assert graph.is_valid_adjustment(collided, "X", ["W"])


def test_no_estimate_is_made_within_a_column_whose_Node_opens_a_route() -> None:
    m_bias = m_bias_graph()
    adjustment = graph.adjustment_set(m_bias, "X", "x")
    # Holding B closes the route M opens, so it is ruled out only where B can't be held.
    assert graph.why_no_estimate_within(m_bias, adjustment, "m") == ""
    assert "comes before" in graph.why_no_estimate_within(m_bias, adjustment, "y")
    assert graph.why_no_estimate_within(m_bias, adjustment, "a") == ""
    # The graph says nothing of a column none of its Nodes holds.
    assert graph.why_no_estimate_within(m_bias, adjustment, "not drawn") == ""
    unheld = graph_of(graph.node_names_of(m_bias), m_bias.edges, unmeasured=("A", "B"))
    adjustment = graph.adjustment_set(unheld, "X", "x")
    assert "ties the two together" in graph.why_no_estimate_within(unheld, adjustment, "m")


def test_a_column_marked_as_recorded_before_the_exposure_needs_no_note_on_the_order() -> None:
    picking = node("Picking", columns=["hours", "tenure", "tool"],
                   recorded_before_exposure=["tenure"])
    drawn = CausalGraph(version="causal-graph-1", nodes=[picking, node("Delivery")],
                        edges=[("Picking", "Delivery")])
    adjustment = graph.adjustment_set(drawn, "Picking", "hours")
    assert "came first" in graph.order_not_drawn_note(drawn, adjustment, "tool")
    for column in ("tenure", "hours", "delivery"):
        assert graph.order_not_drawn_note(drawn, adjustment, column) == ""


def test_the_backdoor_check_on_m_bias() -> None:
    m_bias = m_bias_graph()
    assert graph.is_valid_adjustment(m_bias, "X", [])
    assert not graph.is_valid_adjustment(m_bias, "X", ["M"])
    assert graph.is_valid_adjustment(m_bias, "X", ["M", "A"])
    assert graph.is_valid_adjustment(m_bias, "X", ["M", "B"])


def test_the_backdoor_check_on_the_research_graph() -> None:
    drawn = research_graph()
    assert graph.is_valid_adjustment(drawn, "B", ["A", "C"])
    assert not graph.is_valid_adjustment(drawn, "B", ["A"])
    assert not graph.is_valid_adjustment(drawn, "B", ["A", "C", "Ship"])


# --- The adjustment set ---------------------------------------------------------------------

def test_the_confounder_s_adjustment_set_is_the_confounder() -> None:
    confounded = graph_of(["C", "X", "Y"], [("C", "X"), ("C", "Y"), ("X", "Y")])
    found = graph.adjustment_set(confounded, "X", "x")
    assert found.why_not_estimable is None
    assert found.nodes == ["C"]
    assert found.minimal_nodes == ["C"]
    assert found.columns == ["c"]
    assert found.minimal_columns == ["c"]
    assert found.target_node == "Y"
    assert found.reaches_target


def test_the_mediator_s_adjustment_set_is_empty() -> None:
    mediated = graph_of(["X", "M", "Y"], [("X", "M"), ("M", "Y")])
    found = graph.adjustment_set(mediated, "X", "x")
    assert found.nodes == []
    assert found.minimal_nodes == []


def test_the_collider_is_left_out_of_the_adjustment_set() -> None:
    collider = graph_of(["X", "W", "K", "Y"], [("X", "K"), ("W", "K"), ("W", "Y"), ("X", "Y")])
    found = graph.adjustment_set(collider, "X", "x")
    assert "K" not in found.nodes
    assert found.minimal_nodes == []


def test_m_bias_s_o_set_is_the_Target_s_other_cause_and_its_minimal_set_is_empty() -> None:
    found = graph.adjustment_set(m_bias_graph(), "X", "x")
    assert found.nodes == ["B"]
    assert found.minimal_nodes == []
    assert "M" not in found.nodes


def test_a_chain_of_five_adjusts_for_nothing() -> None:
    chain = chain_of_five()
    for exposure in ["N1", "N2", "N3", "N4"]:
        found = graph.adjustment_set(chain, exposure, exposure.lower())
        assert found.nodes == []
        assert found.minimal_nodes == []
        assert found.why_not_estimable is None


def test_the_research_graph_s_o_sets_and_minimal_set() -> None:
    drawn = research_graph()
    assert graph.adjustment_set(drawn, "A", "a").nodes == ["C", "R"]
    found = graph.adjustment_set(drawn, "B", "b")
    assert found.nodes == ["C", "R", "A"]
    assert found.minimal_nodes == ["C", "A"]
    assert graph.is_valid_adjustment(drawn, "B", found.minimal_nodes)


def test_every_adjustment_set_found_passes_the_backdoor_check() -> None:
    for drawn in [research_graph(), m_bias_graph(), chain_of_five()]:
        for exposure in drawn.nodes[:-1]:
            found = graph.adjustment_set(drawn, exposure.name, exposure.exposures[0])
            assert graph.is_valid_adjustment(drawn, exposure.name, found.nodes)
            assert graph.is_valid_adjustment(drawn, exposure.name, found.minimal_nodes)
            assert set(found.minimal_nodes) <= set(found.nodes)


def test_an_exposure_with_no_path_to_the_Target_still_gets_a_set_and_says_so() -> None:
    no_path = graph_of(["C", "X", "Y"], [("C", "X"), ("C", "Y")])
    found = graph.adjustment_set(no_path, "X", "x")
    assert not found.reaches_target
    assert found.nodes == ["C"]
    (note,) = [note for note in found.notes if "no path" in note]
    # "Clearly away from 0", as the fix wave's decisions define it.
    assert ("an estimate whose interval leaves out 0 suggests the graph is missing a "
            "path") in note
    assert "clearly" not in note


# --- Columns from the exposure's own Node ---------------------------------------------------

def test_same_Node_columns_are_left_out_unless_recorded_before_the_exposure() -> None:
    picking = node("Picking", columns=["pick_hours", "items_picked", "picker_tenure"],
                   exposures=["pick_hours"], recorded_before_exposure=["picker_tenure"])
    context = node("Site", columns=["site_size", "site_age"])
    delivery = node("Delivery", columns=["days_late"])
    drawn = CausalGraph(version="causal-graph-1", nodes=[context, picking, delivery],
                        edges=[("Site", "Picking"), ("Site", "Delivery"),
                               ("Picking", "Delivery")])
    found = graph.adjustment_set(drawn, "Picking", "pick_hours")
    assert found.nodes == ["Site"]
    assert found.columns == ["site_size", "site_age", "picker_tenure"]
    assert found.minimal_columns == ["site_size", "site_age", "picker_tenure"]
    assert found.same_node_columns_left_out == ["items_picked"]
    assert found.notes == [
        '"Picking" also holds items_picked, beside pick_hours. causal-graph-1 doesn\'t mark '
        "it as recorded before pick_hours, so it is left out of the effect model rather than "
        "held fixed in it beside pick_hours: if pick_hours changed it, holding it fixed could "
        "hide part of how pick_hours affects the Target."]


def test_the_exposure_is_never_its_own_adjustment() -> None:
    picking = node("Picking", columns=["pick_hours", "picker_tenure"],
                   exposures=["pick_hours", "picker_tenure"],
                   recorded_before_exposure=["picker_tenure"])
    drawn = CausalGraph(version="causal-graph-1", nodes=[picking, node("Delivery")],
                        edges=[("Picking", "Delivery")])
    found = graph.adjustment_set(drawn, "Picking", "picker_tenure")
    assert "picker_tenure" not in found.columns
    assert found.same_node_columns_left_out == ["pick_hours"]


# --- A Node that can't be measured ----------------------------------------------------------

def test_an_unmeasured_confounder_means_the_effect_can_t_be_estimated() -> None:
    drawn = graph_of(["Market conditions", "Picking", "Delivery"],
                     [("Market conditions", "Picking"), ("Market conditions", "Delivery"),
                      ("Picking", "Delivery")],
                     unmeasured=("Market conditions",), version="causal-graph-4")
    found = graph.adjustment_set(drawn, "Picking", "picking")
    assert found.why_not_estimable is not None
    assert "can't be estimated" in found.why_not_estimable
    assert "Market conditions" in found.why_not_estimable
    assert "picking" in found.why_not_estimable
    assert "causal-graph-4" in found.why_not_estimable
    assert found.nodes == []
    assert found.columns == []


def test_a_measured_Node_can_stand_in_for_an_unmeasured_one() -> None:
    drawn = graph_of(["Market conditions", "Staffing", "Picking", "Delivery"],
                     [("Market conditions", "Staffing"), ("Staffing", "Picking"),
                      ("Market conditions", "Delivery"), ("Picking", "Delivery")],
                     unmeasured=("Market conditions",))
    found = graph.adjustment_set(drawn, "Picking", "picking")
    assert found.why_not_estimable is None
    assert found.nodes == ["Staffing"]
    assert found.minimal_nodes == ["Staffing"]
    assert any("Market conditions" in note for note in found.notes)


def test_an_unmeasured_Node_that_blocks_nothing_changes_nothing() -> None:
    drawn = graph_of(["Weather", "Picking", "Delivery"],
                     [("Weather", "Delivery"), ("Picking", "Delivery")],
                     unmeasured=("Weather",))
    found = graph.adjustment_set(drawn, "Picking", "picking")
    assert found.why_not_estimable is None
    assert found.nodes == []


def test_only_the_unmeasured_Nodes_that_block_are_named() -> None:
    drawn = graph_of(["Weather", "Market conditions", "Picking", "Delivery"],
                     [("Weather", "Delivery"), ("Market conditions", "Picking"),
                      ("Market conditions", "Delivery"), ("Picking", "Delivery")],
                     unmeasured=("Weather", "Market conditions"))
    found = graph.adjustment_set(drawn, "Picking", "picking")
    assert "Market conditions" in found.why_not_estimable
    assert "Weather" not in found.why_not_estimable


# --- What adjustment_set refuses ------------------------------------------------------------

def test_adjustment_set_refuses_an_exposure_not_in_its_Node() -> None:
    with pytest.raises(Refused, match="days_late"):
        graph.adjustment_set(chain_of_five(), "N2", "days_late")


def test_adjustment_set_refuses_a_Node_that_can_t_be_measured() -> None:
    drawn = graph_of(["Market conditions", "Delivery"], [("Market conditions", "Delivery")],
                     unmeasured=("Market conditions",))
    with pytest.raises(Refused, match="can't be measured"):
        graph.adjustment_set(drawn, "Market conditions", "market conditions")


def test_adjustment_set_refuses_an_exposure_in_the_Target_s_Node() -> None:
    with pytest.raises(Refused, match="Target"):
        graph.adjustment_set(chain_of_five(), "N5", "n5")


# --- The independences a graph implies ------------------------------------------------------

def test_a_chain_of_five_implies_one_independence_per_unjoined_pair() -> None:
    implied = graph.implied_independences(chain_of_five())
    assert [(each.first_node, each.second_node, each.given_nodes) for each in implied] == [
        ("N1", "N3", ["N2"]), ("N1", "N4", ["N3"]), ("N1", "N5", ["N4"]),
        ("N2", "N4", ["N1", "N3"]), ("N2", "N5", ["N1", "N4"]), ("N3", "N5", ["N2", "N4"])]
    assert all(each.why_not_testable is None for each in implied)


def test_every_implied_independence_holds_in_its_graph() -> None:
    for drawn in [research_graph(), m_bias_graph(), chain_of_five()]:
        for each in graph.implied_independences(drawn):
            assert graph.is_d_separated(drawn, [each.first_node], [each.second_node],
                                        each.given_nodes)


def test_a_graph_with_every_pair_joined_implies_nothing() -> None:
    confounded = graph_of(["C", "X", "Y"], [("C", "X"), ("C", "Y"), ("X", "Y")])
    assert graph.implied_independences(confounded) == []


def test_an_independence_that_needs_an_unmeasured_Node_says_it_can_t_be_tested() -> None:
    drawn = graph_of(["Market conditions", "Picking", "Delivery"],
                     [("Market conditions", "Picking"), ("Picking", "Delivery")],
                     unmeasured=("Market conditions",))
    [implied] = graph.implied_independences(drawn)
    assert (implied.first_node, implied.second_node) == ("Market conditions", "Delivery")
    assert "Market conditions" in implied.why_not_testable


# --- A loop, and the other drawings refused -------------------------------------------------

def test_a_loop_is_refused_and_named() -> None:
    looped = graph_of(["A", "B", "C", "Y"],
                      [("A", "B"), ("B", "C"), ("C", "A"), ("C", "Y")])
    with pytest.raises(Refused) as refused:
        graph.check_causal_graph(looped)
    message = str(refused.value)
    assert "loop" in message
    rotations = ["A → B → C → A", "B → C → A → B", "C → A → B → C"]
    assert any(rotation in message for rotation in rotations)


def test_an_edge_from_a_Node_to_itself_is_a_loop() -> None:
    looped = graph_of(["A", "Y"], [("A", "A"), ("A", "Y")])
    with pytest.raises(Refused, match="A → A"):
        graph.check_causal_graph(looped)


def test_every_function_refuses_a_graph_with_a_loop() -> None:
    looped = graph_of(["A", "B", "Y"], [("A", "B"), ("B", "A"), ("B", "Y")])
    with pytest.raises(Refused, match="loop"):
        graph.adjustment_set(looped, "A", "a")
    with pytest.raises(Refused, match="loop"):
        graph.implied_independences(looped)
    with pytest.raises(Refused, match="loop"):
        graph.is_d_separated(looped, ["A"], ["Y"], [])


@pytest.mark.parametrize(("drawn", "named"), [
    (CausalGraph(version="causal-graph-1", nodes=[], edges=[]), "no Node"),
    (graph_of(["A", "A", "Y"], [("A", "Y")]), "twice"),
    (graph_of(["A", "Y"], [("A", "Packing")]), "Packing"),
    (graph_of(["A", "Y"], [("A", "Y"), ("A", "Y")]), "twice"),
    (graph_of(["A", "Y"], [("A", "Y"), ("Y", "A")]), "last Node"),
    (graph_of(["A", "Y"], [("A", "Y")], unmeasured=("Y",)), "Target"),
    (graph_of(["A", "Y"], [("A", "Y")], version="graph-1"), "causal-graph-"),
])
def test_check_causal_graph_refuses_what_can_t_be_drawn(drawn: CausalGraph, named: str) -> None:
    with pytest.raises(Refused, match=named):
        graph.check_causal_graph(drawn)


def test_check_causal_graph_refuses_a_measured_Node_with_no_columns() -> None:
    drawn = CausalGraph(version="causal-graph-1",
                        nodes=[Node(name="Picking"), node("Delivery")],
                        edges=[("Picking", "Delivery")])
    with pytest.raises(Refused, match="Picking"):
        graph.check_causal_graph(drawn)


def test_check_causal_graph_refuses_an_unmeasured_Node_with_columns() -> None:
    market = node("Market conditions")
    market = dataclasses.replace(market, can_be_measured=False)
    drawn = CausalGraph(version="causal-graph-1", nodes=[market, node("Delivery")],
                        edges=[("Market conditions", "Delivery")])
    with pytest.raises(Refused, match="Market conditions"):
        graph.check_causal_graph(drawn)


@pytest.mark.parametrize("field", ["exposures", "recorded_before_exposure"])
def test_check_causal_graph_refuses_a_column_the_Node_does_not_hold(field: str) -> None:
    picking = node("Picking", columns=["pick_hours"])
    picking = dataclasses.replace(picking, **{field: ["days_late"]})
    drawn = CausalGraph(version="causal-graph-1", nodes=[picking, node("Delivery")],
                        edges=[("Picking", "Delivery")])
    with pytest.raises(Refused, match="days_late"):
        graph.check_causal_graph(drawn)


def naming_events(*columns: str, unit_key: str | None = "order_id") -> CausalGraph:
    """Picking into Delivery, Picking naming `columns`, each an exposure."""
    picking = node("Picking", columns=list(columns), exposures=list(columns), unit_key=unit_key)
    return CausalGraph(version="causal-graph-1", nodes=[picking, node("Delivery")],
                       edges=[("Picking", "Delivery")])


@pytest.mark.parametrize("listed_in", ["exposures", "columns"])
def test_a_Node_naming_both_its_count_and_whether_it_happened_is_refused(
        listed_in: str) -> None:
    drawn = naming_events("Picking: count", "Picking: happened")
    if listed_in == "columns":
        # Only one is an exposure: the other is still the same exposure told another way.
        picking = dataclasses.replace(drawn.nodes[0], exposures=["Picking: count"])
        drawn = dataclasses.replace(drawn, nodes=[picking, drawn.nodes[1]])
    with pytest.raises(Refused) as refused:
        graph.check_causal_graph(drawn)
    for named in ("causal-graph-1", '"Picking"', "Picking: count", "Picking: happened"):
        assert named in str(refused.value)


@pytest.mark.parametrize("made", ["Picking: count", "Picking: happened",
                                  "Picking: duration in hours"])
def test_a_column_made_from_events_needs_a_Unit_key(made: str) -> None:
    graph.check_causal_graph(naming_events("pick_start", "pick_end", made))
    with pytest.raises(Refused, match="Unit key"):
        graph.check_causal_graph(naming_events("pick_start", "pick_end", made, unit_key=None))


def test_the_Target_s_Node_can_t_name_a_column_made_from_its_events() -> None:
    delivery = node("Delivery", columns=["days_late", "Delivery: count"], exposures=[])
    drawn = CausalGraph(version="causal-graph-1", nodes=[node("Picking"), delivery],
                        edges=[("Picking", "Delivery")])
    with pytest.raises(Refused, match="Delivery: count"):
        graph.check_causal_graph(drawn)


def test_one_Node_holding_the_Target_is_a_graph() -> None:
    graph.check_causal_graph(graph_of(["Delivery"], []))
    assert graph.implied_independences(graph_of(["Delivery"], [])) == []


# --- The graph's file -----------------------------------------------------------------------

def a_drawn_graph() -> CausalGraph:
    """A three-Node graph with a keyless Node, a Node that can't be measured, two exposures
    and a column recorded before them."""
    staffing = node("Staffing", unit_key=None, columns=["pickers_on_shift"])
    market = node("Market conditions", can_be_measured=False)
    picking = node("Picking", columns=["pick_hours", "items_picked", "picker_tenure"],
                   exposures=["pick_hours", "items_picked"],
                   recorded_before_exposure=["picker_tenure"])
    delivery = node("Delivery", columns=["days_late"])
    delivery.datasets.append(AttachedDataset(dataset="clean-returns-2", columns=["returned"],
                                             unit_key="order_id"))
    delivery = dataclasses.replace(delivery, notes="The Target is days_late.")
    return CausalGraph(version="causal-graph-2",
                       nodes=[staffing, market, picking, delivery],
                       edges=[("Staffing", "Picking"), ("Market conditions", "Delivery"),
                              ("Picking", "Delivery")],
                       notes="Drawn with the operations team.")


def test_a_graph_written_reads_back_the_same(tmp_path: Path) -> None:
    drawn = a_drawn_graph()
    graph.write_causal_graph(drawn, tmp_path)
    assert (tmp_path / "causal-graph-2.json").is_file()
    assert graph.read_causal_graph(tmp_path, "causal-graph-2") == drawn


def test_the_graph_s_file_is_plain_indented_JSON_in_a_fixed_order(tmp_path: Path) -> None:
    graph.write_causal_graph(a_drawn_graph(), tmp_path)
    text = (tmp_path / "causal-graph-2.json").read_text(encoding="utf-8")
    values = json.loads(text)
    assert text == json.dumps(values, indent=2, ensure_ascii=False) + "\n"
    assert list(values) == ["nodes", "edges", "notes"]
    assert list(values["nodes"][2]) == ["name", "can_be_measured", "datasets", "exposures",
                                        "recorded_before_exposure", "notes"]
    assert list(values["nodes"][2]["datasets"][0]) == ["dataset", "columns", "unit_key"]
    assert values["edges"][0] == {"cause": "Staffing", "effect": "Picking"}
    assert values["nodes"][0]["datasets"][0]["unit_key"] is None


def test_a_graph_s_version_is_never_overwritten(tmp_path: Path) -> None:
    graph.write_causal_graph(a_drawn_graph(), tmp_path)
    with pytest.raises(Refused, match="causal-graph-2"):
        graph.write_causal_graph(a_drawn_graph(), tmp_path)


def test_a_graph_with_a_loop_is_never_written(tmp_path: Path) -> None:
    looped = graph_of(["A", "B", "Y"], [("A", "B"), ("B", "A"), ("B", "Y")])
    with pytest.raises(Refused, match="loop"):
        graph.write_causal_graph(looped, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_a_graph_s_file_with_a_loop_is_refused_as_read(tmp_path: Path) -> None:
    graph.write_causal_graph(graph_of(["A", "B", "Y"], [("A", "B"), ("B", "Y")]), tmp_path)
    path = tmp_path / "causal-graph-1.json"
    values = json.loads(path.read_text(encoding="utf-8"))
    values["edges"].append({"cause": "B", "effect": "A"})
    path.write_text(json.dumps(values, indent=2), encoding="utf-8")
    with pytest.raises(Refused, match="A → B → A|B → A → B"):
        graph.read_causal_graph(tmp_path, "causal-graph-1")


def test_reading_a_version_the_Study_does_not_hold_is_refused(tmp_path: Path) -> None:
    with pytest.raises(Refused, match="causal-graph-7"):
        graph.read_causal_graph(tmp_path, "causal-graph-7")


def test_reading_a_graph_s_file_that_is_not_JSON_is_refused(tmp_path: Path) -> None:
    (tmp_path / "causal-graph-1.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(Refused, match="causal-graph-1"):
        graph.read_causal_graph(tmp_path, "causal-graph-1")


@pytest.mark.parametrize("broken", [
    [],
    {"nodes": [], "edges": []},
    {"nodes": "Picking", "edges": [], "notes": ""},
    {"nodes": [{"name": "Delivery"}], "edges": [], "notes": ""},
    {"nodes": [], "edges": [["A", "B"]], "notes": ""},
])
def test_reading_a_graph_s_file_of_the_wrong_shape_is_refused(tmp_path: Path,
                                                              broken: object) -> None:
    (tmp_path / "causal-graph-1.json").write_text(json.dumps(broken), encoding="utf-8")
    with pytest.raises(Refused, match="causal-graph-1"):
        graph.read_causal_graph(tmp_path, "causal-graph-1")


# --- A Calendar Node, proposed and never added ----------------------------------------------

def test_a_keyless_Node_brings_a_Calendar_Node_proposal() -> None:
    drawn = a_drawn_graph()
    [proposal] = graph.calendar_node_proposals(drawn)
    assert proposal.id == "calendar_node:causal-graph-2"
    assert proposal.change["node"] == "Calendar"
    assert proposal.change["measures"] == ["trend", "time of year", "weekday"]
    assert proposal.change["edges"] == [{"cause": "Calendar", "effect": "Staffing"},
                                        {"cause": "Calendar", "effect": "Delivery"}]
    assert "Staffing" in proposal.evidence
    assert "Calendar" not in [each.name for each in drawn.nodes]


def test_no_Calendar_Node_is_proposed_without_a_keyless_Node() -> None:
    assert graph.calendar_node_proposals(chain_of_five()) == []


def test_no_Calendar_Node_is_proposed_when_one_is_drawn() -> None:
    drawn = a_drawn_graph()
    drawn.nodes.insert(0, node("Calendar", unit_key=None, columns=["week_of_year"]))
    drawn.edges.append(("Calendar", "Staffing"))
    assert graph.calendar_node_proposals(drawn) == []


# --- Nodes matched across graphs by name ----------------------------------------------------

def test_Nodes_are_matched_across_graphs_by_name_never_composed() -> None:
    first = graph_of(["Picking", "Packing", "Delivery"],
                     [("Picking", "Packing"), ("Packing", "Delivery")],
                     version="causal-graph-1")
    second = graph_of(["Staffing", "Picking", "Delivery"],
                      [("Staffing", "Picking"), ("Picking", "Delivery")],
                      version="causal-graph-3")
    matched = graph.nodes_matched_by_name([first, second])
    assert matched == {"Picking": ["causal-graph-1", "causal-graph-3"],
                       "Packing": ["causal-graph-1"],
                       "Delivery": ["causal-graph-1", "causal-graph-3"],
                       "Staffing": ["causal-graph-3"]}
    assert [each.name for each in first.nodes] == ["Picking", "Packing", "Delivery"]


def test_node_named_finds_a_Node_or_refuses() -> None:
    drawn = chain_of_five()
    assert graph.node_named(drawn, "N3").name == "N3"
    with pytest.raises(Refused, match="Packing"):
        graph.node_named(drawn, "Packing")
