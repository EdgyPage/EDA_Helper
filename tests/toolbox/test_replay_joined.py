"""A Replay script makes again what explore read from other datasets (0.6 build ticket 25,
part 2c).

A small Study of four Raw data files goes through prepare once for each, then through one
explore run whose models read columns of all four. `test_replay_script.py` describes the files
that run leaves in its Data packet. This file adds:

- **A column joined from another dataset** is made again from that dataset's own Raw data,
  cleaned, typed and prepared as its own prepare run did, then matched to the Target's rows by
  the link's keys and read before each row's cutoff. The first step that names the joined column
  names its dataset too, and it comes before the fit.
- **A summary of a linked dataset's rows** (`links.SUMMARY_LISTS`) is made in the same way.
- **Each dataset goes back to its own Clean dataset** where its Raw data or its Cleaning script
  can't be used. The script says which files, which dataset and that its cleaning wasn't
  checked, and still makes the others again from their Raw data. It ends early only where
  neither can be read.
- **The run log** is enough to make each script again.

The orders' links hold: a Unit key with several rows each, a key of two columns whose times are
dates with no hour, so rows of the cutoff's own day are read (D33), and a dataset said to be
fixed. A second time column, sometimes missing, is the cutoff where it is the earlier.

The script that predicts new rows (ticket 26, `test_predict_script.py`) reads the other datasets
by the same rule:

- It opens with `LINKED_ROWS`, the file of each linked dataset's newer rows by the dataset's
  name, for each dataset its model reads, and `ADD_STUDY_ROWS`, whether the rows the Study holds
  are read with them. An argument `<dataset>=<file>` names a file in place of one there, and
  `--without-study-rows` reads the given rows alone. Both go in any place.
- A given file has the Raw data's columns, and is cleaned, typed and prepared as that dataset
  was. A row in it that the Study has too counts once, and one of a fixed dataset takes the
  place of the Study's of the same keys.
- With no such file the Study's own rows are read, and the screen says so. With neither, the
  joined values are missing, which each row says, by the dataset's name.
- A new row most often has no outcome time yet, since its outcome is still to come. It then
  reads every row known by now, or before its earlier cutoff where it has one. `AS_OF` names an
  earlier time to read to, for every row.
- A row that gets nothing from a dataset is outside Training.
- A file or a dataset's name that isn't there is refused, and nothing is predicted.
"""

from __future__ import annotations

import ast
import json
import re
import shutil
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scaling

import eda_helper as eh
from eda_helper import links, replay_functions, run_log
from eda_helper.clean_dataset import open_clean_dataset
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_run, opened_run, printed_by,
                           stub_report_in_place)
from replayed_visits import decided
from test_predict_script import (OUTSIDE, UNUSUAL, assert_it_predicts, predicted,
                                 predicted_by_each, printed_by_its_top,
                                 published_predictions_of, raw_rows_of, says,
                                 top_level_texts_of, with_joined_columns)
from test_predict_script import finished as finished_predicting
from test_replay_models import (SCORE_TABLES, Explored, model_of, model_of_script,
                                predicting_scripts_of, ran_without_the_toolbox,
                                report_text_of, table_at)
from test_replay_script import Replayed, assert_every_score_is_made_again, finished
from test_run_log import files_not_made_again

ROWS = 900
TARGET = "value"
ORDERS, BAKES, STAFFING, SITES = (f"clean-{name}-1" for name in
                                  ("orders", "bakes", "staffing", "sites"))
LINKED = {BAKES: "bakes.csv", STAFFING: "staffing.csv", SITES: "sites.csv"}
BAKES_SCRIPT = "bakes-1.py"
# It drops rows, changes a column by another, and takes that one out.
CLEANING_SCRIPT = '''"""Takes out the trial bakes and gives every temperature in Celsius."""
import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    chunk = chunk[chunk["oven"].ne("TRIAL")].copy()
    in_f = chunk["unit"].eq("F") & chunk["oven_temp"].notna()
    celsius = (chunk.loc[in_f, "oven_temp"].astype(float) - 32) / 1.8
    chunk.loc[in_f, "oven_temp"] = celsius.round(4).astype(str)
    return chunk.drop(columns=["unit"])
'''
OVENS = 70
SITE_NAMES = ["Łódź", 'the "old" mill', "Hull", "York"]
LINES = ["1", "2", "3"]
# What a row not known before its order's cutoff says, far from any true reading.
AFTER_THE_CUTOFF = "999"
# The model that reads each summary list beside the last values, by its pin. OLS would refuse
# them: the columns of one dataset are missing on the same rows, so their marks repeat.
PINS = {"linear_svr": "mean", "shallow_tree": "lowest", "random_forest": "highest",
        "robust_regression": "count", "elastic_net": "time_since_last"}
# The Predictors offered, by the dataset that holds them; volume_log is made by prepare.
OFFERED = {ORDERS: ["amount"], BAKES: ["oven_temp", "volume_log", "trays", "oven", "checked"],
           STAFFING: ["staff"], SITES: ["crew", "region"]}


def times_text(times: pd.Series) -> pd.Series:
    """Each time as Raw data holds it, "" where it is missing."""
    return times.dt.strftime("%Y-%m-%d %H:%M:%S").fillna("")


