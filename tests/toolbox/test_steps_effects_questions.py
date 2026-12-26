"""What effects asks where the data and a drawn graph disagree (0.6's ticket 29).

One synthetic Study of orders, one row per order, each Node with its own time and one column:
the buyer's `grade`, the supplier's `moisture`, the line's `speed`, the oven's `temperature`
(the one exposure), the packing's `wrap`, and the inspection's `scrap`. Moisture leads to
temperature, temperature to wrap, and all five to scrap, grade only by making temperature's
effect steeper. One run reads the graph that says so and six that each get one thing wrong, so
what is asked under each is known. The questions are a table of `node_effects`, one row for
each, and the steps are called as the runner calls them.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import test_steps_effects as effects_study
from eda_helper import run_file, steps_effects, wording
from eda_helper.effects_models import EVERY_UNIT, estimate_text, node_effects_of
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph
from eda_helper.records import StepInputs, StepResult
from scaling import check_peak_flat, check_time_scales

SEED = 29
ORDERS = 5_000
DATASET = "clean-orders-1"
TARGET = "scrap"
EXPOSURE = "temperature"
# Each Node's time, in days after the order, further apart than clocks may disagree, and its
# column.
NODES = {"buyer": ("ordered_at", 0, "grade"), "supplier": ("received_at", 2, "moisture"),
         "line": ("set_up_at", 4, "speed"), "oven": ("baked_at", 6, EXPOSURE),
         "packing": ("packed_at", 8, "wrap"), "inspection": ("inspected_at", 10, TARGET)}
EDGES = [("supplier", "oven"), ("oven", "packing"), ("buyer", "inspection"),
         ("supplier", "inspection"), ("line", "inspection"), ("oven", "inspection"),
         ("packing", "inspection")]


def edges_without(*left_out: tuple[str, str]) -> list[tuple[str, str]]:
    """The true graph's edges but `left_out`."""
    return [edge for edge in EDGES if edge not in left_out]


# The graph that fits, then each that gets one thing wrong.
FITS = "causal-graph-1"
NO_PATH = "causal-graph-2"  # grade changes temperature's effect, and has no path to scrap.
NO_ARROW = "causal-graph-3"  # speed goes with scrap, and has nothing to do with temperature.
NO_CONFOUNDER = "causal-graph-4"  # moisture leads to both temperature and scrap.
AGAINST_TIME = "causal-graph-5"  # the packing is drawn before the oven.
MAY_BE_CHANGED = "causal-graph-6"  # wrap goes with temperature, and comes after it.
NO_LATER_ARROW = "causal-graph-7"  # wrap goes with scrap, and comes after temperature.
GRAPHS = {
    FITS: EDGES,
    NO_PATH: edges_without(("buyer", "inspection")),
    NO_ARROW: edges_without(("line", "inspection")),
    NO_CONFOUNDER: edges_without(("supplier", "inspection")),
    AGAINST_TIME: [*edges_without(("oven", "packing")), ("packing", "oven")],
    MAY_BE_CHANGED: edges_without(("oven", "packing")),
    NO_LATER_ARROW: edges_without(("packing", "inspection")),
}
# What each kind of disagreement asks.
ACTS_OR_GOES_WITH = "Does grade act on scrap, or go with something that does?"
ARROW_MISSING = "Is an arrow missing?"
ARROW_KEY_OR_ATTACHMENT = (
    "Is the arrow drawn the wrong way round, are rows matched to the wrong Unit by their key, "
    "or is a dataset attached to the wrong Node?")
DID_IT_CHANGE = "Did temperature change wrap?"
EVERY_QUESTION = [ACTS_OR_GOES_WITH, ARROW_MISSING, ARROW_KEY_OR_ATTACHMENT, DID_IT_CHANGE]
# Each wrong graph with the column in question and what is asked of it.
ASKED = [(NO_PATH, "grade", ACTS_OR_GOES_WITH), (NO_ARROW, "speed", ARROW_MISSING),
         (NO_CONFOUNDER, "moisture", ARROW_MISSING),
         (AGAINST_TIME, "wrap", ARROW_KEY_OR_ATTACHMENT),
         (MAY_BE_CHANGED, "wrap", DID_IT_CHANGE), (NO_LATER_ARROW, "wrap", ARROW_MISSING)]
