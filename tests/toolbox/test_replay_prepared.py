"""A Replay script makes again what prepare did (0.6 build ticket 25, part 2b).

A small Study goes through prepare, with a Cleaning script and a Decision of each kind that
changes, makes or leaves out a column, then through one explore run of two models.
`test_replay_script.py` describes the files that run leaves in its Data packet. This file adds:

- **A column prepare changed or made** is one step of the script, after the columns are read
  and before anything explore made of them. A `<name>_was_missing` column that prepare made is
  not made a second time by the fill of `<name>`.
- **A category cut to its most common levels** is cut to the same ones by the script.
- **A Cleaning script** is run by the script from its copy in the packet's `cleaning` folder,
  or `cleaning/<Clean dataset>` where the run read several, unchanged and as prepare ran it. A
  copy that isn't the one prepare ran is a difference to warn of, and the script goes on.
- **A timestamp with no time zone** among others that have one is read as prepare reads it.
- **Prepare's own run log** holds, beside what 44 put there: `type_chosen`, a row for each
  column, with its `type`; `split_drawn`, with the Split's `method`, `seed`, `shares`,
  `date_column` and `unit_key`, and the `rows` of each part; `rows_removed`, a row for each
  cause, with `cause` (`duplicate_rows`, `repeated_unit_key:<column>` or the rule's text) and
  `rows`; `column_left_out`, a row for each column that isn't in the Clean dataset;
  `cleaning_script_run`, with `rows_in`, `rows_out`, `columns_added`, `columns_removed` and
  `columns_changed`; and `column_changed`, with the `kind` of change and its `settings`.
"""

from __future__ import annotations

import csv
import dataclasses
import json
import shutil
from collections.abc import Callable, Iterator
from functools import partial
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import scaling

import eda_helper as eh
from eda_helper import (cache, cleaning, read, replay_functions, replay_recipe, run_log,
                        run_plan, steps_prepare)
from eda_helper.clean_dataset import open_clean_dataset, read_clean_origin
from eda_helper.model_cards import with_top_levels
from eda_helper.run_log.actions import about_the_log
from eda_helper.run_file import RUN_PLAN_ID
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_explore_run, new_run, opened_run,
                           read_content)
from replayed_visits import decided
from report_checks import file_names_in
from test_predict_script import (UNUSUAL, assert_it_predicts, numbers_of, predicted_by_each,
                                 published_predictions_of, table_at)
from test_replay_models import Explored, ran_without_the_toolbox, report_text_of
from test_replay_script import (RAW_FILE, Replayed, assert_every_score_is_made_again,
                                finished, functions_file_of)
from test_run_log import files_not_made_again

ROWS = 1_600
SUPPLIERS = 70
TARGET = "order_value"
SCRIPT_FILE = "orders-1.py"
MODELS = [f"{TARGET}-{row}-full" for row in ("baseline", "ols", "shallow_tree")]
# It reads a missing value as missing, drops rows, and changes, adds and removes a column.
CLEANING_SCRIPT = '''"""Takes out the test orders and gives every distance in km."""
import pandas as pd

KM_PER_MILE = 1.609344


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    chunk = chunk[chunk["site"].ne("TEST")].copy()
    in_miles = chunk["unit"].eq("mi") & chunk["distance"].notna()
    km = chunk.loc[in_miles, "distance"].astype(float) * KM_PER_MILE
    chunk.loc[in_miles, "distance"] = km.round(4).astype(str)
    is_heavy = chunk["weight_kg"].fillna("0").astype(float) > 10
    chunk["weight_band"] = is_heavy.map({True: "heavy", False: "light"})
    return chunk.drop(columns=["unit"])
'''
RULE = "boxes <= 90"
# Rows of the Raw data that prepare leaves out: the Cleaning script's, those that fail the
# rule, exact copies, and orders that repeat a key.
TEST_ORDERS, TOO_MANY_BOXES, COPIES, REPEATED = 7, 4, 5, 3
# Each combination the Run file names, none of columns another reads.
COMBINATIONS = [
    {"name": "price per box", "operation": "ratio", "columns": ["price", "boxes"]},
    {"name": "days over", "operation": "difference", "columns": ["days_taken", "days_planned"]},
    {"name": "volume", "operation": "product", "columns": ["length_m", "width_m"]},
    {"name": "staff", "operation": "sum", "columns": ["drivers", "loaders"]}]
# Each column prepare makes: its sources, the kind of change and what it was given.
MADE = {
    "distance_log": (["distance"], "box_cox", {"lambda": 0.0}),
    "volume_l_sqrt": (["volume_l"], "box_cox", {"lambda": 0.5}),
    "crates_reciprocal": (["crates"], "box_cox", {"lambda": -1.0}),
    "fuel_box_cox": (["fuel"], "box_cox", {"lambda": 0.3}),
    "balance_yeo_johnson": (["balance"], "yeo_johnson", {"lambda": 0.5}),
    "order_date_day_of_week": (["order_date"], "day_of_week", {}),
    "order_date_days_since_first": (["order_date"], "days_since_first_date",
                                    {"first_date": "2025-01-01"}),
    "scanned_at_day_of_week": (["scanned_at"], "day_of_week", {}),
    "scanned_at_days_since_first": (["scanned_at"], "days_since_first_date", None),
    **{each["name"]: (each["columns"], "combination", {"operation": each["operation"]})
       for each in COMBINATIONS},
    "weight_kg_was_missing": (["weight_kg"], "was_missing", {})}
# The λ each skewed column's Proposal is decided with.
POWERS = {"distance": 0.0, "volume_l": 0.5, "crates": -1.0, "fuel": 0.3, "balance": 0.5}
# weight_kg isn't offered beside its own mark: one test below offers both.
PREDICTORS = [*MADE, "supplier", "site", "weight_band"]


