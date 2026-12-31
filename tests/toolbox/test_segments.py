"""Segments, `eda_helper/segments.py`: a Segment's error measures held to hand-worked values and
to scikit-learn's own, and the Segments found on synthetic Validation rows with a planted
poorly-predicted site, `harbour`, which the naive Segments, the scan and the tree each find;
a Segment under the floors is never ranked, and clusters never rank failures."""

from __future__ import annotations

import dataclasses
import math
import re
import tracemalloc
from collections.abc import Callable
from functools import cache
from types import ModuleType

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import d2_absolute_error_score, roc_auc_score

from eda_helper import intervals, segments
from eda_helper.refusals import Refused
from eda_helper.wording import banned_phrases_in

import scaling

# Ten rows whose misses are hand-worked below: actual less predicted is
# -4, -2, -1, 0, 1, 2, 3, 5, 8, 12.
ACTUAL = np.array([6.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 15.0, 18.0, 22.0])
PREDICTED = np.array([10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0])
TEN_UNITS = np.arange(10)


def test_paired_interaction_misses_point_to_the_segment_whose_excess_goes_away(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    units = np.arange(240)
    actual = np.zeros(240)
    plain = np.repeat([10.0, 1.0], 120)
    augmented = np.ones(240)
    found = [segments.Segment(name="north", kind="naive", columns=["site"], rows=units[:120]),
             segments.Segment(name="south", kind="naive", columns=["site"], rows=units[120:])]
    result = segments.interaction_misses_of(
        found, actual, plain, augmented, units, seed=7, level=0.95).set_index("segment")
    assert result.at["north", "median_error_without_interactions"] == 10.0
    assert result.at["north", "interaction_gain_low"] == 9.0
    assert result.at["north", "interaction_lead"]
    assert not result.at["south", "interaction_lead"]


def test_a_segment_s_median_and_90th_percentile_error_match_the_hand_worked_values() -> None:
    measures = segments.error_measures_of(ACTUAL, PREDICTED, TEN_UNITS, seed=1, level=0.95)
    # Misses, sorted: 0, 1, 1, 2, 2, 3, 4, 5, 8, 12. The median is (2 + 3) / 2; the 90th
    # percentile sits 0.1 of the way from 8 to 12 (numpy's straight line between values).
    assert measures["median_error"][0] == pytest.approx(2.5)
    assert measures["p90_error"][0] == pytest.approx(8.4)


def test_bias_is_the_median_of_actual_less_predicted() -> None:
    measures = segments.error_measures_of(ACTUAL, PREDICTED, TEN_UNITS, seed=1, level=0.95)
    # Signed: -4, -2, -1, 0, 1, 2, 3, 5, 8, 12; the median is (1 + 2) / 2, so the model
    # predicts too low here.
    assert measures["bias"][0] == pytest.approx(1.5)


def test_skill_against_the_segment_s_own_median_matches_scikit_learn_s_d2() -> None:
    measures = segments.error_measures_of(ACTUAL, PREDICTED, TEN_UNITS, seed=1, level=0.95)
    # By hand: the misses sum to 38; the actual values' median is 11.5, and their distances
    # from it sum to 5.5+3.5+2.5+1.5+0.5+0.5+1.5+3.5+6.5+10.5 = 36, so 1 - 38/36.
    assert measures["skill"][0] == pytest.approx(1 - 38 / 36)
    assert measures["skill"][0] == pytest.approx(d2_absolute_error_score(ACTUAL, PREDICTED))


def test_the_large_miss_share_counts_misses_beyond_the_overall_90th_percentile() -> None:
    given = segments.error_measures_of(ACTUAL, PREDICTED, TEN_UNITS, seed=1, overall_p90=4.5,
                                       level=0.95)
    # Misses beyond 4.5: 5, 8 and 12, three of ten.
    assert given["large_miss_share"][0] == pytest.approx(0.3)
    own = segments.error_measures_of(ACTUAL, PREDICTED, TEN_UNITS, seed=1, level=0.95)
    # With no overall 90th percentile given, the rows' own (8.4): only 12 is beyond it.
    assert own["large_miss_share"][0] == pytest.approx(0.1)


def test_each_measure_has_an_interval_resampling_whole_units_around_its_estimate() -> None:
    rng = np.random.default_rng(3)
    actual = rng.lognormal(3, 0.5, 400)
    predicted = actual * rng.normal(1, 0.2, 400)
    units = np.repeat(np.arange(40), 10)
    measures = segments.error_measures_of(actual, predicted, units, seed=4, level=0.95)
    assert set(measures) == {"median_error", "p90_error", "large_miss_share", "bias", "skill"}
    for estimate, low, high in measures.values():
        assert low <= estimate <= high
        assert low < high


def test_the_same_seed_gives_the_same_intervals() -> None:
    first = segments.error_measures_of(ACTUAL, PREDICTED, TEN_UNITS, seed=7, level=0.95)
    second = segments.error_measures_of(ACTUAL, PREDICTED, TEN_UNITS, seed=7, level=0.95)
    assert first == second


def test_rows_of_one_unit_give_an_estimate_with_no_interval() -> None:
    measures = segments.error_measures_of(ACTUAL, PREDICTED, np.zeros(10), seed=1, level=0.95)
    estimate, low, high = measures["median_error"]
    assert estimate == pytest.approx(2.5)
    assert math.isnan(low)
    assert math.isnan(high)


def test_a_yes_no_target_gets_auc_and_calibration_as_scikit_learn_and_hand_give_them() -> None:
    actual = np.array([0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0])
    chance = np.array([0.1, 0.3, 0.35, 0.4, 0.8, 0.7, 0.2, 0.9])
    measures = segments.error_measures_of(actual, chance, np.arange(8), seed=2, yes_no=True,
                                          level=0.95)
    assert set(measures) == {"auc", "calibration", "large_miss_share"}
    assert measures["auc"][0] == pytest.approx(roc_auc_score(actual, chance))
    # By hand: four yes in eight is 0.5; the chances sum to 3.75, 0.46875 each; 0.5 less that.
    assert measures["calibration"][0] == pytest.approx(0.03125)
    # By hand, 15 of the 16 yes-and-no pairs are ordered right (0.4 sits above 0.35).
    assert measures["auc"][0] == pytest.approx(15 / 16)


def _float_summed_aucs(actual: np.ndarray, predicted: np.ndarray, units: np.ndarray,
                       unit_counts: np.ndarray, weights: np.ndarray | None) -> np.ndarray:
    """Each resample's AUC as the Toolbox summed it before counting in whole numbers: the
    pairs in order summed in floats over every run of equal chances. The bytes a quicker
    count must give."""
    unit_codes = intervals.unit_codes_of(units)
    order = np.argsort(predicted, kind="stable")
    run_starts = np.flatnonzero(np.concatenate([[True], np.diff(predicted[order]) != 0]))
    is_yes = actual[order].astype(np.int32)
    sorted_weights = np.take(unit_counts, unit_codes[order], axis=1)
    sums_as = np.int64
    if weights is not None:
        sorted_weights = sorted_weights * weights[order]
        sums_as = np.float64
    rows_by_chance = np.add.reduceat(sorted_weights, run_starts, axis=1, dtype=sums_as)
    yes_by_chance = np.add.reduceat(sorted_weights * is_yes, run_starts, axis=1,
                                    dtype=sums_as)
    no_by_chance = rows_by_chance - yes_by_chance
    no_below = np.cumsum(no_by_chance, axis=1) - no_by_chance
    pairs_in_order = (yes_by_chance * (no_below + no_by_chance / 2)).sum(axis=1)
    pairs = yes_by_chance.sum(axis=1) * no_by_chance.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        auc = pairs_in_order / pairs
    return np.where(pairs == 0, math.nan, auc)


def _yes_no_rows(rows: int, rows_per_unit: int, ties: bool, seed: int
                 ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Synthetic yes/no Validation rows, their Units and a batch of Unit resamples' counts:
    chances rounded to two places where `ties`, else every chance its own."""
    rng = np.random.default_rng(seed)
    units = np.repeat(np.arange(rows // rows_per_unit + 1), rows_per_unit)[:rows]
    rng.shuffle(units)
    actual = (rng.random(rows) < 0.35).astype(float)
    predicted = np.clip(0.3 + 0.3 * actual + rng.normal(0, 0.2, rows), 0, 1)
    if ties:
        predicted = np.round(predicted, 2)
    else:
        predicted = (np.argsort(np.argsort(predicted + rng.random(rows) * 1e-9)) + 0.5) / rows
    unit_total = len(np.unique(units))
    counts = rng.multinomial(unit_total, np.full(unit_total, 1 / unit_total), size=40)
    return actual, predicted, units, counts


@pytest.mark.parametrize("rows", [562, 2_504, 10_000])
@pytest.mark.parametrize("rows_per_unit", [1, 4])
@pytest.mark.parametrize("ties", [True, False])
def test_the_resampled_auc_counted_in_whole_numbers_gives_the_float_sum_s_bytes(
        rows: int, rows_per_unit: int, ties: bool) -> None:
    # Unweighted, every count is a whole number and every tied half-pair a half, so counting
    # in whole numbers must give each resample's AUC to the last byte, alone or among the
    # other yes/no measures.
    actual, predicted, units, counts = _yes_no_rows(rows, rows_per_unit, ties, seed=rows)
    expected = _float_summed_aucs(actual, predicted, units, counts, None)
    alone = segments.resampled_auc_of(actual, predicted, units)(counts)
    among = segments.error_statistics_of(actual, predicted, units, yes_no=True)(counts)["auc"]
    assert alone.dtype == among.dtype == np.float64
    assert alone.tobytes() == expected.tobytes()
    assert among.tobytes() == expected.tobytes()


def test_a_resample_with_no_yes_or_no_rows_has_no_auc() -> None:
    # Units 0 and 1 hold only no rows, 2 and 3 only yes rows: a resample of only the one or
    # the other has no yes-and-no pair to order.
    actual = np.array([0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0, 0.0])
    predicted = np.array([0.1, 0.2, 0.2, 0.7, 0.6, 0.9, 0.2, 0.4])
    units = np.array([0, 0, 1, 2, 2, 3, 4, 4])
    counts = np.array([[2, 3, 0, 0, 0], [0, 0, 4, 1, 0], [1, 1, 1, 1, 1], [0, 0, 0, 0, 5]])
    expected = _float_summed_aucs(actual, predicted, units, counts, None)
    alone = segments.resampled_auc_of(actual, predicted, units)(counts)
    among = segments.error_statistics_of(actual, predicted, units, yes_no=True)(counts)["auc"]
    assert np.isnan(alone[[0, 1]]).all()
    assert not np.isnan(alone[[2, 3]]).any()
    assert alone.tobytes() == expected.tobytes()
    assert among.tobytes() == expected.tobytes()


@pytest.mark.parametrize("ties", [True, False])
def test_the_weighted_resampled_auc_keeps_its_float_sums(ties: bool) -> None:
    actual, predicted, units, counts = _yes_no_rows(900, 3, ties, seed=4)
    weights = np.random.default_rng(5).choice([0.4, 1.0, 2.5], size=len(actual))
    expected = _float_summed_aucs(actual, predicted, units, counts, weights)
    alone = segments.resampled_auc_of(actual, predicted, units, weights=weights)(counts)
    among = segments.error_statistics_of(actual, predicted, units, yes_no=True,
                                         weights=weights)(counts)["auc"]
    assert alone.tobytes() == expected.tobytes()
    assert among.tobytes() == expected.tobytes()


def _measures_one_resample_at_a_time(actual: np.ndarray, predicted: np.ndarray,
                                     units: np.ndarray, seed: int,
                                     yes_no: bool) -> dict[str, tuple[float, float]]:
    """Each error measure's interval as `intervals.unit_resampled_interval` gives it, drawing
    and measuring one resample's rows at a time, from the rows' own 90th-percentile miss."""
    overall_p90 = float(np.quantile(np.abs(actual - predicted), 0.9))

    def median_error(rows: np.ndarray) -> float:
        return float(np.quantile(np.abs(rows[:, 0] - rows[:, 1]), 0.5))

    def p90_error(rows: np.ndarray) -> float:
        return float(np.quantile(np.abs(rows[:, 0] - rows[:, 1]), 0.9))

    def large_miss_share(rows: np.ndarray) -> float:
        return float(np.mean(np.abs(rows[:, 0] - rows[:, 1]) > overall_p90))

    def bias(rows: np.ndarray) -> float:
        return float(np.quantile(rows[:, 0] - rows[:, 1], 0.5))

    def skill(rows: np.ndarray) -> float:
        return float(d2_absolute_error_score(rows[:, 0], rows[:, 1]))

    def auc(rows: np.ndarray) -> float:
        return float(roc_auc_score(rows[:, 0], rows[:, 1]))

    def calibration(rows: np.ndarray) -> float:
        return float(rows[:, 0].mean() - rows[:, 1].mean())

    statistics = {"median_error": median_error, "p90_error": p90_error,
                  "large_miss_share": large_miss_share, "bias": bias, "skill": skill}
    if yes_no:
        statistics = {"auc": auc, "calibration": calibration,
                      "large_miss_share": large_miss_share}
    rows = np.column_stack([actual, predicted])
    return {name: intervals.unit_resampled_interval(rows, units, statistic, seed, level=0.95)
            for name, statistic in statistics.items()}


@pytest.mark.parametrize("yes_no", [False, True])
def test_each_interval_is_the_one_resampling_whole_units_one_resample_at_a_time(
        yes_no: bool) -> None:
    # Every measure is worked from all the resamples at once, as weights; each interval must
    # be the one drawing the same resamples and measuring their rows one at a time.
    rng = np.random.default_rng(21)
    units = rng.integers(0, 12, 150)
    actual = np.round(rng.lognormal(3, 0.5, 150))
    predicted = np.round(actual * rng.normal(1, 0.2, 150))
    if yes_no:
        actual = (rng.random(150) < 0.4).astype(float)
        predicted = np.round(np.clip(0.3 + 0.3 * actual + rng.normal(0, 0.2, 150), 0, 1), 1)
    measures = segments.error_measures_of(actual, predicted, units, seed=5, yes_no=yes_no,
                                          level=0.95)
    expected = _measures_one_resample_at_a_time(actual, predicted, units, 5, yes_no)
    assert set(measures) == set(expected)
    for name, (low, high) in expected.items():
        assert measures[name][1:] == pytest.approx((low, high), rel=1e-12, abs=1e-15)


def _weighted_rows(yes_no: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """150 rows from 12 Units, as actual, predicted, each row's Unit and its weight: below 1
    for a third of the rows, which the model misses widely, as the Split weighs a small
    stratum its floors over-drew, and above 1 for the rest."""
    rng = np.random.default_rng(22)
    units = rng.integers(0, 12, 150)
    over_drawn = np.arange(150) % 3 == 0
    weights = np.where(over_drawn, 0.25, 1.375)
    actual = np.round(rng.lognormal(3, 0.5, 150))
    predicted = np.round(actual + rng.normal(0, 1, 150) * np.where(over_drawn, 20.0, 2.0))
    if yes_no:
        actual = (rng.random(150) < 0.4).astype(float)
        sharpness = np.where(over_drawn, 0.0, 0.4)
        predicted = np.round(np.clip(0.3 + sharpness * actual + rng.normal(0, 0.2, 150), 0, 1),
                             1)
    return actual, predicted, units, weights


def test_weights_of_one_give_the_unweighted_measures_and_intervals() -> None:
    for yes_no in (False, True):
        actual, predicted, units, _ = _weighted_rows(yes_no)
        plain = segments.error_measures_of(actual, predicted, units, seed=5, yes_no=yes_no,
                                           level=0.95)
        ones = segments.error_measures_of(actual, predicted, units, seed=5, yes_no=yes_no,
                                          weights=np.ones(len(actual)), level=0.95)
        assert set(ones) == set(plain)
        for name, measured in plain.items():
            assert ones[name] == pytest.approx(measured, rel=1e-12, abs=1e-15)


def _weighted_quantile_of(values: np.ndarray, rows: np.ndarray, probability: float) -> float:
    """The quantile of `values` weighted by the third column of `rows`."""
    return intervals.weighted_quantiles_of(values, rows[:, 2], [probability])[0]


def _misses_of(rows: np.ndarray) -> np.ndarray:
    """How far each prediction of rows of [actual, predicted, weight] misses."""
    return np.abs(rows[:, 0] - rows[:, 1])


def _weighted_statistics_of(yes_no: bool,
                            overall_p90: float) -> dict[str, Callable[[np.ndarray], float]]:
    """Each error measure's weighted statistic over rows of [actual, predicted, weight],
    worked directly: weighted quantiles, weighted shares and scikit-learn's weighted AUC, a
    large miss one beyond `overall_p90`."""

    def large_miss_share(rows: np.ndarray) -> float:
        return float(np.average(_misses_of(rows) > overall_p90, weights=rows[:, 2]))

    def auc(rows: np.ndarray) -> float:
        return float(roc_auc_score(rows[:, 0], rows[:, 1], sample_weight=rows[:, 2]))

    def calibration(rows: np.ndarray) -> float:
        return float(np.average(rows[:, 0], weights=rows[:, 2])
                     - np.average(rows[:, 1], weights=rows[:, 2]))

    if yes_no:
        return {"auc": auc, "calibration": calibration, "large_miss_share": large_miss_share}
    return _weighted_number_statistics() | {"large_miss_share": large_miss_share}


def _weighted_number_statistics() -> dict[str, Callable[[np.ndarray], float]]:
    """A number Target's weighted median and 90th-percentile error, bias and skill, over rows
    of [actual, predicted, weight]."""

    def median_error(rows: np.ndarray) -> float:
        return _weighted_quantile_of(_misses_of(rows), rows, 0.5)

    def p90_error(rows: np.ndarray) -> float:
        return _weighted_quantile_of(_misses_of(rows), rows, 0.9)

    def bias(rows: np.ndarray) -> float:
        return _weighted_quantile_of(rows[:, 0] - rows[:, 1], rows, 0.5)

    def skill(rows: np.ndarray) -> float:
        median = _weighted_quantile_of(rows[:, 0], rows, 0.5)
        return float(1 - rows[:, 2] @ _misses_of(rows)
                     / (rows[:, 2] @ np.abs(rows[:, 0] - median)))

    return {"median_error": median_error, "p90_error": p90_error, "bias": bias,
            "skill": skill}


@pytest.mark.parametrize("yes_no", [False, True])
def test_weighted_measures_weigh_each_row_and_each_unit_resample_by_its_weight(
        yes_no: bool) -> None:
    # Each estimate is its measure worked directly with the weights; each interval is the
    # one resampling whole Units one resample at a time, each resample's rows keeping their
    # weights. The over-drawn rows, missed widely, weigh less, so the measures move.
    actual, predicted, units, weights = _weighted_rows(yes_no)
    measures = segments.error_measures_of(actual, predicted, units, seed=5, yes_no=yes_no,
                                          weights=weights, level=0.95)
    plain = segments.error_measures_of(actual, predicted, units, seed=5, yes_no=yes_no,
                                       level=0.95)
    rows = np.column_stack([actual, predicted, weights])
    overall_p90 = intervals.weighted_quantiles_of(np.abs(actual - predicted), weights, [0.9])[0]
    statistics = _weighted_statistics_of(yes_no, overall_p90)
    assert set(measures) == set(statistics)
    for name, statistic in statistics.items():
        estimate, low, high = measures[name]
        assert estimate == pytest.approx(statistic(rows), rel=1e-12, abs=1e-15)
        expected = intervals.unit_resampled_interval(rows, units, statistic, seed=5, level=0.95)
        assert (low, high) == pytest.approx(expected, rel=1e-9, abs=1e-12)
        assert low <= estimate <= high
    moved = ["median_error", "p90_error", "large_miss_share", "skill"]
    if yes_no:
        moved = ["auc", "calibration"]
    for name in moved:
        assert measures[name][0] != pytest.approx(plain[name][0], rel=1e-3)


@pytest.mark.parametrize("weights", [np.ones(9), np.zeros(10), np.full(10, np.nan),
                                     np.concatenate([np.ones(9), [0.0]])])
def test_weights_the_measures_can_t_read_are_refused(weights: np.ndarray) -> None:
    with pytest.raises(Refused):
        segments.error_measures_of(ACTUAL, PREDICTED, TEN_UNITS, seed=1, weights=weights,
                                   level=0.95)


@pytest.mark.parametrize(("actual", "predicted", "yes_no"), [
    (np.array([1.0, 2.0]), np.array([1.0]), False),
    (np.array([], dtype=float), np.array([], dtype=float), False),
    (np.array([1.0, np.nan]), np.array([1.0, 2.0]), False),
    (np.array([0.0, 2.0]), np.array([0.5, 0.5]), True),
    (np.array([0.0, 1.0]), np.array([0.5, 1.5]), True),
])
def test_rows_that_can_t_be_measured_are_refused(actual: np.ndarray, predicted: np.ndarray,
                                                 yes_no: bool) -> None:
    with pytest.raises(Refused):
        segments.error_measures_of(actual, predicted, np.arange(len(actual)), seed=1,
                                   yes_no=yes_no, level=0.95)


# The planted Validation rows: five sites of 600 rows from 30 Units each, over 2025, where a
# delivery's minutes are 50 plus 10 a staff member, missed by about 5 minutes; at harbour the
# miss is five times wider, which no column measures. Two small sites sit under the floors:
# `tiny` with 40 rows, and `few` with 300 rows from only 3 Units.
SITES = ("north", "south", "east", "west", "harbour")


def planted_rows(seed: int = 0, rows_per_site: int = 600) -> pd.DataFrame:
    """The planted Validation rows, with `actual` and the plain model's `predicted`."""
    rng = np.random.default_rng(seed)
    sizes = dict.fromkeys(SITES, rows_per_site) | {"tiny": 40, "few": 300}
    site = np.repeat(list(sizes), list(sizes.values()))
    units_per_site = dict.fromkeys(SITES, 30) | {"tiny": 5, "few": 3}
    unit = np.array([f"{name}-{rng.integers(units_per_site[name])}" for name in site])
    staff = rng.integers(2, 12, len(site)).astype(float)
    spread = np.where(site == "harbour", 25.0, 5.0)
    predicted = 50 + 10 * staff
    days = rng.integers(0, 365, len(site))
    return pd.DataFrame({
        "site": site,
        "unit": unit,
        "staff": staff,
        "weekday": np.array(["Mon", "Tue", "Wed", "Thu", "Fri"])[rng.integers(0, 5, len(site))],
        "order_date": np.datetime64("2025-01-01") + days.astype("timedelta64[D]"),
        "actual": predicted + rng.normal(0, 1, len(site)) * spread,
        "predicted": predicted,
    })


def table_of(rows: pd.DataFrame, found: list[segments.Segment],
             model: str = "predicted") -> pd.DataFrame:
    """The Segment table of `found` for the model whose predictions are column `model`."""
    return segments.segment_table_of(found, rows["actual"].to_numpy(),
                                     rows[model].to_numpy(), rows["unit"].to_numpy(),
                                     rows["order_date"].to_numpy(), yes_no=False, seed=5,
                                     level=0.95)


@cache
def planted_site_table() -> pd.DataFrame:
    """The plain model's Segment table of the planted rows' sites, made once for the tests
    that only read it."""
    rows = planted_rows()
    return table_of(rows, segments.naive_segments_of(rows, ["site"], None))


def test_naive_segments_show_every_group_of_each_grouping_column_and_by_month() -> None:
    rows = planted_rows()
    found = segments.naive_segments_of(rows, ["site", "weekday"], "order_date")
    names = [segment.name for segment in found]
    assert "site = harbour" in names
    assert "weekday = Fri" in names
    assert "site = harbour and order_date in 2025-03" in names
    alone = [segment for segment in found if segment.columns == ["site"]]
    assert sum(len(segment.rows) for segment in alone) == len(rows)
    by_month = [segment for segment in found if segment.columns == ["site", "order_date"]]
    assert sum(len(segment.rows) for segment in by_month) == len(rows)
    assert {segment.kind for segment in found} == {"naive"}


def test_a_period_label_column_is_time_as_it_is() -> None:
    rows = planted_rows()
    rows["period"] = np.where(rows["order_date"] < np.datetime64("2025-07-01"), "P1", "P2")
    found = segments.naive_segments_of(rows, ["site"], "period")
    assert "site = north and period = P2" in [segment.name for segment in found]


def test_a_saved_period_preserves_levels_and_membership_in_the_original_row_order() -> None:
    span = "Period 1 (2025-01-06 to 2025-03-30)"
    period = pd.Categorical(["outside", span, "outside", None, span],
                            categories=[span, "outside", "Unused period"])
    table = pd.DataFrame({"period": period, "site": ["one", "one", "two", "two", "one"]})
    found = segments.naive_segments_of(
        table, ["site"], None, period_columns={"period": lambda _: table["period"]})
    rows = {segment.name: segment.positions.tolist() for segment in found}
    assert rows == {"site = one": [0, 1, 4], "site = two": [2, 3],
                    f"period = {span}": [1, 4], "period = outside": [0, 2],
                    "period = missing": [3]}


def test_the_segment_table_shows_rows_units_and_months_and_ranks_the_planted_site() -> None:
    rows = planted_rows()
    table = planted_site_table().set_index("segment")
    harbour = table.loc["site = harbour"]
    assert harbour["rows"] == (rows["site"] == "harbour").sum()
    assert harbour["units"] == rows.loc[rows["site"] == "harbour", "unit"].nunique()
    assert harbour["periods"] == 12
    assert table.loc["overall", "rows"] == len(rows)
    assert harbour["ranked"]
    assert harbour["worst_looking"]
    assert table["worst_looking"].sum() == 1
    assert harbour["p90_error_low"] > table.loc["overall", "p90_error"]
    ranked = table[table["ranked"]]
    assert ranked["bh_adjusted_p_value"].idxmin() == "site = harbour"
    assert harbour["bh_adjusted_p_value"] < 0.001
    assert (ranked.loc[ranked.index != "site = harbour", "bh_adjusted_p_value"] > 0.01).all()


def test_ranked_segments_are_sorted_by_the_90th_percentile_gap_after_the_overall_row() -> None:
    table = planted_site_table()
    assert table["segment"].iloc[0] == "overall"
    assert table["segment"].iloc[1] == "site = harbour"
    gaps = table.loc[table["ranked"], "gap"].to_numpy()
    assert (np.diff(gaps) <= 0).all()


def test_a_segment_under_the_floors_is_not_ranked_and_uses_the_overall_model() -> None:
    table = planted_site_table().set_index("segment")
    for name, rows_here, units_here in [("site = tiny", 40, 5), ("site = few", 300, 3)]:
        segment = table.loc[name]
        assert not segment["ranked"]
        assert not segment["worst_looking"]
        assert math.isnan(segment["bh_adjusted_p_value"])
        assert "model chosen best overall" in segment["note"]
        assert f"{rows_here:,} Validation rows" in segment["note"]
        assert f"{units_here} Units" in segment["note"]


def test_the_worst_looking_segment_carries_a_winner_s_curse_caution() -> None:
    table = planted_site_table()
    sentence = segments.winners_curse_sentence(table)
    assert "site = harbour" in sentence
    # The Confirmation part may hold too few of the Segment's rows, so no fairer size is
    # promised: the caution gives the floors a Segment is ranked at.
    assert (f"at least {segments.FLOOR_ROWS} rows and {segments.FLOOR_UNITS} Units of it on "
            "the Confirmation part") in sentence


def large_misses(rows: pd.DataFrame) -> np.ndarray:
    """Whether each planted row is a large miss for the plain model."""
    return segments.large_misses_of(rows["actual"].to_numpy(), rows["predicted"].to_numpy())


def test_a_large_miss_is_one_beyond_the_overall_90th_percentile_miss() -> None:
    # The misses' 90th percentile is 8.4 (above); only the miss of 12 lies beyond it.
    assert segments.large_misses_of(ACTUAL, PREDICTED).tolist() == [False] * 9 + [True]


def test_the_scan_finds_the_planted_site_first() -> None:
    rows = planted_rows()
    found = segments.scan_segments_of(rows, ["site", "weekday", "staff"], large_misses(rows),
                                      rows["unit"].to_numpy())
    assert found[0].name == "site = harbour"
    assert found[0].kind == "scan"
    assert len(found) <= segments.SCAN_TOP
    for segment in found:
        assert len(segment.rows) >= segments.FLOOR_ROWS
        assert rows["unit"].iloc[segment.rows].nunique() >= segments.FLOOR_UNITS


def test_the_scan_bins_a_number_column_and_crosses_pairs() -> None:
    rng = np.random.default_rng(8)
    rows = planted_rows()
    # A planted pair: large misses only where staff is high on Fridays, at any site.
    is_large_miss = ((rows["staff"] >= 9) & (rows["weekday"] == "Fri")).to_numpy(copy=True)
    is_large_miss |= rng.random(len(rows)) < 0.03
    found = segments.scan_segments_of(rows, ["site", "weekday", "staff"], is_large_miss,
                                      rows["unit"].to_numpy())
    assert found[0].columns == ["weekday", "staff"]
    assert found[0].name.startswith("weekday = Fri and ")
    assert "≤ staff" in found[0].name


def test_the_tree_on_the_errors_finds_the_planted_site() -> None:
    rows = planted_rows()
    is_large_miss = large_misses(rows)
    found = segments.tree_segments_of(rows, ["site", "weekday", "staff"], is_large_miss,
                                      seed=3)
    assert {segment.kind for segment in found} == {"tree"}
    assert sum(len(segment.rows) for segment in found) == len(rows)
    worst = max(found, key=lambda segment: is_large_miss[segment.rows].mean())
    assert "harbour" in worst.name
    assert (rows["site"].iloc[worst.rows] == "harbour").mean() > 0.8


def test_a_tree_rule_names_a_number_split_and_where_missing_values_go() -> None:
    rows = planted_rows()
    rows.loc[rows.index[::50], "staff"] = np.nan
    is_large_miss = (rows["staff"] > 8).to_numpy()
    found = segments.tree_segments_of(rows, ["staff"], is_large_miss, seed=3)
    names = [segment.name for segment in found]
    assert any("staff > 8.5" in name for name in names)
    assert sum("or missing" in name for name in names) >= 1


def test_a_tree_rule_names_each_number_column_once_by_its_tightest_bounds() -> None:
    # Large misses grow likelier with staff, so the tree splits staff at every depth: a path
    # such as staff > 5.5 then staff > 8.5 reads "staff > 8.5", and one that turns back reads
    # as a range, "5.5 < staff ≤ 8.5".
    rows = planted_rows()
    rows.loc[rows.index[::50], "staff"] = np.nan
    chance = (rows["staff"].fillna(7).to_numpy() - 2) / 10
    is_large_miss = np.random.default_rng(4).random(len(rows)) < chance
    found = segments.tree_segments_of(rows, ["staff"], is_large_miss, seed=3)
    names = [segment.name for segment in found]
    assert len(names) > 4
    for name in names:
        assert name.count("staff") == 1
    assert any(name.count("<") == 1 and name.count("≤") == 1 for name in names)
    assert sum("or missing" in name for name in names) == 1
    for segment in found:
        assert segments.rows_meeting(rows, segment.conditions).tolist() == segment.rows.tolist()


def _rows_with_missing_and_a_staff_pattern() -> tuple[pd.DataFrame, np.ndarray]:
    """The planted rows with every 50th staff value missing, and large misses where staff is
    high at harbour, so the tree splits a number column twice and a category once."""
    rows = planted_rows()
    rows.loc[rows.index[::50], "staff"] = np.nan
    is_large_miss = ((rows["staff"] > 4) & (rows["staff"] < 9)
                     & (rows["site"] == "harbour")).to_numpy()
    return rows, is_large_miss


def test_a_tree_segment_s_rule_as_data_finds_its_rows_again() -> None:
    rows, is_large_miss = _rows_with_missing_and_a_staff_pattern()
    found = segments.tree_segments_of(rows, ["site", "staff"], is_large_miss, seed=3)
    assert any(condition.levels is None and condition.low is not None
               and condition.high is not None
               for segment in found for condition in segment.conditions)
    for segment in found:
        assert segment.conditions
        assert segments.rows_meeting(rows, segment.conditions).tolist() == segment.rows.tolist()


def test_a_scan_segment_s_rule_as_data_finds_its_rows_again() -> None:
    rows, is_large_miss = _rows_with_missing_and_a_staff_pattern()
    found = segments.scan_segments_of(rows, ["site", "weekday", "staff"], is_large_miss,
                                      rows["unit"].to_numpy())
    assert any(len(segment.conditions) == 2 for segment in found)
    for segment in found:
        assert [condition.column for condition in segment.conditions] == segment.columns
        assert segments.rows_meeting(rows, segment.conditions).tolist() == segment.rows.tolist()


def test_a_rule_re_forms_its_segment_on_other_rows_by_the_same_values_and_ranges() -> None:
    staff = segments.SegmentCondition(column="staff", low=4.0, high=8.5, low_included=True,
                                      missing=True)
    site = segments.SegmentCondition(column="site", levels=["harbour", "missing"])
    later = pd.DataFrame({"staff": [3.0, 4.0, 8.5, np.nan, 6.0, 6.0],
                          "site": ["harbour", "harbour", "harbour", "harbour", None, "north"]})
    assert segments.rows_meeting(later, [staff, site]).tolist() == [1, 3, 4]
    assert segments.rows_meeting(later, []).tolist() == list(range(6))


def test_found_segments_are_scored_like_any_other_with_the_planted_site_worst() -> None:
    rows = planted_rows()
    is_large_miss = large_misses(rows)
    found = (segments.tree_segments_of(rows, ["site", "staff"], is_large_miss, seed=3)
             + segments.scan_segments_of(rows, ["site", "staff"], is_large_miss,
                                         rows["unit"].to_numpy()))
    table = table_of(rows, found)
    worst = table.loc[table["worst_looking"], "segment"].iloc[0]
    assert "harbour" in worst


def test_clusters_describe_rows_alike_and_never_rank_where_models_miss() -> None:
    rows = planted_rows()
    rng = np.random.default_rng(9)
    # Harbour lies far out: a cluster of its own, which gathers the planted misses.
    rows["distance"] = np.where(rows["site"] == "harbour", 80.0, 10.0) + rng.normal(
        0, 2, len(rows))
    found, sample = segments.cluster_segments_of(rows, ["staff", "distance"], seed=4)
    assert {segment.kind for segment in found} == {"cluster"}
    assert sample.population == len(rows)
    assert sample.seed == 4
    far = max(found, key=lambda segment: rows["distance"].iloc[segment.rows].median())
    assert (rows["site"].iloc[far.rows] == "harbour").all()
    assert "distance about" in far.name
    # A Segment's name says Segment's words, not "cluster" (0.2 ticket 19, Q28).
    assert all(re.match(r"group \d of rows alike \(", segment.name) for segment in found)
    table = table_of(rows, found + segments.naive_segments_of(rows, ["site"], None))
    clusters = table[table["kind"] == "cluster"]
    assert not clusters["ranked"].any()
    assert not clusters["worst_looking"].any()
    assert clusters["bh_adjusted_p_value"].isna().all()
    assert (clusters["note"] == segments.CLUSTER_NOTE).all()
    assert table.loc[table["worst_looking"], "segment"].iloc[0] == "site = harbour"


def test_rows_missing_a_predictor_are_left_out_of_the_clusters() -> None:
    rows = planted_rows()
    rows.loc[rows.index[:10], "staff"] = np.nan
    found, sample = segments.cluster_segments_of(rows, ["staff"], seed=4)
    assert sample.population == len(rows) - 10
    clustered = np.concatenate([segment.rows for segment in found])
    assert len(clustered) == len(rows) - 10
    assert not np.isin(np.arange(10), clustered).any()


def test_clusters_are_found_on_number_predictors_only() -> None:
    with pytest.raises(Refused) as refused:
        segments.cluster_segments_of(planted_rows(), ["staff", "site"], seed=4)
    # The refusal names a Segment as one, and "cluster" only as the method (0.2 ticket 19, Q28).
    assert str(refused.value).startswith("Segments of rows alike are found by clustering "
                                         "number Predictors")


def test_a_segment_found_by_clustering_is_called_a_segment_not_a_cluster() -> None:
    # The glossary keeps "cluster" for its statistical sense (0.2 ticket 19, Q28): the note a
    # Segment table shows says Segment.
    assert segments.CLUSTER_NOTE.startswith("A Segment of rows alike in their Predictors, "
                                            "found by clustering, ")
    assert "A cluster" not in segments.CLUSTER_NOTE


def with_a_site_aware_model(rows: pd.DataFrame) -> pd.DataFrame:
    """The planted rows with a second model's predictions: nearer the truth at harbour, which
    it knows of, and a little wider of it everywhere else."""
    rng = np.random.default_rng(11)
    at_harbour = (rows["site"] == "harbour").to_numpy()
    rows["site_aware"] = np.where(
        at_harbour, rows["predicted"] + 0.8 * (rows["actual"] - rows["predicted"]),
        rows["predicted"] + rng.normal(0, 4, len(rows)))
    return rows


def test_the_best_model_is_chosen_per_ranked_segment_and_overall() -> None:
    rows = with_a_site_aware_model(planted_rows())
    found = segments.naive_segments_of(rows, ["site"], None)
    tables = {model: table_of(rows, found, model) for model in ["predicted", "site_aware"]}
    best = segments.best_models_of(tables, yes_no=False).set_index("segment")
    assert best.loc["overall", "best_model"] == "predicted"
    assert best.loc["site = harbour", "best_model"] == "site_aware"
    assert best.loc["site = north", "best_model"] == "predicted"
    for name in ["site = tiny", "site = few"]:
        assert not best.loc[name, "ranked"]
        assert best.loc[name, "best_model"] == "predicted"
        assert "model chosen best overall" in best.loc[name, "note"]


def test_a_yes_no_target_s_best_model_has_the_highest_auc() -> None:
    rng = np.random.default_rng(12)
    rows = planted_rows()
    rows["actual"] = (rng.random(len(rows)) < 0.3).astype(float)
    rows["sharp"] = np.clip(0.3 + 0.4 * (rows["actual"] - 0.3) + rng.normal(0, 0.15,
                                                                           len(rows)), 0, 1)
    rows["blunt"] = np.clip(0.3 + rng.normal(0, 0.15, len(rows)), 0, 1)
    found = segments.naive_segments_of(rows, ["site"], None)
    tables = {model: segments.segment_table_of(found, rows["actual"].to_numpy(),
                                               rows[model].to_numpy(),
                                               rows["unit"].to_numpy(), None, yes_no=True,
                                               seed=5, level=0.95)
              for model in ["blunt", "sharp"]}
    best = segments.best_models_of(tables, yes_no=True).set_index("segment")
    assert best.loc["overall", "best_model"] == "sharp"
    assert best.loc["site = harbour", "best_model"] == "sharp"
    sharp = tables["sharp"].set_index("segment")
    assert sharp.loc["overall", "auc"] > 0.8
    assert sharp["periods"].isna().all()


# --- Every compared model's Segment tables, each Segment's resamples drawn once -------------

def compared_rows(yes_no: bool) -> tuple[pd.DataFrame, list[str]]:
    """The planted rows with three models' predictions, for a number Target or, with `yes_no`,
    a yes/no one whose predictions are each row's chance of a yes, and the models' names."""
    rows = with_a_site_aware_model(planted_rows())
    rows["shifted"] = rows["predicted"] + 3.0
    models = ["predicted", "site_aware", "shifted"]
    if yes_no:
        rng = np.random.default_rng(13)
        rows["actual"] = (rng.random(len(rows)) < 0.3).astype(float)
        for spread, model in zip([0.1, 0.2, 0.3], models, strict=True):
            rows[model] = np.clip(0.3 + 0.4 * (rows["actual"] - 0.3)
                                  + rng.normal(0, spread, len(rows)), 0, 1)
    return rows, models


def compared_tables_of(rows: pd.DataFrame, found: list[segments.Segment],
                       models: list[str], yes_no: bool) -> dict[str, pd.DataFrame]:
    """Every model of `models`' Segment table of `found`, built together."""
    return segments.segment_tables_of(
        found, rows["actual"].to_numpy(), {model: rows[model].to_numpy() for model in models},
        rows["unit"].to_numpy(), rows["order_date"].to_numpy(), yes_no=yes_no, seed=5,
        level=0.95, smallest_difference=2.0)


@pytest.mark.parametrize("yes_no", [False, True])
def test_every_model_s_table_built_together_equals_its_table_built_alone(yes_no: bool) -> None:
    rows, models = compared_rows(yes_no)
    found = segments.naive_segments_of(rows, ["site", "weekday"], "order_date")
    together = compared_tables_of(rows, found, models, yes_no)
    assert list(together) == models
    for model in models:
        alone = segments.segment_table_of(
            found, rows["actual"].to_numpy(), rows[model].to_numpy(), rows["unit"].to_numpy(),
            rows["order_date"].to_numpy(), yes_no=yes_no, seed=5, level=0.95,
            smallest_difference=2.0)
        pd.testing.assert_frame_equal(together[model], alone, check_exact=True)


def test_a_confirmation_table_built_together_names_its_part_as_one_built_alone() -> None:
    rows, models = compared_rows(False)
    found = segments.naive_segments_of(rows, ["site"], None)
    together = segments.segment_tables_of(
        found, rows["actual"].to_numpy(), {model: rows[model].to_numpy() for model in models},
        rows["unit"].to_numpy(), None, yes_no=False, seed=5, level=0.95,
        part="Confirmation")
    alone = segments.segment_table_of(
        found, rows["actual"].to_numpy(), rows["shifted"].to_numpy(), rows["unit"].to_numpy(),
        None, yes_no=False, seed=5, level=0.95, part="Confirmation")
    pd.testing.assert_frame_equal(together["shifted"], alone, check_exact=True)


def resamples_drawn_by(build: Callable[[], object], monkeypatch: pytest.MonkeyPatch) -> int:
    """How many Unit resamples `build` draws (`intervals._units_drawn`, the one draw every
    Unit-resampled interval makes), however they are batched."""
    drawn = []
    real = intervals._units_drawn

    def counted(rng: np.random.Generator, unit_count: int, resamples: int) -> np.ndarray:
        drawn.append(resamples)
        return real(rng, unit_count, resamples)

    with monkeypatch.context() as patch:
        patch.setattr(intervals, "_units_drawn", counted)
        build()
    return sum(drawn)


@pytest.mark.parametrize("yes_no", [False, True])
def test_each_segment_s_resamples_are_drawn_once_whatever_the_models_compared(
        yes_no: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    rows, models = compared_rows(yes_no)
    found = segments.naive_segments_of(rows, ["site"], None)
    one = resamples_drawn_by(
        lambda: compared_tables_of(rows, found, models[:1], yes_no), monkeypatch)
    every = resamples_drawn_by(
        lambda: compared_tables_of(rows, found, models, yes_no), monkeypatch)
    # Every Segment here, the overall row too, holds at least two Units, so each draws its
    # resamples, and draws them once.
    drawing = 1 + len(found)
    assert one == drawing * intervals.resamples_of(0.95)
    assert every == one


# --- The leaderboard: every candidate ranked, each family's best, ties and Confirmation ------

# A number Target's candidates as (model, family, median miss, its interval's low and high), in
# no order: a kNN wins, gradient boosting holds slots 2 to 9 (the first five of them within the
# winner's interval), then a linear model at slot 10 and two forests past it.
LONE_WINNER = [
    ("forest b", "forests", 13.0, 12.5, 13.5),
    ("boosted 9", "boosted trees", 12.4, 11.9, 12.9),
    ("ols (full)", "linear", 12.6, 12.1, 13.1),
    ("boosted 2", "boosted trees", 10.2, 9.4, 11.0),
    ("boosted 3", "boosted trees", 10.4, 9.6, 11.2),
    ("forest a", "forests", 12.8, 12.3, 13.3),
    ("boosted 4", "boosted trees", 10.6, 9.8, 11.4),
    ("knn (full)", "neighbours", 10.0, 9.0, 11.0),
    ("boosted 5", "boosted trees", 10.8, 10.0, 11.6),
    ("boosted 6", "boosted trees", 11.0, 10.2, 11.8),
    ("boosted 7", "boosted trees", 12.0, 11.5, 12.5),
    ("boosted 8", "boosted trees", 12.2, 11.7, 12.7),
]
LONE_WINNER_ORDER = ["knn (full)", *[f"boosted {slot}" for slot in range(2, 10)], "ols (full)",
                     "forest a", "forest b"]


def number_candidates(candidates: list[tuple[str, str, float, float, float]]) -> pd.DataFrame:
    """A number Target's Validation scores, one row per candidate, as the models step's table
    holds them: each median miss with its interval, and a 90th-percentile miss twice it."""
    return pd.DataFrame(
        [{"model": model, "family": family, "median_error": median,
          "median_error_low": low, "median_error_high": high, "p90_error": 2 * median}
         for model, family, median, low, high in candidates])


def marked(board: pd.DataFrame, column: str) -> list[str]:
    """The models a leaderboard marks in `column`, best first."""
    return board.loc[board[column].astype(bool), "model"].tolist()


def test_the_leaderboard_ranks_every_candidate_by_the_best_model_s_rule() -> None:
    scores = number_candidates(LONE_WINNER)
    board = segments.leaderboard_of(scores, size=10, yes_no=False)
    assert board["model"].tolist() == LONE_WINNER_ORDER, "every candidate, best first"
    assert board["slot"].tolist() == list(range(1, len(LONE_WINNER) + 1))
    assert board.set_index("model").loc["knn (full)", "family"] == "neighbours"
    assert {"median_error", "median_error_low", "median_error_high"} <= set(board.columns)
    tables = {str(row["model"]): pd.DataFrame([row]).assign(segment="overall", ranked=True,
                                                             note="")
              for row in scores.to_dict("records")}
    best = segments.best_models_of(tables, yes_no=False)["best_model"].iloc[0]
    assert board["model"].iloc[0] == best


def test_a_tie_on_the_median_miss_goes_to_the_smaller_90th_percentile_then_the_first_named(
        ) -> None:
    scores = number_candidates([("first", "linear", 5.0, 4.0, 6.0),
                                ("second", "forests", 5.0, 4.0, 6.0),
                                ("sharper", "neighbours", 5.0, 4.0, 6.0)])
    scores.loc[scores["model"] == "sharper", "p90_error"] = 9.0
    board = segments.leaderboard_of(scores, size=10, yes_no=False)
    assert board["model"].tolist() == ["sharper", "first", "second"]


@pytest.mark.parametrize("unit", [1.0, 1e6])
def test_misses_that_only_rounding_makes_tie_so_the_first_named_model_is_best(
        unit: float) -> None:
    # Both models predict every row. The second's last digits happen to be nearer.
    actual = np.arange(1.0, 41.0) * unit
    predictions = {"first": actual * (1 + 4e-16), "second": actual.copy(),
                   "real_miss": actual * (1 + 1e-9)}
    assert (predictions["first"] != actual).any()
    units = np.arange(40).astype(str)
    found = segments.naive_segments_of(pd.DataFrame({"site": ["north"] * 40}), ["site"], None)
    tables = {model: segments.segment_table_of(found, actual, predicted, units, None,
                                               yes_no=False, seed=5, level=0.95)
              for model, predicted in predictions.items()}
    best = segments.best_models_of(tables, yes_no=False).set_index("segment")
    assert best.loc["overall", "best_model"] == "first"
    measured = {model: table.set_index("segment").loc["overall", "median_error"]
                for model, table in tables.items()}
    assert measured["first"] == measured["second"] == 0
    assert measured["real_miss"] == pytest.approx(20.5e-9 * unit, rel=1e-3)


def test_every_candidate_whose_interval_overlaps_the_winner_s_is_marked_tied() -> None:
    board = segments.leaderboard_of(number_candidates(LONE_WINNER), size=10, yes_no=False)
    after_the_winner = board[board["slot"] > 1]
    assert marked(after_the_winner, "tied_with_winner") == [f"boosted {slot}"
                                                            for slot in range(2, 7)]


def test_each_family_s_best_is_marked_even_past_the_leaderboard_s_last_slot() -> None:
    board = segments.leaderboard_of(number_candidates(LONE_WINNER), size=10, yes_no=False)
    assert marked(board, "family_best") == ["knn (full)", "boosted 2", "ols (full)",
                                            "forest a"]


@pytest.mark.parametrize(("size", "checked"), [
    (10, ["knn (full)", "boosted 2", "ols (full)"]),
    (5, ["knn (full)", "boosted 2"])])
def test_confirmation_checks_the_winner_and_each_other_family_s_best_in_the_top_slots(
        size: int, checked: list[str]) -> None:
    board = segments.leaderboard_of(number_candidates(LONE_WINNER), size=size, yes_no=False)
    # The forests' best sits at slot 11, past the top 10, so Confirmation leaves it out.
    assert marked(board, "checked_on_confirmation") == checked


@pytest.mark.parametrize("size", [5, 10, 50])
def test_a_report_shows_the_ranked_models_in_the_top_slots_without_the_refused(
        size: int) -> None:
    board = segments.leaderboard_of(number_candidates(LONE_WINNER), size=size, yes_no=False)
    refused = pd.DataFrame([{"model": "ols (refused)", "family": "linear"}])
    with_refused = pd.concat([board.astype({"slot": "Int64"}), refused], ignore_index=True)
    shown = segments.shown_rows_of(with_refused, size=size)
    assert shown["model"].tolist() == LONE_WINNER_ORDER[:size]
    assert list(shown.columns) == list(with_refused.columns)


def test_a_leaderboard_of_one_family_checks_only_its_winner_on_confirmation() -> None:
    scores = number_candidates([(f"boosted {slot}", "boosted trees", 10.0 + slot, 9.0 + slot,
                                 11.0 + slot) for slot in range(1, 7)])
    board = segments.leaderboard_of(scores, size=10, yes_no=False)
    assert marked(board, "checked_on_confirmation") == ["boosted 1"]
    assert marked(board, "family_best") == ["boosted 1"]


def test_a_yes_no_leaderboard_ranks_by_auc_and_ties_on_its_interval() -> None:
    scores = pd.DataFrame([
        {"model": "blunt", "family": "linear", "auc": 0.70, "auc_low": 0.66, "auc_high": 0.74,
         "calibration": 0.01},
        {"model": "sharp", "family": "boosted trees", "auc": 0.82, "auc_low": 0.78,
         "auc_high": 0.86, "calibration": 0.02},
        {"model": "close", "family": "forests", "auc": 0.80, "auc_low": 0.76,
         "auc_high": 0.84, "calibration": 0.03}])
    board = segments.leaderboard_of(scores, size=10, yes_no=True)
    assert board["model"].tolist() == ["sharp", "close", "blunt"]
    assert marked(board[board["slot"] > 1], "tied_with_winner") == ["close"]
    assert marked(board, "checked_on_confirmation") == ["sharp", "close", "blunt"]


def test_confirmation_also_checks_the_best_plain_fit_wherever_it_ranks() -> None:
    # The search's candidates beside the plain fit's models: the best plain fit, ols at slot
    # 10, is past the top 5 yet checked, so the search's gain over it is confirmed or not.
    scores = number_candidates(LONE_WINNER)
    scores["plain_fit"] = scores["model"].isin(["ols (full)", "forest b"])
    scores["interactions"] = "10"
    board = segments.leaderboard_of(scores, size=5, yes_no=False)
    assert marked(board, "checked_on_confirmation") == ["knn (full)", "boosted 2", "ols (full)"]
    assert board["interactions"].tolist() == ["10"] * len(LONE_WINNER), "stage choices kept"


def test_a_leaderboard_of_plain_fits_only_checks_as_before() -> None:
    scores = number_candidates(LONE_WINNER)
    scores["plain_fit"] = True
    board = segments.leaderboard_of(scores, size=5, yes_no=False)
    assert marked(board, "checked_on_confirmation") == ["knn (full)", "boosted 2"]


@pytest.mark.scaling
@pytest.mark.parametrize("rows_per_site", [2_000, 20_000])
def test_finding_segments_holds_memory_flat_as_rows_grow(rows_per_site: int) -> None:
    rows = planted_rows(rows_per_site=rows_per_site)
    actual, predicted = rows["actual"].to_numpy(), rows["predicted"].to_numpy()
    tracemalloc.start()
    is_large_miss = segments.large_misses_of(actual, predicted)
    segments.naive_segments_of(rows, ["site", "weekday"], "order_date")
    segments.scan_segments_of(rows, ["site", "weekday", "staff"], is_large_miss,
                              rows["unit"].to_numpy())
    segments.tree_segments_of(rows, ["site", "weekday", "staff"], is_large_miss, seed=1)
    segments.cluster_segments_of(rows, ["staff"], seed=1)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    # Measured at about 110 bytes a row on 10,340 rows and 80 on 100,340: the same few
    # columns' copies however many rows, never a table that grows faster than the rows.
    assert peak / len(rows) < 200


def period_segments_at(rows: int, levels: int, columns: int = 1) -> Callable[[], int]:
    """Find and visit each Period level's row positions under the stated size."""
    period = pd.Series(pd.Categorical.from_codes(
        np.arange(rows) % levels, categories=[f"Period {n + 1}" for n in range(levels)]))
    def read(positions: np.ndarray | None) -> pd.Series:
        if positions is None:
            return period.copy()
        return period.iloc[positions]

    readers = {f"period_{n}": read for n in range(columns)}
    table = pd.DataFrame()

    def visit() -> int:
        found = segments.naive_segments_of(table, [], None, period_columns=readers)
        return sum(len(segment.positions) for segment in found)

    return visit


@pytest.mark.scaling
@pytest.mark.slow
def test_period_segment_construction_scales_as_rows_double() -> None:
    scaling.check_time_scales(lambda rows: period_segments_at(rows, levels=4), scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_period_segment_construction_scales_as_levels_double() -> None:
    scaling.check_time_scales(lambda levels: period_segments_at(scaling.ROWS[0], levels),
                              (4, 8))


@pytest.mark.scaling
@pytest.mark.slow
def test_period_segment_construction_keeps_peak_flat_as_levels_double() -> None:
    scaling.check_peak_flat(lambda levels: period_segments_at(scaling.ROWS[0], levels),
                            (4, 8))


@pytest.mark.scaling
@pytest.mark.slow
def test_period_segment_construction_scales_as_period_columns_double() -> None:
    scaling.check_time_scales(
        lambda columns: period_segments_at(scaling.ROWS[0], levels=4, columns=columns), (2, 4))


@pytest.mark.scaling
@pytest.mark.slow
def test_period_segment_construction_keeps_peak_flat_as_period_columns_double() -> None:
    scaling.check_peak_flat(
        lambda columns: period_segments_at(scaling.ROWS[0], levels=4, columns=columns), (2, 4))


def _sorts_of(monkeypatch: pytest.MonkeyPatch, job: Callable[[], object]
              ) -> dict[str, list[np.ndarray]]:
    """What `job` gave `np.argsort` (to sort) and `np.unique` (to group), in turn."""
    given: dict[str, list[np.ndarray]] = {"argsort": [], "unique": []}

    def recording(name: str, plain: Callable[..., object]) -> Callable[..., object]:
        def recorded(array: np.ndarray, *args: object, **kwargs: object) -> object:
            given[name].append(np.array(array))
            return plain(array, *args, **kwargs)

        return recorded

    with monkeypatch.context() as patched:
        for name, plain in (("argsort", np.argsort), ("unique", np.unique)):
            patched.setattr(np, name, recording(name, plain))
        job()
    return given


def _two_models_rows(rows: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """A number Target's (actual, one model's predictions, another's, units) on `rows` rows,
    ten to a Unit."""
    rng = np.random.default_rng(79)
    actual = rng.normal(10, 3, rows)
    return (actual, actual + rng.normal(0, 2, rows), actual + rng.normal(0, 1.5, rows),
            rng.integers(0, rows // 10, rows))


@pytest.mark.parametrize("measure", ["errors", "weighted errors", "interactions"])
def test_a_number_target_s_rows_are_sorted_and_grouped_once_whatever_the_batches(
        measure: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    actual, first, second, units = _two_models_rows(400)
    weights = None
    if measure == "weighted errors":
        weights = np.random.default_rng(80).uniform(0.2, 3.0, len(actual))

    def job() -> object:
        if measure == "interactions":
            return segments.interaction_misses_of([], actual, first, second, units, seed=1,
                                                  level=0.95)
        return segments.error_measures_of(actual, first, units, 1, level=0.95, weights=weights)

    counts = []
    for resamples_a_batch in (20, 2):
        monkeypatch.setattr(intervals, "WEIGHT_CELLS", resamples_a_batch * len(actual))
        given = _sorts_of(monkeypatch, job)
        counts.append({name: len(arrays) for name, arrays in given.items()})
    assert counts[0] == counts[1], "ten batches sorted or grouped more than one batch did"


def test_a_segment_s_rows_are_sorted_and_grouped_once_for_every_model(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # Each model's own misses need their own sort; the actual values and the Units are the
    # same rows for every model.
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    actual, first, second, units = _two_models_rows(400)
    shared = []
    for predictions in ({"a": first}, {"a": first, "b": second, "c": (first + second) / 2}):
        given = _sorts_of(monkeypatch, lambda: segments.segment_tables_of(
            [], actual, predictions, units, None, yes_no=False, seed=1, level=0.95))
        shared.append((sum(np.array_equal(array, actual) for array in given["argsort"]),
                       sum(len(array) == len(actual) for array in given["unique"])))
    # (Sorts of the actual values, groupings of the rows; np.quantile's own calls are shorter.)
    assert shared[0] == shared[1], "the rows were sorted or grouped again for each model"


@pytest.mark.parametrize("yes_no", [False, True])
def test_a_segment_s_measures_are_the_same_whatever_models_are_measured_at_once(
        yes_no: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    actual, first, second, units = _two_models_rows(400)
    if yes_no:
        actual = (actual > 10).astype(np.float64)
        first, second = (1 / (1 + np.exp(10 - predicted)) for predicted in (first, second))
    predictions = {"a": first, "b": second, "c": (first + second) / 2}

    def tables() -> dict[str, pd.DataFrame]:
        return segments.segment_tables_of([], actual, predictions, units, None, yes_no=yes_no,
                                          seed=1, level=0.95)

    together = tables()
    monkeypatch.setattr(segments, "MODEL_ROWS_AT_ONCE", 2 * len(actual))
    in_groups = tables()
    assert list(in_groups) == list(together)
    for model, table in together.items():
        pd.testing.assert_frame_equal(in_groups[model], table, check_exact=True)


def segment_tables_job(rows: int, models: int) -> Callable[[], object]:
    """Every model's Segment table for a number Target on `rows` Validation rows, the rows and
    the predictions made before the job is measured."""
    actual, first, second, units = _two_models_rows(rows)
    predictions = {f"model {number}": first + (second - first) * number / models
                   for number in range(models)}

    def job() -> object:
        return segments.segment_tables_of([], actual, predictions, units, None, yes_no=False,
                                          seed=1, level=0.95)

    return job


@pytest.mark.slow
@pytest.mark.scaling
def test_segment_tables_keep_peak_flat_as_models_double(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 40)
    scaling.check_peak_flat(lambda models: segment_tables_job(scaling.ROWS[0], models), (4, 8))


def paired_errors_job(monkeypatch: pytest.MonkeyPatch, rows: int, weighted: bool
                      ) -> Callable[[], object]:
    """The paired difference of two models' error measures for a number Target on `rows`
    Validation rows, at 40 resamples, the rows made before the job is measured."""
    monkeypatch.setattr(intervals, "RESAMPLES", 40)
    actual, first, second, units = _two_models_rows(rows)
    weights = None
    if weighted:
        weights = np.random.default_rng(81).uniform(0.2, 3.0, rows)

    def job() -> object:
        before = segments.error_statistics_of(actual, first, units, weights=weights)
        after = segments.error_statistics_of(actual, second, units, weights=weights)

        def differences(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
            measured = after(unit_counts)
            return {name: values - measured[name]
                    for name, values in before(unit_counts).items()}

        return intervals.estimates_with_unit_intervals_of(differences, units, 1, 0.95)

    return job


@pytest.mark.slow
@pytest.mark.scaling
@pytest.mark.parametrize("weighted", [False, True])
def test_a_number_target_s_paired_comparison_scales_as_rows_double(
        weighted: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    scaling.check_time_scales(lambda rows: paired_errors_job(monkeypatch, rows, weighted),
                              scaling.ROWS)


def every_sentence_a_user_reads() -> list[str]:
    """Every sentence and note segments.py writes for a Report, and each of its refusals."""
    rows = planted_rows()
    table = planted_site_table()
    sentences = [segments.under_floors_sentence(40, 1), segments.under_floors_sentence(300, 3),
                 segments.under_floors_sentence(40, 7), segments.CLUSTER_NOTE,
                 segments.FOUND_NOTE, segments.found_note_of("Confirmation"),
                 segments.under_floors_sentence(40, 1, part="Confirmation"),
                 segments.winners_curse_sentence(table)]
    refusals = [
        (np.array([1.0, 2.0]), np.array([1.0]), False),
        (np.array([], dtype=float), np.array([], dtype=float), False),
        (np.array([1.0, np.nan]), np.array([1.0, 2.0]), False),
        (np.array([0.0, 2.0]), np.array([0.5, 0.5]), True),
        (np.array([0.0, 1.0]), np.array([0.5, 1.5]), True),
    ]
    for actual, predicted, yes_no in refusals:
        with pytest.raises(Refused) as refused:
            segments.error_measures_of(actual, predicted, np.arange(len(actual)), seed=1,
                                       yes_no=yes_no, level=0.95)
        sentences.append(str(refused.value))
    for weights in (np.ones(9), np.zeros(10)):
        with pytest.raises(Refused) as refused:
            segments.error_measures_of(ACTUAL, PREDICTED, TEN_UNITS, seed=1, weights=weights,
                                       level=0.95)
        sentences.append(str(refused.value))
    with pytest.raises(Refused) as refused:
        segments.cluster_segments_of(rows, ["site"], seed=1)
    return [*sentences, str(refused.value)]


def test_every_sentence_a_user_reads_passes_the_banned_wording_check() -> None:
    for sentence in every_sentence_a_user_reads():
        assert sentence
        assert banned_phrases_in(sentence, is_effects=False, inside_conditional=False) == [], (
            sentence)


def test_one_unit_is_written_without_a_plural() -> None:
    assert "from 1 Unit," in segments.under_floors_sentence(40, 1)


def test_a_scan_segment_naming_a_naive_one_is_scored_once_and_best_models_read_it() -> None:
    rows = with_a_site_aware_model(planted_rows())
    is_large_miss = large_misses(rows)
    found = (segments.naive_segments_of(rows, ["site"], None)
             + segments.scan_segments_of(rows, ["site"], is_large_miss,
                                         rows["unit"].to_numpy()))
    tables = {model: table_of(rows, found, model) for model in ["predicted", "site_aware"]}
    table = tables["predicted"]
    assert table["segment"].is_unique
    assert table.set_index("segment").loc["site = harbour", "kind"] == "naive"
    best = segments.best_models_of(tables, yes_no=False).set_index("segment")
    assert best.loc["site = harbour", "best_model"] == "site_aware"


def test_unranked_segments_follow_every_ranked_one_and_clusters_come_last() -> None:
    rows = planted_rows()
    found, _ = segments.cluster_segments_of(rows, ["staff"], seed=4)
    table = table_of(rows, segments.naive_segments_of(rows, ["site"], None) + found)
    kinds_in_order = [(row.kind == "cluster", not row.ranked)
                      for row in table.iloc[1:].itertuples()]
    assert kinds_in_order == sorted(kinds_in_order, key=lambda pair: (pair[0], pair[1]))


def test_a_found_segment_s_note_says_which_groups_its_p_value_counts() -> None:
    rows = planted_rows()
    is_large_miss = large_misses(rows)
    found = segments.scan_segments_of(rows, ["site"], is_large_miss, rows["unit"].to_numpy())
    table = table_of(rows, found)
    assert (table.loc[table["ranked"], "note"] == segments.FOUND_NOTE).all()
    assert segments.found_note_of("Validation") == segments.FOUND_NOTE


def test_the_table_says_how_many_groups_each_adjusted_p_value_counts() -> None:
    rows = planted_rows()
    columns = ["site", "weekday", "staff"]
    found = segments.scan_segments_of(rows, columns, large_misses(rows),
                                      rows["unit"].to_numpy())
    table = table_of(rows, found)
    tested = table["p_value"].notna()
    # Every group the scan scored, those it didn't keep among them.
    assert found[0].searched > len(found)
    assert (table.loc[tested, "groups_counted"] == found[0].searched).all()
    assert table.loc[~tested, "groups_counted"].isna().all()


def test_a_table_scored_on_the_confirmation_part_names_that_part_in_its_notes() -> None:
    # The found Segments re-formed on the Confirmation part: no note there says the rows
    # were searched, and one under the floors counts Confirmation rows.
    rows = planted_rows()
    found = segments.scan_segments_of(rows, ["site"], large_misses(rows),
                                      rows["unit"].to_numpy())
    tiny = segments.Segment(name="site = tiny", kind="naive", columns=["site"],
                            rows=np.flatnonzero(rows["site"] == "tiny"))
    table = segments.segment_table_of([*found, tiny], rows["actual"].to_numpy(),
                                      rows["predicted"].to_numpy(), rows["unit"].to_numpy(),
                                      None, yes_no=False, seed=5, part="Confirmation",
                                      level=0.95)
    notes = table.set_index("segment")["note"]
    found_note = segments.found_note_of("Confirmation")
    assert "Confirmation part" in found_note and "same Validation rows" not in found_note
    assert (table.loc[table["ranked"], "note"] == found_note).all()
    assert "40 Confirmation rows" in notes["site = tiny"]


def test_the_scan_crosses_columns_of_many_values_without_a_cell_for_every_pair() -> None:
    rng = np.random.default_rng(13)
    rows = 20_000
    table = pd.DataFrame({"first": rng.integers(0, 20_000, rows).astype(str),
                          "second": rng.integers(0, 20_000, rows).astype(str)})
    tracemalloc.start()
    segments.scan_segments_of(table, ["first", "second"], rng.random(rows) < 0.1,
                              np.arange(rows))
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    # A cell for every pair of values would be 400 million cells, gigabytes.
    assert peak < 50_000_000


def test_a_segment_whose_units_all_miss_alike_gets_no_p_value() -> None:
    actual = np.r_[np.zeros(900), np.full(100, 10.0)]
    units = np.r_[np.arange(900) % 50, 1000 + np.arange(100) % 5]
    alike = segments.Segment(name="alike", kind="naive", columns=["x"],
                             rows=np.arange(900, 1000))
    table = segments.segment_table_of([alike], actual, np.zeros(1000), units, None,
                                      yes_no=False, seed=1, level=0.95).set_index("segment")
    assert math.isnan(table.loc["alike", "p_value"])
    assert table.loc["alike", "ranked"]


def test_names_a_user_reads_are_plain_for_large_numbers_and_missing_months() -> None:
    rows = planted_rows()
    rows["revenue"] = 1_234_567.0 + np.arange(len(rows))
    rows.loc[rows.index[:5], "order_date"] = pd.NaT
    names = [segment.name for segment in segments.naive_segments_of(rows, ["site"],
                                                                    "order_date")]
    assert "site = north and order_date = missing" in names
    found = segments.scan_segments_of(rows, ["revenue"], np.ones(len(rows), dtype=bool),
                                      rows["unit"].to_numpy())
    assert "e+" not in " ".join(segment.name for segment in found)
    nothing_to_split = segments.tree_segments_of(rows, ["staff"], np.zeros(len(rows), bool),
                                                 seed=1)
    assert [segment.name for segment in nothing_to_split] == ["every row"]


def test_a_segment_s_name_writes_its_numbers_as_a_report_does() -> None:
    # As every number a person reads: four significant figures and a true minus sign.
    rows = planted_rows()
    rows["balance"] = np.linspace(-1.23456, 98_765.4, len(rows))
    is_large_miss = (rows["balance"] < rows["balance"].quantile(0.1)).to_numpy()
    found = segments.scan_segments_of(rows, ["balance"], is_large_miss,
                                      rows["unit"].to_numpy())
    assert found[0].name.startswith("\u22121.235 ≤ balance < ")  # a true minus
    named = segments.scan_segments_of(rows, ["balance"], ~is_large_miss,
                                      rows["unit"].to_numpy())
    assert any(segment.name.endswith("≤ balance ≤ 98,765") for segment in named)

def test_the_under_floors_sentence_names_each_floor_it_falls_under() -> None:
    assert "under the floor of 5 Units," in segments.under_floors_sentence(300, 3)
    assert "under the floor of 100 rows," in segments.under_floors_sentence(40, 7)
    assert "under the floors of 100 rows and 5 Units," in segments.under_floors_sentence(40, 3)


def test_one_ranked_segment_gets_no_winner_s_curse_caution() -> None:
    rows = planted_rows()
    harbour = [segment for segment in segments.naive_segments_of(rows, ["site"], None)
               if segment.name == "site = harbour"]
    assert segments.winners_curse_sentence(table_of(rows, harbour)) == ""


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(segments).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == segments.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []


def test_row_group_contrast_names_a_tiny_numeric_cut() -> None:
    from eda_helper.segments import row_group_contrasts_of

    table = pd.DataFrame({"price": [0.0009, 0.0008, 0.0001, 0.0002]})
    description = row_group_contrasts_of(
        table, ["price"], np.array([0, 1]), np.ones(4, dtype=bool))

    assert description.iloc[0]["description"] == (
        "price above about 0.0005 in 100.0% of the group, against 0.0% of the other rows.")


# --- The three Segment readings: the detectable difference, the best level, time to event ---


def _reading_modules() -> list[ModuleType]:
    from eda_helper import segments_best_level, segments_detectable, segments_survival
    return [segments_detectable, segments_best_level, segments_survival]


def _table_reading_modules() -> list[ModuleType]:
    """The readings whose columns `segment_table_of` adds from its table alone; the best
    level's columns, which need the Target's direction, are tested in
    `test_segments_best_level.py`."""
    from eda_helper import segments_detectable, segments_survival
    return [segments_detectable, segments_survival]


def _small_segment_table() -> pd.DataFrame:
    actual = np.r_[np.zeros(900), np.full(100, 10.0)]
    units = np.arange(1000) % 100
    harbour = segments.Segment(name="harbour", kind="naive", columns=["site"],
                               rows=np.arange(900, 1000))
    north = segments.Segment(name="north", kind="naive", columns=["site"],
                             rows=np.arange(0, 300))
    return segments.segment_table_of([harbour, north], actual, np.zeros(1000), units, None,
                                     yes_no=False, seed=1, level=0.95)


@pytest.mark.parametrize("position", range(2))
def test_each_segment_reading_gives_columns_row_for_row_with_the_table(position: int) -> None:
    reading = _table_reading_modules()[position]
    finished = _small_segment_table()
    table = finished.drop(columns=reading.columns_of(
        finished, level=0.95, smallest_difference=None).columns)
    added = reading.columns_of(table, level=0.95, smallest_difference=None)
    assert isinstance(added, pd.DataFrame)
    assert added.index.equals(table.index)
    assert not set(added.columns) & set(table.columns)


@pytest.mark.parametrize("position", range(3))
def test_each_segment_reading_gives_its_report_section_as_lines(position: int) -> None:
    reading = _reading_modules()[position]
    lines = reading.report_lines_of(_small_segment_table())
    assert isinstance(lines, list)
    assert all(isinstance(line, str) for line in lines)


@pytest.mark.parametrize("position", range(2))
def test_the_segment_table_carries_each_reading_s_columns(
        position: int, monkeypatch: pytest.MonkeyPatch) -> None:
    reading = _table_reading_modules()[position]
    column = f"planted_{reading.__name__.rsplit('.', 1)[-1]}"

    def planted(table: pd.DataFrame, *, level: float,
                smallest_difference: float | None) -> pd.DataFrame:
        return pd.DataFrame({column: "read " + table["segment"].astype(str)},
                            index=table.index)

    monkeypatch.setattr(reading, "columns_of", planted)
    table = _small_segment_table()
    assert column in table.columns
    assert (table[column] == "read " + table["segment"]).all()
    # The reading reads the finished table: the overall row first, then the ranked Segments.
    assert table["segment"].iloc[0] == "overall"


# --- The time-to-event reading's words (the user's answer of 2026-12-09, Q20) ---------------


def _time_to_event_sentence() -> str:
    """The time-to-event reading's sentence for one Segment whose Kaplan-Meier median and
    restricted mean are given."""
    from eda_helper import segments_survival
    table = pd.DataFrame([{
        "segment": "region = north", "kind": "naive", "units": 200, "events": 120,
        "censored": 80, "median days": 400.0, "median low": 350.0, "median high": 460.0,
        "restricted mean days": 250.0, "restricted mean low": 240.0,
        "restricted mean high": 260.0, segments_survival.EVENT: "churned"}])
    added = segments_survival.columns_of(table, level=0.95, smallest_difference=None)
    return str(added[segments_survival.READING].iloc[0])


def test_the_median_time_is_said_as_an_estimate_not_a_counted_fact() -> None:
    # The median is read off the Kaplan-Meier curve, which estimates past the censored Units:
    # never "half of its Units had churned", as if counted.
    median, _, restricted = _time_to_event_sentence().partition(";")
    assert "half of its 200 Units had churned" not in median, median
    assert "estimat" in median, median
    assert "on average" in restricted, restricted


@pytest.mark.parametrize(("actual", "predicted", "missing"), [
    ([1.0, 2.0, 3.0], [1.0, np.nan, np.nan], "predicted"),
    ([1.0, np.nan, 3.0], [1.0, 2.0, 3.0], "actual")])
def test_a_refusal_for_missing_values_says_which_side_and_how_many(
        actual: list[float], predicted: list[float], missing: str) -> None:
    # 28's beginner reader, stops 1 to 3: a search's fit meets this refusal too, with no
    # Segment and no row a person could leave out.
    with pytest.raises(Refused) as refused:
        segments.error_measures_of(np.array(actual), np.array(predicted), np.arange(3), seed=1,
                                   level=0.95)
    said = str(refused.value)
    assert "Segment" not in said
    assert missing in said and "actual or predicted" not in said
    count = sum(np.isnan(actual if missing == "actual" else predicted))
    assert re.search(rf"\b{count} of (?:the )?3\b", said), said
