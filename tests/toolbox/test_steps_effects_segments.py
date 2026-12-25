"""Which Segments effects estimates within, read from each Causal graph (0.5's ticket 86).

One synthetic Study of orders baked in an oven, one row per order. The oven's `temperature`
changes nothing about `scrap`. It and `humidity`, which isn't measured, both cause rework, and
humidity causes scrap, so within `reworked` orders temperature looks as if it changed scrap.
`wrap`, a packing setting that follows rework, changes nothing either. Each Grouping column sits
at a Node with its own answer: `site` before every exposure, `reworked` after temperature in the
true graph, `mode` at temperature's own Node, and `grade` at the Target's.

The steps are called as the runner calls them, on graphs that differ in where they draw rework.
"""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import test_steps_effects as effects_study
from eda_helper import run_file, steps_effects, wording
from eda_helper.effects_models import EVERY_UNIT
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph
from eda_helper.intervals import benjamini_hochberg_adjusted
from eda_helper.records import StepInputs, StepResult

SEED = 86
ORDERS = 5_000
DATASET = "clean-orders-1"
# The graph the data were made from: the oven and humidity cause rework.
AFTER = "causal-graph-1"
# A graph that disagrees: rework comes before the oven.
BEFORE = "causal-graph-2"
# Neither comes before the other: something not measured causes both the oven and rework, and
# humidity causes rework and scrap, so holding rework opens a route between the two. It draws no
# path from packing to the Target.
COLLIDER = "causal-graph-3"
# The true graph, as the search would have proposed it.
SEARCHED = "causal-graph-4"
# The true graph with temperature its one exposure, so `reworked` and `grade` leave it no
# Segment.
TEMPERATURE_ONLY = "causal-graph-5"
GROUPING = ["site", "reworked", "mode", "grade"]
TYPES = {"order_id": {"type": "identifier"}, "ordered_at": effects_study.TIMESTAMP,
         "site": {"type": "categorical"}, "temperature": {"type": "numeric"},
         "mode": {"type": "categorical"}, "reworked": {"type": "categorical"},
         "wrap": {"type": "numeric"}, "inspected_at": effects_study.TIMESTAMP,
         "scrap": {"type": "numeric"}, "grade": {"type": "categorical"}}
COLUMNS = {"plant": ["ordered_at", "site"], "oven": ["temperature", "mode"],
           "rework": ["reworked"], "packing": ["wrap"],
           "inspection": ["inspected_at", "scrap", "grade"]}
# The words a refusal gives where the drawn graph leads from the exposure to the column.
COMES_BEFORE = "comes before"


# --- The synthetic Study ---------------------------------------------------------------------


def orders_table() -> pd.DataFrame:
    """The orders' Raw data, every value a string, with each row's part of the Split."""
    rng = np.random.default_rng(SEED)
    temperature = rng.normal(0.0, 1.0, ORDERS)
    humidity = rng.normal(0.0, 1.0, ORDERS)
    reworked = temperature + humidity + rng.normal(0.0, 0.5, ORDERS) > 0
    scrap = 10.0 + humidity + rng.normal(0.0, 0.5, ORDERS)
    ordered_at = pd.Series(pd.Timestamp("2024-01-01")
                           + pd.to_timedelta(np.arange(ORDERS) * 3600, "s"))
    text = "%Y-%m-%d %H:%M:%S"
    return pd.DataFrame({
        "order_id": [f"O{number:05d}" for number in range(ORDERS)],
        "ordered_at": ordered_at.dt.strftime(text),
        "site": rng.choice(["north", "south"], ORDERS),
        "temperature": [f"{value:.4f}" for value in 200.0 + 10.0 * temperature],
        "mode": np.where(temperature + rng.normal(0.0, 1.0, ORDERS) > 0, "fan", "still"),
        "reworked": np.where(reworked, "yes", "no"),
        "wrap": [f"{value:.4f}" for value in 5.0 + reworked + rng.normal(0.0, 1.0, ORDERS)],
        "inspected_at": (ordered_at + pd.Timedelta(days=2)).dt.strftime(text),
        "scrap": [f"{value:.4f}" for value in scrap],
        "grade": np.where(scrap > 10.0, "second", "first"),
        "part": rng.choice(["training", "validation", "confirmation"], ORDERS,
                           p=[0.6, 0.2, 0.2])})


