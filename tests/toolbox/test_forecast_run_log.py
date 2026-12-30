"""What forecast writes in its run log (0.6's ticket 35, part 1): a row for each choice inside
its steps, with what a script needs to make the same choice again.

The rows are read from the packet's log after a run through the runner, and are held to the
tables the same run published. A measure stands in the log's `target`, as what the run
forecasts. The actions, each with the parameters these tests read:

- `dataset_used`, as explore writes it;
- `series_built`, one for each measure, the person's, whose Run file names it: `how`,
  `date_column`, `grouping_column` (None for none), `series` (their names, in order),
  `read_as_other` (the levels read together as Other), `horizon`, and `parts`: the `weeks`,
  `first_week` and `last_week` of `training`, `validation` and `confirmation`;
- `forecast_method_kept`, one for each series: `series`, `kept`, `scores` (the `mae` and `mase`
  of each method tried), `left_out` (why, by each method not tried), `pattern_p_value`,
  `shape` (the trend of ETS or of STL and whether it is damped, ARIMA's three orders, None for
  seasonal naive) and `fourier_pairs` (the year's sine and cosine pairs ARIMA reads, 0 for
  none);
- `forecast_scored`, the kept method on the Confirmation weeks: `series`, `method`, `weeks`,
  `mae`, `mase`, `inside_80` and `inside_95`;
- `forecast_made`: `series`, `method`, `horizon`, `interval_multiples` (how many of the method's
  standard errors the 80% and 95% intervals reach, by "80" and "95") and `first_week_ahead`
  (its `week` and each number of the forecast's first row);
- `warning_given` for each warning of a series.

A published number is in its row at every digit, and is None where the table has none.
"""

from __future__ import annotations

import re
import warnings
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats
from statsmodels.tsa.exponential_smoothing.ets import ETSModel
from statsmodels.tsa.forecasting.stl import STLForecast
from statsmodels.tsa.statespace.sarimax import SARIMAX

import eda_helper as eh
import run_log_checks
import scaling
from eda_helper import forecasting, split, steps_forecast
from eda_helper.artifacts import artifact_id_of
from eda_helper.records import ArtifactData
from eda_helper.run_log import LogRow
from run_log_checks import as_logged
from test_report_forecast import noisy_orders
from test_steps_explore_links import CATEGORY, NUMBER, write_clean
from test_steps_forecast import Forecasted, artifacts_of, forecast_run

LABEL = {"type": "identifier"}
DATE = {"type": "date", "format": "%Y-%m-%d"}
MEASURES = [{"measure": "cost", "how": "sum"}, {"measure": "minutes", "how": "mean"}]
YEARLY_WEEKS, ORDERS_A_WEEK = 170, 6
# A week no order falls in, so its mean is filled in and the run warns of it.
EMPTY_WEEK = 40


def rows_of(run: Forecasted, action: str) -> list[LogRow]:
    """The rows of `action` in the run's log that still hold."""
    return [row for row in run_log_checks.standing_rows_of(run.run_folder)
            if row.action == action]


def by_series(run: Forecasted, action: str) -> dict[tuple[str, str], LogRow]:
    """The rows of `action` by the measure and the series each is about."""
    rows = rows_of(run, action)
    found = {(row.target, row.parameters["series"]): row for row in rows}
    assert len(found) == len(rows), "two rows are about one series"
    return found


def published(run: Forecasted, prefix: str, *names: str) -> ArtifactData:
    """The Artifact the run published for a measure, or for one of its series."""
    [found] = [artifact for artifact in artifacts_of(run.inputs.earlier)
               if artifact.id == artifact_id_of(prefix, *names)]
    return found


def scores_of(run: Forecasted) -> dict[tuple[str, str], dict[str, object]]:
    """What the run published on the method kept, by measure and series."""
    return {(score["measure"], score["series"]): score
            for score in steps_forecast.scores_of(run.inputs)}


