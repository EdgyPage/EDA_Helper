"""What each Node adds in turn, for a Target whose Predictors are in several Clean datasets
(0.6's ticket 19): the model Validation chose, fitted again on the first Node's columns, then
the first two's, and so on, each scored on the Validation part.

The tests run explore through the runner over one planted Study and read what it writes: the
table `node-gains` and its figure in the Data packet, and the Report. An order's `value` follows
its own `amount` and its bake's `oven_temp`; its mix's `moisture` is noise. The bakes were known
first, then the mixes, then the orders, while the drawn graph puts mixing before baking. The Run
file names the datasets in neither order.
"""

from __future__ import annotations

import html
import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score
from sklearn.tree import DecisionTreeClassifier

import eda_helper as eh
from eda_helper import (graph, report_explore_node_gains, steps_explore_node_gains,
                        suite_models)
from eda_helper.run import Run

import report_checks
import scaling
import test_steps_explore
from explore_walks import (edit_run_file, fewer_resamples, go_to_the_end_keeping_the_list,
                           opened_run)
from test_steps_explore_links import (BAKES, HOUR, IDENTIFIER, NUMBER, ORDERS, TIMESTAMP,
                                      linked_explore_run, order_ids, report_words, run_plan_of,
                                      shipped_hourly, write_clean)

MIXES = "clean-mixes-1"
# Enough Training orders that a tree of the default depth splits more than once.
ROWS_BY_PART = [600, 300, 300]
ORDER_COUNT = sum(ROWS_BY_PART)
TRAINING, VALIDATION, CONFIRMATION = slice(0, 600), slice(600, 900), slice(900, 1200)
PREDICTORS = ["amount", "moisture", "oven_temp"]
DATASETS = [ORDERS, MIXES, BAKES]
FLAG = {"type": "boolean"}


# --- The planted Study and its runs -----------------------------------------------------------


def planted_columns(*, confirmation_seed: int | None = None) -> pd.DataFrame:
    """Each order's Predictors and its two Targets, `value` and whether it was `late`. With a
    seed, the Confirmation orders' are drawn anew."""
    rng = np.random.default_rng(20)
    columns = pd.DataFrame({"amount": rng.normal(50, 10, ORDER_COUNT),
                            "oven_temp": rng.normal(20, 10, ORDER_COUNT),
                            "moisture": rng.normal(30, 5, ORDER_COUNT)})
    columns["value"] = (columns["amount"] + columns["oven_temp"]
                        + rng.normal(0, 8, ORDER_COUNT))
    if confirmation_seed is not None:
        anew = np.random.default_rng(confirmation_seed)
        for position in range(columns.shape[1]):
            columns.iloc[CONFIRMATION, position] = anew.normal(-300, 90, ROWS_BY_PART[-1])
    columns["late"] = columns["value"] > 70
    return columns


def write_study(study: Path, *, confirmation_seed: int | None = None,
                with_end: bool = False) -> Path:
    """The planted Study; `with_end` gives each order the time it was `returned`, sooner the
    hotter its bake, for a time-to-event Target."""
    eh.new_study(study)
    columns = planted_columns(confirmation_seed=confirmation_seed)
    keys, shipped = order_ids(ORDER_COUNT), shipped_hourly(ORDER_COUNT)
    orders = pd.DataFrame({"order_id": keys, "shipped": shipped,
                           **columns[["amount", "value", "late"]]})
    types = {"order_id": IDENTIFIER, "shipped": TIMESTAMP, "amount": NUMBER, "value": NUMBER,
             "late": FLAG}
    if with_end:
        hours = np.random.default_rng(21).exponential(
            400 * np.exp(-(columns["oven_temp"] - 20) / 10))
        orders["returned"] = shipped + (1 + hours.astype(int)) * HOUR
        types["returned"] = TIMESTAMP
    write_clean(study, ORDERS, orders, types,
                unit_key="order_id", date_column="shipped", parts=ROWS_BY_PART)
    for name, known_at, hours, column in ((BAKES, "baked_at", 48, "oven_temp"),
                                          (MIXES, "mixed_at", 6, "moisture")):
        write_clean(study, name,
                    pd.DataFrame({"order_id": keys, known_at: shipped - hours * HOUR,
                                  column: columns[column]}),
                    {"order_id": IDENTIFIER, known_at: TIMESTAMP, column: NUMBER},
                    unit_key="order_id", date_column=known_at)
    return study


