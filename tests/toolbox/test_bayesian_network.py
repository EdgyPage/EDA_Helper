"""The Bayesian network on a drawn Causal graph."""

from __future__ import annotations

import html
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import report_checks
import scaling

from eda_helper import (bayesian_network, costs, run_summary, steps_explore_confirmation,
                        steps_explore_model_details, steps_explore_model_rows, suite_models)
from eda_helper.artifacts import artifact_of
from eda_helper.clean_dataset import PART_COLUMN, PARTS
from eda_helper.graph import AttachedDataset, CausalGraph, Node
from eda_helper.records import StepResult
from test_costs import AT_A_MILLION_ROWS
from explore_walks import (
    decide_warned,
    edit_run_file,
    fewer_resamples,
    go_to_the_end,
    new_explore_run,
    prepared_study,
)
from test_suite_models import OUT_GRAPHICAL_MODELS, coefficient, planted_columns


def drawn_graph(nodes: dict[str, list[str]], edges: list[tuple[str, str]]) -> CausalGraph:
    """A drawn Causal graph with the listed columns attached to each Node."""
    return CausalGraph(
        version="causal-graph-1",
        nodes=[Node(name=name, datasets=[AttachedDataset(dataset="clean-orders-1",
                                                         columns=columns)])
               for name, columns in nodes.items()],
        edges=edges,
    )


def split_columns(values: dict[str, np.ndarray]) -> dict[str, pd.Series]:
    """The last four rows are in Validation, the rest in Training."""
    rows = len(values[next(iter(values))])
    parts = np.zeros(rows, dtype=np.int8)
    parts[-4:] = 1
    columns = {name: pd.Series(column, name=name) for name, column in values.items()}
    columns[PART_COLUMN] = pd.Series(pd.Categorical.from_codes(parts, PARTS), name=PART_COLUMN)
    return columns


def test_each_node_fits_its_drawn_parents_and_a_child_does_not_predict_the_target() -> None:
    rng = np.random.default_rng(183)
    distance, traffic, noise1, noise2, noise3 = rng.normal(size=(5, 1500))
    delay = 1.5 * distance - 2 * traffic + 0.2 * noise1
    cost = 2 + 3 * delay + 0.2 * noise2
    bill = 5 * cost + 0.2 * noise3
    columns = split_columns({"distance": distance, "traffic": traffic, "delay": delay,
                             "cost": cost, "bill": bill})
    graph = drawn_graph(
        {"Route": ["distance", "traffic"], "Trip": ["delay"],
         "Expense": ["cost"], "Invoice": ["bill"]},
        [("Route", "Trip"), ("Trip", "Expense"), ("Expense", "Invoice")],
    )

    network = bayesian_network.fit_network(columns, graph)
    fits = network.fits
    assert set(fits) == {"distance", "traffic", "delay", "cost", "bill"}
    assert fits["delay"].predictors == ["distance", "traffic"]
    assert coefficient(fits["delay"], "distance") == pytest.approx(1.5, abs=0.03)
    assert coefficient(fits["delay"], "traffic") == pytest.approx(-2, abs=0.03)
    assert coefficient(fits["cost"], "delay") == pytest.approx(3, abs=0.03)
    assert coefficient(fits["bill"], "cost") == pytest.approx(5, abs=0.03)

    # Identical parent values, even though the upstream and downstream values differ.
    probe = {"delay": pd.Series([-1.0, -1.0, 1.0, 1.0]),
             "distance": pd.Series([100.0, -100.0, 100.0, -100.0]),
             "bill": pd.Series([200.0, -200.0, 200.0, -200.0])}
    predictions = bayesian_network.network_predictions_of(network, "cost", probe)
    np.testing.assert_allclose(predictions, [-1, -1, 5, 5], atol=0.06)


def test_each_node_uses_the_regression_for_its_target_type() -> None:
    models = {"numeric": "ols", "integer": "poisson", "boolean": "logit",
              "categorical": "multinomial_logit", "ordinal": "ordered_logit"}
    planted = planted_columns("numeric", rows=6000, seed=36)
    columns = {name: planted[name] for name in ("x1", "x2", "site")}
    columns[PART_COLUMN] = planted["part"]
    nodes = {"Inputs": ["x1", "x2", "site"]}
    edges = []
    for kind in models:
        values = planted_columns(kind, rows=6000, seed=36)
        columns[kind] = values["target"].rename(kind)
        nodes[kind] = [kind]
        edges.append(("Inputs", kind))
    graph = drawn_graph(nodes, edges)

    # Count values are stored as floats in a Clean dataset. Their type comes from its schema.
    network = bayesian_network.fit_network(columns, graph, column_types={
        "x1": "numeric", "x2": "numeric", "site": "categorical",
        **{kind: kind for kind in models},
    })

    for kind, model in models.items():
        assert network.fits[kind].row == model
        assert network.fits[kind].predictors == ["x1", "x2", "site"]