def drawn_graph(version: str, order: list[str], edges: list[tuple[str, str]], *,
                exposures: dict[str, str] | None = None, notes: str = "") -> CausalGraph:
    """A graph of the Nodes `order` names; one with no columns here can't be measured."""
    if exposures is None:
        exposures = {"oven": "temperature", "packing": "wrap"}
    nodes = []
    for name in order:
        if name not in COLUMNS:
            nodes.append(Node(name=name, can_be_measured=False))
            continue
        exposed = [exposures[name]] if name in exposures else []
        nodes.append(Node(name=name, exposures=exposed, datasets=[AttachedDataset(
            dataset=DATASET, columns=COLUMNS[name], unit_key="order_id")]))
    return CausalGraph(version=version, nodes=nodes, edges=edges, notes=notes)


def graphs_of_the_study() -> list[CausalGraph]:
    """Every graph the tests read, over the same data."""
    order = ["plant", "oven", "humidity", "rework", "packing", "inspection"]
    after = [("plant", "oven"), ("plant", "inspection"), ("oven", "rework"),
             ("humidity", "rework"), ("humidity", "inspection"), ("rework", "packing"),
             ("packing", "inspection")]
    before = [("plant", "oven"), ("plant", "inspection"), ("humidity", "rework"),
              ("humidity", "inspection"), ("rework", "oven"), ("rework", "packing"),
              ("oven", "inspection"), ("packing", "inspection")]
    collider = [("supplier", "oven"), ("supplier", "rework"), ("humidity", "rework"),
                ("humidity", "inspection"), ("plant", "inspection"), ("oven", "inspection")]
    return [
        drawn_graph(AFTER, order, after),
        drawn_graph(BEFORE, ["plant", "humidity", "rework", "oven", "packing", "inspection"],
                    before),
        drawn_graph(COLLIDER, ["plant", "supplier", "humidity", "rework", "oven", "packing",
                               "inspection"], collider),
        drawn_graph(SEARCHED, order, after, notes=steps_effects.SEARCHED_GRAPH_NOTES),
        drawn_graph(TEMPERATURE_ONLY, order, after, exposures={"oven": "temperature"})]


def make_study(folder: Path) -> Path:
    """The Study: its one Clean dataset and every graph."""
    eh.new_study(folder)
    effects_study.write_clean_dataset(folder, DATASET, orders_table(), TYPES, "order_id")
    for graph in graphs_of_the_study():
        write_causal_graph(graph, folder)
    return folder


def name_the_run(content: dict[str, object], versions: list[str],
                 grouping: list[str]) -> None:
    """An effects run on scrap under the graphs `versions`, with the Grouping columns
    `grouping`."""
    content["objective"]["question"] = "Do the oven and the wrap change scrap?"
    content["objective"]["targets"] = [{"target": "scrap", "notes": "",
                                        "predictors": ["temperature", "wrap"]}]
    content["inputs"]["clean_datasets"] = [DATASET]
    content["inputs"]["causal_graphs"] = versions
    content["columns"]["grouping_columns"] = grouping
    content["effects"]["outcome_time_column"] = "inspected_at"


def run_content(versions: list[str], grouping: list[str]) -> dict[str, object]:
    """The Run file `name_the_run` fills."""
    content = run_file.starting_run_file("effects")
    name_the_run(content, versions, grouping)
    return content


def results_through_node_effects(folder: Path, content: dict[str, object]
                                 ) -> dict[str, StepResult]:
    """The steps node_effects reads, and node_effects, each called as the runner calls it."""
    earlier = {"run_plan_proposal": steps_effects.run_plan_proposal(
        StepInputs(run_file=content, earlier={}, study_folder=folder))}
    earlier["graphs_and_units"] = steps_effects.graphs_and_units(effects_study.piece_inputs(
        content, ("objective", "inputs", "links", "effects"), earlier, folder))
    earlier["node_effects"] = steps_effects.node_effects(effects_study.piece_inputs(
        content, ("objective", "effects"), earlier, folder))
    return earlier


