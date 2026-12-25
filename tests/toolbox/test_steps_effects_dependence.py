"""Whether an effect depends on another Node's column, as the effects steps test it (0.6's
ticket 28).

One synthetic Study of orders, one row per order, each Node with its own time: the supplier's
`grade` and `moisture`, the oven's `temperature` (the one exposure), the packing's `wrap`, which
follows temperature, and the inspection's `scrap` and `weight`. A `line` set up before the oven,
with no arrow, holds `speed`. Temperature changes scrap for grade B only. Nothing about weight
depends on anything. The steps are called as the runner calls them.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import test_steps_effects as effects_study
import test_steps_effects_segments as segments_study
from eda_helper import run_file, steps_effects, wording
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph
from eda_helper.intervals import benjamini_hochberg_adjusted
from eda_helper.records import StepResult

# A sample in which chance alone brings no other pair near the level.
SEED = 30
ORDERS = 5_000
DATASET = "clean-orders-1"
VERSION = "causal-graph-1"
TARGETS = ["scrap", "weight"]
# How much steeper temperature's effect on scrap is for grade B: from nothing to this.
SLOPE_FOR_B = 1.0
# Each Node's time, in hours after the order was received, and its columns.
NODES = {"supplier": ("received_at", 0, ["grade", "moisture"]),
         "line": ("set_up_at", 1, ["speed"]), "oven": ("baked_at", 2, ["temperature"]),
         "packing": ("packed_at", 3, ["wrap"]), "inspection": ("inspected_at", 4, TARGETS)}
EDGES = [("supplier", "oven"), ("supplier", "inspection"), ("oven", "packing"),
         ("oven", "inspection"), ("packing", "inspection")]
# What is tested on each Target: `wrap` can't modify temperature's effect, so the two swap.
PAIRS_TESTED = {("temperature", "grade"), ("temperature", "moisture"),
                ("temperature", "speed"), ("wrap", "temperature")}


def make_study(folder: Path) -> Path:
    """The Study: its one Clean dataset, every value a string, and its one Causal graph."""
    rng = np.random.default_rng(SEED)
    is_b = rng.random(ORDERS) < 0.5
    moisture, speed, noise, other = rng.normal(0.0, 1.0, (4, ORDERS))
    temperature = 0.6 * moisture + rng.normal(0.0, 0.8, ORDERS)
    wrap = 0.5 * temperature + rng.normal(0.0, 1.0, ORDERS)
    numbers = {"moisture": moisture, "speed": speed, "temperature": temperature, "wrap": wrap,
               "scrap": SLOPE_FOR_B * temperature * is_b + 0.3 * moisture + noise,
               "weight": 0.5 * temperature + 0.3 * moisture + 0.3 * is_b + other}
    raw = {name: [f"{value:.4f}" for value in values] for name, values in numbers.items()}
    types = {name: {"type": "numeric"} for name in numbers} | {
        "grade": {"type": "categorical"}, "order_id": {"type": "identifier"}}
    received = pd.Series(pd.date_range("2024-01-01", periods=ORDERS, freq="h"))
    for time_column, hours, _ in NODES.values():
        raw[time_column] = (received + pd.Timedelta(hours=hours)).dt.strftime(
            effects_study.TIMESTAMP["format"])
        types[time_column] = effects_study.TIMESTAMP
    raw |= {"order_id": [f"O{number:05d}" for number in range(ORDERS)],
            "grade": np.where(is_b, "B", "A"),
            "part": rng.choice(["training", "validation", "confirmation"], ORDERS,
                               p=[0.6, 0.2, 0.2])}
    eh.new_study(folder)
    effects_study.write_clean_dataset(folder, DATASET, pd.DataFrame(raw), types, "order_id")
    nodes = [Node(name=name, exposures=["temperature"] if name == "oven" else [],
                  datasets=[AttachedDataset(dataset=DATASET, columns=[time_column, *columns],
                                            unit_key="order_id")])
             for name, (time_column, _, columns) in NODES.items()]
    write_causal_graph(CausalGraph(version=VERSION, nodes=nodes, edges=EDGES), folder)
    return folder


def name_the_run(content: dict[str, object]) -> None:
    """An effects run on scrap and weight under the Study's graph."""
    content["objective"]["question"] = "Does temperature's effect depend on the supplier?"
    content["objective"]["targets"] = [
        {"target": target, "notes": "", "predictors": ["temperature", "grade"]}
        for target in TARGETS]
    content["inputs"]["clean_datasets"] = [DATASET]
    content["inputs"]["causal_graphs"] = [VERSION]
    content["effects"]["outcome_time_column"] = "inspected_at"


@dataclasses.dataclass
class Dependence:
    """The scrap piece's results, and its tables of pairs tried and of finds made again."""

    results: dict[str, StepResult]
    pairs: pd.DataFrame
    confirmed: pd.DataFrame


