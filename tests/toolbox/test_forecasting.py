"""Forecasting, `eda_helper/forecasting.py`: the weekly series and its groups, the methods
compared by rolling-origin forecasts over the week Split's Validation weeks, seasonal naive
kept unless a method beats it, the kept one scored once on Confirmation, the empirical
intervals and their coverage, and the sentence a person reads; on synthetic series this file
makes."""

from __future__ import annotations

import re
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest

from eda_helper import forecasting
from eda_helper.refusals import Refused
from eda_helper.text import p_value_text
from scaling import ROWS, check_peak_flat, check_time_scales

FIRST_MONDAY = "2021-01-04"
WEEKS_PER_YEAR = 365.25 / 7
INTERVAL_COLUMNS = ["forecast", "lower_80", "upper_80", "lower_95", "upper_95"]
MODEL_COLUMNS = ["model_lower_80", "model_upper_80", "model_lower_95", "model_upper_95"]
SEASONAL_SEEDS = (1, 2, 3)


def weeks_from(values: np.ndarray, first_monday: str = FIRST_MONDAY) -> pd.Series:
    """A weekly series as `weekly_series` gives one: indexed by each week's Monday."""
    return pd.Series(values, index=pd.date_range(first_monday, periods=len(values),
                                                 freq="W-MON"), name="orders")


def seasonal_weeks(seed: int, years: int = 4) -> pd.Series:
    """Weekly orders with a yearly shape, a slight rise and noise."""
    rng = np.random.default_rng(seed)
    week = np.arange(int(years * WEEKS_PER_YEAR))
    shape = 300 * np.sin(2 * np.pi * week / WEEKS_PER_YEAR) + 120 * np.cos(
        4 * np.pi * week / WEEKS_PER_YEAR)
    return weeks_from(2000 + shape + 0.5 * week + rng.normal(0, 60, len(week)))


def white_noise_weeks(seed: int = 7, years: int = 3) -> pd.Series:
    rng = np.random.default_rng(seed)
    return weeks_from(rng.normal(500, 50, int(years * WEEKS_PER_YEAR)))


@pytest.fixture(scope="module")
def seasonal_forecasts() -> list[forecasting.Forecast]:
    return [forecasting.forecast_of(seasonal_weeks(seed), measure="orders")
            for seed in SEASONAL_SEEDS]


@pytest.fixture(scope="module")
def white_noise_forecast() -> forecasting.Forecast:
    return forecasting.forecast_of(white_noise_weeks(), measure="orders")


def order_rows(rows: int, seed: int = 0, levels: int = 12) -> dict[str, pd.Series]:
    """Rows of orders over about three years: a date, a value and a site, the sites' shares
    falling off so the top ones are clear."""
    rng = np.random.default_rng(seed)
    days = rng.integers(0, 3 * 365, rows)
    shares = 1 / np.arange(1, levels + 1)
    sites = rng.choice([f"site {number:02d}" for number in range(levels)], size=rows,
                       p=shares / shares.sum())
    return {"date": pd.Series(pd.Timestamp(FIRST_MONDAY) + pd.to_timedelta(days, unit="D"),
                              name="date"),
            "value": pd.Series(rng.gamma(2.0, 50.0, rows), name="value"),
            "site": pd.Series(sites, name="site")}


def expected_weeks(rows: dict[str, pd.Series], how: str) -> pd.Series:
    """What the weekly series should be, by pandas: weeks Monday to Sunday, labelled by their
    Monday."""
    mondays = rows["date"].dt.to_period("W-SUN").dt.start_time
    grouped = rows["value"].groupby(mondays)
    return {"sum": grouped.sum, "mean": grouped.mean, "count": grouped.size}[how]()


# The weekly series.

@pytest.mark.parametrize("how", ["sum", "mean", "count"])
def test_a_weekly_series_is_the_sum_mean_or_count_of_each_weeks_rows(how: str) -> None:
    rows = order_rows(5000)
    series = forecasting.weekly_series(rows["date"], rows["value"], how)
    assert len(series) == 1
    (weekly,) = series.values()
    expected = expected_weeks(rows, how)
    assert list(weekly.index) == list(expected.index)
    assert np.allclose(weekly.to_numpy(dtype=float), expected.to_numpy(dtype=float))


