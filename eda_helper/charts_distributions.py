"""The Toolbox's own SVG graphs of distributions, drawn in Python so a Report reads with scripts
off: histograms, the rows at each level of a category, the Split's rows by part, a hexbin of
two measures with sampled dots over it, quantile bands, box plots per level, the Q–Q plot, a
measure's raw view beside its transformed one, the association heatmap and the heatmap of two
categories.

Each function takes a `DrawnFor`, what the graph is drawn for (the run, its data, the step
that draws it and each Target's units), and returns a `Chart`: its Artifact (id, title,
caption, n, the table it draws for the Data packet's CSV file, and its SVG), the method its
caption states, the HTML table of its data for the figure's closed section, the CSS pieces
its classes name, its axis titles, its series and legend, and its Source line. A page takes
`CSS`, every piece once, after the page module's; `artifacts.write_artifact` takes a chart's
own `css` as its `graph_css`, so the standalone SVG file draws as the Report does. A Report
shows a chart as a figure with `report_figures.add_figure`.

What every graph keeps:

- **Its own text.** A title, "Y by X" or "Y by X, by G"; both axis titles, a Target's with
  its units ("minutes, in minutes"); a legend wherever it draws two series or more; and its
  Source line (`records.source_line_text`: the run, the data by version, the columns, the
  rows drawn and left out, the step that drew it, its Artifact id), which its SVG holds as
  its `<desc>` and its figure writes under it.

- **Marks where the data puts them.** Bars start at zero and their lengths keep the data's
  proportions (a lie factor of 1); a position is a straight-line map of its value. A count
  axis always starts at zero.
- **Its sizes stated.** The caption or method states the bins, the sample and n, and how many
  rows were left out and why.
- **Readable without colour or a mouse.** The graph is `role="img"`, named by its figure's
  caption through `aria-labelledby`; its data table holds every number it draws; each bar, box,
  band and dot has a native tooltip (an SVG `<title>`), and so does each colour of a hexbin.
- **The page rules.** Colours only through the page module's tokens, by class; no `style=`;
  every text from the data escaped by `page.escaped_text`; nothing loaded from outside.

Memory: a histogram and a hexbin count a slice of rows at a time; a histogram's quartiles, and
the quantiles of bands and box plots, are exact, so each holds one copy of the measure's
present values while it works (`cache.exact_quantiles`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .cache import (MOST_BINS, SLICE_ROWS, Histogram, exact_quantiles, histogram_of,
                    rows_per_level, stated_sample)
from . import page
from .page import caption_id_of, escaped_text
from .records import ArtifactData, Sample, SourceLine, source_line_text
from .report_claims import estimate_and_interval_texts
from .suite_distributions import QQ_PROBABILITIES, Fit
from .text import TINY_NUMBER, number_text, percent_text
from .wording import count_of, level_words

# Every graph is drawn this wide, in px: the page shows it at most this wide, so its text
# shows at the size its CSS gives.
WIDTH = 560
# About how wide one character of the graphs' 11 px text is, to lay out labels by, and one of
# an axis's 12 px title.
CHARACTER_WIDTH = 6.2
AXIS_TITLE_CHARACTER_WIDTH = 6.8
# Where a graph whose rows are labelled by name (a level, a Segment, a model) writes its
# axis title up its left side, in px from the left, and the room that title takes.
SIDE_TITLE_X = 14
SIDE_TITLE_ROOM = 20
# The most characters of a level's or a column's name a label shows; a longer name is cut
# with "…", and its tooltip and the data table give it whole.
LONGEST_LABEL = 24
# How high one row of horizontal bars is, in px, as `bar_row` draws it: its bar 8 px less.
BAR_ROW_HEIGHT = 22
# A category shows this many levels, those with the most rows, and counts the rest together as
# "Other", unless the rest is one level, which is then shown too.
MOST_LEVELS = 10
# About how many sampled rows a hexbin draws as dots over its hexagons.
MOST_POINTS = 2_000
# Quantile bands cut their x column into this many bins of about equal rows.
QUANTILE_BINS = 20
# A hexagon's radius, centre to corner, in px.
HEX_RADIUS = 7.0
# How many rows a hexbin reads at once: finding a row's hexagon makes about fifteen arrays a
# slice long, so its slice is a tenth of SLICE_ROWS, about 1 MB in all.
HEXAGON_SLICE_ROWS = SLICE_ROWS // 10
SQUARE_ROOT_OF_3 = math.sqrt(3.0)
# A scale's colour steps, the page module's scale tokens, step 1 the lightest; text on the
# darkest three takes the light text colour.
SCALE_STEPS = 7
DARK_STEPS = (5, 6, 7)
# Tukey's whiskers reach this many interquartile ranges beyond the box.
WHISKER_REACH = 1.5
# The heatmap's short name for each association measure, and the words its key gives it.
MEASURE_WORDS = {
    "Pearson r": ("r", "Pearson's r, how closely two numbers follow a straight line "
                       "(\u22121 to 1)"),
    "Spearman rho": ("ρ", "Spearman's rho, how closely two columns rise or fall together in "
                          "order (\u22121 to 1)"),
    "point-biserial r": ("r pb", "point-biserial r, Pearson's r of a number against a yes/no "
                                 "column (\u22121 to 1)"),
    "correlation ratio eta, bias-corrected": (
        "η", "the correlation ratio eta, the square root of the share of a number's spread "
             "that goes with a category's levels beyond what chance alone puts there (0 to 1)"),
    "Cramér's V, bias-corrected": ("V", "Cramér's V, how strongly two categories go together "
                                        "(0 to 1)"),
}
# The measures that have a sign.
SIGNED_MEASURES = ("Pearson r", "Spearman rho", "point-biserial r")

# --- The CSS pieces -------------------------------------------------------------------------

# Every graph's frame: its text, grid, axes, the zero line, the scale's steps and a legend's
# swatches.
FRAME_CSS = """\
.chart{font-family:system-ui,sans-serif}
.chart text{fill:var(--text-muted);font-size:11px}
.chart text.axis-title,.chart text.label{fill:var(--text);font-size:12px}
.chart text.heading{fill:var(--text);font-size:12px;font-weight:600}
.chart .grid{stroke:var(--grid);stroke-width:1}
.chart .axis{stroke:var(--axis);stroke-width:1}
.chart .baseline{stroke:var(--reference);stroke-width:1.5}
.chart .swatch{stroke:var(--rule);stroke-width:.5}
.chart .scale-1{fill:var(--scale-1)} .chart .scale-2{fill:var(--scale-2)}
.chart .scale-3{fill:var(--scale-3)} .chart .scale-4{fill:var(--scale-4)}
.chart .scale-5{fill:var(--scale-5)} .chart .scale-6{fill:var(--scale-6)}
.chart .scale-7{fill:var(--scale-7)}
.chart text.on-dark{fill:var(--text-on-dark)} .chart text.on-light{fill:var(--text)}"""
# Bars: a histogram's, a category's level counts, and the raw and transformed views.
BARS_CSS = """\
.chart .bar{fill:var(--series-1)} .chart .bar:hover{opacity:.7}"""
HEXBIN_CSS = """\
.hexbin .hexagons:hover{opacity:.85}
.hexbin .point{fill:var(--surface);stroke:var(--reference);stroke-width:.6;opacity:.6}
.hexbin .point:hover{stroke-width:2;opacity:1}"""
QUANTILE_BANDS_CSS = """\
.quantile-bands .band{fill:var(--band)} .quantile-bands .band:hover{opacity:.7}
.quantile-bands .median{stroke:var(--series-1);stroke-width:2.5}"""
BOX_PLOT_CSS = """\
.box-plot .box{fill:var(--band);stroke:var(--reference);stroke-width:1}
.box-plot .box:hover{opacity:.7}
.box-plot .whisker{stroke:var(--reference);stroke-width:1}
.box-plot .median{stroke:var(--series-1);stroke-width:3}
.box-plot .extreme{fill:var(--surface);stroke:var(--reference);stroke-width:1}"""
QQ_CSS = """\
.qq .point{fill:var(--series-1)} .qq .point:hover{opacity:.6}
.qq .identity{stroke:var(--reference);stroke-width:1;stroke-dasharray:5 4}"""
# The heatmap is drawn at its own size, as wide as its columns need, never stretched.
HEATMAP_CSS = """\
svg.chart.association-heatmap{width:auto;max-width:100%}
.association-heatmap .diagonal,.association-heatmap .unmeasured{fill:var(--greyed-fill)}
.association-heatmap .cell:hover{opacity:.8}"""
# The heatmap of two categories, drawn at its own size too; a pair with no rows is greyed.
CATEGORY_HEATMAP_CSS = """svg.chart.category-heatmap{width:auto;max-width:100%}
.category-heatmap .empty{fill:var(--greyed-fill)}
.category-heatmap .cell:hover{opacity:.8}"""
# Every piece, each once, in the order a page takes them.
CSS = [FRAME_CSS, BARS_CSS, HEXBIN_CSS, QUANTILE_BANDS_CSS, BOX_PLOT_CSS, QQ_CSS, HEATMAP_CSS,
       CATEGORY_HEATMAP_CSS]


@dataclass(frozen=True, kw_only=True)
class DrawnFor:
    """What a graph is drawn for, which its Source line and axis titles say. `run` is the
    run's folder, such as `run-explore-orders-2`; `datasets` the data the run read, each by
    its version (`clean-orders-3`), or a prepare run's Raw data; `made_by` the step that drew
    it, by name, such as `distributions`, or `records.GRAPH_REQUEST` for a graph a person asked
    for; `units` each Target's units, by its column, where the Objective names them, for an
    axis that draws the Target; `level` the run's confidence level, which every interval it
    draws is made at and its caption and tooltips name; `rows_noun` what its Source line counts
    the rows it drew as, plural: "rows", or a Unit's noun, such as "orders", where each row is
    one Unit. `tests` names the test and its Test ledger row for each tested claim drawn."""

    run: str
    datasets: list[str]
    made_by: str
    units: dict[str, str]
    level: float
    rows_noun: str = "rows"
    tests: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, kw_only=True)
class Chart:
    """A graph drawn for a page, with everything a graph can't be shown without.

    `artifact` is its Artifact: id, title ("Y by X" or "Y by X, by G"), caption, n, the table it
    draws (its Data packet CSV file) and its SVG. `method` is what its caption states of how it
    was drawn, such as its bins or its sample, for `page.figure`; `data_table` is the HTML table
    of its data, for the figure's closed section, or "" where the figure makes it from
    `artifact`'s data only when a page shows it (`report_figures.figure_preview`); `css` are the
    pieces of `CSS` its classes name, for its standalone SVG file. `x_title` and `y_title` are
    its axes' titles, across and up, a Target's with its units; `y_title` is empty only for a
    diagram with nothing measured up its side, the Causal graph. `series` names each series it
    draws (panels side by side, each under its own heading, are one series), and `legend` what
    its legend names, empty where it draws one series. `source_line` is where it came from
    (`records.source_line_text`), which its SVG holds as its `<desc>`;
    `report_figures.add_figure` refuses a chart with none, or with two series or more and no
    legend. `inline_svg` can shorten repeated tooltip wording in the page while retaining the
    full SVG in the packet."""

    artifact: ArtifactData
    method: str
    data_table: str
    css: list[str]
    x_title: str
    y_title: str
    series: list[str]
    legend: list[str]
    source_line: str
    inline_svg: str | None = None


def axis_title_of(column: str, drawn_for: DrawnFor) -> str:
    """`column` as an axis titles it: with its units where it is a Target the Objective gives
    units, "minutes, in minutes"; else its name alone."""
    return in_units_of(column, column, drawn_for)


def in_units_of(title: str, column: str, drawn_for: DrawnFor) -> str:
    """An axis title, `title`, that draws `column`'s values (or a statistic of them, in the
    same units): with `column`'s units after it where the Objective gives them, "mean, in
    minutes"; else `title` alone."""
    if column in drawn_for.units:
        return f"{title}, in {drawn_for.units[column]}"
    return title