def write_drawn_graph(study: Path) -> None:
    """The graph that puts mixing before baking, and both before the order."""
    nodes = [graph.Node(name=name, datasets=[graph.AttachedDataset(
        dataset=dataset, unit_key="order_id", columns=columns)])
        for name, dataset, columns in (("Baking", BAKES, ["oven_temp"]),
                                       ("Mixing", MIXES, ["moisture"]),
                                       ("Order", ORDERS, ["amount", "late"]))]
    graph.write_causal_graph(graph.CausalGraph(
        version="causal-graph-1", nodes=nodes,
        edges=[("Mixing", "Baking"), ("Baking", "Order")]), study)


def finished_run(study: Path, predictors: list[str] = PREDICTORS, *,
                 datasets: list[str] = DATASETS,
                 change: Callable[[dict[str, object]], None] = lambda content: None) -> Run:
    """A full explore run gone to its end, fitting only the models its Run file names."""
    run = linked_explore_run(study, predictors, datasets=datasets, scope="full")
    edit_run_file(run._folder, change)
    run = opened_run(study, "linked")
    with fewer_resamples():
        go_to_the_end_keeping_the_list(run)
    return run


@pytest.fixture(scope="module")
def timed_run(tmp_path_factory: pytest.TempPathFactory) -> Run:
    """`value` by least squares, with no graph: the order is time's."""
    return finished_run(write_study(tmp_path_factory.mktemp("timed") / "study"))


@pytest.fixture(scope="module")
def drawn_run(tmp_path_factory: pytest.TempPathFactory) -> Run:
    """`late` by a tree with one split, with the graph drawn: the order is the graph's."""
    study = write_study(tmp_path_factory.mktemp("drawn") / "study")
    write_drawn_graph(study)

    def name_the_graph_and_tree(content: dict[str, object]) -> None:
        content["objective"]["targets"][0]["target"] = "late"
        content["inputs"]["causal_graphs"] = ["causal-graph-1"]
        content["suite"].update(only=["shallow_tree"],
                                settings={"shallow_tree": {"depth": 1}})

    return finished_run(study, change=name_the_graph_and_tree)


def packet_file(run: Run, kind: str, name: str) -> Path:
    return run._folder / "packet" / kind / name


def packet_table(run: Run, name: str) -> pd.DataFrame:
    path = packet_file(run, "table", f"{name}.csv")
    assert path.is_file(), f"the run wrote no {name}.csv"
    return test_steps_explore.packet_table(path)


# --- The order, and what each step reads ------------------------------------------------------


def test_with_no_graph_the_nodes_are_added_in_the_order_they_were_known(timed_run: Run) -> None:
    gains = packet_table(timed_run, "node-gains-value")
    assert list(gains["dataset"]) == [BAKES, MIXES, ORDERS]


def test_where_a_graph_is_drawn_the_nodes_are_added_in_its_order(drawn_run: Run) -> None:
    gains = packet_table(drawn_run, "node-gains-late")
    assert list(gains["dataset"]) == [MIXES, BAKES, ORDERS]


def test_each_step_names_the_columns_its_node_adds(timed_run: Run) -> None:
    gains = packet_table(timed_run, "node-gains-value")
    for added, own in zip(gains["columns"], ("oven_temp", "moisture", "amount"), strict=True):
        assert [name for name in PREDICTORS if name in added] == [own]


def test_each_step_fits_the_chosen_kind_and_settings_on_the_nodes_so_far(drawn_run: Run
                                                                         ) -> None:
    """Each step's score is that of scikit-learn's own tree with one split, fitted on the
    Training orders' columns up to that Node."""
    gains = packet_table(drawn_run, "node-gains-late")
    planted = planted_columns()
    expected = []
    for count in (1, 2, 3):
        read = planted[["moisture", "oven_temp", "amount"][:count]].to_numpy()
        tree = DecisionTreeClassifier(max_depth=1, random_state=0,
                                      min_samples_leaf=suite_models.TREE_LEAF_ROWS)
        tree.fit(read[TRAINING], planted["late"][TRAINING])
        expected.append(roc_auc_score(planted["late"][VALIDATION],
                                      tree.predict_proba(read[VALIDATION])[:, 1]))
    assert set(gains["measure"]) == {"auc"}
    np.testing.assert_allclose(gains["score"], expected)


# --- The scores and gains ---------------------------------------------------------------------