def raw_tables() -> dict[str, pd.DataFrame]:
    """The four Raw data files, every value a string. An order's value follows every column
    offered, as the last row known before its cutoff gives it, and the bakes' mean, so a model
    that read another row would score otherwise."""
    rng = np.random.default_rng(253)
    keys = np.array([f"A{number:05d}" for number in range(ROWS)])
    shipped = pd.Series(pd.Timestamp("2025-01-06 12:00") + pd.to_timedelta(
        np.sort(rng.integers(0, 200 * 24 * 60, ROWS)), "min"))
    promised = shipped + pd.to_timedelta(rng.integers(-40, 40, ROWS), "h")
    promised[::61] = pd.NaT
    cutoff = np.minimum(shipped, promised).where(promised.notna())
    site, line = rng.integers(0, len(SITE_NAMES), ROWS), rng.integers(0, len(LINES), ROWS)
    amount = rng.normal(50, 10, ROWS)

    # One to five bakes before each order's time, some after, some with no time at all.
    several = 1 + np.arange(ROWS) % 5
    several[::29] = 0
    of_order = np.repeat(np.arange(ROWS), several)
    count = len(of_order)
    minutes = rng.integers(1, 6_000, count).astype("timedelta64[m]")
    baked = shipped.to_numpy()[of_order] - minutes
    temp, volume = rng.normal(200, 10, count), np.exp(rng.normal(3, 0.9, count))
    trays = rng.integers(1, 9, count)
    oven = np.minimum(rng.geometric(0.05, count), OVENS)
    checked = rng.random(count) < 0.5
    known = baked < cutoff.to_numpy()[of_order]
    table = pd.DataFrame({"order": of_order, "at": baked, "temp": temp, "volume": volume,
                          "trays": trays, "oven": oven, "checked": checked})[known]
    last = table.sort_values("at", kind="stable").groupby("order").last().reindex(range(ROWS))
    mean_temp = table.groupby("order")["temp"].mean().reindex(range(ROWS))
    in_f = rng.random(count) < 0.3
    bakes = pd.DataFrame({
        "order_id": keys[of_order], "baked_at": times_text(pd.Series(baked)),
        "oven_temp": np.round(np.where(in_f, temp * 1.8 + 32, temp), 4).astype(str),
        "unit": np.where(in_f, "F", "C"), "volume": np.round(volume, 3).astype(str),
        "trays": trays.astype(str), "oven": [f"oven {number:02d}" for number in oven],
        "checked": np.where(checked, "yes", "no")}, dtype=object)
    bakes.loc[::37, "trays"] = ""
    later = bakes.iloc[::9].assign(oven_temp=AFTER_THE_CUTOFF, unit="C")
    # At the very time the order was shipped, or some hours after it.
    hours = np.where(np.arange(len(later)) % 2, 5, 0)
    later["baked_at"] = times_text(pd.Series(
        shipped.to_numpy()[of_order[::9]] + hours.astype("timedelta64[h]"))).to_numpy()
    no_time = bakes.iloc[:6].assign(baked_at="", oven_temp=AFTER_THE_CUTOFF, unit="C")
    trials = bakes.iloc[100:108].assign(oven="TRIAL", oven_temp=AFTER_THE_CUTOFF)
    copies = bakes.iloc[200:205]
    bakes = pd.concat([bakes, later, no_time, trials, copies], ignore_index=True)
    bakes = bakes.iloc[rng.permutation(len(bakes))].reset_index(drop=True)

    # A crew size a day, site and line, dated with no hour.
    days = pd.date_range("2025-01-04", "2025-08-01")
    staff = rng.integers(3, 20, (len(days), len(SITE_NAMES), len(LINES)))
    day_at, site_at, line_at = (places.ravel() for places in np.indices(staff.shape))
    staffing = pd.DataFrame({
        "site": np.array(SITE_NAMES)[site_at], "line": np.array(LINES)[line_at],
        "worked_on": days[day_at].strftime("%Y-%m-%d"), "staff": staff.ravel().astype(str)},
        dtype=object)
    staffing = staffing[rng.random(len(staffing)) < 0.7].reset_index(drop=True)

    crew = np.array([4.0, 9.0, 6.0, 12.0])
    sites = pd.DataFrame({"site": SITE_NAMES, "crew": crew.astype(str),
                          "region": ["north", "south", "north", "south"]}, dtype=object)
    day = (cutoff.fillna(shipped) - days[0]).dt.days.to_numpy()
    value = (100 + amount + 0.8 * last["temp"].fillna(200)
             + 4 * np.log(last["volume"].fillna(20))
             + last["trays"].fillna(4) + 6 * last["checked"].eq(True)
             + 1.5 * mean_temp.fillna(200) + 2 * staff[day, site, line] + 2 * crew[site]
             + rng.normal(0, 4, ROWS))
    orders = pd.DataFrame({
        "order_id": keys, "shipped": times_text(shipped), "promised": times_text(promised),
        "site": np.array(SITE_NAMES)[site], "line": np.array(LINES)[line],
        "amount": np.round(amount, 3).astype(str), TARGET: np.round(value, 3).astype(str)},
        dtype=object)
    orders.loc[::97, "order_id"] = ""
    return {"orders": orders, "bakes": bakes, "staffing": staffing, "sites": sites}


def prepare(study: Path, name: str, table: pd.DataFrame, *, unit_key: str | None,
            date_column: str | None, decisions: dict[str, object] | None = None,
            script: str | None = None) -> None:
    """Prepare `table` as the Clean dataset clean-`name`-1 of `study`."""
    table.to_csv(study / "raw" / f"{name}.csv", index=False)
    run = new_run(study, "prepare", name)

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = [f"{name}.csv"]
        content["split"] |= {"date_column": date_column, "unit_key": unit_key}
        content["decisions"] |= decisions or {}
        if script is not None:
            content["cleaning_scripts"] = [script]

    edit_run_file(run._folder, name_the_data)
    with stub_report_in_place([]):
        go_to_the_end(opened_run(study, name), decide_warned)


def typed_as(name: str, kind: str) -> dict[str, object]:
    """A Decision that `name` is of the type `kind`."""
    return {f"type:{name}": decided("change") | {"new_value": {"type": kind}}}


def write_study(folder: Path) -> Path:
    """The Study with its four datasets prepared."""
    eh.new_study(folder)
    tables = raw_tables()
    (folder / "cleaning" / BAKES_SCRIPT).write_text(CLEANING_SCRIPT, encoding="utf-8",
                                                    newline="\n")
    lines = typed_as("line", "categorical")
    prepare(folder, "orders", tables["orders"], unit_key="order_id", date_column="shipped",
            decisions=lines)
    prepare(folder, "bakes", tables["bakes"], unit_key="order_id", date_column=None,
            script=BAKES_SCRIPT, decisions={
                "repeated_unit_key:order_id": decided("reject"),
                "transform:volume": decided("change") | {"new_value": 0.0}})
    prepare(folder, "staffing", tables["staffing"], unit_key=None, date_column="worked_on",
            decisions=lines)
    prepare(folder, "sites", tables["sites"], unit_key="site", date_column=None)
    return folder


