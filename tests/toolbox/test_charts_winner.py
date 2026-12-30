"""The winner's three fixed graphs in the Data packet, on synthetic predictions."""

from __future__ import annotations

import re
from dataclasses import replace
from xml.etree import ElementTree

import numpy as np
import pandas as pd
import pytest

from eda_helper import charts_winner, intervals, page
from eda_helper.text import number_text
from eda_helper.report_figures import add_figure, register_drawing
from eda_helper.charts_distributions import DrawnFor
from report_checks import links
from test_chart_contract import contract_problems_of
from test_winner_checks import looked_at, predicted_part


DRAWN_FOR = DrawnFor(run="run-explore-orders-1", datasets=["clean-orders-1"],
                     made_by="confirmation", units={"order_value": "dollars"}, level=0.95)


@pytest.mark.parametrize("target_type", ["numeric", "boolean"])
def test_each_winner_graph_has_axes_a_source_line_and_a_legend_where_needed(
        target_type: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    actual = np.arange(40, dtype=float)
    winner, runner = actual + 1, actual + 2
    if target_type == "boolean":
        actual = actual % 2
        winner, runner = np.where(actual, 0.9, 0.1), np.where(actual, 0.6, 0.4)
    scored = predicted_part(actual, winner, runner)
    checks = looked_at(scored, scored, [("Predictor", "low", np.arange(20)),
                                          ("Period", "January", np.arange(20, 40))],
                       target_type=target_type)

    drawn = charts_winner.charts_of(checks, scored, "order_value", target_type=target_type,
                                  drawn_for=DRAWN_FOR)

    assert [chart.artifact.id for chart in drawn] == [
        "graph:winner-lead-order_value", "graph:winner-stability-order_value",
        "graph:winner-predictions-order_value",
    ]
    for chart in drawn:
        assert contract_problems_of(chart) == []
        assert "run-explore-orders-1" in chart.source_line
        assert "clean-orders-1" in chart.source_line
    assert "Validation" in drawn[1].legend and "Confirmation" in drawn[1].legend
    lead_text = svg_text_of(drawn[0].artifact.svg)
    assert lead_text.count("0") == 2
    assert "Negative differences favor the winner." in " ".join(lead_text)
    stability_text = " ".join(svg_text_of(drawn[1].artifact.svg))
    if target_type == "numeric":
        assert "dollars" in drawn[2].x_title and "dollars" in drawn[2].y_title
        assert "Lower median absolute error ranks first" in stability_text
    else:
        assert "Higher AUC ranks first" in stability_text
        words = " ".join([drawn[2].artifact.title, drawn[2].x_title, drawn[2].y_title,
                          drawn[2].method]).lower()
        assert "chance" in words


def test_each_winner_graph_shows_its_data_and_the_predictions_graph_names_its_models(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # 08's reader, stop 12: "by model" named no model, "The data behind this graph" was
    # empty, and the graph's How we know ended in "..".
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    actual = np.arange(40, dtype=float)
    scored = predicted_part(actual, actual + 1, actual + 2)
    checks = looked_at(scored, scored, [("Predictor", "low", np.arange(20)),
                                          ("Period", "January", np.arange(20, 40))],
                       target_type="numeric")
    drawn = charts_winner.charts_of(checks, scored, "order_value", target_type="numeric",
                                    drawn_for=DRAWN_FOR)

    predictions = drawn[2]
    models = predictions.artifact.data["model"].drop_duplicates().to_list()
    assert models
    for model in models:
        assert model in predictions.artifact.caption, model
    for chart in drawn:
        shown = add_figure(chart, links())
        fold = shown.split("The data behind this graph</summary>", 1)[1].split("</details>")[0]
        assert "<table" in fold, chart.artifact.id
        assert ".." not in re.sub(r"<[^>]+>", "", shown), chart.artifact.id


def test_the_predictions_graph_says_its_dots_are_cell_centres_with_each_cell_s_width(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # The baseline of the example predicts 174.54 on every row, and its dots read 214.5: the
    # centre of a cell 134 wide.
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    actual = np.arange(40, dtype=float)
    winner, runner = actual + 9.5, actual * 0 + 20
    scored = predicted_part(actual, winner, runner)
    checks = looked_at(scored, scored, [("Predictor", "low", np.arange(20)),
                                          ("Period", "January", np.arange(20, 40))],
                       target_type="numeric")
    predictions = charts_winner.charts_of(checks, scored, "order_value", target_type="numeric",
                                          drawn_for=DRAWN_FOR)[2]
    caption = predictions.artifact.caption
    assert "centre" in caption and "cell" in caption, caption
    # Each panel has its own cells: 0 to 48.5 for the winner, 0 to 39 for the runner-up.
    for span in (48.5, 39):
        assert number_text(span / charts_winner.PREDICTION_BINS) in caption, caption

    actual = actual % 2
    scored = predicted_part(actual, np.where(actual, 0.9, 0.1), np.where(actual, 0.6, 0.4))
    checks = looked_at(scored, scored, [("Predictor", "low", np.arange(20)),
                                          ("Period", "January", np.arange(20, 40))],
                       target_type="boolean")
    chances = charts_winner.charts_of(checks, scored, "late", target_type="boolean",
                                      drawn_for=DRAWN_FOR)[2]
    assert "cell" not in chances.artifact.caption, "a yes/no Target's dots are its bins' means"


def svg_text_of(svg: str) -> list[str]:
    """The chart's visible text nodes, separate from tooltips and its Source line."""
    return [mark.text or "" for mark in ElementTree.fromstring(svg).iter("text")]


def test_multiclass_chart_has_named_ticks_and_labeled_packet_rows(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intervals, "RESAMPLES", 20)
    actual = np.tile(np.arange(3), 8)
    chances = 0.1 + 0.7 * np.eye(3)[actual]
    scored = predicted_part(actual, chances, np.roll(chances, 1, axis=1))
    checks = looked_at(scored, scored, [], target_type="categorical")
    classes = ["gold", "silver", "bronze"]
    lead, stability, prediction = charts_winner.charts_of(
        checks, scored, "order_value", target_type="categorical", drawn_for=DRAWN_FOR,
        classes=classes)

    graph_text = svg_text_of(prediction.artifact.svg)
    assert set(classes) <= set(graph_text)
    assert set(prediction.artifact.data["actual_class"]) == set(classes)
    assert set(prediction.artifact.data["predicted_class"]) == set(classes)
    assert "Lower log loss across all classes" in " ".join(svg_text_of(stability.artifact.svg))
    assert contract_problems_of(lead) + contract_problems_of(prediction) == []


def test_packet_registration_checks_the_chart_without_rendering_figure(
        monkeypatch: pytest.MonkeyPatch) -> None:
    def unexpected_figure(*args, **kwargs) -> None:
        pytest.fail("The packet chart needs no embedded HTML figure.")

    monkeypatch.setattr(page, "figure", unexpected_figure)
    monkeypatch.setattr(page, "data_table", unexpected_figure)
    lead = pd.DataFrame(columns=["group", "lead", "low", "high"])
    stability = pd.DataFrame(columns=["model", "part", "share"])
    points = pd.DataFrame(columns=["model", "actual", "predicted", "rows", "distinct"])
    drawn = charts_winner.charts_from_tables(lead, stability, points, "order_value",
                                            target_type="numeric", rows=0, drawn_for=DRAWN_FOR)
    packet = links()
    chart = drawn[0]
    register_drawing(chart, packet.drawn)
    assert packet.drawn[chart.artifact.id] is chart
    with pytest.raises(ValueError, match="Source line"):
        register_drawing(replace(chart, source_line=""), packet.drawn)
    other = replace(chart.artifact, svg=f"{chart.artifact.svg}<!-- changed -->")
    with pytest.raises(ValueError, match="two different graphs"):
        register_drawing(replace(chart, artifact=other), packet.drawn)
