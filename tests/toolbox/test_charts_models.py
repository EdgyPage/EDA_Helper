"""The fixed model graphs draw the values from their shared records."""

from __future__ import annotations

import xml.etree.ElementTree as ElementTree
from collections.abc import Callable
from functools import partial

import numpy as np
import pandas as pd
import pytest

from eda_helper import charts_models
from eda_helper.charts_distributions import Chart, DrawnFor
from eda_helper.records import CostCurve, LearningCurve, ModelCurve, SearchPath
from scaling import ROWS, check_time_scales
from test_charts_distributions import bars_drawn_by_bar_row
from test_charts_findings import assert_a_straight_line_map, drawn, marks

DRAWN_FOR = DrawnFor(run="run-explore-orders-2", datasets=["clean-orders-3"],
                    made_by="distributions", units={"delivery": "days", "distance": "km"},
                    level=0.95)
AVERAGE_PREDICTIONS = np.linspace(1, 3, 20) ** 2
MODEL = ModelCurve(
    model="OLS", predictor="distance",
    values=np.linspace(5, 95, 20).tolist(),
    average_predictions=AVERAGE_PREDICTIONS.tolist(),
    individual_predictions=[(AVERAGE_PREDICTIONS + 1 + index / 20).tolist()
                            for index in range(50)],
)
LEARNING = LearningCurve(
    model="OLS", training_rows=[12_500, 25_000, 50_000, 100_000, 200_000],
    validation_scores=[9, 7, 6, 4, 3], validation_intervals=[(7, 10), (6, 9), (4, 7),
                                                           (3, 6), (2, 5)],
)
COST = CostCurve(
    thresholds=[0.05, 0.23, 0.5, 0.8], expected_costs=[56, 41, 58, 69],
    intervals=[(48, 63), (36, 47), (49, 65), (57, 73)], chosen_threshold=0.23, units="dollars",
)
SEARCH = SearchPath(fits_spent=[1, 3, 4, 8], best_validation_scores=[0.61, 0.74, 0.74, 0.79])


def model_curve(*, population: int = 250_000) -> Chart:
    return charts_models.model_curve_chart(
        MODEL, "delivery", "graph:delivery-by-distance", drawn_for=DRAWN_FOR,
        rows_drawn=2_000, rows_left_out=population - 2_000)


def learning_curve() -> Chart:
    return charts_models.learning_curve_chart(LEARNING, "graph:learning", drawn_for=DRAWN_FOR)


def cost_curve() -> Chart:
    return charts_models.cost_curve_chart(COST, "graph:cost", drawn_for=DRAWN_FOR)


def search_path() -> Chart:
    return charts_models.search_path_chart(SEARCH, "graph:search-path", drawn_for=DRAWN_FOR)


# Forecast's methods as it saves them: seasonal naive's MAE beaten by ETS, kept; STL unscored.
METHODS = pd.DataFrame({"method": ["seasonal naive", "ets", "arima", "stl"],
                        "mae": [12.0, 8.0, 10.0, float("nan")],
                        "mase": [1.1, 0.75, 0.9, float("nan")],
                        "kept": [False, True, False, False]})


def method_scores() -> Chart:
    return charts_models.method_scores_chart(METHODS, "ets", "delivery", "graph:methods",
                                             drawn_for=DRAWN_FOR)


# Three Nodes in order: the first has no gain, the second's interval holds 0.
NODE_GAINS = pd.DataFrame({"dataset": ["clean-bakes-1", "clean-mixes-1", "clean-orders-1"],
                           "score": [7.1, 7.05, 5.15], "gain": [float("nan"), 0.05, 1.9],
                           "gain_low": [float("nan"), -0.1, 1.2],
                           "gain_high": [float("nan"), 0.2, 2.6]})


def node_gains() -> Chart:
    return charts_models.node_gains_chart(NODE_GAINS, "delivery", "graph:node-gains",
                                          score_title="Median miss", score_units="days",
                                          drawn_for=DRAWN_FOR)


# Three models checked on Confirmation, one from each search.
CHECKED = pd.DataFrame({"full_name": ["Tree 1", "Forest 2", "Linear 3"], "size": [2, 9, 5],
                        "share_of_best": [71.0, 100.0, 84.0],
                        "search": ["readable", "black-box", "both"]})


