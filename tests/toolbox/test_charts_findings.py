"""The graphs of findings, `eda_helper/charts_findings.py`: each kind drawn as SVG in Python,
as the graphs of distributions are. Dots with intervals (Segment gaps, each model's error
spread, effects under each graph side by side, effect sizes) put each dot and each interval's
ends where the data puts them, and draw no bar; calibration curves, control charts with their
limits and rule-1 points, the Periods' timeline strip and the week-by-week distance heatmap;
the Causal graph keeps its Nodes left to right in time order. Every kind escapes its text,
writes no `style=`, takes its colours only from the page module's tokens, and says nothing
the banned list holds. Every test makes its own synthetic data."""

from __future__ import annotations

import dataclasses
import math
import re
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable
from functools import partial
from itertools import combinations, product

import numpy as np
import pandas as pd
import pytest

import offline_policy
import scaling
from eda_helper import artifacts, page, period_search, segments, suite_control_charts
from eda_helper import charts_findings as charts
from eda_helper.charts_distributions import DrawnFor
from eda_helper.effect_sizes import Effect, mean_difference, odds_ratio
from eda_helper.graph import AttachedDataset, CausalGraph, Node
from eda_helper.records import UndirectedEdge
from eda_helper.wording import banned_phrases_in

# Text from the person's data that would break a page if written as it is (test_page.py's).
HOSTILE = '</script><script>alert("x")</script><b onmouseover="y">&amp; \'q\' <!--'
SVG_PARTS = ("rect", "circle", "path", "line", "text", "title", "desc", "g", "svg", "polyline")
# What each graph here is drawn for, which its Source line names.
DRAWN_FOR = DrawnFor(run="run-explore-orders-2", datasets=["clean-orders-3"], made_by="effects",
                     units={}, level=0.95)


# --- Reading what was drawn ---------------------------------------------------------------


def drawn(chart: charts.Chart) -> ElementTree.Element:
    """The chart's SVG, parsed: it must be well-formed XML to parse at all."""
    return ElementTree.fromstring(chart.artifact.svg)


def marks(tree: ElementTree.Element, tag: str, mark_class: str) -> list[ElementTree.Element]:
    """Every `tag` element of `tree` whose class names `mark_class`."""
    return [element for element in tree.iter(tag)
            if mark_class in element.get("class", "").split()]


def number(element: ElementTree.Element, name: str) -> float:
    return float(element.get(name))


def tooltip(element: ElementTree.Element) -> str:
    title = element.find("title")
    assert title is not None, "a mark without a native tooltip"
    return title.text


def lie_factors(lengths: list[float], values: list[float]) -> list[float]:
    """Tufte's lie factor of each mark against the others: its drawn length over its value,
    against the marks' middle one. 1 is honest."""
    ratios = [length / value for length, value in zip(lengths, values, strict=True) if value]
    middle = float(np.median(ratios))
    return [ratio / middle for ratio in ratios]


def assert_a_straight_line_map(drawn_at: list[float], values: list[float]) -> None:
    """Drawn positions are a straight-line map of their values: a fit leaves nothing over."""
    slope, intercept = np.polyfit(values, drawn_at, 1)
    assert slope != 0
    leftover = np.abs(np.array(drawn_at) - (slope * np.array(values) + intercept))
    assert leftover.max() < 0.06


def visible_words(chart: charts.Chart) -> list[str]:
    """Every text a person reads of the chart: its title, caption and method, and each
    <title> and <text> of its SVG."""
    tree = drawn(chart)
    words = [chart.artifact.title, chart.artifact.caption, chart.method]
    words += ["".join(element.itertext()) for element in tree.iter("title")]
    words += ["".join(element.itertext()) for element in tree.iter("text")]
    return words


def check_the_page_rules(chart: charts.Chart, *, is_effects: bool = False) -> None:
    """The chart, in a figure on a page built by the page module with the module's CSS, keeps
    every page rule: no colour outside the tokens, no style=, nothing loaded from outside, an
    accessible name that resolves to its caption, and no banned word in what it shows."""
    figure = page.figure(chart.artifact, chart.method, ["graph/x.svg", "graph/x.csv"],
                         chart.data_table, chart.source_line)
    written = page.page("Graphs", figure, charts.CSS, [])
    assert page.problems_in_page(written) == []
    assert offline_policy.external_references(written) == []
    assert "style=" not in chart.artifact.svg
    for piece in chart.css:
        assert piece in charts.CSS
    tree = drawn(chart)
    assert tree.get("role") == "img"
    assert tree.get("aria-labelledby") == page.caption_id_of(chart.artifact.id)
    assert tree[0].tag == "title" and tree[0].text == chart.artifact.title
    assert tree[1].tag == "desc" and tree[1].text == chart.source_line
    assert chart.data_table.startswith("<table")
    for element in tree.iter():
        assert element.tag in SVG_PARTS, element.tag
        for colour_attribute in ("fill", "stroke", "color", "style"):
            assert element.get(colour_attribute) is None
    standalone = artifacts.standalone_svg_of(chart.artifact.svg, chart.css)
    assert page.problems_in_css("".join(chart.css)) == []
    without_namespace = re.sub(r' xmlns="[^"]*"', "", standalone, count=1)
    assert offline_policy.external_references(without_namespace) == []
    assert isinstance(chart.artifact.data, pd.DataFrame)
    assert chart.artifact.kind == "graph"
    for words in visible_words(chart):
        assert banned_phrases_in(words, is_effects=is_effects, inside_conditional=False) == []


def check_escaped(chart: charts.Chart) -> None:
    """The hostile text the chart was given appears only escaped, in its SVG and its data
    table."""
    for text in (chart.artifact.svg, chart.data_table):
        assert HOSTILE not in text
        assert "<script" not in text and "<b " not in text and "<!--" not in text
    assert page.escaped_text(HOSTILE[:20]) in chart.artifact.svg
    figure = page.figure(chart.artifact, chart.method, ["graph/x.svg"], chart.data_table,
                         chart.source_line)
    assert HOSTILE not in figure and "<script" not in figure


def dot_rows(chart: charts.Chart) -> list[ElementTree.Element]:
    """Each row of a dots graph, as drawn: a <g class="dot-row"> holding its dot, its
    interval and its tooltip."""
    return marks(drawn(chart), "g", "dot-row")


def check_dots_where_the_data_puts_them(rows: list[ElementTree.Element],
                                        estimates: list[float], lows: list[float],
                                        highs: list[float]) -> None:
    """Each dot and each interval's two ends sit on one straight-line map of their values,
    and each interval's drawn length keeps its share of the data's (lie factor 0.95-1.05)."""
    dots = [row.find("circle") for row in rows]
    intervals = [row.find("line") for row in rows]
    positions = [number(dot, "cx") for dot in dots]
    positions += [number(line, "x1") for line in intervals]
    positions += [number(line, "x2") for line in intervals]
    assert_a_straight_line_map(positions, [*estimates, *lows, *highs])
    lengths = [number(line, "x2") - number(line, "x1") for line in intervals]
    widths = [high - low for low, high in zip(lows, highs, strict=True)]
    assert all(0.95 <= factor <= 1.05 for factor in lie_factors(lengths, widths))


def check_no_bars(chart: charts.Chart) -> None:
    """A dots graph draws no bar: no rectangle at all."""
    assert list(drawn(chart).iter("rect")) == []


# --- Segment gaps as dots with intervals ----------------------------------------------------


def segment_table(seed: int = 1, level: float = 0.95) -> pd.DataFrame:
    """`segments.segment_table_of`'s table for five sites of 120 Validation rows from 8 Units
    each, where harbour's misses are four times wider, and a tiny site under the floors, its
    intervals at the confidence level `level`."""
    generator = np.random.default_rng(seed)
    sites = np.repeat(["north", "south", "east", "west", "harbour", "tiny"],
                      [120, 120, 120, 120, 120, 30])
    units = np.concatenate([np.repeat(np.arange(8) + 8 * site, 15) for site in range(5)]
                           + [np.repeat([40, 41], 15)])
    actual = generator.lognormal(3.0, 0.3, size=sites.size)
    spread = np.where(sites == "harbour", 8.0, 2.0)
    predicted = actual + generator.normal(0.0, spread)
    found = segments.naive_segments_of(pd.DataFrame({"site": sites}), ["site"], None)
    return segments.segment_table_of(found, actual, predicted, units, None, yes_no=False,
                                     seed=seed, level=level)


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    return segment_table()


def test_segment_gaps_draw_each_segment_s_dot_and_interval_where_the_data_puts_them(
        table: pd.DataFrame) -> None:
    chart = charts.segment_gaps_chart(table, ["p90_error", "median_error"], "minutes",
                                      "graph:segment-gaps", drawn_for=DRAWN_FOR)
    rows = dot_rows(chart)
    shown = table.iloc[1:]
    # One row per Segment and measure, the measures side by side, in the table's order.
    assert len(rows) == 2 * len(shown)
    for position, measure in enumerate(["p90_error", "median_error"]):
        panel = rows[position * len(shown):(position + 1) * len(shown)]
        for row, name in zip(panel, shown["segment"], strict=True):
            assert tooltip(row).startswith(f"{name}: ")
        check_dots_where_the_data_puts_them(panel, shown[measure].tolist(),
                                            shown[f"{measure}_low"].tolist(),
                                            shown[f"{measure}_high"].tolist())
    check_no_bars(chart)