def orders() -> pd.DataFrame:
    """Synthetic orders as Raw data, every value a string. The value depends a little on every
    column a script must make, so a model that read one wrongly would score otherwise."""
    rng = np.random.default_rng(252)
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, ROWS), "D")
    scans = pd.Timestamp("2025-01-03") + pd.to_timedelta(
        rng.integers(0, 365 * 24 * 60, ROWS), "min")
    supplier = np.minimum(rng.geometric(0.05, ROWS), SUPPLIERS)
    distance, volume, fuel = np.exp(rng.normal(3, 0.9, (3, ROWS)))
    crates = np.exp(rng.normal(1, 0.6, ROWS))
    balance = rng.exponential(30, ROWS) - 12
    price, boxes = rng.normal(80, 12, ROWS), rng.integers(1, 9, ROWS)
    taken, planned = rng.integers(1, 15, ROWS), rng.integers(1, 15, ROWS)
    length, width = rng.uniform(1, 3, (2, ROWS))
    drivers, loaders = rng.integers(1, 5, ROWS), rng.integers(0, 6, ROWS)
    weight = rng.normal(10, 2, ROWS)
    is_missing = rng.random(ROWS) < 0.08
    site = rng.choice(["Łódź", "north", "east"], ROWS)
    value = (300 + 12 * np.log(distance) + 3 * np.sqrt(volume) - 20 / crates + 2 * fuel ** 0.3
             + 4 * np.log1p(balance + 12) + 3 * (days.day_of_week == 0) + days.day_of_year / 40
             + 12 * (scans.day_of_week == 2) + scans.day_of_year / 40 + price / boxes / 4
             + (taken - planned) + 3 * length * width + 2 * (drivers + loaders)
             + 2 * weight + 15 * is_missing + 9 * (supplier % 4 == 0) + 6 * (site == "north")
             + rng.normal(0, 6, ROWS))
    in_miles = rng.random(ROWS) < 0.3
    # A third of the times have no zone, so each is read by the row before it.
    zones = rng.choice(["", "+09:00", "-08:00"], ROWS)
    raw = pd.DataFrame({
        "order_id": [f"A{number:05d}" for number in range(ROWS)],
        "order_date": days.strftime("%Y-%m-%d"),
        "scanned_at": [f"{time}{zone}" for time, zone in zip(
            scans.strftime("%Y-%m-%dT%H:%M:%S"), zones, strict=True)],
        "site": site,
        "supplier": [f"supplier {number:02d}" for number in supplier],
        "distance": np.where(in_miles, np.round(distance / 1.609344, 4),
                             np.round(distance, 4)).astype(str),
        "unit": np.where(in_miles, "mi", "km"),
        "volume_l": np.round(volume, 3).astype(str),
        "crates": np.round(crates, 3).astype(str),
        "fuel": np.round(fuel, 3).astype(str),
        "balance": np.round(balance, 3).astype(str),
        "price": [f"${amount:,.2f}" for amount in price],
        "boxes": boxes.astype(str),
        "days_taken": taken.astype(str), "days_planned": planned.astype(str),
        "length_m": np.round(length, 3).astype(str),
        "width_m": np.round(width, 3).astype(str),
        "drivers": drivers.astype(str), "loaders": loaders.astype(str),
        "weight_kg": np.where(is_missing, "", np.round(weight, 3).astype(str)),
        "currency": "EUR",
        TARGET: np.round(value, 3).astype(str)}, dtype=object)
    raw.loc[::53, "distance"] = ""
    raw.loc[11:10 + TOO_MANY_BOXES, "boxes"] = "99"
    raw.loc[raw.index[-REPEATED:], "order_id"] = raw["order_id"].iloc[100:100 + REPEATED
                                                                      ].to_numpy()
    raw = pd.concat([raw, raw.iloc[200:200 + COPIES]], ignore_index=True)
    # The first row is a test order, so the Cleaning script takes out the row whose zone the
    # next one would be read by.
    tests = raw.iloc[np.linspace(300, 900, TEST_ORDERS).astype(int)].assign(
        site="TEST", scanned_at="2025-05-05T05:05:05+09:00",
        order_id=[f"T{number}" for number in range(TEST_ORDERS)])
    raw.loc[0, "scanned_at"] = "2025-04-01T20:00:00"
    return pd.concat([tests.iloc[:1], raw.iloc[:800], tests.iloc[1:], raw.iloc[800:]],
                     ignore_index=True)


def write_prepare_run_file(content: dict[str, object]) -> None:
    """Name the data, its Cleaning script, the rule and the combinations, and decide ahead what
    `accept_all` would decide another way."""
    content["inputs"]["raw_data_sources"] = [RAW_FILE]
    content["cleaning_scripts"] = [SCRIPT_FILE]
    content["split"] |= {"date_column": "order_date", "unit_key": "order_id"}
    content["quality_rules"] = [{"rule": RULE, "if_failing": "leave_out", "notes": ""}]
    content["combinations"] = [{**each, "notes": ""} for each in COMBINATIONS]
    content["decisions"] |= {
        "type:scanned_at": decided("change") | {
            "new_value": {"type": "timestamp", "format": "ISO8601"}},
        **{f"transform:{name}": decided("change") | {"new_value": power}
           for name, power in POWERS.items()}}


def keep_what_is_planned(run: eh.run.Run) -> None:
    """`decide_warned`, once each power transform this file doesn't name is rejected."""
    content = read_content(run._folder)
    for proposal in content["proposals"]:
        name = proposal["id"].removeprefix("transform:")
        if name != proposal["id"] and name not in POWERS:
            run.decide(proposal["id"], "reject", reason="It isn't skewed enough to matter.")
    decide_warned(run)


def prepare(study: Path, name: str, cleaning_script: str = CLEANING_SCRIPT) -> None:
    """Prepare the orders in `study` with this file's Run file and this `cleaning_script`."""
    orders().to_csv(study / "raw" / RAW_FILE, index=False)
    (study / "cleaning" / SCRIPT_FILE).write_text(cleaning_script, encoding="utf-8",
                                                  newline="\n")
    run = new_run(study, "prepare", name)
    edit_run_file(run._folder, write_prepare_run_file)
    go_to_the_end(run, keep_what_is_planned)


def keep_every_predictor(content: dict[str, object], models: list[str]) -> None:
    """Fit `models` alone, on every Predictor offered, with no bins."""
    narrowed_run_file(content, models)
    for name in [*PREDICTORS, "distance"]:
        content["decisions"][f"leave_out:{TARGET}:{name}"] = decided("reject")
        content["decisions"][f"feature:{TARGET}:quantile_bins:{name}"] = decided("reject")
    for model in ("elastic_net", "gamma_regression", "log_ols"):
        content["decisions"][f"model:{TARGET}:{model}"] = decided("reject")


def explore_plainly(content: dict[str, object]) -> None:
    """Fit two models, and fill a column prepare made. The run also clips another of them, as
    explore proposes."""
    keep_every_predictor(content, ["ols", "shallow_tree"])
    content["columns"]["fills"] = {"distance_log": "median"}


