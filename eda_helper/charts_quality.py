"""Draw the graphs of quality: capability against the specification limits, Pareto charts,
and each column's missing share.

`capability_chart` draws a measure's histogram with each spec limit stated, the target where
one is, and a fitted shape: the normal where the capability reading took it (its Q-Q
correlation at least `capability.QQ_CORRELATION_FLOOR`), else the family whose percentiles the
reading took, else (where the reading took the data's own percentiles, which rest on no
shape) the family with the lowest AIC. `pareto_chart` draws a category's levels by rows, or
by a weight's sum, largest first, at most `PARETO_BARS` bars with "Other" always last, and a
cumulative-share line; each bar's share and its interval are in its table, not on the chart.
`missing_shares_chart` draws each column's share of missing values with its interval, a
panel for each set of rows counted, such as the Raw and the Clean Training rows.

Each returns a `charts_distributions.Chart`, held to the chart contract that module states:
its own title, axis titles, legend and Source line; bars from zero; colours only through the
page module's tokens, by class.

Memory: the histogram and the Pareto's counts read a slice of rows at a time; the fitted
shape is fitted to the measure's present values, as the capability reading was.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from . import page
from .cache import SLICE_ROWS, Histogram, histogram_of, rows_per_level
from .capability import QQ_CORRELATION_FLOOR, Capability
from .charts_distributions import (BARS_CSS, FRAME_CSS, WIDTH, Chart, DrawnFor, Frame,
                                   axis_title_of, cut_text, groups_of, histogram_bar_marks,
                                   in_units_of, left_out_sentence, legend_marks, line_mark,
                                   nice_range, no_values_chart, px,
                                   side_title, source_line_of, svg_start, text_mark, x_axis,
                                   x_of, y_axis, y_of)
from .charts_findings import (DOTS_CSS, DotBlock, DotPanel, dots_svg, largest_drawn,
                              wilson_interval)
from .intervals import level_text
from .page import escaped_text
from .records import ArtifactData
from .refusals import refuse
from .suite_distributions import DISTRIBUTIONS, Fit, fit_normal, fits_of, shape_of
from .text import number_text, percent_text
from .wording import count_of

# The most bars a Pareto chart draws, the rest gathered as one.
PARETO_BARS = 20
# The most columns the missing shares graph draws, those with the largest share.
MISSING_COLUMNS_DRAWN = 30
# The points the fitted shape's curve is drawn through, across the whole plot.
SHAPE_POINTS = 120
# The seed of the sample the families are fitted on where the reading took the data's own
# percentiles. The sample is drawn only where there are more values than the distributions
# suite fits on (200,000); below that every value is fitted.
SHAPE_SEED = 0
# The longest level name a Pareto's bar is labelled with, the whole name its tooltip.
PARETO_LABEL = 16

# The legend's key of a bar, filled by each chart's `.bar-key` rule.
BAR_KEY = '<rect class="bar-key" x="0" y="-5" width="24" height="10"/>'

# Capability: the fitted shape, the dashed spec limits and the solid target.
CAPABILITY_CSS = """\
.capability .bar-key{fill:var(--series-1)}
.capability .fitted-shape,.capability .fitted-key{fill:none;stroke:var(--series-2);\
stroke-width:2}
.capability .spec-limit{stroke:var(--limit);stroke-width:1.5;stroke-dasharray:5 4}
.capability .target{stroke:var(--reference);stroke-width:1.5}"""
# The Pareto chart: its bars, and the cumulative-share line with a point at each bar.
PARETO_CSS = """\
.pareto .bar-key{fill:var(--series-1)}
.pareto .cumulative,.pareto .cumulative-key{fill:none;stroke:var(--series-2);stroke-width:2}
.pareto .share-point{fill:var(--series-2)} .pareto .share-point:hover{opacity:.6}"""


# --- Capability -------------------------------------------------------------------------------


def capability_chart(values: np.ndarray, reading: Capability, column: str, artifact_id: str,
                     *, drawn_for: DrawnFor) -> Chart:
    """The histogram of the measure `values`, named `column`, read by `reading`
    (`capability.capability_of` on the same values): each bar from zero, a dashed line at each
    spec limit stated, a solid line at the target where one is, and a fitted shape, scaled to
    the rows each bin would be expected to hold. The shape is the one `reading` took: the
    normal where its Q-Q correlation is at least `capability.QQ_CORRELATION_FLOOR`, else the
    family whose percentiles the indices read. Where the indices read the data's own
    percentiles (`capability.PERCENTILE_METHOD_VALUES` values or more), they rest on no shape,
    and the curve is the family with the lowest AIC. Missing values are left out."""
    histogram = histogram_of(values)
    rows = len(values)
    present = np.asarray(values, dtype=np.float64)
    present = present[~np.isnan(present)]
    fit = _shape_fit_of(present, reading)
    shape = shape_of(fit)
    x_title = axis_title_of(column, drawn_for)
    title = f"Capability of {column} against its spec limits"
    source = source_line_of(drawn_for, [column], histogram.n, rows - histogram.n, artifact_id)
    family = f"fitted {fit.distribution}"
    height = 330
    parts = [svg_start("capability", WIDTH, height, artifact_id, title, source)]
    parts += _capability_marks(histogram, shape, reading, x_title,
                               Frame(left=64, top=46, width=WIDTH - 88, height=height - 98,
                                     x_low=0.0, x_high=1.0, y_low=0.0, y_high=1.0))
    parts.append(legend_marks(64, 14, [
        (BAR_KEY, "rows in each bin"),
        (line_mark("fitted-key", 0, 0, 24, 0), family)]))
    parts.append("</svg>")
    caption = (f"Each bar counts the rows whose {column} falls in its bin; bars start at "
               f"zero. The curve is the {fit.distribution} fitted to them, scaled to the "
               f"rows each bin would be expected to hold. {_limits_sentence(reading)} "
               f"{left_out_sentence(rows - histogram.n, 'with no value')}")
    edges = histogram.edges
    data = pd.DataFrame({"bin start": edges[:-1], "bin end": edges[1:],
                         "rows": histogram.counts,
                         "expected rows": histogram.n * np.diff(shape.cdf(edges))})
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=histogram.n, data=data, svg="".join(parts))
    return Chart(artifact=artifact, method=_capability_method(histogram, fit, reading),
                 data_table=page.data_table(data),
                 css=[FRAME_CSS, BARS_CSS, CAPABILITY_CSS], x_title=x_title, y_title="rows",
                 series=[column, family], legend=["rows in each bin", family],
                 source_line=source)


def _shape_fit_of(present: np.ndarray, reading: Capability) -> Fit:
    """The fitted shape `reading` rests on: the normal where it fits, else the family the
    percentile method read, else (where it read the data's own percentiles) the continuous
    family the distributions suite ranks first by AIC."""
    if reading.percentile is None:
        return fit_normal(present)
    if reading.percentile.source != "data":
        return next(row.function(present) for row in DISTRIBUTIONS
                    if row.name == reading.percentile.source)
    fits = fits_of(present, "numeric", SHAPE_SEED)
    return next(fit for fit in fits.fits
                if not fit.discrete and fits.aic_ranks[fit.distribution] == 1)


def _capability_marks(histogram: Histogram, shape: stats.rv_continuous, reading: Capability,
                      x_title: str, place: Frame) -> list[str]:
    """The histogram's bars, the fitted shape over them and the spec limits and target, at
    `place`, across a range that holds every bin, limit and target."""
    edges = histogram.edges
    marks = [value for value in (reading.lower, reading.upper, reading.target)
             if value is not None]
    x_low, x_high, x_ticks = nice_range(min([float(edges[0]), *marks]),
                                        max([float(edges[-1]), *marks]))
    width = float(edges[1] - edges[0])
    shape_x = np.linspace(x_low, x_high, SHAPE_POINTS)
    curve = histogram.n * width * shape.pdf(shape_x)
    _, y_high, y_ticks = nice_range(0.0, max(float(histogram.counts.max()),
                                             float(np.nanmax(curve))))
    frame = Frame(left=place.left, top=place.top, width=place.width, height=place.height,
                  x_low=x_low, x_high=x_high, y_low=0.0, y_high=y_high)
    parts = y_axis(frame, y_ticks, "rows") + histogram_bar_marks(histogram, frame)
    baseline = y_of(frame, 0.0)
    points = " ".join(f"{px(x_of(frame, float(x)))},{px(y_of(frame, float(y)))}"
                      for x, y in zip(shape_x, curve, strict=True) if np.isfinite(y))
    parts.append(f'<polyline class="fitted-shape" points="{points}"><title>The fitted shape, '
                 "scaled to the rows each bin would be expected to hold</title></polyline>")
    for mark_class, name, value in (("spec-limit", "LSL", reading.lower),
                                    ("spec-limit", "USL", reading.upper),
                                    ("target", "target", reading.target)):
        if value is None:
            continue
        line_x = x_of(frame, value)
        label = f"{name} {number_text(value)}"
        parts.append(f'<line class="{mark_class}" x1="{px(line_x)}" y1="{px(frame.top)}" '
                     f'x2="{px(line_x)}" y2="{px(baseline)}"><title>'
                     f"{escaped_text(label)}</title></line>")
        parts.append(text_mark(line_x, frame.top - 4, label, "label", anchor="middle"))
    parts.append(line_mark("baseline", frame.left, baseline, frame.left + frame.width,
                           baseline))
    parts += x_axis(frame, x_ticks, x_title)
    return parts


def _limits_sentence(reading: Capability) -> str:
    """What a caption says of the spec limits and the target drawn."""
    stated = [f"{name} {number_text(value)}" for name, value in
              (("the lower spec limit (LSL)", reading.lower),
               ("the upper spec limit (USL)", reading.upper), ("the target", reading.target))
              if value is not None]
    marked = "Dashed lines mark the spec limits"
    if reading.target is not None:
        marked += " and a solid line the target"
    return f"{marked}: {', '.join(stated)}."


def _capability_method(histogram: Histogram, fit: Fit, reading: Capability) -> str:
    """How the capability graph was drawn, for its caption: its bins and its fitted shape."""
    width = number_text(float(histogram.edges[1] - histogram.edges[0]))
    qq = number_text(reading.qq_correlation)
    floor = number_text(QQ_CORRELATION_FLOOR)
    if reading.percentile is None:
        why = (f"the normal, as its Q-Q correlation ({qq}) is at least {floor}, the shape "
               "the indices read")
    elif reading.percentile.source == "data":
        why = (f"the {fit.distribution}, the family with the lowest AIC; the indices read the "
               "data's own percentiles, not this curve")
    else:
        why = (f"the {fit.distribution}, the family whose percentiles the indices read, as "
               f"the normal's Q-Q correlation ({qq}) is below {floor}")
    return f"{histogram.rule}, each {width} wide; the curve is {why}"


# --- The Pareto chart -------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _Tally:
    """A category's levels as a Pareto reads them: each level's `rows`, its `totals` (its
    rows, or its sum of a weight), its `squared_weights` (the sum of each weight's square, the
    rows themselves with no weights, as a weight of 1 squares to 1), and the rows `left_out`
    (no level, or no weight)."""
    rows: np.ndarray
    totals: np.ndarray
    squared_weights: np.ndarray
    left_out: int


def pareto_chart(codes: np.ndarray, levels: list[str], column: str, artifact_id: str, *,
                 drawn_for: DrawnFor, weights: np.ndarray | None = None,
                 weight_column: str = "") -> Chart:
    """The Pareto chart of the category `column`: a bar from zero for each level's rows, or,
    with `weights` (the column `weight_column`), its sum of them, largest first; past
    `PARETO_BARS` levels, the largest `PARETO_BARS` - 1 and the rest summed as "Other",
    always last however large; and a line of the cumulative share over the bars. Each bar's
    share has its Wilson interval at the run's level in the table, not on the chart; with
    `weights`, at the effective rows the weights' spread leaves (`_effective_rows_of`). `codes`
    are the column's codes into `levels`, -1 for a missing value (a pandas categorical's
    `.cat.codes` and `.cat.categories`); a row with no level or no weight is left out.
    """
    tally = _tally_of(codes, len(levels), weights, weight_column)
    by = "rows" if weights is None else f"sum of {weight_column}"
    names, group_of_level = groups_of(levels, tally.totals, False, PARETO_BARS - 1)
    other_levels = int(np.count_nonzero(group_of_level == len(names) - 1)) if names else 0
    if names and names[-1].startswith("Other ("):
        names[-1] = "Other"
    group_rows = _summed(tally.rows, group_of_level, len(names)).astype(np.int64)
    group_totals = _summed(tally.totals, group_of_level, len(names))
    if weights is None:
        group_totals = group_rows
    drawn = int(group_rows.sum())
    weight_words = "" if weights is None else f" or {weight_column}"
    columns = [column] if weights is None else [column, weight_column]
    source = source_line_of(drawn_for, columns, drawn, tally.left_out, artifact_id,
                            left_out_because=f"no {column}{weight_words}")
    title = (f"Rows by {column}" if weights is None
             else f"Sum of {weight_column} by {column}")
    x_title = axis_title_of(column, drawn_for)
    y_title = by if weights is None else in_units_of(by, weight_column, drawn_for)
    data = _pareto_table(names, group_totals,
                         _summed(tally.squared_weights, group_of_level, len(names)), by,
                         drawn_for.level)
    left_out_text = left_out_sentence(tally.left_out, f"with no {column}{weight_words}")
    css = [FRAME_CSS, BARS_CSS, PARETO_CSS]
    if drawn == 0 or group_totals.sum() <= 0:
        return no_values_chart("pareto", artifact_id, title, data, left_out_text, css,
                               x_title=x_title, y_title=y_title, source=source, series=[by])
    svg = _pareto_svg(names, group_totals, by, artifact_id, title, source, x_title, y_title)
    caption = (f"Each bar is one level of {column}, by its {by}, largest first; bars start at "
               f"zero. The line is the cumulative share, on the right. "
               f"{_other_sentence(names, other_levels)}{left_out_text}")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=drawn, data=data, svg=svg)
    return Chart(artifact=artifact,
                 method=_pareto_method(by, weights is not None, drawn_for.level),
                 data_table=page.data_table(data), css=css, x_title=x_title, y_title=y_title,
                 series=[by, "cumulative share"], legend=[by, "cumulative share"],
                 source_line=source)


def _tally_of(codes: np.ndarray, level_count: int, weights: np.ndarray | None,
              weight_column: str) -> _Tally:
    """The Pareto's `_Tally` of `codes`, with `weights` where given, each pass a slice of
    rows at a time."""
    per_level = rows_per_level(codes, level_count, weights)
    rows = per_level[1:]
    if weights is None:
        as_float = rows.astype(np.float64)
        return _Tally(rows=rows, totals=as_float, squared_weights=as_float,
                      left_out=int(per_level[0]))
    totals = np.zeros(level_count + 1)
    squared = np.zeros(level_count + 1)
    for start in range(0, len(codes), SLICE_ROWS):
        part = np.asarray(codes[start:start + SLICE_ROWS]).astype(np.int64) + 1
        weight = np.asarray(weights[start:start + SLICE_ROWS], dtype=np.float64)
        missing = np.isnan(weight)
        if (weight[~missing] < 0).any():
            refuse(f"Each row's {weight_column} must be at least 0 for a Pareto chart to "
                   f"sum it, and some here are below 0.")
        weight = np.where(missing | (part == 0), 0.0, weight)
        totals += np.bincount(part, weights=weight, minlength=level_count + 1)
        squared += np.bincount(part, weights=weight ** 2, minlength=level_count + 1)
    return _Tally(rows=rows, totals=totals[1:], squared_weights=squared[1:],
                  left_out=int(per_level[0]))


def _summed(per_level: np.ndarray, group_of_level: np.ndarray, groups: int) -> np.ndarray:
    """`per_level` summed into each group, a level of group -1 left out."""
    kept = group_of_level >= 0
    return np.bincount(group_of_level[kept], weights=per_level[kept], minlength=groups)


def _other_sentence(names: list[str], other_levels: int) -> str:
    """What a Pareto's caption says of its Other bar, where it has one."""
    if not names or names[-1] != "Other":
        return ""
    return (f"Past {PARETO_BARS} levels, the {PARETO_BARS - 1} largest are drawn and the "
            f"other {other_levels} summed into one Other bar, always last. ")