def yearly_orders() -> pd.DataFrame:
    """Orders over 170 weeks whose cost and minutes rise and fall with the year, with no order
    in one week."""
    rng = np.random.default_rng(4)
    week = np.repeat(np.delete(np.arange(YEARLY_WEEKS), EMPTY_WEEK), ORDERS_A_WEEK)
    days = np.datetime64("2022-01-03") + 7 * week + np.arange(len(week)) % 7
    season = np.sin(2 * np.pi * week / forecasting.WEEKS_PER_YEAR)
    return pd.DataFrame({
        "order_id": [f"o{number:04d}" for number in range(len(week))],
        "order_date": days.astype(str),
        "cost": 50 + 15 * season + rng.normal(0, 4, len(week)),
        "minutes": 20 + 6 * season + 0.02 * week + rng.normal(0, 2, len(week))})


@pytest.fixture(scope="module")
def yearly(tmp_path_factory: pytest.TempPathFactory) -> Forecasted:
    """Two measures that follow the year, forecast six weeks ahead."""
    folder = tmp_path_factory.mktemp("log-yearly") / "study"
    eh.new_study(folder)
    write_clean(folder, "clean-orders-1", yearly_orders(),
                {"order_id": LABEL, "order_date": DATE, "cost": NUMBER, "minutes": NUMBER},
                unit_key="order_id", date_column="order_date")
    return forecast_run(folder, "yearly", {"date": "order_date", "measures": MEASURES,
                                           "horizon": 6})


@pytest.fixture(scope="module")
def noisy(tmp_path_factory: pytest.TempPathFactory) -> Forecasted:
    """Orders counted at nine sites, under two years of weeks with no pattern."""
    folder = tmp_path_factory.mktemp("log-noisy") / "study"
    eh.new_study(folder)
    write_clean(folder, "clean-orders-1", noisy_orders(),
                {"order_id": LABEL, "order_date": DATE, "site": CATEGORY,
                 "order_value": NUMBER}, unit_key="order_id", date_column="order_date")
    return forecast_run(folder, "by-site", {
        "date": "order_date", "measures": [{"measure": "order_value", "how": "count"}],
        "group": "site", "horizon": 4})


@pytest.fixture(params=["yearly", "noisy"])
def forecasted(request: pytest.FixtureRequest) -> Forecasted:
    """Each run in turn."""
    return request.getfixturevalue(request.param)


# --- What was read and held out ---------------------------------------------------------------


def test_the_clean_dataset_has_a_row_that_is_the_person_s(forecasted: Forecasted) -> None:
    [row] = rows_of(forecasted, "dataset_used")
    assert (row.dataset, row.by) == (forecasted.clean_folder.name, "person")


def test_each_measure_s_series_have_a_row_with_how_they_were_made(
        forecasted: Forecasted) -> None:
    rows = {row.target: row for row in rows_of(forecasted, "series_built")}
    section = forecasted.section
    assert list(rows) == [measure["measure"] for measure in section["measures"]]
    for measure in section["measures"]:
        row = rows[measure["measure"]]
        table = published(forecasted, steps_forecast.WEEKS_PREFIX, measure["measure"])
        assert (row.by, row.evidence, row.dataset) == ("person", table.id,
                                                       forecasted.clean_folder.name)
        held = row.parameters
        assert held["how"] == measure["how"]
        assert held["date_column"] == section["date"]
        assert held["grouping_column"] == section["group"]
        assert held["horizon"] == section["horizon"]
        assert held["series"] == list(table.data["series"].unique())


def test_the_weeks_held_out_are_logged_by_their_first_and_last(forecasted: Forecasted) -> None:
    rows = rows_of(forecasted, "series_built")
    assert rows
    for row in rows:
        weeks = published(forecasted, steps_forecast.WEEKS_PREFIX, row.target).data
        one = weeks[weeks["series"] == weeks["series"].iloc[0]]
        assert set(row.parameters["parts"]) == {"training", "validation", "confirmation"}
        for part, held in row.parameters["parts"].items():
            here = pd.to_datetime(one.loc[one["part"] == part.capitalize(), "week"])
            assert held == {"weeks": len(here), "first_week": f"{here.min():%Y-%m-%d}",
                            "last_week": f"{here.max():%Y-%m-%d}"}, part