@pytest.fixture(scope="module")
def walk(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The small Study, prepared with every kind of Decision, then explored with its real
    Report. No test changes it."""
    folder = tmp_path_factory.mktemp("prepared") / "study"
    eh.new_study(folder)
    prepare(folder, "first-look")
    run = new_explore_run(folder, {TARGET: PREDICTORS}, slug="models")
    edit_run_file(run._folder, explore_plainly)
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    return Explored(study_folder=folder, run_folder=run._folder)


@pytest.fixture(scope="module")
def replays(walk: Explored, tmp_path_factory: pytest.TempPathFactory) -> dict[str, Replayed]:
    """What each script of the walk left, by its model."""
    return ran_without_the_toolbox(walk.scripts.values(), tmp_path_factory.mktemp("away"))


@pytest.fixture
def explored(walk: Explored, tmp_path: Path) -> Explored:
    """A copy of `walk` for one test to change."""
    folder = tmp_path / "study"
    shutil.copytree(walk.study_folder, folder)
    return Explored(study_folder=folder, run_folder=folder / walk.run_folder.name)


def script_at(explored: Explored, model: str) -> Path:
    """The Replay script of `model`; a missing one fails the test."""
    assert model in explored.scripts, f"The packet has no Replay script for {model}."
    return explored.scripts[model]


def steps_of(explored: Explored, model: str) -> list[dict[str, object]]:
    """The steps of the recipe of `model`."""
    recipe = script_at(explored, model).with_suffix(".json")
    return json.loads(recipe.read_text(encoding="utf-8"))["steps"]


def clean_folder_of(explored: Explored) -> Path:
    """The Study's one Clean dataset."""
    (folder,) = explored.study_folder.glob("clean-*")
    return folder


# --- The script matches -----------------------------------------------------------------------


@pytest.mark.parametrize("model", MODELS)
def test_a_model_of_prepared_columns_replays_without_the_toolbox(
        walk: Explored, replays: dict[str, Replayed], model: str) -> None:
    script_at(walk, model)
    assert replays[model].result is not None, replays[model].printed
    assert_every_score_is_made_again(replays[model].result)


@pytest.mark.parametrize("model", MODELS)
def test_new_rows_are_cleaned_and_prepared_as_prepare_did_and_then_predicted(
        walk: Explored, tmp_path: Path, model: str) -> None:
    """The whole Raw data file as a new one (ticket 26), since a time with no zone is read by
    the row before it. A row the Cleaning script takes out keeps its place, with no
    prediction."""
    expected = published_predictions_of(walk.run_folder, walk.cards()[model])
    rows = table_at(walk.packet / "rows.csv")["row"].astype(int).to_numpy()[expected.index]
    new = orders().drop(columns=TARGET)
    source = tmp_path / "new.csv"
    new.to_csv(source, index=False)
    script = walk.packet / "predict" / f"{file_names_in(walk.packet)[model]}-predict.py"
    (left,) = predicted_by_each([[script, source, tmp_path / "out.csv"]], tmp_path / "away")
    assert left.table is not None, left.printed
    assert left.table[list(new)].to_numpy().tolist() == new.to_numpy().tolist()
    assert_it_predicts(left.table.iloc[rows], expected, model)
    tests = left.table[new["site"] == "TEST"]
    assert len(tests) == TEST_ORDERS
    assert np.isnan(numbers_of(tests, expected)).all()
    assert all(SCRIPT_FILE in reason for reason in tests[UNUSUAL])


def test_every_script_of_the_run_matches(walk: Explored, replays: dict[str, Replayed]) -> None:
    assert set(walk.cards()) == set(replays)
    differing = {model: ran.printed if ran.result is None else ran.result["differences"]
                 for model, ran in replays.items()
                 if ran.result is None or ran.result["verdict"] != "matches"}
    assert differing == {}


def test_the_run_read_each_column_prepare_can_make(walk: Explored) -> None:
    """The study's own check: the scripts have every kind of column to make."""
    for model in MODELS[1:]:
        read_by = {each["name"] for each in walk.cards()[model]["predictors"]}
        assert {*MADE, "supplier"} <= read_by, model


def test_no_model_waits_for_what_prepare_did(walk: Explored) -> None:
    assert sorted(set(walk.cards()) - set(walk.scripts)) == []
    readme = (walk.packet / "README.md").read_text(encoding="utf-8")
    for text in (report_text_of(walk.run_folder), readme):
        assert "no Replay script, because" not in text


def test_each_script_is_made_again_from_the_log_alone(walk: Explored, tmp_path: Path) -> None:
    script_at(walk, MODELS[1])
    assert files_not_made_again(walk.packet, tmp_path / "again") == []


@pytest.mark.parametrize("name", MADE)
def test_each_column_prepare_made_is_one_step_that_names_it(walk: Explored, name: str) -> None:
    """After the columns are read, and before what explore made of it."""
    steps = steps_of(walk, "order_value-ols-full")
    functions = [step["function"] for step in steps]
    makes = [place for place, step in enumerate(steps) if step["function"] != "fill_missing"
             and name in (step["parameters"].get("name"), *step["parameters"].get("names", []))]
    assert len(makes) == 1, (name, makes)
    assert functions.index("read_columns") < makes[0]
    (clipped,) = [place for place, function in enumerate(functions) if function == "add_clipped"
                  and steps[place]["parameters"]["source"] == "price per box"]
    if name == "price per box":
        assert makes[0] < clipped
    if name == "distance_log":
        (filled,) = [place for place, function in enumerate(functions)
                     if function == "fill_missing"
                     and steps[place]["parameters"]["name"] == name]
        assert makes[0] < filled


def test_a_missing_mark_that_prepare_made_is_not_made_again_by_the_fill(walk: Explored
                                                                        ) -> None:
    """The log of a model that reads weight_kg, filled, beside the mark prepare made of it."""
    model = "order_value-ols-full"
    rows = [row if row.action != "model_fitted" or row.model != model else dataclasses.replace(
        row, parameters=row.parameters | {
            "predictors": [*row.parameters["predictors"], "weight_kg"],
            "filled": [*row.parameters["filled"], "weight_kg"]})
        for row in run_log.read_log(walk.packet)]
    run_log.record_action(rows, "fill_chosen", target=TARGET, column="weight_kg",
                          answer="median", evidence="table:model-fills-order_value",
                          reason="The Run file says so.",
                          parameters={"filled_rows": 9, "indicator": "weight_kg_was_missing"})
    replayed = replay_recipe.replayed_model_of(rows, model)
    assert replay_recipe.reason_without_script_of(replayed) is None
    named = [(step["function"], step["parameters"])
             for step in replay_recipe.recipe_of(replayed)["steps"]
             if step["parameters"].get("name") in ("weight_kg", "weight_kg_was_missing")]
    assert [parameters["name"] for _, parameters in named] == ["weight_kg_was_missing",
                                                               "weight_kg"]
    assert named[1] == ("fill_missing", {"name": "weight_kg", "how": "median", "mark": False})


def test_a_script_reads_no_column_its_model_does_not_need(walk: Explored) -> None:
    """The baseline reads no Predictor, so its script makes none."""
    made = [step["parameters"].get("name") for step in steps_of(walk, MODELS[0])]
    assert not set(MADE) & set(made)
    text = script_at(walk, "order_value-ols-full").read_text(encoding="utf-8")
    assert "currency" not in text


def test_the_log_of_explore_holds_the_levels_a_category_was_cut_to(walk: Explored) -> None:
    """So that a recipe can be made from it. They are the ones the models read."""
    rows = run_log.read_log(walk.packet)
    (kept,) = [row for row in rows if row.action == "levels_kept"]
    assert kept.column == "supplier"
    levels = [value for value in kept.parameters.values() if isinstance(value, list)]
    content = read_content(next(walk.study_folder.glob("run-prepare-*")))
    (proposal,) = [each for each in content["proposals"] if each["id"] == "top_levels:supplier"]
    assert levels, "The log holds no list of levels."
    assert levels == [proposal["change"]["top_levels"]]
    whole = open_clean_dataset(clean_folder_of(walk), ["supplier"])["supplier"]
    cut = with_top_levels(whole, levels[0], kept.parameters["other"])
    # The study's own check: some rows hold a level that was cut.
    assert (cut == kept.parameters["other"]).any()


# --- The Cleaning script ----------------------------------------------------------------------


def packet_copy_of(explored: Explored) -> Path:
    """The packet's copy of the Cleaning script."""
    return explored.packet / "cleaning" / SCRIPT_FILE


def test_the_script_names_the_cleaning_script_as_a_step(walk: Explored) -> None:
    script = script_at(walk, MODELS[1])
    assert SCRIPT_FILE in script.read_text(encoding="utf-8")
    assert packet_copy_of(walk).read_text(encoding="utf-8") == CLEANING_SCRIPT
    # It runs the copy, and doesn't hold a second version of it.
    for file in (script, functions_file_of(script)):
        assert "KM_PER_MILE" not in file.read_text(encoding="utf-8")


def test_the_packet_s_copy_is_run_and_not_the_study_s(explored: Explored, tmp_path: Path
                                                      ) -> None:
    (explored.study_folder / "cleaning" / SCRIPT_FILE).unlink()
    ran = finished(script_at(explored, MODELS[1]), tmp_path / "away")
    assert ran.result["verdict"] == "matches", ran.result["differences"]


def test_a_changed_cleaning_script_is_named_and_the_script_goes_on(explored: Explored,
                                                                   tmp_path: Path) -> None:
    script = script_at(explored, MODELS[1])
    copy = packet_copy_of(explored)
    copy.write_text(CLEANING_SCRIPT.replace("1.609344", "1.852"), encoding="utf-8",
                    newline="\n")
    ran = finished(script, tmp_path / "away")
    assert any(SCRIPT_FILE in sentence for sentence in ran.result["differences"])
    assert ran.result["verdict"] != "matches"
    assert all(score["reproduced"] is not None for score in ran.result["scores"])
    # The changed copy is the one that ran.
    assert ran.result["largest_difference"] > 1e-6


def test_a_cleaning_script_changed_only_in_a_comment_is_still_named(explored: Explored,
                                                                    tmp_path: Path) -> None:
    script = script_at(explored, MODELS[1])
    with packet_copy_of(explored).open("a", encoding="utf-8", newline="\n") as file:
        file.write("# Read by a colleague.\n")
    ran = finished(script, tmp_path / "away")
    (sentence,) = ran.result["differences"]
    assert SCRIPT_FILE in sentence
    assert ran.result["verdict"] != "matches"
    assert_every_score_is_made_again(ran.result)


def test_without_the_cleaning_script_it_is_named_and_no_match_is_claimed(
        explored: Explored, tmp_path: Path) -> None:
    script = script_at(explored, MODELS[1])
    packet_copy_of(explored).unlink()
    ran = finished(script, tmp_path / "away")
    said = " ".join([*ran.result["differences"], ran.result["verdict"]])
    assert SCRIPT_FILE in said
    assert ran.result["verdict"] != "matches"


BROKEN_COPIES = {
    "stops": (CLEANING_SCRIPT.replace("    chunk = chunk[", '    chunk["no_such_column"]\n'
                                      "    chunk = chunk["), "KeyError: 'no_such_column'"),
    "gives no such column": (CLEANING_SCRIPT.replace('columns=["unit"]',
                                                     'columns=["unit", "weight_band"]'),
                             '"weight_band"'),
    "is not Python": (f"{CLEANING_SCRIPT}\ndef broken(:\n", "SyntaxError"),
    "has no clean": (CLEANING_SCRIPT.replace("def clean(", "def tidy("), "no function `clean`")}


@pytest.mark.parametrize("broken", BROKEN_COPIES)
def test_a_cleaning_script_that_can_t_run_is_named_and_the_clean_dataset_is_read(
        explored: Explored, tmp_path: Path, broken: str) -> None:
    """It says what the error was, makes the model again from the Clean dataset, and says that
    the cleaning wasn't made again."""
    script = script_at(explored, "order_value-ols-full")
    text, error = BROKEN_COPIES[broken]
    packet_copy_of(explored).write_text(text, encoding="utf-8", newline="\n")
    ran = finished(script, tmp_path / "away")
    assert_every_score_is_made_again(ran.result)
    assert ran.result["verdict"].startswith("matches, but not everything")
    (stopped,) = [said for said in ran.result["differences"] if "Clean dataset" in said]
    for said in (SCRIPT_FILE, error, clean_folder_of(explored).name, "makes the model again",
                 "the cleaning wasn't checked"):
        assert said in stopped and said in ran.result["verdict"], said
    assert str(explored.study_folder) not in stopped


def test_it_ends_early_only_where_the_clean_dataset_can_t_be_read_either(
        explored: Explored, tmp_path: Path) -> None:
    script = script_at(explored, MODELS[1])
    packet_copy_of(explored).write_text(BROKEN_COPIES["stops"][0], encoding="utf-8")
    clean_folder = clean_folder_of(explored)
    shutil.rmtree(clean_folder)
    verdict = finished(script, tmp_path / "away").result["verdict"]
    assert verdict.startswith("Not reproduced: ")
    for said in (SCRIPT_FILE, "no_such_column", clean_folder.name, "not found there"):
        assert said in verdict


def test_what_is_missing_is_named_whether_it_is_the_data_the_script_or_both(
        explored: Explored, tmp_path: Path) -> None:
    script = script_at(explored, MODELS[1])
    packet_copy_of(explored).unlink()
    (explored.study_folder / "raw" / RAW_FILE).unlink()
    ran = finished(script, tmp_path / "away")
    (sentence,) = ran.result["differences"]
    assert f"{RAW_FILE} was not found" in sentence
    assert f"{SCRIPT_FILE} was not found" in sentence
    assert_every_score_is_made_again(ran.result)


MEAN_SCRIPT = """import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    amounts = chunk["amount"].astype(float)
    chunk["amount"] = (amounts - amounts.mean()).round(6).astype(str)
    return chunk
"""


def test_a_cleaning_script_that_reads_its_chunk_s_mean_gets_prepare_s_chunks(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The mean is of a chunk, so another cut of the source gives other values. A script cuts it
    as prepare did, whatever memory prepare had free."""
    rows = 60_000
    rng = np.random.default_rng(8)
    (tmp_path / "raw").mkdir()
    (tmp_path / "cleaning").mkdir()
    source = tmp_path / "raw" / RAW_FILE
    amounts = np.sort(rng.normal(50, 20, rows)).round(3)
    pd.DataFrame({"amount": amounts, "note": "x" * 150}).to_csv(source, index=False)
    file = tmp_path / "cleaning" / SCRIPT_FILE
    file.write_text(MEAN_SCRIPT, encoding="utf-8")
    monkeypatch.setattr(read, "free_memory_bytes", lambda: 2**22)
    chunks = [chunk for _, chunk in cleaning.cleaned_raw_chunks(
        [source], file.parent, [SCRIPT_FILE])]
    # The test's own check: the source is cut, and one mean for all of it gives other values.
    assert len(chunks) > 1
    assert abs(float(chunks[0]["amount"].iloc[0]) - (amounts[0] - amounts.mean())) > 5
    split = {"source": np.zeros(rows, dtype=int), "row": np.arange(rows)}
    differences: list[str] = []
    replay_functions.load_cleaning_scripts(tmp_path, split, differences, scripts={
        RAW_FILE: {"file": f"cleaning/{SCRIPT_FILE}",
                   "sha256": sha256(file.read_bytes()).hexdigest()}})
    found = replay_functions.cleaned_raw_columns(
        source.parent, split, {RAW_FILE: {RAW_FILE: ""}}, {"amount": {"type": "numeric"}})
    np.testing.assert_array_equal(found["amount"].to_numpy(),
                                  pd.concat(chunks)["amount"].to_numpy(dtype=np.float64))
    assert differences == []


REVERSED_SCRIPT = """import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    return chunk.iloc[::-1]
"""


def test_a_cleaning_script_that_puts_rows_in_another_order_gives_each_row_its_own_values(
        tmp_path: Path) -> None:
    """A time with no zone is read by the row before it, so the order that prepare read the
    cleaned rows in decides its value."""
    rows = 500
    for name in ("raw", "cleaning"):
        (tmp_path / name).mkdir()
    source = tmp_path / "raw" / RAW_FILE
    table = mixed_times(rows, 6, repeated=False).assign(amount=np.arange(rows))
    table.to_csv(source, index=False)
    file = tmp_path / "cleaning" / SCRIPT_FILE
    file.write_text(REVERSED_SCRIPT, encoding="utf-8")
    types = MIXED | {"amount": {"type": "numeric"}}
    chunks = [chunk for _, chunk in cleaning.cleaned_raw_chunks(
        [source], file.parent, [SCRIPT_FILE])]
    kept_rows = np.concatenate([chunk.index.to_numpy() for chunk in chunks])
    # The test's own check: prepare gets the rows the other way round.
    assert kept_rows[0] == rows - 1
    cache.write_column_cache(chunks, types, tmp_path / "cache")
    split = {"source": np.zeros(rows, dtype=int), "row": kept_rows}
    replay_functions.load_cleaning_scripts(tmp_path, split, [], scripts={
        RAW_FILE: {"file": f"cleaning/{SCRIPT_FILE}",
                   "sha256": sha256(file.read_bytes()).hexdigest()}})
    found = replay_functions.cleaned_raw_columns(
        source.parent, split, {RAW_FILE: {RAW_FILE: ""}}, types)
    # And in the file's own order some times would have been read another way.
    unturned = cache.typed_column(table["seen"], MIXED["seen"]).to_numpy()[kept_rows]
    changed = (unturned != cache.cached_column(tmp_path / "cache", "seen")).any()
    assert changed or not zones_carry_over()
    for name in types:
        np.testing.assert_array_equal(found[name].to_numpy(),
                                      cache.cached_column(tmp_path / "cache", name))


def test_without_the_raw_data_the_prepared_columns_are_made_from_the_clean_dataset(
        explored: Explored, tmp_path: Path) -> None:
    (explored.study_folder / "raw" / RAW_FILE).unlink()
    ran = finished(script_at(explored, MODELS[1]), tmp_path / "away")
    assert_every_score_is_made_again(ran.result)
    (sentence,) = ran.result["differences"]
    assert RAW_FILE in sentence and "cleaning wasn't checked" in sentence


def test_each_of_two_clean_datasets_has_its_own_cleaning_script(walk: Explored, tmp_path: Path
                                                                ) -> None:
    """Two prepare runs of the same Raw data can each have a script of one name. The run that
    reads both keeps them apart, and a script runs its own dataset's."""
    folder = tmp_path / "study"
    shutil.copytree(walk.study_folder, folder, ignore=shutil.ignore_patterns("run-explore-*"))
    first = clean_folder_of(Explored(study_folder=folder, run_folder=folder))
    run = new_explore_run(folder, {TARGET: ["distance", "site"]}, slug="both")
    prepare(folder, "second", CLEANING_SCRIPT.replace("1.609344", "1.7"))
    (second,) = set(folder.glob("clean-*")) - {first}

    def read_both(content: dict[str, object]) -> None:
        keep_every_predictor(content, ["ols"])
        content["inputs"]["clean_datasets"] = [first.name, second.name]

    edit_run_file(run._folder, read_both)
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "both"), decide_warned)
    both = Explored(study_folder=folder, run_folder=run._folder)
    copies = {path.parent.name: path.read_text(encoding="utf-8")
              for path in (both.packet / "cleaning").glob(f"*/{SCRIPT_FILE}")}
    # The study's own check: the two differ.
    assert set(copies) == {first.name, second.name}
    assert copies[first.name] != copies[second.name]
    ran = finished(script_at(both, "order_value-ols-full"), tmp_path / "away")
    assert ran.result["verdict"] == "matches", ran.result["differences"]


