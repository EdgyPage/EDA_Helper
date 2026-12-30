"""Process capability: the share outside spec, Pp and Ppk, Cp and Cpk from the spread within
weeks, each with its interval resampling whole weeks, and the percentile method for a measure
the normal doesn't fit."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest
import scaling
from scipy import stats

from eda_helper import capability
from eda_helper.refusals import Refused
from eda_helper.suite_control_charts import c4, weekly_chart_of
from eda_helper.suite_distributions import fits_of

FIRST_MONDAY = np.datetime64("2024-01-01")
LEVEL = 0.95


def weekly_rows(weeks: int, per_week: int, seed: int, *, mean: float = 10.0, sd: float = 1.0,
                week_sd: float = 0.0) -> tuple[np.ndarray, pd.Series, np.ndarray]:
    """Normal values, `per_week` rows in each of `weeks` weeks starting on a Monday, each
    week's mean drawn around `mean` with spread `week_sd`: the values, their dates and each
    row's week number."""
    rng = np.random.default_rng(seed)
    week_of_row = np.repeat(np.arange(weeks), per_week)
    week_means = mean + rng.normal(0.0, week_sd, weeks)
    values = rng.normal(week_means[week_of_row], sd)
    days = week_of_row * 7 + rng.integers(0, 7, len(week_of_row))
    dates = pd.Series(FIRST_MONDAY + days.astype("timedelta64[D]"))
    return values, dates, week_of_row


def pooled_within_sd(values: np.ndarray, week_of_row: np.ndarray) -> float:
    """The pooled within-week standard deviation over c4 of its degrees of freedom plus 1."""
    squares = 0.0
    freedom = 0
    for week in np.unique(week_of_row):
        in_week = values[week_of_row == week]
        squares += float(np.sum((in_week - in_week.mean()) ** 2))
        freedom += len(in_week) - 1
    return math.sqrt(squares / freedom) / c4(freedom + 1)


def width(estimate: capability.Estimate) -> float:
    return estimate.high - estimate.low


# The indices on a near-normal measure


def test_normal_indices_and_the_share_outside_match_their_formulas() -> None:
    values, dates, week_of_row = weekly_rows(30, 200, seed=1)
    lower, upper = 7.0, 14.0

    found = capability.capability_of(values, lower=lower, upper=upper, dates=dates, seed=3,
                                     level=LEVEL)

    mean = values.mean()
    overall = values.std(ddof=1)
    within = pooled_within_sd(values, week_of_row)
    assert found.n == len(values)
    assert found.qq_correlation >= capability.QQ_CORRELATION_FLOOR
    assert set(found.indices) == {"Pp", "Ppk", "Cp", "Cpk"}
    assert found.indices["Pp"].estimate == pytest.approx((upper - lower) / (6 * overall),
                                                         rel=1e-3)
    assert found.indices["Ppk"].estimate == pytest.approx(
        min(upper - mean, mean - lower) / (3 * overall), rel=1e-3)
    assert found.indices["Cp"].estimate == pytest.approx((upper - lower) / (6 * within),
                                                         rel=1e-3)
    assert found.indices["Cpk"].estimate == pytest.approx(
        min(upper - mean, mean - lower) / (3 * within), rel=1e-3)
    share = np.mean((values < lower) | (values > upper))
    assert found.outside_percent.estimate == pytest.approx(100 * share)
    assert found.outside_ppm.estimate == pytest.approx(1e6 * share)
    expected_outside = stats.norm.cdf((lower - mean) / overall) + stats.norm.sf(
        (upper - mean) / overall)
    assert found.z_bench.estimate == pytest.approx(stats.norm.isf(expected_outside), rel=1e-3)


def test_each_index_and_the_share_outside_has_an_interval_around_its_estimate() -> None:
    values, dates, _ = weekly_rows(30, 200, seed=2, week_sd=0.3)

    found = capability.capability_of(values, lower=6.0, upper=13.5, dates=dates, seed=4,
                                     level=LEVEL)

    for estimate in [*found.indices.values(), found.outside_percent, found.outside_ppm,
                     found.z_bench]:
        assert estimate.low <= estimate.estimate <= estimate.high


def test_a_week_resampled_interval_is_wider_than_one_treating_rows_as_independent() -> None:
    # Weeks whose means move as much as the rows within them: the 4,000 rows tell little more
    # than the 20 weeks, so a row-level interval would be falsely narrow.
    values, dates, _ = weekly_rows(20, 200, seed=5, week_sd=1.0)

    found = capability.capability_of(values, lower=4.0, upper=16.0, dates=dates, seed=6,
                                     level=LEVEL)

    pp = found.indices["Pp"]
    freedom = len(values) - 1
    row_level_width = pp.estimate * (math.sqrt(stats.chi2.ppf(0.975, freedom) / freedom)
                                     - math.sqrt(stats.chi2.ppf(0.025, freedom) / freedom))
    assert width(pp) > 2 * row_level_width


