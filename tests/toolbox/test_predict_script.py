"""The script that predicts new rows from a saved model, without the Toolbox (0.6 build ticket
26).

For each model whose weights an explore run saved, the run leaves in its Data packet's `predict`
folder `<model>-predict.py`, its functions file and `<model>-predict.json`, the recipe both were
built from.

- `predict_script.write_predict_script(recipe)` writes the two files beside the recipe at the
  path `recipe`, from that file alone, and returns their paths.
- The **script** opens with `NEW_ROWS`, the file to read, and `PREDICTIONS`, the file to write,
  each taken from the folder it is run in. `python <script> <new rows> <predictions> <study>`
  names them, and the Study's folder, in their place; each argument may be left out from the
  end. The script of a model that reads other datasets opens with two more names, and takes two
  more arguments in any place, which `test_replay_joined.py` describes. `predict` is its first
  function. The one module it imports whose name ends in
  `_functions` is its functions file.
- The **weights** are the saved model's `.npz` and `.json` files, found beside the script or in
  the run's `models` folder.
- The **predictions** are the new file's own columns, rows and order, then `prediction` for a
  number, with `prediction_interval_low` and `prediction_interval_high`, or `chance_<class>` for
  each class, or `share_without_event_<days>_days`, as `FittedModel.predict` names them. An
  interval's level follows it, as `prediction_interval_level`. Then `outside_training`, yes
  where a column is outside what the Training rows held, and `check_this_row`, what to know
  about the row, empty where there is nothing. A date is never outside by itself: what the model
  reads of it is, such as its week. How many rows are later than Training's last date, and by
  how much, is printed once.
- What is unusual is printed too, with its number of rows. Where nothing can be predicted, the
  script says why in plain words and writes no file.

What the script must give is what the run itself predicted for the rows it held back, or what
`FittedModel.predict` gives for the same new file. The scripts run in a Python that refuses to
import the Toolbox.
"""

from __future__ import annotations

import ast
import csv
import dataclasses
import json
import re
import shutil
from collections.abc import Callable, Iterable
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scaling

import eda_helper as eh
from eda_helper import comparing, predictions, suite_models
from eda_helper.artifacts import artifact_id_of
from eda_helper.clean_dataset import CleanOrigin, open_clean_dataset
from eda_helper.conformal import QuantileEnds
from eda_helper.guide import entries_of
from eda_helper.model_cards import model_id_of
from eda_helper.replay_recipe import ReplayedModel
from eda_helper.report_history import published_generation
from eda_helper.steps_explore import MODELS_PROFILE
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_explore_run, opened_run, printed_by)
from replayed_visits import decided
from report_checks import file_names_in, links
from test_replay_script import fresh_python
from test_run_plan import write_clean_dataset

ROWS = 1_500
CUSTOMERS = 90
RAW_FILE = "orders.csv"
# `fuel_cost` alone reads what a customer's earlier orders held, and its site's amounts.
TARGETS = {"order_value": ["site", "priority", "distance_km", "weight_kg"],
           "late": ["site", "priority", "distance_km", "weight_kg"],
           "fuel_cost": ["amount", "distance_km"]}
VALUE_TREE, VALUE_LINE = "order_value-shallow_tree-full", "order_value-ols-full"
LATE, FUEL = "late-logit-full", "fuel_cost-ols-full"
HISTORY = "amount_lag"
ADDED_FOR = {"order_value": ["prediction", "prediction_interval_low",
                             "prediction_interval_high"],
             "late": ["chance_no", "chance_yes"],
             "fuel_cost": ["prediction", "prediction_interval_low",
                           "prediction_interval_high"]}
UNUSUAL, OUTSIDE = "check_this_row", "outside_training"
# How far a prediction, or an interval's end, may be from the run's, relative to it.
TOLERANCE = 1e-9
WEIGHTS = (".npz", ".json")

# Runs each script of the jobs file it is given as `python <script> <arguments>` does, in a
# Python with no Toolbox, and writes what each printed to `printed.json`.
PREDICT_EACH = '''
import contextlib
import io
import json
import runpy
import sys
import traceback
from pathlib import Path


class NoToolbox:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] == "eda_helper":
            raise ImportError("The Toolbox is not on this computer")
        return None


sys.meta_path.insert(0, NoToolbox())
printed = []
for job in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")):
    text = io.StringIO()
    sys.argv = job
    # As `python <script>` does, so the script finds the file beside it.
    sys.path[0] = str(Path(job[0]).parent)
    with contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
        try:
            runpy.run_path(job[0], run_name="__main__")
        except SystemExit as stopped:
            if isinstance(stopped.code, str):
                print(stopped.code)
        except Exception:
            traceback.print_exc()
    printed.append(text.getvalue())
Path("printed.json").write_text(json.dumps(printed), encoding="utf-8")
'''


def orders() -> pd.DataFrame:
    """Synthetic orders as Raw data, every value a string. Each Target depends on each of its
    Predictors, and the fuel's cost on the customer's last amount too."""
    rng = np.random.default_rng(26)
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(
        np.sort(rng.integers(0, 365, ROWS)), "D")
    site = rng.choice(["Łódź", "north", "east"], ROWS, p=[0.5, 0.3, 0.2])
    priority = rng.choice(["Low", "Medium", "High"], ROWS)
    distance, weight = rng.normal(50, 9, ROWS), rng.normal(10, 2, ROWS)
    amount = rng.normal(300, 60, ROWS)
    customer = rng.integers(0, CUSTOMERS, ROWS)
    last = pd.Series(amount).groupby(customer).shift().fillna(300).to_numpy()
    value = (200 + 2 * distance + 30 * (site == "north") + 25 * (priority == "High")
             + 4 * weight + rng.normal(0, 12, ROWS))
    chance = 1 / (1 + np.exp(-((distance - 50) / 9 + (site == "north") + (weight - 10) / 2)))
    fuel = 20 + 0.1 * amount + 0.2 * last + distance + rng.normal(0, 5, ROWS)
    raw = pd.DataFrame({
        "order_id": [f"{number:05d}" for number in range(ROWS)],
        "customer_id": [f"C{number:03d}" for number in customer],
        "order_date": days.strftime("%Y-%m-%d"),
        "site": site,
        "priority": priority,
        "distance_km": np.round(distance, 3).astype(str),
        "weight_kg": np.round(weight, 3).astype(str),
        "amount": np.round(amount, 2).astype(str),
        "order_value": np.round(value, 2).astype(str),
        "late": np.where(rng.random(ROWS) < chance, "yes", "no"),
        "fuel_cost": np.round(fuel, 2).astype(str),
    }, dtype=object)
    raw.loc[::43, "distance_km"] = ""
    return raw


