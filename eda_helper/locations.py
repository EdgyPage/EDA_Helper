"""Locations: rows placed by latitude and longitude, gathered into hexagons, grid cells and
clusters, and the distance between places.

`haversine_km` is the great-circle distance between two places, row by row. With a Study's
sites file, `read_sites` reads its named sites and `nearest_sites` finds each row's nearest
site, its distance, and with a radius how many sites lie within it, by a ball tree in
O(n log m) for n rows and m sites. `grid_cells` names each row's 50 km cell, a category that
depends on the row's place alone, and `fit_location_clusters` finds up to 20 clusters of
places on Training. `place_overlap` checks whether Validation sits on Training's places.
`hexagon_cells` and `target_by_distance` are the inputs of the two location views: no raw
coordinate leaves this module, only hexagon centres with at least 10 rows and distances."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.neighbors import BallTree

from . import paths
from .column_types import COORDINATE_TYPES
from .refusals import refuse
from .text import number_text, percent_text

# A hexagon is drawn only with at least this many rows.
HEXAGON_FLOOR_ROWS = 10
# The side of a grid cell, in kilometres.
GRID_CELL_KM = 50
# The most clusters of places looked for.
MOST_CLUSTERS = 20
# Two places this close, in kilometres, are checked as the same place.
NEAR_KM = 1
# The Earth's mean radius, in kilometres.
EARTH_KM = 6371.0
# How many hexagons span the wider side of the places drawn.
HEXAGONS_ACROSS = 40
# A hexagon's width, in degrees, where every place drawn is the same.
SMALLEST_HEXAGON = 0.1
# How many bins of distance the Target is averaged in, each holding about as many rows.
DISTANCE_BINS = 10
# The columns of a sites file.
SITE_COLUMNS = ["name", "lat", "lon"]


@dataclass(frozen=True, kw_only=True)
class NearestSites:
    """Each row's nearest site: its name, its distance in kilometres, and, where a radius was
    given, how many sites lie within it of the row (else None)."""

    site: np.ndarray
    distance_km: np.ndarray
    within_radius: np.ndarray | None


@dataclass(frozen=True, kw_only=True)
class LocationClusters:
    """Clusters of places fitted on Training: `centres` are their centres as points on the
    unit sphere. `assign` places any rows in the cluster nearest them."""

    centres: np.ndarray

    def assign(self, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
        """Each row's cluster number, the cluster whose centre is nearest its place."""
        # The nearest centre on the sphere is the one with the largest dot product.
        return np.argmax(_unit_sphere(lat, lon) @ self.centres.T, axis=1)


@dataclass(frozen=True, kw_only=True)
class PlaceOverlap:
    """How many of Validation's rows sit within NEAR_KM of a Training row, as a share, and
    the warning where over half do (else None)."""

    near_share: float
    warning: str | None