@pytest.mark.parametrize("ordered", [False, True])
def test_a_node_with_one_class_warns_and_leaves_other_fits_available(ordered: bool) -> None:
    parent = np.arange(30, dtype=float)
    columns = split_columns({"parent": parent, "target": 2 * parent})
    columns["one_level"] = pd.Series(pd.Categorical(["only"] * len(parent), ordered=ordered))
    graph = drawn_graph({"Parent": ["parent"], "Independent": ["one_level"],
                         "Outcome": ["target"]}, [("Parent", "Outcome")])

    network = bayesian_network.fit_network(columns, graph)

    assert set(network.fits) == {"parent", "target"}
    assert coefficient(network.fits["target"], "parent") == pytest.approx(2)
    assert any("one_level" in warning and "only one class" in warning
               for warning in network.warnings)


def test_missing_confirmation_parents_do_not_choose_the_validation_models() -> None:
    values = np.arange(64, dtype=float)
    columns = split_columns({"parent": values.copy(), "other": values + 1,
                             "target": 2 * values})
    columns[PART_COLUMN] = pd.Series(pd.Categorical(
        ["training"] * 48 + ["validation"] * 8 + ["confirmation"] * 8, categories=PARTS))
    columns["parent"].iloc[-8:] = np.nan
    graph = drawn_graph({"Parent": ["parent"], "Outcome": ["target"]},
                        [("Parent", "Outcome")])
    fitted = bayesian_network.fit_network(columns, graph, keep_rows_for="target")
    ordinary = suite_models.model_rows_of(columns, "target", "numeric",
                                          {"full": ["other"]}, seed=0, level=0.95)
    baseline = suite_models.fit_baseline(ordinary, "full")
    network = steps_explore_model_rows._ExploreNetwork(
        version=graph.version, fit=fitted.fits["target"], rows=fitted.target_rows,
        sizes=fitted.sizes)
    validation, fits = steps_explore_model_rows._with_network_fit(
        ordinary, suite_models.ModelFits(fits=[baseline], warnings=[]), network)

    name = suite_models.model_name_of("bayesian_network", "full")
    assert name in {fit.name for fit in fits.fits}
    assert np.count_nonzero(validation.part == suite_models.VALIDATION) == 8
    candidates = steps_explore_confirmation._Candidates(
        chosen=[name], for_leads=None, scored=[name], boards=[])
    held_out, chosen, unavailable = steps_explore_confirmation._confirmation_scope(
        validation, fits, candidates)
    assert unavailable and chosen == []
    scores = suite_models.confirmation_scores_of(fits.fits, chosen, held_out, 0)
    assert set(scores.predictions) == {baseline.name}
    assert len(scores.positions) == 8
    result = steps_explore_confirmation._confirmation_scores_result(
        "target", held_out, scores, candidates, ranked=set(),
        unavailable=unavailable)
    assert "Confirmation score is unavailable" in result.artifacts[0].caption

    # A long history that doesn't score the network still says its score is unavailable.
    without_network = steps_explore_confirmation._Candidates(
        chosen=[baseline.name], for_leads=[baseline.name], scored=[baseline.name], boards=[])
    held_out, scored, unavailable = steps_explore_confirmation._confirmation_scope(
        validation, fits, without_network)
    assert held_out is validation and scored == [baseline.name] and unavailable


@pytest.mark.parametrize("exposed", [0, 1])
def test_costs_add_the_graph_work_of_two_targets_once_even_when_no_fit_is_exposed(
        exposed: int) -> None:
    first = {"node_operations": 1_000, "node_memory_bytes": 100,
             "bayesian_network_fits": exposed}
    second = {"node_operations": 1_500, "node_memory_bytes": 200,
              "bayesian_network_fits": exposed}
    sizes = AT_A_MILLION_ROWS | {"targets": 2} | run_summary.gathered_sizes([first, second])
    charged = costs.step_cost_of("explore", "models", sizes)
    otherwise = costs.step_cost_of("explore", "models",
                                   sizes | {"node_operations": 0, "node_memory_bytes": 0})

    assert charged.operations - otherwise.operations == 2_500
    assert sizes["node_memory_bytes"] == 200


