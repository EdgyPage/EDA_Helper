"""Draw the three charts of the winning model's lead for the Data packet."""

from __future__ import annotations

from dataclasses import dataclass
from textwrap import wrap

import numpy as np
import pandas as pd

from . import page
from .artifacts import artifact_id_of
from .charts_distributions import (
    FRAME_CSS,
    WIDTH,
    Chart,
    DrawnFor,
    Frame,
    cut_text,
    in_units_of,
    legend_marks,
    line_mark,
    px,
    row_label,
    side_title,
    source_line_of,
    svg_start,
    text_mark,
    x_axis,
    x_of,
    y_axis,
    y_of,
)
from .records import ArtifactData
from .suite_models import calibration_curve_of, predicted_classes_of
from .text import number_text, percent_text
from .winner_checks import NUMBER_TYPES, PartPredictions, WinnerChecks
from .wording import joined_as_list


PREDICTION_BINS = 24
LEFT = 170
PLOT_WIDTH = WIDTH - LEFT - 32
ROW_HEIGHT = 18
PANEL_HEIGHT = 194
# The id prefixes of the winner's three graphs: where it leads, how often each model ranks
# first, and its predictions against the actual values.
LEAD_PREFIX = "graph:winner-lead"
STABILITY_PREFIX = "graph:winner-stability"
PREDICTIONS_PREFIX = "graph:winner-predictions"
WINNER_PREFIXES = (LEAD_PREFIX, STABILITY_PREFIX, PREDICTIONS_PREFIX)
PARTS = [("validation", "Validation", "scale-4"), ("confirmation", "Confirmation", "scale-7")]
PREDICTION_COLUMNS = ("model", "actual", "predicted", "rows", "distinct")
# How wide each dot's cell is, in a number Target's units: its dots are cells' centres.
CELL_WIDTH = "cell_width"
CLASS_LABEL_COLUMNS = ("actual_class", "predicted_class")


@dataclass(frozen=True, kw_only=True)
class _Drawing:
    """The labels and Source line common to the SVG and its Data packet entry."""

    artifact_id: str
    title: str
    x_title: str
    y_title: str
    source: str
    rows: int


def charts_of(checks: WinnerChecks, scored: PartPredictions, target: str, *,
              target_type: str, drawn_for: DrawnFor, classes: list[str] | None = None
              ) -> list[Chart]:
    """Draw the lead, ranking stability and predictions for one Target."""
    predictions = prediction_points_of(scored, target_type, checks.facts.distinct_predictions,
                                       classes=classes)
    return charts_from_tables(checks.lead, checks.stability, predictions, target,
                              target_type=target_type, rows=len(scored.actual),
                              drawn_for=drawn_for)


def charts_from_tables(lead: pd.DataFrame, stability: pd.DataFrame, prediction: pd.DataFrame,
                       target: str, *, target_type: str, rows: int, drawn_for: DrawnFor,
                       prefixes: tuple[str, ...] = WINNER_PREFIXES) -> list[Chart]:
    """Draw the winner's graphs `prefixes` names, each once, from the compact Confirmation
    tables saved with the step, in `WINNER_PREFIXES`' order."""
    charts = []
    if LEAD_PREFIX in prefixes:
        measure = "Difference in absolute error"
        if target_type not in NUMBER_TYPES:
            measure = "Difference in log loss"
        lead_axis = measure
        if target_type in NUMBER_TYPES:
            lead_axis = in_units_of(measure, target, drawn_for)
        title = f"Where {target}'s winning model leads"
        if len(lead):
            pair = lead.iloc[0]
            title = f"Where {pair['winner']} leads {pair['runner_up']} for {target}"
        charts.append(_lead_chart(lead, _drawing(LEAD_PREFIX, target, rows, drawn_for, title,
                                                 lead_axis, "Bin")))
    if STABILITY_PREFIX in prefixes:
        drawing = _drawing(STABILITY_PREFIX, target, rows, drawn_for,
                           f"How often each model of {target} ranks first",
                           "Share of Unit resamples", "Model")
        charts.append(_stability_chart(stability, drawing, target_type))
    if PREDICTIONS_PREFIX in prefixes:
        x_title, y_title = _prediction_titles(target, target_type, drawn_for)
        drawing = _drawing(PREDICTIONS_PREFIX, target, rows, drawn_for,
                           f"Predicted against actual {target}, by model", x_title, y_title)
        charts.append(_predictions_chart(prediction, drawing, target_type))
    return charts


def _drawing(prefix: str, target: str, rows: int, drawn_for: DrawnFor, title: str,
             x_title: str, y_title: str) -> _Drawing:
    """A graph's identity, axes, and Source line."""
    artifact_id = artifact_id_of(prefix, target)
    source = source_line_of(drawn_for, [target], rows, 0, artifact_id)
    return _Drawing(artifact_id=artifact_id, title=title, x_title=x_title, y_title=y_title,
                    source=source, rows=rows)


