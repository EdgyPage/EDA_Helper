"""Fold-local Predictor reductions and their replay on other rows."""

from functools import partial

import numpy as np
import pandas as pd
import pytest
import scaling
from pandas.testing import assert_frame_equal

from eda_helper import collinearity, reduction


@pytest.mark.parametrize("model", ["knn", "naive_bayes", "linear_svm", "lda", "qda"])
@pytest.mark.parametrize(("mixed", "expected"), [(False, "pca"), (True, "famd")])
def test_rotation_is_available_for_models_that_try_it_by_default(
    model: str, mixed: bool, expected: str,
) -> None:
    choices = reduction.reduction_choices(model, "boolean", max_vif=1, terms=3, mixed=mixed)
    assert set(choices) == {expected}


@pytest.mark.parametrize(
    ("model", "target_type", "max_vif", "terms", "class_count", "expected"),
    [
        ("shallow_tree", "boolean", 10, 20, 2, set()),
        ("shallow_tree", "boolean", float("inf"), 20, 2, {"cluster_means"}),
        ("logit", "boolean", 10, 100, 2, set()),
        ("logit", "boolean", 10.01, 100, 2, {"cluster_means", "pca"}),
        ("logit", "boolean", 10, 101, 2, {"pca"}),
        ("ols", "numeric", 1, 20, 0, {"pls"}),
        ("poisson", "integer", 1, 20, 0, set()),
        ("multinomial_logit", "categorical", 1, 20, 2, set()),
        ("multinomial_logit", "categorical", 1, 20, 3, {"lda"}),
    ],
)
def test_reduction_choices_use_the_training_vif_term_and_target_limits(
    model: str, target_type: str, max_vif: float, terms: int, class_count: int,
    expected: set[str],
) -> None:
    choices = reduction.reduction_choices(
        model, target_type, max_vif=max_vif, terms=terms, class_count=class_count,
    )
    assert set(choices) == expected


def test_cluster_means_keep_member_names_and_standardize_in_training_units() -> None:
    columns = {
        "temperature": pd.Series([1.0, 1.0, 3.0, 3.0] * 2 + [3.0]),
        "pressure": pd.Series([80.0, 80.0, 120.0, 120.0] * 2 + [140.0]),
        "shift_length": pd.Series([5.0, 9.0, 5.0, 9.0] * 2 + [7.0]),
    }
    training = np.arange(8)
    training_columns = {name: column.iloc[training] for name, column in columns.items()}
    proposals = collinearity.pruning_proposals(
        training_columns, list(columns), [], "table:collinearity",
    )
    groups = [proposal.columns for proposal in proposals]
    assert groups == [["temperature", "pressure"]]
    fit = reduction.fit_reduction(columns, training, method="cluster_means", groups=groups)
    scores = fit.transform(columns, np.array([8, 0, 3]))
    assert scores.shape == (3, 2)
    assert scores["shift_length"].tolist() == [7.0, 5.0, 9.0]
    component = scores.columns.drop("shift_length").item()
    members = fit.loadings[fit.loadings["component"] == component]
    assert set(members["predictor"]) == {"temperature", "pressure"}
    # The new row is one Training standard deviation above the temperature mean
    # and two above the pressure mean, giving a mean score of 1.5.
    np.testing.assert_allclose(scores[component], [1.5, -1.0, 1.0])


