"""The Bayesian network on a drawn Causal graph."""

from __future__ import annotations

import html
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scaling

from eda_helper import bayesian_network, costs, run_summary, steps_explore, suite_models
from eda_helper.artifacts import artifact_of
from eda_helper.clean_dataset import PART_COLUMN, PARTS
from eda_helper.graph import AttachedDataset, CausalGraph, Node
from eda_helper.records import StepResult
from test_costs import AT_A_MILLION_ROWS
from test_steps_explore import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                                new_explore_run, prepared_study)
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
    network = steps_explore._ExploreNetwork(version=graph.version, fit=fitted.fits["target"],
                                             rows=fitted.target_rows, sizes=fitted.sizes)
    validation, fits = steps_explore._with_network_fit(
        ordinary, suite_models.ModelFits(fits=[baseline], warnings=[]), network)

    name = suite_models.model_name_of("bayesian_network", "full")
    assert name in {fit.name for fit in fits.fits}
    assert np.count_nonzero(validation.part == suite_models.VALIDATION) == 8
    held_out, chosen, unavailable = steps_explore._confirmation_scope(validation, [name])
    assert unavailable and chosen == []
    scores = suite_models.confirmation_scores_of(fits.fits, chosen, held_out, 0)
    assert set(scores.predictions) == {baseline.name}
    assert len(scores.positions) == 8
    result = steps_explore._confirmation_scores_result(
        "target", held_out, scores, [name], False, unavailable=unavailable)
    assert "Confirmation score is unavailable" in result.artifacts[0].caption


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

    steps_explore._add_pooling_evidence(result, fitted.target_rows, model="bayesian_network")

    evidence = artifact_of(result, "table:pooled-levels-target-bayesian_network")
    assert list(evidence.data["level"]) == ["rare"]
    (entry,) = result.lineage_entries
    assert entry.artifact_id == evidence.id and entry.column == "parent"
    assert "Bayesian network" in entry.reason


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
    report = html.unescape((run._folder / "report.html").read_text(encoding="utf-8"))
    assert "The run is done" in printed[-1]
    for name in OUT_GRAPHICAL_MODELS:
        row = suite_models.model_row(name)
        warning = f'suite.only: The run skips "{name}" because {row.out_reason}.'
        assert f"Warning: {warning}" in printed[-1]
        assert warning in report