def new_orders(count: int = 6) -> pd.DataFrame:
    """The first orders, all their values there, as new ones: with no Target."""
    raw = orders()
    whole = raw[raw["distance_km"] != ""].iloc[:count]
    return whole.drop(columns=list(TARGETS)).reset_index(drop=True)


@dataclasses.dataclass(frozen=True)
class Explored:
    """A Study's folder and the folder of its explore run."""

    study_folder: Path
    run_folder: Path

    def script(self, model: str, packet: Path | None = None) -> Path:
        """The script of `model` that predicts, in the run's Data packet or in `packet`."""
        packet = packet or self.run_folder / "packet"
        name = file_names_in(self.run_folder / "packet")[model]
        return packet / "predict" / f"{name}-predict.py"

    def card(self, model: str) -> dict[str, object]:
        """The Model card of `model`."""
        path = self.run_folder / "packet" / "model-card" / f"{model}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def weights(self, model: str) -> list[Path]:
        """The two files of the weights of `model`."""
        return weights_of(self.run_folder, self.card(model))


def weights_of(run_folder: Path, card: dict[str, object]) -> list[Path]:
    """The two files of the weights of the model of `card`."""
    saved = run_folder / "models" / predictions.model_path_of(
        card["target"], card["model"], card["predictor_set"], card["number"])
    return [saved.with_suffix(ending) for ending in WEIGHTS]


