"""Prediction intervals, prediction sets and coverage on rows held out from calibration."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest
import scaling
from test_suite_models import EXACT_LOSS, least_quantile_loss_of, quantile_loss_of

from eda_helper import conformal, steps_explore_model_intervals, suite_models
from eda_helper.clean_dataset import PART_COLUMN, PARTS
from eda_helper.refusals import Refused
from eda_helper.segments import Segment


def test_number_intervals_use_the_validation_score_at_the_split_conformal_rank() -> None:
    validation_prediction = np.full(9, 20.0)
    validation_actual = validation_prediction + np.array([-9, 8, -7, 6, -5, 4, -3, 2, -1])
    calibrated = conformal.calibrate_intervals(validation_actual, validation_prediction,
                                              coverage=0.8)

    intervals = calibrated.intervals(np.array([0.0, 10.0]))

    # The eighth of nine absolute errors is 8 at 80% coverage.
    np.testing.assert_array_equal(intervals["lower"], [-8, 2])
    np.testing.assert_array_equal(intervals["upper"], [8, 18])


def test_default_number_intervals_cover_about_nine_in_ten_fresh_rows() -> None:
    rng = np.random.default_rng(203)
    validation = rng.normal(20, 4, size=10_000)
    fresh = rng.normal(20, 4, size=10_000)
    calibrated = conformal.calibrate_intervals(validation, np.full(len(validation), 20))

    intervals = calibrated.intervals(np.full(len(fresh), 20))

    covered = (intervals["lower"] <= fresh) & (fresh <= intervals["upper"])
    assert 0.88 < covered.mean() < 0.92


def test_mondrian_takes_the_widest_level_interval_even_when_column_labels_match() -> None:
    errors = np.repeat([1, 5, 3], [500, 500, 4_200])
    validation_groups = pd.DataFrame({
        "site": np.repeat(["shared", "hill", "plain"], [500, 500, 4_200]),
        "shift": np.repeat(["quiet", "shared", "day"], [500, 500, 4_200]),
    })
    calibrated = conformal.calibrate_intervals(errors, np.zeros(len(errors)),
                                              grouping=validation_groups)
    new_groups = pd.DataFrame({"shift": ["shared", "quiet", "quiet"],
                               "site": ["shared", "hill", "shared"]})

    intervals = calibrated.intervals(np.full(3, 10), grouping=new_groups)

    np.testing.assert_array_equal(intervals["lower"], [5, 5, 9])
    np.testing.assert_array_equal(intervals["upper"], [15, 15, 11])
    assert not intervals["check_this_row"].fillna("").astype(bool).any()


def test_small_and_unseen_levels_use_the_pooled_interval_with_a_reason() -> None:
    errors = np.repeat([1, 3, 5], [500, 4_200, 499])
    validation_groups = pd.DataFrame({"site": np.repeat(["town", "plain", "dock"],
                                                       [500, 4_200, 499])})
    calibrated = conformal.calibrate_intervals(errors, np.zeros(len(errors)),
                                              grouping=validation_groups)
    new_groups = pd.DataFrame({"site": ["dock", "new site", "town"]})

    intervals = calibrated.intervals(np.full(3, 10), grouping=new_groups)

    np.testing.assert_array_equal(intervals["lower"], [7, 7, 9])
    np.testing.assert_array_equal(intervals["upper"], [13, 13, 11])
    reasons = intervals["check_this_row"].fillna("").str.lower()
    assert "pooled" in reasons.iloc[0] and "validation" in reasons.iloc[0]
    assert "pooled" in reasons.iloc[1] and "validation" in reasons.iloc[1]
    assert reasons.iloc[0] != reasons.iloc[1]
    assert not reasons.iloc[2]


def test_sets_use_validation_chances_of_the_actual_class_and_include_ties() -> None:
    actual = np.array(["red", "blue"] * 4 + ["green"])
    validation = pd.DataFrame(
        [[0.75, 0, 0.25], [0, 0.75, 0.25]] * 3
        + [[0.75, 0, 0.25], [0.5, 0.5, 0], [0.75, 0, 0.25]],
        columns=["red", "blue", "green"],
    )
    calibrated = conformal.calibrate_sets(actual, validation, coverage=0.8)
    new = pd.DataFrame({"green": [0.5, 0.25], "blue": [0.5, 0.25], "red": [0.0, 0.5]})

    predictions = calibrated.prediction_sets(new)

    # The eighth nonconformity score is 0.5, so every class at least as likely is included.
    assert [set(classes) for classes in predictions["prediction_set"]] == [
        {"blue", "green"}, {"red"},
    ]


def test_class_sets_can_use_a_level_threshold_or_fall_back_to_pooled() -> None:
    actual = np.repeat("red", 999)
    validation = pd.DataFrame({"red": np.repeat([0.75, 0.25], [500, 499])})
    validation["blue"] = 1 - validation["red"]
    groups = pd.DataFrame({"site": np.repeat(["north", "south"], [500, 499])})
    calibrated = conformal.calibrate_sets(actual, validation, grouping=groups)
    new = pd.DataFrame({"red": [0.25, 0.25, 0.25], "blue": [0.75, 0.75, 0.75]})

    predictions = calibrated.prediction_sets(
        new, grouping=pd.DataFrame({"site": ["north", "south", "new site"]}))

    assert [set(classes) for classes in predictions["prediction_set"]] == [
        {"blue"}, {"red", "blue"}, {"red", "blue"},
    ]
    reasons = predictions["check_this_row"].fillna("")
    assert not reasons.iloc[0]
    assert reasons.iloc[1] and reasons.iloc[2]


def _model_rows_of(noise: np.ndarray, *, later_shift: float) -> suite_models.ModelRows:
    part = np.repeat(PARTS, len(noise) // 3)
    x = np.tile([0.0, 1.0], len(noise) // 2)
    columns = {
        PART_COLUMN: pd.Series(pd.Categorical(part, categories=PARTS, ordered=True)),
        "wait": pd.Series(10 + 2 * x + noise + later_shift * (part != "training")),
        "staff": pd.Series(x),
    }
    return suite_models.model_rows_of(columns, "wait", "numeric", {"full": ["staff"]},
                                     seed=4, level=0.95)


@pytest.mark.parametrize("direction", [1, -1])
def test_cqr_fits_both_training_ends_for_a_skewed_target_and_calibrates_on_validation(
        direction: int) -> None:
    rng = np.random.default_rng(24)
    rows = _model_rows_of(direction * rng.exponential(3, size=6_000), later_shift=1.5)
    validation = np.arange(2_000, 4_000)
    confirmation = np.arange(4_000, 6_000)
    point_prediction = 10 + 2 * rows.predictors["staff"] + direction * 3

    fitted = conformal.quantile_ends_of(rows, "full", coverage=0.8)
    assert fitted is not None
    validation_ends = fitted.predict(rows, validation)
    lower, upper = validation_ends

    # For the Training noise, the 10th and 90th percentiles are about 0.32 and 6.91.
    center = point_prediction[validation] - direction * 3
    expected_lower, expected_upper = (0.32, 6.91) if direction == 1 else (-6.91, -0.32)
    assert np.mean(lower - center) == pytest.approx(expected_lower, abs=0.6)
    assert np.mean(upper - center) == pytest.approx(expected_upper, abs=0.6)
    calibrated = conformal.calibrate_intervals(
        rows.values[validation], point_prediction[validation], coverage=0.8,
        quantile_ends=validation_ends)

    intervals = calibrated.intervals(point_prediction[confirmation],
                                     quantile_ends=fitted.predict(rows, confirmation))

    covered = (intervals["lower"] <= rows.values[confirmation]) & (
        rows.values[confirmation] <= intervals["upper"])
    assert 0.76 < covered.mean() < 0.84
    left = (point_prediction[confirmation] - intervals["lower"]).mean()
    right = (intervals["upper"] - point_prediction[confirmation]).mean()
    assert direction * (right - left) > 0.5


def test_skew_of_later_targets_does_not_switch_a_symmetric_training_target_to_cqr() -> None:
    rng = np.random.default_rng(25)
    noise = np.concatenate((rng.normal(0, 3, size=2_000), rng.exponential(30, size=4_000)))
    rows = _model_rows_of(noise, later_shift=0)

    assert conformal.quantile_ends_of(rows, "full", coverage=0.9) is None


@pytest.mark.parametrize("time_blocked", [False, True])
def test_confirmation_warns_only_when_a_segments_unit_interval_is_below_the_promise(
        time_blocked: bool) -> None:
    covered = np.repeat(np.tile(np.arange(20), 3) < np.repeat([11, 17, 19], 20), 10)
    units = np.repeat(np.arange(60), 10)
    segments = [
        Segment(name="under", kind="naive", columns=["site"], rows=np.arange(200)),
        Segment(name="unclear", kind="naive", columns=["site"], rows=np.arange(200, 400)),
        Segment(name="meets", kind="naive", columns=["site"], rows=np.arange(400, 600)),
    ]

    result = conformal.coverage_by_segment(covered, units, segments, coverage=0.9,
                                          time_blocked=time_blocked).set_index("segment")

    assert result.loc["under", "coverage"] == pytest.approx(0.55)
    assert result.loc["under", "lower"] < 0.55 < result.loc["under", "upper"] < 0.9
    assert result.loc["unclear", "coverage"] == pytest.approx(0.85)
    assert result.loc["unclear", "lower"] < 0.9 <= result.loc["unclear", "upper"]
    warnings = result["warning"].fillna("")
    assert warnings["under"]
    assert ("drift" in warnings["under"].lower()) == time_blocked
    assert not warnings[["unclear", "meets"]].any()


def _mondrian_job(rows: int, levels: int) -> Callable[[], object]:
    rng = np.random.default_rng(46)
    validation = rng.normal(size=rows)
    predictions = np.zeros(rows)
    groups = pd.DataFrame({"site": pd.Categorical(np.arange(rows) % levels)})

    def job() -> object:
        fitted = conformal.calibrate_intervals(validation, predictions, grouping=groups)
        return fitted.intervals(predictions, grouping=groups)

    return job


@pytest.mark.scaling
def test_mondrian_runtime_scales_with_rows_and_levels() -> None:
    scaling.check_time_scales(lambda rows: _mondrian_job(rows, 40), scaling.ROWS)
    scaling.check_time_scales(lambda levels: _mondrian_job(scaling.ROWS[0], levels), (40, 80))


@pytest.mark.scaling
def test_mondrian_peak_memory_stays_flat_as_levels_double() -> None:
    scaling.check_peak_flat(lambda levels: _mondrian_job(scaling.ROWS[0], levels), (40, 80))


def test_mondrian_treats_missing_values_as_one_level_across_dtypes() -> None:
    errors = np.repeat([1, 3], [500, 4_200])
    groups = pd.DataFrame({"site": pd.Series([np.nan] * 500 + ["office"] * 4_200,
                                             dtype=object)})
    calibrated = conformal.calibrate_intervals(errors, np.zeros(len(errors)), grouping=groups)
    new_groups = pd.DataFrame({"site": pd.Series([None, "unknown", "office"], dtype=object)})

    result = calibrated.intervals(np.full(3, 10), grouping=new_groups)

    np.testing.assert_array_equal(result["upper"], [11, 13, 13])
    assert result.loc[0, "check_this_row"] is None
    assert "unseen" in result.loc[1, "check_this_row"]


@pytest.mark.parametrize("coverage", [0, 1, -0.1, 1.1, np.nan, np.inf])
def test_infeasible_coverage_is_refused_by_each_method(coverage: float) -> None:
    actual = np.ones(2)
    rows = _model_rows_of(np.zeros(6), later_shift=0)
    with pytest.raises(Refused, match="above 0 and below 1"):
        conformal.calibrate_intervals(actual, actual, coverage=coverage)
    with pytest.raises(Refused, match="above 0 and below 1"):
        conformal.calibrate_sets(actual, pd.DataFrame({1: actual}), coverage=coverage)
    with pytest.raises(Refused, match="above 0 and below 1"):
        conformal.quantile_ends_of(rows, "full", coverage=coverage)
    with pytest.raises(Refused, match="above 0 and below 1"):
        conformal.coverage_by_segment(actual.astype(bool), None, [], coverage=coverage)


def test_coverage_below_recommended_range_can_still_calibrate() -> None:
    fit = conformal.calibrate_intervals(np.arange(1, 5), np.zeros(4), coverage=0.5)

    assert fit.intervals(np.zeros(1)).loc[0, "upper"] == 3


def test_few_or_constant_clustered_units_give_no_coverage_warning() -> None:
    covered = np.repeat([False, True, False], [10, 10, 200])
    units = np.repeat(np.arange(22), 10)
    segments = [
        Segment(name="few", kind="naive", columns=[], rows=np.arange(20)),
        Segment(name="constant", kind="naive", columns=[], rows=np.arange(20, 220)),
    ]

    answer = conformal.coverage_by_segment(covered, units, segments).set_index("segment")

    assert answer.loc["few", "coverage"] == 0.5
    assert answer.loc["constant", "coverage"] == 0
    assert answer.loc[["few", "constant"], ["lower", "upper"]].isna().all().all()
    assert answer.loc["few", "warning"] == answer.loc["constant", "warning"] == ""
    assert "Too few distinct Units" in answer.loc["few", "sentence"]
    assert "no spread" in answer.loc["constant", "sentence"]


def test_independent_single_miss_has_a_nonzero_upper_coverage_bound() -> None:
    answer = conformal.coverage_by_segment(np.array([False]), np.array([7]), [])

    assert answer.loc[0, "upper"] == pytest.approx(0.975)
    assert answer.loc[0, "warning"] == ""


def test_cqr_returns_an_empty_interval_when_calibrated_ends_cross() -> None:
    actual = np.zeros(10)
    ends = (np.full(10, -4), np.full(10, 4))
    fitted = conformal.calibrate_intervals(actual, actual, quantile_ends=ends)

    answer = fitted.intervals(np.zeros(1), quantile_ends=(np.array([2]), np.array([4])))

    assert answer.loc[0, "lower"] > answer.loc[0, "upper"]


def test_cqr_s_fits_converge_on_their_least_loss_for_a_wide_tied_long_tailed_target() -> None:
    # On 1,285 rows on Linux, statsmodels' solver took all 100,000 of its steps without
    # converging, so the model got the plainer interval. These are rows of that size and kind,
    # made here: on Windows it converged on them, but short of the least loss.
    training, width = 1_285, 25
    rng = np.random.default_rng(0)
    predictors = rng.normal(size=(training, width))
    target = np.round(np.exp(1.5 * rng.normal(size=training)
                             + 0.3 * np.tanh(predictors[:, 0])))
    columns = {
        PART_COLUMN: pd.Series(pd.Categorical(["training"] * training, categories=PARTS,
                                              ordered=True)),
        "wait": pd.Series(target),
    } | {f"x{position}": pd.Series(predictors[:, position]) for position in range(width)}
    rows = suite_models.model_rows_of(
        columns, "wait", "numeric", {"full": [f"x{position}" for position in range(width)]},
        seed=4, level=0.95)

    fitted = conformal.quantile_ends_of(rows, "full")

    assert fitted is not None
    design = np.column_stack([np.ones(training), predictors])
    for end, quantile, predicted in zip((fitted.lower, fitted.upper), (0.05, 0.95),
                                        fitted.predict(rows, np.arange(training)), strict=True):
        loss = quantile_loss_of(target, predicted, quantile)
        assert loss == pytest.approx(least_quantile_loss_of(target, design, quantile),
                                     rel=EXACT_LOSS)
        (stop,) = end.convergence
        assert stop.stop == suite_models.CONVERGED
        assert 0 < stop.iterations < stop.limit


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize(("width", "sampled"), [(40, False), (80, True)])
def test_cqr_s_fits_stay_within_their_memory_limit(width: int, sampled: bool) -> None:
    # 80 Predictors need a smaller sample than the usual 50,000 rows to stay within it.
    training = 50_000
    rng = np.random.default_rng(22)
    names = [f"x{position}" for position in range(width)]
    columns = {
        PART_COLUMN: pd.Series(pd.Categorical(["training"] * training, categories=PARTS,
                                              ordered=True)),
        "wait": pd.Series(rng.exponential(size=training)),
    } | {name: pd.Series(rng.normal(size=training)) for name in names}
    rows = suite_models.model_rows_of(columns, "wait", "numeric", {"full": names}, seed=4,
                                      level=0.95)
    fitted = []

    peak = scaling.peak_bytes_of(lambda: fitted.append(
        conformal.quantile_ends_of(rows, "full")))

    print(f"Traced peak with {width} Predictors: {peak / 2**20:.0f} MiB")
    assert (fitted[0].lower.sample.size < training) == sampled
    assert peak <= conformal._QUANTILE_FIT_BYTES


def test_cqr_bounds_training_and_replay_without_changing_row_order(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(24)
    rows = _model_rows_of(rng.exponential(3, size=6_000), later_shift=0)
    monkeypatch.setattr(conformal, "_QUANTILE_FIT_BYTES", 64 * 2**10)
    fitted = conformal.quantile_ends_of(rows, "full")
    assert fitted is not None
    assert fitted.lower.sample is not None and fitted.upper.sample is not None
    assert len(rows.predictor_sets["full"]) < fitted.lower.sample.size
    assert fitted.lower.sample.size < rows.quantile_sample.size
    np.testing.assert_array_equal(fitted.lower.sample.rows, fitted.upper.sample.rows)
    positions = np.array([2_000, 4_020, 2_004, 4_024, 2_008, 4_028, 2_012])
    expected = fitted.predict(rows, positions)
    original = conformal.predict_quantile
    chunk_sizes = []

    def track(fit: suite_models.FittedModel, scoped: suite_models.ModelRows,
              chunk: np.ndarray) -> np.ndarray:
        chunk_sizes.append(len(chunk))
        return original(fit, scoped, chunk)

    monkeypatch.setattr(conformal, "_QUANTILE_REPLAY_BYTES", 64)
    monkeypatch.setattr(conformal, "predict_quantile", track)
    np.testing.assert_allclose(fitted.predict(rows, positions), expected)
    assert chunk_sizes == [2, 2, 2, 2, 2, 2, 1, 1]


def test_cqr_refuses_a_fit_that_cannot_hold_enough_training_rows(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(24)
    rows = _model_rows_of(rng.exponential(3, size=6_000), later_shift=0)
    monkeypatch.setattr(conformal, "_QUANTILE_FIT_BYTES", 2**9)

    with pytest.raises(Refused, match="fewer Predictors"):
        conformal.quantile_ends_of(rows, "full")


def _network_ends_job(count: int) -> Callable[[], object]:
    """The two quantile fits a Bayesian network has of its own, on the four columns its graph
    gives it, with their predictions of the Validation rows: `count` rows, half in Training."""
    rng = np.random.default_rng(26)
    parts = np.repeat(PARTS, [count // 2, count // 4, count - count // 2 - count // 4])
    names = [f"x{place}" for place in range(4)]
    columns = {PART_COLUMN: pd.Series(pd.Categorical(parts, categories=PARTS, ordered=True)),
               "wait": pd.Series(rng.exponential(size=count))}
    columns |= {name: pd.Series(rng.normal(size=count)) for name in names}
    rows = suite_models.model_rows_of(columns, "wait", "numeric", {"full": names}, seed=4,
                                      level=0.95)
    validation = np.flatnonzero(rows.part == suite_models.VALIDATION)

    def job() -> object:
        ends, unfit = steps_explore_model_intervals._fitted_quantile_ends(rows, 0.9)
        assert ends is not None and not unfit
        return ends.predict(rows, validation)

    return job


@pytest.mark.scaling
def test_a_network_s_own_quantile_fits_scale_with_the_rows() -> None:
    """The fits read at most 50,000 Training rows, so past that only the predictions grow."""
    scaling.check_time_scales(_network_ends_job, scaling.ROWS)


@pytest.mark.scaling
def test_a_network_s_own_quantile_fits_hold_a_few_columns() -> None:
    scaling.check_peak_grows_at_most(_network_ends_job, scaling.ROWS,
                                     scaling.COLUMN_COPIES_BYTES)


def _segment_job(count: int) -> Callable[[], object]:
    """Pooled 250,000 rows and overlapping 125,000-row Segments, each with 80 Units."""
    rows = np.arange(scaling.ROWS[0])
    units = rows % 80
    covered = rows // 80 % 23 < units % 17 + 4
    segments = []
    for segment in range(count):
        start = segment * 1_500
        positions = np.arange(start, start + 125_000)
        segments.append(Segment(name=str(segment), kind="naive", columns=[], rows=positions))

    def job() -> object:
        return conformal.coverage_by_segment(covered, units, segments)

    return job


@pytest.mark.scaling
def test_confirmation_coverage_scales_with_segment_count() -> None:
    scaling.check_time_scales(_segment_job, (10, 20))


@pytest.mark.scaling
def test_confirmation_coverage_peak_stays_flat_as_segments_double() -> None:
    scaling.check_peak_flat(_segment_job, (10, 20))