def test_week_resampling_reads_only_each_week_s_count_sum_and_sum_of_squares() -> None:
    values, dates, week_of_row = weekly_rows(26, 100, seed=7)
    # In each week, three rows read 0, 3, 3 in one copy and 1, 1, 4 in the other: the same
    # count, sum (6) and sum of squares (18), so the same week summaries.
    first_rows = np.searchsorted(week_of_row, np.arange(26))
    one, other = values.copy(), values.copy()
    for first in first_rows:
        one[first:first + 3] = 8.5 + np.array([0.0, 3.0, 3.0]) / 2
        other[first:first + 3] = 8.5 + np.array([1.0, 1.0, 4.0]) / 2

    found_one = capability.capability_of(one, lower=6.0, upper=14.0, dates=dates, seed=8,
                                         level=LEVEL)
    found_other = capability.capability_of(other, lower=6.0, upper=14.0, dates=dates, seed=8,
                                           level=LEVEL)

    for name in ("Pp", "Ppk", "Cp", "Cpk"):
        one_index, other_index = found_one.indices[name], found_other.indices[name]
        assert (one_index.estimate, one_index.low, one_index.high) == pytest.approx(
            (other_index.estimate, other_index.low, other_index.high), rel=1e-9)


def test_with_no_date_only_pp_and_ppk_show_with_a_line_saying_why() -> None:
    values, _, _ = weekly_rows(30, 200, seed=9)

    found = capability.capability_of(values, lower=7.0, upper=13.0, seed=1, level=LEVEL)

    assert set(found.indices) == {"Pp", "Ppk"}
    assert any("Cp" in line and "date" in line for line in found.lines)


def test_a_one_sided_spec_gives_the_one_sided_indices() -> None:
    values, dates, week_of_row = weekly_rows(30, 200, seed=10, mean=3.0)
    upper = 6.0

    found = capability.capability_of(values, upper=upper, dates=dates, seed=2, level=LEVEL)

    mean = values.mean()
    overall = values.std(ddof=1)
    within = pooled_within_sd(values, week_of_row)
    assert set(found.indices) == {"Ppk", "Cpk"}
    assert found.indices["Ppk"].estimate == pytest.approx((upper - mean) / (3 * overall),
                                                          rel=1e-3)
    assert found.indices["Cpk"].estimate == pytest.approx((upper - mean) / (3 * within),
                                                          rel=1e-3)
    assert found.outside_percent.estimate == pytest.approx(100 * np.mean(values > upper))
    assert found.z_bench.estimate == pytest.approx((upper - mean) / overall, rel=1e-3)


def test_a_target_value_is_kept_and_leaves_the_indices_as_they_are() -> None:
    values, dates, _ = weekly_rows(30, 200, seed=11)

    plain = capability.capability_of(values, lower=7.0, upper=13.0, dates=dates, seed=5,
                                     level=LEVEL)
    aimed = capability.capability_of(values, lower=7.0, upper=13.0, target=10.5, dates=dates,
                                     seed=5, level=LEVEL)

    assert aimed.target == 10.5
    for name in ("Pp", "Ppk", "Cp", "Cpk"):
        assert aimed.indices[name] == plain.indices[name]


def test_missing_values_are_left_out() -> None:
    values, dates, _ = weekly_rows(30, 200, seed=12)
    with_gaps = values.copy()
    with_gaps[::10] = np.nan

    found = capability.capability_of(with_gaps, lower=7.0, upper=13.0, dates=dates, seed=6,
                                     level=LEVEL)

    present = with_gaps[~np.isnan(with_gaps)]
    assert found.n == len(present)
    assert found.indices["Pp"].estimate == pytest.approx(
        6.0 / (6 * present.std(ddof=1)), rel=1e-3)


def test_the_share_outside_resamples_whole_units() -> None:
    # 40 Units of 100 rows, 4 of them wholly above the upper limit: their rows move together,
    # so resampling Units gives a wider interval than resampling rows.
    rng = np.random.default_rng(13)
    units = np.repeat(np.arange(40), 100)
    values = rng.normal(10.0, 1.0, len(units)) + np.where(units < 4, 10.0, 0.0)

    by_unit = capability.capability_of(values, lower=5.0, upper=15.0, units=units, seed=7,
                                       level=LEVEL)
    by_row = capability.capability_of(values, lower=5.0, upper=15.0, seed=7, level=LEVEL)

    assert by_unit.outside_percent.estimate == pytest.approx(10.0)
    assert width(by_unit.outside_percent) > 2 * width(by_row.outside_percent)


