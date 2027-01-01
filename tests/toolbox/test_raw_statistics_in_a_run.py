"""A run's log holds the raw statistics of every fit at each stage it reached, and Replay works
them out again (0.7 build ticket 31). The arithmetic is `test_raw_statistics.py`'s.

These tests set this interface:

- The Run log's action `statistics_kept`: a row for each fit, or `set`, on each `part` it was
  scored on, for each `population` (a branch's id), `route` and `policy`. Its other parameters
  are `rows`, `units`, `raw` and `weighted` as `raw_statistics.statistics_of` gives them;
  `measures`, each value by name, None where there is none; `reasons`, why, by the same names;
  `interval`, the `seed`, `resamples` and `level` an interval is made again with; and
  `rows_hash`, one text for one list of rows scored.
  - `rows["eligible"]` counts every row of the part in the population, and `excluded` holds
    each reason a row wasn't scored, "not_in_sample" among them where a stage read a sample.
  - A fit's own row has `set` "" and `route` "". A set's rows have `fit` None: one of `route`
    "" for all it served, and one for each branch that served.
- `run_log.statistics_of(rows)`: these rows as a DataFrame, one column for each parameter;
  None for a log from before them.
- `run_log.kept_predictions_of(packet, target)`: a DataFrame of the rows scored, with each
  one's `row` in the Clean dataset, `part`, `unit`, `actual` and `weight`, and a column
  `fit-<number>` for each fit that has a Model card: its prediction, or its chance of yes. Any
  other fit is made again from its register's row, and checked by `rows_hash` and its raw
  statistics.
- A recipe's `raw_statistics` holds its fit's `rows`, `raw` and `weighted` by part, under the
  standard policy: {} from an older log. `replay_functions.raw_statistics_of(rows,
  predictions, parts=...)` works them out again with nothing of the Toolbox, and
  `replay_functions.raw_differences_of(published, again)` gives a sentence for each that
  differs.
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import replay_functions, replay_script, run_log, suite_models
from eda_helper.records import LogRow, StepResult
from eda_helper.replay_recipe import recipe_from_log
from eda_helper.split import PARTS
from eda_helper.steps_explore_model_statistics import (
    _predictions_table_of, _scored_statistics_of,
)

from explore_searches import through_confirmation
from scaling import ROWS, check_peak_flat, check_peak_grows_at_most, check_time_scales
from test_fit_numbers import MOST_BYTES_A_FIT, Numbered, finished_run
from test_moves import move_study
from test_search_record import BRANCH, Searched, searched_by
from test_suite_models import planted_columns


ACTION = "statistics_kept"
COSTS = {"yes": {"no": 5}, "no": {"yes": 1}, "units": "hours"}


@pytest.fixture(scope="module")
def searched(tmp_path_factory: pytest.TempPathFactory) -> Searched:
    """The search of a number Target. No test changes it."""
    return searched_by(move_study(tmp_path_factory.mktemp("searched"),
                                  models=("ols", "shallow_tree"), interactions=1))


@dataclasses.dataclass(frozen=True)
class Confirmed:
    """A yes/no Target with costs of its errors, taken through Confirmation: each step's result
    and the log's rows."""

    results: dict[str, StepResult]
    rows: list[LogRow]

    def statistics(self, **wanted: object) -> pd.DataFrame:
        """The raw statistics with these values in their columns."""
        found = run_log.statistics_of(self.rows)
        for name, value in wanted.items():
            found = found[found[name] == value]
        return found

    def table(self, step: str, name: str) -> pd.DataFrame:
        """The table `name` that `step` published."""
        (artifact,) = [each for each in self.results[step].artifacts if each.id == name]
        return artifact.data


def confirmed_in(folder: Path) -> Confirmed:
    """The run, of a Study made in `folder`."""
    inputs = move_study(folder, target_type="boolean", models=("logit", "shallow_tree"))
    inputs.run_file["suite"]["add"] = []
    costs = {actual: COSTS[actual] for actual in ("yes", "no")}
    inputs.run_file["objective"]["costs"] = {"value": costs, "units": COSTS["units"]}
    results = through_confirmation(inputs)
    return Confirmed(results=results, rows=[
        *results["models"].log_rows, *results["confirmation"].log_rows])


@pytest.fixture(scope="module")
def confirmed(tmp_path_factory: pytest.TempPathFactory) -> Confirmed:
    """The run. No test changes it."""
    return confirmed_in(tmp_path_factory.mktemp("confirmed"))