# --- Times with and without a zone ------------------------------------------------------------


MIXED = {"seen": {"type": "timestamp", "format": "ISO8601"}}
TIMES = ["2025-01-02T03:04:05", "2025-01-02T23:04:05", "2025-01-02T03:04:05+09:00",
         "2025-01-02 03:04:05-08:00", "2025-01-02T03:04:05Z", "", "x"]


def mixed_times(rows: int, seed: int, *, repeated: bool = True) -> pd.DataFrame:
    """A Raw data table of times, some with no zone: `TIMES`, `repeated`, or nearly every one
    different."""
    rng = np.random.default_rng(seed)
    if repeated:
        return pd.DataFrame({"seen": rng.choice(np.array(TIMES, dtype=object), rows)})
    times = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 10**7, rows), "s")
    # A few rows hold one text, each after a row of any zone.
    times = times.where(rng.random(rows) > 0.2, pd.Timestamp(TIMES[0]))
    zones = rng.choice(["", "+09:00", "-08:00"], rows)
    return pd.DataFrame({"seen": [f"{time}{zone}" for time, zone in zip(
        times.strftime("%Y-%m-%dT%H:%M:%S"), zones, strict=True)]})


def zones_carry_over() -> bool:
    """Whether this pandas reads a time with no zone by the zone of the time before it. Pandas 2
    does, and the newest reads it as it is written."""
    bare = "2025-01-02T03:04:05"
    read_after = cache.typed_column(pd.Series([f"{bare}+09:00", bare]), MIXED["seen"])
    return read_after.to_numpy()[1] != np.datetime64(bare)


