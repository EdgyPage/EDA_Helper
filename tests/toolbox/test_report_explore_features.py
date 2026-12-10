"""The text and locations parts of explore's Report: a synthetic run with a free-text
Predictor fits its features and shows the terms that set a yes/no Target's levels apart, and
one with paired coordinates and a sites file fits their location features and draws both
views; no raw text value or coordinate appears in the Report, the Data packet or the run's
Dashboard."""

from __future__ import annotations

import csv
import dataclasses
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import locations, paths
from eda_helper.records import StepInputs
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           inputs_kept, new_explore_run, prepared_study)
from test_report_explore import part_of

ROWS = 2_400
# A word on 10 late rows: past the yes/no Target's ranking, but under the privacy floor.
RARE_WORD = "zanzibar"


def commented_orders(rows: int = ROWS) -> pd.DataFrame:
    """Synthetic orders over two years, seeded: an order number, a site, `late` (yes on about
    a fifth of the orders) and `comment`, free text that says "damaged" on most late orders
    and "fine" on most others, each value its own by its order number, and RARE_WORD on 10
    late orders."""
    rng = np.random.default_rng(1414)
    days = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    late = rng.random(rows) < 0.2
    says_damaged = np.where(late, rng.random(rows) < 0.7, rng.random(rows) < 0.05)
    words = np.where(says_damaged, "the parcel arrived damaged and wet",
                     np.where(rng.random(rows) < 0.5, "the box arrived fine and dry",
                              "the driver handed the box over at the door"))
    words = words.astype(object)
    words[np.flatnonzero(late)[:10]] = f"the parcel went to {RARE_WORD} and arrived damaged"
    return pd.DataFrame({
        "order_date": days[np.arange(rows) % len(days)].strftime("%Y-%m-%d"),
        "order_id": [f"R{row:06d}" for row in range(rows)],
        "site": rng.choice(["north", "south", "east"], rows),
        "late": np.where(late, "yes", "no"),
        "comment": [f"{text} for order {row}" for row, text in enumerate(words)],
    })


@dataclasses.dataclass
class TextRun:
    """The explore run's folder, its Report's text, the Study's folder and the raw comments."""

    run_folder: Path
    study_folder: Path
    text: str
    raw: list[str]


@pytest.fixture(scope="module")
def text_run(tmp_path_factory: pytest.TempPathFactory) -> TextRun:
    raw = commented_orders()
    folder = prepared_study(tmp_path_factory.mktemp("text") / "study",
                            raw={"orders.csv": raw})
    run = new_explore_run(folder, {"late": ["site", "comment"]}, slug="text")
    edit_run_file(run._folder, lambda content: content["suite"].update(
        only=["baseline", "logit"]))
    kept: list[StepInputs] = []
    with inputs_kept(kept), fewer_resamples():
        go_to_the_end(run, decide_warned)
    text = (run._folder / "report.html").read_text(encoding="utf-8")
    return TextRun(run_folder=run._folder, study_folder=folder, text=text,
                   raw=list(raw["comment"]))


def test_a_yes_no_target_s_text_part_shows_the_terms_that_set_its_levels_apart(
        text_run: TextRun) -> None:
    shown = part_of(text_run.text, "late", "text")
    assert "damaged" in shown
    assert RARE_WORD not in text_run.text


def test_no_raw_text_value_appears_in_the_report_the_packet_or_the_dashboard(
        text_run: TextRun) -> None:
    files = [path for path in text_run.run_folder.rglob("*")
             if path.suffix in (".html", ".json", ".csv", ".txt", ".md")]
    files += list(text_run.study_folder.glob("dashboard-run-explore-text-*.html"))
    assert any(path.name == "report.html" for path in files)
    for path in files:
        written = path.read_text(encoding="utf-8", errors="replace")
        assert RARE_WORD not in written, path
        leaked = [value for value in text_run.raw if value in written]
        assert not leaked, (path, leaked[:3])


# --- Locations: paired coordinates read only through their features -------------------------

# Five warehouses, the Study's sites: name, latitude and longitude in degrees.
SITES = pd.DataFrame({"name": ["tacoma", "everett", "olympia", "bremerton", "auburn"],
                      "lat": [47.25, 47.98, 47.04, 47.57, 47.31],
                      "lon": [-122.44, -122.20, -122.90, -122.63, -122.23]})
# One home, far from every store, whose few orders make a hexagon under the privacy floor.
HOME = (46.512347, -120.913571)
HOME_ROWS = 4


def micro_degrees(values: np.ndarray) -> np.ndarray:
    """`values` rounded to six decimals, the sixth never 0, so each is written as its own
    six-decimal text."""
    micro = np.round(np.asarray(values) * 1e6).astype(np.int64)
    micro += np.where(micro % 10 == 0, 3, 0)
    return micro / 1e6