def _pareto_table(names: list[str], totals: np.ndarray, squared_weights: np.ndarray, by: str,
                  level: float) -> pd.DataFrame:
    """The Pareto's table: each bar's level, its `totals` (rows, or a weight's sum), its share
    with its Wilson interval at `level` at its effective rows (`_effective_rows_of`), and the
    cumulative share. A share read from less than one effective row has no interval."""
    total = float(totals.sum())
    share = totals / total if total > 0 else np.zeros(len(totals))
    effective = np.rint(_effective_rows_of(share, total, squared_weights)).astype(np.int64)
    ends = [_share_ends(part, rows, level)
            for part, rows in zip(share.tolist(), effective.tolist(), strict=True)]
    low = [end[0] for end in ends]
    high = [end[1] for end in ends]
    return pd.DataFrame({"level": names, by: totals, "share": share, "share low": low,
                         "share high": high, "cumulative share": np.cumsum(share)})


def _effective_rows_of(share: np.ndarray, total: float, squared_weights: np.ndarray
                       ) -> np.ndarray:
    """The rows each bar's share is as sure as: its variance as a share of rows, p(1 - p),
    over its linearised variance as a ratio of weight sums, ((1 - p)^2 s + p^2 (S - s)) / T^2,
    where s is the bar's sum of squared weights, S every bar's and T the weights' total. With
    no weights each square is a row, and this is the rows drawn."""
    others = squared_weights.sum() - squared_weights
    linearised = (1 - share) ** 2 * squared_weights + share ** 2 * others
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = share * (1 - share) * total ** 2 / linearised
    return np.where(linearised > 0, ratio, squared_weights.sum())


