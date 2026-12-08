"""Markov blankets and Gaussian graphical models on planted structure."""

from __future__ import annotations

import re
from functools import partial

import numpy as np
import pytest
import scaling
from sklearn.covariance import GraphicalLassoCV
from sklearn.model_selection import check_cv

from eda_helper import graph_data, graphical_models
from eda_helper.graph import AttachedDataset, CausalGraph, Node
from eda_helper.records import UndirectedEdge


def _collider_columns(rows: int, seed: int, *, spouse_weight: float = 1.0,
                      held_out_weight: float = 0.0,
                      ) -> dict[str, np.ndarray]:
    """Grandparent → parent → target → child → downstream, with spouse → child."""
    rng = np.random.default_rng(seed)
    (grandparent, parent_noise, target_noise, spouse, child_noise, next_noise, drawn_spouse,
     held_out) = rng.normal(size=(8, rows))
    parent = 0.5 * grandparent + parent_noise
    target = 0.8 * parent + target_noise
    child = 1.2 * target + spouse_weight * spouse + child_noise
    held_out += held_out_weight * target
    return {
        "grandparent": grandparent, "parent": parent, "target": target, "spouse": spouse,
        "child": child, "downstream": 0.48 * child + next_noise, "drawn_spouse": drawn_spouse,
        "held_out": held_out,
    }


def _table(columns: dict[str, np.ndarray], part: str) -> graph_data.CrossProductTable:
    return graph_data.cross_product_table(
        columns, {column: [column] for column in columns},
        nominal=[], part=part, level=0.95,
    )


def test_the_blanket_names_the_collider_child_and_checks_its_members_on_validation() -> None:
    columns = _collider_columns(24_000, seed=31)
    training = _table(columns, "Training")
    # A strong link seen only on Validation must contribute no Predictor to the blanket.
    validation = _table(
        _collider_columns(17_000, seed=52, spouse_weight=0.7, held_out_weight=1.5),
        "Validation",
    )
    other_validation = _table(
        _collider_columns(17_000, seed=52, spouse_weight=0.15, held_out_weight=1.5),
        "Validation",
    )
    predictors = [name for name in columns if name != "target"]
    first = graphical_models.markov_blanket_of(
        training, validation, target="target", predictors=predictors,
    )
    second = graphical_models.markov_blanket_of(
        training, other_validation, target="target", predictors=predictors,
    )

    assert set(first.predictors) == {"parent", "child", "spouse"}
    assert set(first.found_children) == {"child"}
    assert second.predictors == first.predictors
    assert second.found_children == first.found_children
    assert set(first.validation) == set(first.predictors)
    for name, measured in first.validation.items():
        assert measured.part == "Validation"
        assert measured.rows == 17_000
        assert measured.low < measured.strength < measured.high
        given = [other for other in first.predictors if other != name]
        expected = graph_data.partial_correlation(validation, ["target"], [name], given)
        assert measured.strength == pytest.approx(expected.strength)
        assert (measured.low, measured.high) == pytest.approx((expected.low, expected.high))
    assert second.validation["spouse"].strength < first.validation["spouse"].low


def test_the_blanket_removes_a_proxy_after_its_two_sources_enter() -> None:
    rng = np.random.default_rng(45)
    first, second, target_noise, proxy_noise = rng.normal(size=(4, 40_000))
    combined = first + second
    columns = {"target": combined + 0.8 * target_noise, "first": first, "second": second,
               "proxy": combined + 0.7 * proxy_noise}
    # The proxy has the strongest marginal link, which disappears given its two sources.
    found = graphical_models.markov_blanket_of(
        _table(columns, "Training"), _table(columns, "Validation"),
        target="target", predictors=["first", "second", "proxy"],
    )

    assert set(found.predictors) == {"first", "second"}


def test_the_blanket_excludes_a_link_below_the_graph_check_threshold() -> None:
    rng = np.random.default_rng(105)
    target, noise = rng.normal(size=(2, 50_000))
    # This sample's strength is about 0.015, below 0.02 despite its precise interval.
    columns = {"target": target, "weak": 0.018 * target + noise}
    found = graphical_models.markov_blanket_of(
        _table(columns, "Training"), _table(columns, "Validation"),
        target="target", predictors=["weak"],
    )

    assert not found.predictors