@pytest.fixture(scope="module")
def dependence(tmp_path_factory: pytest.TempPathFactory) -> Dependence:
    folder = make_study(tmp_path_factory.mktemp("effects-dependence") / "study")
    content = run_file.starting_run_file("effects")
    name_the_run(content)
    results = segments_study.results_through_node_effects(folder, content)
    results["confirmation"] = steps_effects.confirmation(effects_study.piece_inputs(
        content, ("objective",), results, folder))
    return Dependence(
        results=results,
        pairs=effects_study.artifact_of(results["node_effects"],
                                        f"{steps_effects.DEPENDENCE_ID}-scrap"),
        confirmed=effects_study.artifact_of(
            results["confirmation"], f"{steps_effects.DEPENDENCE_CONFIRMATION_ID}-scrap"))


def pairs_in(table: pd.DataFrame) -> set[tuple[str, str]]:
    """The (exposure, modifier) of each row of `table`."""
    return set(zip(table["exposure"], table["modifier"], strict=True))


def test_every_pair_the_graph_and_the_times_allow_is_tried(dependence: Dependence) -> None:
    pairs = dependence.pairs
    assert pairs_in(pairs[pairs["note"] == ""]) == PAIRS_TESTED
    refused = effects_study.one_row(pairs, exposure="temperature", modifier="wrap")
    assert "wrap" in refused["note"]
    assert np.isnan(refused["p_value"])


def test_the_planted_dependence_is_the_one_find(dependence: Dependence) -> None:
    pairs = dependence.pairs
    assert pairs_in(pairs[pairs["found"]]) == {("temperature", "grade")}


def test_the_pairs_are_a_family_of_their_own_beside_the_effects(dependence: Dependence) -> None:
    tried = dependence.pairs[dependence.pairs["note"] == ""]
    effects = effects_study.artifact_of(dependence.results["node_effects"],
                                        f"{steps_effects.NODE_EFFECTS_ID}-scrap")
    made = effects[effects["note"] == ""]
    for family in (tried, made):
        assert family["adjusted_p_value"].tolist() == pytest.approx(
            benjamini_hochberg_adjusted(family["p_value"].tolist()))


def test_every_pair_tried_is_in_the_test_ledger(dependence: Dependence) -> None:
    entries = [entry for entry in dependence.results["node_effects"].ledger_entries
               if entry.artifact_id == f"{steps_effects.DEPENDENCE_ID}-scrap"]
    tried = dependence.pairs[dependence.pairs["note"] == ""]
    assert len(entries) == len(tried)
    assert sorted(entry.adjusted_p_value for entry in entries) == pytest.approx(
        sorted(tried["adjusted_p_value"]))
    assert {entry.target for entry in entries} == {"scrap"}


def test_only_the_finds_are_estimated_again_on_the_confirmation_part(
        dependence: Dependence) -> None:
    assert pairs_in(dependence.confirmed) == {("temperature", "grade")}
    again = dependence.confirmed.iloc[0]
    earlier = effects_study.one_row(dependence.pairs, exposure="temperature",
                                    modifier="grade")
    assert again["n"] < 0.3 * earlier["n"]
    assert again["earlier_difference"] == earlier["difference"]
    # The same groups in the same order, so the two figures compare.
    assert np.sign(again["difference"]) == np.sign(earlier["difference"])
    assert again["low"] < again["difference"] < again["high"]


def test_the_confirmation_part_s_figure_leads(dependence: Dependence) -> None:
    again = dependence.confirmed.iloc[0]
    table_id = f"{steps_effects.DEPENDENCE_CONFIRMATION_ID}-scrap"
    (claim,) = [claim for claim in dependence.results["confirmation"].claims
                if table_id in claim.citations]
    assert claim.estimate == again["difference"]
    assert claim.interval == (again["low"], again["high"])
    assert claim.text == again["claim"]
    assert claim.text.index("Confirmation part") < claim.text.index("Training and Validation")


def test_every_word_on_dependence_passes_the_banned_wording_check(
        dependence: Dependence) -> None:
    texts = [*dependence.pairs["note"], *dependence.pairs["claim"],
             *dependence.confirmed["claim"]]
    for step in ("node_effects", "confirmation"):
        texts += [artifact.caption for artifact in dependence.results[step].artifacts]
    for text in texts:
        assert wording.banned_phrases_in(text, is_effects=True, inside_conditional=False) == []


def test_a_find_made_again_says_whether_it_held_up_as_the_averages_do(
        dependence: Dependence) -> None:
    again = dependence.confirmed.iloc[0]
    assert again["verdict"] == steps_effects.CONSISTENT
    assert again["change_low"] <= 0 <= again["change_high"]
    assert again["change_from_earlier"] == pytest.approx(
        again["difference"] - again["earlier_difference"])
    assert (f"It is {steps_effects.CONSISTENT} on the Confirmation part: the two differ by "
            in again["claim"])
    assert "within what chance alone gives with this many Units in each part." in again["claim"]