@dataclasses.dataclass
class Estimated:
    """The Study's folder, the steps' results, and node_effects' and confirmation's tables."""

    folder: Path
    results: dict[str, StepResult]
    effects: pd.DataFrame
    confirmed: pd.DataFrame


@pytest.fixture(scope="module")
def estimated(tmp_path_factory: pytest.TempPathFactory) -> Estimated:
    folder = make_study(tmp_path_factory.mktemp("effects-segments") / "study")
    content = run_content([AFTER, BEFORE, COLLIDER, SEARCHED], GROUPING)
    results = results_through_node_effects(folder, content)
    results["confirmation"] = steps_effects.confirmation(effects_study.piece_inputs(
        content, ("objective",), results, folder))
    return Estimated(
        folder=folder, results=results,
        effects=effects_study.artifact_of(results["node_effects"],
                                          f"{steps_effects.NODE_EFFECTS_ID}-scrap"),
        confirmed=effects_study.artifact_of(results["confirmation"],
                                            f"{steps_effects.CONFIRMATION_ID}-scrap"))


def within(table: pd.DataFrame, graph: str, exposure: str, column: str) -> pd.DataFrame:
    """The rows of `table` on `exposure` within `column`'s levels under `graph`: one or more,
    whether each level has its row or a refused column has one for them all."""
    rows = table[(table["graph"] == graph) & (table["exposure"] == exposure)
                 & table["segment"].str.startswith(column)]
    assert len(rows), f"nothing says what became of {exposure} within {column} under {graph}"
    return rows


def refused_reason(table: pd.DataFrame, graph: str, exposure: str, column: str) -> str:
    """Why `exposure` has no estimate within `column` under `graph`, after checking that it has
    none and that one reason, naming both, is given."""
    rows = within(table, graph, exposure, column)
    assert rows["estimate"].isna().all(), rows[["segment", "estimate"]]
    assert rows["p_value"].isna().all()
    (reason,) = set(rows["note"])
    assert re.search(rf"\b{exposure}\b", reason), reason
    assert re.search(rf"\b{column}\b", reason), reason
    return reason


def assert_estimated(table: pd.DataFrame, graph: str, exposure: str, column: str) -> None:
    """Check that `exposure` has an estimate in both of `column`'s levels under `graph`."""
    rows = within(table, graph, exposure, column)
    assert len(rows) == 2
    assert set(rows["note"]) == {""}
    assert rows["estimate"].notna().all()


# --- What the graph allows -------------------------------------------------------------------


def test_no_effect_is_estimated_within_a_column_the_exposure_leads_to(
        estimated: Estimated) -> None:
    every = effects_study.one_row(estimated.effects, graph=AFTER, exposure="temperature",
                                  segment=EVERY_UNIT)
    assert every["low"] < 0 < every["high"]
    reason = refused_reason(estimated.effects, AFTER, "temperature", "reworked")
    assert COMES_BEFORE in reason


def test_a_column_before_the_exposure_is_estimated_within(estimated: Estimated) -> None:
    for graph in (AFTER, BEFORE, COLLIDER):
        for exposure in ("temperature", "wrap"):
            assert_estimated(estimated.effects, graph, exposure, "site")


def test_one_column_is_refused_for_one_exposure_and_allowed_for_another(
        estimated: Estimated) -> None:
    refused_reason(estimated.effects, AFTER, "temperature", "reworked")
    assert_estimated(estimated.effects, AFTER, "wrap", "reworked")


def test_two_graphs_that_disagree_each_decide_for_themselves(estimated: Estimated) -> None:
    refused_reason(estimated.effects, AFTER, "temperature", "reworked")
    assert_estimated(estimated.effects, BEFORE, "temperature", "reworked")


def test_a_column_that_opens_a_route_is_refused_without_saying_the_exposure_comes_first(
        estimated: Estimated) -> None:
    reason = refused_reason(estimated.effects, COLLIDER, "temperature", "reworked")
    assert COMES_BEFORE not in reason
    # It names what lies behind each of the two.
    assert "supplier" in reason
    assert "humidity" in reason
    assert_estimated(estimated.effects, COLLIDER, "wrap", "reworked")