def link_the_datasets(content: dict[str, object]) -> None:
    """Offer every column, link the three datasets, and pin each model to a summary list."""
    narrowed_run_file(content, list(PINS))
    predictors = [name for names in OFFERED.values() for name in names]
    content["objective"]["question"] = "What goes with the value of an order?"
    content["objective"]["targets"] = [
        {"target": TARGET, "predictors": predictors, "notes": ""}]
    content["inputs"]["clean_datasets"] = [ORDERS, *LINKED]
    content["split"]["unit_key"] = "order_id"
    content["effects"]["outcome_time_column"] = "shipped"
    content["links"]["cutoff_column"] = "promised"
    content["links"]["datasets"] = [
        {"dataset": BAKES, "keys": ["order_id"], "known_at": "baked_at", "fixed": False,
         "notes": ""},
        {"dataset": STAFFING, "keys": ["site", "line"], "known_at": "worked_on",
         "fixed": False, "notes": ""},
        {"dataset": SITES, "keys": ["site"], "known_at": None, "fixed": True, "notes": ""}]
    content["suite"] |= {
        "search": "default", "rounds": "off", "budget": "5 minutes", "interactions": 0,
        "interaction_models": 1,
        "pin": {model: {"predictors": listed} for model, listed in PINS.items()}}