def test_a_grouping_column_makes_one_series_for_each_of_the_top_seven_and_other() -> None:
    rows = order_rows(20000, levels=12)
    series = forecasting.weekly_series(rows["date"], rows["value"], "count", rows["site"])
    names = list(series)
    assert len(names) == 8
    assert [name for name in names if name.startswith("site")] == [
        f"site {number:02d}" for number in range(7)]
    assert sum(name.startswith("Other") for name in names) == 1
    total = sum(weekly.reindex(expected_weeks(rows, "count").index, fill_value=0)
                for weekly in series.values())
    assert np.array_equal(total.to_numpy(), expected_weeks(rows, "count").to_numpy())


def test_a_grouping_column_with_few_levels_keeps_each_level() -> None:
    rows = order_rows(3000, levels=3)
    series = forecasting.weekly_series(rows["date"], rows["value"], "sum", rows["site"])
    assert sorted(series) == ["site 00", "site 01", "site 02"]


def test_an_unknown_way_of_making_a_week_is_refused() -> None:
    rows = order_rows(100)
    with pytest.raises(Refused):
        forecasting.weekly_series(rows["date"], rows["value"], "median")


# The methods, judged on the week Split.

def test_on_a_seasonal_series_ets_or_stl_beats_seasonal_naive(
        seasonal_forecasts: list[forecasting.Forecast]) -> None:
    for forecast in seasonal_forecasts:
        assert {"seasonal naive", "ETS", "ARIMA", "STL"} <= set(forecast.methods.index)
        beating = forecast.methods.loc[["ETS", "STL"], "mae"].min()
        assert beating < forecast.methods.loc["seasonal naive", "mae"]
        assert forecast.kept != "seasonal naive"
        assert forecast.methods.loc[forecast.kept, "mase"] < 1


def test_the_80_percent_intervals_cover_about_80_percent_of_held_out_weeks(
        seasonal_forecasts: list[forecasting.Forecast]) -> None:
    held_out = sum(forecast.held_out_weeks for forecast in seasonal_forecasts)
    inside_80 = sum(forecast.coverage[80] for forecast in seasonal_forecasts)
    inside_95 = sum(forecast.coverage[95] for forecast in seasonal_forecasts)
    assert held_out == forecasting.HORIZON_WEEKS * len(SEASONAL_SEEDS)
    assert 0.6 <= inside_80 / held_out <= 0.95
    assert inside_95 >= inside_80


def test_on_white_noise_seasonal_naive_is_kept_and_the_report_says_so(
        white_noise_forecast: forecasting.Forecast) -> None:
    assert white_noise_forecast.kept == "seasonal naive"
    assert any("seasonal naive" in line and "kept" in line
               for line in white_noise_forecast.lines)


def pattern_p_of(values: np.ndarray, holidays: tuple[str, ...] = ()) -> float:
    """The p-value of the test for a pattern as a forecast of `values` works it out, on the
    weeks before Confirmation, without the fits that a forecast makes."""
    series = weeks_from(values)
    before_confirmation = len(series) - forecasting.HORIZON_WEEKS
    inputs = forecasting._known_inputs(
        series.index, seasonal=len(series) >= forecasting.SEASONAL_YEARS * WEEKS_PER_YEAR,
        holidays=holidays, training_weeks=before_confirmation - forecasting.HORIZON_WEEKS)
    return forecasting._pattern_p(values[:before_confirmation], inputs[:before_confirmation])


MADE_SERIES = 2_000
HOLIDAYS = tuple(f"{year}-{day}" for year in range(2021, 2027)
                 for day in ("01-01", "05-31", "07-04", "09-06", "11-25", "12-25"))


