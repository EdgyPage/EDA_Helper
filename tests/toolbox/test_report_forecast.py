"""The forecast Workflow's Report, `eda_helper/report_forecast.py`, written by the runner at the
end of a forecast run, as a person runs one: `go`, which runs every step, then the Report.

The tests read two Reports, each made once for the file: a forecast run of the example Study
(`eh.example_study`), its order values summed and its items averaged week by week, two years
of weeks; and a run of a small synthetic Study of weekly counts that follow no pattern, at nine
sites, under two years of weeks, one series for each of the top seven sites and one for the
other two. Each is held to `forecasting` run on the same Clean dataset's every row.

What the Report must do: show each series' forecast with its 80% and 95% intervals and the
model's own beside them, how many held-out Confirmation weeks fell inside the 80% interval, and
the methods compared on Validation; say when seasonal naive was kept, and when the seasonal
methods were left out for want of two years; say a forecast as expected, never certain; link
the Statistics guide's entry for each method it names; and pass every Report check.
"""

from __future__ import annotations

import html
import re

import numpy as np
import pandas as pd
import pytest

import report_checks
from eda_helper import forecasting, report_forecast
from eda_helper.text import number_text
from test_chart_contract import report_contract_problems_in
from test_steps_explore import prepared_example, prepared_study
from test_steps_forecast import EXAMPLE_MEASURES, Forecasted, expected_forecasts, forecast_run

# The Statistics guide's entries the Report links, one for each method it names.
GUIDE_ENTRIES = ["seasonal-naive", "ets", "arima", "stl", "mase", "rolling-origin"]
# A forecast said as certain, where a Report says what is expected.
CERTAIN = re.compile(r"\bwill\b", re.IGNORECASE)
# What a planning record's name looks like, which nothing that ships names.
PLANNING_RECORD = re.compile(r"\b(?:D\d{2}|v0\db-\d+|v1b-\d+)\b|\bticket\b|work computer",
                             re.IGNORECASE)
# The synthetic Study's sites, by how many of its orders each takes: past eight levels, the
# top seven get a series each and the last two one "Other" series.
SITE_SHARES = {"north": 20, "south": 18, "east": 16, "west": 14, "central": 12,
               "harbour": 10, "valley": 8, "ridge": 1, "coast": 1}
NOISY_DAYS = 700
NOISY_ROWS = 12_000


def shown_text(text: str) -> str:
    """The text the Report shows outside its Methods appendix, its spaces made single."""
    return re.sub(r"\s+", " ", html.unescape(report_checks.text_outside_methods_of(text)))


def noisy_orders(seed: int = 5) -> pd.DataFrame:
    """Orders over 100 weeks at nine sites, each day's orders drawn alike all year: weekly
    counts that follow no pattern, with under two years to see a year's shape in."""
    rng = np.random.default_rng(seed)
    sites = rng.choice(list(SITE_SHARES), NOISY_ROWS,
                       p=np.array(list(SITE_SHARES.values())) / sum(SITE_SHARES.values()))
    day_numbers = rng.integers(0, NOISY_DAYS, NOISY_ROWS)
    day_numbers[:2] = [0, NOISY_DAYS - 1]
    days = pd.Timestamp("2024-01-01") + pd.to_timedelta(day_numbers, "D")
    return pd.DataFrame({
        "order_id": [f"o{number}" for number in range(NOISY_ROWS)],
        "order_date": days.strftime("%Y-%m-%d"), "site": sites,
        "order_value": np.round(rng.normal(50, 10, NOISY_ROWS), 2)})


@pytest.fixture(scope="module")
def example(tmp_path_factory: pytest.TempPathFactory) -> Forecasted:
    folder = prepared_example(tmp_path_factory, tmp_path_factory.mktemp("example") / "study")
    return forecast_run(folder, "weekly", {"date": "order_date", "measures": EXAMPLE_MEASURES},
                        report_forecast.forecast_report)


@pytest.fixture(scope="module")
def noisy(tmp_path_factory: pytest.TempPathFactory) -> Forecasted:
    folder = prepared_study(tmp_path_factory.mktemp("noisy") / "study",
                            {"orders.csv": noisy_orders()})
    return forecast_run(folder, "by-site", {
        "date": "order_date", "measures": [{"measure": "order_value", "how": "count"}],
        "group": "site"}, report_forecast.forecast_report)


