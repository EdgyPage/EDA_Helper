"""The graphs of time, on synthetic data: Kaplan-Meier curves by group, each with its band,
the horizons marked and the censoring stated; and a forecast, its history, its forecast and
its 80% and 95% bands, with how many held-out weeks fell inside them on Confirmation. Each is
drawn by `GRAPHS` for the chart contract (`contract_problems_of`), its palette and its
"y by x" title, held for every chart module in `test_charts_experiment.py`, and each chart
function of `charts_time` is drawn here (`chart_functions_not_drawn`)."""

from __future__ import annotations

from collections.abc import Callable
from xml.etree import ElementTree

import numpy as np
import pandas as pd

from eda_helper import charts_time, survival
from eda_helper.charts_distributions import Chart, DrawnFor
from eda_helper.forecasting import Forecast
from eda_helper.text import number_text
from test_chart_contract import chart_functions_not_drawn
from test_survival import durations_of_table, grouped_table

DRAWN_FOR = DrawnFor(run="run-explore-customers-1", datasets=["clean-customers-1"],
                     made_by="time to event", units={"days": "days", "orders": "orders"},
                     level=0.95)
EIGHT_HAZARDS = {f"region {index}": 1 / (100 + 40 * index) for index in range(8)}


# --- Synthetic data ---------------------------------------------------------------------------


def kaplan_meier_drawn(table: pd.DataFrame, *, grouped: bool = True,
                       **keywords: object) -> Chart:
    durations = durations_of_table(table)
    groups = table["region"] if grouped else None
    curves = survival.kaplan_meier_of(durations, groups)
    return charts_time.kaplan_meier_chart(
        durations, curves, "days", "graph:kaplan-meier-days",
        group_column="region" if grouped else None, drawn_for=DRAWN_FOR, **keywords)


def history_weeks(weeks: int = 156, seed: int = 4) -> pd.Series:
    """Weekly orders, indexed by each week's Monday, as `forecasting.weekly_series` gives."""
    values = np.random.default_rng(seed).normal(2_000, 80, weeks)
    return pd.Series(values, index=pd.date_range("2022-01-03", periods=weeks, freq="W-MON"),
                     name="orders")


def forecast_after(history: pd.Series, *, horizon: int = 13) -> Forecast:
    """A Forecast of `horizon` weeks after `history`, its 80% band inside its 95% band, which
    11 and 13 of 13 held-out weeks fell inside."""
    weeks = pd.date_range(history.index[-1] + pd.Timedelta(weeks=1), periods=horizon,
                          freq="W-MON")
    centre = np.full(horizon, 2_000.0)
    spread = np.linspace(80, 140, horizon)
    forward = pd.DataFrame({
        "forecast": centre,
        "lower_80": centre - 1.3 * spread, "upper_80": centre + 1.3 * spread,
        "lower_95": centre - 2.0 * spread, "upper_95": centre + 2.0 * spread,
        "model_lower_80": centre - 1.28 * spread, "model_upper_80": centre + 1.28 * spread,
        "model_lower_95": centre - 1.96 * spread, "model_upper_95": centre + 1.96 * spread,
    }, index=weeks)
    methods = pd.DataFrame({"mae": [70.0, 64.0], "mase": [1.0, 0.91]},
                           index=["seasonal naive", "ETS"])
    return Forecast(measure="orders", kept="ETS", methods=methods, confirmation_mae=66.0,
                    confirmation_mase=0.93, held_out_weeks=13, coverage={80: 11, 95: 13},
                    forward=forward, warnings=(), lines=())


def forecast_drawn(history: pd.Series | None = None) -> Chart:
    history = history_weeks() if history is None else history
    return charts_time.forecast_chart(history, forecast_after(history),
                                      "graph:forecast-orders", drawn_for=DRAWN_FOR,
                                      taken_by="sum")


# --- Reading a drawn graph --------------------------------------------------------------------


def elements_of_class(chart: Chart, css_class: str) -> list[ElementTree.Element]:
    tree = ElementTree.fromstring(chart.artifact.svg)
    return [element for element in tree.iter()
            if css_class in element.get("class", "").split()]


def words_of(chart: Chart) -> str:
    """What a person reads beside the graph: its caption and what it says of its method."""
    return f"{chart.artifact.caption} {chart.method}"


# --- Every chart of the module, for the contract ----------------------------------------------


def _kaplan_meier_by_group() -> Chart:
    return kaplan_meier_drawn(grouped_table(per_group=600))


def _kaplan_meier_of_every_row() -> Chart:
    return kaplan_meier_drawn(grouped_table(per_group=600), grouped=False)


def _kaplan_meier_of_eight_groups() -> Chart:
    return kaplan_meier_drawn(grouped_table(per_group=150, hazards=EIGHT_HAZARDS))


def _forecast() -> Chart:
    return forecast_drawn()


GRAPHS: dict[str, Callable[[], Chart]] = {
    "Kaplan-Meier by group": _kaplan_meier_by_group,
    "Kaplan-Meier of every row": _kaplan_meier_of_every_row,
    "Kaplan-Meier of eight groups": _kaplan_meier_of_eight_groups,
    "forecast": _forecast,
}


def test_every_chart_function_of_the_module_is_drawn_for_the_contract() -> None:
    assert chart_functions_not_drawn(charts_time, list(GRAPHS.values())) == []


# --- Kaplan-Meier curves ----------------------------------------------------------------------