@pytest.fixture(scope="module")
def small_walk(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The small Study, prepared, then explored with its real Report. No test changes it."""
    folder = tmp_path_factory.mktemp("predict") / "study"
    study = eh.new_study(folder)
    orders().to_csv(folder / "raw" / RAW_FILE, index=False)
    printed_by(lambda: study.new_run("prepare", "first-look"))

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = [RAW_FILE]
        content["split"] |= {"date_column": "order_date", "unit_key": "customer_id"}
        content["decisions"] |= {proposal: decided("reject") for proposal in (
            "unit_key:order_id", "repeated_unit_key:customer_id")}

    edit_run_file(folder / "run-prepare-first-look-1", name_the_data)
    go_to_the_end(opened_run(folder, "first-look"), decide_warned)
    run_folder = planned_run(folder)
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    return Explored(study_folder=folder, run_folder=run_folder)


def planned_run(folder: Path) -> Path:
    """The folder of a new explore run of the prepared Study in `folder`, its Run file filled in
    and nothing run."""
    run = new_explore_run(folder, TARGETS, slug="models")

    def plan(content: dict[str, object]) -> None:
        narrowed_run_file(content, ["ols", "shallow_tree", "logit"])
        content["columns"]["fills"] = {"distance_km": "median", HISTORY: "median"}
        content["columns"]["features"] |= {"lags": ["amount"]}
        for name in ("site", "priority", "distance_km", "weight_kg", "amount"):
            for target, offered in TARGETS.items():
                # A lag goes to each Target that doesn't leave its column out.
                content["decisions"][f"leave_out:{target}:{name}"] = decided(
                    "reject" if name in offered else "accept")

    edit_run_file(run._folder, plan)
    return run._folder


@pytest.fixture
def explored(small_walk: Explored, tmp_path: Path) -> Explored:
    """A copy of `small_walk` for one test to change."""
    folder = tmp_path / "study"
    shutil.copytree(small_walk.study_folder, folder)
    return Explored(study_folder=folder, run_folder=folder / small_walk.run_folder.name)


def functions_file_of(script: Path) -> Path:
    """The functions file of the predicting script at `script`, the one it imports."""
    (name,) = {node.module for node in ast.parse(script.read_text(encoding="utf-8")).body
               if isinstance(node, ast.ImportFrom) and node.module.endswith("_functions")}
    return script.with_name(f"{name}.py")


@dataclasses.dataclass(frozen=True)
class Predicted:
    """What a script left: its predictions, each cell as text, if it wrote any, and all it
    printed, on one line."""

    table: pd.DataFrame | None
    printed: str


def table_at(path: Path) -> pd.DataFrame:
    """The CSV file at `path`, each cell as text."""
    with path.open(encoding="utf-8", newline="") as opened:
        header, *rows = csv.reader(opened)
    return pd.DataFrame(rows, columns=header, dtype=object)


def predicted_by_each(jobs: list[list[Path | str]], folder: Path) -> list[Predicted]:
    """What each of `jobs`, a script, its new rows, its predictions and any more arguments,
    left, run one after another in a Python that starts in `folder` with no Toolbox."""
    for script, *_ in jobs:
        assert script.is_file(), f"The packet has no script {script.name}."
    folder.mkdir(exist_ok=True)
    listed = folder / "jobs.json"
    listed.write_text(json.dumps([[str(part) for part in job] for job in jobs]),
                      encoding="utf-8")
    ran = fresh_python(PREDICT_EACH, [str(listed)], folder)
    assert ran.returncode == 0, ran.stderr
    printed = json.loads((folder / "printed.json").read_text(encoding="utf-8"))
    left = []
    for (script, _, written, *_), text in zip(jobs, printed, strict=True):
        assert "Traceback" not in text, f"{script.name}: {text}"
        left.append(Predicted(table=table_at(written) if written.is_file() else None,
                              printed=" ".join(text.split())))
    return left


def predicted(script: Path, new: pd.DataFrame | bytes, folder: Path, *more: Path | str
              ) -> Predicted:
    """What the script at `script` left of the `new` rows, a table or a file's bytes, written to
    `new.csv` in the new folder `folder`; `more` are the arguments after the two files."""
    folder.mkdir()
    source = folder / "new.csv"
    if isinstance(new, bytes):
        source.write_bytes(new)
    else:
        new.to_csv(source, index=False)
    (left,) = predicted_by_each([[script, source, folder / "out.csv", *more]], folder)
    return left


def finished(script: Path, new: pd.DataFrame, folder: Path, *more: Path | str) -> Predicted:
    """`predicted`, for a script that must write its predictions, with each row and column of
    the `new` file as it was, in its order."""
    left = predicted(script, new, folder, *more)
    assert left.table is not None, left.printed
    kept = left.table[list(new)]
    assert list(left.table)[:len(new.columns)] == list(new)
    assert kept.to_numpy().tolist() == new.fillna("").to_numpy().tolist()
    return left


def numbers_of(table: pd.DataFrame, names: Iterable[str]) -> np.ndarray:
    """The columns `names` of `table` as numbers, missing where a cell is empty."""
    return table[list(names)].replace("", "nan").to_numpy(dtype=float)


def says(text: str, *parts: str) -> bool:
    """Whether one sentence, or line's worth, of `text` holds each of `parts`."""
    return any(all(part in sentence for part in parts)
               for sentence in re.split(r"(?<=[.:;])\s", text))


def published_predictions_of(run_folder: Path, card: dict[str, object]) -> pd.DataFrame:
    """What the run predicted for each row it held back from the model of `card`, by the row's
    place in the Clean dataset: a number, with its interval's two ends where the run calibrated
    one, or the chance of each class."""
    # `Run.model` opens no model that reads a lag, or a list the search chose.
    _, fit = predictions._card_and_fit_of(run_folder, card["target"], card["model"],
                                          card["predictor_set"])
    rows = predictions.read_model_rows(run_folder, card)
    positions = np.flatnonzero(np.isin(rows.part, [suite_models.VALIDATION,
                                                   suite_models.CONFIRMATION]))
    expected = suite_models.predictions_of(fit, rows, positions)
    if rows.target_type == "boolean":
        expected = np.column_stack((1 - expected, expected))
    names = predictions._prediction_columns(rows)
    table = pd.DataFrame(np.reshape(expected, (len(positions), len(names))), index=positions,
                         columns=names)
    calibrated = predictions._calibrated_of(card)
    if names != ["prediction"] or calibrated is None:
        return table
    ends = grouping = None
    if calibrated.known:
        # A category with widths of its own gives each row that of its level.
        held = open_clean_dataset(run_folder.parent / str(card["dataset"]),
                                  list(calibrated.known))
        grouping = pd.DataFrame({
            name: predictions._level_labels_of(column.iloc[positions]).to_numpy()
            for name, column in held.items()})
    if predictions._uses_quantile_ends(card):
        ends = kept_quantile_ends_of(run_folder, card, rows).predict(rows, positions)
    found = calibrated.calibration.intervals(table["prediction"].to_numpy(), grouping=grouping,
                                             quantile_ends=ends)
    return table.assign(prediction_interval_low=found["lower"].to_numpy(),
                        prediction_interval_high=found["upper"].to_numpy())


def raw_rows_of(run_folder: Path, card: dict[str, object], places: Iterable[int]) -> np.ndarray:
    """The Raw data row of each of `places` in the Clean dataset of the model of `card`."""
    rows = table_at(run_folder / "packet" / "rows.csv")
    if "clean_dataset" in rows:
        rows = rows[rows["clean_dataset"] == card["dataset"]]
    return rows["row"].astype(int).to_numpy()[list(places)]


def with_joined_columns(run_folder: Path, card: dict[str, object], new: pd.DataFrame
                        ) -> pd.DataFrame:
    """`new`, the Raw data of the dataset of the model of `card`, with each column the run
    joined to its rows, under the names `FittedModel.predict` asks for."""
    joined = {}
    start = str(card["dataset"]).removeprefix("clean-").rpartition("-")[0]
    for derived in run_folder.parent.glob(f"links-{start}-*"):
        for name, column in open_clean_dataset(derived).items():
            places = raw_rows_of(run_folder, card, range(len(column)))
            text = column.astype(object).where(column.notna(), "")
            joined[name] = pd.Series(text.to_numpy(), index=places).reindex(
                new.index, fill_value="")
    return new.assign(**joined)


def kept_quantile_ends_of(run_folder: Path, card: dict[str, object],
                          rows: suite_models.ModelRows) -> QuantileEnds:
    """The two lines the run kept of a skewed Target, which the interval of the model of `card`
    is measured from: the network's are its own. `rows` are the model's."""
    setup = predictions._read_packet_json(run_folder,
                                          artifact_id_of(MODELS_PROFILE, card["target"]))
    saved = setup["network_quantile_ends" if card["model"] == "bayesian_network"
                  else "quantile_ends"]
    return QuantileEnds(**{end: suite_models.quantile_model_of(
        f"quantile_{end}", rows, "full", pd.DataFrame({"coefficient": saved[end]}))
        for end in ("lower", "upper")})


def assert_it_predicts(table: pd.DataFrame, expected: pd.DataFrame, said: str = "") -> None:
    """The script's `table` holds the `expected` predictions, row by row."""
    np.testing.assert_allclose(numbers_of(table, expected), expected.to_numpy(dtype=float),
                               rtol=TOLERANCE, atol=1e-9, err_msg=said)


def by_the_toolbox(explored: Explored, model: str, new: pd.DataFrame, folder: Path
                   ) -> pd.DataFrame:
    """What `FittedModel.predict` gives for the `new` rows, each cell as text."""
    folder.mkdir()
    source = folder / "new.csv"
    new.to_csv(source, index=False)
    card = explored.card(model)
    written = []

    def predict() -> None:
        fitted = opened_run(explored.study_folder, explored.run_folder.name).model(
            card["target"], card["model"], card["predictor_set"])
        written.append(fitted.predict(source))

    printed_by(predict)
    return table_at(written[0])


def assert_as_the_toolbox_predicts(explored: Explored, model: str, table: pd.DataFrame,
                                   new: pd.DataFrame, folder: Path) -> None:
    """The script's `table` holds what the Toolbox predicts for the `new` rows."""
    names = ADDED_FOR[explored.card(model)["target"]]
    expected = by_the_toolbox(explored, model, new, folder)[names].replace("", "nan")
    assert_it_predicts(table, expected.astype(float), model)


# --- The rows the run held back, as if they were new ------------------------------------------


@pytest.mark.parametrize("model", [VALUE_TREE, VALUE_LINE, LATE, FUEL])
def test_the_held_back_rows_get_the_predictions_the_run_published(
        small_walk: Explored, tmp_path: Path, model: str) -> None:
    card = small_walk.card(model)
    expected = published_predictions_of(small_walk.run_folder, card)
    assert len(expected) > 100
    new = orders().drop(columns=card["target"]).iloc[expected.index].reset_index(drop=True)
    left = finished(small_walk.script(model), new, tmp_path / "away")
    names = ADDED_FOR[card["target"]]
    added = list(left.table)[len(new.columns):]
    assert added[:len(names)] == names
    assert added[-1] == UNUSUAL
    assert_it_predicts(left.table, expected)
    if model != FUEL:
        assert_as_the_toolbox_predicts(small_walk, model, left.table, new, tmp_path / "toolbox")


def test_an_interval_is_as_wide_as_the_run_calibrated_it(small_walk: Explored,
                                                         tmp_path: Path) -> None:
    """For the model the Toolbox itself can't predict a new file with."""
    card = small_walk.card(FUEL)
    (level,) = card["conformal"]["levels"]
    assert not level.get("quantile_ends")
    new, _ = fuel_rows_of(small_walk)
    left = finished(small_walk.script(FUEL), new, tmp_path / "away")
    middle, low, high = numbers_of(left.table, ADDED_FOR["fuel_cost"]).T
    np.testing.assert_allclose(high - middle, level["half_width"], rtol=TOLERANCE)
    np.testing.assert_allclose(middle - low, level["half_width"], rtol=TOLERANCE)


def test_the_published_report_s_packet_predicts_too(small_walk: Explored, tmp_path: Path
                                                    ) -> None:
    packet = published_generation(small_walk.run_folder) / "packet"
    new = new_orders()
    left = finished(small_walk.script(VALUE_LINE, packet), new, tmp_path / "away")
    assert_as_the_toolbox_predicts(small_walk, VALUE_LINE, left.table, new,
                                   tmp_path / "toolbox")


@pytest.mark.parametrize("model", [VALUE_TREE, LATE])
def test_it_predicts_in_a_folder_that_holds_only_its_files_the_weights_and_the_rows(
        small_walk: Explored, tmp_path: Path, model: str) -> None:
    new = new_orders()
    table = predicted_alone(small_walk.script(model), small_walk.weights(model), new,
                            tmp_path / "alone")
    for path in (tmp_path / "alone").iterdir():
        if path.suffix in (".py", ".json") and path.name not in ("jobs.json", "printed.json"):
            text = path.read_text(encoding="utf-8")
            assert small_walk.study_folder.parent.name not in text, path.name
    assert_as_the_toolbox_predicts(small_walk, model, table, new, tmp_path / "toolbox")


def predicted_alone(script: Path, weights: list[Path], new: pd.DataFrame, folder: Path
                    ) -> pd.DataFrame:
    """What the script at `script` predicts of the `new` rows in the new folder `folder`, which
    holds its two files, the `weights` and those rows alone, under the names at its top."""
    settings = top_level_texts_of(script)
    folder.mkdir()
    for path in (script, functions_file_of(script), *weights):
        shutil.copy(path, folder)
    new.to_csv(folder / settings["NEW_ROWS"], index=False)
    printed = printed_by_its_top(folder / script.name, folder)
    assert (folder / settings["PREDICTIONS"]).is_file(), printed
    return table_at(folder / settings["PREDICTIONS"])


def printed_by_its_top(script: Path, folder: Path) -> str:
    """What the script at `script` printed, run in `folder` with no argument, so that it reads
    and writes the files named at its top."""
    jobs = folder / "jobs.json"
    jobs.write_text(json.dumps([[str(script)]]), encoding="utf-8")
    ran = fresh_python(PREDICT_EACH, [str(jobs)], folder)
    assert ran.returncode == 0, ran.stderr
    (printed,) = json.loads((folder / "printed.json").read_text(encoding="utf-8"))
    return " ".join(printed.split())


# --- The script as it is read -----------------------------------------------------------------


def top_level_texts_of(script: Path) -> dict[str, str]:
    """Each text the script at `script` gives a name to outside its functions."""
    assert script.is_file(), f"The packet has no script {script.name}."
    return {node.targets[0].id: node.value.value
            for node in ast.parse(script.read_text(encoding="utf-8")).body
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)}