def report_text(forecasted: Forecasted) -> str:
    return (forecasted.run_folder / "report.html").read_text(encoding="utf-8")


# --- Each series' forecast --------------------------------------------------------------------


def test_the_example_report_passes_every_report_check(example: Forecasted) -> None:
    report_file = example.run_folder / "report.html"
    assert report_checks.problems_in_report(report_file, is_effects=False) == []
    assert report_contract_problems_in(report_text(example)) == []


def test_each_series_shows_its_forecast_with_80_and_95_percent_intervals(
        example: Forecasted) -> None:
    shown = shown_text(report_text(example))
    for forecast in expected_forecasts(example):
        first = forecast.forward.iloc[0]
        assert re.search(rf"are expected between {re.escape(number_text(first['lower_80']))} "
                         rf"and {re.escape(number_text(first['upper_80']))} \(80%\)", shown), (
            forecast.measure)
        for column in ("forecast", "lower_95", "upper_95"):
            assert number_text(first[column]) in shown, (forecast.measure, column)
        for week in (forecast.forward.index[0], forecast.forward.index[-1]):
            assert f"{week:%Y-%m-%d}" in shown, (forecast.measure, week)


def test_the_models_own_interval_stands_beside_the_empirical_one(example: Forecasted) -> None:
    shown = shown_text(report_text(example))
    for forecast in expected_forecasts(example):
        first = forecast.forward.iloc[0]
        for column in ("model_lower_80", "model_upper_80"):
            assert number_text(first[column]) in shown, (forecast.measure, column)


def test_each_series_says_its_coverage_on_the_held_out_weeks(example: Forecasted) -> None:
    shown = shown_text(report_text(example))
    for forecast in expected_forecasts(example):
        assert (f"{forecast.coverage[80]} of {forecast.held_out_weeks} held-out weeks fell "
                "inside the 80% interval") in shown, forecast.measure


def test_each_series_shows_the_methods_compared_with_their_scores(example: Forecasted) -> None:
    shown = shown_text(report_text(example))
    for forecast in expected_forecasts(example):
        assert set(forecast.methods.index) <= set(forecasting.METHODS)
        assert forecasting.SEASONAL_NAIVE in forecast.methods.index
        for method, scores in forecast.methods.iterrows():
            assert method in shown
            assert number_text(scores["mae"]) in shown, (forecast.measure, method)
            assert number_text(scores["mase"]) in shown, (forecast.measure, method)
        assert forecast.lines[0] in shown, forecast.measure


def test_a_forecast_is_said_as_expected_never_certain(example: Forecasted) -> None:
    shown = shown_text(report_text(example))
    assert "expected between" in shown
    assert CERTAIN.findall(shown) == []


def test_the_report_links_the_guide_entry_of_each_method(example: Forecasted) -> None:
    text = report_text(example)
    for entry in GUIDE_ENTRIES:
        assert f'href="#guide-{entry}"' in text, entry


def test_the_report_names_no_planning_record(example: Forecasted) -> None:
    assert PLANNING_RECORD.findall(shown_text(report_text(example))) == []


# --- Series by level, seasonal naive kept, under two years ------------------------------------


def test_a_grouping_column_shows_the_top_seven_levels_and_the_rest_as_other(
        noisy: Forecasted) -> None:
    shown = shown_text(report_text(noisy))
    for site in list(SITE_SHARES)[:7]:
        assert site in shown
    assert "Other (2 levels)" in shown
    assert len(expected_forecasts(noisy)) == 8


def test_the_report_says_when_seasonal_naive_was_kept(noisy: Forecasted) -> None:
    shown = shown_text(report_text(noisy))
    expected = expected_forecasts(noisy)
    assert any(forecast.kept == forecasting.SEASONAL_NAIVE for forecast in expected)
    for forecast in expected:
        assert forecast.lines[0] in shown
        assert forecast.lines[1] in shown


def test_under_two_years_the_report_says_the_seasonal_methods_were_left_out(
        noisy: Forecasted) -> None:
    shown = shown_text(report_text(noisy))
    assert "STL was left out" in shown
    assert all(forecasting.STL not in forecast.methods.index
               for forecast in expected_forecasts(noisy))


def test_the_noisy_report_passes_every_report_check(noisy: Forecasted) -> None:
    report_file = noisy.run_folder / "report.html"
    assert report_checks.problems_in_report(report_file, is_effects=False) == []
    assert report_contract_problems_in(report_text(noisy)) == []