# The columns settled before temperature, which a second estimate may hold, and the one not.
SETTLED_BEFORE = [asked for asked in ASKED if asked[1] != "wrap"]
SETTLED_AFTER = [asked for asked in ASKED if asked[1] == "wrap"]


def make_study(folder: Path, graphs: dict[str, list[tuple[str, str]]] = GRAPHS,
               early_inspections: float = 0.0) -> Path:
    """The Study: its one Clean dataset, every value a string, and its Causal graphs. The share
    `early_inspections` of the orders is inspected before the oven."""
    rng = np.random.default_rng(SEED)
    is_b = rng.random(ORDERS) < 0.5
    moisture, speed, noise = rng.normal(0.0, 1.0, (3, ORDERS))
    temperature = 0.6 * moisture + rng.normal(0.0, 0.8, ORDERS)
    wrap = 0.5 * temperature + rng.normal(0.0, 1.0, ORDERS)
    scrap = ((0.5 + 0.8 * is_b) * temperature + 0.6 * moisture + 0.5 * speed + 0.4 * wrap
             + noise)
    numbers = {"moisture": moisture, "speed": speed, EXPOSURE: temperature, "wrap": wrap,
               TARGET: scrap}
    raw = {name: [f"{value:.4f}" for value in values] for name, values in numbers.items()}
    types = {name: {"type": "numeric"} for name in numbers} | {
        "grade": {"type": "categorical"}, "order_id": {"type": "identifier"}}
    ordered = pd.Series(pd.date_range("2024-01-01", periods=ORDERS, freq="h"))
    for time_column, days, _ in NODES.values():
        times = ordered + pd.Timedelta(days=days)
        if time_column == "inspected_at":
            is_early = np.arange(ORDERS) < early_inspections * ORDERS
            times = times.where(~is_early, ordered + pd.Timedelta(days=5))
        raw[time_column] = times.dt.strftime(effects_study.TIMESTAMP["format"])
        types[time_column] = effects_study.TIMESTAMP
    raw |= {"order_id": [f"O{number:05d}" for number in range(ORDERS)],
            "grade": np.where(is_b, "B", "A"),
            "part": rng.choice(["training", "validation", "confirmation"], ORDERS,
                               p=[0.6, 0.2, 0.2])}
    eh.new_study(folder)
    effects_study.write_clean_dataset(folder, DATASET, pd.DataFrame(raw), types, "order_id")
    nodes = [Node(name=name, exposures=[EXPOSURE] if name == "oven" else [],
                  datasets=[AttachedDataset(dataset=DATASET, columns=[time_column, column],
                                            unit_key="order_id")])
             for name, (time_column, _, column) in NODES.items()]
    for version, edges in graphs.items():
        write_causal_graph(CausalGraph(version=version, nodes=nodes, edges=edges), folder)
    return folder


def name_the_run(content: dict[str, object]) -> None:
    """An effects run on scrap under the Study's seven graphs."""
    content["objective"]["question"] = "How much does temperature change scrap?"
    content["objective"]["targets"] = [
        {"target": TARGET, "notes": "", "predictors": [EXPOSURE, "moisture"]}]
    content["inputs"]["clean_datasets"] = [DATASET]
    content["inputs"]["causal_graphs"] = list(GRAPHS)
    content["effects"]["outcome_time_column"] = "inspected_at"


def graph_files_in(folder: Path) -> dict[str, bytes]:
    """Every file of the Study whose name holds "causal-graph", by its path, as it is."""
    return {path.relative_to(folder).as_posix(): path.read_bytes()
            for path in sorted(folder.rglob("*causal-graph*")) if path.is_file()}


@dataclasses.dataclass
class Asked:
    """The steps' results, node_effects' tables of effects, pairs and questions, and the graph
    files before the steps ran and after."""

    results: dict[str, StepResult]
    effects: pd.DataFrame
    pairs: pd.DataFrame
    questions: pd.DataFrame
    files_before: dict[str, bytes]
    files_after: dict[str, bytes]


