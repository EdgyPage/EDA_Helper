"""Explore's flags beside a number (0.7 build ticket 08): above its median, and flags that
matter only together. The flag at zero is `test_explore_transforms.py`'s.

These tests set this interface:

- **`features.number_flag_of(values, above=None)`** is the one place that says what a flag is:
  1 where a number is over `above`, or where it is zero with no `above`, 0 elsewhere, a value
  equal to `above` among those, and missing where the number is.
- **The move `median_flags`** offers "off", the plain fit's, and "on": `<column>_above_median`
  beside each number column, never in its place, cut at the median of the Training rows. It
  makes no flag that parts the Training rows as another column does. What it made is
  `record["search"]["median_flags"]`, each with its exact `threshold` in `parameters`.
- **`features.flags_together_of(missed, numbers, yes_no, units=None)`** reads what a model
  leaves of each Training row, `missed`, for two or three flags that count only together. It
  gives None, or their `columns`, the `cuts` of the numbers among them, how many sets it
  weighed (`looks`) and the bound on the `chance` that nothing is there. `yes_no` columns are 1,
  0 or missing, and `units` each row's Unit code.
- **`features.flag_cells_of(columns, values, cuts)`** is each row's cell of such a set: rows
  alike in every flag share one, and a missing value is a flag's third state.
- **The move `flags_together`** offers "off" and "on", the set as one more category. What it
  made is `record["search"]["flags_together"]`, with the `cuts` in `parameters`.
- **`suite.pin` names both moves,** and the log, the Report, the Replay script and the script
  that predicts new rows all say that a value equal to the cut "counts as not above" it.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import (features, run_log, steps_explore, steps_explore_model_replay,
                        steps_explore_search)
from eda_helper.guide import entries_of
from eda_helper.records import LogRow, StepInputs
from eda_helper.run_log.log import standing_rows

import scaling
from explore_searches import SMALL_BUDGET
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_explore_run, new_run, opened_run)
from replayed_visits import decided
from test_explore_transforms import models_step_of, offered_at, searched_fits
from test_moves import search_of
from test_predict_script import numbers_of, predicted_alone, weights_of
from test_replay_models import (Explored, assert_each_replays, predicting_scripts_of,
                                ran_without_the_toolbox)
from test_replay_script import RAW_FILE
from test_steps_explore import _rote_feature_inputs, _rote_feature_rows

MEDIAN_FLAGS = "median_flags"
FLAGS_TOGETHER = "flags_together"
EQUAL_SIDE = "counts as not above"
TRAINING_ROWS = 240
ROWS = 3 * TRAINING_ROWS
# How much higher the Target is on the rows a flag, or a set of them, says.
JUMP = 8.0


# --- What a flag is --------------------------------------------------------------------------


@pytest.mark.parametrize("cut", [0.0, 0.1 + 0.2, -1234.5678901234567],
                         ids=["at zero", "a number no display shows whole", "below zero"])
def test_a_value_equal_to_the_cut_is_not_above_it_and_a_missing_one_is_neither(
        cut: float) -> None:
    values = np.array([np.nextafter(cut, -np.inf), cut, np.nextafter(cut, np.inf), np.nan])
    np.testing.assert_array_equal(features.number_flag_of(values, above=cut),
                                  [0.0, 0.0, 1.0, np.nan])


def test_a_flag_at_zero_marks_zero_alone_and_leaves_a_missing_value_missing() -> None:
    values = np.array([-1e-300, 0.0, -0.0, 1e-300, np.nan])
    np.testing.assert_array_equal(features.number_flag_of(values), [0.0, 1.0, 1.0, 0.0, np.nan])


# --- The flag at the median ------------------------------------------------------------------


def flags_study(folder: Path, value: np.ndarray, columns: dict[str, np.ndarray],
                yes_no: tuple[str, ...] = ()) -> StepInputs:
    """A Study of 240 rows a part whose Target is `value`, `staff` twice over and a little
    noise. `columns` are its Predictors beside `staff`, those in `yes_no` yes/no columns. The
    search runs one cycle, for OLS."""
    rng = np.random.default_rng(8)
    staff = rng.normal(size=ROWS)
    table = _rote_feature_rows(TRAINING_ROWS, 0).assign(
        staff=staff, value=value + 2 * staff + rng.normal(scale=0.5, size=ROWS), **columns)
    inputs = _rote_feature_inputs(folder, table, ["staff", *columns], split_date=None,
                                  kinds=dict.fromkeys(yes_no, "boolean"))
    inputs.run_file["suite"].update(only=["ols"], search="default", budget=SMALL_BUDGET,
                                    rounds="gate", interactions=0)
    return inputs


def tied_orders() -> np.ndarray:
    """A number in tenths, so several Training rows equal its Training median, and higher after
    Training, so the median of all rows is another number."""
    orders = np.round(np.random.default_rng(80).uniform(1, 5, ROWS), 1)
    orders[TRAINING_ROWS:] = np.round(orders[TRAINING_ROWS:] + 0.7, 1)
    return orders


def median_study(folder: Path, *, jump: float = JUMP, orders: np.ndarray | None = None
                 ) -> StepInputs:
    """`flags_study` with one more Predictor, `orders`, and a Target `jump` higher above its
    Training median."""
    orders = tied_orders() if orders is None else orders
    is_above = orders > np.nanmedian(orders[:TRAINING_ROWS])
    return flags_study(folder, np.nan_to_num(orders) + jump * is_above, {"orders": orders})


def choices_at(found: steps_explore_search.SearchedBranch, stage: str) -> dict[str, str]:
    """The option each model took at a `stage` of the search."""
    return {entry.model: entry.option for entry in found.tried.entries
            if entry.step == stage and entry.kind == "choice"}


def made_at(found: steps_explore_search.SearchedBranch, stage: str) -> list[dict[str, object]]:
    """What the move `stage` made, as the later steps read it."""
    return found.record["search"].get(stage, [])


def test_a_flag_at_the_median_that_helps_is_read_beside_its_number(tmp_path: Path) -> None:
    found = search_of(median_study(tmp_path))
    assert choices_at(found, MEDIAN_FLAGS)["ols"] == "on"
    (fit,) = searched_fits(found.fits)
    assert {"orders", "orders_above_median"} <= set(fit.predictors)
    assert [plain.name for plain in found.plain_fits.fits
            if "orders_above_median" in plain.predictors] == []


def test_every_row_is_flagged_by_the_training_median(tmp_path: Path) -> None:
    orders = tied_orders()
    median = float(np.median(orders[:TRAINING_ROWS]))
    assert (orders[:TRAINING_ROWS] == median).any(), "The study's own check."
    assert median != np.median(orders), "The study's own check."
    found = search_of(median_study(tmp_path))
    read = found.rows.predictors
    np.testing.assert_array_equal(read["orders_above_median"], read["orders"] > median)
    (made,) = [item for item in made_at(found, MEDIAN_FLAGS)
               if list(item["sources"]) == ["orders"]]
    assert made["parameters"]["threshold"] == median


def test_a_flag_at_the_median_that_adds_nothing_is_not_kept(tmp_path: Path) -> None:
    found = search_of(median_study(tmp_path, jump=0.0))
    chosen = choices_at(found, MEDIAN_FLAGS)
    assert chosen
    assert set(chosen.values()) == {"off"}
    reasons = [entry.reason for entry in found.tried.entries
               if entry.step == MEDIAN_FLAGS and entry.kind == "choice"]
    assert all("median" in reason for reason in reasons), reasons


def test_a_filled_value_is_not_above_the_median_and_its_own_mark_tells_it_apart(
        tmp_path: Path) -> None:
    orders = tied_orders()
    is_missing = np.arange(ROWS) % 6 == 0
    orders[is_missing] = np.nan
    inputs = median_study(tmp_path, orders=orders)
    inputs.run_file["suite"]["pin"] = {"ols": {MEDIAN_FLAGS: "on"}}
    found = search_of(inputs)
    (fit,) = searched_fits(found.fits)
    assert {"orders", "orders_was_missing", "orders_above_median"} <= set(fit.predictors)
    read = found.rows.predictors
    np.testing.assert_array_equal(read["orders_above_median"],
                                  orders > np.nanmedian(orders[:TRAINING_ROWS]))
    np.testing.assert_array_equal(read["orders_was_missing"], is_missing)


def test_a_median_flag_another_column_holds_already_is_not_made(tmp_path: Path) -> None:
    # Zero is the median, so the flag above it is the flag at zero turned round.
    orders = np.where(np.arange(ROWS) % 5 < 3, 0.0, tied_orders())
    found = search_of(median_study(tmp_path, orders=orders))
    made = [item["names"] for item in made_at(found, MEDIAN_FLAGS)]
    assert [list(names) for names in made] == [["staff_above_median"]]
    assert "orders_is_zero" in found.rows.predictors


@pytest.mark.parametrize("option", ["off", "on"])
def test_a_pin_says_whether_a_model_reads_the_median_flags(tmp_path: Path, option: str) -> None:
    inputs = median_study(tmp_path)
    inputs.run_file["suite"]["pin"] = {"ols": {MEDIAN_FLAGS: option}}
    found = search_of(inputs)
    assert "orders_above_median" in found.rows.predictors
    (fit,) = searched_fits(found.fits)
    assert ("orders_above_median" in fit.predictors) == (option == "on")


# --- Flags that count together: what is read from what a model leaves ------------------------


def yes_no_columns(rng: np.random.Generator, count: int, rows: int) -> dict[str, np.ndarray]:
    """`count` yes/no columns, 1 and 0, each with its own share of yes."""
    shares = rng.uniform(0.3, 0.7, count)
    return {f"flag_{at}": (rng.random(rows) < share).astype(float)
            for at, share in enumerate(shares)}


def sides_of(flag: np.ndarray) -> np.ndarray:
    """A flag as 1 and -1."""
    return np.where(flag, 1.0, -1.0)


def left_by_a_line(target: np.ndarray, numbers: dict[str, np.ndarray],
                   yes_no: dict[str, np.ndarray]) -> np.ndarray:
    """What a straight line in every column leaves of `target`."""
    design = np.column_stack([np.ones(len(target)), *numbers.values(), *yes_no.values()])
    return target - design @ np.linalg.lstsq(design, target, rcond=None)[0]


def planted(together: str, rows: int = 600) -> tuple[np.ndarray, dict[str, np.ndarray],
                                                     dict[str, np.ndarray]]:
    """What a model leaves where flags count only `together`, with the numbers and the yes/no
    columns it read."""
    rng = np.random.default_rng(81)
    numbers = {name: rng.normal(size=rows) for name in ("staff", "orders", "price")}
    yes_no = yes_no_columns(rng, 6, rows)
    first, second, third = (sides_of(yes_no[f"flag_{at}"] == 1) for at in range(3))
    is_high = sides_of(numbers["orders"] > np.median(numbers["orders"]))
    target = {"two yes/no columns": first * second,
              "three yes/no columns": first * second * third,
              "a yes/no column and a number": first * is_high,
              "two that turn a slope": first * second * numbers["staff"]}[together]
    return left_by_a_line(target + rng.normal(size=rows), numbers, yes_no), numbers, yes_no


@pytest.mark.parametrize(("together", "columns"), [
    ("two yes/no columns", {"flag_0", "flag_1"}),
    ("three yes/no columns", {"flag_0", "flag_1", "flag_2"}),
    ("a yes/no column and a number", {"flag_0", "orders"}),
    ("two that turn a slope", {"flag_0", "flag_1"})])
def test_flags_that_count_only_together_are_found(together: str, columns: set[str]) -> None:
    missed, numbers, yes_no = planted(together)
    found = features.flags_together_of(missed, numbers, yes_no)
    assert set(found.columns) == columns
    assert set(found.cuts) == columns & set(numbers)
    assert 0 <= found.chance <= 0.03


def test_the_bound_is_what_it_says_and_counts_every_set_weighed() -> None:
    missed, numbers, yes_no = planted("two yes/no columns")
    found = features.flags_together_of(missed, numbers, yes_no)
    # 15 pairs and 20 threes of 6 yes/no columns, each weighed for the level at least.
    assert found.looks >= 35
    more = yes_no | {f"more_{at}": flag for at, flag in enumerate(
        yes_no_columns(np.random.default_rng(82), 10, len(missed)).values())}
    wider = features.flags_together_of(missed, numbers, more)
    assert set(wider.columns) == set(found.columns)
    # The set is as clear as it was, so only the looks move its bound.
    assert wider.chance / found.chance == pytest.approx(wider.looks / found.looks)


def test_a_number_s_cut_moves_to_where_the_set_says_most() -> None:
    rng = np.random.default_rng(83)
    _, numbers, yes_no = planted("two yes/no columns", rows=1200)
    place = float(np.quantile(numbers["orders"], 0.3))
    target = 2 * sides_of(yes_no["flag_0"] == 1) * sides_of(numbers["orders"] > place)
    missed = left_by_a_line(target + rng.normal(size=1200), numbers, yes_no)
    found = features.flags_together_of(missed, numbers, yes_no)
    assert set(found.columns) == {"flag_0", "orders"}
    share_below = float(np.mean(numbers["orders"] <= found.cuts["orders"]))
    assert share_below == pytest.approx(0.3, abs=0.03)


def test_a_flag_that_matters_alone_is_no_set() -> None:
    _, numbers, yes_no = planted("two yes/no columns")
    noise = np.random.default_rng(84).normal(size=600)
    assert features.flags_together_of(3 * sides_of(yes_no["flag_0"] == 1) + noise,
                                      numbers, yes_no) is None


def test_a_missing_value_does_not_hide_a_set() -> None:
    missed, numbers, yes_no = planted("two yes/no columns")
    yes_no["flag_0"][::10] = np.nan
    numbers["orders"][5::10] = np.nan
    found = features.flags_together_of(missed, numbers, yes_no)
    assert set(found.columns) == {"flag_0", "flag_1"}


def left_with_nothing_planted(seed: int, more: int, rows_a_unit: int
                              ) -> tuple[np.ndarray, dict[str, np.ndarray],
                                         dict[str, np.ndarray], np.ndarray]:
    """What a straight line leaves of a Target no column says anything of, with 4 numbers and
    `more` yes/no columns beside 4. The rows of a Unit share its columns and its own level."""
    rng = np.random.default_rng((85, seed))
    units = np.repeat(np.arange(600 // rows_a_unit), rows_a_unit)
    count = units[-1] + 1
    numbers = {f"number_{at}": rng.normal(size=count)[units] for at in range(4)}
    yes_no = {name: flag[units] for name, flag in yes_no_columns(rng, 4 + more, count).items()}
    target = rng.normal(size=count)[units] + rng.normal(size=600)
    return left_by_a_line(target, numbers, yes_no), numbers, yes_no, units


@pytest.mark.parametrize("rows_a_unit", [1, 4])
@pytest.mark.parametrize("more", [20, 40])
def test_a_set_is_found_in_at_most_3_of_60_tables_with_nothing_planted(
        more: int, rows_a_unit: int) -> None:
    taken = 0
    for seed in range(60):
        missed, numbers, yes_no, units = left_with_nothing_planted(seed, more, rows_a_unit)
        taken += features.flags_together_of(missed, numbers, yes_no, units) is not None
    assert taken <= 3


def set_search_job(rows: int, *, yes_no_count: int = 6, number_count: int = 4,
                   rows_a_unit: int = 1) -> Callable[[], object]:
    """The search for a set over `rows` rows with one planted, so the cuts are moved too."""
    rng = np.random.default_rng(86)
    numbers = {f"number_{at}": rng.normal(size=rows) for at in range(number_count)}
    yes_no = yes_no_columns(rng, yes_no_count, rows)
    missed = (sides_of(yes_no["flag_0"] == 1) * sides_of(numbers["number_0"] > 0)
              + rng.normal(size=rows))
    units = np.arange(rows) // rows_a_unit
    return lambda: features.flags_together_of(missed, numbers, yes_no, units)


@pytest.mark.slow
@pytest.mark.scaling
@pytest.mark.parametrize("rows_a_unit", [1, 4])
def test_the_search_for_a_set_scales_as_rows_double(rows_a_unit: int) -> None:
    def job_at(rows: int) -> Callable[[], object]:
        return set_search_job(rows, rows_a_unit=rows_a_unit)
    scaling.check_time_scales(job_at, scaling.ROWS)
    scaling.check_peak_grows_at_most(job_at, scaling.ROWS, scaling.COLUMN_COPIES_BYTES)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_search_for_a_set_scales_as_the_numbers_double_and_no_set_holds_its_rows() -> None:
    def job_at(count: int) -> Callable[[], object]:
        return set_search_job(50_000, yes_no_count=20, number_count=count)
    # Each number adds its own pairs and one more slope for every set.
    scaling.check_time_scales(job_at, (4, 8))
    scaling.check_peak_flat(job_at, (4, 8))


@pytest.mark.slow
@pytest.mark.scaling
def test_the_sets_weighed_stop_growing_with_the_cube_at_the_most_in_threes() -> None:
    def job_at(count: int) -> Callable[[], object]:
        return set_search_job(20_000, yes_no_count=count)
    most = features.MOST_IN_THREES
    scaling.check_time_scales(job_at, (most, 2 * most))


# --- Flags that count together: the cells, and the search ------------------------------------


def same_cell(cells: np.ndarray) -> np.ndarray:
    """Which rows share a cell with which."""
    return cells[:, None] == cells[None, :]


def test_a_cell_is_each_flag_s_side_with_missing_a_side_of_its_own() -> None:
    cut = 0.1 + 0.2
    orders = [np.nextafter(cut, 0), cut, np.nextafter(cut, 1), np.nan]
    values = {"orders": np.repeat(orders, 3), "is_rush": np.tile([0.0, 1.0, np.nan], 4)}
    cells = features.flag_cells_of(("orders", "is_rush"), values, {"orders": cut})
    side = np.repeat([0, 0, 1, 2], 3) * 3 + np.tile([0, 1, 2], 4)
    np.testing.assert_array_equal(same_cell(np.asarray(cells)), same_cell(side))


def together_study(folder: Path, *, jump: float = JUMP) -> StepInputs:
    """`flags_study` with two yes/no columns, and a Target `jump` higher where just one of them
    is yes."""
    rng = np.random.default_rng(86)
    is_rush, is_gift = rng.random((2, ROWS)) < 0.5
    return flags_study(folder, jump * (is_rush != is_gift), {
        name: np.where(flag, "true", "false")
        for name, flag in (("is_rush", is_rush), ("is_gift", is_gift))},
        yes_no=("is_rush", "is_gift"))


def test_two_flags_that_count_together_are_kept_as_one_category(tmp_path: Path) -> None:
    found = search_of(together_study(tmp_path))
    assert choices_at(found, FLAGS_TOGETHER)["ols"] == "on"
    (made,) = made_at(found, FLAGS_TOGETHER)
    assert set(made["sources"]) == {"is_rush", "is_gift"}
    (name,) = made["names"]
    (fit,) = searched_fits(found.fits)
    assert {"is_rush", "is_gift", name} <= set(fit.predictors)
    read = found.rows.predictors
    assert len(found.rows.levels[name]) == 4
    np.testing.assert_array_equal(
        same_cell(read[name]), same_cell(read["is_rush"]) & same_cell(read["is_gift"]))


def test_no_set_is_offered_where_no_flags_count_together(tmp_path: Path) -> None:
    result = models_step_of(together_study(tmp_path, jump=0.0))
    assert FLAGS_TOGETHER in {move.name for move in steps_explore_search.MOVES}
    assert offered_at(result.log_rows, FLAGS_TOGETHER) == []


@pytest.mark.parametrize("option", ["off", "on"])
def test_a_pin_says_whether_a_model_reads_the_set(tmp_path: Path, option: str) -> None:
    inputs = together_study(tmp_path)
    inputs.run_file["suite"]["pin"] = {"ols": {FLAGS_TOGETHER: option}}
    found = search_of(inputs)
    (made,) = made_at(found, FLAGS_TOGETHER)
    (fit,) = searched_fits(found.fits)
    assert (made["names"][0] in fit.predictors) == (option == "on")


@pytest.mark.parametrize(("study", "stage"), [(median_study, MEDIAN_FLAGS),
                                              (together_study, FLAGS_TOGETHER)])
def test_a_later_step_makes_what_the_search_made_again(tmp_path: Path, study: object,
                                                       stage: str) -> None:
    inputs = study(tmp_path)
    made = made_at(search_of(inputs), stage)
    assert made
    later = dataclasses.replace(inputs, earlier=inputs.earlier | {
        "models": models_step_of(inputs)})
    rows, fits = steps_explore_model_replay._rows_and_fits_again_of(
        later, steps_explore._profile_of(later.earlier, "value"))
    (fit,) = searched_fits(fits)
    first = search_of(inputs).rows
    for name in (item["names"][0] for item in made):
        assert name in fit.predictors
        np.testing.assert_array_equal(rows.predictors[name], first.predictors[name])


# --- The log, the Report, Replay and new rows ------------------------------------------------


RUN_ROWS = 900
TARGET = "cost"


def orders_with_flags() -> pd.DataFrame:
    """Synthetic orders as Raw data, whose cost is higher where `dose` is over its median, and
    where just one of `is_rush` and `is_gift` is yes."""
    rng = np.random.default_rng(808)
    size, dose, noise = rng.normal(size=(3, RUN_ROWS))
    is_rush, is_gift = rng.random((2, RUN_ROWS)) < 0.5
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, RUN_ROWS), "D")
    cost = (50 + 3 * size + JUMP * (dose > np.median(dose)) + JUMP * (is_rush != is_gift)
            + noise)
    return pd.DataFrame({
        "order_id": [f"A{number:05d}" for number in range(RUN_ROWS)],
        "order_date": days.strftime("%Y-%m-%d"),
        "size": np.char.mod("%.4f", size), "dose": np.char.mod("%.4f", dose),
        "is_rush": np.where(is_rush, "yes", "no"), "is_gift": np.where(is_gift, "yes", "no"),
        TARGET: np.char.mod("%.3f", cost)}, dtype=object)


def read_the_flags(content: dict[str, object]) -> None:
    """Pin OLS to both kinds of flag, with no other feature of the same numbers."""
    narrowed_run_file(content, ["ols"])
    content["suite"] |= {"search": "default", "rounds": "off", "budget": SMALL_BUDGET,
                         "interactions": 0,
                         "pin": {"ols": {MEDIAN_FLAGS: "on", FLAGS_TOGETHER: "on",
                                         "interactions": 0}}}
    content["decisions"] |= {
        f"feature:{TARGET}:{kind}:{name}": decided("reject")
        for name in ("size", "dose") for kind in ("clipping", "quantile_bins", "splines")}


@pytest.fixture(scope="module")
def flagged(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The orders prepared, then explored with both kinds of flag. No test changes it."""
    folder = tmp_path_factory.mktemp("flags") / "study"
    eh.new_study(folder)
    orders_with_flags().to_csv(folder / "raw" / RAW_FILE, index=False)
    prepared = new_run(folder, "prepare", "first-look")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = [RAW_FILE]
        content["split"]["date_column"] = "order_date"

    edit_run_file(prepared._folder, name_the_data)
    go_to_the_end(prepared, decide_warned)
    run = new_explore_run(folder, {TARGET: ["size", "dose", "is_rush", "is_gift"]},
                          slug="models")
    edit_run_file(run._folder, read_the_flags)
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    return Explored(study_folder=folder, run_folder=run._folder)


