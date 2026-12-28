"""The Replay scripts of forecast, periods and describe (0.6 build ticket 35, part 2).

Each run leaves one script in the Data packet's `replay` folder, named for its Workflow and
made from the run log alone. `replayed_workflows.py` says what it leaves and what it must make
again, and `test_replay_script.py` describes the files.

describe's script may hold, beside its steps, the list of the sections it makes. It must where
it would pass `MOST_LINES` lines.

forecast's script also forecasts on from newer weeks: `python replay/forecast.py <newer>.csv`,
where an argument that ends in `.csv`, in any place, is a file of the person's with the
columns the run read, as the Raw data has them. Its rows in weeks after the run's last one are
added to each series, the weeks between included, and the kept method, in its shape, is fitted
again to them all. The script writes `NEWER_FILE` beside itself, a row for each measure,
series and week ahead, says how many weeks came in, and names each week between with no row by
its Monday. Of its rows in the run's own weeks, only those of the last are read: where the run
ended midweek and the Study's rows and the newer ones make that week whole, it is made from
both, a row that is in both counted once. A week that isn't whole is left out, and named first.
Where there is nothing to forecast from it says why and writes no file. The last line says
whether the newer weeks were used, after the verdict. Either way what the run published is made
again and compared as before.
"""

from __future__ import annotations

import ast
import dataclasses
import shutil
import warnings
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from statsmodels.tsa.exponential_smoothing.ets import ETSModel

import eda_helper as eh
import test_steps_periods as periods_study
from eda_helper import forecasting, replay_script, report_forecast, run_file, suite_models
from eda_helper.guide import entries_of
from eda_helper.records import LogRow
from eda_helper.replay_forecast import is_often_without, weekdays_with_rows_of
from eda_helper.replay_periods import LEADS_MODELS
from eda_helper.replay_recipe import write_replay_scripts
from eda_helper.run_plan import LEADS_MODEL_TYPES
from explore_walks import decide_warned, edit_run_file, go_to_the_end, new_run
from made_workflows import (Walked, describe_study, forecast_study, forecast_table,
                            made_describe, made_forecast)
from replayed_estimates import (numbers_of, rows_in, scores_of, scripts_in, shape_problems,
                                unsorted_numbers_of)
from replayed_workflows import (NOT_COVERED, TABLES, table_at, table_problems,
                                tables_to_make_again, workflow_problems)
from report_checks import links, text_of, topic_path, tree_of
from test_describe_run_log import CAPABILITY, CLEAN, write_orders
from test_forecast_run_log import (DATE, LABEL, MEASURES, forecast_again, yearly_orders)
from test_replay_script import Replayed, finished
from test_report_forecast import noisy_orders
from test_run_log import files_not_made_again
from test_steps_explore_links import CATEGORY, NUMBER, write_clean
from test_steps_forecast import forecast_run

MOST_LINES = 400
NEWER_FILE = "forecast-from-newer-weeks.csv"
AHEAD = ["measure", "series", "week", *forecasting.INTERVAL_COLUMNS]
# Of the made Studies: ETS and seasonal naive kept for three sites whose names are odd, its
# weeks summed; and ARIMA with the year's shape, its weeks averaged and some of them empty.
BY_SITE, YEARLY_MEAN = 1, 14
# Its rows are read whole, so the parts and the years are compared.
WHOLE_POPULATION = 2
RUNS = {"yearly": "forecast", "by site, from raw data": "forecast", "planted": "periods",
        "daily": "periods", "orders": "describe", "from raw data": "describe"}
WITH_A_REPORT = ("yearly", "planted", "orders")


@dataclass(frozen=True, kw_only=True)
class Ran:
    """A run gone to its end, and its Workflow."""

    study_folder: Path
    run_folder: Path
    workflow: str
    has_raw_data: bool

    @property
    def rows(self) -> list[LogRow]:
        return rows_in(self.run_folder)

    @property
    def script(self) -> Path:
        """The run's script."""
        found = scripts_in(self.run_folder)
        assert list(found) == [self.workflow], "the run has no Replay script"
        return found[self.workflow]

    def finished(self, away: Path, *arguments: str) -> Replayed:
        """What the script leaves, run on `arguments` from the new folder `away`."""
        return finished(self.script, away, *arguments)