# The percentile method on a measure the normal doesn't fit


def fitted_percentiles(values: np.ndarray, seed: int) -> tuple[str, float, float]:
    """The continuous family v1's fits rank best by AIC, and its 0.135th and 99.865th
    percentiles."""
    fits = fits_of(values, "numeric", seed)
    best = next(fit for fit in fits.fits
                if not fit.discrete and fits.aic_ranks[fit.distribution] == 1)
    p = best.parameters
    shapes = {
        "normal": lambda: stats.norm(p["mean"], p["standard deviation"]),
        "lognormal": lambda: stats.lognorm(p["standard deviation of the log"],
                                           scale=math.exp(p["mean of the log"])),
        "gamma": lambda: stats.gamma(p["shape"], scale=p["scale"]),
        "weibull": lambda: stats.weibull_min(p["shape"], scale=p["scale"]),
        "exponential": lambda: stats.expon(scale=p["scale"]),
    }
    shape = shapes[best.distribution]()
    return best.distribution, float(shape.ppf(0.00135)), float(shape.ppf(0.99865))


def test_a_skewed_measure_under_10_000_values_takes_its_percentiles_from_the_best_fit() -> None:
    rng = np.random.default_rng(14)
    values = rng.lognormal(1.0, 0.8, 4_000)
    lower, upper = 0.2, 40.0

    found = capability.capability_of(values, lower=lower, upper=upper, seed=8, level=LEVEL)

    family, low, high = fitted_percentiles(values, seed=8)
    assert found.qq_correlation < capability.QQ_CORRELATION_FLOOR
    assert found.indices == {}
    assert found.percentile is not None
    assert found.percentile.source == family
    assert found.percentile.low_percentile == pytest.approx(low, rel=1e-3)
    assert found.percentile.high_percentile == pytest.approx(high, rel=1e-3)
    assert found.percentile.indices["Pp"].estimate == pytest.approx(
        (upper - lower) / (high - low), rel=1e-3)
    assert found.outside_percent.estimate == pytest.approx(
        100 * np.mean((values < lower) | (values > upper)))


def test_a_skewed_measure_of_10_000_values_or_more_takes_data_percentiles() -> None:
    rng = np.random.default_rng(15)
    values = rng.lognormal(1.0, 0.8, capability.PERCENTILE_METHOD_VALUES * 5)
    lower, upper = 0.2, 60.0

    found = capability.capability_of(values, lower=lower, upper=upper, seed=9, level=LEVEL)

    low, high = np.percentile(values, [0.135, 99.865])
    assert found.indices == {}
    assert found.percentile.source == "data"
    assert found.percentile.low_percentile == pytest.approx(low, rel=1e-2)
    assert found.percentile.high_percentile == pytest.approx(high, rel=1e-2)
    assert found.percentile.indices["Pp"].estimate == pytest.approx(
        (upper - lower) / (high - low), rel=1e-2)


# The wording


def test_the_wording_leads_with_the_share_outside_and_names_the_reference_never_capable(
        ) -> None:
    values, dates, _ = weekly_rows(30, 200, seed=16)

    found = capability.capability_of(values, lower=7.0, upper=13.0, dates=dates, seed=10,
                                     level=LEVEL)

    text = "\n".join(found.lines)
    assert "outside" in found.lines[0] and "parts per million" in found.lines[0]
    for name in found.indices:
        assert any(name in line and "interval" in line for line in found.lines), name
    # "benchmark" is a word the glossary avoids (the user's answer of 2026-12-09, Q16).
    assert "a reference many customers ask for" in text
    assert "benchmark" not in text.lower()
    assert "1.33" in text
    assert "capable" not in text.lower()
    assert "sigma level" not in text.lower()
    assert "Z.bench" in text


def test_the_wording_warns_of_a_shift_where_the_weekly_chart_flags_weeks() -> None:
    first, first_dates, _ = weekly_rows(10, 200, seed=17, mean=10.0)
    second, second_dates, _ = weekly_rows(10, 200, seed=18, mean=14.0)
    values = np.concatenate([first, second])
    dates = pd.concat([first_dates, second_dates + pd.Timedelta(days=70)], ignore_index=True)
    steady, steady_dates, _ = weekly_rows(20, 200, seed=19)

    shifted = capability.capability_of(values, lower=5.0, upper=19.0, dates=dates, seed=11,
                                       level=LEVEL)
    stable = capability.capability_of(steady, lower=5.0, upper=15.0, dates=steady_dates,
                                      seed=11, level=LEVEL)

    warning = "the process shifted during these weeks"
    assert any(warning in line for line in shifted.lines)
    assert not any(warning in line for line in stable.lines)


