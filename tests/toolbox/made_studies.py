"""The 40 made Studies meant to break a Replay script (0.6 build ticket 25, part 2c).

`made_study(seed)` says what one of them holds, and `explored_study` prepares and explores it as
a person would. Their columns have the shapes of `shaped_studies.py`. What the seed sets, each
in turn: the Target's type; few rows; missing values; column names and levels with quotes,
accents, commas and line breaks; how the Split is cut; copies of rows kept, so that they are one
Unit; and what is read from another dataset. Each Study draws its own models, and half of them
their settings, by the search, but for a time to an event, whose models it never fits. Every one
offers a column that nearly holds one value alone, and one that prepare makes from a date: its
day of the week, or with few rows, its days since the first. The date itself is never offered,
since explore refuses it as a Predictor. Nor is the column of one value every one holds: prepare
leaves it out of the Clean dataset, and explore refuses one kept.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

import eda_helper as eh
from eda_helper import suite_models
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_run, opened_run, stub_report_in_place)
from replayed_visits import decided
from shaped_studies import shaped_study
from test_replay_models import NOT_SEARCHED, Explored

SEEDS = range(40)
# Between them these hold each thing a seed sets, as test_replay_made_studies.py checks.
KEPT = (0, 1, 2, 3, 4, 5, 14, 17, 21, 30)
TARGET_TYPES = ("numeric", "boolean", "categorical", "integer", "ordinal",
                suite_models.TIME_TO_EVENT)
MISSING_SHARES = (0.0, 0.04, 0.12)
SPLITS = ("auto", "blocked_season", "stratified_random", "forward_cycles")
LINKS = ("none", "several rows a key", "two keys, dates with no hour", "fixed")
ROWS, FEW_ROWS = 480, 200
ROUTES, DEPOTS = 14, 5
# More than 50 of them reach Training, so explore proposes to encode them by the Target.
DRIVERS = 60
# What the search can find of two columns: a product, a rule and a ratio, or one alone.
PLANTED = ("crossing", "threshold", "product", "rate", "log main")
MODELS_DRAWN = 3
# One row in this many holds the other value of the column that holds nearly one alone. With
# fewer, a run refuses the column where the rows that hold every Predictor hold one value of it.
NEARLY_EVERY = 16
FIRST_DAY = pd.Timestamp("2021-01-04")
DAYS = 5 * 365
# Column names and levels that a CSV file, a Python text or a page could each get wrong.
ODD_NAMES = ('prix "net" €', "l'été", "a, b; c", "名前", "π²", "100% done", "{braces}",
             "back\\slash", "two\nlines", "class", "<b>bold</b>", "#hash", "1st")
ODD_LEVELS = ('"quoted"', "it's", "Łódź", "two\nlines", "a, b", "<i>x</i>", "{x}", "\\n",
              "ÉTÉ", "été", "=1+1", "'''", "7", "  padded")


@dataclass(frozen=True, kw_only=True)
class MadeStudy:
    """What the Study of a `seed` holds, each as the module's docstring lists them."""

    seed: int
    target_type: str
    rows: int
    missing: float
    is_odd: bool
    split: str
    keeps_copies: bool
    link: str
    searches: bool

    @property
    def unit_key(self) -> str | None:
        """The Unit key: none where the Split draws single rows or keeps a row's copies as one
        Unit."""
        if self.keeps_copies or self.split == "stratified_random":
            return None
        return "order_id"

    @property
    def traits(self) -> set[tuple[str, object]]:
        """Each thing the seed sets, with what it is here."""
        return {(name, getattr(self, name)) for name in self.__dataclass_fields__
                if name != "seed"}