@pytest.mark.parametrize(("correlation", "n_components"), [(0.78, 2), (0.84, 1)])
def test_pca_keeps_the_smallest_training_basis_explaining_at_least_ninety_percent(
    correlation: float, n_components: int,
) -> None:
    first = np.array([-1.0, -1.0, 1.0, 1.0])
    independent = np.array([-1.0, 1.0, -1.0, 1.0])
    second = correlation * first + np.sqrt(1 - correlation**2) * independent
    columns = {
        "temperature": pd.Series([*first, 6.0, 2.0]),
        "pressure": pd.Series([*second, 2.0, 6.0]),
    }
    training = np.arange(4)
    fit = reduction.fit_reduction(columns, training, method="pca")
    training_scores = fit.transform(columns, training)
    assert training_scores.shape == (4, n_components)
    # Both Training columns have unit variance and the first axis follows their sum.
    retained = training_scores.to_numpy().var(axis=0).sum() / 2
    assert retained == pytest.approx(1 if n_components == 2 else 0.92)
    assert set(fit.loadings["predictor"]) == set(columns)
    assert set(fit.loadings["component"]) == set(training_scores.columns)

    future = np.array([5, 4])
    held_out_scores = fit.transform(columns, future)
    np.testing.assert_allclose(np.abs(held_out_scores.iloc[:, 0]), np.sqrt(32))
    changed = {"temperature": columns["temperature"].copy(), "pressure": columns["pressure"]}
    changed["temperature"].iloc[future] = [1e9, -1e9]
    refitted = reduction.fit_reduction(changed, training, method="pca")
    assert_frame_equal(fit.loadings, refitted.loadings)
    assert_frame_equal(held_out_scores, refitted.transform(columns, future))


def test_famd_uses_training_level_frequencies_and_keeps_mixed_predictor_labels() -> None:
    columns = {
        "days": pd.Series([0.0, 0.0, 0.0, 4.0, 1.0, 1.0]),
        "site": pd.Series(pd.Categorical(["west", "west", "west", "east", "west", "east"])),
    }
    training = np.arange(4)
    future = np.array([4, 5])
    fit = reduction.fit_reduction(columns, training, method="famd")
    scores = fit.transform(columns, future)
    assert scores.shape == (2, 1)
    assert set(fit.loadings["component"]) == set(scores.columns)
    assert set(fit.loadings["predictor"]) == {"days", "site"}
    assert set(fit.loadings.loc[fit.loadings["predictor"] == "site", "level"]) == {
        "west", "east",
    }
    # The number and category each contribute unit inertia and lie on one axis.
    # At the Training mean of days, the score difference is the category contrast
    # divided by sqrt(2), using probabilities 3/4 and 1/4 for its two indicators.
    assert abs(scores.iloc[0, 0] - scores.iloc[1, 0]) == pytest.approx(np.sqrt(8 / 3))

    changed = {
        "days": pd.Series([0.0, 0.0, 0.0, 4.0, -1e9, 1e9]),
        "site": pd.Series(pd.Categorical(["west", "west", "west", "east", "north", "north"])),
    }
    refitted = reduction.fit_reduction(changed, training, method="famd")
    assert_frame_equal(fit.loadings, refitted.loadings)
    assert_frame_equal(scores, refitted.transform(columns, future))


def _projection_data() -> tuple[dict[str, pd.Series], np.ndarray, np.ndarray]:
    units = np.tile(np.arange(8), 12)
    class_codes = np.repeat(np.arange(3), 32)
    rng = np.random.default_rng(24)
    columns = {
        "temperature": pd.Series(
            np.array([-4.0, 4.0, 0.0])[class_codes] + rng.normal(scale=0.15, size=96),
        ),
        "pressure": pd.Series(
            np.array([-3.0, -3.0, 6.0])[class_codes] + rng.normal(scale=0.15, size=96),
        ),
        "shift_length": pd.Series(rng.normal(scale=5, size=96)),
    }
    return columns, np.array(["slow", "regular", "fast"])[class_codes], units


@pytest.mark.parametrize("method", ["pls", "lda"])
def test_supervised_folds_leave_whole_units_and_future_rows_out_of_the_fit(method: str) -> None:
    columns, classes, units = _projection_data()
    target = columns["shift_length"].to_numpy(copy=True) if method == "pls" else classes
    training = np.flatnonzero(units < 6)
    folds_of = partial(
        reduction.reduction_folds_of, training=training, method=method, units=units, folds=3,
    )
    folds = list(folds_of(columns, target))
    assert len(folds) == 3
    held_out = np.concatenate([fold.held_out for fold in folds])
    np.testing.assert_array_equal(np.sort(held_out), training)
    for fold in folds:
        scored_units = np.unique(units[fold.held_out])
        np.testing.assert_array_equal(
            np.sort(fold.held_out), training[np.isin(units[training], scored_units)],
        )
        excluded = np.union1d(fold.held_out, np.flatnonzero(units >= 6))
        changed_columns = {name: values.copy() for name, values in columns.items()}
        changed_columns["temperature"].iloc[excluded] += 1e8
        changed_target = target.copy()
        changed_target[excluded] = 1e8 if method == "pls" else "new"
        for changed in folds_of(changed_columns, changed_target):
            if np.array_equal(changed.held_out, fold.held_out):
                assert_frame_equal(fold.fit.loadings, changed.fit.loadings)
                original_scores = fold.fit.transform(columns, fold.held_out)
                assert_frame_equal(
                    original_scores, changed.fit.transform(columns, fold.held_out),
                )
                assert set(fold.fit.loadings["component"]) == set(original_scores.columns)
                assert set(fold.fit.loadings["predictor"]) == set(columns)
                break
        else:
            pytest.fail("Changing excluded values changed the Unit fold assignment.")