def _share_ends(share: float, rows: int, level: float) -> tuple[float, float]:
    """The ends of `share`'s Wilson interval at `level`, read as round(`share` x `rows`) of
    `rows` rows; none below one row."""
    if rows < 1:
        return math.nan, math.nan
    return wilson_interval(round(share * rows), rows, level)


def _pareto_svg(names: list[str], totals: np.ndarray, by: str, artifact_id: str, title: str,
                source: str, x_title: str, y_title: str) -> str:
    """The Pareto's SVG: a bar from zero for each level of `names` at its `totals`, largest
    first, Other last, labelled under it, the cumulative share's line over them on its own
    axis on the right, and a legend above."""
    height = 372
    _, y_high, ticks = nice_range(0.0, float(totals.max()))
    frame = Frame(left=72, top=48, width=WIDTH - 140, height=200, x_low=0.0,
                  x_high=float(len(names)), y_low=0.0, y_high=y_high)
    shares = totals / totals.sum()
    parts = [svg_start("pareto", WIDTH, height, artifact_id, title, source)]
    parts += y_axis(frame, ticks, y_title)
    parts.append(legend_marks(frame.left, 14, [
        (BAR_KEY, by),
        (line_mark("cumulative-key", 0, 0, 24, 0), "cumulative share")]))
    baseline = y_of(frame, 0.0)
    right = frame.left + frame.width
    slot = frame.width / len(names)
    points = []
    for position, (name, value, share, cumulative) in enumerate(
            zip(names, totals.tolist(), shares.tolist(), np.cumsum(shares).tolist(),
                strict=True)):
        centre_x = frame.left + slot * (position + 0.5)
        top = y_of(frame, value)
        amount = count_of(int(value), "row") if by == "rows" else f"{by} {number_text(value)}"
        parts.append(f'<rect class="bar" x="{px(centre_x - slot * 0.35)}" y="{px(top)}" '
                     f'width="{px(slot * 0.7)}" height="{px(baseline - top)}"><title>'
                     f"{escaped_text(name)}: {escaped_text(amount)} ({percent_text(share)})"
                     "</title></rect>")
        parts.append(f'<text class="label" transform="translate({px(centre_x + 3)},'
                     f'{px(baseline + 12)}) rotate(-45)" text-anchor="end">'
                     f"{escaped_text(cut_text(name, PARETO_LABEL))}<title>"
                     f"{escaped_text(name)}</title></text>")
        share_y = frame.top + frame.height * (1 - cumulative)
        points.append((centre_x, share_y, name, cumulative))
    line = " ".join(f"{px(point_x)},{px(share_y)}" for point_x, share_y, _, _ in points)
    parts.append(f'<polyline class="cumulative" points="{line}"/>')
    for point_x, share_y, name, cumulative in points:
        parts.append(f'<circle class="share-point" cx="{px(point_x)}" cy="{px(share_y)}" r="3">'
                     f"<title>Up to {escaped_text(name)}: {percent_text(cumulative)} of the "
                     "total</title></circle>")
    for share in (0.0, 0.25, 0.5, 0.75, 1.0):
        share_y = frame.top + frame.height * (1 - share)
        parts.append(line_mark("axis", right, share_y, right + 4, share_y))
        parts.append(text_mark(right + 7, share_y + 4, percent_text(share)))
    parts.append(line_mark("axis", right, frame.top, right, baseline))
    parts.append(side_title(WIDTH - 12, frame.top + frame.height / 2, "cumulative share"))
    parts.append(line_mark("baseline", frame.left, baseline, right, baseline))
    parts.append(f'<text class="axis-title" x="{px(frame.left + frame.width / 2)}" '
                 f'y="{px(height - 10)}" text-anchor="middle">'
                 f"{escaped_text(cut_text(x_title, int(frame.width / 6.8)))}</text>")
    parts.append("</svg>")
    return "".join(parts)