def test_the_drawn_blanket_compares_parents_children_and_their_other_parents() -> None:
    columns = _collider_columns(24_000, seed=31)
    found = graphical_models.markov_blanket_of(
        _table(columns, "Training"),
        _table(_collider_columns(17_000, seed=52, spouse_weight=0.7), "Validation"),
        target="target", predictors=[name for name in columns if name != "target"],
    )
    drawn_columns = ("grandparent", "parent", "target", "drawn_spouse", "child", "downstream")
    drawn = CausalGraph(
        version="causal-graph-1",
        nodes=[
            Node(name=name.replace("_", " ").title(),
                 datasets=[AttachedDataset(dataset="clean-orders-1", columns=[name],
                                           unit_key="unit")])
            for name in drawn_columns
        ],
        edges=[("Grandparent", "Parent"), ("Parent", "Target"), ("Target", "Child"),
               ("Drawn Spouse", "Child"), ("Child", "Downstream")],
    )
    comparison = graphical_models.blanket_comparison_of(drawn, target="target", blanket=found)

    assert set(comparison.both) == {"parent", "child"}
    assert list(comparison.only_in_graph) == ["drawn_spouse"]
    assert list(comparison.only_in_data) == ["spouse"]
    sentence = comparison.sentence.lower()
    assert "the data and the drawn graph agree on 2 of 4" in sentence
    figures = re.search(
        r"the data finds a link the graph lacks between ['\"]?spouse['\"]? and "
        r"the target \(([\d.]+), ([\d.]+) to ([\d.]+)\)", sentence,
    )
    assert figures is not None
    measured = found.validation["spouse"]
    assert tuple(map(float, figures.groups())) == pytest.approx(
        (measured.strength, measured.low, measured.high), abs=0.005,
    )


def _sparse_number_columns(rows: int, width: int = 4) -> dict[str, np.ndarray]:
    """First and last are only marginally related through middle. Apart is independent."""
    rng = np.random.default_rng(15)
    first, middle_noise, last_noise, apart = rng.normal(size=(4, rows))
    middle = 0.8 * first + 0.6 * middle_noise
    last = -0.7 * middle + np.sqrt(0.51) * last_noise
    columns = {"first": np.exp(first), "middle": middle, "last": np.exp(last), "apart": apart}
    for index in range(width - len(columns)):
        columns[f"independent_{index}"] = rng.normal(size=rows)
    return columns


def test_the_gaussian_graph_keeps_signed_direct_links_on_training_normal_scores() -> None:
    columns = _sparse_number_columns(32_000)
    training = np.arange(16_000)
    unit_codes = np.arange(32_000) // 4
    fit = partial(graphical_models.gaussian_graphical_model_of, training=training,
                  unit_codes=unit_codes, seed=15)
    first = fit(columns)
    perturbed = {name: values.copy() for name, values in columns.items()}
    perturbed["last"][16_000:] = 50_000 * perturbed["first"][16_000:]
    second = fit(perturbed)

    assert first.edges == second.edges
    assert all(isinstance(edge, UndirectedEdge) for edge in first.edges)
    strengths = {frozenset((edge.first, edge.second)): edge.partial_correlation
                 for edge in first.edges}
    # The normal-score chain has no first–last edge after middle is taken into account.
    assert strengths == pytest.approx({
        frozenset(("first", "middle")): 0.69,
        frozenset(("middle", "last")): -0.51,
    }, abs=0.04)