@pytest.mark.parametrize(("fixture", "target"), [("timed_run", "value"), ("drawn_run", "late")])
def test_the_last_step_is_the_chosen_model_with_its_published_score(
        request: pytest.FixtureRequest, fixture: str, target: str) -> None:
    run = request.getfixturevalue(fixture)
    gains = packet_table(run, f"node-gains-{target}")
    winner = packet_table(run, f"leaderboard-{target}").iloc[0]
    assert set(gains["model"]) == {winner["model"]}
    last = gains.iloc[-1]
    measure = last["measure"]
    np.testing.assert_allclose(
        last[["score", "score_low", "score_high"]].astype(float),
        winner[[measure, f"{measure}_low", f"{measure}_high"]].astype(float))


@pytest.mark.parametrize(("fixture", "target", "better"), [
    ("timed_run", "value", -1), ("drawn_run", "late", 1)])
def test_a_gain_is_how_much_better_than_the_step_before_with_its_interval(
        request: pytest.FixtureRequest, fixture: str, target: str, better: int) -> None:
    gains = packet_table(request.getfixturevalue(fixture), f"node-gains-{target}")
    intervals = gains[["gain", "gain_low", "gain_high"]]
    assert intervals.iloc[0].isna().all(), "the first Node has no step before it"
    later = intervals.iloc[1:]
    np.testing.assert_allclose(later["gain"], better * np.diff(gains["score"]), atol=1e-12)
    assert (later["gain_low"] <= later["gain_high"]).all()


def test_a_node_of_noise_isn_t_shown_to_add_and_one_the_target_follows_is(timed_run: Run
                                                                          ) -> None:
    gains = packet_table(timed_run, "node-gains-value").set_index("dataset")
    assert gains.at[MIXES, "gain_low"] <= 0 <= gains.at[MIXES, "gain_high"]
    assert gains.at[ORDERS, "gain_low"] > 0


def test_a_gain_s_interval_is_paired(timed_run: Run) -> None:
    """The noise Node barely moves a prediction, so its paired interval is far narrower than
    the difference of two scores resampled apart would have."""
    gains = packet_table(timed_run, "node-gains-value").set_index("dataset")
    noise = gains.loc[MIXES]
    score_widths = (gains["score_high"] - gains["score_low"])[[BAKES, MIXES]]
    assert noise["gain_high"] - noise["gain_low"] < 0.7 * np.hypot(*score_widths)


def test_the_confirmation_part_changes_nothing_of_what_the_nodes_add(
        timed_run: Run, tmp_path: Path) -> None:
    again = finished_run(write_study(tmp_path / "study", confirmation_seed=5))
    pd.testing.assert_frame_equal(packet_table(again, "node-gains-value"),
                                  packet_table(timed_run, "node-gains-value"))


# --- What the Report says ---------------------------------------------------------------------


def test_the_report_shows_what_each_node_adds_as_a_figure(timed_run: Run) -> None:
    assert packet_file(timed_run, "graph", "node-gains-value.svg").is_file()
    assert "node-gains-value" in report_checks.published_text(timed_run._folder)


def test_the_report_says_which_node_isn_t_shown_to_add(timed_run: Run) -> None:
    words = report_words(timed_run)
    assert re.search(rf"{MIXES}[^.]*not shown to add", words)
    assert not re.search(rf"{ORDERS}[^.]{{0,80}}not shown to add", words)


@pytest.mark.parametrize(("fixture", "order"), [
    ("timed_run", r"order[^.]*\bknown\b"), ("drawn_run", r"order[^.]*causal-graph-1")])
def test_the_report_says_what_the_gains_depend_on_and_don_t_claim(
        request: pytest.FixtureRequest, fixture: str, order: str) -> None:
    words = report_words(request.getfixturevalue(fixture))
    assert words.count("depends on its place in the order") == 1
    start = words.index("depends on its place in the order")
    beside = words[max(0, start - 1500):start + 1500]
    assert re.search(order, beside), "it names what set the order"
    assert re.search(r"(doesn(&#x27;|')t|not) (say|show) that changing", beside), (
        "a gain in prediction isn't what a change would do")


@pytest.mark.parametrize("fixture", ["timed_run", "drawn_run"])
def test_the_report_with_the_nodes_gains_passes_every_check(
        request: pytest.FixtureRequest, fixture: str) -> None:
    run = request.getfixturevalue(fixture)
    assert "depends on its place in the order" in report_words(run)
    entry = report_checks.report_path(run._folder)
    assert report_checks.problems_in_report(entry, is_effects=False) == []


