"""Draw the fixed graphs from saved model predictions, scores and costs."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from itertools import chain
from math import isfinite

import pandas as pd

from . import page
from .charts_distributions import (
    BAR_ROW_HEIGHT, BARS_CSS, FRAME_CSS, WIDTH, Chart, DrawnFor, Frame, axis_title_of, bar_row,
    in_units_of, label_width, legend_marks, line_mark, nice_range, no_values_chart, px,
    row_label, side_title, source_line_of, svg_start, x_axis, x_of, y_axis, y_of,
)
from .performance_log import SEARCHES
from .records import ArtifactData, CostCurve, LearningCurve, ModelCurve, SearchPath
from .text import number_text
from .wording import count_of, level_words

MODEL_CHART_CSS = """\
.model-chart .curve{fill:none;stroke:var(--series-1);stroke-width:2.5}
.model-chart .point{fill:var(--series-1)}
.model-chart .individuals{opacity:.4}
.model-chart .individual,.model-chart .individual-key{
  fill:none;stroke:var(--reference);stroke-width:1
}
.model-chart .band{fill:var(--band)}
.model-chart .interval{stroke:var(--reference);stroke-width:1.5}
.model-chart .chosen{stroke:var(--series-2);stroke-width:2}
.model-chart .half{stroke:var(--reference);stroke-width:1.5;stroke-dasharray:5 4}
.model-chart .kept{fill:var(--series-2)}
.model-chart .point.black-box{fill:var(--surface);stroke:var(--series-2);stroke-width:1.5}
.model-chart .point.both{fill:var(--series-3)}"""
CSS = [MODEL_CHART_CSS]
_MEAN_PREDICTION = "Mean prediction"
_INDIVIDUAL = "Individual predictions"
_VALIDATION_SCORE = "Validation score"
_EXPECTED_COST = "Expected cost per row"
_INTERVAL_LOW = "Interval low"
_INTERVAL_HIGH = "Interval high"


def model_curve_chart(curve: ModelCurve, target: str, artifact_id: str, *,
                      drawn_for: DrawnFor, rows_drawn: int, rows_left_out: int,
                      yes_no: bool = False) -> Chart:
    """Draw the average and individual predictions for the sampled rows behind the curve."""
    predictor = curve.predictor
    values = curve.values
    individuals = curve.individual_predictions
    data = pd.DataFrame({
        "Predictor value": values, _MEAN_PREDICTION: curve.average_predictions,
        **{f"Individual prediction {index}": line for index, line in enumerate(individuals, 1)},
    })
    x_title = axis_title_of(predictor, drawn_for)
    y_title = in_units_of(f"Predicted {target}", target, drawn_for)
    if yes_no:
        y_title = f"Predicted chance of {target} being yes"
    source = source_line_of(drawn_for, [predictor, target], rows_drawn, rows_left_out,
                            artifact_id, left_out_because="outside the model curve sample")
    caption = (f"At each value of {predictor}, from its 5th to 95th Validation percentile, "
               f"the fitted {curve.model} model predicts for "
               f"the same {count_of(rows_drawn, 'row')} sampled for this graph, keeping each "
               "row's other Predictors at their original values. The solid line shows "
               "the mean prediction.")
    if individuals:
        caption += " Each faint line shows predictions for one row from that same sample."
    if yes_no:
        caption += " Each prediction is the chance of yes, on a scale from 0 to 1."
    caption += (" Outcomes in the world can vary differently. When Predictors move together, "
                "changing one alone can create combinations rarely seen in the data, making "
                "the curve less trustworthy.")
    if individuals:
        caption += " The CSV gives the values for every faint line."
    method = (f"Mean prediction over {count_of(rows_drawn, 'sampled row')} at "
              f"{count_of(len(values), 'Predictor value')}")

    def marks(frame: Frame) -> list[str]:
        parts = []
        if individuals:
            parts = ['<g class="individuals">']
            parts.extend(_individual_line(frame, values, line) for line in individuals)
            parts.append("</g>")
        parts.extend(_curve_marks(frame, values, curve.average_predictions, x_title, y_title))
        return parts

    entries = []
    if individuals:
        entries = [(line_mark("curve", 0, 0, 24, 0), _MEAN_PREDICTION),
                   (line_mark("individual-key", 0, 0, 24, 0), _INDIVIDUAL)]
    series = [_MEAN_PREDICTION]
    if entries:
        series = [label for _, label in entries]
    return _chart(artifact_id, f"Predicted {target} by {predictor} for {curve.model}",
                  x_title, y_title, source, caption, method, rows_drawn, data, values,
                  [*curve.average_predictions, *chain.from_iterable(individuals)], marks,
                  series=series, legend=entries, table_columns=list(data.columns[:2]))


def learning_curve_chart(curve: LearningCurve, artifact_id: str, *, drawn_for: DrawnFor,
                         score_title: str = _VALIDATION_SCORE, score_units: str = "",
                         validation_rows: int | None = None) -> Chart:
    """Draw the Validation score and its interval by Training size, labelled with its units."""
    x_title = "Training size, in rows"
    y_title = _title_with_units(score_title, score_units)
    sizes = curve.training_rows
    scores = curve.validation_scores
    intervals = curve.validation_intervals
    interval_label = level_words(drawn_for.level, "interval")
    data = _interval_table("Training rows", sizes, y_title, scores, intervals)
    caption = (f"Each point shows how {curve.model} scored on Validation after fitting at "
               f"that Training size. The vertical lines show the {interval_label} for each "
               "score. The figure's n counts Training sizes.")

    def marks(frame: Frame) -> list[str]:
        parts = []
        for size, (low, high) in zip(sizes, intervals, strict=True):
            if not (isfinite(low) and isfinite(high)):
                continue
            x = x_of(frame, size)
            interval = line_mark("interval", x, y_of(frame, low), x, y_of(frame, high))
            title = f"{interval_label}: {number_text(low)} to {number_text(high)}"
            parts.append(f"<g><title>{page.escaped_text(title)}</title>{interval}</g>")
        plotted = [(size, score) for size, score in zip(sizes, scores, strict=True)
                   if isfinite(score)]
        if plotted:
            xs, ys = zip(*plotted, strict=True)
            parts.extend(_curve_marks(frame, xs, ys, x_title, y_title))
        return parts

    source = _summary_source(drawn_for, data, artifact_id)
    if validation_rows is not None:
        source = source_line_of(replace(drawn_for, rows_noun="Validation rows"),
                                list(data.columns[:2]), validation_rows, 0, artifact_id)
    score_range = [score for score in chain(scores, chain.from_iterable(intervals))
                   if isfinite(score)]
    return _chart(artifact_id, f"Validation score by Training size for {curve.model}",
                  x_title, y_title, source, caption, "Refitted at each Training size",
                  len(data), data, [0, *sizes], score_range or [0.0], marks,
                  series=[y_title])


def cost_curve_chart(curve: CostCurve, artifact_id: str, *, drawn_for: DrawnFor) -> Chart:
    """Draw expected costs, their interval and both decision thresholds."""
    x_title = "Decision threshold"
    y_title = _title_with_units(_EXPECTED_COST, curve.units)
    thresholds = curve.thresholds
    costs = curve.expected_costs
    intervals = curve.intervals
    interval_label = level_words(drawn_for.level, "interval")
    chosen = f"Chosen threshold ({number_text(curve.chosen_threshold)})"
    half = "Threshold of 0.5"
    data = _interval_table(x_title, thresholds, y_title, costs, intervals)
    lows = data[_INTERVAL_LOW].tolist()
    highs = data[_INTERVAL_HIGH].tolist()
    data["Chosen threshold"] = curve.chosen_threshold
    data["Comparison threshold"] = 0.5
    caption = ("Each threshold is a cutoff on the model's predicted probability for calling a "
               "row positive. Expected cost per row reflects the stated costs and how often "
               f"each decision outcome occurs. The band shows the {interval_label} for that "
               "cost. The solid vertical line marks the cutoff chosen on Validation "
               f"({number_text(curve.chosen_threshold)}). The dashed line marks the comparison "
               "cutoff of 0.5. Confirmation is reserved for a separate check. The figure's n "
               "counts thresholds shown as points.")

    def marks(frame: Frame) -> list[str]:
        points = _points(frame, thresholds, lows)
        points += " " + _points(frame, thresholds[::-1], highs[::-1])
        parts = [f'<polygon class="band" points="{points}">'
                 f"<title>{page.escaped_text(interval_label)}</title></polygon>"]
        for mark, label, threshold in (("chosen", chosen, curve.chosen_threshold),
                                       ("half", half, 0.5)):
            x = x_of(frame, threshold)
            reference = line_mark(mark, x, frame.top, x, frame.top + frame.height)
            parts.append(f"<g><title>{page.escaped_text(label)}</title>{reference}</g>")
        return [*parts, *_curve_marks(frame, thresholds, costs, x_title, y_title)]

    entries = [(line_mark("curve", 0, 0, 24, 0), _EXPECTED_COST),
               ('<rect class="band" width="24" height="8" y="-4"/>', interval_label),
               (line_mark("chosen", 0, 0, 24, 0), chosen),
               (line_mark("half", 0, 0, 24, 0), half)]
    source = _summary_source(drawn_for, data, artifact_id)
    return _chart(artifact_id, "Expected cost per row by decision threshold", x_title, y_title,
                  source, caption, "Expected costs at the recorded decision thresholds",
                  len(data), data, [*thresholds, curve.chosen_threshold, 0.5],
                  [*costs, *lows, *highs], marks, series=[_EXPECTED_COST],
                  legend=entries)


def method_scores_chart(methods: pd.DataFrame, kept: str, measure: str, artifact_id: str, *,
                        drawn_for: DrawnFor) -> Chart:
    """Each forecasting method's MAE on the Validation weeks as a bar, smallest first, the
    kept method's in its own shade: `methods` holds a row per method, its `method`, `mae`
    and `mase`, as forecast saved them; the MAE is in the units of `measure`. A method with
    no MAE is listed and not drawn."""
    data = methods[["method", "mae", "mase"]].astype({"mae": float, "mase": float})
    data = data.sort_values("mae", na_position="last", kind="stable").reset_index(drop=True)
    names = [f"{method} (kept)" if method == kept else str(method)
             for method in data["method"]]
    x_title = in_units_of("MAE on the Validation weeks", measure, drawn_for)
    left = 40 + label_width(names)
    _, high, ticks = nice_range(0.0, float(data["mae"].max(skipna=True)))
    frame = Frame(left=left, top=16, width=WIDTH - left - 24, height=BAR_ROW_HEIGHT * len(data),
                  x_low=0.0, x_high=high, y_low=0.0, y_high=1.0)
    parts = [line_mark("grid", x_of(frame, tick), frame.top, x_of(frame, tick),
                       frame.top + frame.height) for tick in ticks]
    for place, (name, row) in enumerate(zip(names, data.to_dict("records"), strict=True)):
        tip = f"{name}, MASE {number_text(row['mase'])}; MAE: {number_text(row['mae'])}"
        parts += bar_row(name, row["mae"], tip, frame.top + BAR_ROW_HEIGHT * place, frame,
                         shade="bar kept" if row["method"] == kept else "bar")
    parts.append(line_mark("baseline", frame.left, frame.top, frame.left,
                           frame.top + frame.height))
    parts.append(side_title(16, frame.top + frame.height / 2, "method",
                            max(frame.height, 40.0)))
    parts += x_axis(frame, ticks, x_title)
    title = f"MAE on the Validation weeks by forecasting method, {measure}"
    source = _summary_source(drawn_for, data, artifact_id)
    height = frame.top + frame.height + 48
    caption = (f"Each bar is one method's mean absolute error (MAE) forecasting {measure} on "
               "the Validation weeks, smallest first: a shorter bar missed by less. The kept "
               f"method, {kept}, is in its own shade; it alone was scored on the Confirmation "
               "weeks. Each MASE is in the data table and the tooltip.")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=len(data), data=data,
                            svg="".join([svg_start("model-chart", WIDTH, height, artifact_id,
                                                   title, source), *parts, "</svg>"]))
    return Chart(artifact=artifact, method="Each method's MAE over the same Validation weeks",
                 data_table=page.data_table(data), css=[FRAME_CSS, BARS_CSS, *CSS],
                 x_title=x_title, y_title="method", series=["MAE"], legend=[],
                 source_line=source)


def search_path_chart(path: SearchPath, artifact_id: str, *, drawn_for: DrawnFor,
                      score_title: str = _VALIDATION_SCORE, score_units: str = "") -> Chart:
    """Draw the best Validation score so far by how many scores the search asked for, labelled
    with its units."""
    x_title = "Scores asked for"
    y_title = _title_with_units(f"Best {score_title} so far", score_units)
    fits = path.fits_spent
    scores = path.best_validation_scores
    data = pd.DataFrame({x_title: fits, y_title: scores})
    source = _summary_source(drawn_for, data, artifact_id)
    caption = ("Each point shows the best Validation score the search found after asking "
               "for that many. Confirmation is reserved for a separate check. The figure's n "
               "counts recorded checkpoints.")
    def marks(frame: Frame) -> list[str]:
        return _curve_marks(frame, fits, scores, x_title, y_title)

    return _chart(artifact_id, "Best Validation score so far by scores asked for",
                  x_title, y_title, source, caption,
                  "Best score at each recorded count of scores", len(data), data, [0, *fits],
                  scores, marks, series=[y_title])


def node_gains_chart(gains: pd.DataFrame, target: str, artifact_id: str, *, score_title: str,
                     score_units: str, drawn_for: DrawnFor) -> Chart:
    """What each Node adds in turn to the prediction of `target`, a row for each in order: the
    gain in the score over the Nodes before it as a point, with its paired interval, against a
    line at 0. `gains` holds each Node's `dataset`, `score`, `gain`, `gain_low` and
    `gain_high`; the first has no gain, so it is listed and not drawn, as is one with no
    score."""
    data = gains[["dataset", "score", "gain", "gain_low", "gain_high"]].reset_index(drop=True)
    names = [f"{place}. {name}" for place, name in enumerate(data["dataset"], start=1)]
    words = score_title if score_title.isupper() else score_title.lower()
    x_title = _title_with_units(f"Gain in {words}", score_units)
    interval_label = level_words(drawn_for.level, "interval")
    ends = [value for value in chain(data["gain"], data["gain_low"], data["gain_high"])
            if isfinite(value)]
    low, high, ticks = nice_range(min([0.0, *ends]), max([0.0, *ends]))
    left = 40 + label_width(names)
    frame = Frame(left=left, top=16, width=WIDTH - left - 24, height=BAR_ROW_HEIGHT * len(data),
                  x_low=low, x_high=high, y_low=0.0, y_high=1.0)
    bottom = frame.top + frame.height
    parts = [line_mark("grid", x_of(frame, tick), frame.top, x_of(frame, tick), bottom)
             for tick in ticks]
    parts.append(line_mark("baseline", x_of(frame, 0.0), frame.top, x_of(frame, 0.0), bottom))
    for place, (name, row) in enumerate(zip(names, data.to_dict("records"), strict=True)):
        middle = frame.top + BAR_ROW_HEIGHT * (place + 0.5)
        parts.append(row_label(name, frame.left - 8, middle + 4))
        parts += _gain_marks(frame, name, row, middle, interval_label)
    parts.append(side_title(16, frame.top + frame.height / 2, "Node",
                            max(frame.height, 40.0)))
    parts += x_axis(frame, ticks, x_title)
    title = f"Gain in Validation score by Node, in turn, for {target}"
    source = _summary_source(drawn_for, data, artifact_id)
    caption = ("Each point is the gain in the Validation score when a Node's columns join "
               "those of the Nodes above it: right of the line at 0 is better. The horizontal "
               f"lines show the {interval_label} for each gain. The first Node has none "
               "before it, so it has no gain. The figure's n counts the Nodes, not the rows "
               "they are scored on.")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=len(data), data=data,
                            svg="".join([svg_start("model-chart", WIDTH, bottom + 48,
                                                   artifact_id, title, source),
                                         *parts, "</svg>"]))
    return Chart(artifact=artifact, method="Refitted as each Node's columns are added",
                 data_table=page.data_table(data), css=[FRAME_CSS, BARS_CSS, *CSS],
                 x_title=x_title, y_title="Node", series=["Gain"], legend=[],
                 source_line=source)


def signal_recovered_chart(table: pd.DataFrame, target: str, artifact_id: str, *,
                           drawn_for: DrawnFor) -> Chart:
    """How much of the best gain found each model of `target` has, by how many Predictors it
    reads: a dot for each row of `table`, rows of the performance log on Confirmation, that has
    a `share_of_best`, at its `size`, in the look of the `search` it came from."""
    known = table[table["share_of_best"].notna()]
    x_title, y_title = "Predictors read", "Share of the best found, at most (%)"
    data = pd.DataFrame({"Model": known["full_name"], x_title: known["size"],
                         y_title: known["share_of_best"], "Search": known["search"]}
                        ).reset_index(drop=True)
    searches = [name for name in SEARCHES if (data["Search"] == name).any()]

    def marks(frame: Frame) -> list[str]:
        parts = []
        for row in data.to_dict("records"):
            words = (f"{row['Model']}; {x_title}: {number_text(row[x_title])}, "
                     f"{y_title}: {number_text(row[y_title])}, Search: {row['Search']}")
            parts.append(f'<circle class="point {row["Search"]}" '
                         f'cx="{px(x_of(frame, row[x_title]))}" '
                         f'cy="{px(y_of(frame, row[y_title]))}" r="4">'
                         f"<title>{page.escaped_text(words)}</title></circle>")
        return parts

    legend = None
    if len(searches) > 1:
        # A legend's dot isn't one of the models'.
        legend = [(f'<rect class="point {name}" x="8" y="-4" width="8" height="8" rx="4"/>',
                   f"Search: {name}") for name in searches]
    caption = ("Each dot is a model checked on Confirmation: how many Predictors it reads, and "
               "its gain over the baseline as a percent of the best gain of any model there. "
               "Above 0, the share is an estimate that tends to read too high, so read it as "
               "at most. Below 0, the model did worse than the baseline. The figure's n counts "
               "models.")
    source = _summary_source(drawn_for, data[[x_title, y_title]], artifact_id)
    return _chart(artifact_id, f"Signal recovered by model size, {target}", x_title, y_title,
                  source, caption, "Each model's gain over the baseline beside the best gain",
                  len(data), data, [0, *data[x_title]], [0, 100, *data[y_title]], marks,
                  series=searches, legend=legend)


def _gain_marks(frame: Frame, name: str, row: dict[str, object], middle: float,
                interval_label: str) -> list[str]:
    """One Node's gain as a point at the height `middle`, on its interval's line; nothing
    where it has no gain."""
    if not isfinite(row["gain"]):
        return []
    marks = []
    tip = [f"{name}; Gain: {number_text(row['gain'])}"]
    if isfinite(row["gain_low"]):
        marks.append(line_mark("interval", x_of(frame, row["gain_low"]), middle,
                               x_of(frame, row["gain_high"]), middle))
        tip.append(f"{interval_label} {number_text(row['gain_low'])} to "
                   f"{number_text(row['gain_high'])}")
    marks.append(f'<circle class="point" cx="{px(x_of(frame, row["gain"]))}" '
                 f'cy="{px(middle)}" r="4"/>')
    return [f"<g><title>{page.escaped_text(', '.join(tip))}</title>{''.join(marks)}</g>"]


def _title_with_units(title: str, units: str) -> str:
    if units:
        return f"{title}, in {units}"
    return title


def _interval_table(x_title: str, xs: Sequence[float], y_title: str, ys: Sequence[float],
                    intervals: list[tuple[float, float]]) -> pd.DataFrame:
    return pd.DataFrame({x_title: xs, y_title: ys, _INTERVAL_LOW: [low for low, _ in intervals],
                         _INTERVAL_HIGH: [high for _, high in intervals]})


def _summary_source(drawn_for: DrawnFor, data: pd.DataFrame, artifact_id: str) -> str:
    """Describe the summary table's drawn x and y values and how many it holds."""
    summary = replace(drawn_for, rows_noun="summary rows")
    return source_line_of(summary, list(data.columns[:2]), len(data), 0, artifact_id)


