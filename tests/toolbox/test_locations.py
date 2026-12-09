"""Locations, `eda_helper/locations.py`: the haversine distance between two places, the nearest
site from a Study's sites file, the grid cell and location clusters, the check that Validation
doesn't sit on Training's places, and the inputs of the two location views. Every test makes
its own synthetic places."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scaling

from eda_helper import locations, paths

EARTH_KM = 6371.0
# Known city pairs and their great-circle distance in kilometres.
CITY_PAIRS = [
    ((51.5074, -0.1278), (48.8566, 2.3522), 343.5),     # London, Paris
    ((40.7128, -74.0060), (34.0522, -118.2437), 3935.7),  # New York, Los Angeles
    ((-33.8688, 151.2093), (-37.8136, 144.9631), 713.4),  # Sydney, Melbourne
    ((35.6762, 139.6503), (35.6762, 139.6503), 0.0),      # Tokyo, itself
]


def brute_force_km(lat: np.ndarray, lon: np.ndarray, site_lat: np.ndarray,
                   site_lon: np.ndarray) -> np.ndarray:
    """Every row's distance to every site, rows by sites, written apart from the module."""
    lat1, lon1 = np.radians(lat)[:, None], np.radians(lon)[:, None]
    lat2, lon2 = np.radians(site_lat)[None, :], np.radians(site_lon)[None, :]
    half = (np.sin((lat2 - lat1) / 2) ** 2
            + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_KM * np.arcsin(np.sqrt(half))


def places(rows: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """`rows` places spread over a continent-sized box."""
    rng = np.random.default_rng(seed)
    return rng.uniform(25, 50, rows), rng.uniform(-125, -70, rows)


def sites_table(count: int, seed: int) -> pd.DataFrame:
    """A sites file's table: `count` named sites in the same box."""
    lat, lon = places(count, seed)
    return pd.DataFrame({"name": [f"site-{number:05d}" for number in range(count)],
                         "lat": lat, "lon": lon})


def clustered_places(clusters: int, rows_each: int,
                     seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Rows gathered in tight clusters, each within about 200 m of its centre."""
    rng = np.random.default_rng(seed)
    centre_lat, centre_lon = places(clusters, seed + 1)
    lat = np.repeat(centre_lat, rows_each) + rng.normal(0, 0.001, clusters * rows_each)
    lon = np.repeat(centre_lon, rows_each) + rng.normal(0, 0.001, clusters * rows_each)
    return lat, lon


# The haversine distance.

@pytest.mark.parametrize(("first", "second", "km"), CITY_PAIRS)
def test_the_haversine_distance_matches_known_city_pairs(
        first: tuple[float, float], second: tuple[float, float], km: float) -> None:
    [distance] = locations.haversine_km(np.array([first[0]]), np.array([first[1]]),
                                        np.array([second[0]]), np.array([second[1]]))
    assert distance == pytest.approx(km, rel=0.005, abs=0.01)


def test_the_haversine_distance_is_taken_row_by_row_in_one_pass() -> None:
    lat1, lon1 = places(5_000, 1)
    lat2, lon2 = places(5_000, 2)
    distances = locations.haversine_km(lat1, lon1, lat2, lon2)
    assert distances.shape == (5_000,)
    expected = np.diagonal(brute_force_km(lat1[:200], lon1[:200], lat2[:200], lon2[:200]))
    np.testing.assert_allclose(distances[:200], expected, rtol=1e-3)


def test_the_haversine_distance_crosses_the_date_line_the_short_way() -> None:
    [distance] = locations.haversine_km(np.array([0.0]), np.array([179.5]),
                                        np.array([0.0]), np.array([-179.5]))
    assert distance == pytest.approx(111.2, rel=0.005)


# The nearest site.

def test_the_sites_file_is_named_once_and_read_from_the_study(tmp_path: Path) -> None:
    assert paths.SITES_FILE == "sites.csv"
    assert locations.read_sites(tmp_path) is None
    sites_table(5, 3).to_csv(tmp_path / paths.SITES_FILE, index=False)
    sites = locations.read_sites(tmp_path)
    assert list(sites.columns) == ["name", "lat", "lon"]
    assert sites["lat"].dtype == np.float64
    assert sites["lon"].dtype == np.float64
    assert list(sites["name"]) == list(sites_table(5, 3)["name"])


def test_the_nearest_site_and_its_distance_match_brute_force() -> None:
    lat, lon = places(3_000, 4)
    sites = sites_table(400, 5)
    nearest = locations.nearest_sites(lat, lon, sites)
    every = brute_force_km(lat, lon, sites["lat"].to_numpy(), sites["lon"].to_numpy())
    np.testing.assert_allclose(nearest.distance_km, every.min(axis=1), rtol=1e-6, atol=1e-6)
    assert list(nearest.site) == list(sites["name"].to_numpy()[every.argmin(axis=1)])
    assert nearest.within_radius is None


def test_with_a_radius_the_sites_within_it_are_counted_as_brute_force_counts() -> None:
    lat, lon = places(2_000, 6)
    sites = sites_table(300, 7)
    nearest = locations.nearest_sites(lat, lon, sites, radius_km=150.0)
    every = brute_force_km(lat, lon, sites["lat"].to_numpy(), sites["lon"].to_numpy())
    np.testing.assert_array_equal(nearest.within_radius, (every <= 150.0).sum(axis=1))


# The grid cell.

def test_a_grid_cell_is_about_50_km_across() -> None:
    assert locations.GRID_CELL_KM == 50
    lat, lon = places(20_000, 8)
    cells = pd.Series(locations.grid_cells(lat, lon))
    first_of_cell = cells.drop_duplicates()
    for cell in first_of_cell.iloc[:200]:
        members = np.flatnonzero(cells.to_numpy() == cell)
        spread = brute_force_km(lat[members], lon[members], lat[members], lon[members])
        assert spread.max() <= 1.1 * locations.GRID_CELL_KM * np.sqrt(2)


def test_places_far_apart_fall_in_different_cells_and_a_small_patch_in_few() -> None:
    patch_lat = 40 + np.random.default_rng(9).uniform(0, 0.05, 500)
    patch_lon = -100 + np.random.default_rng(10).uniform(0, 0.05, 500)
    assert len(set(locations.grid_cells(patch_lat, patch_lon))) <= 4
    far = locations.grid_cells(np.array([40.0, 40.0, 42.0]), np.array([-100.0, -98.0, -100.0]))
    assert len(set(far)) == 3


def test_a_place_s_cell_doesnt_depend_on_the_other_rows() -> None:
    lat, lon = places(1_000, 11)
    np.testing.assert_array_equal(locations.grid_cells(lat[:10], lon[:10]),
                                  locations.grid_cells(lat, lon)[:10])


# Location clusters.

def test_location_clusters_fitted_on_training_place_new_rows_with_their_neighbours() -> None:
    lat, lon = clustered_places(5, 200, 12)
    clusters = locations.fit_location_clusters(lat, lon, 5, seed=1)
    assigned = clusters.assign(lat, lon)
    # Each cluster of places is one location cluster, and new rows join their neighbours'.
    for start in range(0, 1_000, 200):
        assert len(set(assigned[start:start + 200])) == 1
    assert len(set(assigned)) == 5
    np.testing.assert_array_equal(clusters.assign(lat[::200] + 0.0005, lon[::200]),
                                  assigned[::200])


def test_location_clusters_join_places_across_the_date_line() -> None:
    rng = np.random.default_rng(13)
    lat = np.concatenate([rng.normal(-17, 0.05, 200), rng.normal(50, 0.05, 200)])
    lon = np.concatenate([rng.choice([179.95, -179.95], 200), rng.normal(10, 0.05, 200)])
    assigned = locations.fit_location_clusters(lat, lon, 2, seed=1).assign(lat, lon)
    assert len(set(assigned[:200])) == 1
    assert len(set(assigned[200:])) == 1
    assert assigned[0] != assigned[200]


def test_no_more_than_20_location_clusters_are_looked_for() -> None:
    assert locations.MOST_CLUSTERS == 20
    lat, lon = clustered_places(40, 50, 14)
    assigned = locations.fit_location_clusters(lat, lon, 40, seed=1).assign(lat, lon)
    assert len(set(assigned)) <= locations.MOST_CLUSTERS


# Staying honest about place.

def test_a_random_split_of_clustered_places_is_warned_of_and_a_cell_held_out_one_isnt() -> None:
    lat, lon = clustered_places(300, 40, 15)
    rng = np.random.default_rng(16)
    random_validation = rng.random(len(lat)) < 0.2
    overlap = locations.place_overlap(lat[~random_validation], lon[~random_validation],
                                      lat[random_validation], lon[random_validation])
    assert overlap.near_share > 0.5
    assert "grid cell" in overlap.warning
    assert "column" in overlap.warning
    cells = locations.grid_cells(lat, lon)
    held_out = rng.choice(np.unique(cells), size=len(np.unique(cells)) // 5, replace=False)
    cell_validation = np.isin(cells, held_out)
    honest = locations.place_overlap(lat[~cell_validation], lon[~cell_validation],
                                     lat[cell_validation], lon[cell_validation])
    assert honest.near_share < 0.5
    assert honest.warning is None


def test_near_means_within_1_km_of_a_training_row() -> None:
    assert locations.NEAR_KM == 1
    training_lat, training_lon = np.array([40.0, 41.0]), np.array([-100.0, -100.0])
    # Two rows 0.5 km from a Training row and one 5 km from any: two thirds near.
    validation_lat = np.array([40.0 + 0.5 / 111.2, 41.0 - 0.5 / 111.2, 40.0 + 5 / 111.2])
    overlap = locations.place_overlap(training_lat, training_lon, validation_lat,
                                      np.full(3, -100.0))
    assert overlap.near_share == pytest.approx(2 / 3)
    assert overlap.warning is not None


# The views' inputs.

def test_hexagons_under_10_rows_are_left_blank_and_no_raw_place_leaves() -> None:
    assert locations.HEXAGON_FLOOR_ROWS == 10
    rng = np.random.default_rng(17)
    # A busy site of 500 rows, and three homes of one row each, far from it and each other.
    lat = np.concatenate([np.full(500, 45.0), [30.123456, 35.654321, 48.111111]])
    lon = np.concatenate([np.full(500, -95.0), [-120.987654, -75.246813, -70.135791]])
    target = np.concatenate([rng.normal(10, 1, 500), [99.0, 99.0, 99.0]])
    cells = locations.hexagon_cells(lat, lon, target)
    assert (cells["rows"] >= locations.HEXAGON_FLOOR_ROWS).all()
    assert cells["rows"].sum() == 500
    assert cells["target_mean"].iloc[0] == pytest.approx(target[:500].mean())
    shown = cells[["x", "y"]].to_numpy().ravel()
    homes = np.concatenate([lat[500:], lon[500:]])
    assert not np.isin(np.round(shown, 6), np.round(homes, 6)).any()


def test_hexagons_show_row_counts_alone_without_a_target() -> None:
    lat, lon = clustered_places(4, 50, 18)
    cells = locations.hexagon_cells(lat, lon)
    assert cells["rows"].sum() == 200
    assert cells["target_mean"].isna().all()


def test_hexagons_scale_longitude_by_the_cosine_of_the_mean_latitude() -> None:
    # Three busy places: two 10 degrees of longitude apart, one 5 degrees of latitude north.
    lat = np.repeat([60.0, 60.0, 65.0], 100)
    lon = np.repeat([0.0, 10.0, 0.0], 100)
    cells = locations.hexagon_cells(lat, lon).sort_values(["y", "x"]).reset_index(drop=True)
    assert len(cells) == 3
    across = cells["x"].iloc[1] - cells["x"].iloc[0]
    north = cells["y"].iloc[2] - cells["y"].iloc[0]
    expected = 10 * np.cos(np.radians(lat.mean())) / 5
    assert across / north == pytest.approx(expected, rel=0.1)


def test_the_target_is_binned_against_distance_to_the_nearest_site() -> None:
    rng = np.random.default_rng(19)
    distance = rng.uniform(0, 200, 5_000)
    target = 3 + 0.05 * distance + rng.normal(0, 0.5, 5_000)
    bins = locations.target_by_distance(distance, target)
    assert list(bins.columns) == ["distance_km", "rows", "target_mean"]
    assert bins["rows"].sum() == 5_000
    assert bins["distance_km"].is_monotonic_increasing
    assert bins["target_mean"].is_monotonic_increasing
    assert len(bins) >= 5


# Scaling.

def _location_job(rows: int, site_count: int) -> Callable[[], object]:
    lat, lon = places(rows, 20)
    sites = sites_table(site_count, 21)
    training = np.arange(rows) % 5 != 0

    def job() -> object:
        nearest = locations.nearest_sites(lat, lon, sites, radius_km=50.0)
        cells = locations.grid_cells(lat, lon)
        overlap = locations.place_overlap(lat[training], lon[training], lat[~training],
                                          lon[~training])
        hexagons = locations.hexagon_cells(lat, lon, nearest.distance_km)
        bins = locations.target_by_distance(nearest.distance_km, lat)
        return nearest, cells, overlap, hexagons, bins

    return job


@pytest.mark.slow
@pytest.mark.scaling
def test_location_features_runtime_scales_with_rows_and_sites() -> None:
    scaling.check_time_scales(lambda rows: _location_job(rows, 1_000), scaling.ROWS)
    scaling.check_time_scales(lambda count: _location_job(scaling.ROWS[0], count),
                              (1_000, 2_000))


@pytest.mark.slow
@pytest.mark.scaling
def test_location_features_peak_memory_stays_flat_as_sites_double() -> None:
    scaling.check_peak_flat(lambda count: _location_job(scaling.ROWS[0], count),
                            (1_000, 2_000))
