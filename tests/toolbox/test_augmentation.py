"""Class balance and calibration use real held-out rows and Training-only fits."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression

from eda_helper import augmentation
from scaling import ROWS, check_peak_flat, check_time_scales


@pytest.mark.parametrize(("rows", "rare", "expected"), [
    (100, 19, {"none", "balanced"}),
    (100, 20, {"none"}),
    (200_000, 10_000, {"none", "balanced"}),
    (200_001, 10_000, {"none", "balanced", "rare_class_sample"}),
])
def test_default_balance_choices_follow_rarity_and_the_fit_cap(
    rows: int, rare: int, expected: set[str],
) -> None:
    target = np.arange(rows) < rare
    assert set(augmentation.class_balance_choices(target, "boolean", "logit")) == expected


def test_named_or_affordable_oversampling_keeps_the_allowed_model_and_target_scope() -> None:
    target = np.arange(60) < 6
    added = ["smote", "borderline_smote", "adasyn", "noise", "mixup", "synthetic_rows"]
    affordable = ["random_oversampling", "smote_nc"]
    choices = augmentation.class_balance_choices(
        target, "boolean", "linear_svm", added=added, affordable=affordable,
    )
    assert set(choices) == {"none", "balanced", "random_oversampling", "smote", "smote_nc"}
    strong = augmentation.class_balance_choices(
        target, "boolean", "gradient_boosting", added=added, affordable=affordable,
    )
    assert {"smote", "smote_nc"}.isdisjoint(strong)
    for kind in ("numeric", "integer", "ordinal"):
        choices = augmentation.class_balance_choices(
            target.astype(int), kind, "linear_svm", added=added, affordable=affordable,
        )
        assert set(choices) == {"none"}


def test_named_row_selection_returns_only_training_omissions_by_reason() -> None:
    training = np.array([0, 2, 4, 6, 8])
    unusual = np.array([False, True, True, False, False, False, False, False, False])
    years = np.array([2022, 2019, 2020, 2022, 2019, 2022, 2021, 2022, 2022])
    plain = augmentation.training_selection_of(training, unusual=unusual, years=years)
    np.testing.assert_array_equal(plain.positions, training)
    assert plain.omissions == {}
    selected = augmentation.training_selection_of(
        training, added=["without_unusual_rows", "without_years:2019,2020"],
        unusual=unusual, years=years,
    )
    np.testing.assert_array_equal(selected.positions, [0, 6, 8])
    np.testing.assert_array_equal(selected.omissions["without_unusual_rows"], [2])
    np.testing.assert_array_equal(selected.omissions["without_years:2019,2020"], [2, 4])


def test_stratum_weights_follow_training_rows_only_when_named() -> None:
    target = np.array([0, 1, 0, 0])
    predictors = np.arange(len(target))[:, None]
    strata = np.array([0.5, 1.5, 2.5, 0.5])
    plain = augmentation.training_fit_of(predictors, target, stratum_weights=strata, seed=12)
    assert plain.weights is None or np.all(plain.weights == 1)
    weighted = augmentation.training_fit_of(
        predictors, target, fit_weights="stratum", stratum_weights=strata, seed=12,
    )
    np.testing.assert_array_equal(weighted.weights, strata)
    assert weighted.real_count == len(target)
    assert not weighted.synthetic.any()


def test_balanced_weights_and_prior_shift_recover_the_planted_prevalence() -> None:
    # The real yes shares in the two equally sized groups are 5% and 15%.
    predictors = np.repeat([0.0, 1.0], 100)[:, None]
    target = np.r_[np.arange(100) < 5, np.arange(100) < 15]
    fit = augmentation.training_fit_of(predictors, target, method="balanced", seed=12)
    no_weight = fit.weights[fit.target == 0].sum()
    yes_weight = fit.weights[fit.target == 1].sum()
    assert no_weight == pytest.approx(yes_weight)
    assert fit.real_count == 200
    model = LogisticRegression(penalty=None, tol=1e-10)
    model.fit(fit.predictors, fit.target, sample_weight=fit.weights)
    raw = model.predict_proba(predictors)[:, 1]
    repaired = fit.repair.predict(raw)
    assert raw.mean() > 0.4
    assert repaired.mean() == pytest.approx(0.10, abs=1e-5)
    np.testing.assert_allclose(repaired[::100], [0.05, 0.15], atol=1e-5)


def test_balanced_multiclass_prior_shift_keeps_normalized_chances_in_class_order() -> None:
    target = np.repeat([0, 1, 2], [70, 20, 10])
    fit = augmentation.training_fit_of(
        np.zeros((len(target), 1)), target, method="balanced", seed=12,
    )
    repaired = fit.repair.predict(np.full((2, 3), 1 / 3))
    np.testing.assert_allclose(repaired, [[0.7, 0.2, 0.1], [0.7, 0.2, 0.1]], atol=1e-10)


def _rare_sample_job(rows: int) -> Callable[[], object]:
    positions = np.arange(rows)
    predictors = np.column_stack((positions, positions % 11))
    target = (positions < 10_000).astype(int)

    def job() -> object:
        return augmentation.training_fit_of(
            predictors, target, method="rare_class_sample", seed=12,
        )

    return job


def test_capped_sample_represents_every_class_and_recovers_weighted_class_counts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(augmentation, "SAMPLE_ROWS", 5)
    target = np.repeat([0, 1, 2], [15, 12, 3])
    positions = np.arange(len(target))
    strata = 1.0 + positions % 3
    fit = augmentation.training_fit_of(
        positions[:, None], target, method="rare_class_sample",
        fit_weights="stratum", stratum_weights=strata, seed=12,
    )
    np.testing.assert_array_equal(fit.target, [0, 1, 2, 2, 2])
    np.testing.assert_array_equal(fit.real_positions[-3:], [27, 28, 29])
    np.testing.assert_allclose(
        fit.weights / strata[fit.real_positions], [15, 12, 1, 1, 1],
    )
    assert not fit.synthetic.any()

    monkeypatch.setattr(augmentation, "SAMPLE_ROWS", 4)
    skipped = augmentation.training_fit_of(
        positions[:, None], target, method="rare_class_sample", seed=12,
    )
    assert skipped.real_count == 0
    assert "every class" in skipped.warning


def test_capped_sample_keeps_every_rare_row_and_recovers_real_class_counts() -> None:
    fit = _rare_sample_job(250_000)()
    rare = fit.target == 1
    assert fit.real_count == 200_000
    assert not fit.synthetic.any()
    assert len(np.unique(fit.predictors[:, 0])) == 200_000
    np.testing.assert_array_equal(np.sort(fit.predictors[rare, 0]), np.arange(10_000))
    np.testing.assert_array_equal(fit.weights[rare], np.ones(10_000))
    assert fit.weights[~rare].sum() == pytest.approx(240_000)


@pytest.mark.parametrize("method", ["random_oversampling", "smote", "smote_nc"])
def test_named_oversampling_marks_every_inserted_row_and_stays_within_its_class(
    method: str,
) -> None:
    target = np.arange(60) < 6
    numbers = np.r_[np.arange(6), 1000 + np.arange(54)]
    predictors = numbers[:, None]
    categorical = []
    if method == "smote_nc":
        levels = np.r_[[10, 30, 10, 30, 10, 30], np.full(54, 90)]
        predictors = np.column_stack((numbers, levels))
        categorical = [1]
    fit = augmentation.training_fit_of(
        predictors, target, method=method, categorical=categorical, seed=12,
        oversampling=augmentation.Oversampling(ratio=0.5, neighbours=2, category_ties="random"),
    )
    assert fit.real_count == 60
    assert fit.synthetic.any()
    np.testing.assert_array_equal(fit.predictors[~fit.synthetic], predictors)
    np.testing.assert_array_equal(fit.target[~fit.synthetic], target)
    assert np.all(fit.target[fit.synthetic] == 1)
    generated = fit.predictors[fit.synthetic, 0]
    if method == "random_oversampling":
        assert np.isin(generated, np.arange(6)).all()
    else:
        assert np.all((generated >= 0) & (generated <= 5))
        assert (~np.isin(generated, np.arange(6))).any()
    if method == "smote_nc":
        assert np.isin(fit.predictors[fit.synthetic, 1], [10, 30]).all()


@pytest.mark.parametrize("method", ["random_oversampling", "smote", "smote_nc"])
def test_out_of_fold_sigmoid_reads_real_rows_scored_by_other_units(method: str) -> None:
    # Each Unit has both score groups, with true yes shares of 10% and 20%.
    units = np.repeat(np.arange(12), 20)
    positions = np.arange(len(units))
    scores = np.tile(np.repeat([0.4, 0.8], 10), 12)
    levels = np.where(scores == 0.4, 10, 30)
    # A positive value in an indicator also identifies an interpolated row's source Unit.
    predictors = np.column_stack((units, positions, scores, levels, np.eye(12)[units]))
    target = positions % 10 < np.where(scores == 0.4, 1, 2)
    scored_rows = []

    fitted_folds = []

    def fit_model(fit: augmentation.TrainingFit) -> Callable[[np.ndarray], np.ndarray]:
        training_units = np.flatnonzero(np.any(fit.predictors[:, 4:], axis=0))
        held_units = np.setdiff1d(np.arange(12), training_units)
        assert len(held_units) == 4
        assert not fit.predictors[:, 4 + held_units].any()
        assert fit.synthetic.any()
        np.testing.assert_array_equal(
            np.sort(fit.predictors[~fit.synthetic, 1]),
            positions[~np.isin(units, held_units)],
        )
        fitted_folds.append(held_units)

        def predict(held_out: np.ndarray) -> np.ndarray:
            assert len(held_out) <= 7
            assert np.isin(held_out[:, 0], held_units).all()
            scored_rows.extend(held_out[:, 1])
            return held_out[:, 2]

        return predict

    categorical = [3] if method == "smote_nc" else []
    repair = augmentation.out_of_fold_repair_of(
        predictors, target, units, fit_model, method=method, categorical=categorical,
        seed=12, folds=3, working_bytes=7 * (predictors.shape[1] + 2) * 8,
        oversampling=augmentation.Oversampling(ratio=0.5, neighbours=2, category_ties="random"),
    )
    assert len(fitted_folds) == 3
    np.testing.assert_array_equal(np.sort(scored_rows), positions)
    np.testing.assert_allclose(repair.predict(np.array([0.4, 0.8])), [0.1, 0.2], atol=1e-3)


@pytest.mark.parametrize(("cap_policy", "fit_rows"), [
    pytest.param({}, 16, id="default"),
    pytest.param({"rare_fold_cap": "proportional"}, 16, id="proportional"),
    pytest.param({"rare_fold_cap": "absolute"}, 25, id="absolute"),
])
def test_grouped_rare_sample_keeps_classes_and_scores_all_real_rows(
    monkeypatch: pytest.MonkeyPatch, cap_policy: dict[str, str], fit_rows: int,
) -> None:
    monkeypatch.setattr(augmentation, "SAMPLE_ROWS", 25)
    units = np.repeat(np.arange(6), 10)
    target = np.tile([0] * 5 + [1] * 4 + [2], 6)
    row_numbers = np.arange(len(target))
    predictors = row_numbers[:, None]
    scored = []

    def fit_model(fit: augmentation.TrainingFit) -> Callable[[np.ndarray], np.ndarray]:
        assert fit.real_count == fit_rows
        assert not fit.synthetic.any()
        for code, count in enumerate([20, 16, 4]):
            assert fit.weights[fit.target == code].sum() == pytest.approx(count)
        fit_units = units[fit.predictors[:, 0]]
        np.testing.assert_array_equal(
            np.sort(fit.predictors[fit.target == 2, 0]), np.unique(fit_units) * 10 + 9,
        )

        def predict(holdout: np.ndarray) -> np.ndarray:
            rows = holdout[:, 0]
            assert not np.isin(units[rows], fit_units).any()
            scored.extend(rows)
            score_group = (rows + units[rows]) % 2
            return np.where(score_group[:, None], [0.3, 0.4, 0.3], [0.6, 0.3, 0.1])

        return predict

    repair = augmentation.out_of_fold_repair_of(
        predictors, target, units, fit_model, method="rare_class_sample", seed=12,
        folds=3, **cap_policy,
    )
    np.testing.assert_array_equal(np.sort(scored), row_numbers)
    assert repair.row_count == len(target)
    assert not repair.warning


@pytest.mark.parametrize("cap", [5, 8])
def test_grouped_rare_sample_gives_reason_when_a_fold_cannot_fit_rare_rows_and_every_class(
    monkeypatch: pytest.MonkeyPatch, cap: int,
) -> None:
    monkeypatch.setattr(augmentation, "SAMPLE_ROWS", cap)
    units = np.repeat(np.arange(6), 10)
    target = np.tile([0] * 5 + [1] * 4 + [2], 6)
    predictors = np.arange(len(target))[:, None]

    def fit_model(fit: augmentation.TrainingFit) -> Callable[[np.ndarray], np.ndarray]:
        pytest.fail("The model must not fit a sample that cannot hold every class.")

    repair = augmentation.out_of_fold_repair_of(
        predictors, target, units, fit_model, method="rare_class_sample", seed=12,
        folds=3,
    )
    # The 40-of-60 fold caps are 3 and 5. The fold needs four rare rows and two other rows.
    assert repair.row_count == 0
    assert "every rare row and every class" in repair.warning


@pytest.mark.parametrize("ties", ["lowest", "random"])
def test_smote_nc_keeps_seeded_rows_as_neighbour_and_synthetic_batch_sizes_change(
    ties: str,
) -> None:
    rows = np.arange(80)
    predictors = np.column_stack((rows % 9, rows % 3, rows % 5, rows % 2))
    target = rows < 14
    strata = 1.0 + rows % 3
    policy = augmentation.Oversampling(ratio=1.0, neighbours=4, category_ties=ties)

    def job(budget: int) -> augmentation.TrainingFit:
        return augmentation.training_fit_of(
            predictors, target, method="smote_nc", categorical=[2, 3], seed=12,
            fit_weights="stratum", stratum_weights=strata, oversampling=policy,
            working_bytes=budget,
        )

    one_row = job(64)
    larger_batches = job(2 ** 20)
    np.testing.assert_array_equal(one_row.predictors, larger_batches.predictors)
    np.testing.assert_array_equal(one_row.weights, larger_batches.weights)
    np.testing.assert_array_equal(one_row.synthetic, larger_batches.synthetic)
    assert one_row.synthetic.sum() == 52


@pytest.mark.parametrize(("low", "high", "passed", "bad_parameter"), [
    (2, 8, True, None),
    (1, 7, False, "intercept_interval"),
    (3, 7, False, "slope_interval"),
])
def test_validation_returns_both_real_row_curves_and_checks_slope_and_intercept(
    low: int, high: int, passed: bool, bad_parameter: str | None,
) -> None:
    units = np.repeat(np.arange(20), 20)
    within_unit = np.arange(len(units)) % 20
    low_variation = 2 * (units % 2) - 1
    high_variation = 2 * ((units // 2) % 2) - 1
    actual = within_unit % 10 < np.where(
        within_unit < 10, low + low_variation, high + high_variation,
    )
    before = np.where(within_unit < 10, 0.4, 0.9)
    after = np.where(within_unit < 10, 0.2, 0.8)
    result = augmentation.validation_calibration_of(
        actual, before, after, units, seed=12, level=0.95,
    )
    assert result.passed == passed
    assert bool(result.warning) == (not passed)
    if bad_parameter is not None:
        expected = 0.0 if bad_parameter == "intercept_interval" else 1.0
        lower, upper = getattr(result, bad_parameter)
        assert not lower <= expected <= upper
    for curve, chance in ((result.before, before), (result.after, after)):
        assert curve["rows"].sum() == len(actual)
        assert np.average(curve["predicted_share"], weights=curve["rows"]) == pytest.approx(
            chance.mean(),
        )
        assert np.average(curve["actual_share"], weights=curve["rows"]) == pytest.approx(
            actual.mean(),
        )


def test_validation_intervals_resample_repeated_rows_as_whole_units() -> None:
    units = np.repeat(np.arange(80), 16)
    within_unit = np.arange(len(units)) % 16
    low_yes = np.where(units % 20 < 3, 5, 1)
    actual = within_unit % 8 < np.where(within_unit < 8, low_yes, 8 - low_yes)
    chance = np.where(within_unit < 8, 0.2, 0.8)
    grouped = augmentation.validation_calibration_of(
        actual, chance, chance, units, seed=12, level=0.95,
    )
    independent = augmentation.validation_calibration_of(
        actual, chance, chance, np.arange(len(units)), seed=12, level=0.95,
    )
    lower, upper = grouped.slope_interval
    row_lower, row_upper = independent.slope_interval
    assert upper - lower > row_upper - row_lower


def test_validation_greys_the_check_when_a_unit_resample_has_no_finite_logit() -> None:
    units = np.repeat(np.arange(80), 8)
    actual = np.where(units < 40, units % 5 == 0, units % 5 != 0)
    chance = np.where(units < 40, 0.2, 0.8)
    result = augmentation.validation_calibration_of(
        actual, chance, chance, units, seed=12, level=0.95,
    )
    assert result.slope == pytest.approx(1)
    assert np.isnan(result.slope_interval).all()
    assert not result.passed
    assert "resample" in result.warning


@pytest.mark.slow
@pytest.mark.scaling
def test_capped_rare_sampling_time_scales_and_peak_stays_flat_as_rows_double() -> None:
    check_time_scales(_rare_sample_job, ROWS)
    check_peak_flat(_rare_sample_job, ROWS)