def source_line_of(drawn_for: DrawnFor, columns: list[str], rows_drawn: int | None,
                   rows_left_out: int, artifact_id: str, *, left_out_because: str = "") -> str:
    """The Source line of the graph `artifact_id`, drawn for `drawn_for` from `columns`, with
    the rows it drew (None for a diagram that draws none) and those it left out, as
    `records.source_line_text` writes it. Rows are
    left out for a missing value of `columns` unless `left_out_because` says otherwise."""
    because = left_out_because or f"missing {' or '.join(columns)}"
    test, ledger_id = None, None
    if drawn_for.tests:
        test, ledger_id = drawn_for.tests[0]
    source = source_line_text(SourceLine(run=drawn_for.run, datasets=drawn_for.datasets,
                                        columns=columns, rows_drawn=rows_drawn,
                                        rows_noun=drawn_for.rows_noun,
                                        rows_left_out=rows_left_out, left_out_because=because,
                                        made_by=drawn_for.made_by, artifact_id=artifact_id,
                                        test=test, ledger_id=ledger_id))
    if len(drawn_for.tests) > 1:
        other_tests = "; ".join(f"{method}, Test ledger row {row}"
                              for method, row in drawn_for.tests[1:])
        source = f"{source} Other tests drawn here: {other_tests}."
    return source


# --- Histograms -------------------------------------------------------------------------------


def histogram_chart(values: np.ndarray, column: str, artifact_id: str, *,
                    drawn_for: DrawnFor) -> Chart:
    """The histogram of the measure `values`, named `column`: `cache.histogram_of`'s bins
    (fixed edges, Freedman–Diaconis, at most 100, counted a slice of rows at a time), each
    bar from zero. `values` may be a cached column's memmap. `histogram_chart_of` draws the
    same from bins already counted."""
    return histogram_chart_of(histogram_of(values), len(values), column, artifact_id,
                              drawn_for=drawn_for)


def histogram_chart_of(histogram: Histogram, rows: int, column: str, artifact_id: str, *,
                       drawn_for: DrawnFor, x_title: str = "",
                       added_caption: str = "") -> Chart:
    """The histogram of the column `column`, drawn as `histogram_chart` draws it, from
    `histogram`, bins `cache.histogram_of` counted, such as those a step kept in an Artifact;
    `rows` are the rows its values came from, so the caption and Source line say how many had
    no value. `x_title` names what the bins measure where it isn't `column` itself, such as
    "days since 2024-01-01" for a date; `added_caption` ends the caption, such as a sentence
    on where the bins were read from."""
    if x_title == "":
        x_title = axis_title_of(column, drawn_for)
    title = f"Rows by {column}"
    source = source_line_of(drawn_for, [column], histogram.n, rows - histogram.n, artifact_id)
    height = 300
    parts = [svg_start("histogram", WIDTH, height, artifact_id, title, source)]
    parts += _histogram_marks(histogram, _frame_at(64, 16, WIDTH - 80, height - 68), x_title)
    parts.append("</svg>")
    caption = (f"Each bar counts the rows whose {column} falls in its bin; bars start at "
               f"zero. {left_out_sentence(rows - histogram.n, 'with no value')}")
    if added_caption:
        caption = f"{caption} {added_caption}"
    data = _histogram_table(histogram)
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=histogram.n, data=data, svg="".join(parts))
    return Chart(artifact=artifact, method=_bins_method(histogram),
                 data_table=page.data_table(data), css=[FRAME_CSS, BARS_CSS], x_title=x_title,
                 y_title="rows", series=[column], legend=[], source_line=source)


def raw_and_transformed_chart(raw_values: np.ndarray, transformed_values: np.ndarray,
                              raw_column: str, transformed_column: str, transform: str,
                              artifact_id: str, *, drawn_for: DrawnFor) -> Chart:
    """A transformed Predictor's raw view beside its transformed one: the histogram of
    `raw_column` as it was on the left, and of `transformed_column`, the new column `transform`
    made from it (such as "the log"), on the right, each on its own bins and its own count axis
    from zero.

    Drawn only for a transformed Predictor, whose transform made a new column beside its raw
    one: the same column on both sides is a ValueError, a bug in the step that asked."""
    if raw_column == transformed_column:
        raise ValueError(f"{raw_column} is on both sides: the raw view sits beside the "
                         "transformed one only for a transformed Predictor, whose transform "
                         "made a new column beside it.")
    raw = histogram_of(raw_values)
    transformed = histogram_of(transformed_values)
    title = f"Rows by {raw_column}, before and after {transform}"
    raw_left_out = len(raw_values) - raw.n
    transformed_left_out = len(transformed_values) - transformed.n
    source = source_line_of(drawn_for, [raw_column, transformed_column], raw.n, raw_left_out,
                            artifact_id)
    height = 336
    half = WIDTH / 2
    parts = [svg_start("raw-and-transformed", WIDTH, height, artifact_id, title, source)]
    for offset, histogram, name, heading in ((0.0, raw, raw_column, "As it was"),
                                             (half, transformed, transformed_column,
                                              f"After {transform}")):
        parts.append(text_mark(offset + 8, 14, cut_text(heading, 2 * LONGEST_LABEL - 8),
                               "heading"))
        parts.append(text_mark(offset + 8, 30,
                               f"{cut_text(name)}, n = {number_text(histogram.n)}"))
        parts += _histogram_marks(histogram, _frame_at(offset + 56, 46, half - 70, height - 98),
                                  axis_title_of(name, drawn_for))
    parts.append("</svg>")
    left_out = (f"Left, {left_out_sentence(raw_left_out, 'with no value')} Right, "
                f"{left_out_sentence(transformed_left_out, 'with no value')}")
    if raw_left_out == transformed_left_out:
        left_out = f"On each side, {left_out_sentence(raw_left_out, 'with no value')}"
    caption = (f"Left, {raw_column} as it was; right, {transformed_column}, after "
               f"{transform}. Each bar counts the rows in its bin, on its own side's scale; "
               f"bars start at zero. {left_out}")
    data = pd.concat([_histogram_table(raw).assign(column=raw_column),
                      _histogram_table(transformed).assign(column=transformed_column)],
                     ignore_index=True)[["column", "bin start", "bin end", "rows"]]
    method = f"Left, {_bins_method(raw)}; right, {_bins_method(transformed)}"
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=raw.n, data=data, svg="".join(parts))
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, BARS_CSS],
                 x_title=f"{axis_title_of(raw_column, drawn_for)}, then {transformed_column}",
                 y_title="rows", series=[raw_column], legend=[], source_line=source)


def _histogram_marks(histogram: Histogram, place: Frame, x_title: str) -> list[str]:
    """A histogram drawn at `place` (the plot's place; its values are set here): a count axis
    from zero, a bar from the zero line for each bin, the zero line, and the x axis."""
    if histogram.n == 0:
        return [text_mark(place.left + place.width / 2, place.top + place.height / 2,
                      "No values to draw: every row is missing.", "label", anchor="middle")]
    ticks = _ticks_from_zero(int(histogram.counts.max()))
    frame = Frame(left=place.left, top=place.top, width=place.width, height=place.height,
                   x_low=float(histogram.edges[0]), x_high=float(histogram.edges[-1]),
                   y_low=0.0, y_high=ticks[-1])
    baseline = y_of(frame, 0.0)
    parts = y_axis(frame, ticks, "rows") + histogram_bar_marks(histogram, frame)
    parts.append(line_mark("baseline", frame.left, baseline, frame.left + frame.width,
                           baseline))
    parts += x_axis(frame, ticks_of(frame.x_low, frame.x_high), x_title)
    return parts


def histogram_bar_marks(histogram: Histogram, frame: Frame) -> list[str]:
    """A histogram's bars in `frame`: one from the zero line for each bin, a hair narrower
    than the bin so neighbours stay apart, each with its range and rows as its tooltip."""
    baseline = y_of(frame, 0.0)
    edges = histogram.edges
    parts = []
    for low, high, count in zip(edges[:-1], edges[1:], histogram.counts, strict=True):
        left = x_of(frame, float(low))
        width = x_of(frame, float(high)) - left
        gap = min(1.0, width / 4)
        height = baseline - y_of(frame, float(count))
        parts.append(f'<rect class="bar" x="{px(left + gap / 2)}" '
                     f'y="{px(baseline - height)}" width="{px(width - gap)}" '
                     f'height="{px(height)}"><title>{number_text(float(low))} to '
                     f"{number_text(float(high))}: {count_of(int(count), 'row')}"
                     "</title></rect>")
    return parts


def _histogram_table(histogram: Histogram) -> pd.DataFrame:
    """A histogram's bins as the table it draws: each bin's start, end and rows."""
    return pd.DataFrame({"bin start": histogram.edges[:-1], "bin end": histogram.edges[1:],
                         "rows": histogram.counts})


def _bins_method(histogram: Histogram) -> str:
    """How a histogram's bins were chosen, with their width, for its caption."""
    if histogram.n == 0:
        return "No values to bin"
    width = float(histogram.edges[1] - histogram.edges[0])
    if len(histogram.counts) == MOST_BINS and "capped" in histogram.rule:
        return (f"{MOST_BINS} bins, the most a histogram draws (the Freedman–Diaconis rule "
                f"asked for more), each {number_text(width)} wide")
    return f"{histogram.rule}, each {number_text(width)} wide"


# --- The rows at each level of a category ---------------------------------------------------


def level_counts_chart(codes: np.ndarray, levels: list[str], column: str, artifact_id: str,
                       *, drawn_for: DrawnFor, ordered: bool = False) -> Chart:
    """The rows at each level of the category `column`, as bars from zero: its `MOST_LEVELS`
    levels with the most rows, most first, and the rest counted together as "Other", unless
    the rest is one level. `codes` are the column's codes into `levels`, -1 for a missing
    value, as the column cache stores them; an `ordered` column's levels are shown in their own
    order instead. `level_counts_chart_of_counts` draws the same from counts."""
    per_level = rows_per_level(codes, len(levels), None)
    return level_counts_chart_of_counts([int(rows) for rows in per_level[1:]], levels,
                                        int(per_level[0]), column, artifact_id,
                                        drawn_for=drawn_for, ordered=ordered)


