"""The graphs of distributions, `eda_helper/charts_distributions.py`: each kind drawn as SVG in
Python, its marks where the data puts them (bars from zero, lie factor within 0.95-1.05), every
text from the data escaped, its colours only from the page module's tokens, no `style=`, an
accessible name and data table, native tooltips, and the data behind it for the Data packet.
Every test makes its own synthetic data."""

from __future__ import annotations

import dataclasses
import math
import re
import tracemalloc
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import offline_policy
from eda_helper import artifacts, cache, page
from eda_helper.text import MINUS, number_text
from eda_helper import charts_distributions as charts
from eda_helper.associations import association_matrix
from eda_helper.suite_distributions import fits_of

# Text from the person's data that would break a page if written as it is (test_page.py's).
HOSTILE = '</script><script>alert("x")</script><b onmouseover="y">&amp; \'q\' <!--'
SVG_PARTS = ("rect", "circle", "path", "line", "text", "title", "desc", "g", "svg", "polyline")
# What each graph here is drawn for, which its Source line names.
DRAWN_FOR = charts.DrawnFor(run="run-explore-orders-2", datasets=["clean-orders-3"],
                            made_by="distributions", units={}, level=0.95)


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


def lie_factors(lengths: list[float], values: list[float]) -> list[float]:
    """Tufte's lie factor of each mark against the others: how much its drawn length over its
    value differs from the marks' middle one. 1 is honest."""
    ratios = [length / value for length, value in zip(lengths, values, strict=True) if value]
    middle = float(np.median(ratios))
    return [ratio / middle for ratio in ratios]


def tooltip(element: ElementTree.Element) -> str:
    title = element.find("title")
    assert title is not None, "a mark without a native tooltip"
    return title.text


def check_the_page_rules(chart: charts.Chart) -> None:
    """The chart, in a figure on a page built by the page module with the module's CSS, keeps
    every page rule: no colour outside the tokens, no style=, nothing loaded from outside, and
    an accessible name that resolves to its caption."""
    figure = page.figure(chart.artifact, page.escaped_text(chart.method),
                         ["graph/x.svg", "graph/x.csv"], chart.data_table, chart.source_line)
    written = page.page("Graphs", figure, charts.CSS, [])
    assert page.problems_in_page(written) == []
    assert offline_policy.external_references(written) == []
    assert "style=" not in chart.artifact.svg
    for piece in chart.css:
        assert piece in charts.CSS
    tree = drawn(chart)
    assert tree.get("role") == "img"
    assert tree.get("aria-labelledby") == page.caption_id_of(chart.artifact.id)
    assert f'id="{page.caption_id_of(chart.artifact.id)}"' in written
    assert tree[0].tag == "title" and tree[0].text == chart.artifact.title
    assert tree[1].tag == "desc" and tree[1].text == chart.source_line
    assert chart.data_table.startswith("<table")
    for element in tree.iter():
        assert element.tag in SVG_PARTS, element.tag
        for colour_attribute in ("fill", "stroke", "color", "style"):
            assert element.get(colour_attribute) is None
    standalone = artifacts.standalone_svg_of(chart.artifact.svg, chart.css)
    assert page.problems_in_css("".join(chart.css)) == []
    # The SVG namespace on the root is an XML name, never fetched: everything else is checked.
    without_namespace = re.sub(r' xmlns="[^"]*"', "", standalone, count=1)
    assert offline_policy.external_references(without_namespace) == []
    assert isinstance(chart.artifact.data, pd.DataFrame)
    assert chart.artifact.kind == "graph"


def check_escaped(chart: charts.Chart) -> None:
    """The hostile text the chart was given appears only escaped, in its SVG, its title,
    caption and data table."""
    for text in (chart.artifact.svg, chart.data_table):
        assert HOSTILE not in text
        assert "<script" not in text and "<b " not in text and "<!--" not in text
    assert page.escaped_text(HOSTILE) in chart.artifact.svg
    figure = page.figure(chart.artifact, page.escaped_text(chart.method), ["graph/x.svg"],
                         chart.data_table, chart.source_line)
    assert HOSTILE not in figure and "<script" not in figure


def memmapped(folder: Path, name: str, values: np.ndarray) -> np.ndarray:
    """`values` written to a `.npy` file and mapped back, as the column cache gives a column."""
    path = folder / f"{name}.npy"
    np.save(path, values)
    return np.load(path, mmap_mode="r")


def skewed(rows: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).lognormal(mean=1.0, sigma=0.6, size=rows)


# --- Numbers a graph writes -------------------------------------------------------------------


def test_an_axis_s_labels_are_numbers_written_as_a_page_writes_them() -> None:
    # Ticks 0, 0.2, ... 1 and counts with commas: "0" and "1", never "0.0" and "1.0".
    values = np.linspace(0.0, 1.0, 5_001)
    chart = charts.histogram_chart(values, "share", "graph:share-histogram",
                                   drawn_for=DRAWN_FOR)
    texts = [element.text for element in drawn(chart).iter("text")]
    assert {"0", "0.2", "0.4", "0.6", "0.8", "1"} <= set(texts)
    assert "0.0" not in texts and "1.0" not in texts


def label_value(label: str) -> float:
    return float(label.replace(",", "").replace(MINUS, "-"))


@pytest.mark.parametrize("low, high", [(1000.1, 1002.0), (100.0, 101.25), (-3.0, 2.0)])
def test_a_range_s_labels_each_say_their_own_number_exactly(low: float, high: float) -> None:
    # Past 1,000 a number is written whole and below it to four significant figures, so
    # labels half a unit apart near 1,000 or a quarter apart near 100 would be rounded:
    # the range steps no finer than its labels can say.
    _, _, ticks = charts.nice_range(low, high)
    labels = [page.number_text(value) for value in ticks]
    assert len(ticks) >= 2
    assert [label_value(label) for label in labels] == pytest.approx(ticks)


