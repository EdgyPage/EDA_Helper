"""The graphs of place, on synthetic data: the hexbin of longitude by latitude, longitude
scaled by the cosine of the mean latitude so both axes share one scale, coloured by row count
or by the Target's mean, with no basemap and no hexagon under
`locations.HEXAGON_FLOOR_ROWS` rows drawn; and the binned Target against distance to the
nearest site. Each is held to the chart contract (`contract_problems_of`), and each chart
function of `charts_place` is drawn here (`chart_functions_not_drawn`)."""

from __future__ import annotations

from collections.abc import Callable
from xml.etree import ElementTree

import numpy as np
import pandas as pd
import pytest

from eda_helper import charts_place, locations, page, report
from eda_helper.charts_distributions import Chart, DrawnFor
from test_chart_contract import chart_functions_not_drawn, contract_problems_of, links

DRAWN_FOR = DrawnFor(run="run-explore-stores-1", datasets=["clean-stores-1"],
                     made_by="locations", units={"spend": "dollars"}, level=0.95)


# --- Synthetic data ---------------------------------------------------------------------------


def places(rows: int = 3_000, seed: int = 5) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rows around two towns at about 52 degrees north: latitude, longitude and a spend that
    is higher in the eastern town."""
    rng = np.random.default_rng(seed)
    east = rng.random(rows) < 0.5
    lat = np.where(east, 52.2, 51.8) + rng.normal(0, 0.08, rows)
    lon = np.where(east, 0.4, -0.6) + rng.normal(0, 0.12, rows)
    spend = np.where(east, 80.0, 40.0) + rng.normal(0, 5, rows)
    return lat, lon, spend


def hexbin_drawn(cells: pd.DataFrame, *, target: str | None = None) -> Chart:
    return charts_place.hexbin_chart(cells, "lat", "lon", "graph:hexbin-lat-lon",
                                     target=target, drawn_for=DRAWN_FOR)


def distance_bins(rows: int = 2_000, seed: int = 6) -> pd.DataFrame:
    """Spend falling with distance to the nearest site, binned as `target_by_distance` bins."""
    rng = np.random.default_rng(seed)
    distance_km = rng.exponential(8.0, rows)
    spend = 90.0 - 2.0 * distance_km + rng.normal(0, 4, rows)
    return locations.target_by_distance(distance_km, spend)


def distance_drawn(bins: pd.DataFrame) -> Chart:
    return charts_place.target_by_distance_chart(bins, "spend", "graph:spend-by-distance",
                                                 drawn_for=DRAWN_FOR)


# --- Reading a drawn graph --------------------------------------------------------------------


def elements_of_class(chart: Chart, css_class: str) -> list[ElementTree.Element]:
    tree = ElementTree.fromstring(chart.artifact.svg)
    return [element for element in tree.iter()
            if css_class in element.get("class", "").split()]


def corners_of(hexagon: ElementTree.Element) -> np.ndarray:
    """A drawn hexagon's corners, from its polygon's points, as (x, y) pixel pairs."""
    numbers = hexagon.get("points", "").replace(",", " ").split()
    return np.array([float(number) for number in numbers]).reshape(-1, 2)


def keeps_the_palette(chart: Chart) -> bool:
    figure = report.add_figure(chart, links())
    document = page.page("Place graphs", figure, "".join(chart.css), [])
    return page.problems_in_page(document) == []


# --- Every chart of the module, for the contract ----------------------------------------------


def _hexbin_by_rows() -> Chart:
    lat, lon, _ = places()
    return hexbin_drawn(locations.hexagon_cells(lat, lon))


def _hexbin_by_target() -> Chart:
    lat, lon, spend = places()
    return hexbin_drawn(locations.hexagon_cells(lat, lon, spend), target="spend")


def _hexbin_of_too_few_rows() -> Chart:
    lat, lon, _ = places(rows=9)
    return hexbin_drawn(locations.hexagon_cells(lat, lon))


def _target_by_distance() -> Chart:
    return distance_drawn(distance_bins())


GRAPHS: dict[str, Callable[[], Chart]] = {
    "hexbin by row count": _hexbin_by_rows,
    "hexbin by the Target's mean": _hexbin_by_target,
    "hexbin of too few rows": _hexbin_of_too_few_rows,
    "Target by distance": _target_by_distance,
}


@pytest.mark.parametrize("name", GRAPHS)
def test_each_place_graph_keeps_the_chart_contract(name: str) -> None:
    assert contract_problems_of(GRAPHS[name]()) == []


@pytest.mark.parametrize("name", GRAPHS)
def test_each_place_graph_keeps_the_palette_and_shows_as_a_figure(name: str) -> None:
    assert keeps_the_palette(GRAPHS[name]())


@pytest.mark.parametrize("name", GRAPHS)
def test_each_place_graph_s_title_is_y_by_x(name: str) -> None:
    assert " by " in GRAPHS[name]().artifact.title


def test_every_chart_function_of_the_module_is_drawn_for_the_contract() -> None:
    assert chart_functions_not_drawn(charts_place, list(GRAPHS.values())) == []


# --- The hexbin -------------------------------------------------------------------------------


def test_the_hexbin_draws_one_hexagon_for_each_cell_and_counts_their_rows() -> None:
    lat, lon, _ = places()
    cells = locations.hexagon_cells(lat, lon)
    chart = hexbin_drawn(cells)
    assert len(cells) > 5
    assert len(elements_of_class(chart, "hexagon")) == len(cells)
    assert chart.artifact.n == cells["rows"].sum()


def test_no_hexagon_under_ten_rows_is_drawn_even_where_its_cell_is_handed_in() -> None:
    cells = pd.DataFrame({"x": [0.0, 0.1, 0.2, 0.3], "y": [51.0, 51.0, 51.17, 51.17],
                          "rows": [5, 9, 10, 40], "target_mean": [np.nan] * 4})
    chart = hexbin_drawn(cells)
    assert len(elements_of_class(chart, "hexagon")) == 2
    assert sorted(chart.artifact.data["rows"]) == [10, 40]
    assert chart.artifact.n == 50


def test_a_lone_place_of_a_few_rows_draws_no_hexagon() -> None:
    lat, lon, _ = places()
    lone_lat = np.concatenate([lat, np.full(locations.HEXAGON_FLOOR_ROWS - 1, 53.5)])
    lone_lon = np.concatenate([lon, np.full(locations.HEXAGON_FLOOR_ROWS - 1, 2.5)])
    chart = hexbin_drawn(locations.hexagon_cells(lone_lat, lone_lon))
    assert (chart.artifact.data["rows"] >= locations.HEXAGON_FLOOR_ROWS).all()
    assert chart.artifact.data["y"].max() < 53.0


def test_under_ten_rows_the_hexbin_is_blank() -> None:
    chart = _hexbin_of_too_few_rows()
    assert elements_of_class(chart, "hexagon") == []
    assert chart.artifact.n == 0


def test_the_hexbin_draws_both_axes_at_one_scale_so_distances_look_right() -> None:
    lat, lon, _ = places()
    cells = locations.hexagon_cells(lat, lon)
    chart = hexbin_drawn(cells)
    centres = np.array([corners_of(hexagon).mean(axis=0)
                        for hexagon in elements_of_class(chart, "hexagon")])
    across = np.ptp(centres[:, 0]) / np.ptp(cells["x"])
    up = np.ptp(centres[:, 1]) / np.ptp(cells["y"])
    assert across == pytest.approx(up, rel=0.02)


def test_the_hexbin_has_no_basemap() -> None:
    svg = _hexbin_by_rows().artifact.svg
    assert "<image" not in svg
    assert "href" not in svg


def test_the_hexbin_by_rows_colours_by_row_count_and_its_key_says_so() -> None:
    chart = _hexbin_by_rows()
    fills = {hexagon.get("fill") or hexagon.get("style") or hexagon.get("class")
             for hexagon in elements_of_class(chart, "hexagon")}
    assert len(fills) > 1
    key = " ".join("".join(element.itertext()) for element in elements_of_class(chart,
                                                                                 "colour-key"))
    assert "rows" in key


def test_the_hexbin_by_target_colours_by_its_mean_and_its_key_names_the_target() -> None:
    chart = _hexbin_by_target()
    data = chart.artifact.data
    hexagons = elements_of_class(chart, "hexagon")
    assert len(hexagons) == len(data)

    def colour(hexagon: ElementTree.Element) -> str | None:
        return hexagon.get("fill") or hexagon.get("style") or hexagon.get("class")
    assert colour(hexagons[int(np.argmax(data["target_mean"]))]) != colour(
        hexagons[int(np.argmin(data["target_mean"]))])
    key = " ".join("".join(element.itertext()) for element in elements_of_class(chart,
                                                                                 "colour-key"))
    assert "spend" in key


def test_the_hexbin_s_axes_name_longitude_across_and_latitude_up() -> None:
    chart = _hexbin_by_rows()
    assert "lon" in chart.x_title
    assert "lat" in chart.y_title


# --- The Target by distance -------------------------------------------------------------------


def test_the_target_by_distance_draws_one_binned_line_through_each_bin() -> None:
    bins = distance_bins()
    chart = distance_drawn(bins)
    assert len(elements_of_class(chart, "binned-line")) == 1
    data = chart.artifact.data
    assert len(data) == len(bins)
    assert np.allclose(data["distance_km"], bins["distance_km"])
    assert np.allclose(data["target_mean"], bins["target_mean"])
    assert chart.artifact.n == bins["rows"].sum()


def test_the_target_by_distance_s_axes_are_kilometres_across_and_the_target_up() -> None:
    chart = _target_by_distance()
    assert "km" in chart.x_title
    assert "spend" in chart.y_title
    assert "in dollars" in chart.y_title