def signal_recovered() -> Chart:
    return charts_models.signal_recovered_chart(CHECKED, "delivery", "graph:signal-recovered",
                                                drawn_for=DRAWN_FOR)


MODEL_GRAPHS: dict[str, Callable[[], Chart]] = {
    "explore: the model curve": model_curve,
    "explore: the learning curve": learning_curve,
    "explore: the cost curve": cost_curve,
    "explore: the search's path": search_path,
    "explore: what each Node adds": node_gains,
    "explore: the signal each model recovered": signal_recovered,
    "forecast: the methods' Validation scores": method_scores,
}


def test_the_methods_scores_draw_each_mae_smallest_first_the_kept_one_marked() -> None:
    # 10's reader, F11: forecast's Confirmation Topic draws what chose the method it checks.
    chart = method_scores()
    bars = marks(drawn(chart), "rect", "bar")
    assert len(bars) == 3  # STL has no MAE: listed, not drawn
    widths = [float(bar.get("width")) for bar in bars]
    assert widths == sorted(widths)
    assert widths[0] / widths[-1] == pytest.approx(8.0 / 12.0, rel=0.02)
    kept = marks(drawn(chart), "rect", "kept")
    assert len(kept) == 1 and "ets (kept)" in kept[0].find("title").text
    assert list(chart.artifact.data["method"]) == ["ets", "arima", "seasonal naive", "stl"]
    assert "days" in chart.x_title