def _chart(drawing: _Drawing, data: pd.DataFrame, marks: list[str], height: float,
           method: str, legend: list[str] | None = None) -> Chart:
    """Finish the SVG and its data entry with matching metadata."""
    notes = wrap(method, width=int((WIDTH - 48) / 7))
    explanation = [text_mark(24, height + 14 * index, line)
                   for index, line in enumerate(notes)]
    full_height = height + 14 * len(notes)
    svg = "".join([svg_start("winner-check", WIDTH, full_height, drawing.artifact_id,
                             drawing.title, drawing.source), *marks, *explanation, "</svg>"])
    artifact = ArtifactData(id=drawing.artifact_id, kind="graph", title=drawing.title,
                            caption=method, n=drawing.rows, data=data, svg=svg)
    series = [drawing.title] if legend is None else legend
    return Chart(artifact=artifact, method=method, data_table="",
                 css=[FRAME_CSS], x_title=drawing.x_title, y_title=drawing.y_title,
                 series=series, legend=legend or [], source_line=drawing.source)


def _range_of(values: np.ndarray) -> tuple[float, float]:
    """The plotted limits, with a span for a flat or empty set."""
    finite = values[np.isfinite(values)]
    if len(finite) == 0:
        return 0.0, 1.0
    low, high = float(finite.min()), float(finite.max())
    if low == high:
        return low - 0.5, high + 0.5
    return low, high


def _lead_chart(lead: pd.DataFrame, drawing: _Drawing) -> Chart:
    """A strip for each Predictor, the Segments, and each date or Period column."""
    values = lead[["lead", "low", "high"]].to_numpy(dtype=float).ravel()
    low, high = _range_of(np.append(values, 0.0))
    groups = list(lead.groupby("group", sort=False))
    top = 28
    marks = []
    for name, bins in groups:
        frame = Frame(left=LEFT, top=top, width=PLOT_WIDTH, height=len(bins) * ROW_HEIGHT,
                      x_low=low, x_high=high)
        marks.extend(_bin_marks(bins, str(name), frame, drawing))
        top += frame.height + 68
    if not groups:
        frame = Frame(left=LEFT, top=top, width=PLOT_WIDTH, height=ROW_HEIGHT,
                      x_low=low, x_high=high)
        marks.extend(_bin_marks(lead, "No bins for a model comparison", frame, drawing))
        top += 100
    method = ("Each dot is the winner's average row loss minus the next model's in the bin. "
              "The line is its interval resampling whole Units at the run's confidence "
              "level. Negative differences favor the winner. The share compares the bin's "
              "contribution with the whole lead when the winner's loss is lower.")
    return _chart(drawing, lead, marks, top, method)


def _bin_marks(bins: pd.DataFrame, name: str, frame: Frame, drawing: _Drawing) -> list[str]:
    """One panel's interval, estimate, and share beside each bin."""
    bottom = frame.top + frame.height
    zero = x_of(frame, 0.0)
    marks = [text_mark(frame.left, frame.top - 12, name, "heading"),
             side_title(15, frame.top + frame.height / 2, drawing.y_title),
             line_mark("baseline", zero, frame.top, zero, bottom)]
    for index, row in enumerate(bins.to_dict("records")):
        down = frame.top + (index + 0.55) * ROW_HEIGHT
        label = str(row["bin"])
        if np.isfinite(row["share"]):
            label = f"{label} ({percent_text(row['share'])})"
        marks.append(row_label(label, frame.left - 8, down + 4))
        if np.isfinite(row["low"]) and np.isfinite(row["high"]):
            marks.append(line_mark("axis", x_of(frame, row["low"]), down,
                                   x_of(frame, row["high"]), down))
        if np.isfinite(row["lead"]):
            marks.append(_dot(x_of(frame, row["lead"]), down, "scale-7"))
    ticks = list(dict.fromkeys([frame.x_low, 0.0, frame.x_high]))
    return marks + x_axis(frame, ticks, drawing.x_title)