def test_the_levels_read_together_as_other_are_named(noisy: Forecasted,
                                                     yearly: Forecasted) -> None:
    [row] = rows_of(noisy, "series_built")
    *own, other = row.parameters["series"]
    assert other == "Other (2 levels)" and len(own) == forecasting.TOP_LEVELS
    sites = set(noisy_orders()["site"])
    assert set(row.parameters["read_as_other"]) == sites - set(own)
    assert len(row.parameters["read_as_other"]) == 2
    assert all(row.parameters["read_as_other"] == [] for row in rows_of(yearly, "series_built"))


# --- The method kept --------------------------------------------------------------------------


def test_each_series_has_a_row_for_the_method_kept_with_every_method_s_score(
        forecasted: Forecasted) -> None:
    rows = by_series(forecasted, "forecast_method_kept")
    scores = scores_of(forecasted)
    assert set(rows) == set(scores)
    for (measure, level), row in rows.items():
        table = published(forecasted, steps_forecast.METHODS_PREFIX, measure, level)
        assert (row.by, row.evidence) == ("toolbox", table.id)
        assert row.parameters["kept"] == scores[measure, level]["kept"]
        assert row.parameters["scores"] == {
            each["method"]: {"mae": as_logged(each["mae"]), "mase": as_logged(each["mase"])}
            for each in table.data.to_dict("records")}


def test_the_reason_a_method_was_kept_gives_the_rule(forecasted: Forecasted) -> None:
    rows = by_series(forecasted, "forecast_method_kept")
    assert rows
    for key, row in rows.items():
        assert scores_of(forecasted)[key]["choice_line"] in row.reason
        assert 0 <= row.parameters["pattern_p_value"] <= 1
        beaten = row.parameters["scores"][forecasting.SEASONAL_NAIVE]["mae"]
        lower = [name for name, each in row.parameters["scores"].items()
                 if each["mae"] < beaten]
        if row.parameters["pattern_p_value"] >= forecasting.PATTERN_ALPHA or not lower:
            assert row.parameters["kept"] == forecasting.SEASONAL_NAIVE
        else:
            assert row.parameters["kept"] in lower


def test_the_two_runs_keep_a_method_for_each_reason(yearly: Forecasted, noisy: Forecasted
                                                   ) -> None:
    """The rule above is tested on both its sides."""
    kept = {row.parameters["kept"] for run in (yearly, noisy)
            for row in rows_of(run, "forecast_method_kept")}
    assert forecasting.SEASONAL_NAIVE in kept and len(kept) > 1


def test_a_method_not_tried_is_named_with_the_reason(noisy: Forecasted, yearly: Forecasted
                                                    ) -> None:
    rows = by_series(noisy, "forecast_method_kept")
    assert rows
    for key, row in rows.items():
        assert forecasting.STL not in row.parameters["scores"]
        assert row.parameters["left_out"][forecasting.STL] in scores_of(noisy)[key]["warnings"]
        assert row.parameters["fourier_pairs"] == 0
    for row in rows_of(yearly, "forecast_method_kept"):
        assert row.parameters["left_out"] == {}


def test_a_kept_method_s_row_is_enough_to_make_its_forecast_again(yearly: Forecasted) -> None:
    """The published weeks ahead come back from the weekly series and the row alone."""
    made = 0
    for (measure, level), row in by_series(yearly, "forecast_method_kept").items():
        weeks = published(yearly, steps_forecast.WEEKS_PREFIX, measure).data
        history = weeks.loc[weeks["series"] == level, "value"].interpolate(
            limit_direction="both").to_numpy(dtype=float)
        ahead = published(yearly, steps_forecast.FORWARD_PREFIX, measure, level).data
        np.testing.assert_allclose(
            forecast_again(history, len(ahead), row.parameters), ahead["forecast"], rtol=1e-6)
        made += 1
    assert made == len(MEASURES)


