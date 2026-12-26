"""The second dataset of the Replay tests' one explore run: customers' visits, whose Target
reads a Predictor of every kind explore makes (0.6 build ticket 25, part 2a).

`visits` makes the Raw data, on the shapes of `shaped_studies.py`; `write_side_files` the
Study's holidays and sites; `prepare_visits` its Clean dataset; and `explore_the_visits` asks
the run for each feature, fill, Predictor list and interaction, for the Target `cost` alone.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from explore_walks import decide_warned, edit_run_file, go_to_the_end, new_run
from shaped_studies import shaped_study

VISITS = 1_200
CUSTOMERS = 60
VISITS_FILE = "visits.csv"
VISIT_COST = "cost"
# How each column's missing values are filled: each fill a Run file can name. The first visit of
# a customer has no visit before it, so what is read of those is filled too.
FILLS = {"amount": "median", "pressure": "mean", "staff_absent": "mode",
         "channel": "missing_level", "amount_lag": "median", "amount_rolling_7d": "mean",
         "amount_rolling_28d": "mean"}
# The Proposals of prepare that would make a column, cut a category's levels or keep one visit a
# customer. Each is rejected, so explore reads each column as the Raw data has it.
LEFT_AS_READ = [
    "unit_key:visit_id", "unit_key:ticket", "repeated_unit_key:customer_id", "grouping:route",
    "top_levels:route",
    *(f"was_missing:{name}" for name in ("amount", "pressure", "staff_absent", "channel",
                                         "comment")),
    *(f"transform:{name}" for name in ("amount", "pressure", "staff_absent", "temperature",
                                       "cost")),
    *(f"{kind}:{date}" for kind in ("day_of_week", "days_since_first_date")
      for date in ("visited_at", "booked_on"))]
PREDICTORS = ["amount", "pressure", "staff_absent", "temperature", "channel", "grade", "route",
              "comment", "shop_lat", "shop_lon", "home_lat", "home_lon"]
LOCATIONS = [{"name": "shop", "lat": "shop_lat", "lon": "shop_lon"},
             {"name": "home", "lat": "home_lat", "lon": "home_lon"}]
# The features explore proposes and the run accepts, each by its kind and what it is made from:
# one of each kind, and bins and means of a column whose missing values are filled too.
ACCEPTED = ["clipping:pressure", "quantile_bins:temperature", "quantile_bins:amount",
            "splines:temperature", "target_encoding:route", "threshold_indicators:grade",
            "length:ticket", "prefix:ticket", "bag_of_words:comment",
            "nearest_site:shop_lat:shop_lon", "grid_cell:shop_lat:shop_lon",
            "group_aggregates:amount:region"]
# Those it rejects, so the models read few columns.
REJECTED = [*(f"{kind}:{name}" for kind in ("clipping", "quantile_bins", "splines")
              for name in ("amount", "pressure", "staff_absent", "temperature")
              if f"{kind}:{name}" not in ACCEPTED),
            *(f"group_aggregates:{name}:region"
              for name in ("pressure", "staff_absent", "temperature")),
            "nearest_site:home_lat:home_lon", "grid_cell:home_lat:home_lon"]
# One interaction by each operation explore fits on Training rows.
INTERACTIONS = [
    {"name": "amount over temperature", "operation": "ratio",
     "columns": ["amount", "temperature"], "parameters": {"positive_training": True}},
    {"name": "amount by channel", "operation": "slope by level",
     "columns": ["amount", "channel"]},
    {"name": "amount less grade", "operation": "deviation from group",
     "columns": ["amount", "grade"]},
    {"name": "channel and grade", "operation": "combined", "columns": ["channel", "grade"]},
    # Past 50 pairs, a pair is read as the mean Target of the other customers' visits.
    {"name": "route and grade", "operation": "combined", "columns": ["route", "grade"]},
    {"name": "amount times temperature", "operation": "centered product",
     "columns": ["amount", "temperature"], "parameters": {"centers": [600.0, 70.0]}},
    {"name": "hot and dear", "operation": "fitted tree rule",
     "columns": ["temperature", "amount"], "parameters": {
         "use_prepared_inputs": False, "conditions": [
             {"column": "temperature", "threshold": 72.5, "left": False,
              "missing_left": False, "left_codes": [], "known_codes": []},
             {"column": "amount", "threshold": 700.0, "left": False,
              "missing_left": False, "left_codes": [], "known_codes": []}]}},
]


def visits() -> pd.DataFrame:
    """Synthetic visits as Raw data, every value a string. The cost bends with the
    temperature, rises with the amount, one channel, the grade and a word of the comment, and
    is far higher where both the amount and the temperature are high."""
    rng = np.random.default_rng(2025)
    shapes = shaped_study(25, rows=VISITS, pair=("amount", "temperature")).table
    shapes = shapes.assign(pressure=np.where(
        rng.random(VISITS) < 0.03, rng.uniform(25, 60, VISITS), rng.normal(5, 0.4, VISITS)),
        staff_absent=rng.poisson(0.7, VISITS))
    seen = pd.Timestamp("2025-01-01") + pd.to_timedelta(
        rng.integers(0, 365 * 24 * 60, VISITS), "min")
    grade = rng.integers(0, 3, VISITS)
    route = rng.integers(0, 60, VISITS)
    damaged = rng.random(VISITS) < 0.4
    amount, temperature = shapes["amount"], shapes["temperature"]
    dear_and_hot = (amount > 700) & (temperature > 72.5)
    cost = (110 + 22 * np.log(amount / 600) + 25 * ((temperature - 72) / 10) ** 2 + 8 * grade
            + 15 * (shapes["channel"] == "web") + 40 * dear_and_hot + 15 * damaged
            + route % 12 + rng.normal(0, 8, VISITS))
    words = np.where(damaged, "the parcel arrived damaged", "the box arrived fine")
    # A code of any length and a few short words, so the characters don't tell the words.
    more = [" ".join(["z" * length, *["so"] * count]) for length, count in zip(
        rng.integers(1, 30, VISITS), rng.integers(0, 6, VISITS), strict=True)]
    raw = pd.DataFrame({
        "visit_id": [f"V{number:05d}" for number in range(VISITS)],
        "customer_id": [f"C{number:03d}" for number in rng.integers(0, CUSTOMERS, VISITS)],
        "ticket": [f"{rng.choice(['A', 'B', 'C'])}{number * 7}" for number in range(VISITS)],
        "visited_at": seen.strftime("%Y-%m-%d %H:%M:%S"),
        "booked_on": (seen - pd.to_timedelta(rng.integers(1, 40, VISITS), "D")
                      ).strftime("%Y-%m-%d"),
        "amount": np.round(amount, 2).astype(str),
        "pressure": np.round(shapes["pressure"], 3).astype(str),
        "staff_absent": shapes["staff_absent"].astype(str),
        "temperature": np.round(temperature, 2).astype(str),
        "channel": shapes["channel"],
        "region": rng.choice(["east", "north", "Łódź"], VISITS),
        "grade": np.array(["Low", "Medium", "High"])[grade],
        "route": [f"route {number:02d}" for number in route],
        "comment": [f"{text} {end} {number}" if number % 3 else end
                    for number, (text, end) in enumerate(zip(words, more, strict=True))],
        "shop_lat": np.round(51 + rng.normal(0, 0.2, VISITS), 5).astype(str),
        "shop_lon": np.round(19 + rng.normal(0, 0.2, VISITS), 5).astype(str),
        "home_lat": np.round(51.3 + rng.normal(0, 0.3, VISITS), 5).astype(str),
        "home_lon": np.round(19.4 + rng.normal(0, 0.3, VISITS), 5).astype(str),
        "cost": np.round(cost, 3).astype(str),
    }, dtype=object)
    for column, step in (("amount", 17), ("pressure", 23), ("staff_absent", 29),
                         ("channel", 19), ("comment", 21)):
        raw.loc[::step, column] = ""
    return raw


def write_side_files(study: Path) -> None:
    """The Study's holidays and named sites."""
    (study / "holidays").mkdir(exist_ok=True)
    # Each class of the orders' Targets has orders on a holiday and on other days. Where one has
    # none, the holidays split it off and Logit and QDA can't be fitted.
    dates = pd.date_range("2025-01-01", "2025-12-31", freq="10D").strftime("%Y-%m-%d")
    (study / "holidays" / "holidays.csv").write_text(
        "\n".join(["date", *dates, ""]), encoding="utf-8")
    (study / "sites.csv").write_text(
        "name,lat,lon\nŁódź,51.0,19.0\n\"south, main\",50.7,19.3\n", encoding="utf-8")