@pytest.fixture(scope="module")
def finished(tmp_path_factory: pytest.TempPathFactory) -> Numbered:
    """A finished run of a number Target, with its packet. No test changes it."""
    return finished_run(tmp_path_factory.mktemp("finished"), lambda folder: move_study(
        folder, models=("ols", "shallow_tree"), interactions=1))


# --- Every fit, at the stages it reached ------------------------------------------------------


def test_every_scored_fit_has_its_statistics_on_the_parts_it_was_scored_on(searched: Searched
                                                                          ) -> None:
    own = run_log.statistics_of(searched.rows).query("set == ''")
    register = run_log.register_of(searched.rows).set_index("number")
    parts = own.groupby("fit")["part"].agg(set)
    scored = {number for number, scores in register["scores"].items()
              if "validation loss" in scores}
    assert scored and scored <= set(parts.index)
    assert all(parts[number] == {"training", "validation"} for number in scored)
    # A fit nothing was scored for has no row, and no fit of the search read Confirmation.
    unscored = {number for number, scores in register["scores"].items() if not scores}
    assert not unscored & set(parts.index)
    assert "confirmation" not in set(own["part"])
    assert set(own["population"]) == {BRANCH}
    assert set(own["route"]) == {""}


def test_the_eligible_rows_are_the_scored_and_the_excluded_ones(searched: Searched) -> None:
    found = run_log.statistics_of(searched.rows)
    for held in found["rows"]:
        assert held["eligible"] == held["scored"] + sum(held["excluded"].values())
        assert held["scored"] > 0
    # One population's part has one number of eligible rows, whatever was read of it.
    assert found["rows"].map(lambda held: held["eligible"]).groupby(
        found["part"]).nunique().eq(1).all()


def test_a_plain_fit_s_statistics_are_those_of_its_predictions(searched: Searched) -> None:
    found = run_log.statistics_of(searched.rows).query("set == '' and part == 'validation'")
    found = found.set_index("fit")
    rows = searched.branch.rows
    validation = np.flatnonzero(rows.part == PARTS.index("validation"))
    register = run_log.register_of(searched.rows).set_index("number")
    for fit in searched.branch.plain_fits.fits:
        held = found.loc[fit.number]
        error = rows.values[validation] - suite_models.predictions_of(fit, rows, validation)
        assert held["rows"]["scored"] == len(validation)
        assert held["raw"]["error"] == pytest.approx(error.sum(), rel=1e-9, abs=1e-9)
        assert held["raw"]["absolute_error"] == pytest.approx(np.abs(error).sum(), rel=1e-9)
        assert held["raw"]["squared_error"] == pytest.approx((error ** 2).sum(), rel=1e-9)
        assert held["measures"]["median_error"] == pytest.approx(
            register.at[fit.number, "scores"]["validation loss"], rel=1e-9)
        assert held["interval"]["resamples"] > 0


def test_fits_scored_on_the_same_rows_say_so(searched: Searched) -> None:
    found = run_log.statistics_of(searched.rows)
    plain = [fit.number for fit in searched.branch.plain_fits.fits]
    hashes = found[found["fit"].isin(plain)].groupby("part")["rows_hash"].agg(set)
    assert len(hashes["validation"]) == 1
    assert not hashes["validation"] & hashes["training"]


def test_only_the_models_confirmed_have_statistics_on_confirmation(confirmed: Confirmed
                                                                   ) -> None:
    checked = {row.model for row in confirmed.rows if row.action == "model_scored"
               and row.parameters["part"] == "confirmation"}
    numbers = {row.parameters["fit"] for row in confirmed.rows
               if row.action == "model_fitted" and row.model in checked}
    assert numbers
    own = confirmed.statistics(part="confirmation", set="")
    assert set(own["fit"]) == numbers
    tried = {row.parameters["fit"] for row in confirmed.rows if row.action == "model_tried"}
    assert tried - numbers


@pytest.mark.parametrize("part", ["validation", "confirmation"])
def test_the_statistics_give_the_scores_the_run_published(confirmed: Confirmed, part: str
                                                          ) -> None:
    published = {row.model: {score["measure"]: score["value"]
                             for score in row.parameters["scores"]}
                 for row in confirmed.rows
                 if row.action == "model_scored" and row.parameters["part"] == part}
    number_of = {row.model: row.parameters["fit"] for row in confirmed.rows
                 if row.action == "model_fitted"}
    own = confirmed.statistics(part=part, set="").set_index("fit")
    standard = own[own["policy"].map(lambda policy: policy["name"]) == "standard"]
    assert published
    for model, scores in published.items():
        measures = standard.at[number_of[model], "measures"]
        shared = scores.keys() & measures.keys()
        assert shared >= {"auc", "accuracy", "balanced_accuracy", "recall", "log_loss"}, model
        assert {name: measures[name] for name in shared} == pytest.approx(
            {name: scores[name] for name in shared}, rel=1e-9, abs=1e-12), model