def test_the_penalty_is_chosen_on_a_capped_training_sample_with_five_unit_folds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rows = 500_000
    columns = _sparse_number_columns(rows)
    training = np.arange(0, rows, 2)
    unit_codes = np.arange(rows) // 8
    for values in columns.values():
        values[1::2] = np.nan
    seen_folds = []

    def inspect_fit(estimator: GraphicalLassoCV, values: np.ndarray, y: object = None,
                    **fit_options: object) -> GraphicalLassoCV:
        assert values.shape == (200_000, 4)
        assert np.isfinite(values).all()
        bounds = np.quantile(values, [0.1, 0.9], axis=0)
        expected = np.array([[-1.28] * 4, [1.28] * 4])
        assert bounds == pytest.approx(expected, abs=0.02)
        cv = check_cv(estimator.cv)
        seen_folds.extend(cv.split(values, y, groups=fit_options.get("groups")))
        estimator.precision_ = np.eye(values.shape[1])
        estimator.alpha_ = 0.1
        estimator.cv_results_ = {"alphas": np.array([0.1]), "mean_test_score": np.array([0.0])}
        return estimator

    monkeypatch.setattr(GraphicalLassoCV, "fit", inspect_fit)
    result = graphical_models.gaussian_graphical_model_of(
        columns, training=training, unit_codes=unit_codes, seed=15,
    )

    assert result.sample.population == 250_000
    assert result.sample.size == 200_000
    assert len(np.unique(result.sample.rows)) == 200_000
    assert result.sample.seed == 15
    sampled_units = unit_codes[training[result.sample.rows]]
    assert len(seen_folds) == 5
    for fit_rows, held_rows in seen_folds:
        assert np.intersect1d(sampled_units[fit_rows], sampled_units[held_rows]).size == 0
    assert np.array_equal(
        np.sort(np.concatenate([held_rows for _, held_rows in seen_folds])),
        np.arange(200_000),
    )


def _blanket_job_at(rows: int, width: int) -> partial:
    columns = _collider_columns(rows, seed=31)
    rng = np.random.default_rng(67)
    for index in range(width - len(columns) + 1):
        columns[f"independent_{index}"] = rng.normal(size=rows)
    training = _table(columns, "Training")
    validation = _table(columns, "Validation")
    return partial(graphical_models.markov_blanket_of, training, validation, target="target",
                   predictors=[name for name in columns if name != "target"])


def _gaussian_job_at(rows: int, width: int = 4) -> partial:
    return partial(
        graphical_models.gaussian_graphical_model_of, _sparse_number_columns(rows, width),
        training=np.arange(rows), unit_codes=np.arange(rows) // 4, seed=15,
    )


@pytest.mark.slow
@pytest.mark.scaling
def test_the_blanket_work_scales_with_the_predictor_count() -> None:
    scaling.check_time_scales(partial(_blanket_job_at, 24_000), (8, 16))


@pytest.mark.slow
@pytest.mark.scaling
def test_the_blanket_work_and_memory_scale_after_the_cross_products_are_built() -> None:
    job_at = partial(_blanket_job_at, width=8)
    scaling.check_time_scales(job_at, scaling.ROWS)
    scaling.check_peak_flat(job_at, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_gaussian_graph_work_scales_with_number_column_count() -> None:
    scaling.check_time_scales(partial(_gaussian_job_at, 16_000), (4, 8))


@pytest.mark.slow
@pytest.mark.scaling
def test_the_gaussian_graph_work_and_memory_scale_after_the_training_sample_cap() -> None:
    scaling.check_time_scales(_gaussian_job_at, scaling.ROWS)
    scaling.check_peak_flat(_gaussian_job_at, scaling.ROWS)


def test_the_gaussian_graph_skips_when_a_fit_fold_has_constant_columns() -> None:
    rng = np.random.default_rng(4)
    first = np.zeros(200)
    second = np.zeros(200)
    first[:40] = rng.normal(size=40)
    second[:40] = first[:40] + rng.normal(scale=0.1, size=40)
    # One fold holds every row with variation. The fit on its other four Units has
    # zero variance in both columns, so no penalty can be scored on all five folds.
    result = graphical_models.gaussian_graphical_model_of(
        {"first": first, "second": second}, training=np.arange(200),
        unit_codes=np.repeat(np.arange(5), 40), seed=15,
    )

    assert result.penalty is None
    assert result.edges == []
    assert "fitting rows of all 5 Unit folds" in result.why_not_fitted


def test_the_gaussian_graph_needs_its_chosen_penalty_scored_on_the_unit_folds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fit_with_unscored_penalty(estimator: GraphicalLassoCV,
                                  values: np.ndarray) -> GraphicalLassoCV:
        estimator.precision_ = np.eye(values.shape[1])
        estimator.alpha_ = 0.1
        estimator.cv_results_ = {"alphas": np.array([0.2, 0.1]),
                                 "mean_test_score": np.array([0.0, -np.inf])}
        return estimator

    monkeypatch.setattr(GraphicalLassoCV, "fit", fit_with_unscored_penalty)
    result = _gaussian_job_at(200)()

    assert result.penalty is None
    assert result.edges == []
    assert "on all 5 Unit folds" in result.why_not_fitted