@pytest.mark.parametrize(("weeks", "holidays"), [
    (78, ()), (117, ()), (156, ()), (260, ()), (156, HOLIDAYS)])
def test_the_test_for_a_pattern_finds_one_in_5_percent_of_pure_noise(
        weeks: int, holidays: tuple[str, ...]) -> None:
    """Within three standard errors of 5%, which is what 2,000 made series can show."""
    rng = np.random.default_rng(weeks)
    found = np.mean([pattern_p_of(rng.normal(500, 50, weeks), holidays)
                     < forecasting.PATTERN_ALPHA for _ in range(MADE_SERIES)])
    reach = 3 * np.sqrt(0.05 * 0.95 / MADE_SERIES)
    assert abs(found - 0.05) <= reach, found


def test_the_test_for_a_pattern_still_finds_one_that_is_there() -> None:
    """Weeks that each keep 0.6 of the last one's miss, in at least 9 of 10 series."""
    rng = np.random.default_rng(12)
    found = []
    for _ in range(100):
        noise = rng.normal(0, 50, 117)
        for week in range(1, len(noise)):
            noise[week] += 0.6 * noise[week - 1]
        found.append(pattern_p_of(500 + noise) < forecasting.PATTERN_ALPHA)
    assert np.mean(found) >= 0.9


def test_the_test_for_a_pattern_reads_at_most_a_fifth_of_the_weeks_as_lags() -> None:
    """65 weeks that repeat after 30 are alike only at a lag past their fifth, 13, so more such
    series go unfound than where a year of lags is read, which finds every one."""
    rng = np.random.default_rng(13)
    found = [pattern_p_of(np.resize(rng.normal(500, 50, 30), 78)) < forecasting.PATTERN_ALPHA
             for _ in range(200)]
    assert np.mean(found) < 0.75


# --- ARIMA's orders ------------------------------------------------------------------------


def steady_weeks(seed: int) -> np.ndarray:
    """91 weeks about one level, each keeping 0.3 of the last one's miss."""
    noise = np.random.default_rng(seed).normal(0, 50, 91)
    for week in range(1, len(noise)):
        noise[week] += 0.3 * noise[week - 1]
    return 500 + noise


def wandering_weeks(seed: int) -> np.ndarray:
    """91 weeks of a level that wanders: each is the last one plus a random step."""
    return 5_000 + np.cumsum(np.random.default_rng(seed).normal(0, 50, 91))


def arima_orders_of(values: np.ndarray) -> tuple[int, int, int]:
    """The (p, d, q) ARIMA is given on `values`, with no known inputs."""
    return forecasting._chosen(forecasting.ARIMA, values, np.empty((len(values), 0))).shape


@pytest.mark.parametrize("made", [steady_weeks, wandering_weeks])
def test_the_same_weeks_in_other_units_give_the_same_arima(
        made: Callable[[int], np.ndarray]) -> None:
    for seed in range(4):
        orders = {units: arima_orders_of(units * made(seed)) for units in (0.001, 1.0, 1000.0)}
        assert len(set(orders.values())) == 1, (seed, orders)


def test_a_forecast_in_other_units_scores_arima_the_same() -> None:
    series = weeks_from(steady_weeks(5))
    in_dollars, in_thousands = (
        forecasting.forecast_of(series * units, measure="cost") for units in (1.0, 0.001))
    assert in_thousands.kept == in_dollars.kept
    assert in_thousands.methods.loc["ARIMA", "mase"] == pytest.approx(
        in_dollars.methods.loc["ARIMA", "mase"], rel=0.01)


@pytest.mark.parametrize(("made", "differenced"), [(steady_weeks, 0), (wandering_weeks, 1)])
def test_arima_is_differenced_where_the_level_wanders_and_not_where_it_is_steady(
        made: Callable[[int], np.ndarray], differenced: int) -> None:
    # A test for a unit root is wrong now and then, KPSS's on 3 in 10 of these wandering ones.
    chosen = [arima_orders_of(made(seed))[1] for seed in range(20, 30)]
    assert chosen.count(differenced) >= 6, chosen