@pytest.mark.parametrize("model", [VALUE_TREE, VALUE_LINE, LATE, FUEL])
def test_the_script_opens_with_its_two_files_and_predict_and_never_fits(
        small_walk: Explored, model: str) -> None:
    script = small_walk.script(model)
    assert {"NEW_ROWS", "PREDICTIONS"} <= set(top_level_texts_of(script))
    text = script.read_text(encoding="utf-8")
    body = ast.parse(text).body
    functions = [node for node in body if isinstance(node, ast.FunctionDef)]
    assert functions[0].name == "predict"
    named = [node.lineno for node in body if isinstance(node, ast.Assign)
             and node.targets[0].id in ("NEW_ROWS", "PREDICTIONS")]
    assert max(named) < functions[0].lineno
    assert len(text.splitlines()) <= 150
    beside = functions_file_of(script)
    opening = " ".join(ast.get_docstring(ast.parse(text)).split())
    assert beside.name in opening
    for held in (text, beside.read_text(encoding="utf-8")):
        assert not re.search(r"\.fit\w*\(|\bdef fit_|\bfit_\w+\(", held)
        assert "eda_helper" not in held


def test_one_recipe_gives_the_same_bytes_from_that_file_alone(small_walk: Explored,
                                                              tmp_path: Path) -> None:
    from eda_helper import predict_script

    script = small_walk.script(VALUE_TREE)
    recipe = shutil.copy(script.with_suffix(".json"), tmp_path)
    built = predict_script.write_predict_script(Path(recipe))
    assert [path.name for path in built] == [script.name, functions_file_of(script).name]
    assert [path.read_bytes() for path in built] == [
        script.read_bytes(), functions_file_of(script).read_bytes()]


def test_the_recipe_and_the_script_hold_no_row_of_the_data(small_walk: Explored) -> None:
    script = small_walk.script(FUEL)
    assert script.is_file(), f"The packet has no script {script.name}."
    raw = orders()
    for path in (script, script.with_suffix(".json"), functions_file_of(script)):
        text = path.read_text(encoding="utf-8")
        for name in ("order_id", "customer_id"):
            assert not [value for value in raw[name].unique()
                        if f'"{value}"' in text or f"'{value}'" in text], (path.name, name)


# --- What Training never held, and what isn't there -------------------------------------------


@pytest.mark.parametrize("model", [VALUE_TREE, VALUE_LINE, LATE])
def test_a_new_level_is_treated_as_the_toolbox_treats_it_and_counted(
        small_walk: Explored, tmp_path: Path, model: str) -> None:
    new = new_orders()
    new.loc[[1, 4], "site"] = "Kraków"
    left = finished(small_walk.script(model), new, tmp_path / "away")
    assert_as_the_toolbox_predicts(small_walk, model, left.table, new, tmp_path / "toolbox")
    for place, reason in enumerate(left.table[UNUSUAL]):
        assert (("Kraków" in reason) and ("site" in reason)) == (place in (1, 4)), reason
    assert says(left.printed, "2 rows", "site"), left.printed


@pytest.mark.parametrize("model", [VALUE_TREE, LATE])
def test_a_missing_value_is_treated_as_the_toolbox_treats_it_and_counted(
        small_walk: Explored, tmp_path: Path, model: str) -> None:
    new = new_orders()
    new.loc[0, "distance_km"] = ""
    new.loc[[2, 3], "weight_kg"] = ""
    left = finished(small_walk.script(model), new, tmp_path / "away")
    assert_as_the_toolbox_predicts(small_walk, model, left.table, new, tmp_path / "toolbox")
    # The run filled the distance's missing values, so a new one is filled as they were.
    assert numbers_of(left.table, ADDED_FOR[small_walk.card(model)["target"]][:1])[0] > 0
    reasons = left.table[UNUSUAL]
    assert [place for place, text in enumerate(reasons) if "distance_km" in text] == [0]
    assert [place for place, text in enumerate(reasons) if "weight_kg" in text] == [2, 3]
    assert says(left.printed, "1 row", "distance_km"), left.printed
    assert says(left.printed, "2 rows", "weight_kg"), left.printed


