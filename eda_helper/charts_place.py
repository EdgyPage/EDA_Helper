"""Draw the graphs of place: rows by location, as hexagons, and the Target by distance.

`hexbin_chart` draws the hexagons `locations.hexagon_cells` gives, longitude scaled by the
cosine of the mean latitude and both axes at one scale, so a distance across looks as long as
the same distance up; with no basemap; each hexagon coloured by its rows or by the Target's
mean. No hexagon of fewer than `locations.HEXAGON_FLOOR_ROWS` rows is drawn, so no one row's
place is shown, and with none to draw the graph is blank. `target_by_distance_chart` draws
the Target's mean in each bin of distance to the nearest site (`locations.target_by_distance`)
as one binned line.

Each returns a `charts_distributions.Chart`, held to the chart contract that module states:
its own title, axis titles, legend and Source line; colours only through the page module's
tokens, by class, and never the only cue (each hexagon's tooltip and the key say its value).

Memory: both draw summaries, a row of their table a hexagon or a bin, never the rows.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from . import page
from .charts_distributions import (FRAME_CSS, SCALE_STEPS, WIDTH, Chart, DrawnFor, Frame,
                                   in_units_of, nice_range, no_values_chart, px,
                                   scale_class_of, source_line_of, svg_start, text_mark,
                                   x_axis, x_of, y_axis, y_of)
from .charts_distributions import _count_key, _count_steps, _spread_steps, _ticks_of
from .locations import HEXAGON_FLOOR_ROWS, SMALLEST_HEXAGON
from .page import escaped_text
from .records import ArtifactData
from .text import number_text
from .wording import count_of

# The widest and tallest the hexagons' plot is drawn, in px, before one scale fits both axes.
HEXBIN_PLOT = (WIDTH - 64 - 170, 300.0)

HEXBIN_CSS = """\
.place-hexbin .hexagon{stroke:var(--surface);stroke-width:.5}
.place-hexbin .hexagon:hover{opacity:.8}"""
DISTANCE_CSS = """\
.target-by-distance .binned-line{fill:none;stroke:var(--series-1);stroke-width:2}
.target-by-distance .point{fill:var(--series-1)} .target-by-distance .point:hover{opacity:.6}"""


# --- The hexbin -------------------------------------------------------------------------------


def hexbin_chart(cells: pd.DataFrame, latitude: str, longitude: str, artifact_id: str, *,
                 target: str | None = None, drawn_for: DrawnFor) -> Chart:
    """The hexagons `cells` (`locations.hexagon_cells` of the columns `latitude` and
    `longitude`: each centre's x and y, its rows and its `target_mean`), with latitude up
    the side and longitude across the bottom. Longitude is scaled by the cosine of the mean
    latitude, so both axes share one scale; no basemap is drawn. Each hexagon is coloured by
    its rows or, with `target`, by the Target's mean, with a colour key to the right. A cell
    of fewer than `locations.HEXAGON_FLOOR_ROWS` rows is left out, so with none of that many
    the graph is blank. The drawing makes each hexagon as wide as the two nearest centres
    are apart."""
    kept = cells[cells["rows"] >= HEXAGON_FLOOR_ROWS].reset_index(drop=True)
    kept = kept[["x", "y", "rows", "target_mean"]]
    drawn = int(kept["rows"].sum())
    columns = [latitude, longitude] if target is None else [latitude, longitude, target]
    source = source_line_of(drawn_for, columns, drawn,
                            int(cells["rows"].sum()) - drawn, artifact_id,
                            left_out_because=f"a hexagon of under {HEXAGON_FLOOR_ROWS} rows")
    coloured_by = "rows" if target is None else f"mean {target}"
    title = f"{latitude} by {longitude}, coloured by {coloured_by}"
    x_title = f"{longitude}, scaled by the cosine of the mean latitude"
    y_title = latitude
    key_title = ("rows in each hexagon" if target is None
                 else in_units_of(f"mean {target}", target, drawn_for))
    floor = (f"No hexagon of fewer than {HEXAGON_FLOOR_ROWS} rows is drawn, so no one row's "
             "place is shown.")
    css = [FRAME_CSS, HEXBIN_CSS]
    if kept.empty:
        return no_values_chart("place-hexbin", artifact_id, title, kept, floor, css,
                               x_title=x_title, y_title=y_title, source=source,
                               series=[coloured_by])
    steps, key = _hexagon_steps(kept, target is not None)
    svg = _hexbin_svg(kept, steps, key, key_title, target, artifact_id, title, source,
                      (x_title, y_title))
    caption = (f"Each hexagon gathers the rows placed in it, {count_of(drawn, 'row')} in all, "
               f"coloured by its {key_title}, darker for more; latitude runs up and longitude "
               "across, scaled so both share one scale, and there is no map under them. "
               "The longitude axis carries no numbers, since once scaled it is no longer in "
               f"degrees. {floor}")
    spacing = "evenly spaced on a log scale" if target is None else "evenly spaced"
    step_count = len(key) or len(_count_steps(int(kept["rows"].max())))
    method = f"Hexagons coloured in {step_count} steps of {key_title}, {spacing}"
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=drawn, data=kept, svg=svg)
    return Chart(artifact=artifact, method=method, data_table=page.data_table(kept),
                 css=css, x_title=x_title, y_title=y_title, series=[coloured_by], legend=[],
                 source_line=source)


def _hexagon_steps(cells: pd.DataFrame, by_target: bool) -> tuple[np.ndarray, list[str]]:
    """Each cell's step of the scale, 1 the lightest, and the reach of each step as the key
    says it: by rows, the count steps of `charts_distributions`'s hexbin; by the Target's
    mean, `SCALE_STEPS` even steps from its lowest mean to its highest."""
    if not by_target:
        rows = cells["rows"].to_numpy()
        lowest_of_step = _count_steps(int(rows.max()))
        shades = np.array(_spread_steps(len(lowest_of_step)))
        return shades[np.searchsorted(lowest_of_step, rows, side="right") - 1], []
    means = cells["target_mean"].to_numpy(dtype=np.float64)
    low, high = float(np.nanmin(means)), float(np.nanmax(means))
    if high <= low:
        return np.full(len(means), _spread_steps(1)[0]), [number_text(low)]
    edges = np.linspace(low, high, SCALE_STEPS + 1)
    steps = np.clip(np.searchsorted(edges, means, side="right"), 1, SCALE_STEPS)
    reaches = [f"{number_text(start)} to under {number_text(end)}"
               for start, end in zip(edges[:-2], edges[1:-1], strict=True)]
    return steps, [*reaches, f"{number_text(edges[-2])} to {number_text(edges[-1])}"]


def _hexbin_svg(cells: pd.DataFrame, steps: np.ndarray, key: list[str], key_title: str,
                target: str | None, artifact_id: str, title: str, source: str,
                axis_titles: tuple[str, str]) -> str:
    """The hexbin's SVG: a pointy-topped hexagon at each cell's centre, both axes at one
    scale, latitude labelled up the side, and the colour key to the right; by rows, `key` is
    empty and the count key says the reach of each step. Each hexagon's tooltip gives its
    rows and, with `target`, the Target's mean."""
    x_title, y_title = axis_titles
    x, y = cells["x"].to_numpy(), cells["y"].to_numpy()
    width = _hexagon_width(x, y)
    radius = width / np.sqrt(3)
    plot_width, plot_height = np.ptp(x) + width, np.ptp(y) + 2 * radius
    scale = min(HEXBIN_PLOT[0] / plot_width, HEXBIN_PLOT[1] / plot_height)
    x_low, y_low = float(x.min()) - width / 2, float(y.min()) - radius
    frame = Frame(left=64, top=34, width=plot_width * scale, height=plot_height * scale,
                  x_low=x_low, x_high=x_low + plot_width, y_low=y_low,
                  y_high=y_low + plot_height)
    height = frame.top + frame.height + 52
    parts = [svg_start("place-hexbin", WIDTH, max(height, 240.0), artifact_id, title, source)]
    parts += y_axis(frame, _ticks_of(frame.y_low, frame.y_high), y_title)
    corner_angles = np.radians(np.arange(6) * 60 + 30)
    shape_x, shape_y = radius * scale * np.cos(corner_angles), radius * scale * np.sin(
        corner_angles)
    rows = cells["rows"].to_numpy()
    means = cells["target_mean"].to_numpy(dtype=np.float64)
    for centre_x, centre_y, count, target_mean, step in zip(
            x_of(frame, x), y_of(frame, y), rows, means, steps, strict=True):
        corners = " ".join(f"{px(centre_x + dx)},{px(centre_y + dy)}"
                           for dx, dy in zip(shape_x, shape_y, strict=True))
        mean = ("" if target is None or np.isnan(target_mean)
                else f", mean {escaped_text(target)} {number_text(target_mean)}")
        parts.append(f'<polygon class="hexagon {scale_class_of(int(step))}" points="{corners}">'
                     f"<title>{escaped_text(count_of(int(count), 'row'))}{mean}</title>"
                     "</polygon>")
    parts += x_axis(frame, [], x_title)
    key_left = WIDTH - 150
    parts.append('<g class="colour-key">')
    if key:
        parts.append(text_mark(key_left, frame.top + 4, key_title, "label"))
        for step, (reach, shade) in enumerate(zip(key, _spread_steps(len(key)), strict=True)):
            down = frame.top + 14 + 18 * step
            parts.append(f'<rect class="swatch {scale_class_of(shade)}" x="{px(key_left)}" '
                         f'y="{px(down)}" width="14" height="12"/>')
            parts.append(text_mark(key_left + 20, down + 10, reach))
    else:
        parts += _count_key(key_left, frame.top, _count_steps(int(cells["rows"].max())),
                            int(cells["rows"].max()), key_title)
    parts.append("</g></svg>")
    return "".join(parts)


def _hexagon_width(x: np.ndarray, y: np.ndarray) -> float:
    """How wide the hexagons are, one centre's distance to its nearest neighbour: the
    nearest two centres apart, or `locations.SMALLEST_HEXAGON` for a lone hexagon."""
    if len(x) < 2:
        return SMALLEST_HEXAGON
    distances, _ = cKDTree(np.column_stack([x, y])).query(np.column_stack([x, y]), k=2)
    return float(distances[:, 1].min())


# --- The Target by distance -------------------------------------------------------------------


def target_by_distance_chart(bins: pd.DataFrame, target: str, artifact_id: str, *,
                             drawn_for: DrawnFor) -> Chart:
    """The Target `target`'s mean in each bin of distance to the nearest site (`bins`, as
    `locations.target_by_distance` gives them: each bin's mean distance in km, its rows and
    its Target's mean, nearest first), as one line through a point at each bin."""
    data = bins[["distance_km", "rows", "target_mean"]].reset_index(drop=True)
    drawn = int(data["rows"].sum())
    source = source_line_of(drawn_for, [target], drawn, 0, artifact_id)
    title = f"Mean {target} by distance to the nearest site"
    x_title = "distance to the nearest site, in km"
    y_title = in_units_of(f"mean {target}", target, drawn_for)
    css = [FRAME_CSS, DISTANCE_CSS]
    if data.empty:
        return no_values_chart("target-by-distance", artifact_id, title, data,
                               "No row had both a distance and a value.", css,
                               x_title=x_title, y_title=y_title, source=source,
                               series=[y_title])
    distance = data["distance_km"].to_numpy(dtype=np.float64)
    means = data["target_mean"].to_numpy(dtype=np.float64)
    x_low, x_high, x_ticks = nice_range(0.0, float(distance.max()))
    y_low, y_high, y_ticks = nice_range(float(means.min()), float(means.max()))
    frame = Frame(left=72, top=24, width=WIDTH - 72 - 24, height=260, x_low=x_low,
                  x_high=x_high, y_low=y_low, y_high=y_high)
    parts = [svg_start("target-by-distance", WIDTH, frame.top + frame.height + 52,
                       artifact_id, title, source)]
    parts += y_axis(frame, y_ticks, y_title)
    points = [(x_of(frame, km), y_of(frame, mean)) for km, mean in zip(distance, means,
                                                                      strict=True)]
    line = " ".join(f"{px(across)},{px(down)}" for across, down in points)
    parts.append(f'<polyline class="binned-line" points="{line}"/>')
    for (across, down), km, mean, rows in zip(points, distance, means,
                                             data["rows"].to_numpy(), strict=True):
        parts.append(f'<circle class="point" cx="{px(across)}" cy="{px(down)}" r="3.5"><title>'
                     f"{number_text(km)} km on average: mean {escaped_text(target)} "
                     f"{number_text(mean)}, {count_of(int(rows), 'row')}</title></circle>")
    parts += x_axis(frame, x_ticks, x_title)
    parts.append("</svg>")
    caption = (f"Each point is the mean {target} of one bin of rows, the bins holding about "
               "the same number of rows each, binned by their distance to the nearest site and "
               "placed at the bin's mean distance; the line joins them, nearest first. "
               f"{count_of(drawn, 'row')} are drawn.")
    method = f"{len(data)} bins of distance, each holding about the same number of rows"
    artifact = ArtifactData(id=artifact_id, kind="graph", title=title, caption=caption,
                            n=drawn, data=data, svg="".join(parts))
    return Chart(artifact=artifact, method=method, data_table=page.data_table(data), css=css,
                 x_title=x_title, y_title=y_title, series=[y_title], legend=[],
                 source_line=source)