def made_study(seed: int) -> MadeStudy:
    """What the Study of `seed` holds."""
    target_type = TARGET_TYPES[seed % 6]
    return MadeStudy(
        seed=seed, target_type=target_type, rows=FEW_ROWS if seed % 5 == 4 else ROWS,
        missing=MISSING_SHARES[seed // 2 % 3], is_odd=seed % 4 in (1, 2),
        split=SPLITS[seed // 3 % 4], keeps_copies=seed % 7 == 3, link=LINKS[seed // 5 % 4],
        searches=seed // 6 % 2 == 0 and target_type != suite_models.TIME_TO_EVENT)


@dataclass(frozen=True, kw_only=True)
class _Tables:
    """A Study's Raw data: the `orders`, the `linked` dataset where there is one, the name each
    plain column name was given (`names`), and the plain `numbers` and `categories`."""

    orders: pd.DataFrame
    linked: pd.DataFrame | None
    names: dict[str, str]
    numbers: list[str]
    categories: list[str]


def _target_of(study: MadeStudy, latent: np.ndarray, days: pd.Series, rng: np.random.Generator
               ) -> dict[str, np.ndarray]:
    """The Target's column, or the event's date and none where it is a time to an event."""
    if study.target_type == "numeric":
        return {"value": np.round(100 + 20 * latent, 3).astype(str)}
    if study.target_type == "integer":
        return {"value": rng.poisson(np.exp(1 + 0.4 * latent)).astype(str)}
    if study.target_type == suite_models.TIME_TO_EVENT:
        closed = days + pd.to_timedelta(
            np.ceil(rng.exponential(200 * np.exp(-0.5 * latent))), "D")
        is_closed = closed <= FIRST_DAY + pd.Timedelta(days=DAYS + 30)
        return {"closed_on": np.where(is_closed, closed.dt.strftime("%Y-%m-%d"), "")}
    levels, shares = {
        "boolean": (["no", "yes"], [0.6]),
        "categorical": (['low "l"', "middle", "haut é"] if study.is_odd
                        else ["parcel", "pallet", "letter"], [0.45, 0.75]),
        "ordinal": (["Poor", "Fair", "Good"], [0.35, 0.7])}[study.target_type]
    return {"value": np.array(levels)[np.searchsorted(np.quantile(latent, shares), latent)]}


def _linked_table_of(study: MadeStudy, keys: np.ndarray, days: pd.Series, depot: np.ndarray,
                     rng: np.random.Generator) -> tuple[pd.DataFrame | None, np.ndarray]:
    """The other dataset, and what each order's Target follows of it."""
    nothing = np.zeros(study.rows)
    if study.link == "several rows a key":
        several = rng.integers(0, 5, study.rows)
        of_order = np.repeat(np.arange(study.rows), several)
        heat = rng.normal(0, 1, len(of_order))
        before = rng.integers(-3 * 24 * 60, 20 * 24 * 60, len(of_order))
        known = pd.Series(days.to_numpy()[of_order]) - pd.to_timedelta(before, "min")
        sums = np.bincount(of_order, weights=heat, minlength=study.rows)
        return pd.DataFrame({
            "order_id": keys[of_order], "read_at": known.dt.strftime("%Y-%m-%d %H:%M:%S"),
            "heat": np.round(heat, 4).astype(str),
            "gauge": np.array(["A", "B é"])[rng.integers(0, 2, len(of_order))]},
            dtype=object), sums / np.maximum(several, 1)
    if study.link == "two keys, dates with no hour":
        place = days.dt.month.to_numpy() - 1
        heat = rng.normal(0, 1, (DEPOTS, 12, 60))
        depots, months, spells = (each.ravel() for each in np.indices(heat.shape))
        dates = FIRST_DAY + pd.to_timedelta(spells * 31 + rng.integers(0, 28, len(spells)), "D")
        table = pd.DataFrame({
            "depot": [f"depot {number}" for number in depots],
            "month": [f"m{number:02d}" for number in months],
            "read_at": dates.strftime("%Y-%m-%d"),
            "heat": np.round(heat.ravel(), 4).astype(str)}, dtype=object)
        return table, heat[depot, place].mean(axis=1)
    if study.link == "fixed":
        heat = rng.normal(0, 1, DEPOTS)
        return pd.DataFrame({"depot": [f"depot {number}" for number in range(DEPOTS)],
                             "heat": np.round(heat, 4).astype(str)}, dtype=object), heat[depot]
    return None, nothing


def _tables_of(study: MadeStudy) -> _Tables:
    """The Raw data of `study`, every value a string."""
    rng = np.random.default_rng([2525, study.seed])
    shapes = shaped_study([25, study.seed], rows=study.rows, share=0.7,
                          truth=PLANTED[study.seed // 2 % len(PLANTED)]).table
    numbers = [name for name in shapes if name not in ("site", "channel", "rush", "value")]
    days = pd.Series(FIRST_DAY + pd.to_timedelta(
        np.sort(rng.integers(0, DAYS, study.rows)), "D"))
    keys = np.array([f"A{number:05d}" for number in range(study.rows)])
    route, depot = rng.integers(0, ROUTES, study.rows), rng.integers(0, DEPOTS, study.rows)
    linked, followed = _linked_table_of(study, keys, days, depot, rng)
    latent = (shapes["value"].to_numpy() + 0.5 * followed + 0.5 * (route % 3 == 0)
              + 0.4 * (shapes["channel"] == "web").to_numpy())
    routes = np.array([f"route {number:02d}" for number in range(ROUTES)], dtype=object)
    if study.is_odd:
        routes = np.array(ODD_LEVELS[:ROUTES], dtype=object)
    categories = ["channel", "site", "route"]
    if study.rows == ROWS:
        # Its levels would outnumber what the few rows can tell apart.
        categories.append("driver")
    orders = pd.DataFrame({
        "order_id": keys, "placed_on": days.dt.strftime("%Y-%m-%d"),
        "depot": [f"depot {number}" for number in depot],
        "month": [f"m{number:02d}" for number in days.dt.month - 1],
        **{name: np.round(shapes[name], 4).astype(str) for name in numbers},
        "channel": shapes["channel"], "site": shapes["site"], "route": routes[route],
        "driver": [f"driver {number:02d}" for number in rng.integers(0, DRIVERS, study.rows)],
        "rush": np.where(shapes["rush"], "yes", "no"),
        "one_value": "EUR", "nearly_one_value": "0",
        **_target_of(study, latent, days, rng)}, dtype=object)
    orders.loc[::NEARLY_EVERY, "nearly_one_value"] = "1"
    if study.missing:
        for name in [*numbers[:3], "channel"]:
            orders.loc[rng.random(study.rows) < study.missing, name] = ""
    if study.keeps_copies:
        orders = pd.concat([orders, orders.iloc[rng.integers(0, study.rows, study.rows // 10)]],
                           ignore_index=True)
    names = {name: name for name in orders}
    if study.is_odd:
        # Each column takes another name in each Study. In that of seed 1 two categories have no
        # letter of the Latin alphabet, so no part of a file's name can tell them apart.
        renamed = [*numbers, "channel", "site", "route", "rush"]
        names |= {name: ODD_NAMES[(place + 11 * study.seed) % len(ODD_NAMES)]
                  for place, name in enumerate(renamed)}
    return _Tables(orders=orders.rename(columns=names), linked=linked, names=names,
                   numbers=numbers, categories=categories)


def prepare_table(folder: Path, name: str, table: pd.DataFrame, split: dict[str, object],
                  decisions: dict[str, object]) -> None:
    """Prepare `table` as the Clean dataset clean-`name`-1."""
    table.to_csv(folder / "raw" / f"{name}.csv", index=False, encoding="utf-8")
    run = new_run(folder, "prepare", name)

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = [f"{name}.csv"]
        content["split"] |= split
        content["decisions"] |= decisions

    edit_run_file(run._folder, name_the_data)
    with stub_report_in_place([]):
        go_to_the_end(opened_run(folder, name), decide_warned)


def _models_of(study: MadeStudy) -> list[str]:
    """The models `study` fits, drawn from those its Target's type has."""
    rows = [row.name for row in suite_models.MODELS if study.target_type in row.target_types
            and row.tier != suite_models.OUT
            and row.name not in ("baseline", "bayesian_network")]
    rng = np.random.default_rng([7, study.seed])
    return rng.permutation(rows)[:MODELS_DRAWN].tolist()


def _explore_run_file(study: MadeStudy, tables: _Tables, content: dict[str, object]) -> None:
    """Offer every column, the linked ones included, and fit the models drawn."""
    models = _models_of(study)
    narrowed_run_file(content, models)
    names = tables.names
    predictors = [names[name] for name in (*tables.numbers, *tables.categories, "rush",
                                           "nearly_one_value")]
    # The seven days would outnumber what the few rows can tell apart.
    predictors.append("placed_on_day_of_week" if study.rows == ROWS
                      else "placed_on_days_since_first")
    target: object = "value"
    if study.target_type == suite_models.TIME_TO_EVENT:
        target = {"start": "placed_on", "end": "closed_on"}
    datasets = ["clean-orders-1"]
    if tables.linked is not None:
        datasets.append("clean-readings-1")
        predictors.append("heat")
        if "gauge" in tables.linked:
            predictors.append("gauge")
        keys = ["order_id"] if "order_id" in tables.linked else [
            name for name in ("depot", "month") if name in tables.linked]
        content["links"]["datasets"] = [{
            "dataset": datasets[1], "keys": keys, "fixed": study.link == "fixed", "notes": "",
            "known_at": "read_at" if "read_at" in tables.linked else None}]
        content["effects"]["outcome_time_column"] = "placed_on"
    content["objective"]["question"] = "What goes with the Target?"
    content["objective"]["targets"] = [
        {"target": target, "predictors": predictors, "notes": ""}]
    content["inputs"]["clean_datasets"] = datasets
    content["split"]["unit_key"] = study.unit_key
    if study.missing:
        content["columns"]["fills"] = {names[tables.numbers[0]]: "median",
                                       names["channel"]: "missing_level"}
    # A category of more than 9 levels, so a slope of each is read with its rare ones together.
    content["combinations"] = [{
        "name": "slope by route", "operation": "slope by level",
        "columns": [names[tables.numbers[3]], names["route"]], "notes": ""}]
    content["suite"] |= {"search": "off", "interaction_models": 1}
    if study.searches:
        # The search adds the interactions it ranks first, whichever number it would choose.
        content["suite"] |= {
            "search": "default", "rounds": "off", "budget": "2 minutes",
            "pin": {model: {"interactions": 10} for model in models
                    if model not in NOT_SEARCHED}}
    if "driver" in tables.categories and study.target_type != suite_models.TIME_TO_EVENT:
        content["decisions"]["feature:value:target_encoding:driver"] = decided("accept")


def explored_study(study: MadeStudy, folder: Path) -> Explored:
    """`study` in the new `folder`, prepared and explored to the end with its real Report."""
    tables = _tables_of(study)
    eh.new_study(folder)
    split: dict[str, object] = {"method": study.split, "date_column": "placed_on",
                                "unit_key": study.unit_key, "cycle": "year",
                                "floors": {"rows": 20, "units": 5}}
    if study.split == "stratified_random":
        split |= {"date_column": None, "strata": ["depot"]}
    decisions = {"top_levels:driver": decided("reject"), "top_levels:route": decided("reject")}
    if study.unit_key is None:
        decisions["unit_key:order_id"] = decided("reject")
    if study.keeps_copies:
        decisions |= {name: decided("reject")
                      for name in ("duplicate_rows", "repeated_unit_key:order_id")}
    prepare_table(folder, "orders", tables.orders, split, decisions)
    if tables.linked is not None:
        unit = next(name for name in ("order_id", "depot") if name in tables.linked)
        prepare_table(folder, "readings", tables.linked, {
            "date_column": None, "unit_key": unit},
            {f"repeated_unit_key:{unit}": decided("reject")})
    run = new_run(folder, "explore", "models")
    edit_run_file(run._folder, lambda content: _explore_run_file(study, tables, content))
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    return Explored(study_folder=folder, run_folder=run._folder)