def _ran_of(name: str, folder: Path) -> Path:
    """The folder of the run `name`, gone to its end in the new Study `folder`."""
    if name == "yearly":
        eh.new_study(folder)
        write_clean(folder, "clean-orders-1", yearly_orders(),
                    {"order_id": LABEL, "order_date": DATE, "cost": NUMBER, "minutes": NUMBER},
                    unit_key="order_id", date_column="order_date")
        return forecast_run(folder, "yearly", {
            "date": "order_date", "measures": MEASURES, "horizon": 6},
            report_forecast.forecast_report).run_folder
    if name == "by site, from raw data":
        return forecast_study(made_forecast(BY_SITE), folder).run_folder
    if name == "from raw data":
        return describe_study(made_describe(WHOLE_POPULATION), folder).run_folder
    if name == "orders":
        return _described_orders(folder)
    if name == "planted":
        # Periods at north and none at south, whose Target is missed wider, so it is a Lead.
        volume = periods_study.levels_of_periods(periods_study.PLANTED_WEEKS,
                                                 periods_study.PLANTED_LEVELS)
        table = periods_study.shifts_table(
            {"north": volume, "south": np.full(7 * periods_study.WEEKS, 2.0)}, seed=3,
            lead_site="south")
        run = periods_study.new_periods_run(folder.parent, table, grouping=["site"])
        periods_study.go_to_the_end(run)
        return run._folder
    table = periods_study.shifts_table({"north": np.full(7 * 30, 1.0)}, seed=11, weeks=30,
                                       weekend_shift=3.0)
    run = periods_study.new_periods_run(folder.parent, table, grouping=[], grain="day")
    with periods_study.stub_report_in_place():
        periods_study.go_to_the_end(run)
    return run._folder


def _described_orders(folder: Path) -> Path:
    """Orders described on Training rows, week by week, against spec limits."""
    eh.new_study(folder)
    write_orders(folder)
    run = new_run(folder, "describe", "first")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["clean_datasets"] = [CLEAN]
        content["columns"]["period_columns"] = ["order_date"]
        content["suite"]["add"] = [CAPABILITY]

    edit_run_file(run._folder, name_the_data)
    go_to_the_end(run, decide_warned)
    return run._folder


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> Callable[[str], Ran]:
    """Each of RUNS by its name, run once."""
    made: dict[str, Ran] = {}

    def run_of(name: str) -> Ran:
        if name not in made:
            folder = tmp_path_factory.mktemp("replayed") / "study"
            made[name] = Ran(run_folder=_ran_of(name, folder), study_folder=folder,
                             workflow=RUNS[name], has_raw_data="raw data" in name)
        return made[name]
    return run_of


@pytest.fixture(params=RUNS)
def ran(request: pytest.FixtureRequest, runs: Callable[[str], Ran]) -> Ran:
    """Each run in turn."""
    return runs(request.param)


@pytest.fixture(params=WITH_A_REPORT)
def reported(request: pytest.FixtureRequest, runs: Callable[[str], Ran]) -> Ran:
    """Each run with its real Report, one of each Workflow, in turn."""
    return runs(request.param)


@pytest.fixture
def copied(reported: Ran, tmp_path: Path) -> Ran:
    """A copy of `reported` for one test to change."""
    return copy_of(reported, tmp_path / "copy")


def copy_of(whole: Ran, folder: Path) -> Ran:
    """A copy of the run and its Study in the new `folder`."""
    shutil.copytree(whole.study_folder, folder)
    return dataclasses.replace(whole, study_folder=folder,
                               run_folder=folder / whole.run_folder.name)


# --- Every number -----------------------------------------------------------------------------


def test_each_number_and_table_a_script_covers_is_made_again(ran: Ran, tmp_path: Path) -> None:
    assert workflow_problems(ran.run_folder, ran.workflow, tmp_path / "away",
                             has_raw_data=ran.has_raw_data) == []


def test_the_runs_between_them_publish_each_kind_of_number_and_table(
        runs: Callable[[str], Ran]) -> None:
    """The study's own check: nothing is left untested since no run has it."""
    rows = [row for name in RUNS for row in runs(name).rows]
    for action, name in (
            ("forecast_method_kept", "scores"), ("forecast_method_kept", "pattern_p_value"),
            ("forecast_scored", "inside_95"), ("forecast_made", "first_week_ahead"),
            ("periods_tested", "share_removed"), ("period_change_measured", "low"),
            ("lead_offered", "largest_adjusted_p_value"), ("distribution_chosen", "kept"),
            ("headline_chosen", "estimate"), ("row_groups_found", "group_rows"),
            ("capability_read", "readings")):
        assert numbers_of(rows, {action: (name,)}), (action, name)
    names = [(runs(name).workflow, path.name) for name in RUNS
             for path in tables_to_make_again(runs(name).run_folder, runs(name).workflow)]
    # Recurring Periods tested on a held-out year take three years, which a made Study has.
    lacking = {start for workflow, starts in TABLES.items() for start in starts
               if not any(held == workflow and name.startswith(start) for held, name in names)}
    assert lacking <= {"held-out-effects-"}


def test_a_number_the_log_gains_with_no_part_of_a_script_is_found(ran: Ran) -> None:
    assert unsorted_numbers_of(ran.rows) == set()


def test_the_periods_kept_and_the_days_grouped_are_printed(runs: Callable[[str], Ran],
                                                           tmp_path: Path) -> None:
    """A Period's edges are dates, so they aren't among the scores."""
    kept = []
    for name in ("planted", "daily"):
        printed = " ".join(runs(name).finished(tmp_path / name).printed.split())
        for row in runs(name).rows:
            if row.action == "periods_tested" and row.parameters["kept"]:
                kept.append(row.parameters["kind"])
                for label in row.parameters.get("periods") or []:
                    assert label in printed
    assert {"timeline", "day_group"} <= set(kept)