def steps_run_over(folder: Path, content: dict[str, object]) -> dict[str, StepResult]:
    """The steps up to node_effects over the Study in `folder`, by the Run file `content`."""
    earlier = {"run_plan_proposal": steps_effects.run_plan_proposal(
        StepInputs(run_file=content, earlier={}, study_folder=folder))}
    for step, sections in (("graphs_and_units", ("objective", "inputs", "links", "effects")),
                           ("graph_checks", ("objective", "effects")),
                           ("node_effects", ("objective", "effects"))):
        earlier[step] = getattr(steps_effects, step)(
            effects_study.piece_inputs(content, sections, earlier, folder))
    return earlier


@pytest.fixture(scope="module")
def results(tmp_path_factory: pytest.TempPathFactory
            ) -> tuple[dict[str, StepResult], dict[str, bytes], dict[str, bytes]]:
    """The steps up to node_effects, with the graph files before and after them."""
    folder = make_study(tmp_path_factory.mktemp("effects-questions") / "study")
    content = run_file.starting_run_file("effects")
    name_the_run(content)
    before = graph_files_in(folder)
    return steps_run_over(folder, content), before, graph_files_in(folder)


@pytest.fixture(scope="module")
def asked(results: tuple[dict[str, StepResult], dict[str, bytes], dict[str, bytes]]) -> Asked:
    steps, before, after = results
    made = steps["node_effects"]
    return Asked(
        results=steps, files_before=before, files_after=after,
        effects=effects_study.artifact_of(made, f"{steps_effects.NODE_EFFECTS_ID}-{TARGET}"),
        pairs=effects_study.artifact_of(made, f"{steps_effects.DEPENDENCE_ID}-{TARGET}"),
        questions=effects_study.artifact_of(
            made, f"{steps_effects.GRAPH_QUESTIONS_ID}-{TARGET}"))


def question_of(asked: Asked, version: str, column: str) -> pd.Series:
    """The one question asked about `column` beside temperature's effect under `version`."""
    return effects_study.one_row(asked.questions, graph=version, exposure=EXPOSURE,
                                 column=column)


def effect_under(asked: Asked, version: str) -> pd.Series:
    """Temperature's effect on scrap for every Unit under `version`."""
    return effects_study.one_row(asked.effects, graph=version, exposure=EXPOSURE,
                                 segment=EVERY_UNIT)


# --- The Study's own disagreements -----------------------------------------------------------


def test_the_check_contradicts_only_the_graphs_that_leave_a_relation_out(
        results: tuple[dict[str, StepResult], dict[str, bytes], dict[str, bytes]]) -> None:
    checks = effects_study.artifact_of(results[0]["graph_checks"],
                                       steps_effects.GRAPH_CHECKS_ID)
    failed = checks[checks["contradicted"].astype(bool)]
    # No straight-line link shows a grade that only changes temperature's effect.
    assert not {FITS, NO_PATH} & set(failed["graph"])
    for version, pair in ((NO_ARROW, ("line", "inspection")),
                          (NO_CONFOUNDER, ("supplier", "inspection")),
                          (NO_LATER_ARROW, ("packing", "inspection"))):
        under = failed[failed["graph"] == version]
        assert list(zip(under["first_node"], under["second_node"])) == [pair]


# --- What is asked ---------------------------------------------------------------------------


def test_a_graph_that_fits_its_data_asks_nothing(asked: Asked) -> None:
    assert FITS not in set(asked.questions["graph"])
    # Its modifier has an arrow into the Target, so a find under it is no contradiction.
    found = asked.pairs[asked.pairs["graph"] == FITS]
    assert set(found.loc[found["found"], "modifier"]) == {"grade"}


@pytest.mark.parametrize(("version", "column", "question"), ASKED)
def test_each_disagreement_asks_its_one_plain_question(
        asked: Asked, version: str, column: str, question: str) -> None:
    row = question_of(asked, version, column)
    assert row["question"] == question
    assert question in row["sentence"]
    assert row["sentence"].count("?") == 1
    assert version in row["sentence"]