@pytest.fixture(scope="module")
def walk(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The small Study, explored over its four datasets with its real Report. No test changes
    it."""
    folder = write_study(tmp_path_factory.mktemp("joined") / "study")
    run = new_run(folder, "explore", "models")
    edit_run_file(run._folder, link_the_datasets)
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


# --- What the run read ------------------------------------------------------------------------


def saved_in(explored: Explored, folder: str, name: str) -> dict[str, object]:
    """The JSON file `name` in a `folder` of the packet."""
    return json.loads((explored.packet / folder / name).read_text(encoding="utf-8"))


def summary_lists_of(explored: Explored) -> dict[str, list[str]]:
    """The summaries each Predictor list adds to the last values."""
    return saved_in(explored, "profile", f"explore-{TARGET}.json")["summary_lists"]


def names_read_by(explored: Explored, model: str) -> set[str]:
    return {each["name"] for each in explored.cards()[model]["predictors"]}


def joined_names_of(explored: Explored) -> dict[str, str]:
    """The dataset of each column and summary the run read onto the orders, by the name it has
    there."""
    record = saved_in(explored, "record", f"links-{ORDERS}.json")
    names = {name: link["dataset"] for link in record["links"]
             for name in link["columns"].values()}
    for name in {name for listed in summary_lists_of(explored).values() for name in listed}:
        (names[name],) = [dataset for dataset, source in LINKED.items()
                          if name.startswith(f"{Path(source).stem}_")]
    return names


def model_that_reads_all(explored: Explored) -> Path:
    """The script of a model that reads a column of every linked dataset."""
    names = joined_names_of(explored)
    for model in sorted(explored.cards()):
        if {names.get(name) for name in names_read_by(explored, model)} >= set(LINKED):
            assert model in explored.scripts, f"The packet has no Replay script for {model}."
            return explored.scripts[model]
    raise AssertionError("No model reads a column of every linked dataset.")


def assert_scores_match(explored: Explored, script: Path, result: dict[str, object]) -> None:
    """The script made each score again, in each part whose table of the packet has its model:
    the run scores only some on Confirmation."""
    parts = {part for part, name in SCORE_TABLES.items()
             if model_of_script(script) in {model_of(TARGET, model)
                                for model in explored.table(name, TARGET)["model"]}}
    assert "validation" in parts
    assert_every_score_is_made_again(result, parts)


def recipe_steps_of(script: Path) -> list[dict[str, object]]:
    return json.loads(script.with_suffix(".json").read_text(encoding="utf-8"))["steps"]


def test_the_run_read_every_link_and_every_summary(walk: Explored) -> None:
    """The study's own check: the scripts have each kind of joined column to make."""
    read = {name for model in walk.cards() for name in names_read_by(walk, model)}
    assert set(joined_names_of(walk)) <= read
    assert set(joined_names_of(walk).values()) == set(LINKED)
    assert set(summary_lists_of(walk)) == set(links.SUMMARY_LISTS)
    # A row of the cutoff's own day is read by its date alone, and a category is cut.
    by_dataset = {link["dataset"]: link for link in
                  saved_in(walk, "record", f"links-{ORDERS}.json")["links"]}
    assert "only dates" in by_dataset[STAFFING]["on_a_date"]
    (derived,) = walk.study_folder.glob("links-orders-*")
    ovens = open_clean_dataset(derived)[by_dataset[BAKES]["columns"]["oven"]]
    assert (ovens == "other").any()


# --- The script matches -----------------------------------------------------------------------


def test_every_script_of_a_run_over_linked_datasets_matches(
        walk: Explored, replays: dict[str, Replayed]) -> None:
    assert sorted(set(walk.cards()) - set(replays)) == []
    differing = {model: ran.printed if ran.result is None else ran.result["differences"]
                 for model, ran in replays.items()
                 if ran.result is None or ran.result["verdict"] != "matches"}
    assert differing == {}
    for model, ran in replays.items():
        assert_scores_match(walk, walk.scripts[model], ran.result)


def test_no_model_waits_for_a_joined_column(walk: Explored) -> None:
    readme = (walk.packet / "README.md").read_text(encoding="utf-8")
    for text in (report_text_of(walk.run_folder), readme):
        assert "no Replay script, because" not in text


def test_each_script_of_joined_columns_is_made_again_from_the_log_alone(
        walk: Explored, tmp_path: Path) -> None:
    model_that_reads_all(walk)
    assert files_not_made_again(walk.packet, tmp_path / "again") == []


def test_each_joined_column_is_made_by_a_step_that_names_its_dataset(walk: Explored) -> None:
    """Before the fit, whether it is a last value or a summary."""
    script = model_that_reads_all(walk)
    names = joined_names_of(walk)
    read = names_read_by(walk, model_of_script(script)) & set(names)
    steps = [json.dumps(step["parameters"], ensure_ascii=False)
             for step in recipe_steps_of(script)]
    fit = [place for place, step in enumerate(recipe_steps_of(script))
           if step["function"].startswith("fit_")][0]
    for name in sorted(read):
        first = [place for place, text in enumerate(steps) if f'"{name}"' in text][0]
        assert names[name] in steps[first], name
        assert first < fit, name


def test_a_script_names_only_the_datasets_its_model_reads(walk: Explored) -> None:
    """The baseline reads no Predictor, so its script reads the orders alone."""
    (baseline,) = [script for model, script in walk.scripts.items() if "baseline" in model]
    whole = model_that_reads_all(walk).read_text(encoding="utf-8")
    alone = baseline.read_text(encoding="utf-8")
    assert "orders.csv" in alone
    for dataset, source in LINKED.items():
        assert dataset not in alone and source not in alone
        assert dataset in whole and source in whole


def test_the_log_says_how_each_link_was_read(walk: Explored) -> None:
    rows = {row.dataset: row.parameters for row in run_log.read_log(walk.packet)
            if row.action == "link_used"}
    assert set(rows) == set(LINKED)
    named = {dataset: json.dumps(parameters, ensure_ascii=False)
             for dataset, parameters in rows.items()}
    for name, dataset in joined_names_of(walk).items():
        assert f'"{name}"' in named[dataset], name
    for dataset in (BAKES, STAFFING):
        assert '"shipped"' in named[dataset] and '"promised"' in named[dataset]
    assert rows[STAFFING]["keys"] == ["site", "line"]
    # The bakes have hours, and the sites are fixed.
    assert rows[STAFFING]["rows_on_a_date"] > 0
    assert rows[BAKES]["rows_on_a_date"] == rows[SITES]["rows_on_a_date"] == 0


def test_a_script_says_what_the_run_read_of_each_dataset(walk: Explored,
                                                         replays: dict[str, Replayed]) -> None:
    """Each line names its dataset. Rows of the cutoff's own day are spoken of only where the
    run read some."""
    script = model_that_reads_all(walk)
    said = replays[model_of_script(script)].printed
    text = " ".join(line.removeprefix("    # ") for line in
                    script.read_text(encoding="utf-8").splitlines())
    rows = {row.dataset: row.parameters for row in run_log.read_log(walk.packet)
            if row.action == "link_used"}
    for dataset in (ORDERS, *LINKED):
        assert f"Each Raw data file of {dataset} is the one the run read." in said
    for dataset in LINKED:
        read = f"{rows[dataset]['rows_that_read']:,}"
        assert re.search(rf"\b{read} of [\d,]+ rows read at least one row of {dataset}, as "
                         "many as in the run", said), dataset
    assert text.count("Only rows known before the cutoff are read.") == 2
    (on_its_day,) = re.findall(r"since the order can't be told: in the run, ([\d,]+) rows? "
                               "read one", text)
    assert on_its_day == f"{rows[STAFFING]['rows_on_a_date']:,}"


# --- A linked dataset that can't be made again ------------------------------------------------


def test_a_changed_cell_of_a_linked_dataset_is_named(explored: Explored, tmp_path: Path
                                                     ) -> None:
    script = model_that_reads_all(explored)
    path = explored.study_folder / "raw" / "sites.csv"
    text = path.read_text(encoding="utf-8")
    assert "12.0" in text
    path.write_text(text.replace("12.0", "40.0"), encoding="utf-8", newline="")
    ran = finished(script, tmp_path / "away")
    assert "sites.csv" in " ".join(ran.result["differences"])
    assert f"Each Raw data file of {SITES} is" not in ran.printed
    assert f"Each Raw data file of {BAKES} is the one the run read." in ran.printed
    assert ran.result["verdict"] != "matches"
    assert ran.result["largest_difference"] > 0


def without_the_file(path: Path) -> None:
    path.unlink()


def without_a_column(path: Path) -> None:
    """Drop the column each linked dataset's models read."""
    table = table_at(path)
    (column,) = {"trays", "staff", "crew"} & set(table)
    table.drop(columns=column).to_csv(path, index=False)


def with_bytes_no_reader_takes(path: Path) -> None:
    path.write_bytes(b"\xff\xfe\x00\x81\x8d" * 40)


UNUSABLE = [without_the_file, without_a_column, with_bytes_no_reader_takes]


@pytest.mark.parametrize("dataset", LINKED)
@pytest.mark.parametrize("spoil", UNUSABLE, ids=lambda spoil: spoil.__name__)
def test_a_linked_dataset_whose_raw_data_can_t_be_used_is_read_from_its_own_clean_dataset(
        explored: Explored, tmp_path: Path, dataset: str, spoil: Callable[[Path], None]
        ) -> None:
    """It alone: the sentence names its file and its Clean dataset, and no other's."""
    script = model_that_reads_all(explored)
    spoil(explored.study_folder / "raw" / LINKED[dataset])
    ran = finished(script, tmp_path / "away")
    assert_scores_match(explored, script, ran.result)
    assert ran.result["verdict"].startswith("matches, but not everything")
    (sentence,) = [said for said in ran.result["differences"] if "Clean dataset" in said]
    for said in (LINKED[dataset], dataset, "the cleaning wasn't checked"):
        assert said in sentence, said
    for other in {ORDERS, *LINKED} - {dataset}:
        assert other not in sentence, other


@pytest.mark.parametrize("dataset", LINKED)
def test_it_ends_early_only_where_a_linked_dataset_is_nowhere(
        explored: Explored, tmp_path: Path, dataset: str) -> None:
    script = model_that_reads_all(explored)
    (explored.study_folder / "raw" / LINKED[dataset]).unlink()
    shutil.rmtree(explored.study_folder / dataset)
    ran = finished(script, tmp_path / "away")
    assert ran.result["verdict"].startswith("Not reproduced: ")
    assert LINKED[dataset] in ran.result["verdict"] and dataset in ran.result["verdict"]
    assert all(score["reproduced"] is None for score in ran.result["scores"])


def test_a_linked_dataset_s_broken_cleaning_script_is_named(explored: Explored, tmp_path: Path
                                                            ) -> None:
    script = model_that_reads_all(explored)
    (copy,) = (explored.packet / "cleaning").rglob(BAKES_SCRIPT)
    copy.write_text(CLEANING_SCRIPT.replace('columns=["unit"]', 'columns=["no_such_column"]'),
                    encoding="utf-8", newline="\n")
    ran = finished(script, tmp_path / "away")
    assert_scores_match(explored, script, ran.result)
    (sentence,) = [said for said in ran.result["differences"] if "Clean dataset" in said]
    for said in (BAKES_SCRIPT, "no_such_column", BAKES, "the cleaning wasn't checked"):
        assert said in sentence, said
    assert re.search(rf"\b{ORDERS}\b", sentence) is None


def test_with_no_raw_data_at_all_each_dataset_is_read_from_its_own_clean_dataset(
        explored: Explored, tmp_path: Path) -> None:
    script = model_that_reads_all(explored)
    shutil.rmtree(explored.study_folder / "raw")
    ran = finished(script, tmp_path / "away")
    assert_scores_match(explored, script, ran.result)
    said = " ".join(ran.result["differences"])
    for name in (ORDERS, "orders.csv", *LINKED, *LINKED.values()):
        assert name in said, name


# --- The script that predicts new rows --------------------------------------------------------


ALONE = "--without-study-rows"


def new_orders() -> pd.DataFrame:
    """The Study's orders as new ones, with no Target."""
    return raw_tables()["orders"].drop(columns=TARGET)


def saved_models_of(explored: Explored) -> dict[str, dict[str, object]]:
    """The Model card of each model whose weights the run saved."""
    return {model: card for model, card in explored.cards().items() if "weight_files" in card}


@pytest.fixture(scope="module")
def predicted_all(walk: Explored, tmp_path_factory: pytest.TempPathFactory
                  ) -> dict[str, pd.DataFrame]:
    """What every predicting script of the walk gave of all the orders, by its model, with no
    file of the other datasets given."""
    folder = tmp_path_factory.mktemp("predicted")
    new_orders().to_csv(folder / "new.csv", index=False)
    scripts = predicting_scripts_of(walk)
    left = predicted_by_each([[script, folder / "new.csv", folder / f"{model}.csv"]
                              for model, script in scripts.items()], folder)
    assert [ran.printed for ran in left if ran.table is None] == []
    return {model: ran.table for model, ran in zip(scripts, left, strict=True)}


def predicts_all(explored: Explored) -> Path:
    """The script that predicts with a model that reads a column of every linked dataset, and a
    value where one is missing."""
    names = joined_names_of(explored)
    for model in sorted(saved_models_of(explored)):
        reads = {names.get(name) for name in names_read_by(explored, model)}
        if model.startswith(f"{TARGET}-random_forest-") and reads >= set(LINKED):
            script = predicting_scripts_of(explored).get(model)
            assert script is not None, f"The packet has no script that predicts with {model}."
            return script
    raise AssertionError("No saved forest reads a column of every linked dataset.")


def model_predicted_by(script: Path) -> str:
    return model_of_script(script)


def assert_as_published(explored: Explored, model: str, table: pd.DataFrame) -> None:
    """`table`, one row for each of the Study's orders in their order, holds what the run
    published of those it held back: the predictions and their intervals."""
    card = explored.cards()[model]
    expected = published_predictions_of(explored.run_folder, card)
    assert "prediction_interval_low" in expected and len(expected) > 100
    rows = raw_rows_of(explored.run_folder, card, expected.index)
    assert_it_predicts(table.iloc[rows], expected, model)


def given(files: dict[str, Path]) -> list[str]:
    """The arguments that name each dataset's file."""
    return [f"{dataset}={path}" for dataset, path in files.items()]


def renamed_files(folder: Path) -> tuple[pd.DataFrame, dict[str, Path]]:
    """The Study's orders as new ones whose orders and sites the Study never held, and a file of
    each linked dataset with those names too. So each new order must get what the one it is
    made from got, and can get it only from the files given."""
    tables = raw_tables()
    orders = new_orders()
    is_named = orders["order_id"] != ""
    orders.loc[is_named, "order_id"] = "N" + orders.loc[is_named, "order_id"]
    orders["site"] = "new " + orders["site"]
    folder.mkdir()
    files = {}
    for dataset, source in LINKED.items():
        table = tables[Path(source).stem]
        for name, start in (("order_id", "N"), ("site", "new ")):
            if name in table:
                table[name] = start + table[name]
        files[dataset] = folder / f"newer {source}"
        table.to_csv(files[dataset], index=False)
    return orders, files


def assert_predicts_as_the_toolbox_without(walk: Explored, script: Path, missing: set[str],
                                           table: pd.DataFrame, folder: Path) -> None:
    """`table` holds what the Toolbox predicts of the same orders where every value joined from
    the datasets `missing` is missing: a fill, a level for missing, or no prediction."""
    card = walk.cards()[model_predicted_by(script)]
    names = joined_names_of(walk)
    new = with_joined_columns(walk.run_folder, card, new_orders())
    blank = [name for name in new if names.get(name) in missing]
    assert blank
    new[blank] = ""
    source = folder / "joined.csv"
    new.to_csv(source, index=False)
    written = []
    printed_by(lambda: written.append(opened_run(walk.study_folder, "models").model(
        card["target"], card["model"], card["predictor_set"]).predict(source)))
    ends = ["prediction", "prediction_interval_low", "prediction_interval_high"]
    expected = table_at(written[0])[ends].replace("", "nan").astype(float)
    assert_it_predicts(table, expected, str(missing))


def test_every_saved_model_predicts_with_the_study_s_rows_as_the_run_did(
        walk: Explored, predicted_all: dict[str, pd.DataFrame]) -> None:
    saved = saved_models_of(walk)
    read = {name for model in saved for name in names_read_by(walk, model)}
    assert set(joined_names_of(walk)) & read
    assert sorted(set(saved) - set(predicted_all)) == [], "They have no predicting script."
    for model in saved:
        assert_as_published(walk, model, predicted_all[model])


@pytest.mark.parametrize("more", [[], [ALONE]], ids=["and the Study's rows", "alone"])
def test_new_orders_read_the_files_given_by_the_one_rule(walk: Explored, tmp_path: Path,
                                                         more: list[str]) -> None:
    """The files hold rows after a cutoff, at it, on its own day and with no time, trial bakes
    the Cleaning script takes out, and copies of a row."""
    script = predicts_all(walk)
    orders, files = renamed_files(tmp_path / "files")
    left = finished_predicting(script, orders, tmp_path / "away", *given(files), *more)
    assert_as_published(walk, model_predicted_by(script), left.table)
    for dataset in LINKED:
        assert re.search(rf"\b[\d,]+ of {ROWS} rows read at least one row of {dataset}",
                         left.printed), left.printed
    # D33: a date with no hour can't say which came first.
    assert says(left.printed, STAFFING, "own day"), left.printed


@pytest.mark.parametrize("more", [[], [ALONE]], ids=["and the Study's rows", "alone"])
def test_a_given_row_the_study_has_too_counts_once(walk: Explored, tmp_path: Path,
                                                   more: list[str]) -> None:
    script = predicts_all(walk)
    files = {dataset: walk.study_folder / "raw" / source for dataset, source in LINKED.items()}
    left = finished_predicting(script, new_orders(), tmp_path / "away", *given(files), *more)
    assert_as_published(walk, model_predicted_by(script), left.table)


def test_every_model_counts_a_given_row_the_study_has_too_once(walk: Explored, tmp_path: Path
                                                               ) -> None:
    """The counts and means of the bakes among them, each summary's own model."""
    names = joined_names_of(walk)
    scripts = {model: script for model, script in predicting_scripts_of(walk).items()
               if BAKES in {names.get(name) for name in names_read_by(walk, model)}}
    assert scripts, "No script that predicts reads the bakes."
    new_orders().to_csv(tmp_path / "new.csv", index=False)
    bakes = given({BAKES: walk.study_folder / "raw" / LINKED[BAKES]})
    left = predicted_by_each([[script, tmp_path / "new.csv", tmp_path / f"{model}.csv", *bakes]
                              for model, script in scripts.items()], tmp_path / "away")
    for model, ran in zip(scripts, left, strict=True):
        assert ran.table is not None, ran.printed
        assert_as_published(walk, model, ran.table)


def test_a_given_row_of_a_fixed_dataset_takes_the_place_of_the_study_s(walk: Explored,
                                                                       tmp_path: Path) -> None:
    script = predicts_all(walk)
    sites = raw_tables()["sites"]
    sites["crew"] = sites["crew"].to_numpy()[::-1]
    sites.to_csv(tmp_path / "newer.csv", index=False)
    changed = given({SITES: tmp_path / "newer.csv"})
    bakes_and_staff = given({dataset: walk.study_folder / "raw" / LINKED[dataset]
                             for dataset in (BAKES, STAFFING)})
    both = finished_predicting(script, new_orders(), tmp_path / "both", *changed)
    alone = finished_predicting(script, new_orders(), tmp_path / "alone", *changed,
                                *bakes_and_staff, ALONE)
    plain = finished_predicting(script, new_orders(), tmp_path / "plain")
    assert both.table["prediction"].tolist() == alone.table["prediction"].tolist()
    assert both.table["prediction"].tolist() != plain.table["prediction"].tolist()


def test_a_dataset_with_no_file_given_is_read_from_the_study_and_said_to_be(
        walk: Explored, tmp_path: Path) -> None:
    script = predicts_all(walk)
    sites = given({SITES: walk.study_folder / "raw" / LINKED[SITES]})
    left = finished_predicting(script, new_orders(), tmp_path / "away", *sites)
    for dataset in (BAKES, STAFFING):
        assert says(left.printed, "wasn't given", dataset, "Study"), left.printed
    assert not says(left.printed, "wasn't given", SITES)


def test_new_orders_with_no_row_in_the_study_say_which_dataset_has_none(walk: Explored,
                                                                        tmp_path: Path) -> None:
    script = predicts_all(walk)
    orders, _ = renamed_files(tmp_path / "files")
    left = finished_predicting(script, orders, tmp_path / "away")
    for dataset in LINKED:
        assert all(dataset in reason for reason in left.table[UNUSUAL]), dataset
        assert says(left.printed, f"{ROWS} rows", dataset), left.printed
    assert set(left.table[OUTSIDE]) == {"yes"}
    assert_predicts_as_the_toolbox_without(walk, script, set(LINKED), left.table, tmp_path)


def test_a_row_whose_joined_values_are_all_there_is_told_nothing(
        walk: Explored, predicted_all: dict[str, pd.DataFrame]) -> None:
    """Rows of the run itself, so none is outside by a joined column alone."""
    table = predicted_all[model_predicted_by(predicts_all(walk))]
    inside = table[UNUSUAL] == ""
    assert inside.sum() > ROWS // 4
    assert set(table.loc[inside, OUTSIDE]) == {"no"}


@pytest.mark.parametrize("spoil", UNUSABLE, ids=lambda spoil: spoil.__name__)
def test_a_linked_dataset_s_rows_come_from_its_clean_dataset_where_its_raw_data_can_t_be_used(
        explored: Explored, tmp_path: Path, spoil: Callable[[Path], None]) -> None:
    script = predicts_all(explored)
    spoil(explored.study_folder / "raw" / LINKED[BAKES])
    left = finished_predicting(script, new_orders(), tmp_path / "away")
    assert_as_published(explored, model_predicted_by(script), left.table)
    assert LINKED[BAKES] in left.printed
    assert says(left.printed, "Clean dataset", BAKES), left.printed


@pytest.mark.parametrize("dataset", LINKED)
def test_with_no_rows_of_a_linked_dataset_anywhere_its_values_are_missing(
        walk: Explored, explored: Explored, tmp_path: Path, dataset: str) -> None:
    script = predicts_all(explored)
    (explored.study_folder / "raw" / LINKED[dataset]).unlink()
    shutil.rmtree(explored.study_folder / dataset)
    left = finished_predicting(script, new_orders(), tmp_path / "away")
    assert LINKED[dataset] in left.printed
    assert says(left.printed, f"{ROWS} rows", dataset), left.printed
    assert all(dataset in reason for reason in left.table[UNUSUAL])
    assert_predicts_as_the_toolbox_without(walk, script, {dataset}, left.table, tmp_path)


def test_with_every_file_given_it_needs_none_of_the_study_s_data(
        walk: Explored, explored: Explored, tmp_path: Path) -> None:
    """Its files are the ones named at its top, in the folder it is run in. What the run
    published is read from the walk, which still has the data."""
    script = predicts_all(explored)
    shutil.rmtree(explored.study_folder / "raw")
    for dataset in (ORDERS, *LINKED):
        shutil.rmtree(explored.study_folder / dataset)
    folder = tmp_path / "away"
    orders, files = renamed_files(folder)
    settings = top_level_texts_of(script)
    orders.to_csv(folder / settings["NEW_ROWS"], index=False)
    for dataset, name in linked_rows_named_in(script).items():
        files[dataset].rename(folder / name)
    printed = printed_by_its_top(script, folder)
    assert (folder / settings["PREDICTIONS"]).is_file(), printed
    assert_as_published(walk, model_predicted_by(script),
                        table_at(folder / settings["PREDICTIONS"]))


def orders_of_their_own(folder: Path) -> tuple[pd.DataFrame, dict[str, Path]]:
    """Some orders that have both times, each at a site of its own, and a file of each linked
    dataset with none of an order's rows from after its cutoff."""
    tables, orders = raw_tables(), new_orders()
    is_whole = (orders[["order_id", "shipped", "promised"]] != "").all(axis=1)
    orders = orders[is_whole].iloc[::20].reset_index(drop=True)
    cutoffs = np.minimum(pd.to_datetime(orders["shipped"]), pd.to_datetime(orders["promised"]))
    own = orders[["order_id", "site"]].assign(cutoff=cutoffs, own_site=[
        f"site {place}" for place in range(len(orders))])
    bakes = tables["bakes"].merge(own.drop(columns="site"), on="order_id")
    staffing = tables["staffing"].merge(own.drop(columns="order_id"), on="site")
    sites = tables["sites"].merge(own.drop(columns="order_id"), on="site")
    known = {BAKES: bakes[pd.to_datetime(bakes["baked_at"]) < bakes["cutoff"]],
             STAFFING: staffing[pd.to_datetime(staffing["worked_on"]) < staffing["cutoff"]],
             SITES: sites}
    folder.mkdir()
    files = {}
    for dataset, table in known.items():
        files[dataset] = folder / f"{dataset}.csv"
        if "site" in table:
            table = table.assign(site=table["own_site"])
        table[list(tables[Path(LINKED[dataset]).stem])].to_csv(files[dataset], index=False)
    return orders.assign(site=own["own_site"]), files


def test_a_row_that_loses_its_outcome_time_gets_the_same_prediction(walk: Explored,
                                                                    tmp_path: Path) -> None:
    """An order that hasn't shipped reads all that is known, which is what it would read by the
    rule where nothing in the files comes after its cutoff."""
    script = predicts_all(walk)
    orders, files = orders_of_their_own(tmp_path / "files")
    ways = {"as it was": orders, "not shipped": orders.assign(shipped=""),
            "no time": orders.assign(shipped="", promised=""),
            "half": orders.assign(shipped=orders["shipped"].where(orders.index % 2 == 0, "")),
            "no column": orders.drop(columns=["shipped", "promised"])}
    left = {way: finished_predicting(script, new, tmp_path / way, *given(files), ALONE)
            for way, new in ways.items()}
    before = left["as it was"].table
    assert (before["prediction"] != "").all() and before["prediction"].nunique() > 10
    added = list(before)[len(orders.columns):]
    for way, ran in left.items():
        assert ran.table[added].to_numpy().tolist() == before[added].to_numpy().tolist(), way
    for dataset in (BAKES, STAFFING):
        assert says(left["no time"].printed, f"{len(orders)} of {len(orders)} rows",
                    "no shipped yet")
        assert says(left["no time"].printed, dataset, "known by now"), left["no time"].printed
        assert says(left["not shipped"].printed, dataset, "known before that")
    assert "no shipped yet" not in left["as it was"].printed


def test_as_of_a_time_before_every_row_nothing_dated_is_read(explored: Explored, tmp_path: Path
                                                             ) -> None:
    script = predicts_all(explored)
    text = script.read_text(encoding="utf-8")
    assert text.count('AS_OF = ""') == 1
    script.write_text(text.replace('AS_OF = ""', 'AS_OF = "2024-12-31"'), encoding="utf-8")
    left = finished_predicting(script, new_orders(), tmp_path / "away")
    for dataset in (BAKES, STAFFING):
        assert says(left.printed, f"0 of {ROWS} rows read at least one row of {dataset}")
    assert set(left.table[OUTSIDE]) == {"yes"}
    script.write_text(text.replace('AS_OF = ""', 'AS_OF = "last week"'), encoding="utf-8")
    assert "AS_OF" in predicted(script, new_orders(), tmp_path / "wrong").printed


@pytest.mark.parametrize("wrong", ["bakes=newer.csv", "clean-bake-1=newer.csv", "gone.csv"])
def test_a_wrong_name_in_the_command_stops_it_and_nothing_is_predicted(
        walk: Explored, tmp_path: Path, wrong: str) -> None:
    asked = f"{BAKES}={wrong}" if wrong == "gone.csv" else wrong
    left = predicted(predicts_all(walk), new_orders(), tmp_path / "away", asked)
    assert left.table is None
    assert "Nothing was predicted" in left.printed and wrong in left.printed
    assert BAKES in left.printed


def without_the_trays(path: Path) -> str:
    table_at(path).drop(columns="trays").to_csv(path, index=False)
    return "trays"


def with_a_header_alone(path: Path) -> str:
    table_at(path).iloc[:0].to_csv(path, index=False)
    return path.name


@pytest.mark.parametrize("spoil", [without_the_trays, with_a_header_alone])
def test_a_given_file_that_lacks_something_is_a_warning(
        walk: Explored, tmp_path: Path, spoil: Callable[[Path], str]) -> None:
    script = predicts_all(walk)
    _, files = renamed_files(tmp_path / "files")
    missing = spoil(files[BAKES])
    left = finished_predicting(script, new_orders(), tmp_path / "away",
                               *given({BAKES: files[BAKES]}))
    assert missing in left.printed
    # None of the file's orders is among these, so they read the Study's bakes as before.
    assert_as_published(walk, model_predicted_by(script), left.table)


def linked_rows_named_in(script: Path) -> dict[str, str]:
    """The script's `LINKED_ROWS`, the file of each linked dataset it looks for."""
    (named,) = [ast.literal_eval(node.value)
                for node in ast.parse(script.read_text(encoding="utf-8")).body
                if isinstance(node, ast.Assign) and node.targets[0].id == "LINKED_ROWS"]
    return named


def test_the_script_opens_with_the_files_it_needs_of_each_dataset(walk: Explored) -> None:
    script = predicts_all(walk)
    text = script.read_text(encoding="utf-8")
    body = ast.parse(text).body
    named = {node.targets[0].id: node.lineno for node in body if isinstance(node, ast.Assign)}
    (first,) = [node.lineno for node in body
                if isinstance(node, ast.FunctionDef) and node.name == "predict"]
    assert max(named[name] for name in ("NEW_ROWS", "PREDICTIONS", "LINKED_ROWS",
                                        "ADD_STUDY_ROWS")) < first
    files = linked_rows_named_in(script)
    assert set(files) == set(LINKED)
    assert len({*files.values()}) == len(LINKED)
    opening = " ".join(ast.get_docstring(ast.parse(text)).split())
    for dataset in LINKED:
        assert dataset in opening
    assert f"{BAKES}=" in opening and ALONE in opening
    assert "AS_OF" in named and named["AS_OF"] < first
    for told in (opening, (walk.packet / "README.md").read_text(encoding="utf-8")):
        for name in ("shipped", "promised", "baked_at", "worked_on", "AS_OF"):
            assert name in told


def test_a_model_that_reads_no_other_dataset_asks_for_none(walk: Explored) -> None:
    (baseline,) = [script for model, script in predicting_scripts_of(walk).items()
                   if "baseline" in model]
    text = baseline.read_text(encoding="utf-8")
    assert "LINKED_ROWS" not in text
    for dataset in LINKED:
        assert dataset not in text
    # Another model of the run does.
    assert "LINKED_ROWS" in predicts_all(walk).read_text(encoding="utf-8")


def test_the_packet_says_how_to_give_the_other_datasets_newer_rows(walk: Explored) -> None:
    readme = (walk.packet / "README.md").read_text(encoding="utf-8")
    assert "no predicting script" not in readme
    assert "has no script that predicts new rows" not in readme
    assert re.search(r"python predict/\S+-predict\.py new_rows\S* \S+ .*clean-\w+-1=", readme)
    assert ALONE in readme
    # A row of the cutoff's own day is read where nothing shows which came first.
    words = " ".join(readme.split())
    assert "or on the cutoff's own day where either time has no hour" in words
    assert "or on that day where either time has no hour" in words


def test_the_recipe_and_the_script_hold_no_key_of_a_linked_row(walk: Explored) -> None:
    script = predicts_all(walk)
    keys = {key for key in raw_tables()["orders"]["order_id"] if key}
    for path in (script, script.with_suffix(".json")):
        held = set(re.findall(r"\bA\d{5}\b", path.read_text(encoding="utf-8")))
        assert not held & keys, path.name


# --- How it grows -----------------------------------------------------------------------------


# How many of the other dataset's rows there are to each row.
LINKED_TO_EACH = 4
BYTES_A_ROW = 400


def joining_job(rows: int, numbers: int) -> Callable[[], None]:
    """A job that adds the last value and every summary of `numbers` columns of another dataset
    to `rows` rows, two keys to every four rows."""
    rng = np.random.default_rng(11)
    start = np.datetime64("2025-01-01T00:00:00", "s")
    keys = [f"A{number:07d}" for number in range(rows // 2)]

    def keys_and_times_of(count: int, time: str) -> dict[str, pd.Series]:
        codes = rng.integers(0, len(keys), count)
        return {"order_id": pd.Series(pd.Categorical.from_codes(codes, keys)),
                time: pd.Series(start + rng.integers(0, 10**7, count))}

    columns = keys_and_times_of(rows, "shipped")
    linked = keys_and_times_of(LINKED_TO_EACH * rows, "baked_at")
    names = [f"heat_{number}" for number in range(numbers)]
    linked |= {name: pd.Series(rng.normal(0, 1, LINKED_TO_EACH * rows)) for name in names}
    summaries = {f"{kind}_{name}": {"kind": kind, "column": name}
                 for name in names for kind in links.NUMBER_SUMMARIES}

    def job() -> None:
        made = dict(columns)
        replay_functions.add_linked_columns(
            made, linked, dataset=BAKES, keys=["order_id"], known_at="baked_at",
            outcome_time="shipped", rows_that_read=0, summaries=summaries,
            last_values={name: f"last_{name}" for name in names})
        assert made["last_heat_0"].notna().any()

    return job


@pytest.mark.scaling
def test_reading_another_dataset_onto_the_rows_scales_with_the_rows() -> None:
    """Both datasets grow. The keys' texts are matched, and the rows sorted and looked up, in
    the order they lie in memory, since reads that jump about slow down once the rows outgrow
    the processor's cache. The sizes are timed in turn, as a job that sorts asks for."""
    scaling.check_time_scales(lambda rows: joining_job(rows, 1), scaling.ROWS, turns=12)


@pytest.mark.scaling
def test_reading_another_dataset_onto_the_rows_scales_with_its_columns() -> None:
    """Each column read gives a last value and three summaries."""
    scaling.check_time_scales(lambda numbers: joining_job(50_000, numbers), (8, 16))


@pytest.mark.scaling
def test_the_memory_of_reading_another_dataset_grows_with_the_rows_and_columns_alone() -> None:
    scaling.check_peak_grows_at_most(lambda rows: joining_job(rows, 1), scaling.ROWS,
                                     bytes_each=BYTES_A_ROW)
    # A column keeps its last value and three summaries, 8 bytes each to a row.
    scaling.check_peak_grows_at_most(lambda numbers: joining_job(50_000, numbers), (8, 16),
                                     bytes_each=50_000 * 8 * 4 * 5 // 4)