def test_the_methods_scores_draw_each_bar_with_the_one_bar_row_helper(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # Build ticket 17 of report-readability-build: the kept method's shade too.
    bars, by_bar_row = bars_drawn_by_bar_row(monkeypatch, charts_models, method_scores)
    assert len(bars) == 3 and all(bar in by_bar_row for bar in bars)
    assert '<rect class="bar kept"' in by_bar_row
    assert "stl" in by_bar_row


def test_each_nodes_gain_is_drawn_on_its_interval_and_the_first_is_only_listed() -> None:
    chart = node_gains()
    points = marks(drawn(chart), "circle", "point")
    lines = marks(drawn(chart), "line", "interval")
    (zero,) = marks(drawn(chart), "line", "baseline")
    assert len(points) == len(lines) == 2
    for point, line in zip(points, lines, strict=True):
        assert float(line.get("x1")) < float(point.get("cx")) < float(line.get("x2"))
    at_zero = float(zero.get("x1"))
    assert float(lines[0].get("x1")) < at_zero < float(lines[0].get("x2"))
    assert at_zero < float(lines[1].get("x1"))
    assert "1. clean-bakes-1" in chart.artifact.svg and chart.x_title.endswith("in days")


def coordinates(line: ElementTree.Element) -> tuple[list[float], list[float]]:
    points = [tuple(map(float, pair.split(","))) for pair in line.attrib["points"].split()]
    x, y = zip(*points, strict=True)
    return list(x), list(y)


def assert_curve(
    line: ElementTree.Element, x_values: list[float], y_values: list[float],
) -> None:
    x, y = coordinates(line)
    assert_a_straight_line_map(x, x_values)
    assert_a_straight_line_map(y, y_values)
    assert x[0] < x[-1]
    assert (y[-1] - y[0]) * (y_values[-1] - y_values[0]) < 0


def test_model_curve_draws_the_average_in_front_of_fifty_individual_lines() -> None:
    chart = model_curve()
    lines = list(drawn(chart).iter("polyline"))
    assert len(lines) == 51
    assert_curve(lines[-1], MODEL.values, MODEL.average_predictions)
    average_x, average_y = coordinates(lines[-1])
    all_y = average_y.copy()
    all_predictions = MODEL.average_predictions.copy()
    for line, predictions in zip(lines[:-1], MODEL.individual_predictions, strict=True):
        line_x, line_y = coordinates(line)
        assert line_x == pytest.approx(average_x, abs=0.06)
        assert all(individual < average for individual, average in zip(line_y, average_y,
                                                                     strict=True))
        all_y.extend(line_y)
        all_predictions.extend(predictions)
    assert_a_straight_line_map(all_y, all_predictions)
    assert len(chart.series) >= 2
    assert len(chart.legend) >= 2
    assert "km" in chart.x_title and "days" in chart.y_title
    assert "2,000 rows" in chart.source_line and "248,000" in chart.source_line
    assert "sample" in chart.source_line.lower()
    caption = chart.artifact.caption.lower()
    assert all(word in caption for word in ("model", "world", "move together"))


def test_model_curve_rendering_work_stays_fixed_at_twice_the_source_population() -> None:
    # Rendering receives the same bounded record and the source row counts at both sizes.
    # Sampling and prediction on the source rows are the record producer's work.
    smaller = model_curve(population=250_000)
    larger = model_curve(population=500_000)
    assert "498,000" in larger.source_line
    smaller_tree, larger_tree = drawn(smaller), drawn(larger)
    assert len(list(smaller_tree.iter())) == len(list(larger_tree.iter()))
    smaller_lines = [coordinates(line) for line in smaller_tree.iter("polyline")]
    larger_lines = [coordinates(line) for line in larger_tree.iter("polyline")]
    assert len(larger_lines) == 51
    assert smaller_lines == larger_lines


@pytest.mark.scaling
@pytest.mark.slow
def test_model_curve_rendering_time_at_twice_the_source_population() -> None:
    check_time_scales(lambda rows: partial(model_curve, population=rows), ROWS)


def test_learning_curve_draws_each_training_size_with_its_validation_interval() -> None:
    chart = learning_curve()
    tree = drawn(chart)
    line, = tree.iter("polyline")
    assert_curve(line, LEARNING.training_rows, LEARNING.validation_scores)
    intervals = marks(tree, "line", "interval")
    x, y = coordinates(line)
    interval_x = [float(interval.attrib["x1"]) for interval in intervals]
    assert interval_x == pytest.approx(x, abs=0.06)
    y_ends = [end for interval in intervals
              for end in sorted((float(interval.attrib["y1"]), float(interval.attrib["y2"])),
                                reverse=True)]
    bounds = [end for interval in LEARNING.validation_intervals for end in interval]
    assert_a_straight_line_map(y + y_ends, LEARNING.validation_scores + bounds)
    assert "Training" in chart.x_title
    assert "Validation" in chart.y_title


def test_cost_curve_draws_the_interval_band_and_marks_both_thresholds() -> None:
    chart = cost_curve()
    tree = drawn(chart)
    line, = tree.iter("polyline")
    assert_curve(line, COST.thresholds, COST.expected_costs)
    assert any("band" in element.get("class", "").split() for element in tree.iter()
               if element.tag in {"path", "polygon", "rect"})
    x, _ = coordinates(line)
    vertical_lines = [float(mark.attrib["x1"]) for mark in tree.iter("line")
                      if mark.get("x1") == mark.get("x2") and mark.get("y1") != mark.get("y2")]
    for threshold in (COST.chosen_threshold, 0.5):
        threshold_x = x[COST.thresholds.index(threshold)]
        assert any(position == pytest.approx(threshold_x, abs=0.06)
                   for position in vertical_lines)
    assert "threshold" in chart.x_title.lower()
    assert "cost per row" in chart.y_title.lower() and "dollars" in chart.y_title


def test_search_path_draws_the_best_validation_score_at_each_recorded_fit_count() -> None:
    chart = search_path()
    line, = drawn(chart).iter("polyline")
    assert_curve(line, SEARCH.fits_spent, SEARCH.best_validation_scores)
    assert "scores" in chart.x_title.lower()
    assert "Validation" in chart.y_title and "best" in chart.y_title.lower()


def test_validation_curves_label_the_score_and_its_units_in_the_svg() -> None:
    learning = charts_models.learning_curve_chart(
        LEARNING, "graph:learning", drawn_for=DRAWN_FOR, score_title="Median miss",
        score_units="days")
    search = charts_models.search_path_chart(
        SEARCH, "graph:search-path", drawn_for=DRAWN_FOR, score_title="median miss",
        score_units="days")

    for chart, expected in ((learning, "Median miss, in days"),
                            (search, "Best median miss so far, in days")):
        tree = drawn(chart)
        y_axis_title, _ = marks(tree, "text", "axis-title")
        assert y_axis_title.findtext("title", default=y_axis_title.text) == expected
        assert all(expected in point.findtext("title", default="")
                   for point in marks(tree, "circle", "point"))
