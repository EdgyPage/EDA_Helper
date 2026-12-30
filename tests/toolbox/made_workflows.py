"""The 60 made Studies meant to break the Replay scripts of forecast, periods and describe, 20
for each (0.6 build ticket 35, part 2).

`made_forecast(seed)`, `made_periods(seed)` and `made_describe(seed)` say what one holds;
`forecast_study`, `periods_study` and `describe_study` prepare its Raw data, which
`made_studies.py`'s names and levels make odd, and run it to its end. What the seeds set, each
in turn:

- forecast: few weeks, under two years or three of them; how a week is totalled; the shape of
  the series, one that never changes among them; no Grouping column, one, or one with levels
  enough to merge; weeks with no row; missing values; odd names and levels; one measure or
  two; and how far ahead.
- periods: weeks too few to search, half a year, a year, and three years, whose recurring
  Periods are tested; a change planted or none; a Grouping column, one of whose sites is
  missed wider; the grain; weeks with no row; missing values; odd names and levels; a
  Predictor that says the same as another; one that nearly holds one value alone; and the
  Target's type.
- describe: few rows; a date or none; weeks with no row; missing values; odd names and levels;
  two columns that say the same thing; one that nearly holds one value alone; which rows are
  read; spec limits; and whether there is any category.

A column of one value alone is left out by prepare, so none reaches a Clean dataset.
"""

from __future__ import annotations

import contextlib
import dataclasses
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import report_checks
from eda_helper import workflows
from explore_walks import decide_warned, edit_run_file, go_to_the_end, new_run, opened_run
from made_estimates import FIRST_DAY, levels_of, names_of, traits_of
from made_studies import prepare_table

SEEDS = range(20)
# Between them these hold each thing a seed sets, as test_replay_made_workflows.py checks.
KEPT_FORECASTS = (0, 1, 2, 3, 5, 7)
KEPT_PERIODS = (0, 1, 2, 3, 7, 9, 10)
KEPT_DESCRIBES = (0, 1, 2, 3, 4, 7)
FORECAST_WEEKS = (66, 90, 170)
SHAPES = ("level", "year", "trend", "constant")
WAYS = ("sum", "mean", "count")
SITE_COUNTS = (0, 3, 9)
HORIZONS = (4, 6)
# Too few to search, half a year, a year, and enough for a held-out year.
PERIODS_WEEKS = (8, 30, 60, 160)
ROWS, FEW_ROWS = 600, 120
# The weeks no row falls in, where a Study has them.
EMPTY_WEEKS = (20, 21, 41)
# One row in this many holds the other value of the column that nearly holds one alone.
NEARLY_EVERY = 16
MISSING = 0.04


@dataclass(frozen=True, kw_only=True)
class _Made:
    """What every made Study has: its seed, and each thing the seed sets."""

    seed: int

    @property
    def traits(self) -> set[tuple[str, object]]:
        return traits_of(self)


@dataclass(frozen=True, kw_only=True)
class MadeForecast(_Made):
    """What the forecast Study of a `seed` holds, each as the module's docstring lists them."""

    weeks: int
    how: str
    shape: str
    sites: int
    has_gap: bool
    is_missing: bool
    is_odd: bool
    measures: int
    horizon: int


@dataclass(frozen=True, kw_only=True)
class MadePeriods(_Made):
    """What the periods Study of a `seed` holds, each as the module's docstring lists them."""

    weeks: int
    is_planted: bool
    has_sites: bool
    grain: str
    has_gap: bool
    is_missing: bool
    is_odd: bool
    has_perfect_pair: bool
    has_nearly_constant: bool
    target_type: str


@dataclass(frozen=True, kw_only=True)
class MadeDescribe(_Made):
    """What the describe Study of a `seed` holds, each as the module's docstring lists them."""

    rows: int
    has_date: bool
    has_gap: bool
    is_missing: bool
    is_odd: bool
    has_perfect_pair: bool
    has_nearly_constant: bool
    whole_population: bool
    has_limits: bool
    has_categories: bool


