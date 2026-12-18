"""Draw the graphs of time: time-to-event curves and forecasts.

`kaplan_meier_chart` draws the Kaplan-Meier curve of each group (`survival.kaplan_meier_of`
gives at most `survival.KAPLAN_MEIER_LEVELS`), or of every Unit together, each as steps with
its band, a dashed line at each horizon, and the Units followed and censored stated under it.
`forecast_chart` draws a weekly series' history, its forecast forward, the 80% and 95% bands
the weeks ahead are expected to fall in, and how many of the Confirmation weeks fell inside
them.

Each returns a `charts_distributions.Chart`, held to the chart contract that module states:
its own title, axis titles, legend and Source line; colours only through the page module's
tokens, by class, and never the only cue (each curve has its own dash, the history and the
forecast their own line).

Memory: a curve's steps are its event days and a forecast's points its weeks, each already
summarised from the rows before it reaches here.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from . import page
from .charts_distributions import (FRAME_CSS, WIDTH, Chart, DrawnFor, Frame, cut_text,
                                   in_units_of, left_out_sentence, legend_marks, line_mark,
                                   nice_range, px, source_line_of, svg_start, text_mark, x_axis,
                                   x_of, y_axis, y_of)
from .forecasting import Forecast
from .intervals import level_text
from .page import escaped_text
from .records import ArtifactData
from .survival import HORIZON_DAYS, Curve, Durations
from .text import number_text
from .wording import joined_as_list, sentence_start

# The longest group name a Kaplan-Meier legend writes, the whole name its curve's tooltip.
LEGEND_NAME = 18
# The weeks a forecast's axis labels with their dates.
FORECAST_LABELS = 5
# What a curve of every Unit together is named in its table.
EVERY_UNIT = "every Unit"

# Each group's curve and band in its own series colour, each curve with its own dash.
_DASHES = ("", "6 3", "2 2", "8 3 2 3", "4 4", "1 3", "10 4", "6 2 2 2 2 2")
KAPLAN_MEIER_CSS = "\n".join(
    [".kaplan-meier .curve,.kaplan-meier .curve-key{fill:none;stroke-width:2}",
     ".kaplan-meier .band,.kaplan-meier .band-key{opacity:.18}",
     ".kaplan-meier .horizon{stroke:var(--limit);stroke-width:1;stroke-dasharray:5 4}"]
    + [f".kaplan-meier .group-{index}.curve,.kaplan-meier .group-{index}.curve-key"
       f"{{stroke:var(--series-{index})"
       + (f";stroke-dasharray:{dash}" if dash else "") + "}"
       f" .kaplan-meier .group-{index}.band,.kaplan-meier .group-{index}.band-key"
       f"{{fill:var(--series-{index})}}"
       for index, dash in enumerate(_DASHES, start=1)])
# The forecast: the history solid, the forecast dashed, the 80% band over the wider 95% one.
FORECAST_CSS = """\
.forecast-chart .history,.forecast-chart .history-key{fill:none;stroke:var(--series-1);\
stroke-width:1.5}
.forecast-chart .forecast,.forecast-chart .forecast-key{fill:none;stroke:var(--series-2);\
stroke-width:2;stroke-dasharray:6 3}
.forecast-chart .band-95,.forecast-chart .band-95-key{fill:var(--band)}
.forecast-chart .band-80,.forecast-chart .band-80-key{fill:var(--series-5);opacity:.45}"""


# --- Kaplan-Meier curves ----------------------------------------------------------------------


def kaplan_meier_chart(durations: Durations, curves: list[Curve], column: str,
                       artifact_id: str, *, group_column: str | None = None,
                       horizons: tuple[int, ...] = HORIZON_DAYS, drawn_for: DrawnFor) -> Chart:
    """The Kaplan-Meier `curves` of `durations` (`survival.kaplan_meier_of`), the follow-up
    of the time-to-event Target `column`: each curve as steps of the share of Units without
    the event, day by day, with its band at the run's confidence level, one per level of
    `group_column` (at most `survival.KAPLAN_MEIER_LEVELS`) or one of every Unit; a dashed
    line at each of `horizons`, in days; and the Units followed and censored stated in its
    caption. Its table holds every curve's steps and band."""
    names = [EVERY_UNIT if curve.group is None else str(curve.group) for curve in curves]
    followed = len(durations.time)
    columns = [column] if group_column is None else [column, group_column]
    source = source_line_of(replace(drawn_for, rows_noun="Units"), columns, followed,
                            durations.left_out, artifact_id,
                            left_out_because="no usable follow-up")
    x_title = "days of follow-up"
    y_title = "share without the event"
    title = "Share without the event by days of follow-up"
    if group_column is not None:
        title += f", by {group_column}"
    data = pd.concat([pd.DataFrame({"group": name, "day": curve.time, "share": curve.share,
                                    "lower": curve.lower, "upper": curve.upper})
                      for name, curve in zip(names, curves, strict=True)], ignore_index=True)
    svg = _kaplan_meier_svg(curves, names, horizons, artifact_id, title, source,
                            (x_title, y_title))
    marked = joined_as_list([f"{number_text(day)} days" for day in horizons])
    caption = (f"Each curve steps down from 1 at each day an event was seen, the share of "
               f"Units still without it; its band is the {level_text(drawn_for.level)} "
               f"interval. Of the {number_text(followed)} Units followed, "
               f"{number_text(durations.censored)} were censored: followed to their last day "
               "without the event, they leave the curve without a step. Dashed lines mark "
               f"{marked}. {left_out_sentence(durations.left_out, 'with no usable follow-up')}")
    method = (f"Kaplan-Meier estimate, a step at each event day; each band is its "
              f"{level_text(drawn_for.level)} log-log interval from Greenwood's variance; late "
              "entries join those followed on their entry day")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=followed, data=data, svg=svg)
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, KAPLAN_MEIER_CSS], x_title=x_title, y_title=y_title,
                 series=names, legend=names if len(names) > 1 else [], source_line=source)