def test_a_column_at_the_exposure_s_own_node_is_estimated_and_says_the_order_isn_t_drawn(
        estimated: Estimated) -> None:
    def said(exposure: str, column: str) -> list[int]:
        rows = within(estimated.effects, AFTER, exposure, column)
        return [len([sentence for sentence in wording.SENTENCE_END.split(text)
                     if "came first" in sentence and column in sentence
                     and exposure in sentence]) for text in rows["sentences"]]

    assert_estimated(estimated.effects, AFTER, "temperature", "mode")
    assert said("temperature", "mode") == [1, 1]
    # The graph does say which came first of these.
    assert said("wrap", "mode") == [0, 0]
    assert said("temperature", "site") == [0, 0]
    # An estimate said to be one that could mislead isn't also said to be fair.
    for text in within(estimated.effects, AFTER, "temperature", "mode")["sentences"]:
        assert "still fair" not in text


def test_an_exposure_whose_interval_holds_0_is_not_said_to_change_the_target(
        estimated: Estimated) -> None:
    rows = within(estimated.effects, AFTER, "temperature", "mode")
    unclear = rows[(rows["low"] < 0) & (rows["high"] > 0)]
    # Temperature changes nothing about scrap.
    assert len(unclear)
    for claim in unclear["claim"]:
        assert "changes scrap by" not in claim


def test_no_effect_is_estimated_within_a_column_of_the_target_s_node(
        estimated: Estimated) -> None:
    for graph in (AFTER, BEFORE):
        for exposure in ("temperature", "wrap"):
            assert COMES_BEFORE in refused_reason(estimated.effects, graph, exposure, "grade")
    # With no path drawn from the exposure to the Target, neither comes before the other.
    assert COMES_BEFORE not in refused_reason(estimated.effects, COLLIDER, "wrap", "grade")


# --- What follows from a refusal -------------------------------------------------------------


def test_a_refused_segment_is_no_test_and_leaves_the_family(estimated: Estimated) -> None:
    refused_reason(estimated.effects, AFTER, "temperature", "reworked")
    made = estimated.effects[estimated.effects["note"] == ""]
    assert made["adjusted_p_value"].tolist() == pytest.approx(
        benjamini_hochberg_adjusted(made["p_value"].tolist()))
    result = estimated.results["node_effects"]
    # The pairs tried for a dependence have a table and a family of their own.
    effects_id = f"{steps_effects.NODE_EFFECTS_ID}-scrap"
    on_scrap = [entry for entry in result.ledger_entries if entry.artifact_id == effects_id]
    assert len(on_scrap) == len(made)
    assert len([claim for claim in result.claims if effects_id in claim.citations]) == len(made)


def test_the_confirmation_step_estimates_within_no_refused_segment(
        estimated: Estimated) -> None:
    refused = [(AFTER, "temperature", "reworked"), (AFTER, "temperature", "grade"),
               (SEARCHED, "temperature", "reworked"), (SEARCHED, "wrap", "grade")]
    table = estimated.confirmed
    for graph, exposure, column in refused:
        rows = table[(table["graph"] == graph) & (table["exposure"] == exposure)]
        assert effects_study.one_row(rows, segment=EVERY_UNIT)["note"] == ""
        assert rows.loc[rows["segment"].str.startswith(column), "estimate"].isna().all()


def test_every_reason_and_sentence_passes_the_banned_wording_check(
        estimated: Estimated) -> None:
    # The Report shows a reason that fails this only as a pointer to the Data packet.
    refused_reason(estimated.effects, AFTER, "temperature", "reworked")
    for text in [*estimated.effects["note"], *estimated.effects["sentences"]]:
        assert wording.banned_phrases_in(text, is_effects=True, inside_conditional=False) == []


# --- The Run plan ----------------------------------------------------------------------------


def plan_sentences(folder: Path, versions: list[str], grouping: list[str]) -> list[str]:
    """Each sentence of the Run plan's evidence and warnings."""
    (proposal,) = [found for found in steps_effects.run_plan_proposal(StepInputs(
        run_file=run_content(versions, grouping), earlier={}, study_folder=folder)).proposals
        if found.id == run_file.RUN_PLAN_ID]
    return [sentence for text in [proposal.evidence, *proposal.warn]
            for sentence in wording.SENTENCE_END.split(text)]


