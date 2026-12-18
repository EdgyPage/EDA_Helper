"""The graphs of quality, on synthetic data: capability, the histogram of a measure with its
spec limits, its target and its fitted shape; and the Pareto chart, a category's levels by
rows or by a weight's sum, largest first, at most `PARETO_BARS` bars with "Other" always last,
and a cumulative-share line; and each column's missing share with its interval. Each chart
function of `charts_quality` is drawn here (`chart_functions_not_drawn`), and `GRAPHS` draws
each graph for the chart contract and its palette, held for every chart module in
`test_charts_experiment.py`."""

from __future__ import annotations

from collections.abc import Callable
from xml.etree import ElementTree

import numpy as np
import pandas as pd
import pytest

from eda_helper import charts_quality
from eda_helper.capability import Capability, capability_of
from eda_helper.charts_distributions import Chart, DrawnFor
from test_chart_contract import chart_functions_not_drawn, contract_problems_of

DRAWN_FOR = DrawnFor(run="run-describe-orders-1", datasets=["clean-orders-1"],
                     made_by="capability", units={"minutes": "minutes"}, level=0.95)


# --- Synthetic data ---------------------------------------------------------------------------


def normal_minutes(rows: int = 600, seed: int = 1) -> np.ndarray:
    return np.random.default_rng(seed).normal(loc=30.0, scale=2.0, size=rows)


def skewed_minutes(rows: int = 2_000, seed: int = 2) -> np.ndarray:
    return np.random.default_rng(seed).lognormal(mean=3.0, sigma=0.6, size=rows)


def reading_of(values: np.ndarray, *, lower: float | None, upper: float | None,
               target: float | None = None) -> Capability:
    return capability_of(values, lower=lower, upper=upper, target=target, seed=7, level=0.95)


def capability_drawn(values: np.ndarray, reading: Capability) -> Chart:
    return charts_quality.capability_chart(values, reading, "minutes",
                                           "graph:capability-minutes", drawn_for=DRAWN_FOR)


def coded_rows(rows_per_level: list[int], seed: int = 3) -> np.ndarray:
    """Codes into levels 0, 1, ..., with `rows_per_level[i]` rows of level i, shuffled."""
    codes = np.repeat(np.arange(len(rows_per_level)), rows_per_level)
    return np.random.default_rng(seed).permutation(codes)


def level_names(count: int) -> list[str]:
    return [f"cause {index:02d}" for index in range(count)]


def pareto_drawn(codes: np.ndarray, levels: list[str], **keywords: object) -> Chart:
    return charts_quality.pareto_chart(codes, levels, "cause", "graph:pareto-cause",
                                       drawn_for=DRAWN_FOR, **keywords)


# --- Reading a drawn graph --------------------------------------------------------------------


def elements_of_class(chart: Chart, css_class: str) -> list[ElementTree.Element]:
    tree = ElementTree.fromstring(chart.artifact.svg)
    return [element for element in tree.iter()
            if css_class in element.get("class", "").split()]


def bar_lengths(chart: Chart) -> np.ndarray:
    """Each bar's length, in drawn order: its height where the bars stand, else its width."""
    bars = elements_of_class(chart, "bar")
    heights = np.array([float(bar.get("height", "0")) for bar in bars])
    widths = np.array([float(bar.get("width", "0")) for bar in bars])
    return heights if np.ptp(heights) > np.ptp(widths) else widths


# --- Every chart of the module, for the contract ----------------------------------------------


def _two_sided_capability() -> Chart:
    values = normal_minutes()
    return capability_drawn(values, reading_of(values, lower=24.0, upper=36.0, target=30.0))


def _one_sided_capability() -> Chart:
    values = skewed_minutes()
    return capability_drawn(values, reading_of(values, lower=None, upper=60.0))


def _pareto_by_rows() -> Chart:
    rows = [400, 250, 120, 60, 30, *[5] * 30]
    return pareto_drawn(coded_rows(rows), level_names(len(rows)))


def _pareto_by_weight() -> Chart:
    rows = [300, 200, 100, 50]
    codes = coded_rows(rows)
    weights = np.where(codes == 3, 100.0, 1.0)
    return pareto_drawn(codes, level_names(len(rows)), weights=weights, weight_column="cost")