def decided(answer: str) -> dict[str, object]:
    """A Decision made before its Proposal, so a step runs once."""
    return {"answer": answer, "reason": "Decided ahead.", "date": "2026-12-25",
            "new_value": None, "made_in_bulk": False, "stale": False}


def prepare_visits(study: Path) -> str:
    """Prepare the visits in `study`, and return their Clean dataset's name."""
    visits().to_csv(study / "raw" / VISITS_FILE, index=False)
    before = set(study.glob("clean-*"))
    run = new_run(study, "prepare", "visits")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = [VISITS_FILE]
        content["split"] |= {"date_column": "visited_at", "unit_key": "customer_id"}
        content["decisions"] |= {proposal: decided("reject") for proposal in LEFT_AS_READ}

    edit_run_file(run._folder, name_the_data)
    go_to_the_end(run, decide_warned)
    (made,) = set(study.glob("clean-*")) - before
    return made.name


def explore_the_visits(content: dict[str, object], dataset: str, others: list[str]) -> None:
    """Add the visits' Clean `dataset` and its Target to an explore run's Run file, with each
    feature, fill and interaction the Target reads. The run's `others`, the Targets of its
    first dataset, leave out the columns that only the visits have."""
    content["inputs"]["clean_datasets"].append(dataset)
    content["objective"]["targets"].append(
        {"target": VISIT_COST, "predictors": PREDICTORS, "notes": ""})
    columns = content["columns"]
    columns["fills"] |= FILLS
    columns["grouping_columns"] = ["region"]
    columns["locations"] = LOCATIONS
    columns["features"] |= {
        "date_pairs": [["booked_on", "visited_at"]], "holidays": "holidays.csv",
        "lags": ["amount"], "terms": 5, "tfidf": ["comment"], "radius_km": 25,
        "location_clusters": {"shop": 3}}
    content["combinations"] += [
        {"notes": "", **item,
         "parameters": {"target": VISIT_COST} | item.get("parameters", {})}
        for item in INTERACTIONS]
    for answer, features in (("accept", ACCEPTED), ("reject", REJECTED)):
        for feature in features:
            content["decisions"][f"feature:{VISIT_COST}:{feature}"] = decided(answer)
    for target in others:
        for name in ("amount", "booked_on", "visited_at", "region"):
            content["decisions"][f"leave_out:{target}:{name}"] = decided("accept")