def test_segment_reference_preview_keeps_the_plot_and_packet(table: pd.DataFrame) -> None:
    full = charts.segment_gaps_chart(
        table, ["p90_error"], "minutes", "graph:gaps", drawn_for=DRAWN_FOR)
    preview = charts.segment_gaps_chart(
        table, ["p90_error"], "minutes", "graph:gaps", drawn_for=DRAWN_FOR,
        reference_preview=True)
    assert preview.artifact.svg == full.artifact.svg
    pd.testing.assert_frame_equal(preview.artifact.data, full.artifact.data)
    assert preview.data_table.count("<tr") == 2
    assert "overall" in preview.data_table
    # The file is named, since a caption links a graph's data and a table of the same name.
    assert "packet/graph/gaps.csv" in preview.data_table
    assert preview.inline_svg is not None
    assert preview.inline_svg.count('<g class="dot-row">') == len(table) - 1
    assert len(preview.inline_svg) < len(full.artifact.svg)


def test_the_overall_row_is_each_panel_s_reference_line(table: pd.DataFrame) -> None:
    chart = charts.segment_gaps_chart(table, ["p90_error"], "minutes", "graph:gaps",
                                      drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    rows = dot_rows(chart)
    shown = table.iloc[1:]
    reference = marks(tree, "line", "reference")
    assert len(reference) == 1
    values = [*shown["p90_error"], table["p90_error"].iloc[0]]
    positions = [number(row.find("circle"), "cx") for row in rows] + \
        [number(reference[0], "x1")]
    assert_a_straight_line_map(positions, values)
    assert number(reference[0], "x1") == number(reference[0], "x2")
    assert "overall" in chart.artifact.caption


def test_the_gaps_keep_the_table_s_order_sorted_by_the_90th_percentile_gap(
        table: pd.DataFrame) -> None:
    chart = charts.segment_gaps_chart(table, ["p90_error"], "minutes", "graph:gaps",
                                      drawn_for=DRAWN_FOR)
    names = [tooltip(row).split(":")[0] for row in dot_rows(chart)]
    assert names == table["segment"].iloc[1:].tolist()
    assert names[0] == "site = harbour"
    assert "90th-percentile" in chart.method


def test_a_segment_not_ranked_is_drawn_hollow_and_says_why(table: pd.DataFrame) -> None:
    chart = charts.segment_gaps_chart(table, ["p90_error"], "minutes", "graph:gaps",
                                      drawn_for=DRAWN_FOR)
    for row, (_, segment) in zip(dot_rows(chart), table.iloc[1:].iterrows(), strict=True):
        hollow = "hollow" in row.find("circle").get("class").split()
        assert hollow == (not segment["ranked"])
        if not segment["ranked"]:
            assert "Not ranked" in tooltip(row)
    assert "hollow" in chart.artifact.caption


def test_the_segment_gaps_caption_says_segment_never_cluster(table: pd.DataFrame) -> None:
    # The glossary keeps "cluster" for its statistical sense (0.2 ticket 19, Q28).
    caption = charts.segment_gaps_chart(table, ["p90_error"], "minutes",
                                        "graph:gaps", drawn_for=DRAWN_FOR).artifact.caption
    assert "cluster" not in caption.lower()
    assert "a Segment found by grouping rows with similar Predictor values" in caption


def test_the_segment_gaps_data_is_the_table_s_rows_and_measures(table: pd.DataFrame) -> None:
    chart = charts.segment_gaps_chart(table, ["p90_error"], "minutes", "graph:gaps",
                                      drawn_for=DRAWN_FOR)
    data = chart.artifact.data
    assert data["segment"].tolist() == table["segment"].tolist()
    assert data["p90_error"].tolist() == pytest.approx(table["p90_error"].tolist())
    assert chart.artifact.n == int(table["rows"].iloc[0])


def test_a_segment_with_one_unit_draws_its_dot_with_no_interval() -> None:
    table = pd.DataFrame({"segment": ["overall", "one Unit"], "kind": ["overall", "naive"],
                          "rows": [200, 12], "units": [20, 1], "ranked": [False, False],
                          "note": ["", "Not ranked: 12 Validation rows from 1 Unit."],
                          "p90_error": [5.0, 7.0], "p90_error_low": [4.0, math.nan],
                          "p90_error_high": [6.0, math.nan]})
    chart = charts.segment_gaps_chart(table, ["p90_error"], "minutes", "graph:one-unit",
                                      drawn_for=DRAWN_FOR)
    row = dot_rows(chart)[0]
    assert row.find("circle") is not None
    assert row.find("line") is None
    assert "no interval" in tooltip(row)


def test_a_measure_the_table_lacks_is_a_value_error(table: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="mean_error"):
        charts.segment_gaps_chart(table, ["mean_error"], "minutes", "graph:gaps",
                                  drawn_for=DRAWN_FOR)


def test_segment_gaps_name_the_part_they_were_scored_on(table: pd.DataFrame) -> None:
    chart = charts.segment_gaps_chart(table, ["p90_error"], "minutes", "graph:gaps",
                                      part="Confirmation", drawn_for=DRAWN_FOR)
    assert "over every Confirmation row" in chart.artifact.caption
    assert "Confirmation rows from" in tooltip(dot_rows(chart)[0])
    # The Segment table's own notes are `segments`' words, so only the chart's are read.
    for text in (chart.artifact.title, chart.artifact.caption, chart.method):
        assert "Validation" not in text


def test_segment_gaps_keep_the_page_rules_and_escape_their_names(table: pd.DataFrame) -> None:
    hostile = table.copy()
    hostile.loc[1, "segment"] = HOSTILE
    chart = charts.segment_gaps_chart(hostile, ["p90_error", "bias"], HOSTILE, "graph:hostile",
                                      drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- Each model's error spread --------------------------------------------------------------


def model_tables(seed: int = 2, level: float = 0.95) -> dict[str, pd.DataFrame]:
    """Three models' overall rows (`segments.segment_table_of` with no Segment) on 400
    Validation rows from 40 Units: a baseline that predicts the median, and two models that
    miss by less, their intervals at the confidence level `level`."""
    generator = np.random.default_rng(seed)
    actual = generator.lognormal(3.0, 0.4, size=400)
    units = np.repeat(np.arange(40), 10)
    predictions = {"baseline": np.full(400, float(np.median(actual))),
                   "OLS, full": actual + generator.normal(0.0, 4.0, size=400),
                   "gradient boosting": actual + generator.normal(0.0, 2.0, size=400)}
    return {name: segments.segment_table_of([], actual, predicted, units, None, yes_no=False,
                                            seed=seed, level=level)
            for name, predicted in predictions.items()}


@pytest.fixture(scope="module")
def tables() -> dict[str, pd.DataFrame]:
    return model_tables()


def test_each_model_s_median_and_90th_percentile_miss_are_dots_with_intervals(
        tables: dict[str, pd.DataFrame]) -> None:
    chart = charts.model_errors_chart(tables, "baseline", "minutes", "graph:model-errors",
                                      drawn_for=DRAWN_FOR)
    rows = dot_rows(chart)
    assert len(rows) == 2 * len(tables)
    for position, measure in enumerate(["median_error", "p90_error"]):
        panel = rows[position * 3:(position + 1) * 3]
        overall = [table.iloc[0] for table in tables.values()]
        assert [tooltip(row).split(":")[0] for row in panel] == list(tables)
        check_dots_where_the_data_puts_them(
            panel, [row[measure] for row in overall],
            [row[f"{measure}_low"] for row in overall],
            [row[f"{measure}_high"] for row in overall])
    check_no_bars(chart)
    # Never one averaged score: both the median and the 90th percentile, side by side.
    assert "median miss and 90th-percentile miss" in chart.artifact.caption


def test_the_baseline_is_each_panel_s_reference_line(tables: dict[str, pd.DataFrame]) -> None:
    chart = charts.model_errors_chart(tables, "baseline", "minutes", "graph:model-errors",
                                      drawn_for=DRAWN_FOR)
    reference = marks(drawn(chart), "line", "reference")
    assert len(reference) == 2
    baseline_dot = dot_rows(chart)[0].find("circle")
    assert number(reference[0], "x1") == pytest.approx(number(baseline_dot, "cx"), abs=0.01)
    assert "baseline" in chart.artifact.caption
    assert chart.artifact.data["model"].tolist() == list(tables)


def test_a_baseline_not_among_the_models_is_a_value_error(
        tables: dict[str, pd.DataFrame]) -> None:
    with pytest.raises(ValueError, match="median model"):
        charts.model_errors_chart(tables, "median model", "minutes", "graph:model-errors",
                                  drawn_for=DRAWN_FOR)


def test_a_yes_no_target_s_models_show_auc_and_calibration() -> None:
    generator = np.random.default_rng(3)
    chance = generator.uniform(0.05, 0.95, size=300)
    actual = (generator.uniform(size=300) < chance).astype(float)
    units = np.repeat(np.arange(30), 10)
    tables = {name: segments.segment_table_of([], actual, predicted, units, None,
                                              yes_no=True, seed=3, level=0.95)
              for name, predicted in (("baseline", np.full(300, actual.mean())),
                                      ("Logit", chance))}
    chart = charts.model_errors_chart(tables, "baseline", "late", "graph:yes-no-models",
                                      yes_no=True, drawn_for=DRAWN_FOR)
    headings = [element.text for element in marks(drawn(chart), "text", "heading")]
    assert headings == ["AUC", "Calibration"]


def test_model_errors_name_the_part_they_were_scored_on(
        tables: dict[str, pd.DataFrame]) -> None:
    chart = charts.model_errors_chart(tables, "baseline", "minutes", "graph:model-errors",
                                      part="Confirmation", drawn_for=DRAWN_FOR)
    assert chart.artifact.title.endswith("on the Confirmation part")
    assert "on the Confirmation part" in chart.artifact.caption
    assert chart.method.startswith("Scored on the Confirmation part")
    assert "Confirmation rows from" in tooltip(dot_rows(chart)[0])
    for text in (chart.artifact.title, chart.artifact.caption, chart.method,
                 chart.artifact.svg):
        assert "Validation" not in text


def test_model_errors_keep_the_page_rules_and_escape_their_names(
        tables: dict[str, pd.DataFrame]) -> None:
    hostile = {HOSTILE: tables["baseline"], "other": tables["OLS, full"]}
    chart = charts.model_errors_chart(hostile, HOSTILE, HOSTILE, "graph:hostile-models",
                                      drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- Each Node's effect under each Causal graph, in business units ---------------------------


def effects_table() -> pd.DataFrame:
    """Each Node's exposure under two Causal graphs, as an effects run reports it: its effect
    on the Target in the Target's units, from the exposure's 25th to its 75th percentile."""
    return pd.DataFrame({
        "graph": ["causal-graph-1"] * 3 + ["causal-graph-2"] * 3,
        "node": ["Staffing", "Weather", "Orders"] * 2,
        "exposure": ["staff", "rain_mm", "orders"] * 2,
        "contrast": ["from 8 to 14 staff", "from 0 to 6 mm", "from 120 to 300 orders"] * 2,
        "estimate": [-4.2, 1.5, 6.0, -3.1, 1.4, math.nan],
        "low": [-6.0, -0.5, 4.0, -5.5, -0.2, math.nan],
        "high": [-2.4, 3.5, 8.0, -0.7, 3.0, math.nan],
        "n": [5_000, 4_900, 4_800, 5_000, 4_900, 0],
        "rows_left_out": [200, 300, 400, 200, 300, 5_200],
        "note": ["", "", "", "", "", "Orders can't be estimated: its adjustment set needs "
                 "Market, which can't be measured."]})


def test_effects_sit_side_by_side_per_graph_on_one_axis_in_business_units() -> None:
    effects = effects_table()
    chart = charts.effects_chart(effects, "minutes", "minutes", "graph:effects",
                                 drawn_for=DRAWN_FOR)
    rows = dot_rows(chart)
    # Three exposures under each of two graphs, one column per graph.
    assert len(rows) == 6
    headings = [element.text for element in marks(drawn(chart), "text", "heading")]
    assert headings == ["causal-graph-1", "causal-graph-2"]
    reference = marks(drawn(chart), "line", "reference")
    assert len(reference) == 2
    slopes = []
    for panel, graph, line in zip((rows[:3], rows[3:5]), ("causal-graph-1", "causal-graph-2"),
                                  reference, strict=True):
        shown = effects[effects["graph"] == graph].dropna(subset=["estimate"])
        check_dots_where_the_data_puts_them(panel, shown["estimate"].tolist(),
                                            shown["low"].tolist(), shown["high"].tolist())
        values = shown["estimate"].tolist()
        slope, intercept = np.polyfit(values, [number(row.find("circle"), "cx")
                                               for row in panel], 1)
        slopes.append(slope)
        # The dashed line marks 0 on the panel's own map.
        assert number(line, "x1") == pytest.approx(intercept, abs=0.06)
    # One axis for both graphs: the same scale, so a Node's effect compares across them.
    assert slopes[0] == pytest.approx(slopes[1], rel=1e-4)
    check_no_bars(chart)


def test_the_effects_source_line_counts_the_rows_its_widest_model_left_out() -> None:
    # The Source line is drawn from the model that used the most rows, 5,000, which left
    # 200 of the table's rows out, missing a value it needs.
    chart = charts.effects_chart(effects_table(), "minutes", "minutes", "graph:effects",
                                 drawn_for=DRAWN_FOR)
    assert ("drawn from 5,000 rows; 200 left out (by the model that used the most rows: "
            "missing minutes or another of its columns)") in chart.source_line
    assert "none left out" not in chart.source_line


def test_effects_chart_formats_p_values_in_its_table_and_keeps_packet_numbers() -> None:
    effects = effects_table().assign(p_value=0.0008, adjusted_p_value=0.35)
    chart = charts.effects_chart(effects, "minutes", "minutes", "graph:effects",
                                 drawn_for=DRAWN_FOR)
    assert '<td class="num">&lt; 0.001</td><td class="num">0.350</td>' in chart.data_table
    pd.testing.assert_frame_equal(chart.artifact.data, effects)


def test_an_effect_that_can_t_be_estimated_says_why_in_its_row() -> None:
    chart = charts.effects_chart(effects_table(), "minutes", "minutes", "graph:effects",
                                 drawn_for=DRAWN_FOR)
    last = dot_rows(chart)[-1]
    assert last.find("circle") is None
    assert "Market, which can't be measured" in tooltip(last)
    assert "from 120 to 300 orders" in tooltip(dot_rows(chart)[2])


def test_the_effects_caption_sits_inside_the_drawn_graph_s_conditional() -> None:
    chart = charts.effects_chart(effects_table(), "minutes", "minutes", "graph:effects",
                                 drawn_for=DRAWN_FOR)
    assert chart.artifact.caption.startswith("If the drawn graph is right and complete, ")
    assert "minutes" in chart.artifact.caption
    assert chart.artifact.data["graph"].tolist() == effects_table()["graph"].tolist()


def test_effects_keep_the_page_rules_and_escape_their_names() -> None:
    effects = effects_table()
    effects.loc[0, "node"] = HOSTILE
    effects.loc[3, "node"] = HOSTILE
    chart = charts.effects_chart(effects, HOSTILE, "minutes", "graph:hostile-effects",
                                 drawn_for=DRAWN_FOR)
    check_the_page_rules(chart, is_effects=True)
    check_escaped(chart)


# --- Effect sizes ---------------------------------------------------------------------------


def predictor_effects(level: float = 0.95) -> tuple[list[str], list[Effect]]:
    """Each Predictor's effect size on a Target: three differences in means, in the Target's
    units, and an odds ratio, which has no units, their intervals at the confidence level
    `level`."""
    generator = np.random.default_rng(4)
    base = generator.normal(30.0, 5.0, size=200)
    names, effects = [], []
    for name, shift in (("weekend", 1.0), ("rain", 6.0), ("new_driver", -3.0)):
        names.append(name)
        effects.append(mean_difference(base + shift + generator.normal(0, 5, 200),
                                       base, seed=4, level=level))
    names.append("promotion")
    effects.append(odds_ratio(generator.uniform(size=300) < 0.4,
                              generator.uniform(size=300) < 0.2, level=level))
    return names, effects


def test_effect_sizes_are_grouped_by_measure_largest_first_with_their_intervals() -> None:
    names, effects = predictor_effects()
    chart = charts.effect_sizes_chart(names, effects, "minutes", "graph:effect-sizes",
                                      drawn_for=DRAWN_FOR)
    rows = dot_rows(chart)
    assert len(rows) == 4
    # Business units first, largest first; then the odds ratio, on its own axis.
    order = [tooltip(row).split(":")[0] for row in rows]
    assert order == ["rain", "new_driver", "weekend", "promotion"]
    differences = [effects[names.index(name)] for name in order[:3]]
    check_dots_where_the_data_puts_them(rows[:3], [effect.estimate for effect in differences],
                                        [effect.interval[0] for effect in differences],
                                        [effect.interval[1] for effect in differences])
    headings = [element.text for element in marks(drawn(chart), "text", "heading")]
    assert headings == ["Difference in means", "Odds ratio"]
    # Each measure's reference line: 0 for a difference, 1 for an odds ratio.
    reference = marks(drawn(chart), "line", "reference")
    assert len(reference) == 2
    assert "odds ratio" in tooltip(rows[3])
    check_no_bars(chart)
    assert chart.artifact.data["predictor"].tolist() == order


def test_effect_sizes_in_the_target_s_units_say_so_in_the_caption() -> None:
    names, effects = predictor_effects()
    chart = charts.effect_sizes_chart(names, effects, "minutes", "graph:effect-sizes",
                                      drawn_for=DRAWN_FOR)
    assert "Measures in the Target's own units (minutes) come first" in chart.artifact.caption


def test_effect_sizes_with_none_in_units_claim_no_units_for_the_target() -> None:
    # An ordered category Target has no units: every measure is free of them.
    names, effects = predictor_effects()
    chart = charts.effect_sizes_chart(names[3:], effects[3:], "priority's units",
                                      "graph:effect-sizes", drawn_for=DRAWN_FOR)
    assert "own units" not in chart.artifact.caption
    assert "priority's units" not in chart.artifact.caption
    assert "Every measure here is free of units" in chart.artifact.caption


def test_effect_sizes_keep_the_page_rules_and_escape_their_names() -> None:
    names, effects = predictor_effects()
    names[0] = HOSTILE
    chart = charts.effect_sizes_chart(names, effects, HOSTILE, "graph:hostile-sizes",
                                      drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- Each Predictor's stability -------------------------------------------------------------


def psi_table() -> pd.DataFrame:
    """A PSI table as `drift.psi_between_parts` makes it: two later parts, three Predictors,
    one with no PSI, read as large."""
    rows = [("validation", "wait", 0.02, "stable", None),
            ("validation", "site", 0.31, "large", None),
            ("validation", "staff", math.nan, "large", "a level seen in one part only"),
            ("confirmation", "wait", 0.12, "moderate", None),
            ("confirmation", "site", 0.05, "stable", None),
            ("confirmation", "staff", 0.04, "stable", None)]
    return pd.DataFrame([{"reference": "training", "comparison": comparison,
                          "predictor": predictor, "psi": psi, "reading": reading,
                          "reason": reason}
                         for comparison, predictor, psi, reading, reason in rows])


def test_stability_draws_each_part_s_psi_largest_first_with_no_interval() -> None:
    chart = charts.stability_index_chart(psi_table(), 900, "graph:stability-index",
                                         drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    rows = [tooltip(row) for row in marks(tree, "g", "dot-row")]
    assert [row.split(":")[0] for row in rows[:3]] == ["staff", "site", "wait"]
    assert not marks(tree, "line", "interval")
    assert any("no estimate; read as large; a level seen in one part only" in row
               for row in rows)
    assert any("a PSI has no interval" in row for row in rows)
    assert len(marks(tree, "line", "reference")) == 2


def test_stability_draws_at_most_its_predictors_and_says_so() -> None:
    many = pd.DataFrame({"reference": "training", "comparison": "validation",
                         "predictor": [f"p{index}" for index in range(40)],
                         "psi": np.linspace(0, 0.4, 40), "reading": "stable", "reason": None})
    chart = charts.stability_index_chart(many, 900, "graph:stability-index",
                                         drawn_for=DRAWN_FOR)
    assert chart.artifact.data["predictor"].nunique() == charts.MOST_PREDICTORS_DRAWN
    assert "p39" in set(chart.artifact.data["predictor"])
    assert "the table's file holds every one" in chart.artifact.caption


# --- Calibration curves ---------------------------------------------------------------------


def yes_no_rows(rows: int = 3_000, seed: int = 5) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """A yes/no Target drawn from each row's true chance, and two models' chances: one the
    true chance, and one whose chances run too high."""
    generator = np.random.default_rng(seed)
    chance = generator.uniform(0.02, 0.98, size=rows)
    actual = (generator.uniform(size=rows) < chance).astype(float)
    return actual, {"Logit": chance, "too sure": np.sqrt(chance)}


def calibration_points(chart: charts.Chart) -> list[ElementTree.Element]:
    return marks(drawn(chart), "g", "calibration-bin")


def test_a_calibration_curve_cuts_each_model_s_rows_into_ten_bins_of_equal_rows() -> None:
    actual, chances = yes_no_rows()
    chart = charts.calibration_chart(actual, chances, "late", "graph:calibration",
                                     drawn_for=DRAWN_FOR)
    data = chart.artifact.data
    assert data["model"].tolist() == ["Logit"] * 10 + ["too sure"] * 10
    for model, chance in chances.items():
        rows = data[data["model"] == model]
        assert rows["rows"].tolist() == [300] * 10
        first = rows.iloc[0]
        inside = chance <= first["chance to"]
        assert first["mean chance"] == pytest.approx(chance[inside].mean())
        assert first["share of yes"] == pytest.approx(actual[inside].mean())
    assert chart.artifact.n == 3_000


def test_each_bin_s_interval_is_its_wilson_interval() -> None:
    from statsmodels.stats.proportion import proportion_confint
    actual, chances = yes_no_rows(rows=500, seed=6)
    chart = charts.calibration_chart(actual, chances, "late", "graph:calibration",
                                     drawn_for=DRAWN_FOR)
    for row in chart.artifact.data.itertuples(index=False):
        yes = round(row[5] * row[3])
        low, high = proportion_confint(yes, row[3], alpha=0.05, method="wilson")
        assert (row[6], row[7]) == pytest.approx((low, high))


def test_calibration_points_sit_where_their_chance_and_share_put_them() -> None:
    actual, chances = yes_no_rows()
    chart = charts.calibration_chart(actual, chances, "late", "graph:calibration",
                                     drawn_for=DRAWN_FOR)
    points = calibration_points(chart)
    data = chart.artifact.data
    assert len(points) == len(data)
    for model in chances:
        mine = [point for point, name in zip(points, data["model"], strict=True)
                if name == model]
        rows = data[data["model"] == model]
        assert_a_straight_line_map([number(point.find("circle"), "cx") for point in mine],
                                   rows["mean chance"].tolist())
        ys = [number(point.find("circle"), "cy") for point in mine]
        ys += [number(point.find("line"), "y1") for point in mine]
        ys += [number(point.find("line"), "y2") for point in mine]
        assert_a_straight_line_map(ys, [*rows["share of yes"], *rows["low"], *rows["high"]])
        assert "share of yes" in tooltip(mine[0])
    # The diagonal, where chance and share match, on both axes' one scale.
    diagonals = marks(drawn(chart), "line", "identity")
    assert len(diagonals) == 2
    for line in diagonals:
        assert number(line, "x2") - number(line, "x1") == pytest.approx(
            number(line, "y1") - number(line, "y2"))


def test_a_calibration_curve_refuses_chances_outside_0_to_1() -> None:
    actual, chances = yes_no_rows(rows=100)
    with pytest.raises(ValueError, match="between 0 and 1"):
        charts.calibration_chart(actual, {"bad": chances["Logit"] * 2}, "late", "graph:x",
                                 drawn_for=DRAWN_FOR)
    with pytest.raises(ValueError, match="0 or 1"):
        charts.calibration_chart(actual * 2, chances, "late", "graph:x", drawn_for=DRAWN_FOR)


def test_calibration_keeps_the_page_rules_and_escapes_its_names() -> None:
    actual, chances = yes_no_rows(rows=400)
    chart = charts.calibration_chart(actual, {HOSTILE: chances["Logit"]}, HOSTILE,
                                     "graph:hostile-calibration", drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


BEFORE_REPAIR = [0.24, 0.52, 0.79, 0.98]
AFTER_REPAIR = [0.04, 0.21, 0.61, 0.95]
OBSERVED_SHARES = [0.0, 0.2, 0.6, 1.0]


def calibration_summary(chances: list[float], population: int) -> pd.DataFrame:
    return pd.DataFrame({"rows": [population // 4] * 4, "predicted_share": chances,
                         "actual_share": OBSERVED_SHARES, "chance_low": chances,
                         "chance_high": chances})


def repaired_calibration(*, population: int = 40, drawn_for: DrawnFor = DRAWN_FOR
                         ) -> charts.Chart:
    before = calibration_summary(BEFORE_REPAIR, population)
    after = calibration_summary(AFTER_REPAIR, population)
    return charts.calibration_curve_chart(before, "Logit", "graph:calibration-repair",
                                          drawn_for=drawn_for, after_repair=after)


def test_calibration_repair_puts_both_series_on_the_same_probability_axes() -> None:
    chart = repaired_calibration()
    tree = drawn(chart)
    diagonal, = marks(tree, "line", "identity")
    origin_x, origin_y = number(diagonal, "x1"), number(diagonal, "y1")
    width = number(diagonal, "x2") - origin_x
    height = number(diagonal, "y2") - origin_y
    assert width > 0 and height < 0
    curves = marks(tree, "polyline", "curve")
    assert len(curves) == 2
    curves.sort(key=lambda curve: float(curve.get("points").split(",")[0]))
    for curve, chances in zip(curves, (AFTER_REPAIR, BEFORE_REPAIR), strict=True):
        expected = [(origin_x + width * x, origin_y + height * y)
                    for x, y in zip(chances, OBSERVED_SHARES, strict=True)]
        coordinates = [tuple(map(float, point.split(",")))
                       for point in curve.get("points").split()]
        assert np.asarray(coordinates) == pytest.approx(np.asarray(expected), abs=0.1)
    legend, = marks(tree, "g", "legend")
    labels = " ".join(legend.itertext()).lower()
    assert "before" in labels and "after" in labels
    assert len(chart.series) == len(chart.legend) == 2
    assert len(calibration_points(chart)) == 8
    assert chart.artifact.n == 40
    assert "validation" in chart.artifact.caption.lower()


def test_calibration_without_repair_keeps_its_single_curve() -> None:
    summary = calibration_summary(BEFORE_REPAIR, 40)
    chart = charts.calibration_curve_chart(summary, "Logit", "graph:calibration",
                                          drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    assert len(marks(tree, "polyline", "curve")) == 1
    assert len(calibration_points(chart)) == 4
    assert not marks(tree, "g", "legend")
    assert chart.series == ["Logit"]
    assert chart.artifact.n == 40


def test_calibration_repair_requires_matching_validation_row_totals() -> None:
    before = calibration_summary(BEFORE_REPAIR, 40)
    after = calibration_summary(AFTER_REPAIR, 44)
    with pytest.raises(ValueError, match="40 Validation rows before repair and 44 after"):
        charts.calibration_curve_chart(before, "Logit", "graph:calibration-repair",
                                       drawn_for=DRAWN_FOR, after_repair=after)


def test_calibration_rendering_work_is_bounded_by_the_supplied_bins() -> None:
    smaller = repaired_calibration(population=250_000)
    larger = repaired_calibration(population=500_000)
    small_tree, large_tree = drawn(smaller), drawn(larger)
    assert len(list(small_tree.iter())) == len(list(large_tree.iter()))
    assert len(calibration_points(smaller)) == len(calibration_points(larger)) == 8
    assert [line.get("points") for line in marks(small_tree, "polyline", "curve")] == [
        line.get("points") for line in marks(large_tree, "polyline", "curve")]
    assert "drawn from 250,000 rows" in smaller.source_line
    assert "drawn from 500,000 rows" in larger.source_line


# --- Control charts -------------------------------------------------------------------------


def weeks(count: int) -> np.ndarray:
    """`count` Mondays, a week apart, from 6 January 2025."""
    return np.datetime64("2025-01-06") + 7 * np.arange(count)


def i_mr(rules: list[str]) -> suite_control_charts.ControlChart:
    """An I-MR chart of 30 weekly values with one planted far above the rest (week 20) and a
    run of high weeks (24 to 29) that only the named rules read."""
    generator = np.random.default_rng(7)
    values = generator.normal(50.0, 2.0, size=30)
    values[20] = 70.0
    values[21:30] = generator.normal(55.0, 0.5, size=9)
    return suite_control_charts.i_mr_chart(values, weeks(30), rules)


def polyline_points(element: ElementTree.Element) -> list[tuple[float, float]]:
    return [tuple(float(value) for value in pair.split(","))
            for pair in element.get("points").split()]


def test_a_control_chart_draws_each_panel_s_points_centre_and_limits_on_one_map() -> None:
    control = i_mr([])
    chart = charts.control_chart(control, "minutes", "graph:control-minutes",
                                 drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    headings = [element.text for element in marks(tree, "text", "heading")]
    assert headings == ["Value", "Moving range"]
    points = [element for element in tree.iter() if "point" in element.get("class", "").split()]
    panel = control.panels[0]
    first = points[:30]
    # Across: each subgroup's place in time order, evenly; up: the value, the centre line
    # and the limits on one straight-line map.
    across = [_centre_of(point)[0] for point in first]
    assert_a_straight_line_map(across, list(range(30)))
    centre = marks(tree, "polyline", "center")[0]
    upper, lower = marks(tree, "polyline", "limit")[:2]
    up = [_centre_of(point)[1] for point in first]
    up += [y for _, y in polyline_points(centre)][::2]
    up += [y for _, y in polyline_points(upper)][::2]
    up += [y for _, y in polyline_points(lower)][::2]
    assert_a_straight_line_map(up, [*panel.points, *panel.center, *panel.upper,
                                    *panel.lower])
    assert chart.artifact.n == control.n == 30


def _centre_of(point: ElementTree.Element) -> tuple[float, float]:
    """Where a point is drawn: a circle's centre, or the middle of a diamond's path."""
    if point.tag == "circle":
        return number(point, "cx"), number(point, "cy")
    start = re.match(r"M([-\d.]+) ([-\d.]+)", point.get("d"))
    return float(start.group(1)), float(start.group(2)) + charts.DIAMOND_HALF


def test_a_point_beyond_its_limits_is_a_diamond_worded_unusual_never_a_defect() -> None:
    chart = charts.control_chart(i_mr([]), "minutes", "graph:control-minutes",
                                 drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    flagged = marks(tree, "path", "flagged")
    beyond = i_mr([]).panels[0].signals["western_electric_1"]
    assert 20 in beyond
    assert len(flagged) >= 1
    assert all("unusual against this process's own spread" in tooltip(point)
               for point in flagged)
    assert any("2025-05-26" in tooltip(point) for point in flagged)
    for words in visible_words(chart):
        assert "defect" not in words.lower() and "out of spec" not in words.lower()
    assert "not from specification limits" in chart.artifact.caption
    data = chart.artifact.data
    assert data.loc[(data["panel"] == "value") & (data["subgroup"] == "2025-05-26"),
                    "flagged by"].iloc[0] == "western_electric_1"


def test_a_point_a_named_rule_flags_is_ringed_and_says_what_the_rule_looks_for() -> None:
    chart = charts.control_chart(i_mr(["western_electric_4"]), "minutes", "graph:rules",
                                 drawn_for=DRAWN_FOR)
    ringed = marks(drawn(chart), "circle", "signal")
    flags = i_mr(["western_electric_4"]).panels[0].signals["western_electric_4"]
    assert flags
    assert len(ringed) >= 1
    assert "8 points in a row on the same side of the centre line" in tooltip(ringed[0])
    assert "Western Electric rule 4" in chart.method


def test_a_control_chart_s_method_line_names_each_run_rule_in_words_as_a_sentence() -> None:
    """02's beginner reader, stop 8: "run rules read: western_electric_1" made the reader
    decode an id. The method line names each rule it read in words, with what the rule looks
    for, and reads as a sentence with its closing period."""
    chart = charts.control_chart(i_mr(["western_electric_4"]), "minutes", "graph:rules",
                                 drawn_for=DRAWN_FOR)
    for number, looks_for in ((1, "a point beyond its limits"),
                              (4, "8 points in a row on the same side of the centre line")):
        assert f"Western Electric rule {number}, {looks_for}" in chart.method, chart.method
    assert "western_electric" not in chart.method and "_" not in chart.method, chart.method
    figure = page.figure(chart.artifact, chart.method, ["graph/x.svg"], chart.data_table,
                         chart.source_line)
    (line,) = re.findall(r'<p class="figure-method">(.*?)</p>', figure, re.DOTALL)
    assert line[0].isupper() and line.endswith(".") and not line.endswith(".."), line


def test_a_p_chart_s_limits_step_with_each_subgroup_s_size() -> None:
    generator = np.random.default_rng(8)
    sizes = generator.integers(20, 200, size=26)
    subgroups = np.repeat(weeks(26), sizes)
    values = (generator.uniform(size=subgroups.size) < 0.2).astype(float)
    control = suite_control_charts.p_chart(values, subgroups, [])
    chart = charts.control_chart(control, "late", "graph:control-late", drawn_for=DRAWN_FOR)
    upper = marks(drawn(chart), "polyline", "limit")[0]
    ys = [y for _, y in polyline_points(upper)]
    # Each subgroup's limit is a flat step as wide as its place.
    assert ys[0::2] == ys[1::2]
    assert len(set(ys)) > 1
    assert chart.artifact.data["rows"].tolist() == sizes.tolist()


def test_a_control_chart_says_once_how_many_rows_it_left_out() -> None:
    values = np.random.default_rng(8).normal(50.0, 2.0, size=30)
    values[[3, 9]] = np.nan
    chart = charts.control_chart(suite_control_charts.i_mr_chart(values, weeks(30), []),
                                 "minutes", "graph:control-missing", drawn_for=DRAWN_FOR)
    assert chart.artifact.caption.count("left out") == 1
    assert "2 rows with no value were left out." in chart.artifact.caption


def test_a_control_chart_keeps_the_page_rules_and_escapes_its_column() -> None:
    chart = charts.control_chart(i_mr(["western_electric_2"]), HOSTILE, "graph:hostile-cc",
                                 drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- The Periods' timeline strip and the week-by-week distance heatmap ----------------------


def periods_found() -> tuple[period_search.TimeTable, period_search.TimelinePeriods]:
    """36 weeks of daily orders from Monday 6 January 2025 whose distance and staffing shift
    at weeks 12 and 24, and the Periods the search finds in them."""
    generator = np.random.default_rng(9)
    days = np.datetime64("2025-01-06") + np.repeat(np.arange(36 * 7), 20)
    week = (days - np.datetime64("2025-01-06")).astype(int) // 7
    level = np.select([week < 12, week < 24], [10.0, 16.0], 12.0)
    columns = {"order_date": pd.Series(days),
               "distance_km": pd.Series(generator.gamma(4.0, level / 4.0)),
               "staff": pd.Series(generator.poisson(level / 2.0).astype(float))}
    table = period_search.time_table(columns, "order_date", ["distance_km", "staff"])
    return table, period_search.timeline_periods(table)


@pytest.fixture(scope="module")
def found() -> tuple[period_search.TimeTable, period_search.TimelinePeriods]:
    return periods_found()


def test_the_timeline_strip_draws_each_period_where_its_weeks_fall(
        found: tuple[period_search.TimeTable, period_search.TimelinePeriods]) -> None:
    table, periods = found
    chart = charts.period_timeline_chart(table, periods, "graph:periods-timeline",
                                         drawn_for=DRAWN_FOR)
    blocks = marks(drawn(chart), "rect", "period")
    firsts = periods.starts[periods.count]
    assert len(blocks) == periods.count == 3
    assert firsts == [0, 12, 24]
    # Each Period runs from its first Monday to the next Period's, on a straight-line map of
    # the days, its width its days to scale.
    day_of = (table.starts - table.starts[0]).astype(int)
    lefts = [number(block, "x") for block in blocks]
    assert_a_straight_line_map(lefts, [int(day_of[first]) for first in firsts])
    widths = [number(block, "width") for block in blocks]
    assert all(0.95 <= factor <= 1.05 for factor in lie_factors(widths, [84, 84, 84]))
    data = chart.artifact.data
    assert data["weeks"].tolist() == [12, 12, 12]
    assert data["first week"].tolist() == ["2025-01-06", "2025-03-31", "2025-06-23"]
    assert int(data["rows"].sum()) == int(table.rows.sum()) == chart.artifact.n
    assert "Period 2" in tooltip(blocks[1]) and "12 weeks" in tooltip(blocks[1])
    assert "Monday" in chart.artifact.caption


def test_a_boundary_the_cross_check_puts_elsewhere_is_marked() -> None:
    table, periods = periods_found()
    periods = dataclasses.replace(periods, fragile=[12])
    chart = charts.period_timeline_chart(table, periods, "graph:periods-fragile",
                                         drawn_for=DRAWN_FOR)
    fragile = marks(drawn(chart), "line", "fragile")
    assert len(fragile) == 1
    assert "more than a week away" in tooltip(fragile[0])
    assert chart.artifact.data["boundary moves in the cross-check"].tolist() == \
        [False, True, False]


def test_the_timeline_keeps_the_page_rules(
        found: tuple[period_search.TimeTable, period_search.TimelinePeriods]) -> None:
    table, periods = found
    check_the_page_rules(charts.period_timeline_chart(table, periods, "graph:timeline",
                                                      drawn_for=DRAWN_FOR))


def shades_by_cell(chart: charts.Chart, side: int) -> dict[tuple[int, int], str]:
    """Each cell of a heatmap's grid of `side` cells a side, by its row and column, with the
    shade class of the path that draws it: every path a run of rectangles
    "M x y h w v h h -w z"."""
    cell = charts.HEATMAP_SIDE / side
    found = {}
    for path in marks(drawn(chart), "path", "cells"):
        shade = [name for name in path.get("class").split() if name.startswith("scale-")][0]
        for x, y, width in re.findall(r"M([-\d.]+) ([-\d.]+)h([-\d.]+)", path.get("d")):
            column = round((float(x) - charts.HEATMAP_LEFT) / cell)
            row = round((float(y) - charts.HEATMAP_TOP) / cell)
            for step in range(round(float(width) / cell)):
                found[(row, column + step)] = shade
    return found


def test_the_heatmap_shades_every_week_pair_by_its_distance_in_seven_even_steps(
        found: tuple[period_search.TimeTable, period_search.TimelinePeriods]) -> None:
    table, periods = found
    chart = charts.distance_heatmap_chart(table, periods, "graph:distances",
                                          drawn_for=DRAWN_FOR)
    size = len(table.starts)
    cells = shades_by_cell(chart, size)
    assert len(cells) == size * size
    largest = periods.distances.max()
    for (row, column), shade in cells.items():
        step = min(7, 1 + math.floor(periods.distances[row, column] / largest * 7))
        assert shade == charts.scale_class_of(step)
    paths = marks(drawn(chart), "path", "cells")
    assert len({path.get("class") for path in paths}) == len(paths)
    assert all("cells" in tooltip(path) for path in paths)


def test_the_heatmap_draws_the_periods_solid_and_the_runner_up_dashed(
        found: tuple[period_search.TimeTable, period_search.TimelinePeriods]) -> None:
    table, periods = found
    chart = charts.distance_heatmap_chart(table, periods, "graph:distances",
                                          drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    (legend,) = marks(tree, "g", "legend")
    in_legend = set(legend.iter("line"))
    solid = [line for line in marks(tree, "line", "boundary")
             if "runner-up" not in line.get("class").split() and line not in in_legend]
    dashed = [line for line in marks(tree, "line", "runner-up") if line not in in_legend]
    # The legend names each kind of line by its own mark.
    assert [text.text for text in legend.iter("text")] == ["the Periods proposed",
                                                          "the runner-up"]
    assert len(in_legend) == 2
    # Each boundary is drawn down and across the grid.
    assert len(solid) == 2 * (periods.count - 1)
    assert len(dashed) == 2 * (periods.runner_up - 1)
    cell = charts.HEATMAP_SIDE / len(table.starts)
    downs = sorted({number(line, "x1") for line in solid if line.get("x1") == line.get("x2")})
    assert downs == pytest.approx([charts.HEATMAP_LEFT + first * cell
                                   for first in periods.starts[periods.count][1:]], abs=0.01)
    assert f"runner-up, {periods.runner_up} Periods" in chart.artifact.caption


def test_the_heatmap_s_table_gives_the_median_distance_between_each_two_periods(
        found: tuple[period_search.TimeTable, period_search.TimelinePeriods]) -> None:
    table, periods = found
    chart = charts.distance_heatmap_chart(table, periods, "graph:distances",
                                          drawn_for=DRAWN_FOR)
    firsts = [*periods.starts[periods.count], len(table.starts)]
    expected = np.median(periods.distances[firsts[0]:firsts[1], firsts[1]:firsts[2]])
    assert page.number_text(expected) in chart.data_table
    assert "Data packet" in chart.data_table
    data = chart.artifact.data
    assert len(data) == len(table.starts) ** 2
    assert data["distance"].tolist() == pytest.approx(periods.distances.ravel().tolist())


def test_a_long_day_grain_heatmap_pools_its_days_into_blocks_and_says_so() -> None:
    size = 420
    generator = np.random.default_rng(10)
    spread = generator.uniform(size=(size, size))
    distances = spread + spread.T
    np.fill_diagonal(distances, 0.0)
    starts = np.datetime64("2024-01-01") + np.arange(size)
    table = period_search.TimeTable(grain="day", predictors=["x"], starts=starts,
                                    rows=np.full(size, 30), dropped=[], quantiles={},
                                    scales={}, medians={}, shares={}, levels={})
    periods = period_search.TimelinePeriods(distances=distances, costs={}, starts={
        1: [0], 2: [0, 200], 3: [0, 140, 300]}, count=3, runner_up=2, marked_count=3,
        cross_check=[0, 140, 300], fragile=[])
    chart = charts.distance_heatmap_chart(table, periods, "graph:day-distances",
                                          drawn_for=DRAWN_FOR)
    blocks = math.ceil(size / math.ceil(size / charts.MOST_HEATMAP_STEPS))
    cells = shades_by_cell(chart, blocks)
    assert len(cells) == blocks * blocks
    assert "the median of a block of 3 days" in chart.method


def test_the_heatmap_keeps_the_page_rules(
        found: tuple[period_search.TimeTable, period_search.TimelinePeriods]) -> None:
    table, periods = found
    check_the_page_rules(charts.distance_heatmap_chart(table, periods, "graph:heat",
                                                       drawn_for=DRAWN_FOR))


# --- The Causal graph, in the Dashboard's layout ---------------------------------------------


def causal_graph() -> CausalGraph:
    """Five Nodes in time order: a market Node no dataset measures, staffing with no Unit
    key, orders and dispatch with one, and delivery holding the Target; an edge that skips
    Nodes, and one drawn against the time order."""
    orders = AttachedDataset(dataset="clean-orders-3", columns=["orders", "promotion"],
                             unit_key="order_id")
    return CausalGraph(version="causal-graph-2", nodes=[
        Node(name="Market", can_be_measured=False),
        Node(name="Staffing", datasets=[AttachedDataset(dataset="clean-staffing-1",
                                                        columns=["staff"])]),
        Node(name="Orders", datasets=[orders], exposures=["orders"]),
        Node(name="Dispatch", datasets=[AttachedDataset(dataset="clean-dispatch-2",
                                                        columns=["queue"],
                                                        unit_key="order_id")]),
        Node(name="Delivery", datasets=[AttachedDataset(dataset="clean-orders-3",
                                                        columns=["minutes"],
                                                        unit_key="order_id")])],
        edges=[("Market", "Orders"), ("Staffing", "Dispatch"), ("Orders", "Dispatch"),
               ("Dispatch", "Delivery"), ("Staffing", "Delivery"), ("Orders", "Staffing")])


FINDINGS = {"Staffing": ["staff: −3.1 minutes (−5.5 to −0.7) under causal-graph-2",
                         "no Unit key: joined to each order by its day"],
            "Orders": ["orders: not estimated, its adjustment needs Market"],
            "Dispatch": ["queue: +2.1 minutes (0.9 to 3.3)", "second", "third", "fourth",
                         "fifth", "sixth"]}


def node_groups(chart: charts.Chart) -> list[ElementTree.Element]:
    return marks(drawn(chart), "g", "node")


def test_the_graph_keeps_its_nodes_left_to_right_in_time_order() -> None:
    graph = causal_graph()
    chart = charts.causal_graph_chart(graph, FINDINGS, "graph:causal-graph-2",
                                      drawn_for=DRAWN_FOR)
    nodes = node_groups(chart)
    assert [tooltip(node).split("\n")[0] for node in nodes] == [node.name for node in
                                                                graph.nodes]
    lefts = [number(node.find("rect"), "x") for node in nodes]
    assert lefts == sorted(lefts)
    assert len(set(lefts)) == len(lefts)
    assert "target" in nodes[-1].get("class").split()
    assert "keyless" in nodes[1].get("class").split()
    assert "can't be measured" in tooltip(nodes[0])
    assert chart.artifact.data["node"].tolist() == [node.name for node in graph.nodes]


def test_each_node_carries_its_findings_cut_short_and_whole_in_its_tooltip() -> None:
    chart = charts.causal_graph_chart(causal_graph(), FINDINGS, "graph:causal-graph-2",
                                      drawn_for=DRAWN_FOR)
    nodes = node_groups(chart)
    staffing = [element.text for element in marks(nodes[1], "text", "findings")]
    assert any(text.startswith("staff: −3.1 minutes") for text in staffing)
    assert all(len(text) <= charts.LONGEST_FINDING for text in staffing)
    assert FINDINGS["Staffing"][0] in tooltip(nodes[1])
    dispatch = [element.text for element in marks(nodes[3], "text", "findings")]
    assert "and 2 more" in dispatch[-1]
    assert "sixth" in tooltip(nodes[3])
    data = chart.artifact.data
    assert data.loc[data["node"] == "Dispatch", "findings"].iloc[0].endswith("sixth")


def test_each_edge_runs_from_its_cause_s_box_to_its_effect_s_with_an_arrowhead() -> None:
    graph = causal_graph()
    chart = charts.causal_graph_chart(graph, FINDINGS, "graph:causal-graph-2",
                                      drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    boxes = {tooltip(node).split("\n")[0]: node.find("rect") for node in node_groups(chart)}
    edges = marks(tree, "path", "edge")
    heads = marks(tree, "path", "arrowhead")
    assert len(edges) == len(heads) == len(graph.edges)
    for edge, (cause, effect) in zip(edges, graph.edges, strict=True):
        assert tooltip(edge) == f"An edge drawn from {cause} to {effect}"
        numbers = [float(value) for value in re.findall(r"-?\d+(?:\.\d+)?", edge.get("d"))]
        start_x, end_x = numbers[0], numbers[-2]
        for x, name in ((start_x, cause), (end_x, effect)):
            box = boxes[name]
            assert number(box, "x") <= x <= number(box, "x") + number(box, "width")
        # Forward in time, the arc rises over the Nodes; against it, it dips under them.
        top = number(boxes[cause], "y")
        forward = graph.nodes.index(node_named(graph, effect)) > \
            graph.nodes.index(node_named(graph, cause))
        assert (min(numbers[1::2]) < top) == forward


def node_named(graph: CausalGraph, name: str) -> Node:
    return [node for node in graph.nodes if node.name == name][0]


def test_findings_for_a_node_the_graph_lacks_are_a_value_error() -> None:
    with pytest.raises(ValueError, match="Warehouse"):
        charts.causal_graph_chart(causal_graph(), {"Warehouse": ["x"]}, "graph:x",
                                  drawn_for=DRAWN_FOR)


def test_the_graph_keeps_the_page_rules_and_escapes_its_names() -> None:
    graph = causal_graph()
    nodes = list(graph.nodes)
    nodes[2] = dataclasses.replace(nodes[2], name=HOSTILE)
    graph = dataclasses.replace(
        graph, nodes=nodes, edges=[(HOSTILE, "Dispatch"), ("Dispatch", "Delivery")])
    chart = charts.causal_graph_chart(graph, {HOSTILE: [HOSTILE]}, "graph:hostile-graph",
                                      drawn_for=DRAWN_FOR)
    assert page.CAUSAL_GRAPH_CSS in chart.css
    check_the_page_rules(chart, is_effects=True)
    check_escaped(chart)


# --- The undirected graph -----------------------------------------------------------------

GRAPH_COLUMNS = ["speed", "queue", "distance", "load"]
GRAPH_EDGES = [
    UndirectedEdge(first="speed", second="queue", partial_correlation=-0.61),
    UndirectedEdge(first="queue", second="distance", partial_correlation=0.24),
    UndirectedEdge(first="speed", second="distance", partial_correlation=0.02),
    UndirectedEdge(first="distance", second="load", partial_correlation=-0.019),
]


def undirected_graph(*, drawn_for: DrawnFor = DRAWN_FOR) -> charts.Chart:
    return charts.undirected_graph_chart(
        GRAPH_COLUMNS, GRAPH_EDGES, "graph:partial-correlations", drawn_for=drawn_for,
        rows_drawn=200_000, rows_left_out=50_000)


def test_undirected_edges_show_only_partial_correlations_at_or_above_the_threshold() -> None:
    chart = undirected_graph()
    tree = drawn(chart)
    edges = marks(tree, "path", "edge")
    assert len(edges) == 3
    assert not marks(tree, "path", "arrowhead")
    assert all(element.get("marker-end") is None and element.get("marker-start") is None
               for element in tree.iter())
    assert any("load" in tooltip(node) for node in node_groups(chart))
    strong, = [edge for edge in edges if "speed" in tooltip(edge) and "queue" in tooltip(edge)]
    medium, = [edge for edge in edges
               if "queue" in tooltip(edge) and "distance" in tooltip(edge)]
    weak, = [edge for edge in edges if "speed" in tooltip(edge) and "distance" in tooltip(edge)]
    assert re.search(r"\.undirected-graph \.edge\s*\{\s*stroke-width:\s*inherit\s*\}",
                     "\n".join(chart.css))
    widths = {group.find("path"): number(group, "stroke-width") for group in tree.iter("g")
              if group.get("stroke-width") is not None}
    assert widths[strong] > widths[medium] > widths[weak] > 0
    assert all("load" not in tooltip(edge) for edge in edges)
    caption = chart.artifact.caption.lower()
    assert "estimated association between two number columns" in caption
    assert "holding the others fixed" in caption


@pytest.mark.parametrize("change", ["more hidden edges", "more source rows"])
def test_undirected_rendering_draws_no_extra_marks_for_hidden_edges_or_source_rows(
        change: str) -> None:
    extra_columns = [f"measure {index}" for index in range(36)]
    columns = [*GRAPH_COLUMNS, *extra_columns]
    hidden = [UndirectedEdge(first=first, second=second, partial_correlation=0.019)
              for first, second in combinations(columns, 2)
              if first not in GRAPH_COLUMNS or second not in GRAPH_COLUMNS]
    edges = GRAPH_EDGES
    rows_left_out = 300_000
    if change == "more hidden edges":
        edges = [*GRAPH_EDGES, *hidden]
        rows_left_out = 50_000
    small = charts.undirected_graph_chart(columns, GRAPH_EDGES, "graph:partial-correlations",
                                          drawn_for=DRAWN_FOR, rows_drawn=200_000,
                                          rows_left_out=50_000)
    large = charts.undirected_graph_chart(columns, edges, "graph:partial-correlations",
                                          drawn_for=DRAWN_FOR, rows_drawn=200_000,
                                          rows_left_out=rows_left_out)
    small_tree, large_tree = drawn(small), drawn(large)
    assert len(list(small_tree.iter())) == len(list(large_tree.iter()))
    assert len(node_groups(small)) == len(node_groups(large)) == 40
    assert len(marks(small_tree, "path", "edge")) == len(marks(large_tree, "path", "edge")) == 3
    assert f"{rows_left_out:,} left out" in large.source_line


@pytest.mark.scaling
@pytest.mark.slow
def test_diagram_layout_scales_with_visible_edges_at_fixed_columns() -> None:
    def job_at(edge_count: int) -> Callable[[], object]:
        columns = [f"measure {index}" for index in range(192)]
        edges = list(product(columns[:64], columns[64:64 + edge_count // 64]))
        return partial(charts._diagram_layout, columns, edges, [34.0] * len(columns))

    scaling.check_time_scales(job_at, (4_096, 8_192))


@pytest.mark.scaling
@pytest.mark.slow
def test_diagram_layout_scales_with_columns_at_fixed_degree() -> None:
    def job_at(column_count: int) -> Callable[[], object]:
        columns = [f"measure {index}" for index in range(column_count)]
        edges = []
        for start in range(0, column_count, 48):
            edges.extend(product(columns[start:start + 24], columns[start + 24:start + 48]))
        return partial(charts._diagram_layout, columns, edges, [34.0] * column_count)

    scaling.check_time_scales(job_at, (96, 192))


@pytest.mark.scaling
@pytest.mark.slow
def test_diagram_rendering_has_flat_peak_as_source_rows_double() -> None:
    def job_at(source_rows: int) -> Callable[[], object]:
        return partial(charts.undirected_graph_chart, GRAPH_COLUMNS, GRAPH_EDGES,
                       "graph:partial-correlations", drawn_for=DRAWN_FOR, rows_drawn=200_000,
                       rows_left_out=source_rows - 200_000)

    scaling.check_time_scales(job_at, scaling.ROWS)
    scaling.check_peak_flat(job_at, scaling.ROWS)


# --- The run's confidence level ---------------------------------------------------------------

def at_99() -> DrawnFor:
    """What each graph here is drawn for, in a run at the 99% level."""
    return dataclasses.replace(DRAWN_FOR, level=0.99)


def charts_at_99() -> list[charts.Chart]:
    """Each graph that draws intervals, from data made at the 99% level and drawn for a run at
    it."""
    names, effects = predictor_effects(level=0.99)
    actual, chances = yes_no_rows(rows=500, seed=6)
    return [
        charts.segment_gaps_chart(segment_table(level=0.99), ["p90_error", "median_error"],
                                  "minutes", "graph:segment-gaps", drawn_for=at_99()),
        charts.model_errors_chart(model_tables(level=0.99), "baseline", "minutes",
                                  "graph:model-errors", drawn_for=at_99()),
        charts.effects_chart(effects_table(), "minutes", "minutes", "graph:effects",
                             drawn_for=at_99()),
        charts.effect_sizes_chart(names, effects, "minutes", "graph:effect-sizes",
                                  drawn_for=at_99()),
        charts.calibration_chart(actual, chances, "late", "graph:calibration",
                                 drawn_for=at_99()),
    ]


def test_each_graph_with_intervals_names_the_run_s_level_and_no_other() -> None:
    for chart in charts_at_99():
        written = " ".join([chart.artifact.caption, chart.artifact.svg or "", chart.method,
                            chart.data_table])
        assert "99% interval" in chart.artifact.caption, chart.artifact.id
        assert "95%" not in written, chart.artifact.id


def test_each_bin_s_wilson_interval_is_at_the_run_s_level() -> None:
    from statsmodels.stats.proportion import proportion_confint
    actual, chances = yes_no_rows(rows=500, seed=6)
    chart = charts.calibration_chart(actual, chances, "late", "graph:calibration",
                                     drawn_for=at_99())
    for row in chart.artifact.data.itertuples(index=False):
        yes = round(row[5] * row[3])
        low, high = proportion_confint(yes, row[3], alpha=0.01, method="wilson")
        assert (row[6], row[7]) == pytest.approx((low, high))


# --- A weekly line ----------------------------------------------------------------------------


def weekly_orders(weeks: int = 10) -> tuple[pd.Series, pd.Series, pd.Series]:
    """`weeks` weeks of orders from Monday 6 January 2025, 20 a day, as the Clean dataset opens
    them: `order_date`, `minutes` (each week's orders taking the week's number plus 0.5 on
    average, every 70th order missing its minutes) and `site` (north or south)."""
    days = np.datetime64("2025-01-06") + np.repeat(np.arange(weeks * 7), 20)
    week = (days - np.datetime64("2025-01-06")).astype(int) // 7
    minutes = week + np.tile([0.0, 1.0], days.size // 2)
    minutes[::70] = np.nan
    site = pd.Categorical.from_codes(np.tile([0, 1], days.size // 2), ["north", "south"])
    return (pd.Series(days.astype("datetime64[ns]"), name="order_date"),
            pd.Series(minutes, name="minutes"), pd.Series(site, name="site"))


def test_a_weekly_line_draws_each_week_s_mean_from_monday_to_sunday() -> None:
    dates, minutes, _ = weekly_orders()

    chart = charts.weekly_line_chart(dates, minutes, "graph:weekly_line-minutes-by-order_date",
                                     drawn_for=DRAWN_FOR)

    data = chart.artifact.data
    assert len(data) == 10
    assert data["mean"].to_numpy() == pytest.approx(np.arange(10) + 0.5, abs=0.02)
    assert chart.series == ["minutes"] and chart.legend == []


def test_a_weekly_line_keeps_the_page_rules_and_says_the_rows_left_out() -> None:
    dates, minutes, _ = weekly_orders()

    chart = charts.weekly_line_chart(dates, minutes, "graph:weekly_line-minutes-by-order_date",
                                     drawn_for=DRAWN_FOR)

    check_the_page_rules(chart)
    assert " by " in chart.artifact.title
    assert "drawn from 1,380 rows; 20 left out (missing minutes or order_date)" in (
        chart.source_line)
    assert chart.x_title and chart.y_title


def test_a_weekly_line_by_a_group_draws_one_line_for_each_level_with_a_legend() -> None:
    dates, minutes, site = weekly_orders()

    chart = charts.weekly_line_chart(dates, minutes,
                                     "graph:weekly_line-minutes-by-order_date-by-site",
                                     drawn_for=DRAWN_FOR, group=site)

    assert chart.series == ["north", "south"] and len(chart.legend) == 2
    data = chart.artifact.data
    assert len(data) == 20
    north = data[data["site"] == "north"]["mean"].to_numpy()
    assert north == pytest.approx(np.arange(10), abs=0.02)
    check_the_page_rules(chart)


def test_a_weekly_line_shows_its_group_s_levels_escaped() -> None:
    dates, minutes, site = weekly_orders()
    hostile = pd.Series(site.cat.rename_categories({"north": HOSTILE}), name="site")

    check_escaped(charts.weekly_line_chart(dates, minutes, "graph:weekly_line-minutes",
                                           drawn_for=DRAWN_FOR, group=hostile))


def test_a_control_chart_draws_missing_weeks_as_a_gap() -> None:
    # Ten weeks, three missing, and ten more: the line breaks, and the gap has its width.
    held = np.concatenate([np.arange(10), np.arange(13, 23)])
    values = pd.Series(np.random.default_rng(9).normal(50.0, 2.0, size=20))
    dates = pd.Series(np.datetime64("2025-01-06") + 7 * held.astype("timedelta64[D]"))
    control = suite_control_charts.weekly_chart_of(values, dates, [])
    assert control is not None
    tree = drawn(charts.control_chart(control, "minutes", "graph:control-gap",
                                      drawn_for=DRAWN_FOR))
    lines = [polyline_points(line) for line in marks(tree, "polyline", "series")]
    assert [len(line) for line in lines] == [10, 10, 9, 9]
    points = [element for element in tree.iter() if "point" in element.get("class", "").split()]
    across = [_centre_of(point)[0] for point in points[:20]]
    assert across[10] - across[9] > 1.5 * (across[1] - across[0])


def test_a_control_chart_with_no_limits_draws_its_points_alone() -> None:
    values = pd.Series(np.random.default_rng(9).normal(50.0, 2.0, size=12))
    dates = pd.Series(np.datetime64("2025-01-06") + 14 * np.arange(12).astype("timedelta64[D]"))
    control = suite_control_charts.weekly_chart_of(values, dates, [])
    assert control is not None
    chart = charts.control_chart(control, "minutes", "graph:control-bare", drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    assert not marks(tree, "polyline", "limit")
    assert not re.search(r"\bnan\b", chart.artifact.svg, re.IGNORECASE)
    assert "no limits" in chart.artifact.caption.lower()
    # "No row was left out" would read against the weeks missing.
    assert "Every row read has a value." in chart.artifact.caption