# --- Policies, and the set -------------------------------------------------------------------


@pytest.mark.parametrize(("part", "step", "table"), [
    ("validation", "models", "table:cost-decision-value"),
    ("confirmation", "confirmation", "table:confirmation-cost-decision-value")])
def test_a_threshold_from_the_costs_has_counts_of_its_own(confirmed: Confirmed, part: str,
                                                          step: str, table: str) -> None:
    (decided,) = confirmed.table(step, table).to_dict("records")
    own = confirmed.statistics(part=part, set="")
    names = own["policy"].map(lambda policy: policy["name"])
    (priced,) = own[names == "error_costs"].to_dict("records")
    assert priced["policy"]["threshold"] == decided["threshold"]
    assert priced["policy"]["cost_units"] == COSTS["units"]
    assert priced["raw"]["cost"] == pytest.approx(decided["cost"] * priced["rows"]["scored"])
    (_, false_yes), (false_no, _) = priced["raw"]["matrix"]
    assert priced["raw"]["cost_by_error"] == [[0, false_yes], [5 * false_no, 0]]
    # The same chances, under the standard threshold.
    (plain,) = own[(names == "standard") & (own["fit"] == priced["fit"])].to_dict("records")
    assert plain["raw"]["matrix"] != priced["raw"]["matrix"]
    assert plain["measures"]["auc"] == priced["measures"]["auc"]
    assert plain["rows_hash"] == priced["rows_hash"]


@pytest.mark.parametrize("part", ["validation", "confirmation"])
def test_the_set_has_statistics_as_a_whole_and_by_each_route(confirmed: Confirmed, part: str
                                                             ) -> None:
    ((name, held),) = run_log.search_of(confirmed.rows).sets.items()
    whole, route = (confirmed.statistics(part=part, set=name, route=each)
                    for each in ("", BRANCH))
    whole, route = (found[found["policy"].map(lambda policy: policy["name"]) == "standard"]
                    for found in (whole, route))
    assert (len(whole), len(route)) == (1, 1)
    assert whole["fit"].isna().all()
    # One branch served every row, so the three are of the same rows and predictions.
    fit = confirmed.statistics(part=part, set="", fit=held["fallback"])
    assert whole["raw"].iloc[0] == route["raw"].iloc[0] == fit["raw"].iloc[0]


# --- The predictions, held once --------------------------------------------------------------


def test_the_packet_holds_the_kept_fits_predictions_once(finished: Numbered) -> None:
    held = run_log.kept_predictions_of(finished.packet, "value")
    register = finished.register()
    kept = set(register.index[register["kept"]])
    assert {name for name in held.columns if name.startswith("fit-")} == {
        f"fit-{number}" for number in kept}
    assert len(kept) < len(register)
    assert {"row", "part", "unit", "actual", "weight"} <= set(held.columns)
    assert not held["row"].duplicated().any()


def test_the_packet_s_predictions_give_the_statistics_again(finished: Numbered) -> None:
    held = run_log.kept_predictions_of(finished.packet, "value")
    held = held[held["part"] == "validation"]
    found = run_log.statistics_of(finished.rows())
    found = found[(found["set"] == "") & (found["part"] == "validation")].set_index("fit")
    for name in (name for name in held.columns if name.startswith("fit-")):
        error = held["actual"] - held[name]
        kept = found.loc[int(name.removeprefix("fit-"))]
        assert kept["rows"]["scored"] == len(held)
        assert kept["raw"]["squared_error"] == pytest.approx((error ** 2).sum(), rel=1e-9)
        assert kept["measures"]["p90_error"] == pytest.approx(
            np.quantile(error.abs(), 0.9), rel=1e-9)


# --- Replay ----------------------------------------------------------------------------------


def test_a_finished_run_s_recipe_and_script_have_the_raw_statistics(finished: Numbered,
                                                                   tmp_path: Path) -> None:
    rows = finished.rows()
    (model,) = {row.model for row in rows if row.action == "model_picked"}
    recipe = recipe_from_log(rows, model)
    found = run_log.statistics_of(rows)
    own = found[(found["set"] == "") & (found["part"] == "validation")
                & (found["fit"] == finished.cards()[model]["number"])].iloc[0]
    assert recipe["raw_statistics"]["validation"] == {
        name: own[name] for name in ("rows", "raw", "weighted")}
    path = tmp_path / f"{recipe['model']}.json"
    path.write_text(json.dumps(recipe), encoding="utf-8")
    replay_script.write_script(path)
    text = "".join(each.read_text(encoding="utf-8") for each in sorted(tmp_path.glob("*.py")))
    ast.parse(text)
    for name in ("raw_statistics_of", "raw_differences_of"):
        assert text.count(f"{name}(") > 1, f"The script never calls {name}."