def placed_orders(rows: int = ROWS) -> pd.DataFrame:
    """Synthetic orders over two years, seeded: an order number, a channel, the store each
    order went to (one of 40, a few metres of jitter on each order's place, plus HOME_ROWS
    orders at HOME), the depot it left from (one of 3), and `wait_days`, which grows with the
    store's distance to its nearest site in SITES."""
    rng = np.random.default_rng(2424)
    days = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    store_lats = rng.uniform(47.0, 48.0, 40)
    store_lons = rng.uniform(-123.0, -121.5, 40)
    store = rng.integers(0, 40, rows)
    lat = store_lats[store] + rng.normal(0, 0.0003, rows)
    lon = store_lons[store] + rng.normal(0, 0.0003, rows)
    lat[-HOME_ROWS:], lon[-HOME_ROWS:] = HOME
    depot_lats = np.array([47.45, 47.62, 47.18])
    depot_lons = np.array([-122.30, -122.05, -122.52])
    depot = rng.integers(0, 3, rows)
    nearest = np.min([locations.haversine_km(lat, lon, np.full(rows, site_lat),
                                             np.full(rows, site_lon))
                      for site_lat, site_lon in zip(SITES["lat"], SITES["lon"])], axis=0)
    channel = rng.choice(["web", "phone"], rows)
    wait = 1.0 + 0.05 * nearest + 0.3 * (channel == "phone") + rng.normal(0, 0.4, rows)
    return pd.DataFrame({
        "order_date": days[np.arange(rows) % len(days)].strftime("%Y-%m-%d"),
        "order_id": [f"P{row:06d}" for row in range(rows)],
        "channel": channel,
        "store_lat": micro_degrees(lat), "store_lon": micro_degrees(lon),
        "depot_lat": micro_degrees(depot_lats[depot]),
        "depot_lon": micro_degrees(depot_lons[depot]),
        "wait_days": np.round(wait, 2),
    })


COORDINATES = ["store_lat", "store_lon", "depot_lat", "depot_lon"]
LOCATION_FEATURES = {"distance between locations", "nearest site", "sites within radius",
                     "grid cell", "location clusters"}


@dataclasses.dataclass
class PlaceRun:
    """The explore run's folder, its Report's text, the Study's folder and the raw orders."""

    run_folder: Path
    study_folder: Path
    text: str
    raw: pd.DataFrame


@pytest.fixture(scope="module")
def place_run(tmp_path_factory: pytest.TempPathFactory) -> PlaceRun:
    raw = placed_orders()
    folder = prepared_study(tmp_path_factory.mktemp("places") / "study",
                            raw={"orders.csv": raw})
    SITES.to_csv(folder / paths.SITES_FILE, index=False)
    run = new_explore_run(folder, {"wait_days": ["channel", *COORDINATES]}, slug="places")

    def pair_and_name(content: dict[str, object]) -> None:
        content["suite"].update(only=["baseline", "ols"])
        content["columns"]["locations"] = [
            {"name": "store", "lat": "store_lat", "lon": "store_lon"},
            {"name": "depot", "lat": "depot_lat", "lon": "depot_lon"}]
        content["columns"]["features"] = {"radius_km": 25, "location_clusters": {"store": 4}}

    edit_run_file(run._folder, pair_and_name)
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
    text = (run._folder / "report.html").read_text(encoding="utf-8")
    return PlaceRun(run_folder=run._folder, study_folder=folder, text=text, raw=raw)


def made_features(place_run: PlaceRun) -> pd.DataFrame:
    """The Data packet's table of the features made for the models of `wait_days`."""
    (path,) = (place_run.run_folder / "packet").rglob("made-features-wait_days.csv")
    with path.open(encoding="utf-8", newline="") as handle:
        return pd.DataFrame(list(csv.DictReader(handle)))


def test_paired_coordinates_are_read_only_through_their_location_features(
        place_run: PlaceRun) -> None:
    made = made_features(place_run)
    assert LOCATION_FEATURES <= set(made["feature"])
    for _, row in made.iterrows():
        if set(row["sources"].split(", ")) & set(COORDINATES):
            assert row["feature"] in LOCATION_FEATURES, (row["feature"], row["sources"])


def test_the_locations_part_draws_both_views_and_the_one_km_warning(
        place_run: PlaceRun) -> None:
    shown = part_of(place_run.text, "wait_days", "locations")
    assert "store_lat by store_lon, coloured by rows" in shown
    assert "store_lat by store_lon, coloured by mean wait_days" in shown
    assert "Mean wait_days by distance to the nearest site" in shown
    # Validation's orders go to the stores Training's went to: the scores flatter the models.
    assert "within 1 km of a Training row" in shown
    assert "grid cell" in shown


def test_no_raw_coordinate_appears_in_the_report_the_packet_or_the_dashboard(
        place_run: PlaceRun) -> None:
    files = [path for path in place_run.run_folder.rglob("*")
             if path.suffix in (".html", ".json", ".csv", ".txt", ".md")]
    files += list(place_run.study_folder.glob("dashboard-run-explore-places-*.html"))
    assert any(path.name == "report.html" for path in files)
    raw = {f"{abs(value):.6f}" for column in COORDINATES for value in place_run.raw[column]}
    home = [f"{abs(value):.4f}" for value in HOME]
    for path in files:
        written = path.read_text(encoding="utf-8", errors="replace")
        assert not [value for value in home if value in written], path
        leaked = set(re.findall(r"\d+\.\d{6}", written)) & raw
        assert not leaked, (path, sorted(leaked)[:3])
