"""Markov blankets and Gaussian graphical models on planted structure."""

from __future__ import annotations

import inspect
import re
from functools import partial

import numpy as np
import pytest
import scaling
from sklearn.covariance import GraphicalLassoCV
from sklearn.model_selection import check_cv

from eda_helper import graph_data, graphical_models, intervals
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


def test_same_part_associations_use_only_the_columns_read_by_each_test() -> None:
    rng = np.random.default_rng(17)
    target = rng.normal(size=300)
    signal = target + 0.2 * rng.normal(size=target.size)
    optional = rng.normal(size=target.size)
    optional[:120] = np.nan
    constant = np.zeros(target.size)
    columns = {"optional": optional, "target": target, "signal": signal,
               **dict.fromkeys([f"constant_{i}" for i in range(130)], constant)}
    rows = np.arange(280)
    nominal = [name for name in columns if name.startswith("constant_")]

    first = graph_data.same_part_cross_products(
        columns, nominal=nominal, part="Training", level=0.95, rows=rows)
    reversed_columns = dict(reversed(list(columns.items())))
    second = graph_data.same_part_cross_products(
        reversed_columns, nominal=nominal, part="Training", level=0.95, rows=rows)

    link = graph_data.partial_correlation(first, ["target"], ["signal"], [])
    reversed_link = graph_data.partial_correlation(second, ["target"], ["signal"], [])
    assert link == reversed_link
    assert link.rows == 280
    assert link.strength > 0.9
    adjusted = graph_data.partial_correlation(first, ["target"], ["signal"], ["optional"])
    assert adjusted.rows == 160
    static = graph_data.partial_correlation(first, ["target"], ["constant_0"], [])
    assert static.why_not_testable == "constant_0 has fewer than two observed levels"


def test_same_part_interval_draws_whole_units_with_nonidentical_rows(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 60)
    rng = np.random.default_rng(29)
    units = np.repeat(np.arange(80), 3)
    target = rng.normal(size=80)[units] + 0.3 * rng.normal(size=len(units))
    signal = target + rng.normal(size=80)[units] + 0.3 * rng.normal(size=len(units))
    columns = {"target": target, "signal": signal}
    values = np.column_stack([graph_data.normal_scores_of(column)
                              for column in columns.values()])

    def correlation(sample: np.ndarray) -> float:
        return abs(np.corrcoef(sample.T)[0, 1])

    expected = intervals.unit_resampled_interval(values, units, correlation, 21, 0.95)
    measured = _repeat_link(columns, units)
    assert measured.rows == 240 and measured.units == 80
    assert (measured.low, measured.high) == pytest.approx(expected)

    copied = {name: np.repeat(column, 6) for name, column in columns.items()}
    repeated = _repeat_link(copied, np.repeat(units, 6))
    assert repeated.rows == 1_440 and repeated.units == 80
    assert repeated.threshold == measured.threshold
    assert (repeated.low, repeated.high) == pytest.approx(expected, abs=0.004)

    for budget in (400, 240):
        monkeypatch.setattr(graph_data, "UNIT_PRODUCT_VALUES", budget)
        streamed = _repeat_link(columns, units)
        assert (streamed.low, streamed.high) == pytest.approx(expected)


def _repeat_link(columns: dict[str, np.ndarray], units: np.ndarray
                 ) -> graph_data.PartialCorrelation:
    table = graph_data.same_part_cross_products(
        columns, nominal=[], part="Validation", level=0.95,
        rows=np.arange(len(units)), unit_codes=units)
    measured = graph_data.partial_correlation(table, ["target"], ["signal"], [])
    return graph_data.resampled_partial_correlation(table, measured, seed=21)


def test_repeating_rows_does_not_supply_evidence_for_a_possible_child(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 120)
    target, other, noise = np.random.default_rng(21).normal(size=(3, 90))
    child = target + other + 0.8 * noise
    columns = {"target": np.repeat(target, 8), "other": np.repeat(other, 8),
               "child": np.repeat(child, 8)}
    rows = np.arange(720)
    groups = rows // 8
    grouped = graph_data.same_part_cross_products(
        columns, nominal=[], part="Training", level=0.95, rows=rows, unit_codes=groups)
    distinct = graph_data.same_part_cross_products(
        columns, nominal=[], part="Training", level=0.95, rows=rows, unit_codes=rows)
    from_units = graphical_models.markov_blanket_of(
        grouped, grouped, target="target", predictors=["other", "child"])
    from_rows = graphical_models.markov_blanket_of(
        distinct, distinct, target="target", predictors=["other", "child"])
    assert from_units.predictors == from_rows.predictors == ["child", "other"]
    assert from_rows.found_children == ["child"]
    assert from_units.found_children == []