def test_the_kept_method_is_scored_once_on_confirmation(
        seasonal_forecasts: list[forecasting.Forecast]) -> None:
    for forecast in seasonal_forecasts:
        assert forecast.confirmation_mae > 0
        assert np.isfinite(forecast.confirmation_mase)


def test_a_series_repeating_each_year_is_forecast_by_the_same_week_last_year() -> None:
    year = np.random.default_rng(4).normal(1000, 100, 52)
    series = weeks_from(np.tile(year, 3))
    forecast = forecasting.forecast_of(series, measure="orders")
    assert forecast.kept == "seasonal naive"
    following = np.tile(year, 4)[len(series):len(series) + forecasting.HORIZON_WEEKS]
    assert np.allclose(forecast.forward["forecast"].to_numpy(), following)


def test_under_two_years_the_seasonal_methods_are_skipped_with_a_warning() -> None:
    forecast = forecasting.forecast_of(seasonal_weeks(5, years=1.5), measure="orders")
    assert "STL" not in forecast.methods.index
    assert {"seasonal naive", "ETS", "ARIMA"} <= set(forecast.methods.index)
    assert any("2 years" in warning for warning in forecast.warnings)


def test_stl_needs_two_years_of_training_not_only_of_the_series() -> None:
    forecast = forecasting.forecast_of(seasonal_weeks(5, years=2.05), measure="orders")
    assert "STL" not in forecast.methods.index
    assert {"seasonal naive", "ETS", "ARIMA"} <= set(forecast.methods.index)
    assert any("Training holds" in warning for warning in forecast.warnings)
    assert not any("couldn't be fitted" in warning for warning in forecast.warnings)


def test_holidays_are_known_future_inputs() -> None:
    weeks = pd.date_range("2023-01-02", periods=80, freq="W-MON")
    holidays = tuple(str(monday.date() + pd.Timedelta(days=2)) for monday in weeks[3::6])
    holidays += (str((weeks[-1] + pd.Timedelta(weeks=5, days=2)).date()),)
    rng = np.random.default_rng(6)
    values = 1000 + rng.normal(0, 20, len(weeks))
    values[3::6] += 500
    forecast = forecasting.forecast_of(pd.Series(values, index=weeks, name="orders"),
                                       measure="orders", holidays=holidays)
    forward = forecast.forward["forecast"]
    holiday_week = weeks[-1] + pd.Timedelta(weeks=5)
    assert forward[holiday_week] > forward.drop(holiday_week).median() + 250


# The forward forecast, its intervals and its words.

def test_the_forecast_runs_the_horizon_forward_from_the_last_week(
        seasonal_forecasts: list[forecasting.Forecast]) -> None:
    series = seasonal_weeks(SEASONAL_SEEDS[0])
    forward = seasonal_forecasts[0].forward
    assert len(forward) == forecasting.HORIZON_WEEKS
    assert forward.index[0] == series.index[-1] + pd.Timedelta(weeks=1)
    assert list(forward.columns[:5]) == INTERVAL_COLUMNS
    assert set(MODEL_COLUMNS) <= set(forward.columns)


def test_a_longer_horizon_holds_out_and_forecasts_more_weeks() -> None:
    forecast = forecasting.forecast_of(seasonal_weeks(8), measure="orders", horizon=26)
    assert len(forecast.forward) == 26
    assert forecast.held_out_weeks == 26


def test_the_intervals_nest_around_the_forecast_with_the_models_own_beside_them(
        seasonal_forecasts: list[forecasting.Forecast]) -> None:
    for forecast in seasonal_forecasts:
        forward = forecast.forward
        assert (forward["lower_95"] <= forward["lower_80"]).all()
        assert (forward["lower_80"] <= forward["forecast"]).all()
        assert (forward["forecast"] <= forward["upper_80"]).all()
        assert (forward["upper_80"] <= forward["upper_95"]).all()
        assert np.isfinite(forward[MODEL_COLUMNS].to_numpy()).all()
        assert (forward["model_lower_80"] < forward["model_upper_80"]).all()