def test_periods_seen_in_two_years_and_never_tested_have_their_edges_compared(
        runs: Callable[[str], Ran], tmp_path: Path) -> None:
    """And a run that began them in other weeks, or found another count of them, differs."""
    planted = copy_of(runs("planted"), tmp_path / "copy")
    seen = next(row.parameters for row in planted.rows if row.action == "periods_tested"
                and row.parameters.get("exploratory_only"))
    assert not seen["tested"] and len(seen["first_weeks"]) > 1
    compared = [score["reproduced"] for score in scores_of(planted.finished(tmp_path / "away"))
                if score["measure"] == "first_weeks"]
    assert set(seen["first_weeks"]) <= set(compared)
    recipe = planted.script.with_suffix(".json")
    held = recipe.read_text(encoding="utf-8")
    count = len(seen["first_weeks"])
    assert f" of {count} that recur" in held
    recipe.write_text(held.replace(f" of {count} that recur", f" of {count + 1} that recur"),
                      encoding="utf-8")
    replay_script.write_script(recipe)
    other = planted.finished(tmp_path / "away-other")
    assert not other.result["verdict"].startswith("matches")


def test_each_model_that_looks_for_leads_is_fitted_as_the_run_fits_it() -> None:
    run_s_own = {row.name: (row.fit, row.predict) for row in suite_models.MODELS
                 if row.tier == run_file.ALWAYS_RUN
                 and set(row.target_types) & set(LEADS_MODEL_TYPES)}
    assert LEADS_MODELS == run_s_own


def test_a_test_that_searches_nothing_again_has_its_p_value_compared(
        runs: Callable[[str], Ran], tmp_path: Path) -> None:
    """The timeline's test makes the whole search again on each shuffle, so it alone may be
    named as not covered."""
    daily = runs("daily")
    published = Counter(row.parameters["p_value"] for row in daily.rows
                        if row.action == "periods_tested" and row.parameters["tested"]
                        and row.parameters["kind"] != "timeline")
    assert published
    compared = Counter(score["published"] for score in scores_of(
        daily.finished(tmp_path / "away")) if score["measure"] == "p_value")
    assert published - compared == Counter()


def test_a_weekly_chart_s_other_limits_are_compared_by_describe(
        runs: Callable[[str], Ran], tmp_path: Path) -> None:
    orders = runs("orders")
    published = Counter(row.parameters["outside_within_limits"] for row in orders.rows
                        if row.action == "column_charted"
                        and row.parameters["outside_within_limits"] is not None)
    assert published
    compared = Counter(score["published"] for score in scores_of(
        orders.finished(tmp_path / "away")) if score["measure"] == "outside_within_limits")
    assert published - compared == Counter()


# --- The log and the files --------------------------------------------------------------------


def columns_read_by(ran: Ran) -> set[str]:
    """The columns of the Clean dataset the run's Workflow reads."""
    content = run_file.read_run_file(ran.run_folder / "run.json")
    if ran.workflow == "forecast":
        section = content["forecast"]
        return {section["date"], *(each["measure"] for each in section["measures"]),
                *filter(None, [section["group"]])}
    if ran.workflow == "periods":
        return {*content["columns"]["period_columns"], *content["columns"]["grouping_columns"],
                *(name for target in content["objective"]["targets"]
                  for name in (target["target"], *target["predictors"]))}
    [described] = [row for row in ran.rows if row.action == "columns_described"]
    return set(described.parameters["types"])


def test_the_log_says_how_each_column_was_read_and_the_versions_used(ran: Ran) -> None:
    """What a script can't do without, logged as effects logs it."""
    read = [row for row in ran.rows if row.action == "column_read"]
    assert columns_read_by(ran) <= {row.column for row in read}
    for row in read:
        assert {"sources", "read_as", "type", "changes", "is_in_dataset"} <= set(row.parameters)
    versions = [row.parameters["versions"] for row in ran.rows
                if row.action == "constants_used"]
    assert versions and all("numpy" in each for each in versions)


def test_the_script_is_two_files_of_steps_and_copies_and_is_built_from_the_log_alone(
        ran: Ran, tmp_path: Path) -> None:
    text = ran.script.read_text(encoding="utf-8")
    assert shape_problems(ran.run_folder, lists_sections=ran.workflow == "describe") == []
    lists = [node.value for node in ast.parse(text).body if isinstance(node, ast.Assign)]
    assert len(text.splitlines()) <= MOST_LINES or lists
    for held in lists:
        sections = ast.literal_eval(held)
        assert len(sections) > 1 and all(isinstance(name, str) for name in sections)
    assert files_not_made_again(ran.run_folder / "packet", tmp_path / "again") == []


# --- Where something differs or is gone -------------------------------------------------------


def test_a_changed_cell_of_the_packet_s_table_is_named_by_its_file(copied: Ran, tmp_path: Path
                                                                   ) -> None:
    start, column = {"forecast": ("weekly-series-", "value"),
                     "periods": ("in-sample-effects-", "estimate"),
                     "describe": ("quantiles", "median")}[copied.workflow]
    path = next(path for path in tables_to_make_again(copied.run_folder, copied.workflow)
                if path.name.startswith(start))
    cells = table_at(path)
    cells[column][0] = str(float(cells[column][0]) + 1000)
    pd.DataFrame(cells).to_csv(path, index=False)
    ran = copied.finished(tmp_path / "away")
    assert not ran.result["verdict"].startswith("matches")
    assert any(path.name in sentence for sentence in ran.result["differences"])
    assert all(score["reproduced"] is not None for score in ran.result["scores"])


