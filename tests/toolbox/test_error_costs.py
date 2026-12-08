"""Decisions from stated costs, assessed on synthetic Validation and Confirmation rows."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

import numpy as np
import pandas as pd
import pytest
import scaling

from eda_helper import augmentation, charts_models, error_costs, intervals
from eda_helper.charts_distributions import DrawnFor
from eda_helper.records import CostCurve
from eda_helper.refusals import Refused


BINARY_CLASSES = ("no", "yes")
BINARY_COSTS = {"no": {"yes": 20}, "yes": {"no": 80}}


def _calibration_pass() -> augmentation.ValidationCalibration:
    return augmentation.ValidationCalibration(
        before=pd.DataFrame(), after=pd.DataFrame(), row_count=100,
        intercept=0.0, slope=1.0, intercept_interval=(-0.1, 0.1),
        slope_interval=(0.9, 1.1), passed=True, warning="",
    )


def _binary_rows(actual: list[str]) -> error_costs.DecisionRows:
    positive = np.tile([0.10, 0.20, 0.30, 0.40, 0.90], 20)
    return error_costs.DecisionRows(
        actual=np.tile(actual, 20),
        chances=np.column_stack((1 - positive, positive)),
        units=np.repeat(np.arange(20), 5),
    )


def test_validation_threshold_is_checked_unchanged_on_confirmation() -> None:
    result = error_costs.decisions_from_costs(
        _binary_rows(["no", "no", "yes", "no", "yes"]), BINARY_COSTS,
        classes=BINARY_CLASSES, units="$", yes_no=True, calibration=_calibration_pass(),
        confirmation=_binary_rows(["yes", "no", "yes", "yes", "no"]),
    )

    assert result.threshold == pytest.approx(0.30)
    assert result.threshold_interval == pytest.approx((0.30, 0.30))
    assert not result.warning
    assert result.validation.cost == pytest.approx(4.0)
    assert result.validation.cost_interval == pytest.approx((4.0, 4.0))
    assert result.validation.most_likely_cost == pytest.approx(16.0)
    assert result.confirmation.cost == pytest.approx(20.0)
    assert result.confirmation.cost_interval == pytest.approx((20.0, 20.0))
    assert result.confirmation.most_likely_cost == pytest.approx(52.0)
    assert result.confirmation.decisions[:5].tolist() == ["no", "no", "yes", "yes", "yes"]

    curve = result.curve
    assert isinstance(curve, CostCurve)
    assert curve.units == "$"
    assert curve.chosen_threshold == result.threshold
    selected = curve.thresholds.index(curve.chosen_threshold)
    assert curve.expected_costs[selected] == pytest.approx(4.0)
    assert curve.intervals[selected] == pytest.approx((4.0, 4.0))
    assert len(curve.thresholds) == len(curve.expected_costs) == len(curve.intervals)
    chart = charts_models.cost_curve_chart(
        curve, "graph:cost", drawn_for=DrawnFor(
            run="run-explore-orders-2", datasets=["clean-orders-3"], made_by="models",
            units={}, level=0.95,
        ),
    )
    assert "band" in chart.artifact.svg
    assert "Chosen threshold (0.3)" in chart.artifact.svg
    assert "Threshold of 0.5" in chart.artifact.svg
    assert "0.3" in result.sentence
    assert all(value in result.sentence for value in ("$4", "$16", "$20"))
    assert "Validation" in result.sentence
    assert "checked on confirmation" in result.sentence.lower()


def test_poor_validation_calibration_greys_the_threshold() -> None:
    units = np.repeat(np.arange(80), 20)
    within_unit = np.arange(len(units)) % 20
    positive = np.where(within_unit < 10, 0.2, 0.8)
    actual = within_unit % 10 < np.where(within_unit < 10, 4, 6)
    calibration = augmentation.validation_calibration_of(
        actual, positive, positive, units, seed=12, level=0.95,
    )
    assert not calibration.passed
    assert calibration.slope_interval[1] < 1

    result = error_costs.decisions_from_costs(
        error_costs.DecisionRows(
            actual=np.where(actual, "yes", "no"),
            chances=np.column_stack((1 - positive, positive)),
            units=units,
        ),
        BINARY_COSTS, classes=BINARY_CLASSES, yes_no=True, calibration=calibration,
    )

    assert result.threshold is None
    assert result.threshold_interval is None
    assert result.curve is None
    assert "calibration" in result.warning.lower()


def test_saved_validation_decision_can_be_checked_in_a_later_step() -> None:
    costs = {actual: row.copy() for actual, row in BINARY_COSTS.items()}
    decision = error_costs.decisions_from_costs(
        _binary_rows(["no", "no", "yes", "no", "yes"]), costs,
        classes=BINARY_CLASSES, units="$", yes_no=True, calibration=_calibration_pass(),
    )
    costs["yes"]["no"] = 1
    checked = error_costs.decision_with_confirmation(
        decision, _binary_rows(["yes", "no", "yes", "yes", "no"]),
    )

    assert decision.confirmation is None
    assert checked.validation is decision.validation
    assert checked.curve is decision.curve
    assert checked.threshold == pytest.approx(0.30)
    assert checked.confirmation.cost == pytest.approx(20.0)


def test_rule_uses_chances_and_signed_row_costs_for_several_classes() -> None:
    rows = error_costs.DecisionRows(
        actual=np.array(["review", "review"]),
        chances=np.tile([0.6, 0.3, 0.1], (2, 1)),
        units=np.array([1, 2]),
        columns={"recovery": np.array([-4.0, -8.0])},
    )
    costs = {
        "ship": {"review": 7, "cancel": 6},
        "review": {"ship": 10, "review": "recovery", "cancel": 5},
        "cancel": {"ship": 8, "review": 1, "cancel": 0},
    }
    result = error_costs.decisions_from_costs(
        rows, costs, classes=("ship", "review", "cancel"),
    )

    assert result.threshold is None
    assert result.curve is None
    assert result.validation.decisions.tolist() == ["review", "review"]
    assert result.validation.cost == pytest.approx(-6.0)
    assert result.validation.cost_interval == pytest.approx((-8.0, -4.0))
    assert result.validation.most_likely_cost == pytest.approx(10.0)
    assert result.validation.most_likely_interval == pytest.approx((10.0, 10.0))


def test_missing_off_diagonal_cost_counts_as_zero_and_warns() -> None:
    rows = error_costs.DecisionRows(
        actual=np.array(["yes", "yes"]),
        chances=np.array([[0.9, 0.1], [0.8, 0.2]]),
        units=np.array([1, 2]),
    )
    result = error_costs.decisions_from_costs(
        rows, {"no": {"yes": 1}}, classes=BINARY_CLASSES,
    )

    assert result.validation.most_likely_cost == 0
    assert any("yes" in warning and "no" in warning for warning in result.warnings)
    assert any("'yes', decided 'yes'" in warning for warning in result.warnings)


@pytest.mark.parametrize("matrix", [{"yess": {"no": 10}}, {"no": {"yess": 10}}])
def test_unknown_class_in_cost_matrix_is_refused(matrix: dict) -> None:
    rows = _binary_rows(["no", "no", "yes", "no", "yes"])
    with pytest.raises(Refused, match="yess"):
        error_costs.decisions_from_costs(rows, matrix, classes=BINARY_CLASSES)


def test_unit_resamples_choose_new_cutoffs_independent_of_batch_size(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    positive = np.tile([0.2, 0.4, 0.6, 0.8], 2)
    rows = error_costs.DecisionRows(
        actual=np.array(["no", "yes", "yes", "yes", "no", "no", "no", "yes"]),
        chances=np.column_stack((1 - positive, positive)),
        units=np.repeat([1, 2], 4),
    )
    costs = {"no": {"yes": 1}, "yes": {"no": 1}}
    fit = partial(error_costs.decisions_from_costs, rows, costs, classes=BINARY_CLASSES,
                  yes_no=True, calibration=_calibration_pass())
    together = fit()
    monkeypatch.setattr(intervals, "WEIGHT_CELLS", 16)
    batched = fit()

    assert together.threshold_interval == pytest.approx((0.4, 0.8))
    assert batched.threshold_interval == together.threshold_interval
    assert batched.curve == together.curve
    assert batched.validation.cost_interval == together.validation.cost_interval


def test_cost_interval_resamples_whole_units_together() -> None:
    actual = np.repeat(["no", "yes"], 30)
    rows = error_costs.DecisionRows(
        actual=actual,
        chances=np.tile([0.99, 0.01], (len(actual), 1)),
        units=np.repeat([1, 2], 30),
    )
    result = error_costs.decisions_from_costs(rows, BINARY_COSTS, classes=BINARY_CLASSES)

    assert result.validation.cost == pytest.approx(40.0)
    assert result.validation.cost_interval == pytest.approx((0.0, 80.0))


def _binary_job(rows: int) -> Callable[[], object]:
    rng = np.random.default_rng(25)
    positive = rng.uniform(0.05, 0.95, rows)
    actual = np.where(rng.random(rows) < positive, "yes", "no")
    data = error_costs.DecisionRows(
        actual=actual, chances=np.column_stack((1 - positive, positive)),
        units=np.arange(rows) % 2048,
    )
    return partial(
        error_costs.decisions_from_costs, data, BINARY_COSTS,
        classes=BINARY_CLASSES, yes_no=True, calibration=_calibration_pass(),
    )


@pytest.mark.slow
@pytest.mark.scaling
def test_threshold_runtime_tracks_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "resamples_of", lambda level: 64)
    scaling.check_time_scales(_binary_job, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_threshold_runtime_tracks_resamples(monkeypatch: pytest.MonkeyPatch) -> None:
    job = _binary_job(25_000)

    def job_at(count: int) -> Callable[[], object]:
        monkeypatch.setattr(intervals, "resamples_of", lambda level: count)
        return job

    scaling.check_time_scales(job_at, (64, 128))


@pytest.mark.slow
@pytest.mark.scaling
def test_threshold_peak_stays_flat_as_resamples_double(monkeypatch: pytest.MonkeyPatch) -> None:
    job = _binary_job(25_000)

    def job_at(count: int) -> Callable[[], object]:
        monkeypatch.setattr(intervals, "resamples_of", lambda level: count)
        return job

    scaling.check_peak_flat(job_at, (512, 1024))