def test_the_coverage_and_the_forecast_are_said_as_expected_never_will(
        seasonal_forecasts: list[forecasting.Forecast]) -> None:
    lines = seasonal_forecasts[0].lines
    assert any(line.endswith(f"of {forecasting.HORIZON_WEEKS} held-out weeks fell inside "
                             "the 80% interval.") for line in lines)
    said = [line for line in lines if line.startswith("If the weekly pattern of the last ")]
    assert len(said) == 1
    assert "continues, orders in the week of " in said[0]
    # Build ticket 17 of report-readability-build: one week's value "is" expected.
    assert " is expected between " in said[0]
    assert not any(" are expected " in line for line in lines), lines
    assert said[0].endswith("(80% interval). The interval rests on "
                            f"{forecasting.HORIZON_WEEKS} Validation weeks, so it can be "
                            "far off.")
    assert not any(" will " in f" {line} " for line in lines)


def test_only_an_interval_that_rests_on_few_weeks_is_said_to_be_far_off() -> None:
    """A 95% interval needs 20 weeks for one to be expected outside it."""
    for horizon, is_few in ((4, True), (20, False)):
        ahead = forecasting.forecast_of(seasonal_weeks(4), measure="orders",
                                        horizon=horizon).lines[2]
        assert f"rests on {horizon} Validation weeks" in ahead
        assert ("can be far off" in ahead) == is_few


# The user's answers of 2026-12-09 (Q20, Q21): each sentence says what was measured.

# "beat", read from one Validation window, says more than its MAE shows.
BEAT = re.compile(r"\bbeat\b")


def test_the_kept_method_is_said_to_have_a_lower_mae_never_to_beat(
        seasonal_forecasts: list[forecasting.Forecast],
        white_noise_forecast: forecasting.Forecast) -> None:
    for forecast in [*seasonal_forecasts, white_noise_forecast]:
        for line in forecast.lines:
            assert not BEAT.search(line), line
    for forecast in seasonal_forecasts:
        assert any("lower MAE" in line for line in forecast.lines), forecast.lines


def test_where_no_pattern_is_shown_no_line_says_the_pattern_continues(
        white_noise_forecast: forecasting.Forecast) -> None:
    lines = white_noise_forecast.lines
    p_value = p_value_text(white_noise_forecast.choice.pattern_p_value)
    assert any(f"didn't show one ({p_value}" in line for line in lines), lines
    assert not any("no sign" in line for line in lines), lines
    assert not any("continues" in line for line in lines), lines
    # The forward week's interval is still given, as expected, never certain.
    assert any(" is expected between " in line for line in lines), lines


# Scaling.

def _series_job(rows: int) -> Callable[[], object]:
    data = order_rows(rows)
    return lambda: forecasting.weekly_series(data["date"], data["value"], "sum", data["site"])


@pytest.mark.slow
@pytest.mark.scaling
def test_building_the_series_time_scales_and_peak_stays_flat_as_rows_double() -> None:
    check_time_scales(_series_job, ROWS)
    check_peak_flat(_series_job, ROWS)


def _forecasts_job(count: int) -> Callable[[], object]:
    many = {f"site {number}": seasonal_weeks(number, years=1.5) for number in range(count)}
    return lambda: forecasting.forecasts_of(many, measure="orders", horizon=4)


@pytest.mark.slow
@pytest.mark.scaling
def test_forecasting_time_scales_and_peak_stays_flat_as_series_double() -> None:
    check_time_scales(_forecasts_job, (2, 4))
    check_peak_flat(_forecasts_job, (2, 4))


def test_each_series_gets_its_own_forecast() -> None:
    many = {name: seasonal_weeks(seed, years=1.5) for seed, name in enumerate(["a", "b"])}
    forecasts = forecasting.forecasts_of(many, measure="orders", horizon=4)
    assert list(forecasts) == ["a", "b"]
    assert all(len(forecast.forward) == 4 for forecast in forecasts.values())