def _kaplan_meier_svg(curves: list[Curve], names: list[str], horizons: tuple[int, ...],
                      artifact_id: str, title: str, source: str, axis_titles: tuple[str, str]
                      ) -> str:
    """The curves' SVG: each curve's band under its steps, a dashed line at each horizon
    labelled above the plot, and, for two curves or more, a legend to the right."""
    x_title, y_title = axis_titles
    last_day = max([float(curve.time.max()) for curve in curves] + [float(max(horizons))])
    x_low, x_high, x_ticks = nice_range(0.0, last_day)
    height = 46 + 280 + 52
    frame = Frame(left=64, top=46, width=WIDTH - 64 - 160, height=280, x_low=x_low,
                  x_high=x_high, y_low=0.0, y_high=1.0)
    parts = [svg_start("kaplan-meier", WIDTH, height, artifact_id, title, source)]
    parts += y_axis(frame, [0.0, 0.25, 0.5, 0.75, 1.0], y_title)
    bands, steps = [], []
    for index, (name, curve) in enumerate(zip(names, curves, strict=True), start=1):
        upper = _step_points(frame, curve.time, curve.upper, x_high)
        lower = _step_points(frame, curve.time, curve.lower, x_high)
        share = _step_points(frame, curve.time, curve.share, x_high)
        bands.append(f'<polygon class="band group-{index}" points="'
                     f'{" ".join(upper + lower[::-1])}"><title>{escaped_text(name)}: the band'
                     "</title></polygon>")
        steps.append(f'<polyline class="curve group-{index}" points="{" ".join(share)}">'
                     f"<title>{escaped_text(name)}</title></polyline>")
    parts += bands + steps
    bottom = frame.top + frame.height
    for day in horizons:
        across = x_of(frame, float(day))
        parts.append(f'<line class="horizon" x1="{px(across)}" y1="{px(frame.top)}" '
                     f'x2="{px(across)}" y2="{px(bottom)}"><title>{number_text(day)} days'
                     "</title></line>")
        parts.append(text_mark(across, frame.top - 6, f"{number_text(day)} days",
                               anchor="middle"))
    parts += x_axis(frame, x_ticks, x_title)
    if len(curves) > 1:
        parts.append(legend_marks(frame.left + frame.width + 20, frame.top + 4, [
            (f'<rect class="band-key group-{index}" y="-6" width="24" height="12"/>'
             f'{line_mark(f"curve-key group-{index}", 0, 0, 24, 0)}',
             cut_text(name, LEGEND_NAME))
            for index, name in enumerate(names, start=1)]))
    parts.append("</svg>")
    return "".join(parts)


def _step_points(frame: Frame, days: np.ndarray, shares: np.ndarray, x_high: float
                 ) -> list[str]:
    """A curve's steps as SVG points: each share held level from its day to the next, the
    last to the day it was last followed, never past `x_high`."""
    days = np.minimum(days.astype(np.float64), x_high)
    corner_days = np.column_stack([days, np.r_[days[1:], days[-1]]]).ravel()
    return _points(frame, corner_days, np.repeat(shares.astype(np.float64), 2))


# --- The forecast -----------------------------------------------------------------------------