def _stability_chart(stability: pd.DataFrame, drawing: _Drawing, target_type: str) -> Chart:
    """Adjacent bars for the two parts, in one row per mapped model."""
    table = stability.pivot(index="model", columns="part", values="share")
    names = stability["model"].drop_duplicates().to_list()
    frame = Frame(left=LEFT, top=48, width=PLOT_WIDTH, height=max(1, len(names)) * 26)
    marks = [legend_marks(frame.left, 12, [(_bar(0, 0, 24, style, name), name)
                                          for _, name, style in PARTS]),
             side_title(15, frame.top + frame.height / 2, drawing.y_title)]
    for index, name in enumerate(names):
        down = frame.top + index * 26
        marks.append(row_label(name, frame.left - 8, down + 12))
        for offset, (part, _, style) in enumerate(PARTS):
            share = table.loc[name].get(part, np.nan)
            if np.isfinite(share):
                marks.append(_bar(frame.left, down + 4 + offset * 8, frame.width * share,
                                  style, percent_text(share)))
    marks += x_axis(frame, [0.0, 0.25, 0.5, 0.75, 1.0], drawing.x_title)
    if target_type in NUMBER_TYPES:
        rule = "Lower median absolute error ranks first, then lower 90th-percentile error."
    elif target_type == "boolean":
        rule = "Higher AUC ranks first, then calibration closer to zero."
    else:
        rule = "Lower log loss across all classes ranks first in this whole-Target comparison."
    method = (f"{rule} Each bar shows the share of whole-Unit resamples in first place. "
              "Tied models share first.")
    return _chart(drawing, stability, marks, frame.top + frame.height + 46, method,
                  [name for _, name, _ in PARTS])


def _bar(left: float, top: float, width: float, style: str, label: str) -> str:
    """A first-place bar and a readable label for its share."""
    return (f'<rect class="{style}" x="{px(left)}" y="{px(top)}" width="{px(width)}" '
            f'height="7"><title>{page.escaped_text(label)}</title></rect>')


def _dot(x: float, y: float, style: str, radius: float = 3.1) -> str:
    """An estimate or a bin at its plotted coordinates."""
    return f'<circle class="{style}" cx="{px(x)}" cy="{px(y)}" r="{px(radius)}"/>'


def prediction_points_of(scored: PartPredictions, target_type: str,
                         distinct: dict[str, int], *,
                         calibration: dict[str, pd.DataFrame] | None = None,
                         classes: list[str] | None = None) -> pd.DataFrame:
    """Bounded summaries for the per-model plots, calculated from all scored rows."""
    tables = []
    for name, predicted in scored.predictions.items():
        if target_type in NUMBER_TYPES:
            table = _numeric_points(scored.actual, predicted)
        elif predicted.ndim == 1:
            curve = None if calibration is None else calibration.get(name)
            if curve is None:
                curve = calibration_curve_of(scored.actual, predicted, scored.weights)
            table = curve.rename(columns={"actual_share": "actual",
                                          "predicted_share": "predicted"})
            table = table[["actual", "predicted", "rows"]]
        else:
            predicted_classes = predicted_classes_of(predicted, target_type)
            table = _class_points(scored.actual, predicted_classes, classes)
        tables.append(table.assign(model=name, distinct=distinct[name]))
    if not tables:
        return pd.DataFrame(columns=PREDICTION_COLUMNS)
    combined = pd.concat(tables, ignore_index=True)
    columns = [name for name in (*PREDICTION_COLUMNS, CELL_WIDTH, *CLASS_LABEL_COLUMNS)
               if name in combined]
    return combined[columns]


def _numeric_points(actual: np.ndarray, predicted: np.ndarray) -> pd.DataFrame:
    """Count pairs in a square grid with the same scale for both axes, each cell by its
    centre and its width."""
    low = float(min(actual.min(), predicted.min()))
    high = float(max(actual.max(), predicted.max()))
    if low == high:
        low, high = low - 0.5, high + 0.5
    bins = np.linspace(low, high, PREDICTION_BINS + 1)
    counts, _, _ = np.histogram2d(actual, predicted, bins=bins)
    x, y = np.nonzero(counts)
    middle = bins[:-1] + np.diff(bins) / 2
    return pd.DataFrame({"actual": middle[x], "predicted": middle[y],
                         "rows": counts[x, y].astype(int),
                         CELL_WIDTH: (high - low) / PREDICTION_BINS})


def _class_points(actual: np.ndarray, predicted: np.ndarray,
                  classes: list[str] | None) -> pd.DataFrame:
    """Counts at each actual and most likely class pair."""
    table = pd.DataFrame({"actual": actual, "predicted": predicted}).value_counts(
        sort=False).rename("rows").reset_index()
    if classes:
        labels = np.asarray(classes)
        table["actual_class"] = labels[table["actual"].to_numpy(dtype=int)]
        table["predicted_class"] = labels[table["predicted"].to_numpy(dtype=int)]
    return table


def _prediction_titles(target: str, target_type: str, drawn_for: DrawnFor) -> tuple[str, str]:
    """The chart axes for a number, a yes/no Target, or a Target of several classes."""
    if target_type in NUMBER_TYPES:
        return (in_units_of(f"Actual {target}", target, drawn_for),
                in_units_of(f"Predicted {target}", target, drawn_for))
    if target_type == "boolean":
        return "Chance of a yes", "Share of yes"
    return "Actual class", "Most likely class"