def flagged_model_of(flagged: Explored) -> str:
    """The searched model, which reads the median's flag beside the raw number."""
    (model,) = [model for model, card in flagged.cards().items()
                if card.get("choices", {}).get(MEDIAN_FLAGS) == "on"]
    read = {each["name"] for each in flagged.cards()[model]["predictors"]}
    assert {"dose", "dose_above_median", "is_rush", "is_gift"} <= read
    return model


def median_row_of(flagged: Explored) -> LogRow:
    """The log's row of the flag above the median of `dose`."""
    (row,) = [row for row in standing_rows(run_log.read_log(flagged.packet))
              if row.action == "feature_made" and row.column == "dose_above_median"]
    return row


def test_a_model_of_both_kinds_of_flag_replays(flagged: Explored, tmp_path: Path) -> None:
    model = flagged_model_of(flagged)
    assert_each_replays([model], ran_without_the_toolbox([flagged.scripts[model]],
                                                         tmp_path / "away"))


def test_the_log_the_report_and_both_scripts_say_which_side_an_equal_value_is_on(
        flagged: Explored) -> None:
    model = flagged_model_of(flagged)
    pages = " ".join(path.read_text(encoding="utf-8")
                     for path in flagged.run_folder.rglob("*.html"))
    said = {"the log": median_row_of(flagged).reason, "the Report": pages,
            "Replay": flagged.scripts[model].read_text(encoding="utf-8"),
            "new rows": predicting_scripts_of(flagged)[model].read_text(encoding="utf-8")}
    for where, text in said.items():
        assert EQUAL_SIDE in re.sub(r"[\s#]+", " ", text), where