def test_an_axis_title_too_long_for_its_axis_is_cut_and_whole_in_its_tooltip() -> None:
    frame = charts.Frame(left=0, top=0, width=100, height=50, x_low=0.0, x_high=1.0)
    title = "share of yes less mean chance of a yes, on the Validation part"
    (text,) = [part for part in charts.x_axis(frame, [0.0, 1.0], title) if "axis-title" in part]
    element = ElementTree.fromstring(text)
    assert element.text.endswith("…") and len(element.text) < len(title)
    assert element.find("title").text == title


def test_a_narrow_histogram_s_axis_labels_are_each_their_own_number() -> None:
    chart = charts.histogram_chart(np.linspace(1000.1, 1002.0, 500), "weight",
                                   "graph:weight-histogram", drawn_for=DRAWN_FOR)
    labels = [element.text for element in drawn(chart).iter("text")
              if element.text and element.text.startswith("1,00")]
    assert labels and len(labels) == len(set(labels))
    assert all(label_value(label) == round(label_value(label)) for label in labels)


def test_a_graph_s_records_are_frozen_once_made() -> None:
    chart = charts.histogram_chart(np.linspace(0.0, 1.0, 50), "share", "graph:share",
                                   drawn_for=DRAWN_FOR)
    with pytest.raises(dataclasses.FrozenInstanceError):
        chart.method = "another"
    frame = charts.Frame(left=0.0, top=0.0, width=10.0, height=10.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        frame.left = 1.0


# --- Histograms -------------------------------------------------------------------------------


def test_a_histogram_draws_cache_s_bins_from_zero_with_an_honest_lie_factor() -> None:
    values = skewed(20_000, seed=1)
    values[:150] = np.nan
    chart = charts.histogram_chart(values, "distance_km", "graph:distance-histogram",
                                   drawn_for=DRAWN_FOR)
    histogram = cache.histogram_of(values)
    tree = drawn(chart)
    bars = marks(tree, "rect", "bar")
    assert len(bars) == len(histogram.counts)
    heights = [number(bar, "height") for bar in bars]
    assert all(0.95 <= factor <= 1.05 for factor in lie_factors(heights, histogram.counts))
    baseline = number(marks(tree, "line", "baseline")[0], "y1")
    for bar in bars:
        assert number(bar, "y") + number(bar, "height") == pytest.approx(baseline, abs=0.01)
    assert chart.artifact.data["rows"].tolist() == histogram.counts.tolist()
    assert chart.artifact.data["bin start"].tolist() == pytest.approx(histogram.edges[:-1])
    assert chart.artifact.data["bin end"].tolist() == pytest.approx(histogram.edges[1:])
    assert chart.artifact.n == histogram.n == 19_850


def test_a_histogram_has_at_most_a_hundred_bins_and_says_when_the_cap_set_them() -> None:
    values = np.random.default_rng(5).normal(size=200_000)
    chart = charts.histogram_chart(values, "score", "graph:score", drawn_for=DRAWN_FOR)
    assert len(marks(drawn(chart), "rect", "bar")) == cache.MOST_BINS == 100
    assert chart.method.startswith("100 bins, the most a histogram draws")
    assert "Freedman–Diaconis rule asked for more" in chart.method


def test_a_histogram_s_caption_states_its_bins_and_what_was_left_out() -> None:
    values = skewed(5_000, seed=2)
    values[:7] = np.nan
    chart = charts.histogram_chart(values, "distance_km", "graph:distance-histogram",
                                   drawn_for=DRAWN_FOR)
    histogram = cache.histogram_of(values)
    width = histogram.edges[1] - histogram.edges[0]
    assert "Freedman–Diaconis" in chart.method
    assert f"{len(histogram.counts)} bins" in chart.method
    assert page.number_text(width) in chart.method
    assert "start at zero" in chart.artifact.caption
    assert "7 rows with no value" in chart.artifact.caption
    assert chart.artifact.title == "Rows by distance_km"


def test_a_histogram_from_its_bins_draws_as_from_its_values() -> None:
    values = np.random.default_rng(4).gamma(2.0, 3.0, 900)
    values[:12] = np.nan
    from_values = charts.histogram_chart(values, "minutes", "graph:minutes",
                                         drawn_for=DRAWN_FOR)
    from_bins = charts.histogram_chart_of(cache.histogram_of(values), len(values), "minutes",
                                          "graph:minutes", drawn_for=DRAWN_FOR)
    assert from_bins.artifact.svg == from_values.artifact.svg
    assert from_bins.artifact.caption == from_values.artifact.caption
    assert from_bins.artifact.n == from_values.artifact.n == 888
    assert from_bins.method == from_values.method


def test_a_histogram_from_its_bins_names_what_they_measure_and_adds_to_the_caption() -> None:
    histogram = cache.histogram_of(np.arange(30.0))
    chart = charts.histogram_chart_of(histogram, 31, "order_date", "graph:order-date",
                                      x_title="days since 2024-01-01",
                                      added_caption="Bins from table:histograms.",
                                      drawn_for=DRAWN_FOR)
    assert "days since 2024-01-01" in chart.artifact.svg
    assert "1 row with no value was left out." in chart.artifact.caption
    assert chart.artifact.caption.endswith(" Bins from table:histograms.")


def test_each_bar_of_a_histogram_has_a_tooltip_with_its_bin_and_rows() -> None:
    values = np.array([1.0, 1.0, 2.0, 3.0, 3.0, 3.0] * 10)
    chart = charts.histogram_chart(values, "items", "graph:items", drawn_for=DRAWN_FOR)
    for bar, rows in zip(marks(drawn(chart), "rect", "bar"), chart.artifact.data["rows"],
                         strict=True):
        assert f"{rows:,} rows" in tooltip(bar)
        assert re.match(r"[-\d.,]+ to [-\d.,]+: ", tooltip(bar))


def test_a_histogram_from_a_memmapped_column_matches_one_in_memory(tmp_path: Path) -> None:
    values = skewed(250_000, seed=3)
    column = memmapped(tmp_path, "distance", values)
    from_file = charts.histogram_chart(column, "distance_km", "graph:distance",
                                       drawn_for=DRAWN_FOR)
    in_memory = charts.histogram_chart(values, "distance_km", "graph:distance",
                                       drawn_for=DRAWN_FOR)
    assert from_file.artifact.svg == in_memory.artifact.svg
    pd.testing.assert_frame_equal(from_file.artifact.data, in_memory.artifact.data)


def test_a_column_with_no_values_draws_a_frame_that_says_so() -> None:
    chart = charts.histogram_chart(np.full(10, np.nan), "empty", "graph:empty",
                                   drawn_for=DRAWN_FOR)
    assert chart.artifact.n == 0
    assert marks(drawn(chart), "rect", "bar") == []
    assert "No values" in chart.artifact.svg
    check_the_page_rules(chart)


def test_a_histogram_keeps_the_page_rules_and_escapes_its_column_name() -> None:
    chart = charts.histogram_chart(skewed(1_000, seed=4), HOSTILE, "graph:hostile",
                                   drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- Level counts: top levels plus "Other" --------------------------------------------------


def coded(levels: list[str], counts: list[int], seed: int) -> np.ndarray:
    """Codes into `levels`, each code as many times as its count, shuffled; -1 is missing."""
    codes = np.repeat(np.arange(-1, len(levels)), [5, *counts]).astype(np.int16)
    np.random.default_rng(seed).shuffle(codes)
    return codes


def test_level_counts_show_the_top_levels_then_other_with_bars_from_zero() -> None:
    levels = [f"site-{number:02d}" for number in range(15)]
    counts = [1_000 - 60 * number for number in range(15)]
    chart = charts.level_counts_chart(coded(levels, counts, seed=5), levels, "site",
                                      "graph:site-levels", drawn_for=DRAWN_FOR)
    data = chart.artifact.data
    assert data["level"].tolist() == [*levels[:10], "Other (5 levels)"]
    assert data["rows"].tolist() == [*counts[:10], sum(counts[10:])]
    tree = drawn(chart)
    bars = marks(tree, "rect", "bar")
    widths = [number(bar, "width") for bar in bars]
    assert all(0.95 <= factor <= 1.05 for factor in lie_factors(widths, data["rows"].tolist()))
    zero = number(marks(tree, "line", "baseline")[0], "x1")
    assert all(number(bar, "x") == pytest.approx(zero, abs=0.01) for bar in bars)
    assert chart.artifact.n == sum(counts)
    assert "5 rows with no value" in chart.artifact.caption
    assert "Other (5 levels)" in tooltip(bars[-1])


def test_level_counts_show_every_level_when_other_would_hold_only_one() -> None:
    levels = [f"level-{number}" for number in range(11)]
    chart = charts.level_counts_chart(coded(levels, [10] * 11, seed=6), levels, "grade",
                                      "graph:grade-levels", ordered=True, drawn_for=DRAWN_FOR)
    assert chart.artifact.data["level"].tolist() == levels


def test_an_ordered_column_keeps_its_order_and_others_go_most_first() -> None:
    levels = ["low", "medium", "high"]
    codes = coded(levels, [5, 30, 12], seed=7)
    ordered = charts.level_counts_chart(codes, levels, "grade", "graph:a", ordered=True,
                                        drawn_for=DRAWN_FOR)
    by_rows = charts.level_counts_chart(codes, levels, "grade", "graph:b", drawn_for=DRAWN_FOR)
    assert ordered.artifact.data["level"].tolist() == ["low", "medium", "high"]
    assert by_rows.artifact.data["level"].tolist() == ["medium", "high", "low"]


def test_level_counts_escape_their_levels_and_keep_the_page_rules() -> None:
    levels = [HOSTILE, "plain"]
    chart = charts.level_counts_chart(coded(levels, [20, 10], seed=8), levels, HOSTILE,
                                      "graph:hostile-levels", drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


def test_level_counts_from_counts_draw_as_from_codes() -> None:
    levels = [f"site-{number:02d}" for number in range(15)]
    counts = [1_000 - 60 * number for number in range(15)]
    from_codes = charts.level_counts_chart(coded(levels, counts, seed=5), levels, "site",
                                           "graph:site-levels", drawn_for=DRAWN_FOR)
    from_counts = charts.level_counts_chart_of_counts(counts, levels, 5, "site",
                                                      "graph:site-levels", drawn_for=DRAWN_FOR)
    assert from_counts.artifact.svg == from_codes.artifact.svg
    assert from_counts.artifact.caption == from_codes.artifact.caption
    assert from_counts.artifact.n == from_codes.artifact.n
    assert from_counts.artifact.data.equals(from_codes.artifact.data)
    assert from_counts.method == from_codes.method


def test_level_counts_from_counts_keep_an_order_and_add_to_the_caption() -> None:
    chart = charts.level_counts_chart_of_counts(
        [5, 30, 12], ["low", "medium", "high"], 0, "grade", "graph:grade", ordered=True,
        added_caption="Counts from profile:columns.", drawn_for=DRAWN_FOR)
    assert chart.artifact.data["level"].tolist() == ["low", "medium", "high"]
    assert chart.artifact.caption.endswith(" Counts from profile:columns.")


def test_the_split_s_rows_by_part_count_every_row_the_left_out_last() -> None:
    chart = charts.split_parts_chart({"Training": 600, "Validation": 200, "Confirmation": 180},
                                     20, "split_left_out", "graph:split-parts",
                                     drawn_for=DRAWN_FOR)
    data = chart.artifact.data
    assert data["part"].tolist() == ["Training", "Validation", "Confirmation",
                                     "Left out of fitting and scoring"]
    assert data["rows"].tolist() == [600, 200, 180, 20]
    assert chart.artifact.n == 1_000
    lengths = [number(bar, "width") for bar in marks(drawn(chart), "rect", "bar")]
    assert all(abs(factor - 1) < 0.05 for factor in lie_factors(lengths, data["rows"].tolist()))


# --- One row of horizontal bars (build ticket 17 of report-readability-build) ----------------
# A level count's bar, a Pareto's and a forecasting method's score are one row drawn by one
# helper, `bar_row`: its name on the left, cut short with its whole name as its tooltip, and its
# bar from the frame's zero edge, its own tooltip on it; a row with no value keeps its name.


BAR_FRAME = charts.Frame(left=100.0, top=16.0, width=400.0, height=44.0, x_low=0.0,
                         x_high=10.0)


def bar_row_drawn(*args: object, **keywords: object) -> ElementTree.Element:
    """`bar_row`'s marks, parsed inside an SVG of their own."""
    marks_drawn = charts.bar_row(*args, **keywords)
    return ElementTree.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">'
                                  f'{"".join(marks_drawn)}</svg>')


def test_a_bar_row_draws_its_name_and_its_bar_from_zero_with_its_tooltip() -> None:
    tree = bar_row_drawn("north", 5.0, "north: 5 rows", 16.0, BAR_FRAME)
    (label,) = marks(tree, "{http://www.w3.org/2000/svg}text", "label")
    assert "".join(label.itertext()).startswith("north")
    assert number(label, "x") == 92.0 and label.get("text-anchor") == "end"
    (bar,) = marks(tree, "{http://www.w3.org/2000/svg}rect", "bar")
    assert (number(bar, "x"), number(bar, "y")) == (100.0, 20.0)
    assert (number(bar, "width"), number(bar, "height")) == (200.0, 14.0)
    assert bar.find("{http://www.w3.org/2000/svg}title").text == "north: 5 rows"


def test_a_bar_row_takes_its_shade_and_a_row_with_no_value_keeps_only_its_name() -> None:
    kept = bar_row_drawn("ets", 2.5, "ets", 38.0, BAR_FRAME, shade="bar kept")
    (bar,) = marks(kept, "{http://www.w3.org/2000/svg}rect", "kept")
    assert bar.get("class") == "bar kept" and number(bar, "y") == 42.0
    unscored = bar_row_drawn("stl", float("nan"), "stl", 60.0, BAR_FRAME)
    assert len(marks(unscored, "{http://www.w3.org/2000/svg}text", "label")) == 1
    assert list(unscored.iter("{http://www.w3.org/2000/svg}rect")) == []


def bars_drawn_by_bar_row(monkeypatch: pytest.MonkeyPatch, module: object,
                          draw: Callable[[], charts.Chart]) -> tuple[list[str], str]:
    """Each bar `draw`'s chart holds, and everything `bar_row` drew for it, as `module`, the
    chart's own module, calls it."""
    real = charts.bar_row
    drawn_marks: list[str] = []

    def spy(*args: object, **keywords: object) -> list[str]:
        made = real(*args, **keywords)
        drawn_marks.extend(made)
        return made

    monkeypatch.setattr(module, "bar_row", spy)
    svg = draw().artifact.svg
    return re.findall(r'<rect class="bar[^"]*".*?</rect>', svg), "".join(drawn_marks)


def test_the_level_counts_and_the_split_s_parts_draw_each_bar_with_bar_row(
        monkeypatch: pytest.MonkeyPatch) -> None:
    levels = ["north", "south", "harbour"]
    for draw in [
            lambda: charts.level_counts_chart(coded(levels, [300, 200, 100], seed=2), levels,
                                              "site", "graph:site-levels",
                                              drawn_for=DRAWN_FOR),
            lambda: charts.split_parts_chart({"Training": 600, "Validation": 200,
                                              "Confirmation": 180}, 20, "split_left_out",
                                             "graph:split-parts", drawn_for=DRAWN_FOR)]:
        bars, by_bar_row = bars_drawn_by_bar_row(monkeypatch, charts, draw)
        assert bars and all(bar in by_bar_row for bar in bars)


# --- The hexbin, with sampled points over it ------------------------------------------------


def paired(rows: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    generator = np.random.default_rng(seed)
    x = generator.gamma(2.0, 3.0, size=rows)
    y = 4.0 + 1.5 * x + generator.normal(0.0, 3.0, size=rows)
    return x, y


def test_a_hexbin_draws_one_path_per_colour_and_counts_every_row() -> None:
    x, y = paired(30_000, seed=9)
    x[:40] = np.nan
    y[30:90] = np.nan
    chart = charts.hexbin_chart(x, y, "distance_km", "minutes", "graph:minutes-distance",
                                seed=11, drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    hexagons = marks(tree, "path", "hexagons")
    steps = [element.get("class") for element in hexagons]
    assert len(steps) == len(set(steps)) >= 2
    cells = chart.artifact.data[chart.artifact.data["mark"] == "hexagon"]
    assert int(cells["rows"].sum()) == 30_000 - 90 == chart.artifact.n
    # Each path holds one closed hexagon per cell of its colour, and every cell is drawn.
    drawn_cells = sum(element.get("d").count("z") for element in hexagons)
    assert drawn_cells == len(cells)
    for element in hexagons:
        assert "rows in each hexagon" in tooltip(element)


def test_a_hexbin_s_points_are_a_stated_seeded_sample_labelled_n_of_n() -> None:
    x, y = paired(30_000, seed=12)
    x[:100] = np.nan
    chart = charts.hexbin_chart(x, y, "distance_km", "minutes", "graph:minutes-distance",
                                seed=13, drawn_for=DRAWN_FOR)
    again = charts.hexbin_chart(x, y, "distance_km", "minutes", "graph:minutes-distance",
                                seed=13, drawn_for=DRAWN_FOR)
    assert chart.artifact.svg == again.artifact.svg
    points = marks(drawn(chart), "circle", "point")
    sample = cache.stated_sample(30_000, charts.MOST_POINTS, 13)
    kept = [row for row in sample.rows if row >= 100]
    assert len(points) == len(kept)
    label = f"{len(kept):,} of 29,900 rows"
    assert label in chart.artifact.svg
    assert label in chart.artifact.caption or label in chart.method
    assert "seed 13" in chart.method
    rows = chart.artifact.data[chart.artifact.data["mark"] == "sampled point"]
    assert rows["row number"].tolist() == kept
    assert rows["distance_km"].tolist() == pytest.approx(x[kept])
    assert f"row {kept[0]:,}" in tooltip(points[0])


def test_a_short_column_is_drawn_whole_as_points_over_its_hexbin() -> None:
    x, y = paired(500, seed=14)
    chart = charts.hexbin_chart(x, y, "a", "b", "graph:short", seed=1, drawn_for=DRAWN_FOR)
    assert len(marks(drawn(chart), "circle", "point")) == 500
    assert "500 of 500 rows" in chart.artifact.svg


def test_hexbin_points_sit_where_their_values_put_them() -> None:
    x, y = paired(3_000, seed=15)
    chart = charts.hexbin_chart(x, y, "a", "b", "graph:positions", seed=2, drawn_for=DRAWN_FOR)
    points = marks(drawn(chart), "circle", "point")
    rows = chart.artifact.data[chart.artifact.data["mark"] == "sampled point"]
    xs = np.array([number(point, "cx") for point in points])
    ys = np.array([number(point, "cy") for point in points])
    # Drawn positions are a straight-line map of the values: a fit leaves nothing over.
    for drawn_at, values in ((xs, rows["a"].to_numpy()), (ys, rows["b"].to_numpy())):
        slope, intercept = np.polyfit(values, drawn_at, 1)
        assert np.max(np.abs(drawn_at - (slope * values + intercept))) < 0.06


def hexbin_peak(folder: Path, rows: int) -> int:
    """The most memory Python held while drawing the hexbin of two memmapped columns of
    `rows` rows."""
    x, y = paired(rows, seed=16)
    x_column = memmapped(folder, f"x{rows}", x)
    y_column = memmapped(folder, f"y{rows}", y)
    del x, y
    tracemalloc.start()
    chart = charts.hexbin_chart(x_column, y_column, "x", "y", "graph:big", seed=3,
                                drawn_for=DRAWN_FOR)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert chart.artifact.n == rows
    return peak


def test_a_hexbin_reads_a_memmapped_column_a_slice_at_a_time(tmp_path: Path) -> None:
    smaller = hexbin_peak(tmp_path, 250_000)
    larger = hexbin_peak(tmp_path, 1_000_000)
    # Four times the rows holds about the same memory, and well under the two columns' 16 MB.
    assert larger < 1.25 * smaller
    assert larger < 0.25 * 16_000_000


def test_a_hexbin_keeps_the_page_rules_and_escapes_its_names() -> None:
    x, y = paired(2_000, seed=17)
    chart = charts.hexbin_chart(x, y, HOSTILE, "minutes", "graph:hostile-hex", seed=4,
                                drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- Quantile bands -------------------------------------------------------------------------


def test_quantile_bands_give_each_bin_its_exact_p5_median_and_p95_with_n() -> None:
    x, y = paired(40_000, seed=18)
    y[:25] = np.nan
    chart = charts.quantile_bands_chart(x, y, "distance_km", "minutes", "graph:bands",
                                        drawn_for=DRAWN_FOR)
    data = chart.artifact.data
    assert len(data) == charts.QUANTILE_BINS
    assert int(data["rows"].sum()) == 40_000 - 25 == chart.artifact.n
    present = ~np.isnan(y)
    for position, row in enumerate(data.itertuples(index=False)):
        inside = present & (x >= row[0]) & (x < row[1])
        if position == len(data) - 1:
            # The last bin takes its top edge too.
            inside |= present & (x == row[1])
        expected = cache.exact_quantiles(y[inside], [0.05, 0.5, 0.95])
        assert row[2] == int(inside.sum())
        assert [row[3], row[4], row[5]] == pytest.approx(expected)
    bands = marks(drawn(chart), "rect", "band")
    assert len(bands) == charts.QUANTILE_BINS
    assert all("rows" in tooltip(band) and "median" in tooltip(band) for band in bands)
    assert "5th to the 95th percentile" in chart.artifact.caption


def test_quantile_band_heights_are_their_spread_drawn_to_scale() -> None:
    x, y = paired(10_000, seed=19)
    chart = charts.quantile_bands_chart(x, y, "a", "b", "graph:band-scale", drawn_for=DRAWN_FOR)
    bands = marks(drawn(chart), "rect", "band")
    spreads = (chart.artifact.data["95th percentile of b"]
               - chart.artifact.data["5th percentile of b"]).tolist()
    heights = [number(band, "height") for band in bands]
    assert all(0.95 <= factor <= 1.05 for factor in lie_factors(heights, spreads))


def test_quantile_bands_keep_the_page_rules_and_escape_their_names() -> None:
    x, y = paired(1_000, seed=20)
    chart = charts.quantile_bands_chart(x, y, HOSTILE, "b", "graph:hostile-bands",
                                        drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- Box plots per level --------------------------------------------------------------------


def test_box_plots_per_level_give_each_its_quartiles_and_tukey_whiskers() -> None:
    generator = np.random.default_rng(21)
    levels = [f"site-{number:02d}" for number in range(13)]
    codes = generator.integers(0, 13, size=20_000).astype(np.int16)
    codes[:30] = -1
    values = generator.lognormal(1.0 + codes / 20, 0.5)
    values[30:50] = np.nan
    chart = charts.box_plot_chart(values, codes, levels, "minutes", "site", "graph:boxes",
                                  drawn_for=DRAWN_FOR)
    data = chart.artifact.data
    assert len(data) == charts.MOST_LEVELS + 1
    assert data["level"].iloc[-1] == "Other (3 levels)"
    assert int(data["rows"].sum()) == 20_000 - 50 == chart.artifact.n
    first = data.iloc[0]
    level_code = levels.index(first["level"])
    group = values[(codes == level_code) & ~np.isnan(values)]
    lower, middle, upper = cache.exact_quantiles(group, [0.25, 0.5, 0.75])
    assert [first["lower quartile"], first["median"], first["upper quartile"]] == \
        pytest.approx([lower, middle, upper])
    reach = 1.5 * (upper - lower)
    assert first["lower whisker"] == pytest.approx(group[group >= lower - reach].min())
    assert first["upper whisker"] == pytest.approx(group[group <= upper + reach].max())
    beyond = int(((group < lower - reach) | (group > upper + reach)).sum())
    assert first["rows beyond the whiskers"] == beyond
    boxes = marks(drawn(chart), "rect", "box")
    assert len(boxes) == len(data)
    assert all("median" in tooltip(box) for box in boxes)


def test_a_box_is_drawn_where_its_quartiles_are() -> None:
    generator = np.random.default_rng(22)
    levels = ["a", "b", "c"]
    codes = generator.integers(0, 3, size=3_000).astype(np.int8)
    values = generator.normal(10 * codes, 2.0)
    chart = charts.box_plot_chart(values, codes, levels, "v", "group", "graph:box-scale",
                                  drawn_for=DRAWN_FOR)
    boxes = marks(drawn(chart), "rect", "box")
    spreads = (chart.artifact.data["upper quartile"]
               - chart.artifact.data["lower quartile"]).tolist()
    widths = [number(box, "width") for box in boxes]
    assert all(0.95 <= factor <= 1.05 for factor in lie_factors(widths, spreads))
    lefts = np.array([number(box, "x") for box in boxes])
    slope, intercept = np.polyfit(chart.artifact.data["lower quartile"], lefts, 1)
    assert np.max(np.abs(lefts - (slope * chart.artifact.data["lower quartile"]
                                  + intercept))) < 0.06


def test_box_plots_keep_the_page_rules_and_escape_their_levels() -> None:
    generator = np.random.default_rng(23)
    codes = generator.integers(0, 2, size=500).astype(np.int8)
    chart = charts.box_plot_chart(generator.normal(size=500), codes, [HOSTILE, "b"], HOSTILE,
                                  HOSTILE, "graph:hostile-boxes", drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- The Q–Q plot ---------------------------------------------------------------------------


def test_a_q_q_plot_draws_the_fit_s_hundred_points_and_the_line_they_would_lie_on() -> None:
    values = skewed(5_000, seed=24)
    fits = fits_of(values, "numeric", seed=5)
    fit = next(fit for fit in fits.fits if fit.distribution == "lognormal")
    chart = charts.qq_chart(fit, fits.sample, "distance_km", "graph:qq-distance-lognormal",
                            drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    points = marks(tree, "circle", "point")
    assert len(points) == 100
    data = chart.artifact.data
    assert data["fitted quantile"].tolist() == pytest.approx(fit.qq_fitted)
    assert data["observed quantile"].tolist() == pytest.approx(fit.qq_observed)
    xs = np.array([number(point, "cx") for point in points])
    ys = np.array([number(point, "cy") for point in points])
    # One scale on both axes, so the dashed line is the diagonal y = x.
    x_slope = np.polyfit(fit.qq_fitted, xs, 1)[0]
    y_slope = np.polyfit(fit.qq_observed, ys, 1)[0]
    assert y_slope == pytest.approx(-x_slope, rel=1e-3)
    line = marks(tree, "line", "identity")[0]
    assert (number(line, "y2") - number(line, "y1")) == pytest.approx(
        -(number(line, "x2") - number(line, "x1")), rel=1e-3)
    assert chart.artifact.n == fit.n
    assert "lognormal" in chart.artifact.title
    assert f"{fits.sample.size:,} of {fits.sample.population:,} rows (every row)" in \
        chart.method
    # Every row was fitted, so there is no seed to state.
    assert "seed" not in chart.method
    assert "observed" in tooltip(points[0])


def test_a_q_q_plot_on_a_sample_states_its_size_and_seed() -> None:
    fits = fits_of(skewed(500, seed=26), "numeric", seed=6)
    sample = cache.stated_sample(2_000, 500, seed=6)
    chart = charts.qq_chart(fits.fits[0], sample, "distance_km", "graph:qq-sampled",
                            drawn_for=DRAWN_FOR)
    assert "500 of 2,000 rows (simple random sample" in chart.method
    assert "seed 6" in chart.method


def test_a_q_q_plot_keeps_the_page_rules_and_escapes_its_column() -> None:
    fits = fits_of(skewed(500, seed=25), "numeric", seed=6)
    chart = charts.qq_chart(fits.fits[0], fits.sample, HOSTILE, "graph:qq-hostile",
                            drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- The raw view beside the transformed one ------------------------------------------------


def test_the_raw_view_sits_beside_the_transformed_one_each_from_zero() -> None:
    raw = skewed(20_000, seed=26)
    chart = charts.raw_and_transformed_chart(raw, np.log(raw), "distance_km",
                                             "distance_km_log", "the log",
                                             "graph:distance-raw-and-log", drawn_for=DRAWN_FOR)
    data = chart.artifact.data
    assert data["column"].unique().tolist() == ["distance_km", "distance_km_log"]
    tree = drawn(chart)
    for view, values in (("distance_km", raw), ("distance_km_log", np.log(raw))):
        histogram = cache.histogram_of(values)
        assert data[data["column"] == view]["rows"].tolist() == histogram.counts.tolist()
    bars = marks(tree, "rect", "bar")
    assert len(bars) == len(data)
    # Each panel has its own count axis, so each is honest on its own scale.
    for view in ("distance_km", "distance_km_log"):
        panel = [bar for bar, row_view in zip(bars, data["column"], strict=True)
                 if row_view == view]
        heights = [number(bar, "height") for bar in panel]
        counts = data[data["column"] == view]["rows"].tolist()
        assert all(0.95 <= factor <= 1.05 for factor in lie_factors(heights, counts))
    assert len(marks(tree, "line", "baseline")) == 2
    assert "the log" in chart.artifact.caption


def test_raw_and_transformed_is_only_for_a_transformed_predictor() -> None:
    raw = skewed(100, seed=27)
    with pytest.raises(ValueError, match="transformed Predictor"):
        charts.raw_and_transformed_chart(raw, raw, "distance_km", "distance_km", "none",
                                         "graph:same", drawn_for=DRAWN_FOR)


def test_raw_and_transformed_keeps_the_page_rules_and_escapes_its_names() -> None:
    raw = skewed(1_000, seed=28)
    chart = charts.raw_and_transformed_chart(raw, np.sqrt(raw), HOSTILE, "b", HOSTILE,
                                             "graph:hostile-raw", drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- The association heatmap ----------------------------------------------------------------


def association_columns(seed: int) -> dict[str, pd.Series]:
    generator = np.random.default_rng(seed)
    distance = generator.gamma(2.0, 3.0, size=3_000)
    minutes = 5 + 2 * distance + generator.normal(0, 4, size=3_000)
    rating = 10 - 0.5 * distance + generator.normal(0, 2, size=3_000)
    site = pd.Series(pd.Categorical.from_codes(generator.integers(0, 3, size=3_000),
                                               ["north", "south", "harbour"]))
    return {"distance": pd.Series(distance), "minutes": pd.Series(minutes),
            "rating": pd.Series(rating), "site": site}


def test_the_heatmap_shades_each_cell_by_size_with_its_measure_and_sign_in_text() -> None:
    matrix = association_matrix(association_columns(seed=29), seed=7, level=0.95)
    chart = charts.association_heatmap_chart(matrix, "graph:associations", drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    cells = marks(tree, "rect", "cell")
    # Four columns: every pair drawn twice, once each side of the diagonal.
    assert len(cells) == 12
    for cell in cells:
        text = tooltip(cell)
        pair = matrix[(matrix["first"] + " and " + matrix["second"]).map(text.startswith)
                      | (matrix["second"] + " and " + matrix["first"]).map(text.startswith)]
        shown = pair.iloc[0]
        assert shown["measure"] in text
        step = min(charts.SCALE_STEPS, 1 + math.floor(abs(shown["estimate"])
                                                     * charts.SCALE_STEPS))
        assert charts.scale_class_of(step) in cell.get("class").split()
    labels = [element.text for element in marks(tree, "text", "cell-value")]
    distance_rating = matrix[(matrix["first"] == "distance") & (matrix["second"] == "rating")]
    negative = distance_rating.iloc[0]["estimate"]
    assert negative < 0
    # Two places, written as every number a person reads is (0.4, never 0.40).
    assert f"−{page.number_text(round(abs(negative), 2))}" in labels
    assert any(label.startswith("+") for label in labels)
    assert len(marks(tree, "rect", "diagonal")) == 4
    pd.testing.assert_frame_equal(chart.artifact.data, matrix)


def test_heatmap_text_on_a_dark_cell_takes_the_light_text_colour() -> None:
    matrix = association_matrix(association_columns(seed=30), seed=8, level=0.95)
    chart = charts.association_heatmap_chart(matrix, "graph:dark-cells", drawn_for=DRAWN_FOR)
    tree = drawn(chart)
    values = marks(tree, "text", "cell-value")
    measures = marks(tree, "text", "cell-measure")
    cells = marks(tree, "rect", "cell")
    for cell, value, measure in zip(cells, values, measures, strict=True):
        dark = any(charts.scale_class_of(step) in cell.get("class").split()
                   for step in charts.DARK_STEPS)
        for text in (value, measure):
            assert ("on-dark" in text.get("class").split()) == dark


def test_an_unmeasured_pair_is_drawn_blank_with_its_note() -> None:
    matrix = pd.DataFrame(
        [["a", "b", "Pearson r", math.nan, math.nan, math.nan, "Fisher's z", 2,
          "too few rows"]], columns=["first", "second", "measure", "estimate", "low", "high",
                                     "interval method", "n", "note"])
    chart = charts.association_heatmap_chart(matrix, "graph:unmeasured", drawn_for=DRAWN_FOR)
    cells = marks(drawn(chart), "rect", "cell")
    assert all("unmeasured" in cell.get("class").split() for cell in cells)
    assert all("too few rows" in tooltip(cell) for cell in cells)


def test_the_heatmap_keeps_the_page_rules_and_escapes_its_names() -> None:
    columns = association_columns(seed=31)
    columns[HOSTILE] = columns.pop("rating")
    chart = charts.association_heatmap_chart(association_matrix(columns, seed=9, level=0.95),
                                             "graph:hostile-heatmap", drawn_for=DRAWN_FOR)
    check_the_page_rules(chart)
    check_escaped(chart)


# --- Every kind -------------------------------------------------------------------------------


def test_the_module_s_css_names_only_colour_tokens() -> None:
    assert page.problems_in_css("".join(charts.CSS)) == []
    for name in re.findall(r"var\(--([\w-]+)\)", "".join(charts.CSS)):
        assert name in page.COLOURS


def test_the_graphs_write_numbers_and_minus_signs_as_the_page_does() -> None:
    # One format for every number a person reads, `text.number_text`, and its true minus: the
    # graphs keep no copy of their own, nor a formatter beside it.
    assert charts.number_text is number_text
    assert charts._measure_value_text(-0.4, signed=True) == f"{MINUS}0.4"
    assert not hasattr(charts, "_tick_text")


def test_a_tiny_heatmap_effect_has_no_extra_sign_before_the_bound() -> None:
    assert charts._measure_value_text(0.0008, signed=True) == "below 0.001"
    assert charts._measure_value_text(-0.0008, signed=True) == "above −0.001"
    matrix = pd.DataFrame([{"first": "time", "second": "cost", "measure": "Spearman rho",
                            "estimate": -0.0008, "low": -0.1, "high": 0.1,
                            "n": 100, "note": ""}])
    chart = charts.association_heatmap_chart(matrix, "graph:associations", drawn_for=DRAWN_FOR)
    for cell in marks(drawn(chart), "rect", "cell"):
        assert f"Spearman rho {MINUS}0.0008, 95% interval" in tooltip(cell)


# --- What a Source line counts ----------------------------------------------------------------


def values_with_missing() -> np.ndarray:
    """48,210 order values and 312 missing ones."""
    values = np.random.default_rng(20).lognormal(3.0, 0.5, size=48_522)
    values[::3][:312] = np.nan
    return values


@pytest.mark.parametrize("noun", ["orders", "rows"])
def test_a_source_line_says_what_it_drew_and_why_rows_were_left_out(noun: str) -> None:
    drawn_for = dataclasses.replace(DRAWN_FOR, rows_noun=noun)
    chart = charts.histogram_chart(values_with_missing(), "order_value",
                                   "graph:order_value-histogram", drawn_for=drawn_for)
    assert (f"drawn from 48,210 {noun}; 312 left out (missing order_value)"
            in chart.source_line)


# --- The run's confidence level ---------------------------------------------------------------


def test_a_heatmap_s_intervals_name_the_run_s_level_and_no_other() -> None:
    matrix = association_matrix(association_columns(seed=29), seed=7, level=0.99)
    at_99 = dataclasses.replace(DRAWN_FOR, level=0.99)
    chart = charts.association_heatmap_chart(matrix, "graph:associations", drawn_for=at_99)
    written = " ".join([chart.artifact.caption, chart.artifact.svg or "", chart.method,
                        chart.data_table])
    assert "99% interval" in written
    assert "95%" not in written


# --- A heatmap of two categories --------------------------------------------------------------


def two_categories(seed: int = 4) -> tuple[pd.Series, pd.Series]:
    """`site` and `channel` of 600 orders, as the Clean dataset opens two categories, each
    pair of levels with a known count of rows, and 6 rows missing their channel."""
    sites = ["north", "south", "harbour"]
    channels = ["web", "phone"]
    counts = [[200, 100], [150, 50], [60, 34]]
    site_codes = np.repeat([0, 0, 1, 1, 2, 2], [count for row in counts for count in row])
    channel_codes = np.tile([0, 1], 3).repeat([count for row in counts for count in row])
    channel_codes[-6:] = -1
    order = np.random.default_rng(seed).permutation(site_codes.size)
    return (pd.Series(pd.Categorical.from_codes(site_codes[order], sites), name="site"),
            pd.Series(pd.Categorical.from_codes(channel_codes[order], channels),
                      name="channel"))


def test_a_two_category_heatmap_counts_the_rows_at_each_pair_of_levels() -> None:
    site, channel = two_categories()

    chart = charts.two_category_heatmap_chart(site, channel, "graph:heatmap-site-by-channel",
                                              drawn_for=DRAWN_FOR)

    data = chart.artifact.data
    counted = {(row["site"], row["channel"]): row["rows"] for row in data.to_dict("records")}
    assert counted[("north", "web")] == 200 and counted[("south", "phone")] == 50
    assert counted[("harbour", "phone")] == 28
    assert int(data["rows"].sum()) == 588


def test_a_two_category_heatmap_keeps_the_page_rules_and_says_the_rows_left_out() -> None:
    site, channel = two_categories()

    chart = charts.two_category_heatmap_chart(site, channel, "graph:heatmap-site-by-channel",
                                              drawn_for=DRAWN_FOR)

    check_the_page_rules(chart)
    assert " by " in chart.artifact.title
    assert "drawn from 588 rows; 6 left out (missing site or channel)" in chart.source_line
    assert (chart.y_title, chart.x_title) == ("site", "channel")


def test_a_two_category_heatmap_shows_its_levels_escaped() -> None:
    site, channel = two_categories()
    hostile = pd.Series(site.cat.rename_categories({"north": HOSTILE}), name="site")

    check_escaped(charts.two_category_heatmap_chart(hostile, channel, "graph:heatmap-site",
                                                    drawn_for=DRAWN_FOR))