def _predictions_chart(prediction: pd.DataFrame, drawing: _Drawing, target_type: str) -> Chart:
    """Small plots with the line for a perfect match."""
    parts = list(prediction.groupby("model", sort=False))
    if not parts:
        parts = [("No scored predictions", prediction)]
    marks = []
    class_labels = _class_labels_of(prediction)
    for index, (name, points) in enumerate(parts):
        marks.extend(_prediction_marks(str(name), points, drawing, target_type, index,
                                       class_labels))
    models = prediction["model"].drop_duplicates().astype(str).to_list()
    panels = (f"One panel for each model: {joined_as_list(models)}. " if models
              else "No model's predictions were scored. ")
    if target_type == "boolean":
        method = (f"{panels}Each dot gives the mean chance of yes and the observed share of "
                  "yes in one bin on the Confirmation part. The diagonal marks agreement.")
    else:
        method = (f"{panels}Each dot maps predicted against actual on the Confirmation part. "
                  "Dot size shows how many rows it represents. The diagonal marks agreement. "
                  "Each panel's heading, and the data's distinct column, count the different "
                  f"values the model predicted.{_cells_text_of(prediction)}")
    return _chart(drawing, prediction, marks, len(parts) * PANEL_HEIGHT, method)


def _cells_text_of(prediction: pd.DataFrame) -> str:
    """What a number Target's dots are, the centres of cells, and how wide each model's cells
    are, to follow a caption; empty for a Target of classes."""
    if CELL_WIDTH not in prediction:
        return ""
    widths = [f"{number_text(width)} for {model}" for model, width in
              prediction.groupby("model", sort=False)[CELL_WIDTH].first().items()]
    return (" A dot is the centre of a square cell of the panel, not one row's values: it "
            "counts the rows whose predicted and actual values both fall in that cell, so each "
            "can lie up to half a cell from it. Each panel is cut into equal cells over "
            "its own model's range of values, so their widths differ. In the Target's units, a "
            f"cell is this wide: {joined_as_list(widths)}.")


def _prediction_marks(name: str, points: pd.DataFrame, drawing: _Drawing, target_type: str,
                      index: int, labels: list[tuple[int, str]]) -> list[str]:
    """One model's panel and its stated count of distinct predictions."""
    low, high = _range_of(points[["actual", "predicted"]].to_numpy(dtype=float).ravel())
    if labels:
        low, high = labels[0][0] - 0.5, labels[-1][0] + 0.5
    elif target_type == "boolean":
        low, high = 0.0, 1.0
    left = LEFT if labels else 72
    frame = Frame(left=left, top=28 + PANEL_HEIGHT * index, width=WIDTH - left - 38, height=116,
                  x_low=low, x_high=high, y_low=low, y_high=high)
    heading = name
    if len(points):
        heading = f"{name}, {number_text(points['distinct'].iloc[0])} distinct predictions"
    ticks = []
    marks = [text_mark(frame.left, frame.top - 12, heading, "heading")]
    if labels:
        marks.append(side_title(15, frame.top + frame.height / 2, drawing.y_title))
        bottom = frame.top + frame.height
        for code, label in _class_ticks_of(labels):
            marks.append(row_label(label, frame.left - 6, y_of(frame, code) + 4))
            marks.append(text_mark(x_of(frame, code), bottom + 15, cut_text(label, 10),
                                   anchor="middle"))
    else:
        ticks = [low, (low + high) / 2, high]
        marks += y_axis(frame, ticks, drawing.y_title)
    marks.append(line_mark("baseline", x_of(frame, low), y_of(frame, low),
                           x_of(frame, high), y_of(frame, high)))
    most = max(1, int(points["rows"].max())) if len(points) else 1
    for row in points.to_dict("records"):
        x, y = row["actual"], row["predicted"]
        if target_type == "boolean":
            x, y = y, x
        radius = 2 + 4 * np.sqrt(row["rows"] / most)
        marks.append(_dot(x_of(frame, x), y_of(frame, y), "scale-7", radius))
    return marks + x_axis(frame, ticks, drawing.x_title)


def _class_labels_of(points: pd.DataFrame) -> list[tuple[int, str]]:
    """Classes found across the models' actual or most likely values, in code order."""
    if "actual_class" not in points:
        return []
    actual = dict(zip(points["actual"], points["actual_class"]))
    predicted = dict(zip(points["predicted"], points["predicted_class"]))
    return sorted((actual | predicted).items())


def _class_ticks_of(labels: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """A readable selection of classes for the two plot axes, including both ends."""
    if len(labels) <= 7:
        return labels
    positions = np.linspace(0, len(labels) - 1, 7, dtype=int)
    return [labels[index] for index in positions]