def replayed_rows(target_type: str, actual: np.ndarray, weights: np.ndarray | None,
                  classes: list[str]) -> dict[str, object]:
    """Rows as a Replay script holds them, the first ten Training rows."""
    return {"target": actual, "target_type": target_type, "classes": classes,
            "part": np.where(np.arange(len(actual)) < 10, 0, 1), "weight": weights,
            "units": np.arange(len(actual))}


@pytest.mark.parametrize("is_weighted", [False, True])
def test_replay_counts_a_yes_no_target_s_rows_again(is_weighted: bool) -> None:
    rng = np.random.default_rng(9)
    actual, chance = rng.integers(0, 2, 60).astype(float), np.round(rng.random(60), 1)
    chance[[12, 13]] = 0.5
    weights = rng.integers(1, 4, 60).astype(float) if is_weighted else None
    found = replay_functions.raw_statistics_of(
        replayed_rows("boolean", actual, weights, ["no", "yes"]), chance, parts=["validation"])
    later, decided = actual[10:], chance[10:] >= 0.5
    matrix = [[int(((later == is_yes) & (decided == is_called)).sum()) for is_called in (0, 1)]
              for is_yes in (0, 1)]
    assert set(found) == {"validation"}
    held = found["validation"]
    assert held["rows"]["scored"] == 50
    assert held["raw"]["matrix"] == matrix
    assert held["raw"]["squared_error"] == pytest.approx(((later - chance[10:]) ** 2).sum())
    if weights is None:
        assert held["weighted"] is None
    else:
        assert np.sum(held["weighted"]["matrix"]) == pytest.approx(weights[10:].sum())


def test_replay_adds_up_a_number_target_s_errors_again() -> None:
    rng = np.random.default_rng(10)
    actual = rng.normal(100, 5, 60)
    predicted = actual + rng.normal(size=60)
    rows = replayed_rows("numeric", actual, None, [])
    found = replay_functions.raw_statistics_of(rows, predicted, parts=["validation"])
    held = found["validation"]
    error = (actual - predicted)[10:]
    assert held["raw"] == pytest.approx({
        "error": error.sum(), "absolute_error": np.abs(error).sum(),
        "squared_error": (error ** 2).sum(), "mean_actual": actual[10:].mean(),
        "variation": ((actual[10:] - actual[10:].mean()) ** 2).sum()}, rel=1e-9)


def test_a_count_that_differs_is_named_with_its_part() -> None:
    published = {"validation": {
        "rows": {"eligible": 9, "scored": 9, "predicted": 9,
                 "excluded": {"no_target": 0, "no_prediction": 0}},
        "raw": {"matrix": [[4, 1], [2, 2]], "log_loss": 3.0, "squared_error": 1.5},
        "weighted": None}}
    again = copy.deepcopy(published)
    # The last digit of a sum is rounding.
    again["validation"]["raw"]["log_loss"] += 1e-14
    assert replay_functions.raw_differences_of(published, again) == []
    again["validation"]["raw"]["matrix"] = [[3, 2], [2, 2]]
    (sentence,) = replay_functions.raw_differences_of(published, again)
    assert "Validation" in sentence and "matrix" in sentence
    assert sentence.endswith(".")


# --- Older logs, and size ---------------------------------------------------------------------


def test_a_log_from_before_the_statistics_gives_none_and_still_makes_its_recipe(
        finished: Numbered) -> None:
    rows = finished.rows()
    assert any(row.action == ACTION for row in rows)
    older = [row for row in rows if row.action != ACTION]
    assert run_log.statistics_of(older) is None
    (model,) = {row.model for row in rows if row.action == "model_picked"}
    recipe = recipe_from_log(older, model)
    assert recipe["raw_statistics"] == {}
    assert recipe["published"]


def test_the_statistics_add_little_for_each_fit_and_hold_no_row_of_data(searched: Searched
                                                                       ) -> None:
    added = [row for row in searched.rows if row.action == ACTION]
    assert added
    size = sum(len(json.dumps(dataclasses.asdict(row))) for row in added)
    # A fit has two parts, Training and Validation.
    assert size / len(run_log.register_of(searched.rows)) <= 2 * MOST_BYTES_A_FIT
    scored = int((searched.branch.rows.part == PARTS.index("validation")).sum())

    def longest(value: object) -> int:
        """The length of the longest list or dict in `value`."""
        if isinstance(value, dict):
            return max([len(value), *map(longest, value.values())])
        if isinstance(value, list):
            return max([len(value), *map(longest, value)])
        return 0

    assert max(longest(row.parameters) for row in added) < scored // 4