def level_counts_chart_of_counts(rows_per_level: list[int], levels: list[str],
                                 rows_with_no_value: int, column: str, artifact_id: str, *,
                                 drawn_for: DrawnFor, ordered: bool = False,
                                 added_caption: str = "", title: str = "",
                                 counted: str = "") -> Chart:
    """The rows at each level of the category `column`, drawn as `level_counts_chart` draws
    them, from counts already made: `rows_per_level` are the rows at each of `levels`, in
    the same order, and `rows_with_no_value` the rows with none, which the caption says were
    left out. `added_caption` ends the caption, such as a sentence on where the counts were
    read from. For bars that are no category's levels, such as groups of rows or the Split's
    parts, `title` names the graph in place of "Rows by `column`", and `counted` says what
    each bar counts in place of "the rows at one level of `column`"."""
    names, group_of_level = groups_of(levels, np.asarray(rows_per_level, dtype=np.int64),
                                      ordered)
    rows = [0] * len(names)
    for level, group in enumerate(group_of_level):
        if group >= 0:
            rows[group] += int(rows_per_level[level])
    if not title:
        title = f"Rows by {column}"
    if not counted:
        counted = f"the rows at one level of {column}"
    source = source_line_of(drawn_for, [column], sum(rows), rows_with_no_value, artifact_id)
    y_title = axis_title_of(column, drawn_for)
    svg = _level_rows_svg(names, rows, artifact_id, title, source, y_title)
    caption = (f"Each bar counts {counted}; bars start at zero. "
               f"{_other_sentence(names)}"
               f"{left_out_sentence(rows_with_no_value, 'with no value')}")
    if added_caption:
        caption = f"{caption} {added_caption}"
    data = pd.DataFrame({"level": names, "rows": rows})
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=sum(rows), data=data, svg=svg)
    return Chart(artifact=artifact, method=_levels_method(names, ordered),
                 data_table=page.data_table(data), css=[FRAME_CSS, BARS_CSS], x_title="rows",
                 y_title=y_title, series=[column], legend=[], source_line=source)


def split_parts_chart(rows_by_part: dict[str, int], rows_left_out: int, column: str,
                      artifact_id: str, *, drawn_for: DrawnFor) -> Chart:
    """Every row of the Split by its part, as bars from zero: the rows each part of
    `rows_by_part` (its name, such as "Training", and its rows) is fitted or scored on, in
    order, then the `rows_left_out` that keep their part, marked in the column `column`, but
    that no model is fitted or scored on."""
    names = [*rows_by_part, "Left out of fitting and scoring"]
    rows = [*(int(count) for count in rows_by_part.values()), int(rows_left_out)]
    title = "Rows by Split part"
    source = source_line_of(drawn_for, [column], sum(rows), 0, artifact_id)
    svg = _level_rows_svg(names, rows, artifact_id, title, source, "Split part")
    caption = ("Each bar counts the rows of one part of the Split that models are fitted or "
               f"scored on, and the last the rows marked in {column}, counted apart from their "
               "parts' bars: they keep their part, but no model is fitted or scored on them. "
               "Bars start at zero, and every row of the Split is in one bar.")
    data = pd.DataFrame({"part": names, "rows": rows})
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=sum(rows), data=data, svg=svg)
    return Chart(artifact=artifact, method="Every part, in the Split's order, then the rows "
                                           "left out",
                 data_table=page.data_table(data), css=[FRAME_CSS, BARS_CSS], x_title="rows",
                 y_title="Split part", series=["rows"], legend=[], source_line=source)


def _level_rows_svg(names: list[str], rows: list[int], artifact_id: str, title: str,
                    source: str, y_title: str) -> str:
    """The level counts' SVG: a bar from zero for each level, its name on its left and its
    rows on its right, and the category's name, `y_title`, up the left side."""
    left = SIDE_TITLE_ROOM + label_width(names) + 16
    height = 16 + BAR_ROW_HEIGHT * len(names) + 52
    ticks = _ticks_from_zero(max(rows, default=0))
    frame = Frame(left=left, top=16, width=WIDTH - left - 64,
                  height=BAR_ROW_HEIGHT * len(names), x_low=0.0, x_high=ticks[-1], y_low=0.0,
                  y_high=1.0)
    parts = [svg_start("level-counts", WIDTH, height, artifact_id, title, source),
             side_title(SIDE_TITLE_X, frame.top + frame.height / 2, y_title)]
    parts += x_grid(frame, ticks)
    total = max(sum(rows), 1)
    for position, (name, count) in enumerate(zip(names, rows, strict=True)):
        top = frame.top + position * BAR_ROW_HEIGHT
        parts += bar_row(name, float(count), f"{name}: {count_of(count, 'row')} "
                         f"({percent_text(count / total)})", top, frame)
        parts.append(text_mark(x_of(frame, float(count)) + 4, top + BAR_ROW_HEIGHT / 2 + 4,
                               number_text(count)))
    parts.append(line_mark("baseline", frame.left, frame.top, frame.left,
                       frame.top + frame.height))
    parts += x_axis(frame, ticks, "rows")
    parts.append("</svg>")
    return "".join(parts)


def groups_of(levels: list[str], rows: np.ndarray, ordered: bool, most: int = MOST_LEVELS
              ) -> tuple[list[str], np.ndarray]:
    """The groups a category's rows are drawn in, from its `rows` at each level: its `most`
    levels with the most rows (ties in the levels' order), most first or in the levels' order
    where `ordered`, then "Other (k levels)" for the rest, unless the rest is one level, so
    at most `most` + 1 groups. Returns the groups' names and each level's group, -1 for a
    level with no rows. The one grouping of a category's levels for a graph."""
    with_rows = [level for level in range(len(levels)) if rows[level] > 0]
    shown = sorted(with_rows, key=lambda level: -rows[level])
    other = []
    if len(shown) > most + 1:
        other = shown[most:]
        shown = shown[:most]
    if ordered:
        shown = sorted(shown)
    names = [levels[level] for level in shown]
    group_of_level = np.full(len(levels), -1, dtype=np.int64)
    for group, level in enumerate(shown):
        group_of_level[level] = group
    if other:
        names.append(f"Other ({len(other)} levels)")
        group_of_level[other] = len(shown)
    return names, group_of_level


def _other_sentence(names: list[str], column: str | None = None) -> str:
    """What a caption says of "Other", where the groups have one, naming the category
    `column` where a graph draws two."""
    if not names or not names[-1].startswith("Other ("):
        return ""
    levels = "levels" if column is None else f"levels of {column}"
    return (f"The {MOST_LEVELS} {levels} with the most rows are drawn, and the rest are "
            f"counted together as {names[-1]}. ")


def _levels_method(names: list[str], ordered: bool) -> str:
    """Which levels a category's graph draws, and in what order, for its caption."""
    order = "most rows first"
    if ordered:
        order = "in the levels' own order"
    if _other_sentence(names):
        return f"The {MOST_LEVELS} levels with the most rows, {order}, then the rest as Other"
    return f"Every level, {order}"


# --- The hexbin of two measures, with sampled dots over it ----------------------------------


def hexbin_chart(x_values: np.ndarray, y_values: np.ndarray, x_column: str, y_column: str,
                 artifact_id: str, seed: int, *, drawn_for: DrawnFor) -> Chart:
    """Two measures against each other, for many rows: hexagons counting every row with both
    values, shaded by how many fall in each and drawn as one path per
    shade, and over them about `MOST_POINTS` of those rows as dots, a seeded sample whose
    label states n of N. Both columns are read a slice of rows at a time, so a memmap is
    never read whole."""
    rows, x_low, x_high, y_low, y_high = _joint_range(x_values, y_values)
    title = f"{y_column} by {x_column}"
    source = source_line_of(drawn_for, [y_column, x_column], rows, len(x_values) - rows,
                            artifact_id)
    x_title = axis_title_of(x_column, drawn_for)
    y_title = axis_title_of(y_column, drawn_for)
    left_out = left_out_sentence(len(x_values) - rows, f"lacking {x_column} or {y_column}")
    if rows == 0:
        data = pd.DataFrame(columns=["mark", x_column, y_column, "rows", "row number"])
        return no_values_chart("hexbin", artifact_id, title, data, left_out,
                               [FRAME_CSS, HEXBIN_CSS], x_title=x_title, y_title=y_title,
                               source=source, series=[y_column])
    frame = _inner_frame(_frame_at(64, 34, WIDTH - 64 - 150, 300), x_low, x_high, y_low, y_high)
    centre_x, centre_y, counts = _hexagon_counts(x_values, y_values, frame)
    sample = stated_sample(len(x_values), MOST_POINTS, seed)
    points = _sampled_points(x_values, y_values, sample)
    label = f"Dots: {number_text(len(points[0]))} of {number_text(rows)} rows, drawn at random"
    parts = [svg_start("hexbin", WIDTH, 34 + 300 + 52, artifact_id, title, source),
             text_mark(frame.left, 16, label, "label")]
    parts += y_axis(frame, ticks_of(frame.y_low, frame.y_high), y_title)
    parts += _hexagon_paths(centre_x, centre_y, counts, frame)
    parts += _point_marks(points, frame, x_column, y_column)
    parts += x_axis(frame, ticks_of(frame.x_low, frame.x_high), x_title)
    parts.append("</svg>")
    caption = (f"Each hexagon is shaded by how many of the {number_text(rows)} rows with both "
               "values fall in it, darker for more; the dots over it are "
               f"{number_text(len(points[0]))} of those rows, drawn at random. {left_out}")
    method = ("Hexagons shaded in evenly spaced steps on a log scale; dots: "
              f"{number_text(len(points[0]))} of {number_text(rows)} rows "
              f"({_sample_words(sample)})")
    data = _hexbin_table(centre_x, centre_y, counts, points, frame, x_column, y_column)
    cells = data[data["mark"] == "hexagon"]
    table = page.data_table(cells, f"Each hexagon's values are those of its centre. The "
                                  f"{number_text(len(points[0]))} dots are listed in the Data "
                                  "packet's file with the hexagons.")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=rows, data=data, svg="".join(parts))
    return Chart(artifact=artifact, method=method, data_table=table,
                 css=[FRAME_CSS, HEXBIN_CSS], x_title=x_title, y_title=y_title,
                 series=[y_column], legend=[], source_line=source)


def _joint_range(x_values: np.ndarray, y_values: np.ndarray
                 ) -> tuple[int, float, float, float, float]:
    """The rows where both columns have a value, and the lowest and highest of each over
    them, read a slice of rows at a time."""
    rows = 0
    x_low, x_high, y_low, y_high = math.inf, -math.inf, math.inf, -math.inf
    for start in range(0, len(x_values), HEXAGON_SLICE_ROWS):
        x, y = _present_pairs(x_values, y_values, start, HEXAGON_SLICE_ROWS)
        if x.size == 0:
            continue
        rows += x.size
        x_low, x_high = min(x_low, float(x.min())), max(x_high, float(x.max()))
        y_low, y_high = min(y_low, float(y.min())), max(y_high, float(y.max()))
    return rows, x_low, x_high, y_low, y_high