@pytest.mark.parametrize("model", [VALUE_LINE, LATE])
def test_a_missing_column_is_read_as_missing_values_and_every_row_says_so(
        small_walk: Explored, tmp_path: Path, model: str) -> None:
    new = new_orders()
    left = finished(small_walk.script(model), new.drop(columns="distance_km"),
                    tmp_path / "away")
    assert_as_the_toolbox_predicts(small_walk, model, left.table, new.assign(distance_km=""),
                                   tmp_path / "toolbox")
    assert "" not in set(left.table[ADDED_FOR[small_walk.card(model)["target"]][0]])
    assert all("distance_km" in reason for reason in left.table[UNUSUAL])
    assert says(left.printed, f"{len(new)} rows", "distance_km"), left.printed


def test_a_column_the_run_never_saw_is_kept_and_named(small_walk: Explored, tmp_path: Path
                                                      ) -> None:
    new = new_orders()
    plain = finished(small_walk.script(VALUE_LINE), new, tmp_path / "plain")
    left = finished(small_walk.script(VALUE_LINE), new.assign(remark="so, \"it\" is"),
                    tmp_path / "away")
    assert "remark" in left.printed
    assert "remark" not in plain.printed
    names = [*ADDED_FOR["order_value"], UNUSUAL]
    assert left.table[names].equals(plain.table[names])


@pytest.mark.parametrize("held", [b"", ",".join(new_orders()).encode() + b"\n"],
                         ids=["no byte", "a header alone"])
def test_an_empty_file_is_said_to_be_empty_and_nothing_is_written(
        small_walk: Explored, tmp_path: Path, held: bytes) -> None:
    left = predicted(small_walk.script(VALUE_TREE), held, tmp_path / "away")
    assert left.table is None
    assert "new.csv" in left.printed
    assert re.search(r"\bempty\b|\bno rows?\b", left.printed), left.printed


def test_a_file_that_isn_t_there_is_named_and_nothing_is_written(small_walk: Explored,
                                                                 tmp_path: Path) -> None:
    folder = tmp_path / "away"
    (left,) = predicted_by_each([[small_walk.script(VALUE_TREE), folder / "absent.csv",
                                  folder / "out.csv"]], folder)
    assert left.table is None
    assert "absent.csv" in left.printed


def test_without_the_weights_it_names_them_and_writes_nothing(explored: Explored,
                                                              tmp_path: Path) -> None:
    arrays, _ = explored.weights(VALUE_TREE)
    arrays.unlink()
    left = predicted(explored.script(VALUE_TREE), new_orders(), tmp_path / "away")
    assert left.table is None
    assert arrays.name in left.printed


def test_a_packet_copied_out_finds_its_weights_in_the_study_it_is_given(
        small_walk: Explored, tmp_path: Path) -> None:
    """0.6's beginner reader, stop 6: the README says to name the Study's folder last, and the
    script then said that the weights weren't found. Another run's weights go by the same name,
    so the script takes the ones its own run wrote."""
    packet, study = tmp_path / "copied" / "packet", tmp_path / "study"
    shutil.copytree(small_walk.run_folder / "packet" / "predict", packet / "predict")
    for run in ("run-another-1", small_walk.run_folder.name):
        (study / run / "models").mkdir(parents=True)
    for path in small_walk.weights(VALUE_TREE):
        (study / "run-another-1" / path.relative_to(small_walk.run_folder)).parent.mkdir(
            parents=True, exist_ok=True)
        (study / "run-another-1" / path.relative_to(small_walk.run_folder)).write_text("other")
        here = study / small_walk.run_folder.name / path.relative_to(small_walk.run_folder)
        here.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(path, here)
    new, away = new_orders(), tmp_path / "away"
    away.mkdir()
    new.to_csv(away / "new.csv", index=False)
    script = small_walk.script(VALUE_TREE, packet)
    alone, given = predicted_by_each([
        [script, away / "new.csv", away / "alone.csv"],
        [script, away / "new.csv", away / "given.csv", study]], tmp_path / "started")
    assert alone.table is None
    assert "Name the Study's folder last" in alone.printed
    assert "Differs from the run" not in given.printed
    assert_as_the_toolbox_predicts(small_walk, VALUE_TREE, given.table, new,
                                   tmp_path / "toolbox")


def test_another_version_is_a_warning(explored: Explored, tmp_path: Path) -> None:
    script = explored.script(VALUE_LINE)
    assert script.is_file(), f"The packet has no script {script.name}."
    beside = functions_file_of(script)
    text, count = re.subn(r"(['\"]numpy['\"]: )(['\"])[^'\"]+\2", r"\1\g<2>1.0.0\2",
                          beside.read_text(encoding="utf-8"))
    assert count == 1
    beside.write_text(text, encoding="utf-8")
    new = new_orders()
    left = finished(script, new, tmp_path / "away")
    assert "1.0.0" in left.printed
    assert np.__version__ in left.printed
    assert_as_the_toolbox_predicts(explored, VALUE_LINE, left.table, new, tmp_path / "toolbox")


# --- What each row is told, and how much ------------------------------------------------------


def later_orders(count: int = 6) -> pd.DataFrame:
    """Orders from the middle of the year, all their values there and inside what the Training
    rows held, as new ones."""
    raw = orders().iloc[400:]
    whole = raw[raw["distance_km"] != ""].iloc[:count]
    return whole.drop(columns=list(TARGETS)).reset_index(drop=True)


@pytest.mark.parametrize("model", [VALUE_TREE, VALUE_LINE])
def test_a_row_far_outside_training_says_so_and_by_how_much(small_walk: Explored,
                                                            tmp_path: Path, model: str) -> None:
    """Its interval is no wider than any other, so the row, the screen and the script have to
    say that it can't be trusted there."""
    new = later_orders()
    new.loc[1, "distance_km"] = "900"
    new.loc[2, ["distance_km", "weight_kg"]] = ["200", "90"]
    # A day of week 53, which Training held no row of.
    new.loc[3, "order_date"] = "2027-01-01"
    left = finished(small_walk.script(model), new, tmp_path / "away")
    assert left.table[OUTSIDE].tolist() == ["no", "yes", "yes", "yes", "no", "no"]
    reasons = left.table[UNUSUAL].tolist()
    assert [reasons[place] for place in (0, 4, 5)] == ["", "", ""]
    assert re.search(r"distance_km 900, 8\d\d\S* above the highest there", reasons[1])
    assert re.search(r"distance_km, weight_kg; the furthest is weight_kg 90, ", reasons[2])
    assert reasons[3] == ("outside Training: order_date_week_of_year 53, 1 above the highest "
                          "there (52)")
    assert says(left.printed, "3 of 6 rows", OUTSIDE), left.printed
    assert says(left.printed, "only checked an interval", "don't trust one there")
    text = small_walk.script(model).read_text(encoding="utf-8").replace("#", "")
    assert says(" ".join(text.split()), "don't trust one where `outside_training` is yes")