def forecast_chart(history: pd.Series, forecast: Forecast, artifact_id: str, *,
                   drawn_for: DrawnFor, taken_by: str) -> Chart:
    """A weekly series' `history` (`forecasting.weekly_series`, indexed by each week's
    Monday) and its `forecast` (`forecasting.forecast_of` on it): the history solid, the
    forecast dashed, its single best value for each week ahead, over its 80% band and its
    wider 95% band, and how many of the Confirmation weeks fell inside each. `taken_by`, one
    of `forecasting.WAYS`, is how each week's rows were taken into its one value, which the
    title and the axis say. Its table holds every week, the history's and the forecast's."""
    measure = forecast.measure
    forward = forecast.forward
    weeks = len(history)
    source = source_line_of(replace(drawn_for, rows_noun="weeks"), [measure], weeks, 0,
                            artifact_id)
    x_title = "week"
    taken = f"{taken_by} of {measure}"
    # A count of rows is not in the measure's units.
    y_title = (f"{taken} each week" if taken_by == "count"
               else in_units_of(f"{taken} each week", measure, drawn_for))
    title = f"{sentence_start(taken)} by week, with its forecast"
    band_columns = ["forecast", "lower_80", "upper_80", "lower_95", "upper_95"]
    data = pd.concat([pd.DataFrame({"history": history.to_numpy(dtype=np.float64)},
                                   index=history.index),
                      forward[band_columns].astype(np.float64)])
    data = data.rename_axis("week").reset_index()
    svg = _forecast_svg(data, artifact_id, title, source, (x_title, y_title))
    held = forecast.held_out_weeks
    covered = {level: f"{number_text(forecast.coverage[level])} of {number_text(held)}"
               for level in (80, 95)}
    caption = (f"The solid line is each week's {taken} so far; the dashed line is the "
               f"forecast by {forecast.kept}, its single best value for each week ahead, and "
               "the bands, its 80% and 95% intervals, are where each week ahead is expected "
               "to fall 80% and 95% of the time. Of the Confirmation weeks, held back from "
               f"the fit to check it, {covered[80]} fell inside the 80% band and "
               f"{covered[95]} inside the 95% band.")
    method = (f"{forecast.kept}, kept on Validation; its bands are empirical intervals, from "
              "how far it missed when it forecast forward from each Validation week in turn")
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=weeks, data=data, svg=svg)
    series = ["weeks so far", "forecast", "80% band", "95% band"]
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data),
                 css=[FRAME_CSS, FORECAST_CSS], x_title=x_title, y_title=y_title,
                 series=series, legend=series, source_line=source)


def _forecast_svg(data: pd.DataFrame, artifact_id: str, title: str, source: str,
                  axis_titles: tuple[str, str]) -> str:
    """The forecast's SVG, each week at its place in `data`: the 95% band, the 80% band over
    it, the history as one path broken at a missing week, the forecast's dashed line, its
    first week's date and others labelled under the axis, and a legend above."""
    x_title, y_title = axis_titles
    values = data[["history", "lower_95", "upper_95"]].to_numpy()
    y_low, y_high, y_ticks = nice_range(float(np.nanmin(values)), float(np.nanmax(values)))
    height = 52 + 260 + 52
    frame = Frame(left=72, top=52, width=WIDTH - 72 - 20, height=260, x_low=0.0,
                  x_high=float(max(len(data) - 1, 1)), y_low=y_low, y_high=y_high)
    position = np.arange(len(data), dtype=np.float64)
    ahead = data["forecast"].notna().to_numpy()
    parts = [svg_start("forecast-chart", WIDTH, height, artifact_id, title, source)]
    parts += y_axis(frame, y_ticks, y_title)
    for level in (95, 80):
        upper = _points(frame, position[ahead], data[f"upper_{level}"].to_numpy()[ahead])
        lower = _points(frame, position[ahead], data[f"lower_{level}"].to_numpy()[ahead])
        parts.append(f'<polygon class="band-{level}" points="{" ".join(upper + lower[::-1])}">'
                     f"<title>The {level}% band</title></polygon>")
    history = data["history"].to_numpy()
    path = ""
    pen_down = False
    for across, value in zip(position, history, strict=True):
        if np.isnan(value):
            pen_down = False
            continue
        path += f"{'L' if pen_down else 'M'}{px(x_of(frame, across))} {px(y_of(frame, value))}"
        pen_down = True
    parts.append(f'<path class="history" d="{path}"><title>Weeks so far</title></path>')
    line = " ".join(_points(frame, position[ahead], data["forecast"].to_numpy()[ahead]))
    parts.append(f'<polyline class="forecast" points="{line}"><title>The forecast, the value '
                 "each week ahead is expected near</title></polyline>")
    parts += x_axis(frame, [], x_title)
    bottom = frame.top + frame.height
    for place in np.unique(np.linspace(0, len(data) - 1, FORECAST_LABELS).round()):
        across = x_of(frame, float(place))
        parts.append(line_mark("axis", across, bottom, across, bottom + 4))
        parts.append(text_mark(across, bottom + 15, f"{data['week'].iloc[int(place)]:%Y-%m-%d}",
                               anchor="middle"))
    parts.append(legend_marks(frame.left, 14, [
        (line_mark("history-key", 0, 0, 24, 0), "weeks so far"),
        (line_mark("forecast-key", 0, 0, 24, 0), "forecast")]))
    parts.append(legend_marks(frame.left + 200, 14, [
        ('<rect class="band-80-key" y="-5" width="24" height="10"/>', "80% band"),
        ('<rect class="band-95-key" y="-5" width="24" height="10"/>', "95% band")]))
    parts.append("</svg>")
    return "".join(parts)


def _points(frame: Frame, across: np.ndarray, values: np.ndarray) -> list[str]:
    """Each (place across, value) pair, in the data's units, as an SVG point."""
    return [f"{px(x_of(frame, float(x)))},{px(y_of(frame, float(y)))}"
            for x, y in zip(across, values, strict=True)]