def test_a_node_that_changes_no_prediction_is_said_to_change_none(drawn_run: Run) -> None:
    """The tree's one split reads `oven_temp`, so the orders' `amount` changes nothing."""
    gains = packet_table(drawn_run, "node-gains-late").set_index("dataset")
    assert gains.at[BAKES, "changes_predictions"] == "yes"
    assert gains.at[ORDERS, "changes_predictions"] == "no"
    words = report_words(drawn_run)
    said = re.search(rf"{ORDERS} changes no prediction.{{0,400}}", words)
    assert said is not None
    assert "settings" in said[0] and "one split" in said[0]
    assert "gain is 0 " not in words


def test_a_node_of_noise_still_changes_predictions(timed_run: Run) -> None:
    gains = packet_table(timed_run, "node-gains-value").set_index("dataset")
    assert gains.at[MIXES, "changes_predictions"] == "yes"
    assert "changes no prediction" not in report_words(timed_run)


def test_an_order_set_by_time_shows_the_times_that_set_it(timed_run: Run, drawn_run: Run
                                                          ) -> None:
    assert (f"{BAKES} was typically known 48 hours before the outcome and {MIXES} 6 hours "
            "before it") in report_words(timed_run)
    assert "was typically known" not in report_words(drawn_run)


def test_the_log_names_the_cutoff_before_which_rows_are_read(timed_run: Run) -> None:
    # 0.6's ticket 30: a floor reader met "the cutoff's own day" before any word on the cutoff.
    words = report_words(timed_run)
    assert ("The cutoff is the Target row's shipped, and baked_at says when a row was known. "
            "Only a row known before the cutoff is read.") in html.unescape(words)


def test_the_table_says_what_changes_predictions_means(timed_run: Run) -> None:
    assert ("changes_predictions says \"no\" where the Node changed no Validation row's "
            "prediction") in html.unescape(report_words(timed_run))


def order_sentence(links: list[dict[str, object]], cutoff_column: str | None = None) -> str:
    return report_explore_node_gains._node_order_sentence(
        steps_explore_node_gains.ORDERED_BY_TIME, [], links, cutoff_column)


def test_the_times_of_an_order_are_before_the_cutoff_where_the_run_file_names_one() -> None:
    link = {"dataset": BAKES, "known_at": "baked_at", "typical_lead_hours": 240.0}
    assert (f"{BAKES} was typically known 10 days before the row's cutoff"
            in order_sentence([link], "planned_at"))


def test_an_order_says_where_a_date_alone_puts_a_value_on_the_outcome_s_day() -> None:
    said = order_sentence([
        {"dataset": BAKES, "known_at": "baked_at", "typical_lead_hours": 12.0},
        {"dataset": MIXES, "known_at": "mixed_on", "typical_lead_hours": 0.0}])
    assert f"{MIXES} was typically dated the day of the outcome, with no hour" in said
    assert "0 hours" not in said


def test_an_order_says_which_nodes_never_change_and_which_no_row_reads() -> None:
    said = order_sentence([
        {"dataset": "clean-sites-1", "known_at": None, "typical_lead_hours": None},
        {"dataset": MIXES, "known_at": "mixed_at", "typical_lead_hours": None}])
    assert "clean-sites-1 never changes" in said
    assert f"no Training row reads a value of {MIXES}" in said


def test_a_node_shown_to_add_is_shown_on_the_rows_that_chose_the_model(timed_run: Run) -> None:
    words = report_words(timed_run)
    assert f"{ORDERS} is shown to add to the prediction on the Validation rows" in words
    assert "Those rows also chose the model" in words


def test_a_time_to_event_target_s_report_says_why_it_has_no_gains(tmp_path: Path) -> None:
    study = write_study(tmp_path / "study", with_end=True)

    def time_to_event_target(content: dict[str, object]) -> None:
        content["objective"]["targets"][0]["target"] = {"start": "shipped", "end": "returned"}
        content["suite"]["only"] = ["cox"]

    run = finished_run(study, change=time_to_event_target)
    assert list((run._folder / "packet" / "table").glob("leaderboard-*.csv"))
    assert not list((run._folder / "packet" / "table").glob("node-gains-*.csv"))
    words = html.unescape(report_words(run))
    assert words.count("What each Node adds in turn isn't shown") == 1
    assert "What each Node adds in turn In this section" not in words