def test_a_packet_that_lost_a_table_is_said_to_have_none_and_the_script_goes_on(
        copied: Ran, tmp_path: Path) -> None:
    path = tables_to_make_again(copied.run_folder, copied.workflow)[0]
    path.unlink()
    ran = copied.finished(tmp_path / "away")
    assert path.name in ran.printed
    assert all(score["reproduced"] is not None for score in ran.result["scores"])


def test_without_the_raw_data_it_starts_from_the_clean_dataset_and_says_so(
        runs: Callable[[str], Ran], tmp_path: Path) -> None:
    for name in ("by site, from raw data", "from raw data"):
        changed = copy_of(runs(name), tmp_path / f"copy-{RUNS[name]}")
        (changed.study_folder / "raw" / "rows.csv").unlink()
        ran = changed.finished(tmp_path / f"away-{RUNS[name]}")
        assert "rows.csv" in ran.result["verdict"]
        assert ran.result["verdict"].startswith("matches")
        assert table_problems(changed.run_folder, changed.workflow) == []


@pytest.mark.parametrize(("name", "action", "lost"), [
    ("yearly", "series_built", "how"), ("yearly", "forecast_method_kept", "shape"),
    ("yearly", "column_read", "type"), ("planted", "periods_searched", "predictors"),
    ("planted", "period_count_chosen", "first_steps"), ("planted", "dataset_used", "sources"),
    ("orders", "columns_described", "parts"), ("orders", "pairs_ranked", "seed")])
def test_a_log_that_lacks_what_a_script_reads_never_stops_the_report(
        name: str, action: str, lost: str, runs: Callable[[str], Ran], tmp_path: Path) -> None:
    rows = [row if row.action != action else dataclasses.replace(row, parameters={
        held: value for held, value in row.parameters.items() if held != lost})
        for row in runs(name).rows]
    said = text_of(tree_of(write_replay_scripts(tmp_path, rows, links(),
                                                workflow=RUNS[name])))
    assert not (tmp_path / "replay").exists()
    assert "has no Replay script" in said
    assert f"({lost}, in {action})" in said


# --- The Report, the packet and the guide -----------------------------------------------------


def test_the_report_names_the_script_and_never_says_it_matched(reported: Ran) -> None:
    decided = topic_path(reported.run_folder, "how_this_run_decided")
    pages = {path: text_of(tree_of(path.read_text(encoding="utf-8")))
             for path in decided.parent.glob("*.html")}
    naming = {path for path, page in pages.items()
              if f"replay/{reported.workflow}.py" in page}
    # Where the run's choices are, and where the numbers it makes again are.
    assert decided in naming and len(naming) > 1
    assert "The Toolbox hasn't run" in pages[decided]
    for page in pages.values():
        for claim in ("script matched", "script matches"):
            assert claim not in page.lower()


def test_the_packet_s_readme_says_how_to_run_the_script(ran: Ran) -> None:
    readme = (ran.run_folder / "packet" / "README.md").read_text(encoding="utf-8")
    assert f"python replay/{ran.workflow}.py" in readme
    assert "makes one model and its scores again" not in readme
    assert (NEWER_WORDS in " ".join(readme.split())) == (ran.workflow == "forecast")


# How the packet's README and the guide speak of what only forecast's script does.
NEWER_WORDS = "newer weeks"


def test_the_statistics_guide_s_entry_tells_of_the_three_scripts() -> None:
    [entry] = entries_of(["replay-script"])
    for word in (*(f"{workflow}.py" for workflow in NOT_COVERED), NEWER_WORDS):
        assert word in entry, word


# --- A forecast on from newer weeks -----------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class Newer:
    """A made forecast Study whose script reads newer weeks: its run, and the rows of four weeks
    more under the names the Study's columns go by."""

    ran: Ran
    walked: Walked
    rows: pd.DataFrame

    @property
    def last_week(self) -> pd.Timestamp:
        """The Monday of the last week the run read."""
        [built] = [row for row in self.ran.rows if row.action == "series_built"]
        return pd.Timestamp(built.parameters["parts"]["confirmation"]["last_week"])

    @property
    def left(self) -> Path:
        """The file of the forecast on from newer weeks."""
        return self.ran.script.with_name(NEWER_FILE)

    def without_week(self, number: int) -> pd.DataFrame:
        """The newer rows but those of the week `number` after the run's last."""
        week = weeks_of_rows(self.rows["day"])
        return self.rows[week != self.last_week + pd.Timedelta(weeks=number)]

    def forecast_on(self, rows: pd.DataFrame, away: Path) -> str:
        """What the script prints, given `rows` as a file of newer weeks."""
        source = away.with_name(f"{away.name}.csv")
        rows.to_csv(source, index=False, encoding="utf-8")
        return self.printed_with(source, away)

    def printed_with(self, source: Path, away: Path) -> str:
        """What the script prints given the file at `source`, once it has made the run's own
        numbers again."""
        self.left.unlink(missing_ok=True)
        left = self.ran.finished(away, str(source))
        assert left.result["verdict"] == "matches", left.result["differences"]
        said = left.result["newer_weeks"]
        assert left.printed.splitlines()[-1] == f"matches. {said}"
        was_used = "were used" if self.left.exists() else "weren't used"
        assert said.startswith(f"The newer weeks in {source.name} {was_used}")
        return " ".join(left.printed.split())