@pytest.mark.parametrize("model", [VALUE_TREE, VALUE_LINE, FUEL])
def test_later_rows_are_counted_once_on_the_screen_and_not_marked(
        small_walk: Explored, tmp_path: Path, model: str) -> None:
    """New rows are nearly always later than Training's, so a mark on each would say nothing.
    The model reads the month and the week, and never the date itself."""
    places = table_at(small_walk.run_folder / "packet" / "rows.csv")
    used = places[(places["part"] == "training")
                  & (places[f"models_read:{small_walk.card(model)['target']}"] == "True")]
    last = pd.to_datetime(orders()["order_date"].iloc[used["row"].astype(int)]).max()
    new = later_orders()
    plain = finished(small_walk.script(model), new, tmp_path / "plain")
    assert "later than" not in plain.printed
    new.loc[[1, 4], "order_date"] = ["2026-03-04", "2027-03-03"]
    left = finished(small_walk.script(model), new, tmp_path / "away")
    # A lag is missing there where the customer has no order in the days before.
    assert left.table[OUTSIDE].tolist() == plain.table[OUTSIDE].tolist()
    assert not [text for text in left.table[UNUSUAL] if "outside Training" in text]
    assert says(left.printed, "2 of 6 rows", "later than", f"{last:%Y-%m-%d}",
                f"{(pd.Timestamp('2027-03-03') - last).days} days"), left.printed
    assert left.printed.count("later than") == 1
    assert left.printed.index("later than") < left.printed.index("got a prediction")


@pytest.mark.parametrize("model", [VALUE_TREE, LATE])
def test_the_toolbox_says_which_rows_are_outside_training_as_the_script_does(
        small_walk: Explored, tmp_path: Path, model: str) -> None:
    """`FittedModel.predict` gives the script's `outside_training`, and an interval's level."""
    new = later_orders()
    new.loc[1, "distance_km"] = "900"
    new.loc[2, "site"] = "Kraków"
    new.loc[3, "weight_kg"] = ""
    new.loc[4, "order_date"] = "2027-03-03"
    left = finished(small_walk.script(model), new, tmp_path / "away")
    own = by_the_toolbox(small_walk, model, new, tmp_path / "toolbox")
    level = "prediction_interval_level"
    assert (level in own) == (level in left.table) == (model == VALUE_TREE)
    names = [name for name in (level, OUTSIDE) if name in left.table]
    assert own[names].to_numpy().tolist() == left.table[names].to_numpy().tolist()
    assert left.table[OUTSIDE].tolist()[:2] == ["no", "yes"]


def test_the_file_gives_the_interval_s_level_as_a_number(small_walk: Explored, tmp_path: Path
                                                         ) -> None:
    new = later_orders()
    new.loc[1, "weight_kg"] = ""
    left = finished(small_walk.script(VALUE_LINE), new, tmp_path / "away")
    assert left.table["prediction_interval_level"].tolist() == [
        "0.9", "", "0.9", "0.9", "0.9", "0.9"]
    assert says(left.printed, "at the 90% level")
    assert says(left.printed, "hold 90% of the Validation rows' actual values")
    assert says(left.printed, "New rows can fall outside", "more often")
    # The file keeps every digit, and the screen rounds.
    longest = max(left.table["prediction"], key=len)
    assert len(longest) > 10 and longest not in left.printed


def test_one_missing_column_gives_one_reason_that_names_what_it_feeds(
        small_walk: Explored, tmp_path: Path) -> None:
    left = finished(small_walk.script(VALUE_TREE), later_orders().drop(columns="priority"),
                    tmp_path / "away")
    (reason,) = set(left.table[UNUSUAL])
    assert reason.startswith("no prediction, since the file has no column priority")
    assert "priority_ordered_code" in reason and " | " not in reason
    assert set(left.table[OUTSIDE]) == {"no"}
    assert says(left.printed, "0 of 6 got a prediction"), left.printed


def test_no_prediction_comes_before_what_else_is_unusual(small_walk: Explored, tmp_path: Path
                                                         ) -> None:
    new = later_orders()
    new.loc[0, ["distance_km", "weight_kg"]] = ["900", "heavy"]
    left = finished(small_walk.script(VALUE_TREE), new, tmp_path / "away")
    first, second = left.table[UNUSUAL][0].split(" | ")
    assert first.startswith("no prediction, since weight_kg 'heavy' can't be read as a number")
    assert second.startswith("outside Training: distance_km 900")


def test_a_row_with_no_earlier_row_in_the_window_says_whose_and_which_window(
        small_walk: Explored, tmp_path: Path) -> None:
    new = later_orders(60)
    new.loc[0, "customer_id"] = "NEW1"
    left = finished(small_walk.script(FUEL), new, tmp_path / "away")
    assert "customer_id NEW1 has no earlier amount to use" in left.table[UNUSUAL][0]
    lacks = [text for text in left.table[UNUSUAL][1:] if text.startswith("no prediction")]
    assert lacks and len(lacks) == sum(left.table["prediction"][1:] == "")
    assert all(re.match(r"no prediction, since customer_id C\d+ has no (earlier amount to use|"
                        r"amount in the (7|28) days before the row's order_date)", text)
               for text in lacks), lacks[:3]


# --- Rows that need earlier ones --------------------------------------------------------------


def fuel_rows_of(explored: Explored) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The rows held back from the fuel's model as new ones, and what the run predicted."""
    expected = published_predictions_of(explored.run_folder, explored.card(FUEL))
    new = orders().drop(columns=list(TARGETS)).iloc[expected.index].reset_index(drop=True)
    return new, expected


def test_a_changed_raw_data_file_is_a_warning_and_its_rows_are_still_read(
        explored: Explored, tmp_path: Path) -> None:
    assert HISTORY in {each["name"] for each in explored.card(FUEL)["predictors"]}
    new, expected = fuel_rows_of(explored)
    # A change the model doesn't read.
    changed = orders()
    changed.loc[1, "weight_kg"] = "11.5"
    changed.to_csv(explored.study_folder / "raw" / RAW_FILE, index=False)
    left = finished(explored.script(FUEL), new, tmp_path / "away")
    assert RAW_FILE in left.printed
    assert_it_predicts(left.table, expected)


def test_without_the_raw_data_the_earlier_rows_come_from_the_clean_dataset(
        explored: Explored, tmp_path: Path) -> None:
    new, expected = fuel_rows_of(explored)
    (explored.study_folder / "raw" / RAW_FILE).unlink()
    left = finished(explored.script(FUEL), new, tmp_path / "away")
    assert RAW_FILE in left.printed
    assert "Clean dataset" in left.printed
    assert_it_predicts(left.table, expected)