def _pareto_method(by: str, weighted: bool, level: float) -> str:
    """How the Pareto was drawn, for its caption."""
    interval = (f"each share's {level_text(level)} Wilson interval in the table, from share "
                "low to share high, taking the rows as independent")
    if weighted:
        interval += (", at the effective rows the weights' spread leaves: fewer than the rows "
                     "where a few rows carry most of the weight")
    return (f"Levels by {by}, largest first, at most {PARETO_BARS} bars with the rest as "
            f"Other, last; {interval}")


# --- Each column's missing share --------------------------------------------------------------


def missing_shares_chart(counts: pd.DataFrame, artifact_id: str, *,
                         drawn_for: DrawnFor) -> Chart:
    """Each column's share of missing values, in %, with its Wilson interval at the run's
    level: `counts` has a row per set of rows counted and column, with the columns `part`
    (the set's name, such as "Raw Training", each a panel, in order), `column`, `missing` and
    `rows` (the rows counted). Every panel is on one axis, from 0%. The
    `MISSING_COLUMNS_DRAWN` columns with the largest share in any panel are drawn, largest
    first; a column a panel didn't count has no dot there."""
    counted = counts.assign(share=counts["missing"] / counts["rows"].where(counts["rows"] > 0))
    order = counted.groupby("column", sort=False)["share"].max().sort_values(
        ascending=False, kind="stable")
    drawn, cut = largest_drawn(order, MISSING_COLUMNS_DRAWN, "columns", "share")
    records, panels = [], []
    for part, rows_of_part in counted.groupby("part", sort=False):
        panel, drawn_rows = _missing_share_panel(part, rows_of_part, drawn, drawn_for.level)
        panels.append(panel)
        records += drawn_rows
    block = DotBlock(labels=drawn, hollow=[False] * len(drawn), panels=panels)
    title = "Missing share by column"
    most = int(counts["rows"].max()) if len(counts) else 0
    source = source_line_of(drawn_for, drawn, most, 0, artifact_id)
    caption = (f"Each dot is the share of a column's values that are missing, of the rows "
               f"counted, and its line the {level_text(drawn_for.level)} Wilson interval. "
               "Every panel is on one axis, the columns largest first; a column a panel didn't "
               f"count reads \"no estimate\" there, and its tooltip says why.{cut}")
    data = pd.DataFrame(records, columns=["part", "column", "missing", "rows", "missing %",
                                          "low %", "high %"])
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=most, data=data,
                            svg=dots_svg("missing-shares", artifact_id, (title, source),
                                         drawn_for.level, [block], shared_axis=True,
                                         y_title="column"))
    return Chart(artifact=artifact,
                 method=(f"Wilson score intervals at {level_text(drawn_for.level)}, which "
                         "treat the rows as independent; one axis"),
                 data_table=page.data_table(data), css=[FRAME_CSS, DOTS_CSS],
                 x_title="missing values, % of rows", y_title="column",
                 series=["missing share"], legend=[], source_line=source)