@pytest.fixture(scope="module")
def newer(tmp_path_factory: pytest.TempPathFactory) -> Callable[[int], Newer]:
    """The made forecast Study of a seed with four newer weeks, run once."""
    made: dict[int, Newer] = {}

    def newer_of(seed: int) -> Newer:
        if seed not in made:
            study = made_forecast(seed)
            walked = forecast_study(study, tmp_path_factory.mktemp("newer") / "study")
            longer, names = forecast_table(study, more_weeks=4)
            rows = longer.iloc[len(walked.table):].rename(columns=names)
            ran = Ran(study_folder=walked.study_folder, run_folder=walked.run_folder,
                      workflow="forecast", has_raw_data=True)
            made[seed] = Newer(ran=ran, walked=walked, rows=rows)
        return made[seed]
    return newer_of


def weeks_of_rows(days: pd.Series) -> pd.Series:
    """The Monday of each of `days`."""
    dates = pd.to_datetime(days)
    return dates - pd.to_timedelta(dates.dt.day_of_week, "D")


def expected_ahead(history: np.ndarray, steps: int, held: dict[str, object],
                   training_weeks: int) -> np.ndarray:
    """The weeks ahead of `history` by the method the row `held` keeps, fitted to them all, by
    statsmodels alone. The run's Training part is the first `training_weeks`."""
    if held["kept"] == forecasting.SEASONAL_NAIVE:
        return history[-forecasting.SEASON_WEEKS:][:steps]
    if held["kept"] == forecasting.ETS:
        trend, damped = held["shape"]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return ETSModel(pd.Series(history), error="add", trend=trend,
                            damped_trend=damped).fit(disp=False).forecast(steps).to_numpy()
    return forecast_again(history, steps, held, training_weeks)


def assert_forecast_on(newer: Newer, rows: pd.DataFrame, weeks: int, *,
                       is_last_made_again: bool = False,
                       left_out: tuple[pd.Timestamp, ...] = ()) -> None:
    """The file the script left forecasts on from the run's weeks and `weeks` more, by `rows`,
    those after the run's last week alone, or those of that week too where it
    `is_last_made_again`. The weeks `left_out` are filled in from those on each side."""
    ahead = pd.DataFrame(table_at(newer.left))
    assert list(ahead) == AHEAD
    [built] = [row for row in newer.ran.rows if row.action == "series_built"]
    kept = {row.parameters["series"]: row.parameters for row in newer.ran.rows
            if row.action == "forecast_method_kept"}
    [published] = [path for path in tables_to_make_again(newer.ran.run_folder, "forecast")
                   if path.name.startswith("weekly-series-")]
    before = pd.DataFrame(table_at(published))
    run_weeks = before["week"].nunique()
    monday = weeks_of_rows(rows["day"])
    after = pd.date_range(newer.last_week + pd.Timedelta(weeks=1), periods=weeks, freq="7D")
    if is_last_made_again:
        after = after.insert(0, newer.last_week)
        before = before[before["week"] != f"{newer.last_week:%Y-%m-%d}"]
    assert list(dict.fromkeys(ahead["series"])) == built.parameters["series"]
    grouping = built.parameters["grouping_column"]
    for name, own in ahead.groupby("series"):
        here = monday.isin(after)
        if grouping is not None:
            here &= rows[grouping] == name
        values = pd.to_numeric(rows.loc[here, built.target], errors="coerce")
        totals = values.groupby(monday[here]).agg(built.parameters["how"]).reindex(after)
        if built.parameters["how"] != "mean":
            totals = totals.fillna(0)
        totals = totals.astype(float)
        totals[totals.index.isin(left_out)] = np.nan
        history = pd.concat([pd.to_numeric(before.loc[before["series"] == name, "value"],
                                           errors="coerce"), totals], ignore_index=True)
        steps = built.parameters["horizon"]
        weekly = history.interpolate(limit_direction="both").to_numpy(dtype=float)
        assert set(own["measure"]) == {built.target}
        first = after[-1] + pd.Timedelta(weeks=1)
        assert list(own["week"]) == [f"{week:%Y-%m-%d}" for week in
                                     pd.date_range(first, periods=steps, freq="7D")]
        numbers = own[list(forecasting.INTERVAL_COLUMNS)].astype(float)
        np.testing.assert_allclose(numbers["forecast"],
                                   expected_ahead(weekly, steps, kept[name],
                                                  run_weeks - 2 * steps), rtol=1e-4)
        assert (numbers["lower_95"] <= numbers["lower_80"]).all()
        assert (numbers["upper_80"] <= numbers["upper_95"]).all()
        np.testing.assert_allclose(numbers["upper_80"] - numbers["forecast"],
                                   numbers["forecast"] - numbers["lower_80"], rtol=1e-6)
        if kept[name]["kept"] == forecasting.SEASONAL_NAIVE:
            [made] = [row.parameters for row in newer.ran.rows if row.action == "forecast_made"
                      and row.parameters["series"] == name]
            year = forecasting.SEASON_WEEKS
            spread = np.sqrt(np.mean((weekly[year:] - weekly[:-year]) ** 2))
            np.testing.assert_allclose(numbers["upper_80"] - numbers["forecast"],
                                       made["interval_multiples"]["80"] * spread, rtol=1e-6)