def forecast_again(history: np.ndarray, steps: int, held: dict[str, object],
                   training_weeks: int | None = None) -> np.ndarray:
    """The weeks ahead of `history` as the method a row `held` names forecasts them, fitted on
    every week, by statsmodels alone. ARIMA reads each week less Training's mean, over its
    standard deviation; Training is the first `training_weeks`, or all but the two held-out
    parts of `steps` weeks."""
    end = len(history)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if held["kept"] == "STL":
            trend, damped = held["shape"]
            fit = STLForecast(pd.Series(history), ETSModel, period=forecasting.SEASON_WEEKS,
                              model_kwargs={"error": "add", "trend": trend,
                                            "damped_trend": damped}).fit(
                                                fit_kwargs={"disp": False})
            return fit.forecast(steps).to_numpy()
        assert held["kept"] == "ARIMA", "the yearly Study is made to follow the year"
        number = np.arange(end + steps)
        angles = [2 * np.pi * pair * number / forecasting.WEEKS_PER_YEAR
                  for pair in range(1, held["fourier_pairs"] + 1)]
        # A series that doesn't follow the year has no waves.
        known, ahead = None, None
        if angles:
            waves = np.column_stack([wave(angle) for angle in angles
                                     for wave in (np.sin, np.cos)])
            known, ahead = waves[:end], waves[end:]
        orders = tuple(held["shape"])
        training = history[:training_weeks or end - 2 * steps]
        centre, scale = training.mean(), training.std()
        fit = SARIMAX((history - centre) / scale, exog=known, order=orders,
                      trend="n" if orders[1] else "c").fit(disp=False)
        return centre + scale * np.asarray(fit.forecast(steps, exog=ahead))


# --- Its score and its weeks ahead ------------------------------------------------------------


def test_the_kept_method_s_score_on_confirmation_has_a_row(forecasted: Forecasted) -> None:
    rows = by_series(forecasted, "forecast_scored")
    scores = scores_of(forecasted)
    assert set(rows) == set(scores)
    for (measure, level), score in scores.items():
        row = rows[measure, level]
        assert row.evidence == artifact_id_of(steps_forecast.SCORES_PREFIX, measure, level)
        assert row.parameters == {
            "series": level, "method": score["kept"], "weeks": score["held_out_weeks"],
            "mae": score["confirmation_mae"], "mase": score["confirmation_mase"],
            "inside_80": score["inside_80"], "inside_95": score["inside_95"]}


def test_the_forecast_s_row_holds_its_first_week_and_how_its_intervals_were_made(
        forecasted: Forecasted) -> None:
    rows = by_series(forecasted, "forecast_made")
    assert set(rows) == set(scores_of(forecasted))
    for (measure, level), row in rows.items():
        table = published(forecasted, steps_forecast.FORWARD_PREFIX, measure, level)
        assert row.evidence == table.id
        held = row.parameters
        assert held["method"] == scores_of(forecasted)[measure, level]["kept"]
        assert held["horizon"] == len(table.data) == forecasted.section["horizon"]
        first = table.data.iloc[0]
        assert held["first_week_ahead"] == {"week": f"{first['week']:%Y-%m-%d}"} | {
            name: as_logged(first[name]) for name in table.data.columns if name != "week"}
        # The model's own interval gives its standard error, which the multiples are of.
        spread = ((table.data["model_upper_95"] - table.data["forecast"])
                  / stats.norm.ppf(0.975))
        for percent, multiple in held["interval_multiples"].items():
            np.testing.assert_allclose(table.data["forecast"] + multiple * spread,
                                       table.data[f"upper_{percent}"], rtol=1e-6)
        assert set(held["interval_multiples"]) == {"80", "95"}