def haversine_km(lat1: np.ndarray, lon1: np.ndarray, lat2: np.ndarray,
                 lon2: np.ndarray) -> np.ndarray:
    """The great-circle distance in kilometres between each row's two places, given in
    degrees, in one pass over the rows."""
    lat1, lon1, lat2, lon2 = (_radians_of(values) for values in (lat1, lon1, lat2, lon2))
    # h, the haversine of the central angle: the squared half-chord between the two places.
    half_chord_squared = (np.sin((lat2 - lat1) / 2) ** 2
                          + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_KM * np.arcsin(np.sqrt(np.clip(half_chord_squared, 0.0, 1.0)))


def read_sites(study_folder: Path) -> pd.DataFrame | None:
    """The Study's named sites, from its sites file: a table of name, lat and lon, each place
    in degrees. None where the Study has no sites file. A sites file lists a handful of
    places, not a Dataset's rows, so it is read line by line."""
    path = Path(study_folder) / paths.SITES_FILE
    if not path.exists():
        return None
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        lines = list(reader)
        header = []
        if reader.fieldnames is not None:
            header = list(reader.fieldnames)
    missing = [column for column in SITE_COLUMNS if column not in header]
    if len(missing) > 0:
        refuse(f"{paths.SITES_FILE} has no {' or '.join(missing)} column, so its sites can't "
               f"be read. Give it the columns {', '.join(SITE_COLUMNS)}: each site's name, "
               "then its latitude and longitude in degrees.")
    table = pd.DataFrame(lines, columns=header, dtype=object)
    sites = pd.DataFrame({"name": table["name"].astype(str).to_numpy()})
    if len(lines) == 0:
        refuse(f"{paths.SITES_FILE} has a header but no sites, so there is no nearest site to "
               "find. Add a line for each site, or remove the file.")
    for column, kind in (("lat", "latitude"), ("lon", "longitude")):
        _, limit = COORDINATE_TYPES[kind]
        values = pd.to_numeric(table[column], errors="coerce").to_numpy(dtype=np.float64)
        unreadable = ~(np.abs(values) <= limit)
        if unreadable.any():
            first = sites["name"].to_numpy()[np.argmax(unreadable)]
            refuse(f"{number_text(int(unreadable.sum()))} of {paths.SITES_FILE}'s {column} "
                   f"values aren't numbers from -{limit} to {limit}, such as site "
                   f"{first!r}'s, so its sites can't be placed. Fix them in the file.")
        sites[column] = values
    return sites


def nearest_sites(lat: np.ndarray, lon: np.ndarray, sites: pd.DataFrame,
                  radius_km: float | None = None) -> NearestSites:
    """Each row's nearest site from `sites` (a table as `read_sites` reads), its distance in
    kilometres, and with `radius_km` the count of sites within that distance of the row."""
    tree = BallTree(_places_in_radians(sites["lat"], sites["lon"]), metric="haversine")
    points = _places_in_radians(lat, lon)
    distance_km, index = _nearest_km(tree, points)
    within = None
    if radius_km is not None:
        within = tree.query_radius(points, r=radius_km / EARTH_KM, count_only=True)
    return NearestSites(site=sites["name"].to_numpy()[index], distance_km=distance_km,
                        within_radius=within)


def grid_cells(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Each row's grid cell, a category named "<band>:<slice>": bands of latitude
    GRID_CELL_KM tall from the equator, each cut into slices of longitude GRID_CELL_KM wide
    at the band's edge nearest the equator. A row's cell depends on its own place alone."""
    lat = _floats(lat)
    lon = _floats(lon)
    band_degrees = GRID_CELL_KM / (EARTH_KM * np.pi / 180)
    band = np.floor(lat / band_degrees)
    widest = np.minimum(np.abs(band), np.abs(band + 1)) * band_degrees
    column = np.floor((lon + 180) / (band_degrees / np.cos(np.radians(widest))))
    bands = pd.Series(band.astype(np.int64)).astype(str)
    columns = pd.Series(column.astype(np.int64)).astype(str)
    return (bands + ":" + columns).to_numpy(dtype=object)


def fit_location_clusters(lat: np.ndarray, lon: np.ndarray, k: int, *,
                          seed: int) -> LocationClusters:
    """k clusters of places (at most MOST_CLUSTERS, and at most the number of distinct
    places, with no warning where k is cut), found by k-means on each place as a
    point on the unit sphere, so places either side of the date line are near. Fitted on the
    rows given, which are Training's."""
    points = _unit_sphere(lat, lon)
    count = min(k, MOST_CLUSTERS, len(np.unique(points, axis=0)))
    centres = KMeans(n_clusters=count, n_init=4, random_state=seed).fit(points).cluster_centers_
    return LocationClusters(centres=centres / np.linalg.norm(centres, axis=1, keepdims=True))


def place_overlap(train_lat: np.ndarray, train_lon: np.ndarray, valid_lat: np.ndarray,
                  valid_lon: np.ndarray) -> PlaceOverlap:
    """The share of Validation's rows within NEAR_KM of a Training row, and where over half
    are, the warning that Validation's score is of places the model has seen."""
    if len(valid_lat) == 0 or len(train_lat) == 0:
        return PlaceOverlap(near_share=0.0, warning=None)
    tree = BallTree(_places_in_radians(train_lat, train_lon), metric="haversine")
    distance_km, _ = _nearest_km(tree, _places_in_radians(valid_lat, valid_lon))
    near_share = float(np.mean(distance_km <= NEAR_KM))
    warning = None
    if near_share > 0.5:
        warning = (f"{percent_text(near_share)} of Validation's rows sit within "
                   f"{number_text(NEAR_KM)} km of a Training row, so Validation's score is "
                   "mostly of places the model has already seen and says little about new "
                   "places. To score new places, split by place: give the Split the column "
                   "method with the grid cell column, so each cell sits in one part.")
    return PlaceOverlap(near_share=near_share, warning=warning)


def hexagon_cells(lat: np.ndarray, lon: np.ndarray,
                  target: np.ndarray | None = None) -> pd.DataFrame:
    """The rows gathered in hexagons, longitude scaled by the cosine of the mean latitude so
    a hexagon is about as wide as tall on the ground: each hexagon's centre (x, that scaled
    longitude, not in degrees and not to be read back as one, and y, the latitude), its rows,
    and its Target's mean (missing without a Target). A hexagon with fewer than
    HEXAGON_FLOOR_ROWS rows is left out, so no one row's place is shown."""
    lat = _floats(lat)
    x = _floats(lon) * np.cos(np.radians(lat.mean()))
    extent = max(np.ptp(x), np.ptp(lat))
    width = SMALLEST_HEXAGON
    if extent > 0:
        width = extent / HEXAGONS_ACROSS
    height = width * np.sqrt(3)
    across, up = x / width, lat / height
    # Two offset lattices of centres; each row joins the nearer centre in hexagon distance.
    first_across, first_up = np.round(across), np.round(up)
    second_across, second_up = np.floor(across) + 0.5, np.floor(up) + 0.5
    is_first = ((across - first_across) ** 2 + 3 * (up - first_up) ** 2
                <= (across - second_across) ** 2 + 3 * (up - second_up) ** 2)
    values = np.full(len(lat), np.nan)
    if target is not None:
        values = _floats(target)
    placed = pd.DataFrame({"x": np.where(is_first, first_across, second_across) * width,
                           "y": np.where(is_first, first_up, second_up) * height,
                           "target": values})
    cells = placed.groupby(["x", "y"], sort=False).agg(rows=("target", "size"),
                                                     target_mean=("target", "mean"))
    cells = cells[cells["rows"] >= HEXAGON_FLOOR_ROWS].reset_index()
    return cells.sort_values(["y", "x"], ignore_index=True)


def target_by_distance(distance_km: np.ndarray, target: np.ndarray) -> pd.DataFrame:
    """The Target's mean in DISTANCE_BINS bins of distance to the nearest site, each holding
    about as many rows: each bin's mean distance, its rows and its Target's mean, nearest
    first. Rows missing either are left out."""
    distance_km = _floats(distance_km)
    target = _floats(target)
    kept = np.isfinite(distance_km) & np.isfinite(target)
    rows = pd.DataFrame({"distance_km": distance_km[kept], "target": target[kept]})
    rows["bin"] = pd.qcut(rows["distance_km"], DISTANCE_BINS, labels=False, duplicates="drop")
    bins = rows.groupby("bin").agg(distance_km=("distance_km", "mean"),
                                   rows=("target", "size"), target_mean=("target", "mean"))
    return bins.reset_index(drop=True)


def _nearest_km(tree: BallTree, points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each place of `points` (rows in radians), its distance in kilometres to the nearest
    place of a haversine ball tree, and that place's position in the tree."""
    distance, index = tree.query(points, k=1)
    return distance[:, 0] * EARTH_KM, index[:, 0]


def _floats(values: np.ndarray) -> np.ndarray:
    """Values as a float array."""
    return np.asarray(values, dtype=np.float64)


def _radians_of(degrees: np.ndarray) -> np.ndarray:
    """Values in degrees as a float array in radians."""
    return np.radians(_floats(degrees))


def _places_in_radians(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Places as rows of latitude and longitude in radians, as a haversine ball tree reads."""
    return np.column_stack([_radians_of(lat), _radians_of(lon)])


def _unit_sphere(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Places as points on the unit sphere, one row of x, y and z each."""
    lat = _radians_of(lat)
    lon = _radians_of(lon)
    return np.column_stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon),
                            np.sin(lat)])