def _present_pairs(x_values: np.ndarray, y_values: np.ndarray, start: int,
                   rows_at_once: int = SLICE_ROWS) -> tuple[np.ndarray, np.ndarray]:
    """The `rows_at_once` rows from `start` of both columns, kept where both have a
    value."""
    x = np.asarray(x_values[start:start + rows_at_once], dtype=np.float64)
    y = np.asarray(y_values[start:start + rows_at_once], dtype=np.float64)
    both = ~(np.isnan(x) | np.isnan(y))
    return x[both], y[both]


def _inner_frame(place: Frame, x_low: float, x_high: float, y_low: float, y_high: float
                 ) -> Frame:
    """`place` with values set so that the data's range runs from one hexagon's radius inside
    each edge to one inside the other, so every hexagon sits inside the plot."""
    x_low, x_high = _spread(x_low, x_high)
    y_low, y_high = _spread(y_low, y_high)
    x_margin = (x_high - x_low) * HEX_RADIUS / (place.width - 2 * HEX_RADIUS)
    y_margin = (y_high - y_low) * HEX_RADIUS / (place.height - 2 * HEX_RADIUS)
    return Frame(left=place.left, top=place.top, width=place.width, height=place.height,
                  x_low=x_low - x_margin, x_high=x_high + x_margin,
                  y_low=y_low - y_margin, y_high=y_high + y_margin)


def _hexagon_counts(x_values: np.ndarray, y_values: np.ndarray, frame: Frame
                    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The rows in each hexagon of the plot, counted a slice of rows at a time. The
    hexagons are pointy-topped, of radius HEX_RADIUS in px, so each is regular as drawn.
    Returns each hexagon holding any rows: its centre's x and y in the SVG, and its rows."""
    hexagon_rows = int(frame.height / (1.5 * HEX_RADIUS)) + 3
    q_offset = hexagon_rows // 2 + 2
    hexagon_columns = int(frame.width / (SQUARE_ROOT_OF_3 * HEX_RADIUS)) + q_offset + 3
    counts = np.zeros(hexagon_rows * hexagon_columns, dtype=np.int64)
    for start in range(0, len(x_values), HEXAGON_SLICE_ROWS):
        x, y = _present_pairs(x_values, y_values, start, HEXAGON_SLICE_ROWS)
        q, r = _hexagon_of(x_of(frame, x) - frame.left, y_of(frame, y) - frame.top)
        counts += np.bincount(r * hexagon_columns + q + q_offset, minlength=counts.size)
    cells = np.flatnonzero(counts)
    r = cells // hexagon_columns
    q = cells % hexagon_columns - q_offset
    centre_x = frame.left + HEX_RADIUS * SQUARE_ROOT_OF_3 * (q + r / 2)
    centre_y = frame.top + HEX_RADIUS * 1.5 * r
    return centre_x, centre_y, counts[cells]


def _hexagon_of(across: np.ndarray, down: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The hexagon each point falls in, `across` and `down` px from the plot's top left: its
    axial coordinates (q, r), those of the hexagon whose centre is nearest, found by rounding
    the point's cube coordinates and mending the one that rounded furthest."""
    q = (SQUARE_ROOT_OF_3 / 3 * across - down / 3) / HEX_RADIUS
    r = (2 / 3 * down) / HEX_RADIUS
    s = -q - r
    q_rounded, r_rounded, s_rounded = np.rint(q), np.rint(r), np.rint(s)
    q_rounding = np.abs(q_rounded - q)
    r_rounding = np.abs(r_rounded - r)
    s_rounding = np.abs(s_rounded - s)
    mend_q = (q_rounding > r_rounding) & (q_rounding > s_rounding)
    mend_r = ~mend_q & (r_rounding > s_rounding)
    q_rounded[mend_q] = -r_rounded[mend_q] - s_rounded[mend_q]
    r_rounded[mend_r] = -q_rounded[mend_r] - s_rounded[mend_r]
    return q_rounded.astype(np.int64), r_rounded.astype(np.int64)


def _hexagon_paths(centre_x: np.ndarray, centre_y: np.ndarray, counts: np.ndarray,
                   frame: Frame) -> list[str]:
    """The hexagons as one path per shade, each with a tooltip of its rows in each hexagon,
    and the shades' key to the right of the plot."""
    fullest = int(counts.max())
    lowest_of_step = count_steps(fullest)
    step_of_cell = np.searchsorted(lowest_of_step, counts, side="right") - 1
    shades = spread_steps(len(lowest_of_step))
    width = SQUARE_ROOT_OF_3 * HEX_RADIUS / 2
    sides = (f"l{px(width)} {px(HEX_RADIUS / 2)}l0 {px(HEX_RADIUS)}"
             f"l-{px(width)} {px(HEX_RADIUS / 2)}l-{px(width)} -{px(HEX_RADIUS / 2)}"
             f"l0 -{px(HEX_RADIUS)}z")
    parts = []
    for step, reach in enumerate(_step_reaches(lowest_of_step, fullest)):
        shown = step_of_cell == step
        corners = "".join(f"M{px(x)} {px(y - HEX_RADIUS)}{sides}"
                          for x, y in zip(centre_x[shown], centre_y[shown], strict=True))
        if corners:
            parts.append(f'<path class="hexagons {scale_class_of(shades[step])}" '
                         f'd="{corners}"><title>{reach} rows in each hexagon: '
                         f"{number_text(int(shown.sum()))} hexagons</title></path>")
    return parts + count_key(frame.left + frame.width + 24, frame.top, lowest_of_step,
                             fullest, "Rows in each hexagon")


def _step_reaches(lowest_of_step: list[int], fullest: int) -> list[str]:
    """The counts each shade of a count scale reaches, as its key says them, from the lowest
    count of each shade (`count_steps`) and the fullest mark's count."""
    highests = [lowest - 1 for lowest in lowest_of_step[1:]] + [fullest]
    return [_count_range_text(lowest, highest)
            for lowest, highest in zip(lowest_of_step, highests, strict=True)]


def count_key(left: float, top: float, lowest_of_step: list[int], fullest: int,
              title: str) -> list[str]:
    """The key of a graph shaded by counts, from (`left`, `top`): its `title`, then a swatch
    for each shade with the counts it reaches."""
    shades = spread_steps(len(lowest_of_step))
    parts = [text_mark(left, top + 4, title, "label")]
    for step, reach in enumerate(_step_reaches(lowest_of_step, fullest)):
        down = top + 14 + 18 * step
        parts.append(f'<rect class="swatch {scale_class_of(shades[step])}" x="{px(left)}" '
                     f'y="{px(down)}" width="14" height="12"/>')
        parts.append(text_mark(left + 20, down + 10, reach))
    return parts


def count_steps(highest: int) -> list[int]:
    """The lowest count of each shade of a graph shaded by counts (a hexbin's hexagons, a
    heatmap's cells) whose fullest mark holds `highest` rows: one shade a count up to
    SCALE_STEPS, and past that SCALE_STEPS runs of counts, evenly spaced on a log scale, so a
    few full marks don't wash out the rest."""
    if highest <= SCALE_STEPS:
        return list(range(1, highest + 1))
    bounds = np.geomspace(1, highest + 1, SCALE_STEPS + 1)[:-1]
    return sorted({math.ceil(bound - 1e-9) for bound in bounds})


def spread_steps(count: int) -> list[int]:
    """The scale's steps for `count` shades, lightest to darkest, spread as far apart as
    the scale allows."""
    if count == 1:
        return [(SCALE_STEPS + 1) // 2]
    return [int(step) for step in np.rint(np.linspace(1, SCALE_STEPS, count))]


def scale_class_of(step: int) -> str:
    """The class that shades a mark at `step` of the scale, 1 the lightest and SCALE_STEPS
    the darkest: the page module's scale tokens run dark to light, so step 1 is scale-7."""
    return f"scale-{SCALE_STEPS + 1 - step}"


def _count_range_text(lowest: int, highest: int) -> str:
    """A run of counts as a key says it: "4" or "4 to 9"."""
    if lowest == highest:
        return number_text(lowest)
    return f"{number_text(lowest)} to {number_text(highest)}"


def _sampled_points(x_values: np.ndarray, y_values: np.ndarray, sample: Sample
                    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The sampled rows that have both values: their row numbers, x and y. Only the sampled
    rows are read."""
    x = np.asarray(x_values[sample.rows], dtype=np.float64)
    y = np.asarray(y_values[sample.rows], dtype=np.float64)
    both = ~(np.isnan(x) | np.isnan(y))
    return sample.rows[both], x[both], y[both]


def _point_marks(points: tuple[np.ndarray, np.ndarray, np.ndarray], frame: Frame,
                 x_column: str, y_column: str) -> list[str]:
    """A dot for each sampled row, with its row number and values in its tooltip."""
    rows, x, y = points
    across = x_of(frame, x)
    down = y_of(frame, y)
    x_name = escaped_text(x_column)
    y_name = escaped_text(y_column)
    return [f'<circle class="point" cx="{px(across[index])}" cy="{px(down[index])}" r="1.6">'
            f"<title>row {number_text(int(rows[index]))}: "
            f"{x_name} {number_text(float(x[index]))}, "
            f"{y_name} {number_text(float(y[index]))}</title></circle>"
            for index in range(len(rows))]


def _hexbin_table(centre_x: np.ndarray, centre_y: np.ndarray, counts: np.ndarray,
                  points: tuple[np.ndarray, np.ndarray, np.ndarray], frame: Frame,
                  x_column: str, y_column: str) -> pd.DataFrame:
    """What a hexbin draws: each hexagon's centre, in the columns' own units, and rows; then
    each sampled dot's values and row number."""
    rows, x, y = points
    x_per_px = (frame.x_high - frame.x_low) / frame.width
    y_per_px = (frame.y_high - frame.y_low) / frame.height
    data = pd.DataFrame({
        "mark": ["hexagon"] * len(counts) + ["sampled point"] * len(rows),
        "x": np.concatenate([frame.x_low + (centre_x - frame.left) * x_per_px, x]),
        "y": np.concatenate([frame.y_high - (centre_y - frame.top) * y_per_px, y]),
        "rows": pd.array([*counts.tolist(), *[None] * len(rows)], dtype="Int64"),
        "row number": pd.array([*[None] * len(counts), *rows.tolist()], dtype="Int64"),
    })
    # Named after building, since a dict would keep one of two columns of one name, as a
    # column drawn against itself has.
    return data.set_axis(["mark", x_column, y_column, "rows", "row number"], axis=1)


# --- Quantile bands -------------------------------------------------------------------------


def quantile_bands_chart(x_values: np.ndarray, y_values: np.ndarray, x_column: str,
                         y_column: str, artifact_id: str, *, drawn_for: DrawnFor) -> Chart:
    """How `y_column` spreads across `x_column`, for many rows: the x column cut into
    QUANTILE_BINS bins of about equal rows at its exact quantiles, and in each bin a
    band from the 5th to the 95th percentile of y, with its median and its rows. The
    quantiles are exact: one copy of the rows' x and y values is held while they are
    found."""
    x_present, y_parts, edges = _binned_values(x_values, y_values)
    title = f"{y_column} by {x_column}"
    source = source_line_of(drawn_for, [y_column, x_column], x_present,
                            len(x_values) - x_present, artifact_id)
    x_title = axis_title_of(x_column, drawn_for)
    y_title = axis_title_of(y_column, drawn_for)
    left_out = left_out_sentence(len(x_values) - x_present,
                                  f"lacking {x_column} or {y_column}")
    names = [f"{x_column} from", f"{x_column} to", "rows", f"5th percentile of {y_column}",
             f"median of {y_column}", f"95th percentile of {y_column}"]
    rows = []
    for position, parts in enumerate(y_parts):
        values = np.concatenate(parts)
        rows.append([float(edges[position]), float(edges[position + 1]), values.size,
                     *exact_quantiles(values, [0.05, 0.5, 0.95])])
    data = pd.DataFrame(rows, columns=names)
    if x_present == 0:
        return no_values_chart("quantile-bands", artifact_id, title, data, left_out,
                               [FRAME_CSS, QUANTILE_BANDS_CSS], x_title=x_title,
                               y_title=y_title, source=source, series=[y_column])
    svg = _bands_svg(data, artifact_id, title, source, (x_column, y_column),
                     (x_title, y_title))
    caption = (f"For each bin of {x_column}, the band runs from the 5th to the 95th "
               f"percentile of {y_column}, and the line across it marks the median. "
               f"{left_out}")
    rows_a_bin = _count_range_text(int(data["rows"].min()), int(data["rows"].max()))
    method = (f"{len(data)} bins of {x_column} with about equal rows, cut at its exact "
              f"quantiles; {rows_a_bin} rows a bin")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=x_present, data=data, svg=svg)
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, QUANTILE_BANDS_CSS], x_title=x_title, y_title=y_title,
                 series=[y_column], legend=[], source_line=source)


def _binned_values(x_values: np.ndarray, y_values: np.ndarray
                   ) -> tuple[int, list[list[np.ndarray]], np.ndarray]:
    """The rows with both values, their y values in the bins of x, and the bins' edges: x's
    exact quantiles at every 1 / QUANTILE_BINS, each edge once. A bin runs from its lower edge
    up to its upper, the last taking its upper edge too."""
    x_parts = []
    for start in range(0, len(x_values), SLICE_ROWS):
        x_parts.append(_present_pairs(x_values, y_values, start)[0])
    x_present = np.concatenate(x_parts)
    del x_parts
    if x_present.size == 0:
        return 0, [], np.array([])
    edges = np.unique(exact_quantiles(x_present, np.linspace(0, 1, QUANTILE_BINS + 1).tolist()))
    if edges.size == 1:
        edges = np.array([edges[0], edges[0]])
    rows = x_present.size
    del x_present
    y_parts = [[] for _ in range(edges.size - 1)]
    for start in range(0, len(x_values), SLICE_ROWS):
        x, y = _present_pairs(x_values, y_values, start)
        bin_of_row = np.searchsorted(edges[1:-1], x, side="right")
        for position, parts in enumerate(y_parts):
            parts.append(y[bin_of_row == position])
    return rows, y_parts, edges


def _bands_svg(data: pd.DataFrame, artifact_id: str, title: str, source: str,
               columns: tuple[str, str], axis_titles: tuple[str, str]) -> str:
    """The quantile bands' SVG: a band and a median line for each bin with rows. `columns`
    are the x and y columns, and `axis_titles` their axes' titles."""
    x_column, y_column = columns
    low, high, y_ticks = nice_range(float(data.iloc[:, 3].min()),
                                     float(data.iloc[:, 5].max()))
    x_low, x_high = _spread(float(data.iloc[0, 0]), float(data.iloc[-1, 1]))
    frame = Frame(left=64, top=16, width=WIDTH - 80, height=260, x_low=x_low, x_high=x_high,
                   y_low=low, y_high=high)
    parts = [svg_start("quantile-bands", WIDTH, 16 + 260 + 52, artifact_id, title, source)]
    parts += y_axis(frame, y_ticks, axis_titles[1])
    x_name = escaped_text(x_column)
    y_name = escaped_text(y_column)
    for start, end, rows, lower, middle, upper in data.itertuples(index=False):
        if rows == 0:
            continue
        left = x_of(frame, start)
        right = x_of(frame, end)
        top = y_of(frame, upper)
        parts.append(f'<rect class="band" x="{px(left)}" y="{px(top)}" '
                     f'width="{px(right - left)}" height="{px(y_of(frame, lower) - top)}">'
                     f"<title>{x_name} {number_text(start)} to {number_text(end)}: "
                     f"{count_of(rows, 'row')}; {y_name}: 5th percentile "
                     f"{number_text(lower)}, median {number_text(middle)}, "
                     f"95th percentile {number_text(upper)}"
                     "</title>"
                     "</rect>")
        parts.append(line_mark("median", left, y_of(frame, middle), right, y_of(frame, middle)))
    parts += x_axis(frame, ticks_of(frame.x_low, frame.x_high), axis_titles[0])
    parts.append("</svg>")
    return "".join(parts)


# --- Box plots per level of a category ------------------------------------------------------


def box_plot_chart(values: np.ndarray, codes: np.ndarray, levels: list[str], column: str,
                   category: str, artifact_id: str, *, drawn_for: DrawnFor,
                   ordered: bool = False) -> Chart:
    """A box plot of the measure `values`, named `column`, for each level of the category
    `category`: its MOST_LEVELS levels with the most rows and "Other" for the rest, as
    `level_counts_chart` groups them. Each box runs from the lower to the upper
    quartile with a line at the median; Tukey's whiskers reach the furthest values within
    1.5 interquartile ranges of the box, and a circle marks the lowest or highest value
    beyond them, with how many rows lie beyond. The quartiles are exact: one copy of the
    present values is held while they are found."""
    per_level = rows_per_level(codes, len(levels), values)
    names, group_of_level = groups_of(levels, per_level[1:], ordered)
    group_of_code = np.concatenate([[-1], group_of_level])
    groups = [[] for _ in names]
    for start in range(0, len(values), SLICE_ROWS):
        part = np.asarray(values[start:start + SLICE_ROWS], dtype=np.float64)
        group = group_of_code[np.asarray(codes[start:start + SLICE_ROWS]).astype(np.int64) + 1]
        group[np.isnan(part)] = -1
        for position, parts in enumerate(groups):
            parts.append(part[group == position])
    data = pd.DataFrame([_box_of(name, np.concatenate(parts))
                         for name, parts in zip(names, groups, strict=True)],
                        columns=BOX_COLUMNS)
    title = f"{column} by {category}"
    source = source_line_of(drawn_for, [column, category], int(data["rows"].sum()),
                            int(per_level[0]), artifact_id)
    x_title = axis_title_of(column, drawn_for)
    y_title = axis_title_of(category, drawn_for)
    left_out = left_out_sentence(int(per_level[0]), f"lacking {column} or {category}")
    if data.empty:
        return no_values_chart("box-plot", artifact_id, title, data, left_out,
                               [FRAME_CSS, BOX_PLOT_CSS], x_title=x_title, y_title=y_title,
                               source=source, series=[column])
    caption = (f"One box for each level of {category}: it runs from the lower to the upper "
               f"quartile of {column}, with a line at the median. The whiskers reach the "
               "furthest values within 1.5 times the box's length of it. Only the single "
               "lowest and highest values are circled, where they lie beyond the whiskers; "
               "each tooltip counts the rows beyond them, on both sides together. "
               f"{_other_sentence(names)}{left_out}")
    method = (f"Exact quartiles and Tukey's whiskers at {number_text(WHISKER_REACH)} "
              f"interquartile ranges. {_levels_method(names, ordered)}")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=int(data["rows"].sum()), data=data,
                            svg=_boxes_svg(data, artifact_id, title, source,
                                           (x_title, y_title)))
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, BOX_PLOT_CSS], x_title=x_title, y_title=y_title,
                 series=[column], legend=[], source_line=source)