def test_one_flagged_week_is_a_flag_not_a_shift() -> None:
    # One week's mean past the I-MR chart's limits (one rule-1 point) is a flag to look at,
    # not "the process shifted" (the user's answer of 2026-12-09, Q16).
    values, dates, week_of_row = weekly_rows(30, 200, seed=20)
    values = values + np.where(week_of_row == 15, 1.5, 0.0)

    found = capability.capability_of(values, lower=5.0, upper=15.0, dates=dates, seed=11,
                                     level=LEVEL)

    assert len(found.shifted_weeks) == 1
    text = " ".join(found.lines)
    assert "the process shifted" not in text
    assert "flag" in text


# What can't be read


@pytest.mark.parametrize(("lower", "upper"), [(None, None), (10.0, 10.0), (12.0, 8.0)])
def test_limits_that_can_t_be_read_are_refused(lower: float | None,
                                               upper: float | None) -> None:
    values, _, _ = weekly_rows(4, 50, seed=20)
    with pytest.raises(Refused, match="limit"):
        capability.capability_of(values, lower=lower, upper=upper, seed=1, level=LEVEL)


# At size: rows 250,000 to 500,000 over 52 weeks, and the weeks 52 to 104 over 250,000 rows.


def _capability_job(rows: int, weeks: int):
    values, dates, _ = weekly_rows(weeks, rows // weeks, seed=21)

    def job() -> object:
        return capability.capability_of(values, lower=6.0, upper=14.0, dates=dates, seed=12,
                                        level=LEVEL)

    return job


def _skewed_capability_job(rows: int):
    """A skewed measure over 52 weeks, which the percentile method reads from the data."""
    _, dates, _ = weekly_rows(52, rows // 52, seed=22)
    values = np.random.default_rng(23).lognormal(1.0, 0.8, len(dates))

    def job() -> object:
        return capability.capability_of(values, lower=0.2, upper=60.0, dates=dates, seed=13,
                                        level=LEVEL)

    return job


@pytest.mark.slow
@pytest.mark.scaling
def test_capability_runtime_scales_with_rows_and_weeks() -> None:
    scaling.check_time_scales(lambda rows: _capability_job(rows, 52), scaling.ROWS)
    scaling.check_time_scales(lambda weeks: _capability_job(scaling.ROWS[0], weeks), (52, 104))


@pytest.mark.slow
@pytest.mark.scaling
def test_the_percentile_method_s_runtime_scales_with_rows() -> None:
    scaling.check_time_scales(_skewed_capability_job, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_capability_peak_memory_stays_flat_as_weeks_double() -> None:
    scaling.check_peak_flat(lambda weeks: _capability_job(scaling.ROWS[0], weeks), (52, 104))


def test_the_weeks_flagged_are_the_weekly_chart_s_where_weeks_are_missing() -> None:
    # Pairs of weeks, each pair a week from the next and far from it in level: ranges that
    # jumped the gaps would make limits so wide that no week is flagged.
    levels = np.repeat(np.tile([10.0, 14.0], 6), 2)
    levels += np.tile([0.0, 0.2], 12)
    week_of_row = np.repeat([3 * pair + week for pair in range(12) for week in (0, 1)], 20)
    values = np.repeat(levels, 20) + np.tile([-0.5, 0.5], 240)
    dates = pd.Series(FIRST_MONDAY + 7 * week_of_row.astype("timedelta64[D]"))

    found = capability.capability_of(values, lower=5.0, upper=19.0, dates=dates, seed=11,
                                     level=LEVEL)

    chart = weekly_chart_of(pd.Series(values), dates, [])
    assert chart is not None
    flagged = chart.panels[0].signals["western_electric_1"]
    assert len(flagged) == 24
    assert [str(np.datetime64(int(day), "D")) for day in found.shifted_weeks] == [
        chart.subgroups[position] for position in flagged]


def test_capability_reads_no_shift_where_the_weekly_chart_has_no_limits() -> None:
    values, dates, week_of_row = weekly_rows(12, 50, seed=21)
    every_other = pd.Series(dates.to_numpy() + 7 * week_of_row.astype("timedelta64[D]"))
    found = capability.capability_of(values, lower=5.0, upper=15.0, dates=every_other, seed=11,
                                     level=LEVEL)
    assert found.shifted_weeks == []
    assert np.isfinite(found.indices["Ppk"].estimate)