@pytest.mark.parametrize("version", [NO_PATH, NO_ARROW, NO_CONFOUNDER, NO_LATER_ARROW])
def test_a_graph_with_one_arrow_missing_asks_one_question(asked: Asked, version: str) -> None:
    assert (asked.questions["graph"] == version).sum() == 1


# --- The two estimates -----------------------------------------------------------------------


@pytest.mark.parametrize(("version", "column", "question"), ASKED)
def test_the_graph_s_own_estimate_is_kept_as_it_was(
        asked: Asked, version: str, column: str, question: str) -> None:
    row, effect = question_of(asked, version, column), effect_under(asked, version)
    assert np.isfinite(effect["estimate"])
    for name in ("estimate", "low", "high"):
        assert row[name] == effect[name]


@pytest.mark.parametrize(("version", "column", "question"), SETTLED_BEFORE)
def test_the_second_estimate_also_holds_the_column_in_question(
        asked: Asked, version: str, column: str, question: str) -> None:
    row, effect = question_of(asked, version, column), effect_under(asked, version)
    held = set(row["held_fixed_with_column"].split(", "))
    assert held == {*effect["held_fixed"].split(", "), column}
    # Each graph lacks one arrow, so holding its column too gives the true graph's estimate.
    true_effect = effect_under(asked, FITS)
    assert held == set(true_effect["held_fixed"].split(", "))
    for name in ("estimate", "low", "high"):
        assert row[f"{name}_with_column"] == pytest.approx(true_effect[name])
    assert row["note"] == ""


@pytest.mark.parametrize(("version", "column", "question"), SETTLED_AFTER)
def test_a_column_the_times_put_after_the_exposure_is_not_held_and_says_why(
        asked: Asked, version: str, column: str, question: str) -> None:
    row = question_of(asked, version, column)
    assert np.isnan(row["estimate_with_column"])
    assert row["held_fixed_with_column"] == ""
    assert column in row["note"]
    assert "after" in row["note"]
    assert not row["depends_on_answer"]


def test_two_estimates_further_apart_than_their_interval_lead_with_neither(
        asked: Asked) -> None:
    # Moisture leads to both, so leaving it out overstates temperature's effect.
    row = question_of(asked, NO_CONFOUNDER, "moisture")
    assert row["low"] > row["high_with_column"]
    assert row["depends_on_answer"]
    assert "depends on the answer" in row["sentence"]


@pytest.mark.parametrize(("version", "column"), [(NO_ARROW, "speed"), (NO_PATH, "grade")])
def test_two_estimates_that_agree_do_not_depend_on_the_answer(
        asked: Asked, version: str, column: str) -> None:
    row = question_of(asked, version, column)
    assert row["low"] < row["estimate_with_column"] < row["high"]
    assert not row["depends_on_answer"]
    assert "depends on the answer" not in row["sentence"]


@pytest.mark.parametrize(("version", "column", "question"), ASKED)
def test_each_question_says_which_estimate_to_use_until_it_is_answered(
        asked: Asked, version: str, column: str, question: str) -> None:
    row = question_of(asked, version, column)
    assert row["sentence"].endswith(row["beside_estimate"])
    beside = row["beside_estimate"]
    assert "Until you answer" in beside
    if version in (AGAINST_TIME, MAY_BE_CHANGED):
        # Every Unit's times put wrap after temperature, and the graph's estimate holds it.
        n = f"{effect_under(asked, version)['n']:,}"
        assert f"neither {version}'s estimate nor a second one can be relied on" in beside
        assert f"for {n} of the {n} Units" in beside
        assert f"use {version}'s estimate" not in row["sentence"]
    else:
        assert f"use {version}'s estimate" in beside
        assert ("give the second beside it" in beside) == (row["note"] == "")


