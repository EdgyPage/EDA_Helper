"""Explore chooses how a number column is read (0.7 build ticket 06): as it is, with a flag
beside it that says where it is zero, or through a power.

These tests set this interface:

- **The move `zero_flags`** (`steps_explore_search.MOVES`) offers "off", the plain fit's, and
  "on". "on" gives a model `<column>_is_zero` beside each number column with enough zeros on
  Training, never in its place, and is kept only where Validation shows it better. It offers
  nothing where no column has enough zeros, for a column of only 0 and 1, or where the dataset
  holds the same flag already.
- **`suite.pin` names it** by `zero_flags`, with "off" or "on".
- **A column prepare transformed already**, both forms offered, isn't straightened again.
- **A power that can't be fitted** is an `option_refused` row at the stage `preparation`, whose
  reason names the column. It has no `fit`, and every other column keeps its power.
- **Every Training row** is read to fit a power, and by each fit that scores either move. The
  stage that chooses a Predictor list still reads its sample. Each stage's `option_offered`
  rows say how many Training rows its fits read.
- **A script makes each flag again** from the column as it was read, before any power, for the
  run's rows and for new ones. A new row with no value for a column that Training always had
  gets no prediction, and `check_this_row` names the column.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import (run_log, search, steps_explore, steps_explore_model_replay,
                        steps_explore_models, steps_explore_search, suite_models,
                        suite_transforms)
from eda_helper.moves import PREDICTORS_STAGE, PREPARATION_STAGE
from eda_helper.records import LogRow, StepInputs, StepResult
from eda_helper.run_log.log import standing_rows

from explore_searches import SMALL_BUDGET
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_explore_run, new_run, opened_run)
from replayed_visits import decided
from test_moves import search_of
from test_predict_script import (UNUSUAL, assert_it_predicts, numbers_of, predicted_alone,
                                 published_predictions_of, raw_rows_of, weights_of)
from test_replay_models import (Explored, assert_each_replays, predicting_scripts_of,
                                ran_without_the_toolbox)
from test_replay_script import RAW_FILE, Replayed
from test_steps_explore import _rote_feature_inputs, _rote_feature_rows
from test_suite_transforms import fails_to_bracket

ZERO_FLAGS = "zero_flags"
TRAINING_ROWS = 240
# How much higher the Target is where `orders` is zero than a line through the rest says.
JUMP = 8.0


def zeros_study(folder: Path, *, share: float = 0.3, jump: float = JUMP,
                models: tuple[str, ...] = ("ols",), **columns: np.ndarray) -> StepInputs:
    """A Study whose Target is a line in `staff` and in `orders`, a number that is zero on
    `share` of the rows, and `jump` higher on those. `columns` are more Predictors, or take the
    place of `orders`; it is a line in the log of a `price` or a `weight` among them too. The
    search runs one cycle."""
    table = _rote_feature_rows(TRAINING_ROWS, 0)
    rng = np.random.default_rng(6)
    rows = len(table)
    staff = rng.normal(size=rows)
    orders = np.where(rng.random(rows) < share, 0.0, rng.uniform(1, 5, rows))
    table = table.assign(**{"staff": staff, "orders": orders} | columns)
    value = 2 * staff + table["orders"] + jump * (table["orders"] == 0)
    for name in {"price", "weight"} & set(columns):
        value = value + 2 * np.log(columns[name])
    table["value"] = value + rng.normal(scale=0.5, size=rows)
    inputs = _rote_feature_inputs(folder, table, ["staff", "orders", *(
        name for name in columns if name != "orders")], split_date=None)
    inputs.run_file["suite"].update(only=list(models), search="default", budget=SMALL_BUDGET,
                                    rounds="gate", interactions=0)
    return inputs


def skewed(seed: int, middle: float = 0.0) -> np.ndarray:
    """A number above zero with a long right tail, one for each row of `zeros_study`."""
    return np.exp(np.random.default_rng(seed).normal(middle, 1.2, 3 * TRAINING_ROWS))


def models_step_of(inputs: StepInputs) -> StepResult:
    """The models step on `inputs`."""
    with fewer_resamples():
        return steps_explore_models.models(inputs)


def offered_at(rows: list[LogRow], stage: str) -> list[LogRow]:
    """The log's rows of each option a `stage` of the search offered."""
    return [row for row in rows
            if row.action == "option_offered" and row.parameters["stage"] == stage]


def searched_fits(fits: suite_models.ModelFits) -> list[suite_models.FittedModel]:
    """The fits the search added beside the plain ones."""
    return [fit for fit in fits.fits if "searched" in fit.name]


# --- A flag beside the number ----------------------------------------------------------------