# --- Weights, and where the coverage is -------------------------------------------------------


def made_scores(target_type: str, rows: int, fits: int
                ) -> tuple[suite_models.ModelRows, suite_models.ModelScores, dict[str, int]]:
    """Weighted rows in Units, `fits` models' made-up predictions of the Validation ones, and
    each model's number."""
    rng = np.random.default_rng(31)
    columns = planted_columns(target_type, rows) | {
        "weight": pd.Series(rng.uniform(1, 3, rows), name="weight")}
    made = suite_models.model_rows_of(columns, "target", target_type, {"full": ["x1"]},
                                      unit_key="unit", seed=1, level=0.95, weights="weight")
    positions = np.flatnonzero(made.part == PARTS.index("validation"))
    nothing = pd.DataFrame()
    scores = suite_models.ModelScores(
        part="validation", table=nothing, positions=positions, calibration={}, confusion={},
        error_percentiles=nothing, error_bins=nothing,
        predictions={f"model {number}": rng.random(len(positions))
                     for number in range(1, fits + 1)})
    return made, scores, {f"model {number}": number for number in range(1, fits + 1)}


def test_the_log_and_replay_have_the_summed_weight_a_weighted_mean_is_over() -> None:
    rows, scores, numbers = made_scores("numeric", 500, 1)
    ((_, held),) = _scored_statistics_of(rows, scores, numbers, None)
    weights = rows.weights[scores.positions]
    assert held["rows"]["scored_weight"] == pytest.approx(weights.sum())
    assert held["measures"]["mean_absolute_error"] == pytest.approx(
        held["weighted"]["absolute_error"] / held["rows"]["scored_weight"])
    predictions = np.full(len(rows.values), np.nan)
    predictions[scores.positions] = scores.predictions["model 1"]
    again = replay_functions.raw_statistics_of(
        {"target": rows.values, "target_type": "numeric", "classes": [], "part": rows.part,
         "weight": rows.weights, "units": rows.units}, predictions, parts=["validation"])
    published = {"validation": {name: held[name] for name in ("rows", "raw", "weighted")}}
    assert replay_functions.raw_differences_of(published, again) == []
    again["validation"]["rows"]["scored_weight"] += 1
    (sentence,) = replay_functions.raw_differences_of(published, again)
    assert "scored_weight" in sentence


def test_the_log_says_where_the_interval_coverage_is(finished: Numbered) -> None:
    reasons = run_log.statistics_of(finished.rows()).set_index("part")["reasons"]
    assert "Confirmation alone" in reasons["validation"].iloc[0]["interval_coverage"]


# --- As the rows and the fits grow ------------------------------------------------------------


def statistics_job(target_type: str, rows: int, fits: int) -> Callable[[], object]:
    """A job that works out each fit's statistics and lets go of them, as a writer does."""
    made, scores, numbers = made_scores(target_type, rows, fits)

    def job() -> None:
        for _ in _scored_statistics_of(made, scores, numbers, None):
            pass

    return job


@pytest.mark.scaling
@pytest.mark.parametrize("target_type", ["numeric", "boolean"])
def test_the_statistics_scale_with_the_rows(target_type: str) -> None:
    # Each sorts its rows, by miss or by chance.
    check_time_scales(lambda rows: statistics_job(target_type, rows, 1), ROWS, turns=3)


@pytest.mark.scaling
@pytest.mark.parametrize("target_type", ["numeric", "boolean"])
def test_the_statistics_scale_with_the_fits_and_hold_one_at_a_time(target_type: str) -> None:
    def job_at(fits: int) -> Callable[[], object]:
        return statistics_job(target_type, 100_000, fits)

    check_time_scales(job_at, (4, 8))
    check_peak_flat(job_at, (4, 8))


@pytest.mark.scaling
def test_the_table_of_predictions_grows_by_a_few_copies_of_each_model_s_column() -> None:
    rows = 100_000

    def job_at(fits: int) -> Callable[[], object]:
        made, scores, numbers = made_scores("numeric", rows, fits)
        return lambda: _predictions_table_of(made, scores, numbers)

    # A fifth of the rows are Validation's, each a number of 8 bytes, and pandas copies it once.
    check_peak_grows_at_most(job_at, (4, 8), 3 * 8 * rows // 5)