def _missing_share_panel(part: object, rows_of_part: pd.DataFrame, drawn: list[str],
                         level: float) -> tuple[DotPanel, list[dict[str, object]]]:
    """`missing_shares_chart`'s panel of the set of rows `part`: each of `drawn`'s missing
    share in `rows_of_part`, with its interval at `level`; and each drawn share's row of the
    data behind the graph."""
    by_column = {row["column"]: row for row in rows_of_part.to_dict("records")}
    estimates, lows, highs, notes, records = [], [], [], [], []
    for column in drawn:
        row = by_column.get(column)
        if row is None or row["rows"] == 0:
            estimates.append(math.nan)
            lows.append(math.nan)
            highs.append(math.nan)
            notes.append("no rows counted" if row is not None else "not counted here")
            continue
        low, high = wilson_interval(int(row["missing"]), int(row["rows"]), level)
        estimates.append(100 * row["share"])
        lows.append(100 * low)
        highs.append(100 * high)
        notes.append(f"{count_of(int(row['missing']), 'missing value')} of "
                     f"{count_of(int(row['rows']), 'row')}")
        records.append({"part": part, "column": column, "missing": int(row["missing"]),
                        "rows": int(row["rows"]), "missing %": estimates[-1],
                        "low %": lows[-1], "high %": highs[-1]})
    return DotPanel(heading=str(part), name=str(part), axis_title="missing values, % of rows",
                    estimates=estimates, lows=lows, highs=highs, notes=notes, reference=0.0,
                    reference_name=""), records