def test_kaplan_meier_draws_one_curve_and_one_band_for_each_group_with_a_legend() -> None:
    chart = _kaplan_meier_by_group()
    assert len(elements_of_class(chart, "curve")) == 2
    assert len(elements_of_class(chart, "band")) == 2
    assert sorted(chart.series) == ["north", "south"]
    assert sorted(chart.legend) == ["north", "south"]


def test_kaplan_meier_draws_up_to_eight_groups_each_its_own_curve() -> None:
    chart = _kaplan_meier_of_eight_groups()
    assert len(chart.series) == survival.KAPLAN_MEIER_LEVELS
    assert len(elements_of_class(chart, "curve")) == survival.KAPLAN_MEIER_LEVELS
    assert len(chart.legend) == survival.KAPLAN_MEIER_LEVELS


def test_kaplan_meier_styles_every_group_survival_may_give() -> None:
    styled = charts_time.KAPLAN_MEIER_CSS
    for index in range(1, survival.KAPLAN_MEIER_LEVELS + 1):
        assert f".kaplan-meier .group-{index}.curve" in styled
        assert f".kaplan-meier .group-{index}.band" in styled


def test_kaplan_meier_of_every_row_draws_one_curve_with_its_band() -> None:
    chart = _kaplan_meier_of_every_row()
    assert len(elements_of_class(chart, "curve")) == 1
    assert len(elements_of_class(chart, "band")) == 1
    assert len(chart.series) == 1


def test_kaplan_meier_marks_each_default_horizon() -> None:
    chart = _kaplan_meier_by_group()
    assert len(elements_of_class(chart, "horizon")) == len(survival.HORIZON_DAYS)


def test_kaplan_meier_marks_the_horizons_the_person_names() -> None:
    chart = kaplan_meier_drawn(grouped_table(per_group=600), horizons=(60, 180))
    assert len(elements_of_class(chart, "horizon")) == 2


def test_kaplan_meier_s_table_holds_every_curve_s_steps_and_band() -> None:
    table = grouped_table(per_group=600)
    durations = durations_of_table(table)
    curves = survival.kaplan_meier_of(durations, table["region"])
    data = kaplan_meier_drawn(table).artifact.data
    assert {"group", "day", "share", "lower", "upper"} <= set(data.columns)
    for curve in curves:
        steps = data[data["group"] == curve.group]
        assert len(steps) == len(curve.time)
        assert np.allclose(steps["share"], curve.share)
    assert (data["lower"] <= data["share"] + 1e-12).all()
    assert (data["share"] <= data["upper"] + 1e-12).all()


def test_kaplan_meier_states_its_censoring_and_counts_every_unit_followed() -> None:
    table = grouped_table(per_group=600)
    durations = durations_of_table(table)
    chart = kaplan_meier_drawn(table)
    assert durations.censored > 0
    assert number_text(durations.censored) in words_of(chart)
    assert number_text(len(durations.time)) in words_of(chart)
    assert chart.artifact.n == len(durations.time)


def test_kaplan_meier_s_axes_are_days_across_and_the_share_without_the_event_up() -> None:
    chart = _kaplan_meier_by_group()
    assert "days" in chart.x_title
    assert "share" in chart.y_title.lower()


# --- The forecast -----------------------------------------------------------------------------


def test_the_forecast_draws_its_history_its_forecast_and_both_bands() -> None:
    chart = _forecast()
    assert len(elements_of_class(chart, "history")) == 1
    assert len(elements_of_class(chart, "forecast")) == 1
    assert len(elements_of_class(chart, "band-80")) == 1
    assert len(elements_of_class(chart, "band-95")) == 1
    assert len(chart.series) == 4 and len(chart.legend) == 4


def test_the_forecast_s_table_holds_the_history_and_the_forward_weeks_with_their_bands(
        ) -> None:
    history = history_weeks()
    forecast = forecast_after(history)
    data = forecast_drawn(history).artifact.data
    assert len(data) == len(history) + len(forecast.forward)
    assert {"forecast", "lower_80", "upper_80", "lower_95", "upper_95"} <= set(data.columns)
    forward = data.dropna(subset=["forecast"])
    assert len(forward) == len(forecast.forward)
    assert np.allclose(forward["upper_95"], forecast.forward["upper_95"])


def test_the_forecast_states_its_coverage_on_confirmation() -> None:
    words = words_of(_forecast())
    assert "11 of 13" in words
    assert "80%" in words


def test_the_forecast_says_expected_never_will() -> None:
    assert " will " not in f" {words_of(_forecast()).lower()} "


def test_the_forecast_s_title_and_axis_say_how_a_week_s_rows_were_taken() -> None:
    # 15's reader, stop 7 (build ticket 17 of report-readability-build): "orders by week"
    # never said whether a week's value is its sum or its mean; the weekly line says it.
    history = history_weeks()
    for taken_by, title in (("sum", "Sum of orders by week, with its forecast"),
                            ("mean", "Mean of orders by week, with its forecast")):
        chart = charts_time.forecast_chart(history, forecast_after(history),
                                           "graph:forecast-orders", drawn_for=DRAWN_FOR,
                                           taken_by=taken_by)
        assert chart.artifact.title == title
        assert f"{taken_by} of orders" in chart.y_title


def test_the_forecast_s_axis_up_names_the_measure_and_counts_its_history_weeks() -> None:
    chart = _forecast()
    assert "orders" in chart.y_title
    assert chart.artifact.n == len(history_weeks())