def _chart(artifact_id: str, title: str, x_title: str, y_title: str, source: str, caption: str,
           method: str, rows: int, data: pd.DataFrame, xs: Sequence[float], ys: Sequence[float],
           marks: Callable[[Frame], list[str]], *, series: list[str],
           legend: list[tuple[str, str]] | None = None,
           table_columns: list[str] | None = None) -> Chart:
    """Give the record's marks a common frame, caption, data table and Source line."""
    css = [FRAME_CSS, *CSS]
    if data.empty:
        return no_values_chart("model-chart", artifact_id, title, data, "", css,
                               x_title=x_title, y_title=y_title, source=source, series=[])
    x_low, x_high, x_ticks = nice_range(min(xs), max(xs))
    y_low, y_high, y_ticks = nice_range(min(ys), max(ys))
    frame = Frame(left=76, top=16, width=WIDTH - 100, height=252, x_low=x_low, x_high=x_high,
                  y_low=y_low, y_high=y_high)
    bottom = frame.top + frame.height
    entries = legend
    if entries is None:
        entries = []
    height = bottom + 48 + 15 * len(entries)
    parts = [svg_start("model-chart", WIDTH, height, artifact_id, title, source),
             *y_axis(frame, y_ticks, y_title), *marks(frame), *x_axis(frame, x_ticks, x_title)]
    if entries:
        parts.append(legend_marks(frame.left, bottom + 51, entries))
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption, n=rows,
                            data=data, svg="".join([*parts, "</svg>"]))
    table = (page.data_table(data) if table_columns is None
             else page.data_preview(data[table_columns]))
    return Chart(artifact=artifact, method=method, data_table=table, css=css,
                 x_title=x_title, y_title=y_title, series=series,
                 legend=[label for _, label in entries], source_line=source)