def prepared_and_replayed(folder: Path, source: Path, files: list[str]
                          ) -> tuple[np.ndarray, np.ndarray]:
    """The times of the Raw data `source` as prepare writes them and as a script reads them,
    where every third row was left out."""
    kept_rows: list[int] = []

    def kept_chunks() -> Iterator[pd.DataFrame]:
        for _, chunk in read.raw_chunks([source], cut_alike=[source.name]):
            kept = chunk[chunk.index % 3 != 1]
            kept_rows.extend(kept.index)
            yield kept

    cache.write_column_cache(kept_chunks(), MIXED, folder / "cache")
    split = {"source": np.zeros(len(kept_rows), dtype=int), "row": np.array(kept_rows)}
    found = replay_functions.cleaned_raw_columns(
        folder, split, {source.name: dict.fromkeys(files, "")}, MIXED)
    return cache.cached_column(folder / "cache", "seen"), found["seen"].to_numpy()


@pytest.mark.parametrize("repeated", [True, False], ids=["repeated", "different"])
def test_a_time_with_no_zone_is_read_as_prepare_reads_it(tmp_path: Path, repeated: bool
                                                         ) -> None:
    """Where times repeat, pandas reads each text once, in the order they first come; where
    they don't, each row is read by the one before it."""
    rows = mixed_times(500, 1, repeated=repeated)["seen"]
    rows.to_csv(tmp_path / "times.csv", index=False)
    expected, found = prepared_and_replayed(tmp_path, tmp_path / "times.csv", ["times.csv"])
    # The study's own check: some time with no zone was read by another row's.
    kept = rows[rows.index % 3 != 1].reset_index(drop=True)
    bare = kept.str.fullmatch(r"[^T]+T[\d:]+", na=False)
    changed = (pd.to_datetime(kept[bare]).to_numpy() != expected[bare]).any()
    assert changed or not zones_carry_over()
    np.testing.assert_array_equal(found, expected)