def test_graph_pooling_has_its_own_evidence_for_parent_columns() -> None:
    kept = suite_models.RARE_LEVEL_ROWS
    values = np.arange(2 * kept + 6, dtype=float)
    columns = split_columns({"target": values})
    columns["parent"] = pd.Series(pd.Categorical(["regular", "routine"] * kept + ["rare"] * 6))
    graph = drawn_graph({"Parent": ["parent"], "Outcome": ["target"]},
                        [("Parent", "Outcome")])
    fitted = bayesian_network.fit_network(columns, graph, keep_rows_for="target")
    result = StepResult()

    steps_explore_model_details._add_pooling_evidence(result, fitted.target_rows,
                                                      model="bayesian_network")

    evidence = artifact_of(result, "table:pooled-levels-target-bayesian_network")
    assert list(evidence.data["level"]) == ["rare"]
    (entry,) = result.lineage_entries
    assert entry.artifact_id == evidence.id and entry.column == "parent"
    assert "Bayesian network" in entry.reason


def linear_what_if_fit() -> tuple[bayesian_network.NetworkFit, CausalGraph]:
    """A balanced chain with a worked mean of 8 at the proposed Staffing setting."""
    # Each starting value occurs with every pair of residual signs.
    root = np.repeat(np.linspace(-2.0, 2.0, 41), 16)
    noise_middle = np.tile([-0.2, -0.2, 0.2, 0.2], len(root) // 4)
    noise_outcome = np.tile([-0.1, 0.1], len(root) // 2)
    middle = 1 + 2 * root + noise_middle
    outcome = 3 * middle - 4 + noise_outcome
    # Only Validation saw 50. That value must not widen Training support.
    root = np.r_[root, [50.0] * 4]
    columns = split_columns({"staff": root, "items": np.r_[middle, [0.] * 4],
                             "days": np.r_[outcome, [2.] * 4]})
    graph = drawn_graph({"staffing": ["staff"], "orders": ["items"], "deliveries": ["days"]},
                        [("staffing", "orders"), ("orders", "deliveries")])
    return bayesian_network.fit_network(columns, graph, keep_rows_for="days"), graph


def test_what_if_draws_the_chain_and_resamples_its_units() -> None:
    network, graph = linear_what_if_fit()
    result = bayesian_network.what_if_of(
        network, graph, "days", node="staffing", value=1.5, seed=43, level=0.99,
    )

    assert not result.warning
    assert result.mean == pytest.approx(8, abs=0.15)
    low, high = result.interval
    assert low < 8 < high
    assert high - low > 0.01
    assert result.sample is not None
    assert result.sample.population == result.sample.size == 656


def test_what_if_follows_arrows_when_nodes_are_listed_out_of_order() -> None:
    network, graph = linear_what_if_fit()
    reordered = CausalGraph(version=graph.version,
                            nodes=[graph.nodes[1], graph.nodes[0], graph.nodes[2]],
                            edges=graph.edges)

    result = bayesian_network.what_if_of(
        network, reordered, "days", node="staffing", value=1.5, seed=43, level=0.99,
    )

    assert not result.warning
    assert result.mean == pytest.approx(8, abs=0.15)


def test_what_if_withholds_a_value_seen_only_in_validation() -> None:
    network, graph = linear_what_if_fit()
    result = bayesian_network.what_if_of(
        network, graph, "days", node="staffing", value=50.0, seed=43,
    )

    assert result.mean is None
    assert result.interval is None
    assert result.sample is None
    assert "Training" in result.warning


def test_what_if_caps_the_sample_and_estimates_a_yes_no_rate() -> None:
    settings = np.repeat(["standard", "express"], 6_000)
    outcome = np.r_[np.tile([False, False, False, True], 1_500),
                    np.tile([False, True, True, True], 1_500)]
    columns = split_columns({"service": settings, "on_time": outcome})
    columns["service"] = pd.Series(pd.Categorical(settings), name="service")
    columns["on_time"] = pd.Series(pd.Categorical(outcome, categories=[False, True]),
                                   name="on_time")
    graph = drawn_graph({"service level": ["service"], "delivery": ["on_time"]},
                        [("service level", "delivery")])
    network = bayesian_network.fit_network(columns, graph, keep_rows_for="on_time")

    answer = bayesian_network.what_if_of(
        network, graph, "on_time", node="service level", value="express", seed=43,
    )

    assert not answer.warning
    assert answer.mean == pytest.approx(0.75, abs=0.02)
    assert answer.sample.size == 10_000
    assert answer.sample.population == 11_996


def test_what_if_setting_support_uses_training_even_when_its_parent_is_missing() -> None:
    setting = np.tile([0., 1., 2., 3.], 60)
    parent = np.tile([1., 4., 2., np.nan], 60)
    target = 2 * setting + 1
    columns = split_columns({"parent": parent, "setting": setting, "target": target})
    graph = drawn_graph({"parent": ["parent"], "setting": ["setting"], "target": ["target"]},
                        [("parent", "setting"), ("setting", "target")])
    network = bayesian_network.fit_network(columns, graph, keep_rows_for="target")

    answer = bayesian_network.what_if_of(network, graph, "target", node="setting", value=3)

    assert not answer.warning
    assert answer.mean == pytest.approx(7)


def what_if_job(node_count: int) -> Callable[[], object]:
    """Time draws through a chain with one live parent, excluding all fitting."""
    rng = np.random.default_rng(185)
    values = {"value_0": np.linspace(-1.0, 1.0, 2004)}
    nodes = {"node_0": ["value_0"]}
    edges = []
    for index in range(1, node_count):
        column = f"value_{index}"
        values[column] = values[f"value_{index - 1}"] + rng.normal(0.0, 0.1, 2004)
        nodes[f"node_{index}"] = [column]
        edges.append((f"node_{index - 1}", f"node_{index}"))
    graph = drawn_graph(nodes, edges)
    target = f"value_{node_count - 1}"
    network = bayesian_network.fit_network(split_columns(values), graph, keep_rows_for=target)
    return lambda: bayesian_network.what_if_of(
        network, graph, target, node="node_0", value=0.0, seed=43, level=0.9)


@pytest.mark.slow
@pytest.mark.scaling
def test_what_if_time_scales_and_peak_stays_flat_as_nodes_double() -> None:
    scaling.check_time_scales(what_if_job, (8, 16))
    scaling.check_peak_flat(what_if_job, (8, 16))


def fit_job(rows: int, node_count: int) -> Callable[[], object]:
    """One numeric parent and independently noisy child Nodes with equal-sized designs."""
    rng = np.random.default_rng(184)
    parent = rng.normal(size=rows)
    values = {"parent": parent}
    nodes = {"parent": ["parent"]}
    edges = []
    for i in range(node_count - 1):
        name = f"child_{i}"
        values[name] = 2 * parent + rng.normal(size=rows)
        nodes[name] = [name]
        edges.append(("parent", name))
    columns = split_columns(values)
    graph = drawn_graph(nodes, edges)
    return lambda: bayesian_network.fit_network(columns, graph)


@pytest.mark.scaling
def test_network_fit_work_scales_with_rows_and_nodes() -> None:
    scaling.check_time_scales(lambda rows: fit_job(rows, 4), scaling.ROWS)
    scaling.check_time_scales(lambda nodes: fit_job(75_000, nodes), (4, 8))


@pytest.mark.scaling
def test_network_fit_peak_is_nearly_flat_as_the_number_of_nodes_doubles() -> None:
    scaling.check_peak_flat(lambda nodes: fit_job(75_000, nodes), (4, 8))


def test_explore_finishes_and_reports_why_each_named_out_model_was_skipped(
        tmp_path: Path) -> None:
    study = prepared_study(tmp_path / "study")
    run = new_explore_run(study, {"order_value": ["items"]})

    def name_the_models(content: dict[str, object]) -> None:
        content["suite"].update(only=["ols", *OUT_GRAPHICAL_MODELS], search="off")

    edit_run_file(run._folder, name_the_models)
    with fewer_resamples():
        printed = go_to_the_end(run, decide_warned)
    report = html.unescape(report_checks.published_text(run._folder))
    assert "The run is done" in printed[-1]
    for name in OUT_GRAPHICAL_MODELS:
        row = suite_models.model_row(name)
        warning = f'suite.only: The run skips "{name}" because {row.out_reason}.'
        assert f"Warning: {warning}" in printed[-1]
        assert warning in report