# The box plot's table: one row per box.
BOX_COLUMNS = ["level", "rows", "lowest", "lower whisker", "lower quartile", "median",
               "upper quartile", "upper whisker", "highest", "rows beyond the whiskers"]


def _box_of(name: str, values: np.ndarray) -> list[object]:
    """One box's row of the table: the group's rows, its lowest value, Tukey's whisker ends,
    its exact quartiles, its highest value and the rows beyond the whiskers."""
    lower, middle, upper = exact_quantiles(values, [0.25, 0.5, 0.75])
    reach = WHISKER_REACH * (upper - lower)
    inside = values[(values >= lower - reach) & (values <= upper + reach)]
    return [name, values.size, float(values.min()), float(inside.min()), lower, middle, upper,
            float(inside.max()), float(values.max()), int(values.size - inside.size)]


def _boxes_svg(data: pd.DataFrame, artifact_id: str, title: str, source: str,
               axis_titles: tuple[str, str]) -> str:
    """The box plot's SVG: one row per box, its level's name on its left and its rows on its
    right; `axis_titles` are the measure's, across, and the category's, up the left side."""
    names = data["level"].tolist()
    left = SIDE_TITLE_ROOM + label_width(names) + 16
    row_height = 28
    low, high, ticks = nice_range(float(data["lowest"].min()), float(data["highest"].max()))
    frame = Frame(left=left, top=16, width=WIDTH - left - 84, height=row_height * len(data),
                   x_low=low, x_high=high, y_low=0.0, y_high=1.0)
    parts = [svg_start("box-plot", WIDTH, 16 + frame.height + 52, artifact_id, title, source),
             side_title(SIDE_TITLE_X, frame.top + frame.height / 2, axis_titles[1])]
    parts += x_grid(frame, ticks)
    for position, box in enumerate(data.itertuples(index=False, name=None)):
        name, rows = box[0], box[1]
        middle = frame.top + position * row_height + row_height / 2
        parts.append(row_label(name, frame.left - 8, middle + 4))
        parts += _box_marks(box, frame, middle)
        parts.append(text_mark(frame.left + frame.width + 8, middle + 4,
                               f"n = {number_text(rows)}"))
    parts += x_axis(frame, ticks, axis_titles[0])
    parts.append("</svg>")
    return "".join(parts)