def test_a_zone_carries_over_the_blocks_a_script_reads_but_not_from_file_to_file(
        tmp_path: Path) -> None:
    """A script reads 20,000 rows at a time and prepare reads more, each file on its own."""
    folder = tmp_path / "times"
    folder.mkdir()
    for number, rows in ((1, 45_000), (2, 400)):
        table = mixed_times(rows, number)
        # The first row a script reads of each block and of each file has no zone, and the last
        # one that was kept before it has.
        for first in range(0, rows, 20_000):
            table.loc[first:first + 3, "seen"] = TIMES[0]
        for last in (*range(19_990, rows, 20_000), rows - 10):
            table.loc[last:last + 9, "seen"] = TIMES[2]
        table.to_csv(folder / f"part-{number}.csv", index=False)
    expected, found = prepared_and_replayed(tmp_path, folder,
                                            ["times/part-1.csv", "times/part-2.csv"])
    np.testing.assert_array_equal(found, expected)


def test_prepare_cuts_iso_times_alike_whatever_memory_is_free(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Where a time with no zone is read by one before it, the chunks decide what is read. So
    prepare reads the same times with little memory free, and a script does too."""
    rows = 45_000
    table = mixed_times(rows, 3)
    # The first rows of each small chunk have no zone, and the rows before them have one.
    for first in range(0, rows, 1_000):
        table.loc[first:first + 3, "seen"] = TIMES[0]
        table.loc[first + 990:first + 999, "seen"] = TIMES[2]
    table.to_csv(tmp_path / "times.csv", index=False)
    source = {"source": "times.csv", "path": "times.csv"}
    inputs = SimpleNamespace(study_folder=tmp_path, earlier={
        "raw_data_profile": SimpleNamespace(
            artifacts=[SimpleNamespace(data={"sources": [source]})]),
        "cleaning_scripts": SimpleNamespace(cleaning_scripts=[])})
    monkeypatch.setattr(read, "free_memory_bytes", lambda: 2**20)
    dates_alone = {"seen": {"type": "date", "format": "%Y-%m-%d"}}
    assert len(list(steps_prepare._chunks_to_type(inputs, dates_alone))) == 45
    chunks = steps_prepare._chunks_to_type(inputs, MIXED)
    cache.write_column_cache(chunks, MIXED, tmp_path / "cache")
    split = {"source": np.zeros(rows, dtype=int), "row": np.arange(rows)}
    found = replay_functions.cleaned_raw_columns(
        tmp_path, split, {"times.csv": {"times.csv": ""}}, MIXED)
    np.testing.assert_array_equal(found["seen"].to_numpy(),
                                  cache.cached_column(tmp_path / "cache", "seen"))


# --- A column with gaps, offered with the mark prepare made of it ----------------------------


def with_weight_and_its_mark(content: dict[str, object]) -> None:
    """Offer weight_kg, filled, beside weight_kg_was_missing, which is among PREDICTORS."""
    keep_every_predictor(content, ["ols", "shallow_tree", "knn"])
    content["decisions"][f"leave_out:{TARGET}:weight_kg"] = decided("reject")
    content["columns"]["fills"] = {"weight_kg": "median"}


def test_a_column_and_the_mark_prepare_made_of_it_are_read_once_and_replay(
        explored: Explored, tmp_path: Path) -> None:
    """Prepare proposes the mark, so a run that offers both goes on: it says so in the Run plan,
    and the models read the one mark that explore makes as it fills the column."""
    folder = explored.study_folder
    run = new_explore_run(folder, {TARGET: [*PREDICTORS, "weight_kg"]}, slug="marks")
    edit_run_file(run._folder, with_weight_and_its_mark)
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "marks"), decide_warned)
    both = Explored(study_folder=folder, run_folder=run._folder)
    (plan,) = [each for each in read_content(run._folder)["proposals"]
               if each["id"] == RUN_PLAN_ID]
    (warning,) = [each for each in plan["warn"] if "weight_kg_was_missing" in each]
    assert TARGET in warning and "where it fills weight_kg" in warning
    (left_out,) = [row for row in run_log.read_log(both.packet)
                   if row.action == "repeated_mark_left_out"]
    assert (left_out.column, left_out.parameters) == ("weight_kg_was_missing",
                                                      {"marks": "weight_kg"})
    fitted = [card for card in both.cards().values() if card["predictors"]]
    assert fitted
    for card in fitted:
        names = [each["name"] for each in card["predictors"]]
        assert names.count("weight_kg_was_missing") == names.count("weight_kg") == 1
    assert set(both.cards()) == set(both.scripts)
    for name, ran in ran_without_the_toolbox(both.scripts.values(), tmp_path / "away").items():
        assert ran.result is not None, ran.printed
        assert ran.result["verdict"] == "matches", (name, ran.result["differences"])


def test_an_eda_run_reads_a_column_and_the_mark_prepare_made_of_it_once(explored: Explored
                                                                        ) -> None:
    """It fits no model, and still measures how the Predictors overlap."""
    folder = explored.study_folder
    run = new_explore_run(folder, {TARGET: [*PREDICTORS, "weight_kg"]}, slug="eda")

    def fit_nothing(content: dict[str, object]) -> None:
        with_weight_and_its_mark(content)
        content["analysis"]["explore"] = "eda"

    edit_run_file(run._folder, fit_nothing)
    go_to_the_end(opened_run(folder, "eda"), decide_warned)
    packet = run._folder / "packet"
    rows = run_log.read_log(packet)
    (left_out,) = [row for row in rows if row.action == "repeated_mark_left_out"]
    assert left_out.column == "weight_kg_was_missing"
    assert not [row for row in rows if row.action == "model_fitted"]
    assert not (packet / "replay").exists()


def test_a_category_and_the_mark_prepare_made_of_it_replay(tmp_path: Path) -> None:
    folder = tmp_path / "study"
    eh.new_study(folder)
    rng = np.random.default_rng(9)
    rows = 600
    grade = rng.choice(["low", "middle", "high"], rows)
    is_missing = rng.random(rows) < 0.1
    amount = rng.normal(50, 10, rows)
    value = amount + 9 * (grade == "high") + 14 * is_missing + rng.normal(0, 4, rows)
    pd.DataFrame({
        "order_id": [f"A{number:04d}" for number in range(rows)],
        "grade": np.where(is_missing, "", grade), "amount": amount.round(3),
        TARGET: value.round(3)}).to_csv(folder / "raw" / RAW_FILE, index=False)
    run = new_run(folder, "prepare", "first")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = [RAW_FILE]
        content["split"]["unit_key"] = "order_id"

    edit_run_file(run._folder, name_the_data)
    go_to_the_end(run, decide_warned)
    run = new_explore_run(folder, {TARGET: ["amount", "grade", "grade_was_missing"]},
                          slug="grades")

    def fill_the_grade(content: dict[str, object]) -> None:
        narrowed_run_file(content, ["ols", "shallow_tree"])
        content["columns"]["fills"] = {"grade": "missing_level"}

    edit_run_file(run._folder, fill_the_grade)
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "grades"), decide_warned)
    made = Explored(study_folder=folder, run_folder=run._folder)
    assert "grade" in {each["name"] for card in made.cards().values()
                       for each in card["predictors"]}
    assert set(made.cards()) == set(made.scripts)
    for name, ran in ran_without_the_toolbox(made.scripts.values(), tmp_path / "away").items():
        assert ran.result is not None, ran.printed
        assert ran.result["verdict"] == "matches", (name, ran.result["differences"])


@pytest.mark.parametrize(("change", "is_left_out"), [
    ({}, True), ({"kind": "categorical"}, True), ({"kind": "date"}, False),
    ({"offered": ["weight_kg_was_missing", "site"]}, False),
    ({"left_out": "weight_kg"}, False), ({"hypothesis": "weight_kg_was_missing"}, False),
    ({"follow_up": True}, False)], ids=str)
def test_only_a_mark_that_repeats_a_column_offered_is_left_out(
        walk: Explored, monkeypatch: pytest.MonkeyPatch, change: dict[str, object],
        is_left_out: bool) -> None:
    offered = change.get("offered", ["weight_kg_was_missing", "weight_kg", "site"])
    target: object = TARGET
    if "follow_up" in change:
        target = {"start": TARGET, "event": "site"}
        monkeypatch.setattr(run_plan, "target_name", lambda _: TARGET)
    if "kind" in change:
        types_of = run_plan.column_types_of
        monkeypatch.setattr(run_plan, "column_types_of",
                            lambda index: types_of(index) | {"weight_kg": change["kind"]})
    hypotheses = [{"predictors": [change["hypothesis"]]}] if "hypothesis" in change else []
    decisions = {}
    if "left_out" in change:
        decisions[f"leave_out:{TARGET}:weight_kg"] = decided("accept")
    content = {"inputs": {"clean_datasets": [clean_folder_of(walk).name]},
               "objective": {"targets": [{"target": target, "predictors": offered}],
                             "hypotheses": hypotheses}, "decisions": decisions}
    read_as, marks = run_plan.without_repeated_marks(content, walk.study_folder)
    kept = read_as["objective"]["targets"][0]["predictors"]
    if is_left_out:
        assert marks == {TARGET: {"weight_kg_was_missing": "weight_kg"}}
        assert kept == ["weight_kg", "site"]
    else:
        assert (marks, kept) == ({}, offered)
    # The Run file itself is left as it was written.
    assert content["objective"]["targets"][0]["predictors"] == offered


# --- Prepare's own run log --------------------------------------------------------------------


@pytest.fixture(scope="module")
def prepare_folder(walk: Explored) -> Path:
    """The folder of the walk's prepare run."""
    (folder,) = walk.study_folder.glob("run-prepare-*")
    return folder


@pytest.fixture(scope="module")
def prepare_log(prepare_folder: Path) -> list[run_log.LogRow]:
    """The rows of prepare's run log that no later row overrules."""
    rows = run_log.read_log(prepare_folder / "packet")
    overruled = {row.replaces for row in rows}
    return [row for row in rows if row.number not in overruled]


def of(rows: list[run_log.LogRow], action: str) -> list[run_log.LogRow]:
    """The `rows` of `action`; none fails the test."""
    found = [row for row in rows if row.action == action]
    assert found, f"Prepare's log has no row of {action}."
    return found


def test_who_decided_is_the_person_wherever_their_answer_or_run_file_settled_it(
        prepare_log: list[run_log.LogRow]) -> None:
    """The Toolbox proposes, and a person settles all the rest. The reason says how."""
    by_toolbox = {row.action for row in prepare_log if row.by == "toolbox"}
    assert by_toolbox == {"proposal_made"}
    answers = {row.parameters["proposal"]: row for row in prepare_log
               if row.action in ("proposal_accepted", "proposal_changed", "proposal_rejected")}
    settled = [row for row in prepare_log if row.parameters.get("proposal") in answers
               and row.action in ("type_chosen", "column_left_out", "column_changed")]
    ways = {"proposal_changed": "with another value", "proposal_rejected": "A person rejected"}
    met = set()
    for row in settled:
        answer = answers[row.parameters["proposal"]]
        way = ways.get(answer.action, "as it was made")
        assert way in row.reason, (row, answer)
        in_bulk = answer.reason.startswith("Accepted in bulk")
        assert ("in bulk" in row.reason) == in_bulk, (row, answer)
        met.add((way, in_bulk))
    assert {("with another value", False), ("as it was made", True)} <= met
    (drawn,) = of(prepare_log, "split_drawn")
    assert "A person accepted its Proposal" in drawn.reason


def test_explore_says_who_settled_each_thing_too(walk: Explored) -> None:
    rows = run_log.read_log(walk.packet)
    by = {(row.action, row.column): (row.by, row.reason) for row in rows}
    assert by["levels_kept", "supplier"][0] == "person"
    assert {row.by for row in rows if row.action in ("dataset_used", "target_read")} == {
        "person"}
    # This run's file names the fill of one column. It accepted the clipping it was offered.
    fill, reason = by["fill_chosen", "distance_log"]
    assert fill == "person" and "The Run file asks for it" in reason
    made = {row.parameters["kind"]: row for row in rows if row.action == "feature_made"}
    assert made["frequency encoding"].by == "toolbox"
    clipped = made["clipping"]
    asked = "feature:order_value:clipping:price per box" in {
        row.parameters.get("proposal") for row in rows if row.action == "proposal_accepted"}
    assert clipped.by == ("person" if asked else "toolbox")


@pytest.mark.parametrize(("name", "said"), [
    ("distance_log", "A person gave this power"),
    ("order_date_day_of_week", "Add the day of the week")])
def test_the_script_says_who_chose_a_power(walk: Explored, name: str, said: str) -> None:
    text = script_at(walk, "order_value-ols-full").read_text(encoding="utf-8")
    before = " ".join(text[:text.index(f'name="{name}"')].replace("#", " ").split())
    assert said in before
    assert "no look at the Target" not in text


def test_a_power_accepted_as_proposed_is_said_to_be_the_proposal_s(walk: Explored) -> None:
    """The run's own log, with one power as a run that accepted it would have it."""
    rows = [dataclasses.replace(row, parameters=row.parameters | {"settings_from": "toolbox"})
            if (row.action, row.column) == ("column_read", "volume_l_sqrt") else row
            for row in run_log.read_log(walk.packet)]
    steps = replay_recipe.recipe_from_log(rows, "order_value-ols-full")["steps"]
    notes = {step["parameters"]["name"]: step["note"] for step in steps
             if step["function"] == "add_box_cox"}
    assert "Prepare's Proposal worked out this power" in notes.pop("volume_l_sqrt")
    assert all("A person gave this power" in note for note in notes.values())


def test_prepare_logs_the_type_of_each_column(walk: Explored,
                                              prepare_log: list[run_log.LogRow]) -> None:
    kept = read_clean_origin(clean_folder_of(walk)).types
    logged = {row.column: row.parameters["type"] for row in of(prepare_log, "type_chosen")}
    # The Cleaning script removed `unit` before any type was read.
    assert set(logged) == {*orders().columns, "weight_band"} - {"unit"}
    assert {name: logged[name] for name in kept if name in logged} == {
        name: column_type for name, column_type in kept.items() if name in logged}
    assert (logged["scanned_at"]["type"], logged["scanned_at"]["format"]) == (
        "timestamp", "ISO8601")
    assert logged["price"]["type"] == "numeric" and "$" in logged["price"]["strip"]
    assert logged["supplier"]["type"] == "categorical"


def test_prepare_logs_how_the_split_was_drawn(walk: Explored,
                                              prepare_log: list[run_log.LogRow]) -> None:
    (drawn,) = of(prepare_log, "split_drawn")
    (proposal,) = [each for each in read_content(next(
        walk.study_folder.glob("run-prepare-*")))["proposals"] if each["id"] == "split"]
    for name in ("method", "seed", "shares", "date_column", "unit_key"):
        assert drawn.parameters[name] == proposal["change"][name], name
    parts = open_clean_dataset(clean_folder_of(walk), ["part"])["part"].value_counts()
    assert drawn.parameters["rows"] == {str(part): int(count)
                                        for part, count in parts.items()}
    assert drawn.evidence


def test_prepare_logs_each_cause_that_removed_rows(prepare_log: list[run_log.LogRow]) -> None:
    removed = {row.parameters["cause"]: row.parameters["rows"]
               for row in of(prepare_log, "rows_removed")}
    assert removed == {RULE: TOO_MANY_BOXES, "duplicate_rows": COPIES,
                       "repeated_unit_key:order_id": REPEATED}


def test_prepare_logs_each_column_left_out(walk: Explored,
                                           prepare_log: list[run_log.LogRow]) -> None:
    """One a person dropped, and one the Cleaning script removed, each with its own reason."""
    left_out = {row.column: row.reason for row in of(prepare_log, "column_left_out")}
    assert set(left_out) == {"currency", "unit"}
    assert SCRIPT_FILE in left_out["unit"] and SCRIPT_FILE not in left_out["currency"]
    listed = json.loads((clean_folder_of(walk) / "columns.json").read_text(encoding="utf-8"))
    assert not set(left_out) & {entry["name"] for entry in listed["columns"]}


def test_prepare_logs_what_the_cleaning_script_did(prepare_log: list[run_log.LogRow]) -> None:
    (ran,) = of(prepare_log, "cleaning_script_run")
    expected = {"script": SCRIPT_FILE, "source": RAW_FILE, "rows_in": len(orders()),
                "rows_out": len(orders()) - TEST_ORDERS, "columns_added": ["weight_band"],
                "columns_removed": ["unit"], "columns_changed": ["distance"],
                "sha256": sha256(CLEANING_SCRIPT.encode("utf-8")).hexdigest()}
    assert {name: ran.parameters.get(name) for name in expected} == expected


@pytest.mark.parametrize("name", MADE)
def test_prepare_logs_the_kind_and_settings_of_each_column_it_made(
        prepare_log: list[run_log.LogRow], name: str) -> None:
    (changed,) = [row for row in of(prepare_log, "column_changed") if row.column == name]
    sources, kind, settings = MADE[name]
    assert changed.parameters["sources"] == sources
    assert changed.parameters.get("kind") == kind
    if settings is None:
        # Its first date is read by a zone, so it is what the Proposal found.
        assert list(changed.parameters["settings"]) == ["first_date"]
    else:
        assert changed.parameters["settings"] == settings


def test_prepare_s_readme_no_longer_says_that_its_log_lacks_these(prepare_folder: Path) -> None:
    """The Split, the types, the rows and the columns left out are in the log now. Prepare
    fills no missing value, so the log lacks no fill."""
    readme = " ".join((prepare_folder / "packet" / "README.md").read_text(
        encoding="utf-8").split())
    for text in (readme, " ".join(about_the_log("prepare").split())):
        lacking = " ".join(sentence for sentence in text.split(". ")
                           if "doesn't hold" in sentence)
        for words in ("were filled", "which type", "Split was drawn", "rows were left out",
                      "Cleaning script changed"):
            assert words not in lacking, words


def test_prepare_s_log_holds_no_row_of_the_data(prepare_folder: Path) -> None:
    text = (prepare_folder / "packet" / "run-log.csv").read_text(encoding="utf-8")
    with (prepare_folder / "packet" / "run-log.csv").open(encoding="utf-8", newline="") as file:
        assert list(csv.DictReader(file))
    keys = orders()["order_id"]
    assert not [key for key in keys if key in text]


# --- How reading and logging grow -------------------------------------------------------------


@pytest.mark.scaling
@pytest.mark.parametrize("script", [False, True], ids=["as it is", "by a Cleaning script"])
def test_reading_the_raw_data_as_prepare_cut_it_scales_with_the_rows(tmp_path: Path,
                                                                     script: bool) -> None:
    """Every time of a column is read, a chunk at a time, with a Cleaning script or without. So
    twice the rows take twice the time, and memory holds one chunk beside the columns read."""
    file = tmp_path / SCRIPT_FILE
    file.write_text(MEAN_SCRIPT, encoding="utf-8")
    columns = MIXED | {"amount": {"type": "numeric"}}
    splits = {}
    for rows in scaling.ROWS:
        table = mixed_times(rows, 4, repeated=False)
        table["amount"] = np.random.default_rng(5).normal(50, 20, rows).round(3)
        table.to_csv(tmp_path / f"{rows}.csv", index=False)
        splits[rows] = {"source": np.zeros(rows, dtype=int), "row": np.arange(rows)}
        if script:
            splits[rows]["clean_functions"] = {
                "orders": (SCRIPT_FILE, cleaning.clean_function_of(file))}

    def job_at(rows: int) -> Callable[[], object]:
        return partial(replay_functions.cleaned_raw_columns, tmp_path, splits[rows],
                       {"orders": {f"{rows}.csv": ""}}, columns)

    scaling.check_time_scales(job_at, scaling.ROWS)
    scaling.check_peak_grows_at_most(job_at, scaling.ROWS, scaling.COLUMN_COPIES_BYTES)


@pytest.mark.scaling
def test_prepare_s_log_of_types_and_dropped_columns_scales_with_the_columns() -> None:
    """A row for each column's type and each column left out, each from its own Decision."""
    def job_at(count: int) -> Callable[[], object]:
        names = [f"x{number}" for number in range(count)]
        profiles = [SimpleNamespace(column=name) for name in names]
        types = {name: {"type": "numeric"} for name in names}
        decisions = {f"{kind}:{name}": decided("accept")
                     for name in names for kind in ("type", "drop")}

        def job() -> None:
            rows = [*steps_prepare._type_log_rows_of(profiles, types, decisions),
                    *steps_prepare._dropped_column_log_rows_of(types, decisions)]
            assert len(rows) == 2 * count

        return job

    scaling.check_time_scales(job_at, (1_000, 2_000), turns=5)