def test_without_either_the_earlier_values_are_missing_and_each_row_says_so(
        explored: Explored, tmp_path: Path) -> None:
    new, _ = fuel_rows_of(explored)
    (explored.study_folder / "raw" / RAW_FILE).unlink()
    (clean_folder,) = explored.study_folder.glob("clean-*")
    shutil.rmtree(clean_folder)
    left = finished(explored.script(FUEL), new, tmp_path / "away")
    assert RAW_FILE in left.printed
    assert says(left.printed, f"{len(new)} rows", HISTORY), left.printed
    assert all(HISTORY in reason for reason in left.table[UNUSUAL])


def test_a_model_that_needs_no_earlier_row_reads_none(explored: Explored, tmp_path: Path
                                                      ) -> None:
    (explored.study_folder / "raw" / RAW_FILE).unlink()
    left = finished(explored.script(VALUE_LINE), new_orders(), tmp_path / "away")
    assert RAW_FILE not in left.printed
    assert "" not in set(left.table["prediction"])


# --- Where the packet, the Report and the guide say so ----------------------------------------


def test_the_packet_s_readme_and_trace_name_the_script(small_walk: Explored) -> None:
    packet = small_walk.run_folder / "packet"
    readme = (packet / "README.md").read_text(encoding="utf-8")
    assert "python predict/" in readme
    script = small_walk.script(LATE)
    assert script.is_file(), f"The packet has no script {script.name}."
    trace = (packet / "trace.json").read_text(encoding="utf-8")
    for path in (script, functions_file_of(script)):
        assert f"predict/{path.name}" in trace


def test_the_readme_shows_the_model_picked_and_what_each_column_says(
        small_walk: Explored, tmp_path: Path) -> None:
    packet = small_walk.run_folder / "packet"
    readme = (packet / "README.md").read_text(encoding="utf-8")
    shown = re.findall(r"python predict/(\S+)-predict\.py new_rows", readme)
    picked = [comparing.best_model_of(small_walk.run_folder, target) for target in TARGETS]
    names = file_names_in(packet)
    assert set(shown) == {names[model_id_of(target, model)]
                          for target, model in zip(TARGETS, picked, strict=True)}
    baselines = {name for model, name in names.items() if "baseline" in model}
    assert not baselines & set(shown)
    reports = published_generation(small_walk.run_folder).glob("*.html")
    said = [page.read_text(encoding="utf-8") for page in reports]
    assert not [text for text in said if "such as predict/" in text and
                text.partition("such as predict/")[2].partition("-predict")[0] in baselines]
    left = finished(small_walk.script(VALUE_LINE), later_orders(), tmp_path / "away")
    table = readme.partition("| Column |")[2]
    for name in list(left.table)[len(later_orders().columns):]:
        assert f"`{name}`" in table, name


def test_a_script_s_opening_says_whether_it_needs_the_study_s_data(small_walk: Explored
                                                                   ) -> None:
    openings = {model: " ".join(ast.get_docstring(ast.parse(
        small_walk.script(model).read_text(encoding="utf-8"))).split())
        for model in (VALUE_LINE, FUEL)}
    assert "It never needs the Study's data." in openings[VALUE_LINE]
    assert "It needs the Study's data each time it runs: it works out amount_lag" in (
        openings[FUEL])


def test_the_functions_file_is_named_after_the_model_and_what_it_is_for(small_walk: Explored
                                                                        ) -> None:
    assert functions_file_of(small_walk.script(VALUE_LINE)).name == (
        f"model__{small_walk.card(VALUE_LINE)['number']}_predict_functions.py")


@pytest.mark.parametrize("model", [VALUE_TREE, LATE])
@pytest.mark.parametrize("opening", ['<div class="model-card">', 'id="life-'],
                         ids=["card", "life"])
def test_a_model_s_card_and_life_name_both_its_scripts(small_walk: Explored, model: str,
                                                       opening: str) -> None:
    pages = published_generation(small_walk.run_folder).glob("*.html")
    pieces = [piece for page in pages
              for piece in page.read_text(encoding="utf-8").split(opening)[1:]]
    # One piece starts at each card, or life, and ends where the next one starts.
    name = file_names_in(small_walk.run_folder / "packet")[model]
    own = [piece for piece in pieces if f"replay/{name}.py" in piece
           and f"predict/{name}-predict.py" in piece]
    assert len(own) == 1


def test_the_statistics_guide_says_what_the_predicting_script_does() -> None:
    (entry,) = entries_of(["replay-script"])
    assert "-predict.py" in entry


def test_a_predicting_script_is_named_by_its_model_alone(small_walk: Explored) -> None:
    """Each saved model has one, and there is no other."""
    folder = small_walk.run_folder / "packet" / "predict"
    cards = small_walk.run_folder / "packet" / "model-card"
    saved = {path.stem for path in cards.glob("*.json")
             if "weight_files" in json.loads(path.read_text(encoding="utf-8"))}
    assert {VALUE_TREE, VALUE_LINE, LATE, FUEL} <= saved
    names = file_names_in(small_walk.run_folder / "packet")
    assert {path.name for path in folder.glob("*-predict.py")} == {
        f"{names[model]}-predict.py" for model in saved}


# --- A run made by hand: what is written of a model, and what writing costs -------------------


CURVES_EACH = 3


@dataclasses.dataclass(frozen=True)
class MadeByHand:
    """The parts of a run that `write_predict_scripts` reads, with no model fitted: `count`
    linear models of `cost`, each on `CURVES_EACH` sets of curves of `size` that no other
    reads."""

    packet: Path
    run_folder: Path
    origin: CleanOrigin
    models: dict[str, ReplayedModel]
    data_by_id: dict[str, object]

    def write(self) -> tuple[dict[str, list[str]], str]:
        """Write the scripts, and return what `write_predict_scripts` does."""
        from eda_helper import predict_script

        return predict_script.write_predict_scripts(
            self.packet, self.run_folder, self.models, self.data_by_id, [self.origin],
            links())


def model_by_hand(place: int, target_read: dict[str, object]) -> ReplayedModel:
    """The model numbered `place` of `MadeByHand`."""
    name = f"cost-ols-{place}"
    features = {}
    for part in range(CURVES_EACH):
        names = [f"size_curve_{place}_{part}_{bend}" for bend in range(3)]
        for made in names:
            features[made] = {"name": made, "names": names, "kind": "splines",
                              "sources": ["size"], "fills_its_source": False, "settings": {}}
    columns = {column: {"type": {"type": "numeric"}, "read_as": "numeric", "sources": [],
                        "changes": [], "is_in_dataset": True} for column in ("cost", "size")}
    return ReplayedModel(
        name=name, target="cost", dataset="clean-hand-1",
        fitted={"row": "ols", "predictors": list(features), "settings": {},
                "weight_files": ["models/hand.json"], "run_made_predictors": True,
                "class_balance": "none"},
        target_read=target_read,
        dataset_used={"sources": {"raw/hand.csv": {}}, "is_one_of_several": False,
                      "has_left_out": False, "has_weights": False, "cleaning_scripts": {}},
        columns=columns, features=features,
        scores=[{"part": "validation", "measure": "median_error", "value": 1.0}])