def _box_marks(box: tuple[str, int, float, float, float, float, float, float, float, int],
               frame: Frame, middle: float) -> list[str]:
    """One box's marks at the height `middle`: its whisker, its box, its median and any
    value beyond the whiskers."""
    name, rows, lowest, low_end, lower, median, upper, high_end, highest, beyond = box
    parts = [line_mark("whisker", x_of(frame, low_end), middle, x_of(frame, high_end), middle)]
    for end in (low_end, high_end):
        parts.append(line_mark("whisker", x_of(frame, end), middle - 5, x_of(frame, end),
                           middle + 5))
    left = x_of(frame, lower)
    parts.append(f'<rect class="box" x="{px(left)}" y="{px(middle - 7)}" '
                 f'width="{px(x_of(frame, upper) - left)}" height="14"><title>'
                 f"{escaped_text(name)}: {number_text(rows)} rows; lower quartile "
                 f"{number_text(lower)}, median {number_text(median)}, "
                 f"upper quartile {number_text(upper)}; "
                 f"whiskers {number_text(low_end)} to {number_text(high_end)}; "
                 f"{count_of(beyond, 'row')} beyond them, on both sides together"
                 "</title></rect>")
    parts.append(line_mark("median", x_of(frame, median), middle - 7, x_of(frame, median),
                       middle + 7))
    for value, end, word in ((lowest, low_end, "lowest"), (highest, high_end, "highest")):
        if value != end:
            parts.append(f'<circle class="extreme" cx="{px(x_of(frame, value))}" '
                         f'cy="{px(middle)}" r="3"><title>{escaped_text(name)}: {word} '
                         f"value {number_text(value)}; {count_of(beyond, 'row')} "
                         "beyond the whiskers, on both sides together"
                         "</title></circle>")
    return parts


# --- The Q–Q plot ---------------------------------------------------------------------------


def qq_chart(fit: Fit, sample: Sample, column: str, artifact_id: str, *,
             drawn_for: DrawnFor) -> Chart:
    """The Q–Q plot of a distribution `fit` to `column` (`suite_distributions`
    gives its points): the fitted distribution's quantile against the column's at each of
    100 probabilities, both axes on one scale, with the dashed line the dots would lie on if
    the fit were exact. `sample` is the stated sample the fit was made on. Drawn before and
    after a transform, it is two calls, one for each fit."""
    distribution = fit.distribution.replace("_", " ")
    title = f"Quantile of {column} by quantile of the fitted {distribution}"
    source = source_line_of(drawn_for, [column], fit.n, sample.population - fit.n,
                            artifact_id,
                            left_out_because=f"outside the fit's sample, or missing {column}")
    x_title = f"quantile of the fitted {distribution}"
    y_title = f"quantile of {axis_title_of(column, drawn_for)}"
    data = pd.DataFrame({"probability": QQ_PROBABILITIES[:len(fit.qq_fitted)],
                         "fitted quantile": fit.qq_fitted,
                         "observed quantile": fit.qq_observed})
    side = 360
    low, high, ticks = nice_range(float(min(fit.qq_fitted.min(), fit.qq_observed.min())),
                                   float(max(fit.qq_fitted.max(), fit.qq_observed.max())))
    frame = Frame(left=64, top=16, width=side, height=side, x_low=low, x_high=high,
                   y_low=low, y_high=high)
    parts = [svg_start("qq", WIDTH, 16 + side + 52, artifact_id, title, source)]
    parts += y_axis(frame, ticks, y_title)
    parts.append(line_mark("identity", x_of(frame, low), y_of(frame, low), x_of(frame, high),
                       y_of(frame, high)))
    for probability, fitted, observed in data.itertuples(index=False):
        percent = percent_text(probability)
        parts.append(f'<circle class="point" cx="{px(x_of(frame, fitted))}" '
                     f'cy="{px(y_of(frame, observed))}" r="3"><title>at {percent}: '
                     f"fitted {number_text(fitted)}, observed "
                     f"{number_text(observed)}</title>"
                     "</circle>")
    parts += x_axis(frame, ticks, x_title)
    key_left = frame.left + side + 20
    for line, text in enumerate(("Dashed line: where", "the dots would lie", "if the fit were",
                                 "exact.", "", "How straight the dots", "lie (correlation,",
                                 "1 for a straight line):",
                                 number_text(fit.qq_correlation))):
        parts.append(text_mark(key_left, frame.top + 12 + 15 * line, text))
    parts.append("</svg>")
    caption = (f"Each dot pairs a quantile of the fitted {distribution} with the same "
               f"quantile of {column}, at 100 evenly spaced probabilities. Dots on the dashed "
               "line mean the fit matches there. Dots above the line at the right end, or "
               "below it at the left, mean that tail of the data reaches further than the "
               "fit's; dots on the other side mean it stops short.")
    method = (f"Fitted on {number_text(sample.size)} of {number_text(sample.population)} rows "
              f"({_sample_words(sample)}), of which {number_text(fit.n)} had a value")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=fit.n, data=data, svg="".join(parts))
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, QQ_CSS], x_title=x_title, y_title=y_title,
                 series=[column], legend=[], source_line=source)


# --- The association heatmap ----------------------------------------------------------------


def association_heatmap_chart(matrix: pd.DataFrame, artifact_id: str, *,
                              drawn_for: DrawnFor) -> Chart:
    """The association matrix (`associations.association_matrix`'s table) as a grid, each
    pair of columns drawn on both sides of the diagonal: each cell
    shaded by the size of its measure, 0 lightest to 1 darkest, and labelled with its
    measure and, for a measure with a sign, its sign. Where a pair has two measures (two
    number columns have Pearson's r and Spearman's rho) the cell shows the first; the data
    table holds every row. Its Source line counts the rows behind the pair with the most, and
    as left out the most any other pair lacked of them."""
    names = []
    for first, second in zip(matrix["first"], matrix["second"], strict=True):
        for name in (first, second):
            if name not in names:
                names.append(name)
    title = "Association by column pair"
    most, fewest = 0, 0
    if len(matrix):
        most, fewest = int(matrix["n"].max()), int(matrix["n"].min())
    source = source_line_of(drawn_for, names, most, most - fewest, artifact_id,
                            left_out_because="missing from the pair with the "
                                             "fewest rows")
    data = matrix.copy()
    if len(names) < 2:
        return no_values_chart("association-heatmap", artifact_id, title, data,
                               "There is no pair of columns to measure.",
                               [FRAME_CSS, HEATMAP_CSS], x_title="column", y_title="column",
                               source=source, series=["association"])
    shown = {}
    for row in matrix.to_dict("records"):
        if (row["first"], row["second"]) not in shown:
            shown[(row["first"], row["second"])] = row
            shown[(row["second"], row["first"])] = row
    caption = ("Each cell shows how strongly two columns go together, by the measure their "
               "types call for: the darker its shade, the larger the measure, from 0 to 1, "
               "and its text gives the measure and, for r and ρ, its sign. Where two number "
               "columns have both Pearson's r and Spearman's rho, the cell shows r; the table "
               "below holds both.")
    method = (f"Shaded in {SCALE_STEPS} even steps of size; n is the most rows behind a "
              f"pair, and each pair's own is in its tooltip, from "
              f"{number_text(int(matrix['n'].min()))} to {number_text(int(matrix['n'].max()))}")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=most, data=data,
                            svg=_heatmap_svg(names, shown, artifact_id, title, source,
                                             drawn_for.level))
    table = page.data_table(_pairs_shown(data))
    return Chart(artifact=artifact, method=method, data_table=table,
                 css=[FRAME_CSS, HEATMAP_CSS], x_title="column", y_title="column",
                 series=["association"], legend=[], source_line=source)


# The columns of an association matrix that hold a pair's estimate and its interval's ends.
ESTIMATE_COLUMNS = ["estimate", "low", "high"]


def _pairs_shown(matrix: pd.DataFrame) -> pd.DataFrame:
    """The association `matrix` as its data table shows it: each pair's estimate and interval
    written at one precision (`report_claims.estimate_and_interval_texts`), as a Headline
    stating the pair writes them, where all three were measured."""
    shown = matrix.astype(dict.fromkeys(ESTIMATE_COLUMNS, object))
    values = matrix[ESTIMATE_COLUMNS].to_numpy(dtype=float)
    measured = np.isfinite(values).all(axis=1)
    if measured.any():
        texts = [estimate_and_interval_texts(estimate, (low, high))
                 for estimate, low, high in values[measured]]
        shown.loc[matrix.index[measured], ESTIMATE_COLUMNS] = np.array(texts, dtype=object)
    return shown


def _heatmap_svg(names: list[str], shown: dict[tuple[str, str], dict[str, object]],
                 artifact_id: str, title: str, source: str, level: float) -> str:
    """The heatmap's SVG: the names down the left and slanted across the top, each axis
    titled "column", a cell for each pair, its tooltip naming its interval at the run's
    confidence `level`, and the key under the grid."""
    cell_width, cell_height = 64, 40
    label = label_width(names)
    left = SIDE_TITLE_ROOM + label + 14
    top = 0.65 * label + 24
    measures = sorted({str(row["measure"]) for row in shown.values()})
    key_lines = [_key_line_of(measure) for measure in measures]
    key_width = max(len(line) for line in key_lines) * CHARACTER_WIDTH
    width = max(left + cell_width * len(names) + 0.8 * label, WIDTH, left + key_width + 8)
    grid_bottom = top + cell_height * len(names)
    height = grid_bottom + 78 + 15 * len(key_lines)
    parts = [svg_start("association-heatmap", width, height, artifact_id, title, source),
             side_title(SIDE_TITLE_X, top + cell_height * len(names) / 2, "column"),
             text_mark(left + cell_width * len(names) / 2, grid_bottom + 16, "column",
                       "axis-title", anchor="middle")]
    for column, name in enumerate(names):
        across = left + column * cell_width + cell_width / 2
        parts.append(f'<text class="label" transform="translate({px(across)},{px(top - 8)}) '
                     f'rotate(-40)">{_short_text(name)}</text>')
    for row, first in enumerate(names):
        down = top + row * cell_height
        parts.append(row_label(first, left - 8, down + cell_height / 2 + 4))
        for column, second in enumerate(names):
            across = left + column * cell_width
            if row == column:
                parts.append(f'<rect class="diagonal" x="{px(across + 1)}" '
                             f'y="{px(down + 1)}" width="{cell_width - 2}" '
                             f'height="{cell_height - 2}"/>')
                continue
            parts += _heatmap_cell(shown.get((first, second)), first, second, across, down,
                                   level)
    parts += _heatmap_key(left, grid_bottom + 42, key_lines)
    parts.append("</svg>")
    return "".join(parts)