@pytest.mark.parametrize(("version", "column", "question"), ASKED)
def test_a_question_writes_the_estimate_as_its_claim_does(
        asked: Asked, version: str, column: str, question: str) -> None:
    row, effect = question_of(asked, version, column), effect_under(asked, version)
    amount = estimate_text(effect["estimate"], (effect["low"], effect["high"]),
                           n=int(effect["n"]), level=0.95)
    assert amount in effect["claim"]
    assert f"is {amount}." in row["sentence"]
    assert "on the Training and Validation parts" in row["sentence"]


def test_a_second_estimate_says_how_far_it_is_from_the_first(asked: Asked) -> None:
    row = question_of(asked, NO_CONFOUNDER, "moisture")
    apart = row["estimate"] - row["estimate_with_column"]
    assert f"{apart:.2f} below the first, outside the first's interval" in row["sentence"]
    assert "less than 0.01 from the first" in question_of(asked, NO_PATH, "grade")["sentence"]


@pytest.mark.parametrize(("version", "column", "question"), ASKED)
def test_a_relation_with_no_arrow_is_given_with_its_strength(
        asked: Asked, version: str, column: str, question: str) -> None:
    sentence = question_of(asked, version, column)["sentence"]
    is_link = version in (NO_ARROW, NO_CONFOUNDER, MAY_BE_CHANGED, NO_LATER_ARROW)
    assert ("strength 0." in sentence) == is_link


def test_a_modifier_with_no_path_gives_its_size_and_what_to_draw_for_each_answer(
        asked: Asked) -> None:
    sentence = question_of(asked, NO_PATH, "grade")["sentence"]
    found = effects_study.one_row(asked.pairs, graph=NO_PATH, exposure=EXPOSURE,
                                  modifier="grade")
    assert f"is {found['difference']:.2f} (95% interval" in sentence
    assert 'draw an arrow from "buyer" to "inspection"' in sentence
    assert "add that as a Node" in sentence
    # Asked in one place: the find's own claim leaves it to the question.
    assert "?" not in found["claim"]


# --- The modifier, the graph and the words ----------------------------------------------------


def test_a_modifier_with_no_path_is_still_reported(asked: Asked) -> None:
    found = asked.pairs[asked.pairs["graph"] == NO_PATH]
    assert set(found.loc[found["found"], "modifier"]) == {"grade"}


@pytest.mark.parametrize("version", [AGAINST_TIME, MAY_BE_CHANGED])
def test_a_modifier_the_exposure_may_have_changed_is_withheld_and_asked_about(
        asked: Asked, version: str) -> None:
    pair = effects_study.one_row(asked.pairs, graph=version, exposure=EXPOSURE,
                                 modifier="wrap")
    assert pair["note"] != ""
    assert pair["claim"] == ""
    question_of(asked, version, "wrap")


def test_nothing_edits_the_graph_or_proposes_an_edit(asked: Asked) -> None:
    assert len(asked.questions) >= len(ASKED)
    assert asked.files_before == asked.files_after
    assert set(GRAPHS) == {Path(name).stem for name in asked.files_before}
    for step in ("graph_checks", "node_effects"):
        assert asked.results[step].proposals == []


def test_every_word_of_a_question_passes_the_banned_wording_check(asked: Asked) -> None:
    (caption,) = [artifact.caption for artifact in asked.results["node_effects"].artifacts
                  if artifact.id == f"{steps_effects.GRAPH_QUESTIONS_ID}-{TARGET}"]
    for text in [caption, *asked.questions["sentence"], *asked.questions["note"]]:
        assert wording.banned_phrases_in(text, is_effects=True, inside_conditional=False) == []


# --- Arrows into the Target, and a column the graph already holds ----------------------------


def questions_under(folder: Path, graphs: dict[str, list[tuple[str, str]]],
                    early_inspections: float = 0.0) -> pd.DataFrame:
    """What is asked in a Study of its own, read under `graphs`."""
    make_study(folder, graphs, early_inspections)
    content = run_file.starting_run_file("effects")
    name_the_run(content)
    content["inputs"]["causal_graphs"] = list(graphs)
    return effects_study.artifact_of(steps_run_over(folder, content)["node_effects"],
                                     f"{steps_effects.GRAPH_QUESTIONS_ID}-{TARGET}")