def planned_model_fits(folder: Path, versions: list[str], column: str) -> float:
    """The model fits the Run plan counts for scrap within `column`'s Segments."""
    result = steps_effects.run_plan_proposal(StepInputs(
        run_file=run_content(versions, [column]), earlier={}, study_folder=folder))
    (sections,) = [artifact.data.set_index("section") for artifact in result.artifacts
                   if "model_fits" in getattr(artifact.data, "columns", [])]
    return sections.loc[f"scrap by {column}", "model_fits"]


def naming(sentences: list[str], *names: str) -> list[str]:
    """The sentences that hold every one of `names`, each as a whole word."""
    return [sentence for sentence in sentences
            if all(re.search(rf"\b{re.escape(name)}\b", sentence) for name in names)]


def test_the_run_plan_says_which_segments_won_t_be_estimated(estimated: Estimated) -> None:
    said = plan_sentences(estimated.folder, [AFTER], ["site", "reworked"])
    assert naming(said, "temperature", "reworked", AFTER)
    assert not naming(said, "temperature", "site", AFTER)
    allowed = plan_sentences(estimated.folder, [BEFORE], ["site", "reworked"])
    assert not naming(allowed, "temperature", "reworked", BEFORE)
    assert not any("the groups of" in sentence for sentence in said)


def test_the_run_plan_says_once_what_two_graphs_both_rule_out(estimated: Estimated) -> None:
    said = plan_sentences(estimated.folder, [AFTER, TEMPERATURE_ONLY], ["reworked"])
    [sentence] = naming(said, "temperature", "reworked")
    assert naming([sentence], AFTER, TEMPERATURE_ONLY)


def test_the_run_plan_gives_each_refused_column_its_own_reason_once(
        estimated: Estimated) -> None:
    said = plan_sentences(estimated.folder, [AFTER, COLLIDER], ["reworked"])
    [changed] = naming(said, "temperature", "reworked", AFTER)
    assert "may change" in changed
    [opened] = naming(said, "temperature", "reworked", COLLIDER)
    assert "through other Nodes" in opened
    assert "may change" not in opened
    for reason in ("may change a column", "through other Nodes"):
        assert sum(reason in sentence for sentence in said) == 1


def test_the_run_plan_promises_no_segment_under_a_graph_the_search_found(
        estimated: Estimated) -> None:
    said = plan_sentences(estimated.folder, [SEARCHED], ["site", "reworked"])
    assert any("Segment" in sentence for sentence in naming(said, SEARCHED)), said
    # None is estimated, so no column is singled out as one that won't be.
    assert not naming(said, "temperature", "reworked", SEARCHED)
    assert planned_model_fits(estimated.folder, [SEARCHED], "site") == 0


def test_the_run_plan_counts_no_model_for_a_column_every_exposure_is_refused(
        estimated: Estimated) -> None:
    assert planned_model_fits(estimated.folder, [AFTER], "site") == 2
    assert planned_model_fits(estimated.folder, [AFTER], "grade") == 0


# --- Columns made from a Node's events -------------------------------------------------------


@pytest.mark.parametrize("is_named", [True, False])
def test_a_column_made_from_events_makes_a_segment_only_where_a_node_names_it(
        tmp_path: Path, is_named: bool) -> None:
    folder = effects_study.make_events_study(tmp_path / "study")
    made = effects_study.EVENT_EXPOSURES["Rework"]
    named = made if is_named else "Rework: count"
    version = "causal-graph-2"
    write_causal_graph(effects_study.events_graph(version, {"Rework": ["reworked_at", named]}),
                       folder)
    content = run_file.starting_run_file("effects")
    effects_study.name_the_events_run(content)
    content["inputs"]["causal_graphs"] = [version]
    content["columns"]["grouping_columns"] = [made]
    results = results_through_node_effects(folder, content)
    table = effects_study.artifact_of(results["node_effects"],
                                      f"{steps_effects.NODE_EFFECTS_ID}-delivery_days")
    segments = set(table["segment"]) - {EVERY_UNIT}
    assert bool(segments) == is_named
    assert all(segment.startswith(made) for segment in segments)