def predictions_of(flagged: Explored, new: pd.DataFrame, folder: Path) -> np.ndarray:
    """What the script for new rows predicts for `new`, away from the Toolbox."""
    model = flagged_model_of(flagged)
    weights = weights_of(flagged.run_folder, flagged.cards()[model])
    table = predicted_alone(predicting_scripts_of(flagged)[model], weights, new,
                            folder / "away")
    return numbers_of(table, ["prediction"]).ravel()


def test_new_rows_are_flagged_at_the_exact_training_median(flagged: Explored, tmp_path: Path
                                                           ) -> None:
    cut = median_row_of(flagged).parameters["settings"]["threshold"]
    doses = [repr(float(np.nextafter(cut, -np.inf))), repr(cut),
             repr(float(np.nextafter(cut, np.inf))), ""]
    new = orders_with_flags().drop(columns=TARGET).iloc[[3] * 4].reset_index(drop=True)
    below, equal, above, missing = predictions_of(flagged, new.assign(dose=doses), tmp_path)
    assert equal == pytest.approx(below)
    assert above - equal > JUMP / 2
    assert np.isnan(missing)


def test_new_rows_are_put_in_the_cell_of_their_set(flagged: Explored, tmp_path: Path) -> None:
    new = orders_with_flags().drop(columns=TARGET).iloc[[3] * 4].reset_index(drop=True)
    neither, rush, gift, both = predictions_of(flagged, new.assign(
        is_rush=["no", "yes", "no", "yes"], is_gift=["no", "no", "yes", "yes"]), tmp_path)
    assert (rush + gift - neither - both) / 2 > JUMP / 2


# --- The guide -------------------------------------------------------------------------------


def test_the_guide_says_the_equal_side_and_what_a_flag_alone_costs() -> None:
    (entry,) = entries_of(["guided-search"])
    text = re.sub(r"\s+", " ", entry)
    assert MEDIAN_FLAGS in text
    assert FLAGS_TOGETHER in text
    assert EQUAL_SIDE in text
    assert "74%" in text