def test_a_target_that_reads_one_node_shows_no_gains(tmp_path: Path) -> None:
    run = finished_run(write_study(tmp_path / "study"), ["amount"], datasets=[ORDERS, BAKES])
    assert packet_file(run, "table", "leaderboard-value.csv").is_file()
    assert not packet_file(run, "table", "node-gains-value.csv").exists()
    assert "depends on its place in the order" not in report_words(run)


# --- The Run plan -----------------------------------------------------------------------------


@pytest.mark.parametrize(("predictors", "added"), [
    (PREDICTORS, "2 more fits"), (["amount", "oven_temp"], "1 more fit"),
    (["moisture", "oven_temp"], "1 more fit")])
def test_the_run_plan_counts_one_fit_fewer_than_the_nodes(
        tmp_path: Path, predictors: list[str], added: str) -> None:
    [plan, *_] = run_plan_of(write_study(tmp_path / "study"), predictors, datasets=DATASETS,
                             scope="full").proposals
    assert re.search(rf"\b{added}\b[^.]*\bvalue\b[^.]*\beach Node adds", plan.evidence)


@pytest.mark.parametrize(("predictors", "scope"), [(["amount"], "full"), (PREDICTORS, "eda")])
def test_the_run_plan_counts_no_added_fit_where_none_is_made(
        tmp_path: Path, predictors: list[str], scope: str) -> None:
    [plan, *_] = run_plan_of(write_study(tmp_path / "study"), predictors, datasets=DATASETS,
                             scope=scope).proposals
    assert "each Node adds" not in plan.evidence


# --- Which Node adds a column, and what the step costs ----------------------------------------


def test_a_column_made_from_several_nodes_is_added_by_the_last_of_them() -> None:
    """A missing indicator is its own column's Node's, and a Node the model reads nothing of
    isn't a step."""
    sources = {"temp_by_moisture": ["temp_bins", "moisture"], "temp_bins": ["oven_temp"],
               "oven_temp_missing": ["oven_temp"]}
    node_of = {"oven_temp": BAKES, "moisture": MIXES}
    made_from = {name: {node_of[source] for source in
                        steps_explore_node_gains._first_sources_of(name, sources)}
                 for name in ("temp_by_moisture", "oven_temp", "oven_temp_missing")}
    added = steps_explore_node_gains._columns_added_by_node(made_from, [BAKES, MIXES, ORDERS])
    assert added == {BAKES: ["oven_temp", "oven_temp_missing"], MIXES: ["temp_by_moisture"]}


# The Nodes the scaling tests double. They share out the same columns at either count, so only
# the number of Nodes changes: a fit's own cost grows with the columns it reads.
NODE_COUNTS = (9, 18)
COLUMNS_SHARED = 18


def steps_scored_at(nodes: int) -> Callable[[], object]:
    """The job of scoring what each of `nodes` Nodes adds to a least-squares model."""
    count = 20_000
    rng = np.random.default_rng(3)
    names = [f"column_{place}" for place in range(COLUMNS_SHARED)]
    added = [list(listed) for listed in np.array_split(names, nodes)]
    columns = {name: pd.Series(rng.normal(size=count)) for name in names}
    columns["value"] = sum(columns.values()) + rng.normal(size=count)
    columns["part"] = pd.Series(pd.Categorical(
        np.repeat(["Training", "Validation"], count // 2),
        categories=["Training", "Validation", "Confirmation"]))
    rows = suite_models.model_rows_of(columns, "value", "numeric", {"full": names}, seed=3,
                                      level=0.95)
    chosen = suite_models.fitted_models_of(rows, ["ols"], None, kept={"baseline", "ols"}).fits
    scores = suite_models.validation_scores_of(chosen, rows, 41, keep_ranking_draws=True)
    ols = {fit.row: fit for fit in chosen}["ols"]

    def job() -> object:
        steps, problems = steps_explore_node_gains._scored_steps_of(
            ols, added, rows, scores, {"search": {"candidates": []}})
        assert len(steps) == nodes and problems == []
        return steps
    return job


@pytest.mark.scaling
@pytest.mark.slow
def test_the_steps_take_at_most_2_5_times_as_long_doubling_the_nodes() -> None:
    with fewer_resamples():
        scaling.check_time_scales(steps_scored_at, NODE_COUNTS)


@pytest.mark.scaling
@pytest.mark.slow
def test_the_steps_hold_memory_flat_as_the_nodes_double() -> None:
    with fewer_resamples():
        scaling.check_peak_flat(steps_scored_at, NODE_COUNTS)