def test_pls_uses_the_training_target_in_its_projection() -> None:
    columns, _, units = _projection_data()
    training = np.flatnonzero(units < 6)
    target = columns["shift_length"].to_numpy()
    for fold in reduction.reduction_folds_of(
        columns, target, training, method="pls", units=units, folds=3,
    ):
        scores = fold.fit.transform(columns, fold.held_out).iloc[:, 0]
        assert abs(np.corrcoef(scores, target[fold.held_out])[0, 1]) > 0.95


def test_lda_replays_class_separation_on_units_it_did_not_fit() -> None:
    columns, classes, units = _projection_data()
    training = np.flatnonzero(units < 6)
    for fold in reduction.reduction_folds_of(
        columns, classes, training, method="lda", units=units, folds=3,
    ):
        scores = fold.fit.transform(columns, fold.held_out)
        assert scores.shape == (len(fold.held_out), 2)
        scored_classes = classes[fold.held_out]
        centres = scores.groupby(scored_classes).mean()
        within = scores - centres.loc[scored_classes].set_axis(scores.index)
        radius = np.linalg.norm(within, axis=1).max()
        for first, second in [("slow", "regular"), ("slow", "fast"), ("regular", "fast")]:
            assert np.linalg.norm(centres.loc[first] - centres.loc[second]) > 4 * radius


def _pca_fit_at(rows: int, width: int) -> partial:
    rng = np.random.default_rng(24)
    columns = {f"predictor_{index}": pd.Series(rng.normal(size=rows)) for index in range(width)}
    return partial(
        reduction.fit_reduction, columns, np.arange(rows), method="pca", working_bytes=2**20,
    )


@pytest.mark.slow
@pytest.mark.scaling
def test_pca_fit_scales_with_training_rows_and_keeps_working_memory_flat() -> None:
    job_at = partial(_pca_fit_at, width=8)
    scaling.check_time_scales(job_at, scaling.ROWS)
    scaling.check_peak_flat(job_at, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_pca_fit_scales_with_the_number_of_columns_at_fixed_row_count() -> None:
    scaling.check_time_scales(partial(_pca_fit_at, 50_000), (8, 16))


@pytest.mark.slow
def test_rows_past_the_model_sample_cap_still_contribute_to_pca() -> None:
    trend = np.tile([-1.0, -1.0, 1.0, 1.0], 125_000)
    independent = np.tile([-1.0, 1.0, -1.0, 1.0], 125_000)
    second = trend.copy()
    second[200_000:] = independent[200_000:]
    trend[-1] = 1000.0
    columns = {"trend": pd.Series(trend), "staffing": pd.Series(second)}
    fit = reduction.fit_reduction(
        columns, np.arange(len(trend)), method="pca", working_bytes=2**20,
    )
    # Just the first 200,000 rows are collinear. The full two-axis projection
    # preserves distances after standardizing, including the last Training value.
    future = {"trend": pd.Series([0.0, 1.0]), "staffing": pd.Series([0.0, 0.0])}
    scores = fit.transform(future, np.arange(2))
    assert scores.shape == (2, 2)
    n = len(trend)
    variance = (n - 1 + 1000**2) / n - (999 / n)**2
    score_distance = np.linalg.norm(scores.iloc[1] - scores.iloc[0])
    assert score_distance == pytest.approx(1 / np.sqrt(variance))