def _individual_line(frame: Frame, values: list[float], line: list[float]) -> str:
    """Keep the ends of each horizontal stretch, which draw the same line."""
    points = list(zip(values, line, strict=True))
    kept = [points[0]]
    for previous, point, following in zip(points[:-2], points[1:-1], points[2:], strict=True):
        if not previous[1] == point[1] == following[1]:
            kept.append(point)
    kept.append(points[-1])
    xs, ys = zip(*kept, strict=True)
    return _polyline(frame, xs, ys, "individual")


def _points(frame: Frame, xs: Sequence[float], ys: Sequence[float]) -> str:
    """The coordinates of a curve or a boundary of a band."""
    return " ".join(f"{px(x_of(frame, x))},{px(y_of(frame, y))}"
                    for x, y in zip(xs, ys, strict=True))


def _polyline(frame: Frame, xs: Sequence[float], ys: Sequence[float], mark: str) -> str:
    return f'<polyline class="{mark}" points="{_points(frame, xs, ys)}"/>'


def _curve_marks(frame: Frame, xs: Sequence[float], ys: Sequence[float], x_title: str,
                 y_title: str) -> list[str]:
    """Draw a line and mark each recorded point with its own values."""
    parts = [_polyline(frame, xs, ys, "curve")]
    for x, y in zip(xs, ys, strict=True):
        label = f"{x_title}: {number_text(x)}, {y_title}: {number_text(y)}"
        parts.append(f'<circle class="point" cx="{px(x_of(frame, x))}" '
                     f'cy="{px(y_of(frame, y))}" '
                     f'r="2.8"><title>{page.escaped_text(label)}</title></circle>')
    return parts