def test_the_collider_compares_links_on_the_same_rows_when_the_child_is_missing(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 120)
    target, other, noise = np.random.default_rng(21).normal(size=(3, 3600))
    child = target + other + 0.6 * noise
    child[0] = np.nan
    rows = np.arange(len(target))
    columns = {"target": target, "other": other, "child": child}
    table = graph_data.same_part_cross_products(
        columns, nominal=[], part="Training", level=0.95, rows=rows, unit_codes=rows // 3)
    result = graphical_models.markov_blanket_of(
        table, table, target="target", predictors=["other", "child"])
    before, after = result.child_evidence["child"]
    assert before.rows == after.rows == 3_599
    assert before.units == after.units == 1_200
    assert before.high < before.threshold and after.low >= after.threshold


def test_dense_validation_intervals_share_grouped_cross_products(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 24)
    rows = np.arange(3600)
    target = np.random.default_rng(79).normal(size=len(rows))
    noise = np.random.default_rng(17).normal(size=(12, len(rows)))
    columns = {f"signal_{i}": values + target for i, values in enumerate(noise)}
    names = list(columns)
    columns["target"] = target
    columns[names[0]][0] = np.nan
    table = graph_data.same_part_cross_products(
        columns, nominal=[], part="Validation", level=0.95, rows=rows, unit_codes=rows // 3)
    measured = {}
    for name in names:
        given = [other for other in names if other != name]
        measured[name] = graph_data.partial_correlation(table, ["target"], [name], given)
    grouped = graph_data._grouped_products
    terms = []

    def count_grouped(basis: object, first: np.ndarray, second: np.ndarray) -> np.ndarray:
        terms.append(len(first))
        return grouped(basis, first, second)

    monkeypatch.setattr(graph_data, "_grouped_products", count_grouped)
    shared = graph_data.resampled_partial_correlations(table, measured, seed=27)
    assert len(terms) == 2
    for name in names[:2]:
        independent = graph_data.resampled_partial_correlation(table, measured[name], seed=27)
        assert shared[name].rows == 3_599
        assert (shared[name].low, shared[name].high) == pytest.approx(
            (independent.low, independent.high))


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


def test_the_gaussian_graph_takes_its_rows_as_given_with_no_training_positions() -> None:
    # Every caller passes the Training rows' values alone, so the fit takes no positions.
    parameters = inspect.signature(graphical_models.gaussian_graphical_model_of).parameters
    assert "training" not in parameters


def test_the_gaussian_graph_keeps_signed_direct_links_on_training_normal_scores() -> None:
    # The caller passes the Training rows alone, so rows past them never reach the fit.
    columns = _sparse_number_columns(32_000)
    training = np.arange(16_000)
    unit_codes = np.arange(32_000) // 4
    fit = partial(graphical_models.gaussian_graphical_model_of,
                  unit_codes=unit_codes[training], seed=15)
    first = fit({name: values[training] for name, values in columns.items()})
    perturbed = {name: values.copy() for name, values in columns.items()}
    perturbed["last"][16_000:] = 50_000 * perturbed["first"][16_000:]
    second = fit({name: values[training] for name, values in perturbed.items()})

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
        {name: values[training] for name, values in columns.items()},
        unit_codes=unit_codes[training], seed=15,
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


def test_the_gaussian_fit_keeps_reported_work_separate_from_the_iteration_limit(
        monkeypatch: pytest.MonkeyPatch) -> None:
    seen = []
    fit = GraphicalLassoCV.fit

    def measured(estimator: GraphicalLassoCV, *args: object,
                 **options: object) -> GraphicalLassoCV:
        fitted = fit(estimator, *args, **options)
        seen.append(fitted)
        return fitted

    monkeypatch.setattr(GraphicalLassoCV, "fit", measured)
    result = graphical_models.gaussian_graphical_model_of(
        _sparse_number_columns(800), unit_codes=None, seed=25)

    estimator, = seen
    grid = estimator.cv_results_["alphas"]
    assert grid[-1] == 0
    assert result.penalties_tried == len(grid) - 1
    assert result.final_iterations == estimator.n_iter_
    assert result.iteration_limit == estimator.max_iter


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
        unit_codes=np.arange(rows) // 4, seed=15,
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
        {"first": first, "second": second},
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