def test_each_warning_of_a_series_has_a_row(forecasted: Forecasted) -> None:
    warned = 0
    rows = rows_of(forecasted, "warning_given")
    for (measure, level), score in scores_of(forecasted).items():
        own = [row.reason for row in rows if row.target == measure and row.evidence
               == artifact_id_of(steps_forecast.SCORES_PREFIX, measure, level)]
        assert len(own) == len(score["warnings"])
        for text in score["warnings"]:
            assert any(text in reason for reason in own), text
            warned += 1
    assert warned == len(rows) > 0


# --- The whole log ----------------------------------------------------------------------------


def test_the_dictionary_explains_every_parameter(forecasted: Forecasted) -> None:
    assert rows_of(forecasted, "forecast_made")
    rows = run_log_checks.standing_rows_of(forecasted.run_folder)
    assert run_log_checks.unexplained_parameters(rows) == set()


def test_a_step_that_runs_again_replaces_each_series_own_row(noisy: Forecasted) -> None:
    rows = [row for row in run_log_checks.standing_rows_of(noisy.run_folder)
            if row.step == "forecasts"]
    assert rows
    assert run_log_checks.rows_that_replace_another(rows) == []


def test_the_page_tells_each_series_rows_apart(noisy: Forecasted) -> None:
    assert rows_of(noisy, "forecast_made")
    alike = run_log_checks.rows_alike_on_the_page(
        run_log_checks.standing_rows_of(noisy.run_folder), "forecast", noisy.study_folder)
    assert alike.empty, alike


def test_the_log_holds_no_row_of_the_data(forecasted: Forecasted) -> None:
    assert rows_of(forecasted, "forecast_made")
    path: Path = forecasted.run_folder / "packet" / "run-log.csv"
    assert re.search(r"\bo\d{3,}\b", path.read_text(encoding="utf-8")) is None, "a row's id"


def test_the_rows_grow_with_the_series_and_not_with_their_weeks(noisy: Forecasted,
                                                                yearly: Forecasted) -> None:
    """Three rows a series, and one a measure."""
    for run, measures, series in ((noisy, 1, 8), (yearly, 2, 2)):
        assert len(rows_of(run, "series_built")) == measures
        for action in ("forecast_method_kept", "forecast_scored", "forecast_made"):
            assert len(rows_of(run, action)) == series, action


# --- The cost of the rows ---------------------------------------------------------------------


def _logged_at(series: int) -> Callable[[], list[LogRow]]:
    """The job that logs one measure's rows for so many series, from a forecast and the weekly
    table made beforehand."""
    weekly = pd.Series(np.random.default_rng(5).normal(50, 4, 80), name="cost",
                       index=pd.date_range("2024-01-01", periods=80, freq="7D"))
    forecast = forecasting.forecast_of(weekly, measure="cost", horizon=4)
    parts = split.week_split(80, 4)
    names = [f"site {number}" for number in range(series)]
    table = ArtifactData(id="table:weekly", kind="table", title="", caption="", n=80,
                         data=steps_forecast._weeks_table(dict.fromkeys(names, weekly), parts))
    section = {"date": "order_date", "group": "site", "horizon": 4}

    def job() -> list[LogRow]:
        log: list[LogRow] = []
        steps_forecast._log_series(log, "clean-orders-1", section,
                                   {"measure": "cost", "how": "mean"}, table, [], "order_id")
        for name in names:
            steps_forecast._log_forecast(log, "cost", name, forecast)
        return log
    return job


def test_the_rows_double_with_the_series() -> None:
    """A series has its method, its score, its weeks ahead and its warnings."""
    of_one = (len(_logged_at(2)()) - 1) // 2
    assert of_one >= 3
    assert len(_logged_at(4)()) == 1 + 4 * of_one


@pytest.mark.scaling
def test_logging_a_forecast_takes_as_long_again_for_twice_the_series() -> None:
    scaling.check_time_scales(_logged_at, (8, 16), turns=20)
