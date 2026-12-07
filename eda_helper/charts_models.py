"""Draw the fixed graphs from saved model predictions, scores and costs."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from itertools import chain

import pandas as pd

from . import page
from .charts_distributions import (
    FRAME_CSS, WIDTH, Chart, DrawnFor, Frame, axis_title_of, in_units_of, legend_marks,
    line_mark, nice_range, no_values_chart, px, source_line_of, svg_start, x_axis, x_of,
    y_axis, y_of,
)
from .records import ArtifactData, CostCurve, LearningCurve, ModelCurve, SearchPath
from .text import number_text
from .wording import count_of, level_words

MODEL_CHART_CSS = """\
.model-chart .curve{fill:none;stroke:var(--series-1);stroke-width:2.5}
.model-chart .point{fill:var(--series-1)}
.model-chart .individuals{opacity:.4}
.model-chart .individual{fill:none;stroke:var(--reference);stroke-width:1}
.model-chart .band{fill:var(--band)}
.model-chart .interval{stroke:var(--reference);stroke-width:1.5}
.model-chart .chosen{stroke:var(--series-2);stroke-width:2}
.model-chart .half{stroke:var(--reference);stroke-width:1.5;stroke-dasharray:5 4}"""
CSS = [MODEL_CHART_CSS]
_AVERAGE = "Average prediction"
_INDIVIDUAL = "Individual predictions"
_VALIDATION_SCORE = "Validation score"
_EXPECTED_COST = "Expected cost per row"
_INTERVAL_LOW = "Interval low"
_INTERVAL_HIGH = "Interval high"


def model_curve_chart(curve: ModelCurve, target: str, artifact_id: str, *,
                      drawn_for: DrawnFor, rows_drawn: int, rows_left_out: int) -> Chart:
    """Draw the average and individual predictions for the sampled rows behind the curve."""
    predictor = curve.predictor
    values = curve.values
    individuals = curve.individual_predictions
    data = pd.DataFrame({
        "Predictor value": values, _AVERAGE: curve.average_predictions,
        **{f"Individual prediction {index}": line for index, line in enumerate(individuals, 1)},
    })
    x_title = axis_title_of(predictor, drawn_for)
    y_title = in_units_of(f"Predicted {target}", target, drawn_for)
    source = source_line_of(drawn_for, [predictor, target], rows_drawn, rows_left_out,
                            artifact_id, left_out_because="outside the model curve sample")
    caption = (f"At each value of {predictor}, the fitted {curve.model} model predicts for "
               f"the same {count_of(rows_drawn, 'row')} sampled for this graph, keeping each "
               "row's other Predictors at their original values. The solid line averages "
               "those predictions.")
    if individuals:
        caption += " Each faint line shows predictions for one row from that same sample."
    caption += (" Outcomes in the world can vary differently. When Predictors move together, "
                "changing one alone can create combinations rarely seen in the data, making "
                "the curve less trustworthy.")
    method = (f"Predictions averaged over {count_of(rows_drawn, 'sampled row')} at "
              f"{count_of(len(values), 'Predictor value')}")

    def marks(frame: Frame) -> list[str]:
        parts = []
        if individuals:
            parts = ['<g class="individuals">']
            parts.extend(_polyline(frame, values, line, "individual") for line in individuals)
            parts.append("</g>")
        parts.extend(_curve_marks(frame, values, curve.average_predictions, x_title, y_title))
        return parts

    entries = []
    if individuals:
        entries = [(line_mark("curve", 0, 0, 24, 0), _AVERAGE),
                   (line_mark("individual", 0, 0, 24, 0), _INDIVIDUAL)]
    series = [_AVERAGE]
    if entries:
        series = [label for _, label in entries]
    return _chart(artifact_id, f"Predicted {target} by {predictor} for {curve.model}",
                  x_title, y_title, source, caption, method, rows_drawn, data, values,
                  [*curve.average_predictions, *chain.from_iterable(individuals)], marks,
                  series=series, legend=entries)


def learning_curve_chart(curve: LearningCurve, artifact_id: str, *, drawn_for: DrawnFor,
                         score_title: str = _VALIDATION_SCORE, score_units: str = "") -> Chart:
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
            x = x_of(frame, size)
            interval = line_mark("interval", x, y_of(frame, low), x, y_of(frame, high))
            title = f"{interval_label}: {number_text(low)} to {number_text(high)}"
            parts.append(f"<g><title>{page.escaped_text(title)}</title>{interval}</g>")
        return [*parts, *_curve_marks(frame, sizes, scores, x_title, y_title)]

    source = _summary_source(drawn_for, data, artifact_id)
    score_range = [*scores, *chain.from_iterable(intervals)]
    return _chart(artifact_id, f"Validation score by Training size for {curve.model}",
                  x_title, y_title, source, caption, "Refitted at each Training size",
                  len(data), data, [0, *sizes], score_range, marks,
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


def search_path_chart(path: SearchPath, artifact_id: str, *, drawn_for: DrawnFor,
                      score_title: str = _VALIDATION_SCORE, score_units: str = "") -> Chart:
    """Draw the best Validation score so far by fit count, labelled with its units."""
    x_title = "Fits spent"
    y_title = _title_with_units(f"Best {score_title} so far", score_units)
    fits = path.fits_spent
    scores = path.best_validation_scores
    data = pd.DataFrame({x_title: fits, y_title: scores})
    source = _summary_source(drawn_for, data, artifact_id)
    caption = ("Each point shows the best Validation score the search found after that many "
               "completed fits. Confirmation is reserved for a separate check. The figure's n "
               "counts recorded checkpoints.")
    def marks(frame: Frame) -> list[str]:
        return _curve_marks(frame, fits, scores, x_title, y_title)

    return _chart(artifact_id, "Best Validation score so far by fits spent",
                  x_title, y_title, source, caption, "Best score at each recorded fit count",
                  len(data), data, [0, *fits], scores, marks, series=[y_title])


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
           legend: list[tuple[str, str]] | None = None) -> Chart:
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
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data), css=css,
                 x_title=x_title, y_title=y_title, series=series,
                 legend=[label for _, label in entries], source_line=source)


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