def _heatmap_cell(row: dict[str, object] | None, first: str, second: str, left: float,
                  top: float, level: float) -> list[str]:
    """One cell of the heatmap at (`left`, `top`): its shade, by the size of its measure,
    with its tooltip, which gives its interval at confidence `level`, and its measure and
    value as text."""
    if row is None:
        row = {"first": first, "second": second, "measure": "no measure", "estimate": math.nan,
               "low": math.nan, "high": math.nan, "n": 0, "note": "this pair wasn't measured"}
    estimate = float(row["estimate"])
    measure = str(row["measure"])
    symbol = _symbol_of(measure)
    name = f"{row['first']} and {row['second']}: {measure}"
    if math.isnan(estimate):
        shade = "unmeasured"
        value = "—"
        tooltip = f"{name} not measured: {row['note']}"
    else:
        step = min(SCALE_STEPS, 1 + math.floor(abs(estimate) * SCALE_STEPS))
        shade = scale_class_of(step)
        value = _measure_value_text(estimate, measure in SIGNED_MEASURES)
        tooltip = (f"{name} {_estimate_and_interval_text(row, level)}, "
                   f"n = {number_text(int(row['n']))}")
        if row["note"]:
            tooltip += f"; {row['note']}"
    ink = "on-light"
    if any(scale_class_of(step) == shade for step in DARK_STEPS):
        ink = "on-dark"
    return [f'<rect class="cell {shade}" x="{px(left + 1)}" y="{px(top + 1)}" width="62" '
            f'height="38"><title>{escaped_text(tooltip)}</title></rect>',
            text_mark(left + 32, top + 16, symbol, f"cell-measure {ink}", anchor="middle"),
            text_mark(left + 32, top + 31, value, f"cell-value {ink}", anchor="middle")]


def _estimate_and_interval_text(row: dict[str, object], level: float) -> str:
    """A measured pair's estimate with its interval at confidence `level`, at one precision
    (`report_claims.estimate_and_interval_texts`), so the estimate reads inside its
    interval; the estimate alone, saying so, where its interval wasn't measured."""
    estimate, low, high = (float(row[column]) for column in ESTIMATE_COLUMNS)
    if not (math.isfinite(low) and math.isfinite(high)):
        return f"= {number_text(estimate)}, with no interval measured"
    shown, low_text, high_text = estimate_and_interval_texts(estimate, (low, high))
    relation = "" if 0 < abs(estimate) < TINY_NUMBER else "= "
    return f"{relation}{shown}, {level_words(level, 'interval')} {low_text} to {high_text}"


def _measure_value_text(estimate: float, signed: bool) -> str:
    """A measure's value rounded to two decimals and written as any number is, with its sign
    where the measure has one: "+0.42", "−0.4", or "0.42" for one with no sign, such as
    Cramér's V."""
    if 0 < abs(estimate) < TINY_NUMBER:
        return number_text(estimate if signed else abs(estimate))
    size = round(abs(estimate), 2)
    if not signed or size == 0:
        return number_text(size)
    if estimate < 0:
        return number_text(-size)
    return f"+{number_text(size)}"


def _heatmap_key(left: float, top: float, key_lines: list[str]) -> list[str]:
    """The heatmap's key: each shade's range of size, then `key_lines`, what each measure's
    short name stands for."""
    parts = [text_mark(left, top, "Shade: the measure's size, from 0 to 1. Its sign, where it "
                              "has one, is in the text.", "label")]
    for step in range(1, SCALE_STEPS + 1):
        across = left + (step - 1) * 66
        parts.append(f'<rect class="swatch {scale_class_of(step)}" x="{px(across)}" '
                     f'y="{px(top + 8)}" width="14" height="12"/>')
        lowest = number_text(round((step - 1) / SCALE_STEPS, 2))
        highest = number_text(round(step / SCALE_STEPS, 2))
        parts.append(text_mark(across + 18, top + 18, f"{lowest}–{highest}"))
    for line, text in enumerate(key_lines):
        parts.append(text_mark(left, top + 40 + 15 * line, text))
    return parts


def _symbol_of(measure: str) -> str:
    """The short name a heatmap cell gives `measure`, such as "r" for Pearson r: the
    measure's first six characters where it has none."""
    if measure in MEASURE_WORDS:
        return MEASURE_WORDS[measure][0]
    return measure[:6]


def _key_line_of(measure: str) -> str:
    """The heatmap key's line for `measure`: its short name and what it stands for."""
    if measure in MEASURE_WORDS:
        symbol, words = MEASURE_WORDS[measure]
        return f"{symbol}: {words}"
    return f"{_symbol_of(measure)}: {measure}"


# --- The heatmap of two categories ----------------------------------------------------------


def two_category_heatmap_chart(y: pd.Series, x: pd.Series, artifact_id: str, *,
                               drawn_for: DrawnFor) -> Chart:
    """The rows at each pair of levels of two categories, `y` down the side and `x` across
    the top, each a pandas Categorical named for its column, as the Clean dataset opens one:
    a cell for each pair, shaded by its rows in evenly spaced steps on a log scale, as a
    hexbin's hexagons are, and labelled with its count. Each category shows its `MOST_LEVELS`
    levels with the most rows and "Other" for the rest, as `level_counts_chart` groups them,
    and the caption names the category it groups; a row missing either value is left out."""
    both = (y.cat.codes.to_numpy() >= 0) & (x.cat.codes.to_numpy() >= 0)
    y_names, y_group = _grouped_rows(y, both)
    x_names, x_group = _grouped_rows(x, both)
    pairs = np.bincount(y_group * len(x_names) + x_group,
                        minlength=len(y_names) * len(x_names))
    counts = pairs.reshape(len(y_names), len(x_names))
    rows = int(both.sum())
    title = f"{y.name} by {x.name}"
    source = source_line_of(drawn_for, [str(y.name), str(x.name)], rows, len(y) - rows,
                            artifact_id)
    y_title = axis_title_of(str(y.name), drawn_for)
    x_title = axis_title_of(str(x.name), drawn_for)
    left_out = left_out_sentence(len(y) - rows, f"lacking {y.name} or {x.name}")
    data = pd.DataFrame({str(y.name): np.repeat(y_names, len(x_names)),
                         str(x.name): np.tile(x_names, len(y_names)),
                         "rows": pairs.astype(np.int64)})
    if rows == 0:
        return no_values_chart("category-heatmap", artifact_id, title, data, left_out,
                              [FRAME_CSS, CATEGORY_HEATMAP_CSS], x_title=x_title,
                              y_title=y_title, source=source, series=["rows"])
    caption = (f"Each cell counts the rows holding its level of {y.name} and its level of "
               f"{x.name}, its shade darker for more and its text the count. "
               f"{_other_sentence(y_names, str(y.name))}{_other_sentence(x_names, str(x.name))}"
               f"{left_out}")
    method = (f"Shaded in evenly spaced steps on a log scale; {y.name}: "
              f"{_levels_method(y_names, bool(y.cat.ordered)).lower()}; {x.name}: "
              f"{_levels_method(x_names, bool(x.cat.ordered)).lower()}")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=rows, data=data,
                            svg=_category_heatmap_svg(counts, (y_names, x_names),
                                                      (y_title, x_title), artifact_id, title,
                                                      source))
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, CATEGORY_HEATMAP_CSS], x_title=x_title, y_title=y_title,
                 series=["rows"], legend=[], source_line=source)


def _grouped_rows(category: pd.Series, kept: np.ndarray) -> tuple[list[str], np.ndarray]:
    """The groups of the category `category`'s rows `kept` (a mask of rows holding a level),
    as `groups_of` draws them: the groups' names and each kept row's group."""
    levels = [str(level) for level in category.cat.categories]
    codes = category.cat.codes.to_numpy().astype(np.int64)[kept]
    names, group_of_level = groups_of(levels, np.bincount(codes, minlength=len(levels)),
                                      bool(category.cat.ordered))
    return names, group_of_level[codes]


def _category_heatmap_svg(counts: np.ndarray, names: tuple[list[str], list[str]],
                          titles: tuple[str, str], artifact_id: str, title: str,
                          source: str) -> str:
    """The heatmap of two categories' SVG: the `y` levels down the left and the `x` levels
    slanted across the top, each axis titled, a cell for each pair with its tooltip, and the
    shades' key to the right of the grid. `names` and `titles` are each (y's, x's)."""
    y_names, x_names = names
    cell_width, cell_height = 64, 32
    label = label_width(y_names)
    top_label = label_width(x_names)
    left = SIDE_TITLE_ROOM + label + 14
    top = 0.65 * top_label + 24
    grid_right = left + cell_width * len(x_names)
    grid_bottom = top + cell_height * len(y_names)
    fullest = int(counts.max())
    lowest_of_step = count_steps(fullest)
    width = max(WIDTH, grid_right + 0.8 * top_label, grid_right + 160)
    height = max(grid_bottom + 40, top + 24 + 18 * len(lowest_of_step))
    parts = [svg_start("category-heatmap", width, height, artifact_id, title, source),
             side_title(SIDE_TITLE_X, top + cell_height * len(y_names) / 2, titles[0]),
             f'<text class="axis-title" x="{px(left + cell_width * len(x_names) / 2)}" '
             f'y="{px(grid_bottom + 24)}" text-anchor="middle">'
             f"{_fitted_title(titles[1], cell_width * len(x_names))}</text>"]
    for column, name in enumerate(x_names):
        across = left + column * cell_width + cell_width / 2
        parts.append(f'<text class="label" transform="translate({px(across)},{px(top - 8)}) '
                     f'rotate(-40)">{_short_text(name)}<title>{escaped_text(name)}</title>'
                     "</text>")
    step_of_count = np.searchsorted(lowest_of_step, counts, side="right") - 1
    shades = spread_steps(len(lowest_of_step))
    for row, first in enumerate(y_names):
        down = top + row * cell_height
        parts.append(row_label(first, left - 8, down + cell_height / 2 + 4))
        for column, second in enumerate(x_names):
            count = int(counts[row, column])
            shade = "empty"
            ink = "on-light"
            if count > 0:
                step = shades[int(step_of_count[row, column])]
                shade = scale_class_of(step)
                if step in DARK_STEPS:
                    ink = "on-dark"
            across = left + column * cell_width
            words = f"{titles[0]} {first}, {titles[1]} {second}: {count_of(count, 'row')}"
            parts.append(f'<rect class="cell {shade}" x="{px(across + 1)}" '
                         f'y="{px(down + 1)}" width="{cell_width - 2}" '
                         f'height="{cell_height - 2}"><title>{escaped_text(words)}</title>'
                         "</rect>")
            parts.append(text_mark(across + cell_width / 2, down + cell_height / 2 + 4,
                                   number_text(count), f"cell-value {ink}", anchor="middle"))
    parts += count_key(grid_right + 24, top, lowest_of_step, fullest, "Rows in each cell")
    parts.append("</svg>")
    return "".join(parts)


# --- The frame every graph is drawn in ------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class Frame:
    """Where a graph's plot sits in its SVG, in px, and the values its edges stand for: x
    from `x_low` at its left to `x_high` at its right, y from `y_low` at its bottom to
    `y_high` at its top."""

    left: float
    top: float
    width: float
    height: float
    x_low: float = 0.0
    x_high: float = 1.0
    y_low: float = 0.0
    y_high: float = 1.0


def _frame_at(left: float, top: float, width: float, height: float) -> Frame:
    """A plot's place in its SVG, its values set later."""
    return Frame(left=left, top=top, width=width, height=height)