def test_a_flag_at_zero_that_helps_is_read_beside_its_number(tmp_path: Path) -> None:
    found = search_of(zeros_study(tmp_path))
    entries = [entry for entry in found.tried.entries if entry.step == ZERO_FLAGS]
    assert [entry.option for entry in entries if entry.kind == "offer"] == ["off", "on"]
    assert {entry.option for entry in entries
            if entry.kind == "choice" and entry.model == "ols"} == {"on"}
    (fit,) = searched_fits(found.fits)
    assert {"orders", "orders_is_zero"} <= set(fit.predictors)
    assert "staff_is_zero" not in found.rows.predictors
    # The plain fit reads what it read before.
    assert [plain.name for plain in found.plain_fits.fits
            if "orders_is_zero" in plain.predictors] == []


def test_a_flag_says_where_the_column_is_zero_and_nothing_else(tmp_path: Path) -> None:
    near = np.tile([0.0, 1e-12, -1e-12, 2.0], 3 * TRAINING_ROWS // 4)
    found = search_of(zeros_study(tmp_path, orders=near))
    np.testing.assert_array_equal(found.rows.predictors["orders_is_zero"],
                                  found.rows.predictors["orders"] == 0)


def test_a_flag_that_adds_nothing_is_offered_and_not_kept(tmp_path: Path) -> None:
    found = search_of(zeros_study(tmp_path, jump=0.0))
    chosen = [entry for entry in found.tried.entries
              if entry.step == ZERO_FLAGS and entry.kind == "choice"]
    assert chosen
    assert {entry.option for entry in chosen} == {"off"}
    assert all(entry.reason for entry in chosen)


def one_zero() -> np.ndarray:
    """A number that is zero on one Training row."""
    values = np.random.default_rng(8).uniform(1, 5, 3 * TRAINING_ROWS)
    values[3] = 0.0
    return values


@pytest.mark.parametrize("orders", [
    pytest.param(one_zero() + 1, id="no zero"),
    pytest.param(one_zero(), id="one zero"),
    pytest.param(np.arange(3 * TRAINING_ROWS) % 3 // 2 * 1.0, id="only 0 and 1")])
def test_no_flag_is_offered_where_it_could_tell_a_model_nothing_new(
        tmp_path: Path, orders: np.ndarray) -> None:
    result = models_step_of(zeros_study(tmp_path, orders=orders))
    assert ZERO_FLAGS in {move.name for move in steps_explore_search.MOVES}
    assert offered_at(result.log_rows, PREDICTORS_STAGE)
    assert offered_at(result.log_rows, ZERO_FLAGS) == []


def test_a_flag_the_dataset_holds_already_is_not_made_twice(tmp_path: Path) -> None:
    orders = np.where(np.arange(3 * TRAINING_ROWS) % 4 == 0, 0.0, 3.0 + skewed(1) % 1)
    sacks = np.where(np.arange(3 * TRAINING_ROWS) % 5 == 0, 0.0, 3.0 + skewed(2) % 1)
    found = search_of(zeros_study(tmp_path, orders=orders, sacks=sacks,
                                  had_no_orders=(orders == 0).astype(float)))
    assert "sacks_is_zero" in found.rows.predictors
    assert "orders_is_zero" not in found.rows.predictors


@pytest.mark.parametrize("option", ["off", "on"])
def test_a_pin_says_whether_a_model_reads_the_flags(tmp_path: Path, option: str) -> None:
    inputs = zeros_study(tmp_path)
    inputs.run_file["suite"]["pin"] = {"ols": {ZERO_FLAGS: option}}
    (fit,) = searched_fits(search_of(inputs).fits)
    assert ("orders_is_zero" in fit.predictors) == (option == "on")


def test_a_later_step_makes_each_flag_again(tmp_path: Path) -> None:
    inputs = zeros_study(tmp_path)
    result = models_step_of(inputs)
    later = dataclasses.replace(inputs, earlier=inputs.earlier | {"models": result})
    rows, fits = steps_explore_model_replay._rows_and_fits_again_of(
        later, steps_explore._profile_of(later.earlier, "value"))
    (fit,) = searched_fits(fits)
    assert "orders_is_zero" in fit.predictors
    np.testing.assert_array_equal(rows.predictors["orders_is_zero"],
                                  rows.predictors["orders"] == 0)


# --- A power ---------------------------------------------------------------------------------


def test_a_column_beside_its_own_transform_is_not_straightened_again(tmp_path: Path) -> None:
    price, weight = skewed(1), skewed(2)
    inputs = zeros_study(tmp_path, price=price, price_log=np.log(price), weight=weight)
    # What the read step says of a column prepare transformed (`_transforms_of`).
    steps_explore._profile_of(inputs.earlier, "value")["transforms"].update(
        price="price_log", price_log="price")
    inputs.run_file["suite"]["pin"] = {"ols": {PREPARATION_STAGE: "straightened"}}
    (fit,) = searched_fits(search_of(inputs).fits)
    assert {"price", "price_log"} <= set(fit.predictors)
    assert set(fit.straightened) == {"weight"}


def test_a_power_that_can_t_be_fitted_is_left_out_and_logged(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fitted = suite_transforms.stats.boxcox_normmax

    def fitted_where_small(values: np.ndarray, **options: object) -> float:
        return fails_to_bracket() if np.median(values) > 100 else fitted(values, **options)

    monkeypatch.setattr(suite_transforms.stats, "boxcox_normmax", fitted_where_small)
    inputs = zeros_study(tmp_path, price=skewed(1, middle=8), weight=skewed(2))
    inputs.run_file["suite"]["interactions"] = 1
    result = models_step_of(inputs)
    refused = [row for row in result.log_rows if row.action == "option_refused"
               and row.parameters["stage"] == PREPARATION_STAGE]
    assert ["price" in row.reason and "weight" not in row.reason for row in refused] == [True]
    assert "fit" not in refused[0].parameters
    # So was the pair the search tested, and its row says so too.
    (tested,) = [row for row in result.log_rows if row.action == "interactions_read"]
    assert set(tested.parameters["not_straightened"]) == {"price"}
    # The other column's power is still offered, and tried.
    assert {row.parameters["option"] for row in offered_at(result.log_rows, PREPARATION_STAGE)
            } == {"as_is", "straightened"}
    assert [row for row in result.log_rows if row.action == "option_scored"
            and row.parameters["option"] == "straightened"]


def test_where_no_power_can_be_fitted_the_log_still_says_so(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(suite_transforms.stats, "boxcox_normmax", fails_to_bracket)
    result = models_step_of(zeros_study(tmp_path, price=skewed(1)))
    assert offered_at(result.log_rows, PREPARATION_STAGE) == []
    (row,) = [row for row in result.log_rows if row.action == "option_refused"
              and row.parameters["stage"] == PREPARATION_STAGE]
    assert "price" in row.reason


def test_a_power_is_fitted_on_every_training_row(tmp_path: Path,
                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    learned = []
    for name in ("as it is", "a small sample"):
        inputs = zeros_study(tmp_path / name, price=skewed(1))
        inputs.run_file["suite"]["pin"] = {"ols": {PREPARATION_STAGE: "straightened"}}
        (fit,) = searched_fits(search_of(inputs).fits)
        learned.append(fit.straightened["price"])
        # What prepare's table of shapes reads at most.
        monkeypatch.setattr(suite_transforms, "TRANSFORM_SAMPLE_ROWS", 60)
    assert learned[0] == learned[1]


def test_flags_and_powers_are_scored_on_every_training_row_and_the_log_says_so(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sample = 120
    monkeypatch.setattr(search, "STAGE_TRAINING_ROWS", sample)
    rows = models_step_of(zeros_study(tmp_path, price=skewed(1), noise=skewed(3) % 1)).log_rows
    rows_read = {row.parameters["fit"]: row.parameters["rows_read"] for row in rows
                 if row.action == "model_tried"}
    for stage, count in ((ZERO_FLAGS, TRAINING_ROWS), (PREPARATION_STAGE, TRAINING_ROWS),
                         (PREDICTORS_STAGE, sample)):
        read = {rows_read[row.parameters["fit"]] for row in rows
                if row.action == "option_scored" and row.parameters["stage"] == stage}
        assert read == {count}, stage
        offered = offered_at(rows, stage)
        assert offered, stage
        assert all(f"{count} Training rows" in row.reason for row in offered), stage


# --- Replay, and new rows --------------------------------------------------------------------


RUN_ROWS = 900
TARGET = "cost"
FLAGGED = {"ols": {PREPARATION_STAGE: "straightened", ZERO_FLAGS: "on", "interactions": 0},
           "shallow_tree": {ZERO_FLAGS: "on", "interactions": 0}}


def orders_with_zeros() -> pd.DataFrame:
    """Synthetic orders as Raw data: `amount`, which prepare takes the log of by hand, `dose`,
    skewed and zero on a quarter of the rows, and a cost that is higher on those."""
    rng = np.random.default_rng(606)
    size, share, noise = rng.normal(size=(3, RUN_ROWS))
    dose = np.where(rng.random(RUN_ROWS) < 0.25, 0.0, np.exp(share))
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, RUN_ROWS), "D")
    cost = 50 + 3 * size + 2 * np.log1p(dose) + JUMP * (dose == 0) + noise
    return pd.DataFrame({
        "order_id": [f"A{number:05d}" for number in range(RUN_ROWS)],
        "order_date": days.strftime("%Y-%m-%d"),
        "amount": np.char.mod("%.4f", np.exp(3 + size)), "dose": np.char.mod("%.4f", dose),
        TARGET: np.char.mod("%.3f", cost)}, dtype=object)


def flag_and_straighten(content: dict[str, object]) -> None:
    """Pin each model to the flags, and OLS to the straightened columns too, with no other
    feature of the same numbers."""
    narrowed_run_file(content, list(FLAGGED))
    content["suite"] |= {"search": "default", "rounds": "off", "budget": SMALL_BUDGET,
                         "interactions": 0, "pin": FLAGGED}
    content["decisions"] |= {
        f"feature:{TARGET}:{kind}:{name}": decided("reject")
        for name in ("amount", "amount_log", "dose")
        for kind in ("clipping", "quantile_bins", "splines")}


@pytest.fixture(scope="module")
def flagged(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The orders prepared, with one transform added by hand, then explored with the flags. No
    test changes it."""
    folder = tmp_path_factory.mktemp("flagged") / "study"
    eh.new_study(folder)
    orders_with_zeros().to_csv(folder / "raw" / RAW_FILE, index=False)
    prepared = new_run(folder, "prepare", "first-look")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = [RAW_FILE]
        content["split"]["date_column"] = "order_date"
        content["decisions"] |= {
            "transform:amount": decided("change") | {"new_value": 0.0},
            "transform:dose": decided("reject")}

    edit_run_file(prepared._folder, name_the_data)
    go_to_the_end(prepared, decide_warned)
    run = new_explore_run(folder, {TARGET: ["amount", "amount_log", "dose"]}, slug="models")
    edit_run_file(run._folder, flag_and_straighten)
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    return Explored(study_folder=folder, run_folder=run._folder)


@pytest.fixture(scope="module")
def replayed(flagged: Explored, tmp_path_factory: pytest.TempPathFactory
             ) -> dict[str, Replayed]:
    """What each Replay script of the run left, by its model."""
    return ran_without_the_toolbox(flagged.scripts.values(), tmp_path_factory.mktemp("away"))


def flagged_model_of(flagged: Explored, row: str) -> str:
    """The searched model of the kind `row`, which reads the flag beside the raw number."""
    (model,) = [model for model, card in flagged.cards().items()
                if card["model"] == row and card.get("choices", {}).get(ZERO_FLAGS) == "on"]
    read = {each["name"] for each in flagged.cards()[model]["predictors"]}
    assert {"amount", "amount_log", "dose", "dose_is_zero"} <= read
    return model


@pytest.mark.parametrize("row", list(FLAGGED))
def test_a_model_of_flagged_straightened_and_prepared_columns_replays(
        flagged: Explored, replayed: dict[str, Replayed], row: str) -> None:
    model = flagged_model_of(flagged, row)
    assert_each_replays([model], replayed)
    # The models step ran again after its Decisions, so its rows are there twice.
    (logged,) = [found for found in standing_rows(run_log.read_log(flagged.packet))
                 if found.action == "model_fitted" and found.model == model]
    straightened = set(logged.parameters.get("straightened") or {})
    # `amount` has its log beside it already, and a flag has no power.
    assert straightened == ({"dose"} if row == "ols" else set())


@pytest.mark.parametrize("row", list(FLAGGED))
def test_new_rows_are_flagged_as_the_run_s_were_and_a_missing_number_is_said(
        flagged: Explored, tmp_path: Path, row: str) -> None:
    model = flagged_model_of(flagged, row)
    card = flagged.cards()[model]
    script, weights = predicting_scripts_of(flagged)[model], weights_of(flagged.run_folder,
                                                                         card)
    raw = orders_with_zeros().drop(columns=TARGET)
    table = predicted_alone(script, weights, raw, tmp_path / "all")
    expected = published_predictions_of(flagged.run_folder, card)
    assert_it_predicts(table.iloc[raw_rows_of(flagged.run_folder, card, expected.index)],
                       expected, model)
    new = raw.iloc[[3] * 3].reset_index(drop=True).assign(dose=["0", "0.0001", ""])
    table = predicted_alone(script, weights, new, tmp_path / "new")
    at_zero, just_above, missing = numbers_of(table, ["prediction"]).ravel()
    if row == "ols":
        # A tree may cut the number itself just above 0.
        assert at_zero - just_above > JUMP / 2
    assert np.isnan(missing)
    assert "dose" in table[UNUSUAL].iloc[2]