@pytest.fixture
def made_by_hand(tmp_path: Path, monkeypatch: pytest.MonkeyPatch
                 ) -> Callable[[int, int], MadeByHand]:
    """Makes a run of so many rows and models (`MadeByHand`)."""
    from eda_helper import predict_script

    # What the log's rows are read into is given in their place.
    monkeypatch.setattr(predict_script, "_replayed_models_in", lambda models: models)

    def make(rows: int, count: int) -> MadeByHand:
        folder = scaling.new_folder_in(tmp_path)
        rng = np.random.default_rng(26)
        types = {"cost": {"type": "numeric"}, "size": {"type": "numeric"}}
        table = pd.DataFrame({name: np.char.mod("%.3f", rng.normal(50, 9, rows))
                              for name in types})
        dataset = write_clean_dataset(folder, table, types, name="clean-hand-1", unit_key=None)
        (folder / "models").mkdir()
        (folder / "models" / "hand.json").write_text('{"form": "linear"}', encoding="utf-8")
        packet = folder / "packet"
        packet.mkdir()
        pd.DataFrame({"source": "raw/hand.csv", "row": np.arange(rows), "part": "training",
                      "models_read:cost": True}).to_csv(packet / "rows.csv", index=False)
        target_read = {"target_type": "numeric", "unit_key": None, "time_to_event": None}
        models = {f"cost-ols-{place}": model_by_hand(place, target_read)
                  for place in range(count)}
        cards = {f"model-card:{name}": {"model_id": name, "weight_files": {"hand.json": "0"}}
                 for name in models}
        origin = CleanOrigin(folder=dataset, sources=[], scripts=[], types=types)
        return MadeByHand(packet=packet, run_folder=folder, models=models, data_by_id=cards,
                          origin=origin)
    return make


def test_a_model_of_a_number_with_no_interval_is_said_to_have_none(
        made_by_hand: Callable[[int, int], MadeByHand]) -> None:
    """A skewed Target's interval is measured from two lines, which a run keeps only where they
    converge. Without them the script, the README and the Report each say so."""
    run = made_by_hand(60, 1)
    (card,) = run.data_by_id.values()
    card["conformal"] = {"levels": [{"grouping_column": "", "half_width": 4.0,
                                     "uses_pooled": False, "quantile_ends": True}]}
    files, said = run.write()
    assert files["cost-ols-0"], said
    (script,) = files["cost-ols-0"]
    text = (run.packet / script).read_text(encoding="utf-8")
    assert "tell_no_interval(" in text
    assert "add_intervals(" not in text
    assert "no interval" in said
    readme = (run.packet / "README.md").read_text(encoding="utf-8")
    assert [line for line in readme.splitlines() if "`cost-ols-0`" in line
            and "no interval, because its skewed Target" in line]


@pytest.mark.parametrize(("share", "is_said"), [(None, True), (0.2, False)])
def test_a_card_with_no_share_at_a_day_gives_the_script_that_says_so(
        made_by_hand: Callable[[int, int], MadeByHand], share: float | None, is_said: bool
        ) -> None:
    run = made_by_hand(60, 1)
    (card,) = run.data_by_id.values()
    card["baseline"] = [{"horizon": 90, "share": 0.6}, {"horizon": 365, "share": share}]
    files, said = run.write()
    assert files["cost-ols-0"], said
    text = (run.packet / files["cost-ols-0"][0]).read_text(encoding="utf-8")
    assert ("note_no_share(rows, unusual, days=[365])" in text) == is_said, text
    assert ("note_no_share" in text) == is_said


def test_a_day_past_the_last_one_followed_is_said_of_each_row_with_other_shares(
        capsys: pytest.CaptureFixture[str]) -> None:
    from eda_helper import predict_functions, predict_notes

    unusual: list[predict_notes.Note] = []
    is_whole = np.array([True, True, False])
    predict_functions.note_no_share({"is_whole": is_whole}, unusual, days=[365])
    why = "no share at 365 days, which is past the last day a Training Unit was followed"
    assert predict_notes.reasons_of(unusual, 3).tolist() == [why, why, ""]
    shares = {"share_without_event_90_days": np.array([0.9, 0.8, np.nan]),
              "share_without_event_365_days": np.full(3, np.nan)}
    predict_notes.tell_what_was_unusual("predictions.csv", shares, unusual)
    printed = capsys.readouterr().out
    assert "2 of 3 got a prediction" in printed
    assert f"2 rows with {why}." in printed
    assert "same prediction" not in printed


def test_the_script_prints_why_there_is_no_interval(capsys: pytest.CaptureFixture[str]) -> None:
    from eda_helper import predict_functions

    predict_functions.tell_no_interval({"prediction": np.array([np.nan, 2.0])}, why="so it is")
    assert capsys.readouterr().out == (
        "The predictions have no interval, since so it is. Use another model of the Target "
        "that has one, or read this one's median error on its Model card.\n")
    predict_functions.tell_no_interval({"prediction": np.array([np.nan])}, why="so it is")
    assert capsys.readouterr().out == ""


@pytest.mark.scaling
@pytest.mark.parametrize("grown", ["rows", "models"])
def test_writing_the_scripts_scales_with_the_rows_and_the_models(
        made_by_hand: Callable[[int, int], MadeByHand], grown: str) -> None:
    """What publishing adds: each model's steps are run again on the Clean dataset, so twice the
    rows, or twice the models with no step in common, take twice the time."""
    sizes = scaling.ROWS if grown == "rows" else (4, 8)

    def job_at(size: int) -> Callable[[], object]:
        run = made_by_hand(size, 2) if grown == "rows" else made_by_hand(100_000, size)
        return partial(written_again, run)

    scaling.check_time_scales(job_at, sizes)


@pytest.mark.scaling
def test_writing_the_scripts_holds_one_model_s_columns_at_a_time(
        made_by_hand: Callable[[int, int], MadeByHand]) -> None:
    """Eight models that share no step peak as one does."""
    scaling.check_peak_flat(lambda count: partial(written_again, made_by_hand(200_000, count)),
                            (1, 8))


def written_again(run: MadeByHand) -> None:
    """Write the scripts of `run`, each model's among them."""
    files, _ = run.write()
    assert all(files.values()), files