@pytest.mark.parametrize("seed", [BY_SITE, YEARLY_MEAN])
def test_the_script_forecasts_on_from_newer_weeks_and_says_how_many(
        seed: int, newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(seed)
    printed = study.forecast_on(study.rows, tmp_path / "away")
    assert "4 weeks" in printed and NEWER_FILE in printed
    assert_forecast_on(study, study.rows, 4)


def test_the_methods_these_studies_keep_differ(newer: Callable[[int], Newer]) -> None:
    """The study's own check."""
    kept = {row.parameters["kept"] for seed in (BY_SITE, YEARLY_MEAN)
            for row in newer(seed).ran.rows if row.action == "forecast_method_kept"}
    assert kept == {forecasting.SEASONAL_NAIVE, forecasting.ETS, forecasting.ARIMA}


@pytest.mark.parametrize("seed", [BY_SITE, YEARLY_MEAN])
def test_a_week_with_no_newer_row_is_named_and_read_as_the_run_reads_one(
        seed: int, newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(seed)
    rows = study.without_week(2)
    printed = study.forecast_on(rows, tmp_path / "away")
    empty = study.last_week + pd.Timedelta(weeks=2)
    assert f"{empty:%Y-%m-%d}" in printed
    assert_forecast_on(study, rows, 4)


def test_a_newer_file_that_leaves_a_gap_after_the_run_s_last_week_is_warned_of(
        newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(BY_SITE)
    printed = study.forecast_on(study.without_week(1), tmp_path / "away")
    assert f"{study.last_week + pd.Timedelta(weeks=1):%Y-%m-%d}" in printed
    assert_forecast_on(study, study.without_week(1), 4)


def test_a_series_with_no_newer_row_in_a_week_others_have_is_named_with_the_week(
        newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(BY_SITE)
    [built] = [row.parameters for row in study.ran.rows if row.action == "series_built"]
    # What a script prints on Windows can lose a letter that isn't ASCII.
    lacking = next(name for name in built["series"] if name.isascii() and name.isprintable())
    week = study.last_week + pd.Timedelta(weeks=2)
    rows = study.rows[(weeks_of_rows(study.rows["day"]) != week)
                      | (study.rows[built["grouping_column"]] != lacking)]
    printed = study.forecast_on(rows, tmp_path / "away")
    assert f"{lacking} has no newer value in the weeks of {week:%Y-%m-%d}" in printed
    assert printed.count("has no newer value") == 1
    assert_forecast_on(study, rows, 4)


def test_newer_rows_in_the_run_s_own_weeks_aren_t_counted_twice(
        newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(BY_SITE)
    whole = pd.concat([study.walked.table.rename(columns=study.walked.names), study.rows])
    printed = study.forecast_on(whole, tmp_path / "away")
    assert "4 weeks" in printed
    assert_forecast_on(study, study.rows, 4)


def test_a_file_with_no_newer_week_gives_no_forecast_and_says_so(
        newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(BY_SITE)
    printed = study.forecast_on(study.walked.table.rename(columns=study.walked.names),
                                tmp_path / "away")
    assert f"{study.last_week:%Y-%m-%d}" in printed
    assert not study.left.exists()


def test_a_newer_file_that_can_t_be_used_is_named_and_what_it_lacks(
        newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(YEARLY_MEAN)
    absent = study.printed_with(tmp_path / "absent.csv", tmp_path / "away-absent")
    assert "absent.csv" in absent and not study.left.exists()
    lacking = study.forecast_on(study.rows.drop(columns="day"), tmp_path / "lacking")
    assert "lacking.csv" in lacking and "day" in lacking and not study.left.exists()


def test_a_run_of_the_script_with_no_newer_file_leaves_no_forecast_of_one(
        newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(BY_SITE)
    study.left.unlink(missing_ok=True)
    study.ran.finished(tmp_path / "away")
    assert not study.left.exists()


def test_a_level_the_run_never_saw_is_named_and_the_merged_ones_stay_together(
        tmp_path: Path) -> None:
    """Orders counted at nine sites, the two with the fewest read as one series."""
    folder = tmp_path / "study"
    eh.new_study(folder)
    orders = noisy_orders()
    write_clean(folder, "clean-orders-1", orders,
                {"order_id": LABEL, "order_date": DATE, "site": CATEGORY,
                 "order_value": NUMBER}, unit_key="order_id", date_column="order_date")
    run_folder = forecast_run(folder, "by-site", {
        "date": "order_date", "measures": [{"measure": "order_value", "how": "count"}],
        "group": "site", "horizon": 4}).run_folder
    ran = Ran(study_folder=folder, run_folder=run_folder, workflow="forecast",
              has_raw_data=False)
    [built] = [row.parameters for row in ran.rows if row.action == "series_built"]
    monday = pd.Timestamp(built["parts"]["confirmation"]["last_week"]) + pd.Timedelta(weeks=1)
    sites = [*built["read_as_other"], "atlantis"]
    days = [f"{monday + pd.Timedelta(days=day):%Y-%m-%d}" for day in (0, 3, 6)]
    newer = pd.DataFrame({"order_id": ["n1", "n2", "n3"], "order_date": days,
                          "site": sites, "order_value": [10, 20, 30]})
    source = tmp_path / "newer.csv"
    newer.to_csv(source, index=False)
    printed = " ".join(ran.finished(tmp_path / "away", str(source)).printed.split())
    assert "atlantis" in printed and "1 week" in printed
    ahead = pd.DataFrame(table_at(ran.script.with_name(NEWER_FILE)))
    assert list(dict.fromkeys(ahead["series"])) == built["series"]
    assert built["series"][-1] == "Other (2 levels)"


# --- Weeks that aren't whole ------------------------------------------------------------------

WEDNESDAY = 2


@pytest.fixture(scope="module")
def midweek(tmp_path_factory: pytest.TempPathFactory) -> Newer:
    """The made forecast Study of BY_SITE, whose rows end on a Wednesday. Its `rows` are the
    rest of that week and four weeks more."""
    study = made_forecast(BY_SITE)
    walked = forecast_study(study, tmp_path_factory.mktemp("midweek") / "study",
                            last_weekday=WEDNESDAY)
    longer, names = forecast_table(study, more_weeks=4)
    rows = longer[~longer["row_id"].isin(walked.table["row_id"])].rename(columns=names)
    return Newer(ran=Ran(study_folder=walked.study_folder, run_folder=walked.run_folder,
                         workflow="forecast", has_raw_data=True), walked=walked, rows=rows)


def own_rows_of(study: Newer) -> pd.DataFrame:
    """The Study's own Raw rows."""
    return study.walked.table.rename(columns=study.walked.names)


def last_rows_of(study: Newer) -> pd.DataFrame:
    """The Study's own rows of the run's last week."""
    own = own_rows_of(study)
    return own[weeks_of_rows(own["day"]) == study.last_week]


def test_a_week_the_run_ended_in_is_made_from_the_study_s_rows_and_the_newer_ones(
        midweek: Newer, tmp_path: Path) -> None:
    own = last_rows_of(midweek)
    rest = midweek.rows[weeks_of_rows(midweek.rows["day"]) == midweek.last_week]
    assert len(own) and len(rest)
    printed = midweek.forecast_on(midweek.rows, tmp_path / "away")
    assert (f"that of {midweek.last_week:%Y-%m-%d}, is made again from both: {len(own)} rows "
            f"of the Study and {len(rest)} more") in printed
    assert "4 weeks" in printed
    assert_forecast_on(midweek, pd.concat([own, midweek.rows]), 4, is_last_made_again=True)


def test_a_row_in_both_the_study_and_the_file_counts_once_and_one_alike_counts_too(
        midweek: Newer, tmp_path: Path) -> None:
    """The Unit key tells a row that is in both from another with the same values."""
    alike = last_rows_of(midweek).iloc[[0]].assign(row_id="another")
    whole = pd.concat([own_rows_of(midweek), alike, midweek.rows])
    printed = midweek.forecast_on(whole, tmp_path / "away")
    assert f"{len(last_rows_of(midweek))} rows are in both the Study" in printed
    assert_forecast_on(midweek, pd.concat([last_rows_of(midweek), alike, midweek.rows]), 4,
                       is_last_made_again=True)


def test_a_week_made_from_both_is_the_same_from_the_clean_dataset(
        midweek: Newer, tmp_path: Path) -> None:
    ran = copy_of(midweek.ran, tmp_path / "copy")
    (ran.study_folder / "raw" / "rows.csv").unlink()
    without = dataclasses.replace(midweek, ran=ran)
    source = tmp_path / "newer.csv"
    pd.concat([own_rows_of(midweek), midweek.rows]).to_csv(source, index=False)
    left = ran.finished(tmp_path / "away", str(source))
    assert left.result["newer_weeks"].startswith("The newer weeks in newer.csv were used")
    assert_forecast_on(without, pd.concat([last_rows_of(midweek), midweek.rows]), 4,
                       is_last_made_again=True)


@pytest.mark.parametrize("days_that_came", [(), (5, 6)])
def test_a_week_the_run_ended_in_that_stays_part_empty_is_left_out_and_named_first(
        days_that_came: tuple[int, ...], midweek: Newer, tmp_path: Path) -> None:
    """With none of the rest of the week, and with its Thursday and Friday missing."""
    is_rest = weeks_of_rows(midweek.rows["day"]) == midweek.last_week
    weekday = pd.to_datetime(midweek.rows["day"]).dt.day_of_week
    rows = midweek.rows[~is_rest | weekday.isin(days_that_came)]
    left_out = len(last_rows_of(midweek)) + int((is_rest & weekday.isin(days_that_came)).sum())
    printed = midweek.forecast_on(rows, tmp_path / "away")
    said = f"The week of {midweek.last_week:%Y-%m-%d} isn't whole"
    assert said in printed and f"with its {left_out} rows" in printed
    first = midweek.last_week + pd.Timedelta(weeks=5)
    assert f"the first week forecast, that of {first:%Y-%m-%d}, rests partly on" in printed
    assert printed.index(said) < printed.index("4 weeks")
    assert_forecast_on(midweek, rows, 4, is_last_made_again=True,
                       left_out=(midweek.last_week,))


def test_the_newest_week_of_the_file_is_left_out_where_it_isn_t_over(
        newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(BY_SITE)
    newest = study.last_week + pd.Timedelta(weeks=4)
    rows = study.rows[pd.to_datetime(study.rows["day"]) <= newest + pd.Timedelta(days=2)]
    left_out = int((weeks_of_rows(rows["day"]) == newest).sum())
    printed = study.forecast_on(rows, tmp_path / "away")
    assert f"The week of {newest:%Y-%m-%d} isn't whole" in printed
    assert f"with its {left_out} rows" in printed
    assert f"the first week forecast is that of {newest:%Y-%m-%d}" in printed
    assert "3 weeks" in printed
    assert_forecast_on(study, rows, 3)


def test_a_file_that_starts_midweek_has_that_week_left_out_and_filled_in(
        newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(BY_SITE)
    first = study.last_week + pd.Timedelta(weeks=1)
    rows = study.rows[pd.to_datetime(study.rows["day"]) >= first + pd.Timedelta(days=3)]
    printed = study.forecast_on(rows, tmp_path / "away")
    assert f"The week of {first:%Y-%m-%d} isn't whole" in printed
    assert "Of those, 1 week left out above is filled in." in printed
    assert_forecast_on(study, rows, 4, left_out=(first,))


def test_a_file_whose_only_newer_week_isn_t_over_gives_no_forecast(
        newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(BY_SITE)
    first = study.last_week + pd.Timedelta(weeks=1)
    printed = study.forecast_on(
        study.rows[pd.to_datetime(study.rows["day"]) <= first + pd.Timedelta(days=1)],
        tmp_path / "away")
    assert f"The week of {first:%Y-%m-%d} isn't whole" in printed
    assert not study.left.exists()


def test_a_run_whose_last_week_the_file_only_completes_is_forecast_on_from_it(
        midweek: Newer, tmp_path: Path) -> None:
    rest = midweek.rows[weeks_of_rows(midweek.rows["day"]) == midweek.last_week]
    midweek.forecast_on(rest, tmp_path / "away")
    assert_forecast_on(midweek, pd.concat([last_rows_of(midweek), rest]), 0,
                       is_last_made_again=True)


def test_a_study_whose_rows_can_t_be_read_says_the_newer_weeks_weren_t_used(
        midweek: Newer, tmp_path: Path) -> None:
    ran = copy_of(midweek.ran, tmp_path / "copy")
    (ran.study_folder / "raw" / "rows.csv").unlink()
    shutil.rmtree(next(ran.study_folder.glob("clean-*")))
    source = tmp_path / "newer.csv"
    midweek.rows.to_csv(source, index=False)
    left = ran.finished(tmp_path / "away", str(source))
    assert left.result["verdict"].startswith("Not reproduced")
    assert "The newer weeks in newer.csv weren't used" in left.printed.splitlines()[-1]


def test_the_intervals_on_newer_weeks_say_how_few_validation_weeks_they_rest_on(
        newer: Callable[[int], Newer], tmp_path: Path) -> None:
    study = newer(BY_SITE)
    [built] = [row.parameters for row in study.ran.rows if row.action == "series_built"]
    printed = study.forecast_on(study.rows, tmp_path / "away")
    assert (f"rest on {built['parts']['validation']['weeks']} Validation weeks, so they can be "
            "far off") in printed


@pytest.mark.parametrize(("open_days", "lacking", "is_whole"), [
    (range(5), (5, 6), True), (range(5), (4, 5, 6), False), (range(7), (6,), False),
    (range(7), (), True)])
def test_a_week_is_whole_by_the_days_the_run_s_own_weeks_have_rows_on(
        open_days: range, lacking: tuple[int, ...], is_whole: bool) -> None:
    """A business closed at weekends has whole weeks that end on a Friday."""
    days = np.array([7 * week + day for week in range(40) for day in open_days])
    monday = np.flatnonzero((np.arange(7) + 3) % 7 == 0)[0]
    lacks = np.isin(np.arange(7), lacking)
    assert is_often_without(weekdays_with_rows_of(days + monday), lacks) == is_whole