def missing_counts(parts: dict[str, dict[str, tuple[int, int]]]) -> pd.DataFrame:
    """The counts the missing shares graph draws: for each set of rows counted, each column's
    missing values and rows."""
    return pd.DataFrame([{"part": part, "column": column, "missing": missing, "rows": rows}
                         for part, columns in parts.items()
                         for column, (missing, rows) in columns.items()])


def _missing_shares() -> Chart:
    counts = missing_counts({"Raw Training": {"wait": (120, 1_000), "site": (0, 1_000)},
                             "Clean Training": {"wait": (40, 980), "site": (0, 980)}})
    return charts_quality.missing_shares_chart(counts, "graph:missing-shares",
                                               drawn_for=DRAWN_FOR)


GRAPHS: dict[str, Callable[[], Chart]] = {
    "each column's missing share, Raw beside Clean": _missing_shares,
    "capability, two-sided with a target": _two_sided_capability,
    "capability, one-sided, skewed": _one_sided_capability,
    "Pareto by rows": _pareto_by_rows,
    "Pareto by a weight's sum": _pareto_by_weight,
}


def test_every_chart_function_of_the_module_is_drawn_for_the_contract() -> None:
    assert chart_functions_not_drawn(charts_quality, list(GRAPHS.values())) == []


# --- Capability -------------------------------------------------------------------------------


def test_capability_draws_both_spec_limits_the_target_and_the_fitted_shape_over_its_bars(
        ) -> None:
    chart = _two_sided_capability()
    assert len(elements_of_class(chart, "bar")) >= 5
    assert len(elements_of_class(chart, "spec-limit")) == 2
    assert len(elements_of_class(chart, "target")) == 1
    assert len(elements_of_class(chart, "fitted-shape")) == 1
    assert len(chart.series) >= 2 and chart.legend


def test_a_one_sided_spec_draws_its_one_limit_and_no_target() -> None:
    chart = _one_sided_capability()
    assert len(elements_of_class(chart, "spec-limit")) == 1
    assert elements_of_class(chart, "target") == []
    assert len(elements_of_class(chart, "fitted-shape")) == 1


def test_capability_names_the_normal_as_its_shape_where_the_normal_fits() -> None:
    values = normal_minutes()
    reading = reading_of(values, lower=24.0, upper=36.0)
    assert reading.indices
    chart = capability_drawn(values, reading)
    assert any("normal" in name for name in chart.legend)


def test_capability_names_the_best_fitting_family_where_the_normal_does_not_fit() -> None:
    values = skewed_minutes()
    reading = reading_of(values, lower=None, upper=60.0)
    assert reading.percentile is not None and reading.percentile.source != "data"
    chart = capability_drawn(values, reading)
    assert any(reading.percentile.source in name for name in chart.legend)
    assert not any("normal" == name for name in chart.legend)


def test_capability_counts_the_values_drawn_and_leaves_out_the_missing() -> None:
    values = normal_minutes()
    values[:25] = np.nan
    chart = capability_drawn(values, reading_of(values, lower=24.0, upper=36.0))
    assert chart.artifact.n == len(values) - 25
    assert contract_problems_of(chart) == []


def test_capability_s_axis_across_says_the_measure_s_units() -> None:
    assert "minutes" in _two_sided_capability().x_title
    assert "in minutes" in _two_sided_capability().x_title


# --- The Pareto chart -------------------------------------------------------------------------


def test_a_pareto_puts_its_levels_largest_first_with_a_cumulative_share() -> None:
    rows = [30, 400, 60, 250, 120]
    chart = pareto_drawn(coded_rows(rows), level_names(len(rows)))
    data = chart.artifact.data
    assert list(data["level"]) == ["cause 01", "cause 03", "cause 04", "cause 02", "cause 00"]
    assert list(data["rows"]) == [400, 250, 120, 60, 30]
    assert np.allclose(data["share"], np.array([400, 250, 120, 60, 30]) / 860)
    assert np.allclose(data["cumulative share"], np.cumsum([400, 250, 120, 60, 30]) / 860)
    assert len(elements_of_class(chart, "cumulative")) == 1
    assert len(chart.series) == 2 and len(chart.legend) == 2


def test_a_pareto_s_bars_start_at_zero_in_proportion_to_their_rows() -> None:
    rows = [400, 250, 120, 60, 30]
    chart = pareto_drawn(coded_rows(rows), level_names(len(rows)))
    lengths = bar_lengths(chart)
    assert len(lengths) == len(rows)
    assert np.allclose(lengths / np.array(rows), lengths[0] / rows[0], rtol=0.02)