def made_forecast(seed: int) -> MadeForecast:
    """What the forecast Study of `seed` holds."""
    shape = SHAPES[seed % 4]
    # Only a count of as many rows each week never changes.
    is_constant = shape == "constant"
    return MadeForecast(
        seed=seed, weeks=FORECAST_WEEKS[seed % 3], shape=shape,
        how="count" if is_constant else WAYS[seed // 2 % 3],
        sites=0 if is_constant else SITE_COUNTS[(seed + seed // 3) % 3],
        has_gap=not is_constant and seed % 2 == 0, is_missing=seed % 4 in (1, 2),
        is_odd=seed % 5 in (1, 2), measures=2 if seed % 5 == 0 else 1,
        horizon=HORIZONS[seed // 2 % 2])


def made_periods(seed: int) -> MadePeriods:
    """What the periods Study of `seed` holds."""
    weeks = PERIODS_WEEKS[seed % 4]
    return MadePeriods(
        seed=seed, weeks=weeks, is_planted=seed % 5 != 4,
        has_sites=seed % 4 in (1, 2) and seed // 4 % 2 == 0,
        grain="day" if weeks == 30 and seed // 4 % 2 == 0 else "week",
        has_gap=weeks > EMPTY_WEEKS[-1] and seed // 4 % 2 == 0, is_missing=seed % 3 == 1,
        is_odd=seed % 3 == 2, has_perfect_pair=seed % 2 == 0,
        has_nearly_constant=seed // 2 % 2 == 0,
        target_type="boolean" if seed % 5 == 2 else "numeric")


def made_describe(seed: int) -> MadeDescribe:
    """What the describe Study of `seed` holds."""
    has_date = seed % 4 != 3
    return MadeDescribe(
        seed=seed, rows=FEW_ROWS if seed % 5 == 4 else ROWS, has_date=has_date,
        has_gap=has_date and seed % 2 == 0, is_missing=seed % 2 == 1, is_odd=seed % 3 == 1,
        has_perfect_pair=seed % 3 != 2, has_nearly_constant=seed // 2 % 2 == 0,
        whole_population=seed % 4 == 2, has_limits=seed % 3 == 0,
        has_categories=seed % 7 != 3)


@dataclass(frozen=True, kw_only=True)
class Walked:
    """A made Study's folder, the folder of its run, and its Raw table under the plain names,
    each with the name it goes by in the Study (`names`)."""

    study_folder: Path
    run_folder: Path
    table: pd.DataFrame
    names: dict[str, str]


@contextlib.contextmanager
def _stub_report_of(workflow: str) -> Iterator[None]:
    """`workflow` with a stub Report, for as long as the block runs."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, workflow, dataclasses.replace(
            workflows.WORKFLOWS[workflow], report=report_checks.stub_report, topics=()))
        yield


def _walked(folder: Path, workflow: str, table: pd.DataFrame, names: dict[str, str],
            change: Callable[[dict[str, object]], None]) -> Walked:
    """The Raw `table` prepared in the new Study `folder`, and a run of `workflow` on it, its
    Run file changed by `change`, gone to its end."""
    eh.new_study(folder)
    prepare_table(folder, "rows", table.rename(columns=names), {
        "date_column": "day" if "day" in table else None, "unit_key": "row_id",
        "floors": {"rows": 20, "units": 5}}, {})

    def name_the_run(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = ["clean-rows-1"]
        change(content)

    run = new_run(folder, workflow, "made")
    edit_run_file(run._folder, name_the_run)
    with _stub_report_of(workflow):
        go_to_the_end(opened_run(folder, "made"), decide_warned)
    return Walked(study_folder=folder, run_folder=run._folder, table=table, names=names)


def _numbers(values: np.ndarray, digits: int = 3) -> np.ndarray:
    return np.round(values, digits).astype(str)


def _with_missing(table: pd.DataFrame, columns: list[str], rng: np.random.Generator) -> None:
    """Take a share of the values of `columns` out of the Raw `table`."""
    for name in columns:
        table.loc[rng.random(len(table)) < MISSING, name] = ""


def _nearly_constant(rows: int) -> np.ndarray:
    return np.where(np.arange(rows) % NEARLY_EVERY == 5, "2.5", "2.0")


# --- forecast ---------------------------------------------------------------------------------


def forecast_table(study: MadeForecast, *, more_weeks: int = 0
                   ) -> tuple[pd.DataFrame, dict[str, str]]:
    """The Raw rows of `study`, every value a string, under the plain names, with the name each
    goes by; and `more_weeks` more of them after its last week, drawn after all the others."""
    levels = levels_of([f"site {number}" for number in range(max(study.sites, 1))], study, 2)
    a_week = 5 * len(levels) if study.sites else 6
    parts = []
    for rows_of, weeks in ((0, range(study.weeks)),
                           (1, range(study.weeks, study.weeks + more_weeks))):
        rng = np.random.default_rng([3535, study.seed, rows_of])
        kept = [week for week in weeks if not (study.has_gap and week in EMPTY_WEEKS)]
        week = np.repeat(kept, a_week)
        rise = {"level": 0 * week, "constant": 0 * week, "trend": 0.15 * week,
                "year": 12 * np.sin(2 * np.pi * week * 7 / 365.25)}[study.shape]
        place = np.arange(len(week))
        # The first sites have the most rows, so which are merged is settled.
        site = rng.integers(0, len(levels), len(week))
        site = np.minimum(site, rng.integers(0, len(levels), len(week)))
        part = pd.DataFrame({
            "row_id": [f"r{rows_of}{number:05d}" for number in place],
            "day": (FIRST_DAY + pd.to_timedelta(7 * week + place % 7, "D"))
            .strftime("%Y-%m-%d"), "site": levels[site],
            "cost": _numbers(50 + rise + rng.normal(0, 3, len(week))),
            "minutes": _numbers(20 - 0.3 * rise + rng.normal(0, 2, len(week)))}, dtype=object)
        if study.is_missing and study.shape != "constant":
            _with_missing(part, ["cost", "minutes"], rng)
        parts.append(part)
    table = pd.concat(parts, ignore_index=True)
    if not study.sites:
        table = table.drop(columns="site")
    return table, names_of([name for name in ("cost", "minutes", "site") if name in table],
                           study)


def forecast_study(study: MadeForecast, folder: Path, *, last_weekday: int = 6) -> Walked:
    """`study` in the new `folder`, prepared, and its forecast run gone to its end. Its last
    week ends on `last_weekday`, 0 for Monday."""
    table, names = forecast_table(study)
    days = pd.to_datetime(table["day"])
    last_monday = days.max() - pd.Timedelta(days=days.max().day_of_week)
    table = table[days <= last_monday + pd.Timedelta(days=last_weekday)].reset_index(drop=True)

    def forecast_the_rows(content: dict[str, object]) -> None:
        content["forecast"].update(
            date="day", horizon=study.horizon, group=names.get("site"),
            measures=[{"measure": names[name], "how": study.how}
                      for name in ("cost", "minutes")[:study.measures]])

    return _walked(folder, "forecast", table, names, forecast_the_rows)


# --- periods ----------------------------------------------------------------------------------


def _periods_table(study: MadePeriods) -> tuple[pd.DataFrame, dict[str, str]]:
    """The Raw rows of `study`, four a day, every value a string, under the plain names, with
    the name each goes by."""
    rng = np.random.default_rng([5353, study.seed])
    days = 7 * study.weeks
    day = np.repeat(np.arange(days), 4)
    if study.has_gap:
        day = day[~np.isin(day // 7, EMPTY_WEEKS)]
    count = len(day)
    level = np.zeros(count)
    if study.is_planted and study.weeks == PERIODS_WEEKS[-1]:
        week_of_year = (day // 7) % 52
        level = np.select([week_of_year < 13, week_of_year < 31], [0.0, 3.0], 1.0)
    elif study.is_planted:
        level = np.where(day < days * 0.45, 0.0, 2.5)
    volume = rng.normal(level, 1)
    modes = levels_of(["web", "phone", "store"], study, 0)
    site = np.arange(count) % 2
    # No column measures why the second site is missed wider.
    noise = rng.normal(0, np.where(study.has_sites & (site == 1), 5.0, 1.0))
    target = 10 + 2 * volume + noise
    table = pd.DataFrame({
        "row_id": [f"r{number:05d}" for number in range(count)],
        "day": (FIRST_DAY + pd.to_timedelta(day, "D")).strftime("%Y-%m-%d"),
        "site": levels_of(["north", "south"], study, 4)[site], "volume": _numbers(volume),
        "mode": modes[rng.integers(0, len(modes), count)],
        "staffing": _numbers(target)}, dtype=object)
    if study.target_type == "boolean":
        table["staffing"] = np.where(target > np.median(target), "yes", "no")
    if study.is_missing:
        _with_missing(table, ["volume", "mode", "staffing"], rng)
    if study.has_perfect_pair:
        table["volume_again"] = [value and f"{2 * float(value):.3f}"
                                 for value in table["volume"]]
    if study.has_nearly_constant:
        table["setting"] = _nearly_constant(count)
    return table, names_of(["volume", "mode"], study)


def periods_study(study: MadePeriods, folder: Path) -> Walked:
    """`study` in the new `folder`, prepared, and its periods run gone to its end, each Period
    column accepted."""
    table, names = _periods_table(study)
    predictors = [names.get(name, name) for name in (
        "volume", "mode", "volume_again", "setting") if name in table]

    def search_the_rows(content: dict[str, object]) -> None:
        content["objective"]["targets"] = [
            {"target": "staffing", "predictors": predictors, "notes": ""}]
        content["columns"]["period_columns"] = ["day"]
        content["columns"]["grouping_columns"] = ["site"] if study.has_sites else []
        content["periods"]["grain"] = study.grain

    return _walked(folder, "periods", table, names, search_the_rows)


# --- describe ---------------------------------------------------------------------------------


def _describe_table(study: MadeDescribe) -> tuple[pd.DataFrame, dict[str, str]]:
    """The Raw rows of `study`, every value a string, under the plain names, with the name each
    goes by."""
    rng = np.random.default_rng([3553, study.seed])
    count = study.rows
    week = np.arange(count) // 10
    if study.has_gap:
        # Each empty week's rows fall in the weeks after it, so none is lost.
        week = week + sum(np.where(week >= empty, 1, 0) for empty in (3, 4))
    weight = rng.lognormal(3, 0.5, count)
    table = pd.DataFrame({
        "row_id": [f"r{number:05d}" for number in range(count)],
        "day": (FIRST_DAY + pd.to_timedelta(7 * week + np.arange(count) % 7, "D"))
        .strftime("%Y-%m-%d"), "weight": _numbers(weight),
        "cost": _numbers(3 * weight + rng.normal(0, 6, count)),
        "minutes": _numbers(rng.normal(20, 2, count)),
        "items": rng.poisson(4, count).astype(str)}, dtype=object)
    if not study.has_date:
        table = table.drop(columns="day")
    if study.has_categories:
        place = rng.integers(0, 3, count)
        table["site"] = levels_of(["pump", "road", "yard"], study, 1)[place]
        table["late"] = np.where(rng.random(count) < 0.2 + 0.2 * place, "yes", "no")
        if study.has_perfect_pair:
            table["area"] = np.array(["east", "west", "south"], dtype=object)[place]
    if study.is_missing:
        _with_missing(table, ["cost", "minutes"], rng)
        table.loc[table["cost"] == "", "items"] = ""
    if study.has_perfect_pair:
        table["minutes_again"] = [value and f"{2 * float(value):.3f}"
                                  for value in table["minutes"]]
    if study.has_nearly_constant:
        table["setting"] = _nearly_constant(count)
    return table, names_of([name for name in ("weight", "cost", "site") if name in table],
                           study)


def describe_study(study: MadeDescribe, folder: Path) -> Walked:
    """`study` in the new `folder`, prepared, and its describe run gone to its end."""
    table, names = _describe_table(study)

    def describe_the_rows(content: dict[str, object]) -> None:
        content["columns"]["period_columns"] = ["day"] if study.has_date else []
        content["columns"]["grouping_columns"] = (
            [names["site"]] if study.has_categories else [])
        if study.has_limits:
            content["suite"]["add"] = ["capability:minutes:14:26:20"]
        if study.whole_population:
            content["analysis"]["describe"] = "whole_population"

    return _walked(folder, "describe", table, names, describe_the_rows)