def x_of(frame: Frame, value: float | np.ndarray) -> float | np.ndarray:
    """Where `value` sits across the plot, in px: a straight-line map of the value."""
    return frame.left + (value - frame.x_low) / (frame.x_high - frame.x_low) * frame.width


def y_of(frame: Frame, value: float | np.ndarray) -> float | np.ndarray:
    """Where `value` sits down the plot, in px, larger values higher."""
    return frame.top + (frame.y_high - value) / (frame.y_high - frame.y_low) * frame.height


def svg_start(kind: str, width: float, height: float, artifact_id: str, title: str,
              source_line: str) -> str:
    """A graph's opening tag, named by its figure's caption, then its title, which names it
    where it stands alone and is its tooltip, and its Source line as its description, so
    the standalone SVG file says where it came from."""
    return (f'<svg class="chart {kind}" width="{px(width)}" height="{px(height)}" '
            f'viewBox="0 0 {px(width)} {px(height)}" role="img" '
            f'aria-labelledby="{escaped_text(caption_id_of(artifact_id))}">'
            f"<title>{escaped_text(title)}</title><desc>{escaped_text(source_line)}</desc>")


def y_axis(frame: Frame, ticks: list[float], title: str) -> list[str]:
    """A grid line across the plot at each of `ticks`, labelled on the left, and the axis's
    title turned up the left side."""
    parts = []
    for value in ticks:
        down = y_of(frame, value)
        parts.append(line_mark("grid", frame.left, down, frame.left + frame.width, down))
        parts.append(text_mark(frame.left - 6, down + 4, number_text(value), anchor="end"))
    parts.append(side_title(frame.left - 48, frame.top + frame.height / 2, title,
                            max(frame.height, 120.0)))
    return parts


def side_title(x: float, middle: float, title: str, length: float = 120.0) -> str:
    """An axis's title turned up the left side of a graph, centred at the height `middle`,
    `x` px from the left: cut to fit `length` px, its whole text then its tooltip."""
    return (f'<text class="axis-title" transform="translate({px(x)},{px(middle)}) '
            f'rotate(-90)" text-anchor="middle">{_fitted_title(title, length)}</text>')


def _fitted_title(title: str, length: float) -> str:
    """An axis title's text, escaped, cut to fit `length` px (never shorter than a label);
    where it is cut, its whole text follows as its tooltip."""
    shown = cut_text(title, max(LONGEST_LABEL, int(length / AXIS_TITLE_CHARACTER_WIDTH)))
    if shown == title:
        return escaped_text(title)
    return f"{escaped_text(shown)}<title>{escaped_text(title)}</title>"


def x_grid(frame: Frame, ticks: list[float]) -> list[str]:
    """A grid line down the plot at each of `ticks`."""
    return [line_mark("grid", x_of(frame, value), frame.top, x_of(frame, value),
                  frame.top + frame.height) for value in ticks]


def x_axis(frame: Frame, ticks: list[float], title: str) -> list[str]:
    """The axis line under the plot, labelled at each of `ticks`, and its title, cut to the
    axis's width with its whole text as its tooltip where it is longer."""
    bottom = frame.top + frame.height
    parts = [line_mark("axis", frame.left, bottom, frame.left + frame.width, bottom)]
    for value in ticks:
        parts.append(text_mark(x_of(frame, value), bottom + 15, number_text(value),
                           anchor="middle"))
    parts.append(f'<text class="axis-title" x="{px(frame.left + frame.width / 2)}" '
                 f'y="{px(bottom + 34)}" text-anchor="middle">'
                 f"{_fitted_title(title, frame.width)}</text>")
    return parts


def line_mark(mark_class: str, x1: float, y1: float, x2: float, y2: float) -> str:
    return (f'<line class="{mark_class}" x1="{px(x1)}" y1="{px(y1)}" x2="{px(x2)}" '
            f'y2="{px(y2)}"/>')


def text_mark(x: float, y: float, text: str, text_class: str = "", *, anchor: str = "start"
          ) -> str:
    """`text`, escaped, at (`x`, `y`)."""
    class_attribute = ""
    if text_class:
        class_attribute = f' class="{text_class}"'
    anchor_attribute = ""
    if anchor != "start":
        anchor_attribute = f' text-anchor="{anchor}"'
    return (f'<text{class_attribute} x="{px(x)}" y="{px(y)}"{anchor_attribute}>'
            f"{escaped_text(text)}</text>")


def legend_marks(left: float, top: float, entries: list[tuple[str, str]]) -> str:
    """A graph's legend from (`left`, `top`): one line for each series it draws, each
    `(mark, words)`, the mark's SVG drawn 24 px wide at the line's height (its own
    coordinates from 0, moved into place) and the words that name it after it."""
    parts = ['<g class="legend">']
    for line, (mark, words) in enumerate(entries):
        down = top + 15 * line
        parts.append(f'<g transform="translate({px(left)},{px(down - 4)})">{mark}</g>')
        parts.append(text_mark(left + 30, down, words))
    parts.append("</g>")
    return "".join(parts)


def row_label(name: str, right: float, y: float) -> str:
    """A level's or a column's name, ending at `right`, cut short if long, with its whole
    name as its tooltip."""
    return (f'<text class="label" x="{px(right)}" y="{px(y)}" text-anchor="end">'
            f"{_short_text(name)}<title>{escaped_text(name)}</title></text>")


def bar_row(name: str, value: float, tooltip: str, top: float, frame: Frame, *,
            shade: str = "bar") -> list[str]:
    """One row of horizontal bars, `BAR_ROW_HEIGHT` high, from `top`: `name` on its left, as
    `row_label` draws it, and where `value` is a number, its bar of the class `shade` from
    `frame`'s zero edge, with `tooltip`, plain text that `bar_row` escapes, as its tooltip. A
    row with no value keeps only its name."""
    parts = [row_label(name, frame.left - 8, top + BAR_ROW_HEIGHT / 2 + 4)]
    if not math.isfinite(value):
        return parts
    parts.append(f'<rect class="{shade}" x="{px(frame.left)}" y="{px(top + 4)}" '
                 f'width="{px(x_of(frame, value) - frame.left)}" height="{BAR_ROW_HEIGHT - 8}">'
                 f"<title>{escaped_text(tooltip)}</title></rect>")
    return parts


def _short_text(name: str) -> str:
    """`name`, escaped, cut as `cut_text` cuts it."""
    return escaped_text(cut_text(name))


def cut_text(text: str, most: int = LONGEST_LABEL) -> str:
    """`text` cut to `most` characters, ending in "…", where it is longer."""
    if len(text) > most:
        return f"{text[:most - 1]}…"
    return text


def label_width(names: list[str]) -> float:
    """About how wide, in px, the longest of `names` is drawn, cut as `_short_text` cuts it."""
    longest = max((len(name) for name in names), default=0)
    return min(longest, LONGEST_LABEL) * CHARACTER_WIDTH


def no_values_chart(kind: str, artifact_id: str, title: str, data: pd.DataFrame,
                    left_out: str, css: list[str], *, x_title: str, y_title: str, source: str,
                    series: list[str]) -> Chart:
    """A graph of a column with nothing to draw: its frame, saying so, with both its axes'
    titles."""
    parts = [svg_start(kind, WIDTH, 140, artifact_id, title, source),
             side_title(SIDE_TITLE_X, 70, y_title),
             text_mark(WIDTH / 2, 64, "No values to draw.", "label", anchor="middle"),
             text_mark(WIDTH / 2, 124, x_title, "axis-title", anchor="middle"), "</svg>"]
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title,
                            caption=f"There were no values to draw. {left_out}", n=0,
                            data=data, svg="".join(parts))
    return Chart(artifact=artifact, method="Nothing drawn", data_table=page.data_table(data),
                 css=css, x_title=x_title, y_title=y_title, series=series, legend=[],
                 source_line=source)


def _sample_words(sample: Sample) -> str:
    """How a sample was drawn, as a method says it: its seed only where rows were drawn."""
    if sample.size == sample.population:
        return sample.method
    return f"{sample.method}, seed {sample.seed}"


def left_out_sentence(count: int, why: str) -> str:
    """A caption's sentence on the rows left out, and why: "7 rows with no value were left
    out."."""
    if count == 0:
        return "No row was left out."
    if count == 1:
        return f"1 row {why} was left out."
    return f"{count_of(count, 'row')} {why} were left out."


# --- Numbers --------------------------------------------------------------------------------


def px(value: float) -> str:
    """A coordinate or a length, to six significant figures: close enough that a mark's
    drawn size keeps its data's proportions, however small the mark. It is the SVG's own
    markup, never text a person reads, which `number_text` writes."""
    return f"{float(value):.6g}"


def _round_step(rough: float) -> float:
    """The round number (1, 2, 2.5 or 5 times a power of ten) at or just above `rough`."""
    power = 10.0 ** math.floor(math.log10(rough))
    for multiple in (1.0, 2.0, 2.5, 5.0):
        if rough <= multiple * power * (1 + 1e-9):
            return multiple * power
    return 10.0 * power


def _label_step(low: float, high: float) -> float:
    """How far apart the labels from `low` to `high` are: about a fifth of the range, a round
    number, and never finer than number_text writes the largest of them, so that each label
    says its own number. Past 1,000 number_text writes whole numbers and below it four
    significant figures, so labels 0.5 apart near 1,000 step 1 instead, and 0.25 apart near
    100 step 0.5 instead of reading 100.2, 100.5, 100.8."""
    step = _round_step((high - low) / 5)
    size = max(abs(low), abs(high))
    finest = 1.0 if size >= 1000 else 10.0 ** (math.floor(math.log10(size)) - 3)
    if step < finest * (1 - 1e-9):
        return finest
    if math.isclose(step, 2.5 * finest):
        return 5.0 * finest
    return step


def _spread(low: float, high: float) -> tuple[float, float]:
    """`low` and `high`, moved half a unit apart where they are one value."""
    if high > low:
        return low, high
    return low - 0.5, high + 0.5


def ticks_of(low: float, high: float) -> list[float]:
    """About five round numbers from `low` to `high`, inside them, for an axis's labels."""
    low, high = _spread(low, high)
    step = _label_step(low, high)
    first = math.ceil(low / step - 1e-9)
    last = math.floor(high / step + 1e-9)
    return [index * step for index in range(first, last + 1)]


def nice_range(low: float, high: float) -> tuple[float, float, list[float]]:
    """A range from a round number at or below `low` to one at or above `high`, and about
    five round numbers across it for its labels."""
    low, high = _spread(low, high)
    step = _label_step(low, high)
    first = math.floor(low / step + 1e-9)
    last = math.ceil(high / step - 1e-9)
    ticks = [index * step for index in range(first, last + 1)]
    return ticks[0], ticks[-1], ticks


def _ticks_from_zero(highest: int) -> list[float]:
    """A count axis's labels: round whole numbers from zero to the first at or above
    `highest`."""
    step = max(1.0, _round_step(max(highest, 1) / 5))
    last = max(1, math.ceil(highest / step - 1e-9))
    return [index * step for index in range(last + 1)]