def test_a_pareto_draws_at_most_its_bars_with_the_rest_as_other_last() -> None:
    rows = [400, 250, 120, 60, 30, *[5] * 30]
    chart = _pareto_by_rows()
    data = chart.artifact.data
    assert len(data) == charts_quality.PARETO_BARS
    assert len(elements_of_class(chart, "bar")) == charts_quality.PARETO_BARS
    assert data["level"].iloc[-1] == "Other"
    assert list(data["level"]).count("Other") == 1
    assert data["rows"].sum() == sum(rows)
    assert data["cumulative share"].iloc[-1] == pytest.approx(1.0)


def test_other_stays_last_even_where_it_holds_more_rows_than_any_level() -> None:
    rows = [1_000, *[50] * 39]
    chart = pareto_drawn(coded_rows(rows), level_names(len(rows)))
    data = chart.artifact.data
    assert data["level"].iloc[-1] == "Other"
    assert data["rows"].iloc[-1] > data["rows"].iloc[0]
    assert data["level"].iloc[0] == "cause 00"


def test_a_pareto_of_no_more_levels_than_its_bars_has_no_other() -> None:
    rows = list(range(charts_quality.PARETO_BARS, 0, -1))
    chart = pareto_drawn(coded_rows(rows), level_names(len(rows)))
    assert "Other" not in list(chart.artifact.data["level"])
    assert len(chart.artifact.data) == charts_quality.PARETO_BARS


def test_a_pareto_by_a_weight_sorts_by_the_weight_s_sum_not_by_rows() -> None:
    chart = _pareto_by_weight()
    data = chart.artifact.data
    # cause 03 has the fewest rows (50) but costs 100 each: 5,000 against 300, 200 and 100.
    assert list(data["level"]) == ["cause 03", "cause 00", "cause 01", "cause 02"]
    assert list(data["sum of cost"]) == pytest.approx([5_000.0, 300.0, 200.0, 100.0])
    assert data["share"].iloc[0] == pytest.approx(5_000 / 5_600)
    assert "cost" in chart.y_title


def test_each_bar_s_share_has_its_interval_in_the_table_and_not_on_the_chart() -> None:
    chart = _pareto_by_rows()
    data = chart.artifact.data
    assert (data["share low"] <= data["share"]).all()
    assert (data["share"] <= data["share high"]).all()
    assert (data["share low"] < data["share high"]).any()
    assert "share low" in chart.data_table
    tree = ElementTree.fromstring(chart.artifact.svg)
    assert not any("interval" in element.get("class", "") for element in tree.iter())


def test_a_pareto_leaves_out_rows_with_no_level_and_counts_those_drawn() -> None:
    rows = [300, 200, 100]
    codes = coded_rows(rows)
    codes[:40] = -1
    chart = pareto_drawn(codes, level_names(len(rows)))
    assert chart.artifact.n == sum(rows) - 40
    assert chart.artifact.data["rows"].sum() == sum(rows) - 40
    assert contract_problems_of(chart) == []


# --- Each column's missing share --------------------------------------------------------------


def test_missing_shares_draw_each_column_s_share_and_interval_largest_first() -> None:
    chart = _missing_shares()
    data = chart.artifact.data
    assert list(dict.fromkeys(data["column"])) == ["wait", "site"]
    wait = data[(data["part"] == "Raw Training") & (data["column"] == "wait")].iloc[0]
    assert wait["missing %"] == pytest.approx(12.0)
    assert wait["low %"] < 12.0 < wait["high %"]
    assert {"Raw Training", "Clean Training"} <= set(data["part"])
    assert len(elements_of_class(chart, "dot")) == 4


def test_missing_shares_draw_at_most_their_columns_and_say_so() -> None:
    many = {f"column_{index}": (index, 100)
            for index in range(charts_quality.MISSING_COLUMNS_DRAWN + 5)}
    chart = charts_quality.missing_shares_chart(missing_counts({"Rows checked": many}),
                                                "graph:missing-shares", drawn_for=DRAWN_FOR)
    drawn = chart.artifact.data["column"]
    assert len(drawn) == charts_quality.MISSING_COLUMNS_DRAWN
    assert drawn.iloc[0] == f"column_{charts_quality.MISSING_COLUMNS_DRAWN + 4}"
    assert "the table's file holds every one" in chart.artifact.caption