def test_a_column_settled_first_and_already_held_is_not_said_to_be_changed(
        tmp_path: Path) -> None:
    # Moisture is drawn into scrap, so the graph's estimate holds it, and not into temperature,
    # which it leads to. It is recorded first, so temperature can't have changed it.
    asked_of = questions_under(tmp_path / "study",
                               {FITS: edges_without(("supplier", "oven"))})
    row = effects_study.one_row(asked_of, column="moisture")
    assert row["question"] == ARROW_MISSING
    assert "already holds moisture fixed" in row["note"]


def test_times_that_run_against_an_arrow_into_the_target_are_asked_about(
        tmp_path: Path) -> None:
    asked_of = questions_under(tmp_path / "study", {FITS: EDGES}, early_inspections=0.05)
    # The oven and the packing come after the early inspections; the other three don't.
    assert set(asked_of["column"]) == {EXPOSURE, "wrap"}
    assert set(asked_of["question"]) == {ARROW_KEY_OR_ATTACHMENT}
    for sentence in asked_of["sentence"]:
        assert 'before "inspection", but the times run the other way for 250 of the 5,000' in (
            sentence)
        assert "Until you answer" in sentence
        assert ("can be relied on: the times run against the arrow for 250 of the 5,000"
                in sentence)
        assert f"use {FITS}'s estimate" not in sentence
    assert asked_of["estimate_with_column"].isna().all()


def test_one_question_that_leaves_an_estimate_unusable_does_so_for_every_other(
        tmp_path: Path) -> None:
    # The packing is drawn before the oven, and moisture has no arrow to scrap.
    edges = [edge for edge in GRAPHS[AGAINST_TIME] if edge != ("supplier", "inspection")]
    asked_of = questions_under(tmp_path / "study", {FITS: edges})
    assert {"moisture", "wrap"} <= set(asked_of["column"])
    for beside in asked_of["beside_estimate"]:
        assert "Until you answer the question about wrap, neither" in beside
        assert f"use {FITS}'s estimate" not in beside


# --- What it costs ---------------------------------------------------------------------------


def questions_job(folder: Path) -> Callable[[int], Callable[[], object]]:
    """A job for each count: that many disagreements' second estimates made on the Study's
    orders, whose Units are read beforehand."""
    make_study(folder)
    content = run_file.starting_run_file("effects")
    name_the_run(content)
    graph = CausalGraph(version=NO_ARROW, edges=GRAPHS[NO_ARROW], nodes=[
        Node(name=name, exposures=[EXPOSURE] if name == "oven" else [],
             datasets=[AttachedDataset(dataset=DATASET, columns=[time_column, column],
                                       unit_key="order_id")])
        for name, (time_column, _, column) in NODES.items()])
    inputs = StepInputs(run_file=content, earlier={}, study_folder=folder)
    links, _ = steps_effects._links_of(inputs, [graph])
    built = steps_effects._units_of(folder, [graph], steps_effects._Read(
        versions=[NO_ARROW], effects=content["effects"], links=links))
    (effect,) = node_effects_of(built.table, [graph], targets=[TARGET], day_columns={},
                                dropped_out_share=0.0, segments={}, level=0.95)
    disagreement = steps_effects._Disagreement(
        graph=graph, effect=effect, node="line", columns=["speed"], observed="",
        question=ARROW_MISSING, why_not_held="")
    rows = np.ones(len(built.table), dtype=bool)
    return lambda count: lambda: steps_effects._estimates_with_columns(
        [disagreement] * count, inputs, [TARGET], built, rows)


@pytest.mark.slow
@pytest.mark.scaling
def test_time_scales_as_the_questions_double(tmp_path: Path) -> None:
    check_time_scales(questions_job(tmp_path / "study"), (20, 40))


@pytest.mark.slow
@pytest.mark.scaling
def test_the_memory_peak_stays_flat_as_the_questions_double(tmp_path: Path) -> None:
    check_peak_flat(questions_job(tmp_path / "study"), (20, 40))
