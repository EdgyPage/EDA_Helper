"""A Replay script for every kind of model explore fits and everything explore makes for it to
read (0.6 build ticket 25, parts 1 and 2a).

One explore run fits every model of the Model library for a Target of each type, plain and at
settings the search chose, some with class balance, and leaves in its Data packet what
`test_replay_script.py` describes: `replay/<model>.json`, `.py` and the script's functions file
for each model with a Model
card, and for the baseline of a time to event, which has none. `<model>` is the card's name,
`<target>-<row>-<list of Predictors>`. This file adds to that shape:

- A **score of one class** has the class as `class` beside its `part` and `measure`, in the
  recipe and in the script's result file. A score of the whole Target may have no `class`.
- **`rows.csv`** marks the rows a time to event's models read as `models_read:<target>`, like
  any other Target's, and those a Bayesian network read, which can differ from the other
  models', as `models_read:<target>:bayesian_network`.
- **What a model reads that explore made** (a feature, a fill, an interaction, a list of
  Predictors) is made again by the script from the Training rows. What it learned there, such as
  a bin's edges or a fill's value, is in no recipe.
- A model that needs a column no script can make, such as one of a Derived set, has no script,
  and the Report says "<model> has no Replay script, because ...". No model of this run
  waits. `test_replay_prepared.py` holds the columns prepare changed or made (part 2b), and
  `test_replay_joined.py` those read from another dataset (part 2c).

The orders' Targets fit every kind of model on few columns. The visits' `cost`
(`replayed_visits.py`) reads a Predictor of every kind explore makes. All the scripts run one
after another in one Python that refuses to import the Toolbox.
"""

from __future__ import annotations

import ast
import csv
import dataclasses
import json
import math
import re
import shutil
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import partial
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import scaling

from eda_helper import (cache, features, replay_functions, replay_recipe, replay_script,
                        report_publish, run_file, run_log, search,
                        steps_explore_run_log, suite_models)
from eda_helper.artifacts import id_name_of
from eda_helper.clean_dataset import LEFT_OUT_COLUMN, CleanOrigin, open_clean_dataset
from eda_helper.clean_dataset import write_clean_dataset as write_dataset_folder
from eda_helper.clean_dataset import write_derived_set
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph
from eda_helper.predict_script import write_predict_script
from eda_helper.records import ArtifactData, LineageEntry, LogRow, StepInputs
from eda_helper.report_history import published_generation
from eda_helper.run_file import starting_run_file, target_name
from eda_helper.steps_explore_model_replay import _network_curve_rows_of
from eda_helper.steps_explore_model_time_to_event import followed_rows_mark_of
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_explore_run, opened_run, prepared_study)
from report_checks import file_names_in
from test_predict_script import (Predicted, assert_it_predicts, numbers_of, predicted_alone,
                                 predicted_by_each, published_predictions_of, raw_rows_of,
                                 weights_of)
from replayed_visits import (FILLS, VISIT_COST, VISITS_FILE, decided, explore_the_visits,
                             prepare_visits, visits, write_side_files)
from test_replay_script import (RAW_FILE, TOLERANCE, Replayed, fresh_python,
                                functions_file_of)
from test_run_log import files_not_made_again
from test_run_plan import write_clean_dataset

ROWS = 1_200
GRAPH = "causal-graph-1"
NETWORK = "bayesian_network"
MIXED = ["site", "priority", "distance_km", "weight_kg", "order_date_day_of_week"]
NUMBERS = ["distance_km", "weight_kg"]
# The Target of each type, and its Predictors. SMOTE makes up rows of numbers alone, so one
# Target with a rare class reads only those.
TARGETS = {"order_value": MIXED, "items": MIXED, "late": MIXED, "carrier": NUMBERS,
           "condition": MIXED}
FOLLOW_UP = {"start": "order_date", "end": "closed_date"}
UNTIL_CLOSED = target_name(FOLLOW_UP)
TARGET_OF_TYPE = {"numeric": "order_value", "integer": "items", "boolean": "late",
                  "categorical": "carrier", "ordinal": "condition",
                  suite_models.TIME_TO_EVENT: UNTIL_CLOSED}
# What the Bayesian network reads of each Target: the graph's columns before it. No list of
# Predictors holds fuel_price, which misses values on rows the other models read.
GRAPH_PARENTS = ["distance_km", "fuel_price"]
FITTED = [row for row in suite_models.MODELS if row.tier != suite_models.OUT]
# Each kind of model explore fits, on each Target type it reads.
KINDS = [(row.name, target_type) for row in FITTED for target_type in row.target_types]
# The models the search never fits.
NOT_SEARCHED = {"baseline", "quantile_p90", "cox", NETWORK}
# The class balance the Run file pins for some models: each way a run can reach.
BALANCED = {"logit": "smote_nc", "linear_svm": "smote_nc", "multinomial_logit": "smote",
            "gradient_boosting": "random_oversampling"}
# Pins to the two balances that weight the rows. The search has no fit that reads such weights,
# so each of these keeps the plain fit's.
NOT_BALANCED = {"naive_bayes": "balanced", "shallow_tree": "rare_class_sample"}
# The model whose settings the search draws, and settings of others that the Run file names,
# away from their defaults.
DRAWN = "linear_svr"
SETTINGS = {"shallow_tree": {"depth": 4},
            "random_forest": {"trees": 100, "leaves": 50},
            "gradient_boosting": {"iterations": 60, "learning_rate": 0.05},
            "knn": {"neighbours": 15}, "linear_svm": {"C": 0.5},
            "elastic_net": {"l1_ratio": 0.7}}
SCORE_TABLES = {"validation": "model-scores", "confirmation": "confirmation-scores"}
TOOLBOX = Path(replay_recipe.__file__).resolve().parent

# Runs each script it is given as `python <script>` does, in a Python with no Toolbox, and
# writes what each printed to `printed.json`.
RUN_EACH = '''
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
printed = {}
for script in sys.argv[1:]:
    text = io.StringIO()
    sys.argv = [script]
    # As `python <script>` does, so the script finds the file beside it.
    sys.path[0] = str(Path(script).parent)
    with contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
        try:
            runpy.run_path(script, run_name="__main__")
        except (Exception, SystemExit):
            traceback.print_exc()
    printed[script] = text.getvalue()
with open("printed.json", "w", encoding="utf-8") as file:
    json.dump(printed, file)
'''


def cut_at(values: np.ndarray, shares: list[float], levels: list[str]) -> np.ndarray:
    """Each of `values` as a level, the levels cut at the `shares` of the rows."""
    return np.array(levels)[np.searchsorted(np.quantile(values, shares), values)]


def orders() -> pd.DataFrame:
    """Synthetic orders as Raw data, every value a string. Every Target rises with the
    distance, one site, one priority and the weight. The categorical Target also rises as the
    weight leaves its middle, so bins of it are proposed: SMOTE-NC needs a category, and that
    Target has no other. One class of the yes/no and of the categorical Target is rare, the
    counts spread more than Poisson's, and an order still open at the data's end has no closing
    date."""
    rng = np.random.default_rng(25)
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, ROWS), "D")
    site = rng.choice(["Łódź", "north", "east"], ROWS, p=[0.5, 0.3, 0.2])
    priority = rng.choice(["Low", "Medium", "High"], ROWS)
    distance, weight = rng.normal(50, 9, ROWS), rng.normal(10, 2, ROWS)
    linear = ((distance - 50) / 9 + 0.8 * (site == "north") + 0.6 * (priority == "High")
              + 0.3 * (weight - 10) / 2)
    noise = rng.logistic(size=(3, ROWS))
    items = rng.poisson(np.exp(1 + 0.3 * linear) * rng.gamma(2, 0.5, ROWS))
    closed = days + pd.to_timedelta(
        np.ceil(rng.exponential(120 * np.exp(-0.4 * linear))), "D")
    is_closed = closed <= pd.Timestamp("2026-01-31")
    raw = pd.DataFrame({
        "order_id": [f"A{number:05d}" for number in range(ROWS)],
        "order_date": days.strftime("%Y-%m-%d"),
        "closed_date": np.where(is_closed, closed.strftime("%Y-%m-%d"), ""),
        "site": site,
        "priority": priority,
        "distance_km": np.round(distance, 3).astype(str),
        "weight_kg": np.round(weight, 3).astype(str),
        "fuel_price": np.round(rng.normal(2, 0.3, ROWS), 3).astype(str),
        "order_value": [f"${value:,.2f}" for value in
                        np.exp(4 + 0.3 * linear + rng.normal(0, 0.3, ROWS))],
        "items": items.astype(str),
        "late": cut_at(linear + noise[0], [0.9], ["no", "yes"]),
        "carrier": cut_at(linear + noise[1] + 1.2 * np.abs(weight - 10),
                          [0.5, 0.9], ["parcel", "pallet", "letter"]),
        "condition": cut_at(linear + noise[2], [0.33, 0.66], ["Poor", "Fair", "Good"]),
    }, dtype=object)
    # A run's Grouping column is in each of its datasets. Only the visits' Target reads it.
    raw["region"] = rng.choice(["east", "west"], ROWS)
    for column, step in (("distance_km", 43), ("weight_kg", 37), ("fuel_price", 41),
                         ("order_value", 31)):
        raw.loc[::step, column] = ""
    return raw


def order_graph(clean_dataset: str) -> CausalGraph:
    """A drawn Causal graph in which `GRAPH_PARENTS` come before every Target."""
    def node(name: str, columns: list[str]) -> Node:
        return Node(name=name, datasets=[AttachedDataset(
            dataset=clean_dataset, columns=columns, unit_key="order_id")])

    return CausalGraph(version=GRAPH, edges=[("trip", "order")],
                       nodes=[node("trip", GRAPH_PARENTS), node("order", list(TARGETS))])


def every_model(content: dict[str, object]) -> None:
    """Fit each model plain, on each Target it reads, and again as the search does, with the
    class balance or the Predictor list pinned for it. A few are fitted with interactions
    too."""
    narrowed_run_file(content, [row.name for row in FITTED])
    content["objective"]["targets"].append(
        {"target": dict(FOLLOW_UP), "predictors": MIXED, "notes": ""})
    content["combinations"] = [{"name": "km by site", "operation": "slope by level",
                                "columns": ["distance_km", "site"], "notes": ""}]
    # A pinned model keeps the Run file's settings; the search draws the other's own.
    pins = {row.name: {"interactions": 0} for row in FITTED
            if row.name not in {*NOT_SEARCHED, DRAWN}}
    for name, method in (BALANCED | NOT_BALANCED).items():
        pins[name]["weights"] = method
    # QDA can't fit a list whose features repeat its categories.
    pins["qda"]["features"] = "off"
    pins["multinomial_logit"]["features"] = "off"
    # Rows SMOTE makes up nearly repeat a category in its ordered code, which Logit can't fit.
    pins["logit"]["features"] = "off"
    pins["knn"]["predictors"] = "reduced"
    pins["gamma_regression"]["predictors"] = search.PINNED_LIST
    content["suite"] |= {
        "search": "default", "rounds": "off", "budget": "10 minutes", "interactions": 0,
        "pin": pins, "add": ["smote", "smote_nc", "random_oversampling"], "settings": SETTINGS}
    for target in TARGETS:
        for feature, answer in {
                "threshold_indicators:priority": "accept",
                "quantile_bins:distance_km": "accept", "quantile_bins:weight_kg": "accept",
                "splines:distance_km": "reject", "splines:weight_kg": "reject"}.items():
            content["decisions"][f"feature:{target}:{feature}"] = decided(answer)
    for row in FITTED:
        if row.tier == "proposed":
            for target_type in row.target_types:
                for target in (TARGET_OF_TYPE[target_type],
                               *([VISIT_COST] if target_type == "numeric" else [])):
                    content["decisions"][f"model:{target}:{row.name}"] = decided("accept")


def table_at(path: Path) -> pd.DataFrame:
    """The CSV file at `path`, each cell as text."""
    with path.open(encoding="utf-8", newline="") as opened:
        header, *rows = csv.reader(opened)
    return pd.DataFrame(rows, columns=header, dtype=object)


@dataclass(frozen=True)
class Explored:
    """A Study's folder and the folder of its explore run."""

    study_folder: Path
    run_folder: Path

    @property
    def packet(self) -> Path:
        """The run's Data packet."""
        return self.run_folder / "packet"

    @property
    def scripts(self) -> dict[str, Path]:
        """Each Replay script in the packet, by its model."""
        names = file_names_in(self.packet)
        paths = {model: self.packet / "replay" / f"{name}.py" for model, name in names.items()}
        return {model: path for model, path in sorted(paths.items()) if path.is_file()}

    def cards(self) -> dict[str, dict[str, object]]:
        """Each Model card in the packet, by its model."""
        return {path.stem: json.loads(path.read_text(encoding="utf-8"))
                for path in sorted((self.packet / "model-card").glob("*.json"))}

    def table(self, name: str, target: str) -> pd.DataFrame:
        """The packet's table `name` of `target`, each cell as text, "" where it is empty."""
        return table_at(self.packet / "table" / f"{name}-{id_name_of(target)}.csv")


@pytest.fixture(scope="module")
def walk(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The small Study, its two datasets prepared, then explored with every model. No test
    changes it."""
    folder = prepared_study(tmp_path_factory.mktemp("models") / "study", {RAW_FILE: orders()})
    (clean_folder,) = folder.glob("clean-*")
    write_causal_graph(order_graph(clean_folder.name), folder)
    run = new_explore_run(folder, TARGETS, slug="models")
    write_side_files(folder)
    visits_dataset = prepare_visits(folder)
    edit_run_file(run._folder, every_model)
    edit_run_file(run._folder, lambda content: explore_the_visits(
        content, visits_dataset, [*TARGETS, UNTIL_CLOSED]))
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    return Explored(study_folder=folder, run_folder=run._folder)


def model_of_script(script: Path) -> str:
    """The identifier of the model of the Replay script, or the predicting one, at `script`."""
    recipe = json.loads(script.with_suffix(".json").read_text(encoding="utf-8"))
    return recipe.get("identifier", recipe["model"])


def ran_without_the_toolbox(scripts: Iterable[Path], folder: Path) -> dict[str, Replayed]:
    """What each of `scripts` left, by its model, run in one Python that starts in `folder`."""
    paths = [str(path) for path in scripts]
    folder.mkdir(exist_ok=True)
    ran = fresh_python(RUN_EACH, paths, folder)
    assert ran.returncode == 0, ran.stderr
    printed = json.loads((folder / "printed.json").read_text(encoding="utf-8"))
    left = {}
    for name in paths:
        path = Path(name)
        result = path.with_name(f"{path.stem}-result.json")
        left[model_of_script(path)] = Replayed(
            result=json.loads(result.read_text(encoding="utf-8")) if result.is_file() else None,
            printed=printed[name])
    return left


@pytest.fixture(scope="module")
def replays(walk: Explored, tmp_path_factory: pytest.TempPathFactory) -> dict[str, Replayed]:
    """What every script of the walk left, by its model."""
    return ran_without_the_toolbox(walk.scripts.values(), tmp_path_factory.mktemp("away"))


def model_of(target: str, name: str) -> str:
    """The model `name` of `target`, such as "ols (full)", as its card and script are named."""
    return f"{id_name_of(target)}-{id_name_of(name)}"


def published_scores_of(walk: Explored, target: str, name: str
                        ) -> dict[tuple[str, str, str], float]:
    """Each finite score, and end of its interval, that the packet's tables give the model
    `name` of `target`, by part, class ("" for the whole Target) and measure."""
    scores = {}
    for part, table_name in SCORE_TABLES.items():
        if part == "confirmation" and target == UNTIL_CLOSED:
            continue
        table = walk.table(table_name, target)
        last_label = "events" if target == UNTIL_CLOSED else "units"
        measures = list(table)[list(table).index(last_label) + 1:]
        for row in table[table["model"] == name].to_dict("records"):
            for measure in measures:
                if row[measure] != "" and math.isfinite(float(row[measure])):
                    scores[part, str(row.get("class", "")), measure] = float(row[measure])
    return scores


def assert_it_matches(walk: Explored, target: str, name: str, ran: Replayed) -> None:
    """The script of the model `name` of `target` made each score the packet's tables give the
    model again, within the tolerance, and says just that it matches."""
    model = model_of(target, name)
    assert ran.result is not None, f"{model}: {ran.printed}"
    assert ran.result["verdict"] == "matches", f"{model}: {ran.result['differences']}"
    found = {(score["part"], score.get("class", ""), score["measure"]): score
             for score in ran.result["scores"]}
    expected = published_scores_of(walk, target, name)
    assert expected, model
    assert {part for part, *_ in found} == {part for part, *_ in expected}, model
    for (part, label, measure), value in expected.items():
        # A score of the whole Target is in the table once for each class.
        score = found.get((part, label, measure), found.get((part, "", measure)))
        assert score is not None, (model, part, label, measure)
        assert score["published"] == pytest.approx(value, rel=1e-9), (model, score)
        assert score["reproduced"] == pytest.approx(value, rel=TOLERANCE, abs=1e-9), (
            model, score)


# --- Every kind of model ----------------------------------------------------------------------


@pytest.mark.parametrize(("row", "target_type"), KINDS,
                         ids=[f"{row}-{target_type}" for row, target_type in KINDS])
def test_every_kind_of_model_replays_without_the_toolbox(
        walk: Explored, replays: dict[str, Replayed], row: str, target_type: str) -> None:
    """Plain, and at the settings the search chose where the search fits the model. A model
    added to the Model library fails here until a script can make it again."""
    target = TARGET_OF_TYPE[target_type]
    names = [name for name in walk.table("model-scores", target)["model"].unique()
             if name.partition(" (")[0] == row]
    # The study's own check: the run fitted each of the ways this test is about.
    if row != "qda" or TARGETS[target] != MIXED:
        assert f"{row} (full)" in names
    if row not in {*NOT_SEARCHED, DRAWN}:
        assert [name for name in names if "(searched " in name]
    for name in names:
        model = model_of(target, name)
        assert model in replays, f"The packet has no Replay script for {model}."
        assert_it_matches(walk, target, name, replays[model])


def test_the_run_drew_settings_and_made_up_rows_no_plain_fit_has(walk: Explored) -> None:
    """The study's own check: the scripts above cover more than plain fits."""
    cards = walk.cards().values()
    assert set(BALANCED.values()) <= {card["weights"]["class_balance"] for card in cards
                                      if card.get("weights")}
    for name, method in NOT_BALANCED.items():
        assert {card["weights"]["class_balance"] for card in cards
                if card["model"] == name} == {"none"}
        assert [row for row in run_log.read_log(walk.packet)
                if f"is pinned to {method} at class balance" in row.reason], name
    drawn = {setting["value"] for card in cards if card["model"] == DRAWN
             for setting in card["settings"] if setting["setting"] == "C"}
    assert drawn - {1.0}


@pytest.mark.parametrize("row", [row for row, target_type in KINDS
                                 if target_type == "numeric" and row != NETWORK])
def test_every_kind_of_model_replays_on_what_explore_made(
        walk: Explored, replays: dict[str, Replayed], row: str) -> None:
    names = [name for name in walk.table("model-scores", VISIT_COST)["model"].unique()
             if name.partition(" (")[0] == row]
    assert names
    for name in names:
        model = model_of(VISIT_COST, name)
        assert model in replays, f"The packet has no Replay script for {model}."
        assert_it_matches(walk, VISIT_COST, name, replays[model])


def assert_each_replays(models: list[str], replays: dict[str, Replayed]) -> None:
    """There are `models`, and each one's script matches."""
    assert models, "The study's own check: no model of the run reads it."
    assert [model for model in models if model not in replays] == [], "They have no script."
    verdicts = {model: replays[model].result and replays[model].result["verdict"]
                for model in models}
    assert verdicts == dict.fromkeys(models, "matches")


@pytest.mark.parametrize("kind", [entry.name for entry in features.FEATURE_CATALOG])
def test_a_model_that_reads_a_feature_of_each_kind_replays(
        walk: Explored, replays: dict[str, Replayed], kind: str) -> None:
    """A kind added to the catalog fails here until the visits read one and a script makes
    it."""
    assert_each_replays([model for model, card in walk.cards().items()
                         if kind in {made["kind"] for made in card.get("features", [])}],
                        replays)


@pytest.mark.parametrize("fill", run_file.FILLS)
def test_a_model_that_reads_a_column_filled_each_way_replays(
        walk: Explored, replays: dict[str, Replayed], fill: str) -> None:
    filled = {column for column, how in FILLS.items() if how == fill}
    table = walk.table("model-fills", VISIT_COST)
    # The study's own check: the run filled rows of it so.
    assert filled & set(table.loc[(table["fill"] == fill) & (table["rows"] != "0"),
                                  "predictor"])
    assert_each_replays([model for model, card in walk.cards().items()
                         if card["target"] == VISIT_COST
                         and filled & {each["name"] for each in card["predictors"]}], replays)


@pytest.mark.parametrize("operation", [*run_file.TRAINING_OPERATIONS, "ratio"])
def test_a_model_that_reads_an_interaction_of_each_operation_replays(
        walk: Explored, replays: dict[str, Replayed], operation: str) -> None:
    assert_each_replays([model for model, card in walk.cards().items()
                         if operation in {item["operation"]
                                          for item in card.get("interactions", [])}],
                        replays)


@pytest.mark.parametrize("option", [search.PINNED_LIST, search.REDUCED_LIST])
def test_a_model_of_each_pinned_predictor_list_replays_on_what_explore_made(
        walk: Explored, replays: dict[str, Replayed], option: str) -> None:
    assert_each_replays([row.model for row in run_log.read_log(walk.packet)
                         if row.action == "model_fitted" and row.target == VISIT_COST
                         and row.parameters["search_list"] == option], replays)


def test_each_model_shown_or_confirmed_has_a_script_and_none_is_said_to_wait(
        walk: Explored) -> None:
    named = {model_of(UNTIL_CLOSED, "baseline (full)")}
    for target in [*TARGETS, VISIT_COST, UNTIL_CLOSED]:
        # A Target of several classes has a Leaderboard for each.
        boards = sorted((walk.packet / "table").glob(f"leaderboard-{id_name_of(target)}*.csv"))
        assert boards, target
        names = set().union(*(table_at(path)["model"] for path in boards))
        if target != UNTIL_CLOSED:
            names |= set(walk.table("confirmation-scores", target)["model"])
        named |= {model_of(target, name) for name in names}
    # Any other model has one by its name, which is its Model card's.
    assert sorted((named | set(walk.cards())) - set(walk.scripts)) == []
    readme = (walk.packet / "README.md").read_text(encoding="utf-8")
    for text in (report_text_of(walk.run_folder), readme):
        assert "no Replay script, because" not in text


def report_text_of(run_folder: Path) -> str:
    """The words of the run's published Report."""
    pages = [run_folder / "overview.html", *published_generation(run_folder).glob("*.html")]
    text = " ".join(re.sub(r"<[^>]+>", " ", page.read_text(encoding="utf-8"))
                    for page in pages)
    return " ".join(text.split())


def test_a_bayesian_network_s_script_says_why_it_fits_one_regression(walk: Explored) -> None:
    """A reader who opens a Bayesian network's script finds a plain regression, so it says that
    this is the network's part for the Target, on the columns the graph gives it."""
    for target in TARGETS:
        model = model_of(target, f"{NETWORK} (full)")
        said = said_in(walk.scripts[model])
        assert f"the graph you drew or accepted ({GRAPH})" in said, model
        assert "its Predictors come from that graph" in said, model
    assert "the graph you drew" not in said_in(walk.scripts["order_value-ols-full"])


def said_in(script: Path) -> str:
    """The comments of `script`, on one line."""
    lines = script.read_text(encoding="utf-8").splitlines()
    return " ".join(line.strip().removeprefix("# ") for line in lines
                    if line.strip().startswith("#"))


# --- Why a model has no script ----------------------------------------------------------------


@pytest.fixture(scope="module")
def orders_dataset(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A Clean dataset of three columns."""
    table = pd.DataFrame({"order_value": ["1", "2"], "distance_km": ["3", "4"],
                          "site": ["north", "south"]})
    types = {"order_value": {"type": "numeric"}, "distance_km": {"type": "numeric"},
             "site": {"type": "categorical"}}
    return write_clean_dataset(tmp_path_factory.mktemp("waiting"), table, types,
                               name="clean-orders-1", unit_key=None)


def logged_ols(folder: Path, card: dict[str, object] | None = None, *,
               name: str = "distance_km",
               lineage: list[LineageEntry] | None = None, top_levels: object = None,
               types: dict[str, str] | None = None,
               derived_set: str | None = None) -> list[LogRow]:
    """The run log's rows of an OLS of `order_value` on the column `name` of the Clean dataset
    in `folder`, with these parts of its Model card, of prepare's Lineage and types, and of the
    levels explore read. `derived_set` holds the column where one does."""
    kinds = {"order_value": "numeric"} | (types or {})
    origin = CleanOrigin(folder=folder, sources=[], scripts=[],
                         types={column: {"type": kind} for column, kind in kinds.items()},
                         lineage=lineage or [])
    profile = {"target": "order_value", "target_type": "numeric", "unit_key": None,
               "time_to_event": None, "types": kinds, "dataset": "clean-orders-1",
               "top_levels": {name: top_levels} if top_levels else {}}
    fitted = {"model_id": "order_value-ols-full", "target": "order_value", "model": "ols",
              "predictor_set": "full", "predictors": [{"name": name}], "settings": []}
    rows: list[LogRow] = []
    prepared = steps_explore_run_log._PreparedColumns(
        origin=origin, saved=steps_explore_run_log._saved_columns_of(origin), made={})
    steps_explore_run_log._log_dataset(rows, folder, is_one_of_several=False)
    steps_explore_run_log._log_target(rows, ArtifactData(
        id="profile:explore-order_value", kind="test result", title="", caption="", n=2,
        data=profile))
    for column, held_by in (("order_value", None), (name, derived_set)):
        steps_explore_run_log._log_column(rows, prepared, profile, column, made=None,
                                          reason="It was so.", derived_set=held_by)
    steps_explore_run_log._log_constants(
        rows, StepInputs(run_file=starting_run_file("explore")), "order_value")
    steps_explore_run_log._log_fit(rows, fitted | (card or {}), {}, {"training": 2})
    return rows


def waiting_model(folder: Path, card: dict[str, object] | None = None, **parts: object
                  ) -> replay_recipe.ReplayedModel:
    """The OLS of `logged_ols`, as its recipe is made from."""
    model = replay_recipe.replayed_model_of(logged_ols(folder, card, **parts),
                                            "order_value-ols-full")
    return dataclasses.replace(model, scores=[
        {"part": "validation", "measure": "median_error", "value": 1.0}])


def test_the_reason_names_the_change_prepare_made_to_a_column(orders_dataset: Path) -> None:
    change = LineageEntry(
        column="km_boxcox", step="suite_transforms", raw_columns=["km"],
        decision_id="transform:km", reason="km by Box–Cox with λ 0.5 (its square root), so its "
                                           "long tail pulls less on a straight-line fit.")
    reason = replay_recipe.reason_without_script_of(
        waiting_model(orders_dataset, name="km_boxcox", lineage=[change]))
    assert "km_boxcox" in reason and "km by Box–Cox with λ 0.5 (its square root)" in reason
    assert not reason.endswith(".")


def test_a_category_cut_to_its_top_levels_waits_for_nothing(orders_dataset: Path) -> None:
    """Its script cuts it to the levels the log names (part 2b)."""
    model = waiting_model(orders_dataset, name="site", types={"site": "categorical"},
                          top_levels={"levels": ["north", "south"], "other": "elsewhere",
                                      "in_bulk": False})
    assert replay_recipe.reason_without_script_of(model) is None
    recipe = json.dumps(replay_recipe.recipe_of(model))
    for level in ("north", "south", "elsewhere"):
        assert f'"{level}"' in recipe


def test_the_reason_says_what_a_column_a_script_cannot_read_is(orders_dataset: Path) -> None:
    text = replay_recipe.reason_without_script_of(waiting_model(
        orders_dataset, name="remarks", types={"remarks": "free text"}))
    assert "remarks" in text and "free text" in text
    added = replay_recipe.reason_without_script_of(waiting_model(
        orders_dataset, name="visits_last"))
    assert "visits_last" in added and "after prepare" in added


def test_the_reason_names_the_derived_set_that_holds_a_column_and_what_to_do(
        orders_dataset: Path) -> None:
    study = orders_dataset.parent
    write_derived_set(study / "periods-weekly-1", orders_dataset,
                      {"period": pd.Series(pd.Categorical(["a", "b"]))}, lineage={})
    profile = {"derived_sets": ["periods-weekly-1"]}
    assert steps_explore_run_log._derived_sets_of(study, profile) == {
        "period": "periods-weekly-1"}
    model = waiting_model(orders_dataset, name="period", derived_set="periods-weekly-1",
                          types={"period": "categorical"})
    reason = replay_recipe.reason_without_script_of(model)
    assert "it is a column of the Derived set periods-weekly-1, made after prepare" in reason
    assert ("run explore again on clean-orders-1 without periods-weekly-1 in the Run file's "
            "inputs.derived_sets and without period among the Predictors") in reason


def test_a_class_balance_no_script_does_is_named(orders_dataset: Path) -> None:
    """No run fits one yet, so this is for a balance the search is given later."""
    card = {"weights": {"class_balance": "balanced"}}
    model = waiting_model(orders_dataset, card, types={"distance_km": "numeric"})
    reason = replay_recipe.reason_without_script_of(model)
    assert "'balanced'" in reason and "can't do yet" in reason


def test_the_readme_names_a_model_that_waits_for_a_column_prepare_made(
        orders_dataset: Path, tmp_path: Path) -> None:
    model = waiting_model(orders_dataset, name="visits_last")
    reason = replay_recipe.reason_without_script_of(model)
    replay_recipe._write_replay_files(tmp_path, {"order_value-ols-full": model})
    readme = " ".join((tmp_path / "README.md").read_text(encoding="utf-8").split())
    assert f"`order_value-ols-full` has no Replay script, because {reason}." in readme
    assert "python replay/" not in readme


# --- The scripts that predict new rows (ticket 26) --------------------------------------------


def predicting_scripts_of(walk: Explored) -> dict[str, Path]:
    """Each script of the packet that predicts new rows, by its model."""
    return {model_of_script(path): path
            for path in sorted((walk.packet / "predict").glob("*-predict.py"))}


@pytest.fixture(scope="module")
def new_files(walk: Explored, tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """The Raw data of each of the run's datasets as a new file, its Targets left out, by the
    dataset's name."""
    folder = tmp_path_factory.mktemp("new")
    held = {"clean-orders-": orders().drop(columns=[*TARGETS, "closed_date"]),
            "clean-visits-": visits().drop(columns=VISIT_COST)}
    files = {}
    for start, table in held.items():
        (dataset,) = walk.study_folder.glob(f"{start}*")
        files[dataset.name] = folder / f"{dataset.name}.csv"
        table.to_csv(files[dataset.name], index=False)
    return files


@pytest.fixture(scope="module")
def predicted(walk: Explored, new_files: dict[str, Path],
              tmp_path_factory: pytest.TempPathFactory) -> dict[str, Predicted]:
    """What every predicting script of the walk gave for its dataset's new file, by model."""
    folder = tmp_path_factory.mktemp("predicted")
    cards = walk.cards()
    scripts = predicting_scripts_of(walk)
    left = predicted_by_each([[script, new_files[dataset_of(walk, cards[model])],
                               folder / f"{model}.csv"]
                              for model, script in scripts.items() if model in cards], folder)
    return dict(zip([model for model in scripts if model in cards], left, strict=True))


def dataset_of(walk: Explored, card: dict[str, object]) -> str:
    """The name of the Clean dataset that the model of `card` was fitted on."""
    start = "clean-visits-" if card["target"] == VISIT_COST else "clean-orders-"
    (dataset,) = walk.study_folder.glob(f"{start}*")
    return dataset.name


@pytest.mark.parametrize("row", [row.name for row in FITTED if row.name != "cox"])
def test_every_kind_of_model_predicts_the_rows_held_back_as_the_run_did(
        walk: Explored, predicted: dict[str, Predicted], row: str) -> None:
    """A model added to the Model library fails here until a script can predict with it."""
    places = table_at(walk.packet / "rows.csv")
    published = {model: published_predictions_of(walk.run_folder, card)
                 for model, card in walk.cards().items()
                 if card["model"] == row and "weight_files" in card}
    assert published
    assert min(len(expected) for expected in published.values()) > 100
    assert_each_predicts(list(published), predicted)
    for model, expected in published.items():
        own = places[places["clean_dataset"] == dataset_of(walk, walk.cards()[model])]
        rows = own["row"].astype(int).to_numpy()[expected.index]
        assert_it_predicts(predicted[model].table.iloc[rows], expected, model)


def assert_each_predicts(models: list[str], predicted: dict[str, Predicted]) -> None:
    """Each of `models` has a script that wrote its predictions."""
    assert [model for model in models if model not in predicted] == [], (
        "The packet has no script that predicts with them.")
    assert {model: predicted[model].printed for model in models
            if predicted[model].table is None} == {}


def test_cox_predicts_the_shares_the_toolbox_does(
        walk: Explored, new_files: dict[str, Path], predicted: dict[str, Predicted]) -> None:
    model = model_of(UNTIL_CLOSED, "cox (full)")
    written = opened_run(walk.study_folder, "models").model(
        UNTIL_CLOSED, "cox", "full").predict(new_files[dataset_of(walk, walk.cards()[model])])
    expected = table_at(written)
    shares = [name for name in expected if name.startswith("share_without_event_")]
    assert shares
    assert_each_predicts([model], predicted)
    assert_it_predicts(predicted[model].table,
                       expected[shares].replace("", "nan").astype(float), model)


def test_cox_s_script_says_which_day_no_training_unit_was_followed_to(
        walk: Explored, new_files: dict[str, Path], tmp_path: Path) -> None:
    """The walk's recipe, with the step a card with no share at 365 days gives."""
    folder = tmp_path / "study"
    shutil.copytree(walk.study_folder, folder)
    model = model_of(UNTIL_CLOSED, "cox (full)")
    copied = Explored(study_folder=folder, run_folder=folder / walk.run_folder.name)
    recipe = predicting_scripts_of(copied)[model].with_suffix(".json")
    content = json.loads(recipe.read_text(encoding="utf-8"))
    assert "note_no_share" not in {step["function"] for step in content["steps"]}
    content["steps"].append({"function": "note_no_share", "parameters": {"days": [365]}})
    recipe.write_text(json.dumps(content), encoding="utf-8")
    script, _ = write_predict_script(recipe)
    new = new_files[dataset_of(walk, walk.cards()[model])]
    (left,) = predicted_by_each([[script, new, tmp_path / "written.csv"]], tmp_path / "away")
    assert left.table is not None, left.printed
    has_shares = left.table["share_without_event_30_days"] != ""
    assert has_shares.any()
    said = left.table["check_this_row"].str.contains(
        "no share at 365 days, which is past the last day a Training Unit was followed")
    assert (said == has_shares).all()


@pytest.mark.parametrize("target", ["order_value", "items"])
def test_each_interval_is_the_toolbox_s(
        walk: Explored, new_files: dict[str, Path], predicted: dict[str, Predicted],
        target: str) -> None:
    """On every row, those with a missing value and no prediction among them."""
    ends = ["prediction_interval_low", "prediction_interval_high"]
    by_the_toolbox = {}
    for model, card in walk.cards().items():
        if (card["target"] == target and card["predictor_set"] == "full"
                and "weight_files" in card and card.get("conformal")):
            written = opened_run(walk.study_folder, "models").model(
                target, card["model"], "full").predict(new_files[dataset_of(walk, card)])
            by_the_toolbox[model] = table_at(written)[ends].replace("", "nan").astype(float)
    assert by_the_toolbox
    assert_each_predicts(list(by_the_toolbox), predicted)
    for model, expected in by_the_toolbox.items():
        assert_it_predicts(predicted[model].table, expected, model)


@pytest.mark.parametrize("row", [NETWORK, "ols"])
def test_a_skewed_target_s_interval_holds_the_share_it_was_calibrated_for(
        walk: Explored, predicted: dict[str, Predicted], row: str) -> None:
    """The width has to be calibrated on the same two lines a prediction's interval is measured
    from. The network's are lines of the columns its graph gives it, and no other model's."""
    model = model_of("order_value", f"{row} (full)")
    own = walk.table("prediction-intervals", "order_value").set_index("model").loc[
        [f"{row} (full)"]]
    assert set(own["quantile_ends"]) == {"True"}, "The study's own check: the Target is skewed."
    assert set(own.loc[own["grouping_column"] != "", "uses_pooled"]) == {"True"}
    pooled = own[own["grouping_column"] == ""].iloc[0]
    rows, columns, _ = rows_and_columns_of(walk, ["order_value"])
    mark = "models_read:order_value" + (f":{NETWORK}" if row == NETWORK else "")
    validation = np.flatnonzero((rows["part"] == "validation") & rows[mark])
    assert len(validation) == int(pooled["validation_rows"])
    table = predicted[model].table.iloc[rows["row"].astype(int).to_numpy()[validation]]
    low, high = (table[f"prediction_interval_{end}"].astype(float).to_numpy()
                 for end in ("low", "high"))
    actual = columns["order_value"].to_numpy(dtype=float)[validation]
    is_held = (low - 1e-9 <= actual) & (actual <= high + 1e-9)
    assert is_held.sum() == math.ceil(
        (len(validation) + 1) * float(pooled["target_coverage"]))


def test_a_model_with_no_predicting_script_is_named_with_the_reason(walk: Explored) -> None:
    """One the run saved no weights of: a fit the search ruled out, or the baseline of a time
    until an event."""
    without = set(walk.scripts) - set(predicting_scripts_of(walk))
    assert without < set(walk.scripts), "The packet has no script that predicts."
    assert not {model for model, card in walk.cards().items()
                if "weight_files" in card} & without
    lines = (walk.packet / "README.md").read_text(encoding="utf-8").splitlines()
    unnamed = {model for model in without if not [
        line for line in lines if f"`{model}`" in line and "predict" in line
        and "because" in line]}
    assert unnamed == set()


# --- Cox, which has no Confirmation score -----------------------------------------------------


@pytest.mark.parametrize("row", ["cox", "baseline"])
def test_a_time_to_event_s_script_says_there_is_no_confirmation_score(
        replays: dict[str, Replayed], row: str) -> None:
    model = model_of(UNTIL_CLOSED, f"{row} (full)")
    assert model in replays, f"The packet has no Replay script for {model}."
    ran = replays[model]
    assert {score["part"] for score in ran.result["scores"]} == {"validation"}
    assert {score["measure"] for score in ran.result["scores"]} == {
        "harrell_c", "harrell_c_low", "harrell_c_high"}
    sentences = re.split(r"(?<=\.)\s", " ".join(ran.printed.split()))
    assert [sentence for sentence in sentences if "Confirmation" in sentence
            and re.search(r"\b(no|not|never|only|alone)\b|n't\b", sentence)], ran.printed


# --- The rows the models read -----------------------------------------------------------------


def rows_and_columns_of(walk: Explored, names: list[str]
                        ) -> tuple[pd.DataFrame, dict[str, pd.Series], np.ndarray]:
    """The packet's `rows.csv` with its marks as yes or no, the Clean dataset's columns
    `names`, and which rows the Split kept."""
    rows = table_at(walk.packet / "rows.csv")
    for name in rows:
        if name.startswith("models_read:"):
            assert set(rows[name]) <= {"True", "False"}, name
            rows[name] = rows[name] == "True"
    (folder,) = walk.study_folder.glob("clean-orders-*")
    rows = rows[rows["clean_dataset"] == folder.name].reset_index(drop=True)
    columns = open_clean_dataset(folder, [*names, LEFT_OUT_COLUMN])
    return rows, columns, ~columns[LEFT_OUT_COLUMN].to_numpy(dtype=bool)


def test_the_rows_file_marks_the_rows_a_time_to_event_s_models_read(walk: Explored) -> None:
    """Its models read each Training and Validation row that the Split kept and that holds
    every number, so the mark is of what they read and not of what other Targets' do."""
    rows, columns, kept = rows_and_columns_of(walk, ["order_date", *NUMBERS])
    mark = f"models_read:{UNTIL_CLOSED}"
    assert mark in rows, list(rows)
    whole = np.logical_and.reduce([columns[name].notna() for name in ["order_date", *NUMBERS]])
    assert not (rows[mark] & ~whole).any()
    # The study's own check: the Split left out rows the models would otherwise read.
    assert (whole & ~kept & (rows["part"] == "training")).any()
    assert not (rows[mark] & ~kept).any()
    card = walk.cards()[model_of(UNTIL_CLOSED, "cox (full)")]
    assert (rows[mark] & (rows["part"] == "training")).sum() == card["training_units"]
    scored = walk.table("model-scores", UNTIL_CLOSED)["rows"].astype(int)
    assert set(scored) == {(rows[mark] & (rows["part"] == "validation")).sum()}


@pytest.mark.parametrize("target", TARGETS)
def test_the_rows_file_marks_the_rows_a_bayesian_network_read(walk: Explored,
                                                              target: str) -> None:
    rows, columns, kept = rows_and_columns_of(walk, [target, *GRAPH_PARENTS])
    mark = f"models_read:{target}:{NETWORK}"
    assert mark in rows, list(rows)
    whole = kept & np.logical_and.reduce(
        [columns[name].notna() for name in [target, *GRAPH_PARENTS]])
    assert not (rows[mark] & ~whole).any()
    training = (rows["part"] == "training").to_numpy()
    assert rows.loc[training, mark].tolist() == whole[training].tolist()
    # The other models read rows with no fuel price, and the network rows with no weight.
    assert (rows.loc[training, mark] != rows.loc[training, f"models_read:{target}"]).any()


def test_the_rows_file_keeps_each_model_s_rows_where_the_network_shares_none(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With no Validation row both can predict, the run skips the network and scores the others
    on their own rows, so their mark must not lose them."""
    parts = {"_model_rows_again_of": [0, 1, 1, -1], "_network_curve_rows_of": [0, -1, -1, 1]}
    for name, part in parts.items():
        rows = SimpleNamespace(part=np.array(part))
        monkeypatch.setattr(report_publish, name, lambda *_, rows=rows, **__: rows)
    inputs = StepInputs(run_file=starting_run_file("explore"), study_folder=tmp_path)
    marks = report_publish._rows_models_read(inputs, {"target": "late"},
                                             {"causal_graph": GRAPH})
    assert marks["models_read:late"].tolist() == [True, True, True, False]


def study_of_size(folder: Path, rows: int) -> tuple[Path, dict[str, object]]:
    """A Study whose Clean dataset has `rows` orders, a graph over it, and the explore profile
    of its time until an event."""
    rng = np.random.default_rng(5)
    study = folder / str(rows)
    study.mkdir()
    opened = pd.Timestamp("2024-01-01") + pd.to_timedelta(rng.integers(0, 300, rows), "D")
    closed = opened + pd.to_timedelta(rng.integers(1, 90, rows), "D")
    table = pd.DataFrame({
        "order_id": [f"o{number:07d}" for number in range(rows)],
        "opened": opened.strftime("%Y-%m-%d"), "closed": closed.strftime("%Y-%m-%d")})
    types = {"order_id": {"type": "identifier"}, "opened": {"type": "date"},
             "closed": {"type": "date"}}
    for name in [*GRAPH_PARENTS, "order_value"]:
        table[name] = np.char.mod("%.3f", rng.normal(50, 9, rows))
        types[name] = {"type": "numeric"}
    write_clean_dataset(study, table, types, name="clean-sized-1", unit_key="order_id")
    trip, order = (Node(name=name, datasets=[AttachedDataset(
        dataset="clean-sized-1", columns=columns, unit_key="order_id")])
        for name, columns in (("trip", GRAPH_PARENTS), ("order", ["order_value"])))
    write_causal_graph(CausalGraph(version=GRAPH, edges=[("trip", "order")],
                                   nodes=[trip, order]), study)
    return study, {
        "dataset": "clean-sized-1", "derived_sets": [], "top_levels": {},
        "unit_key": "order_id", "target": "order_value", "predictors": GRAPH_PARENTS,
        "time_to_event": {"start": "opened", "end": "closed"},
        "types": dict.fromkeys(GRAPH_PARENTS, "numeric")}


@pytest.mark.scaling
@pytest.mark.parametrize("read", ["a time to event", "a Bayesian network"])
def test_the_rows_a_mark_reads_again_scale_with_the_rows(tmp_path: Path, read: str) -> None:
    """What publishing reads again for `rows.csv`'s two new marks: the rows and columns of the
    follow-up, and those of the graph's Target and its parents. Neither fits a model."""
    studies = {rows: study_of_size(tmp_path, rows) for rows in scaling.ROWS}

    def job_at(rows: int) -> Callable[[], object]:
        study, profile = studies[rows]
        if read == "a time to event":
            return partial(followed_rows_mark_of, study, profile)
        return partial(_network_curve_rows_of, study, profile, {"settings": {}}, GRAPH, seed=0,
                       level=0.95)

    scaling.check_time_scales(job_at, scaling.ROWS)
    scaling.check_peak_grows_at_most(job_at, scaling.ROWS, scaling.COLUMN_COPIES_BYTES)


@pytest.mark.scaling
def test_reading_the_log_for_recipes_scales_with_the_models(orders_dataset: Path) -> None:
    """Each model reads its own rows of the log and those they share, so twice the models take
    twice the time."""
    *shared, fitted = logged_ols(orders_dataset)

    def job_at(count: int) -> Callable[[], object]:
        rows = [*shared, *(dataclasses.replace(fitted, number=len(shared) + place + 1,
                                               model=f"order_value-ols-{place}")
                           for place in range(count))]
        assert len(replay_recipe._replayed_models_in(rows)) == count
        return partial(replay_recipe._replayed_models_in, rows)

    scaling.check_time_scales(job_at, (500, 1_000), turns=5)


@pytest.mark.scaling
def test_the_units_of_copies_scale_with_the_rows(tmp_path: Path) -> None:
    """What the log's step and publishing each read for a feature learned by Unit: the Split's
    Units and the Unit key's, to tell whether they are the same."""
    jobs = {}
    for rows in scaling.ROWS:
        typed, folder = tmp_path / f"typed-{rows}", tmp_path / f"clean-units-{rows}"
        units = np.random.default_rng(5).integers(0, rows // 4, rows)
        names = pd.Series(units).map("c{:07d}".format)
        cache.write_column_cache([pd.DataFrame({"customer": names})],
                                 {"customer": {"type": "identifier"}}, typed)
        (tmp_path / "run.json").write_text("{}", encoding="utf-8")
        write_dataset_folder(
            folder, cache_folder=typed, cached_columns=["customer"], new_columns={},
            part=pd.Series(["training"] * rows), lineage={}, profile={},
            run_file=tmp_path / "run.json", split_units=units)
        jobs[rows] = partial(
            steps_explore_run_log.units_with_copies_of, tmp_path,
            {"dataset": folder.name, "split_unit": "customer"},
            {"features": [{"kind": "target encoding"}]})
        # The two give the same Units, so each pair of their numbers is looked at.
        assert jobs[rows]() is None
    scaling.check_time_scales(jobs.__getitem__, scaling.ROWS, turns=5)
    scaling.check_peak_grows_at_most(jobs.__getitem__, scaling.ROWS,
                                     scaling.COLUMN_COPIES_BYTES)


# --- What a script holds ----------------------------------------------------------------------


def test_every_kind_of_model_s_script_is_made_again_from_the_run_log(walk: Explored,
                                                                     tmp_path: Path) -> None:
    assert files_not_made_again(walk.packet, tmp_path / "again") == []


def functions_in(text: str) -> dict[str, str]:
    """The source of each function the module text `text` defines outside a class, by name."""
    lines = text.splitlines()
    return {node.name: "\n".join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)}


def for_each_script(walk: Explored, check: Callable[[str, str], object]) -> dict[str, object]:
    """What `check` finds in the text of each script and of its functions file, by its model,
    where it finds anything."""
    assert len(walk.scripts) > len(KINDS)
    files = {functions_file_of(path) for path in walk.scripts.values()}
    # Each script has a file of its own, and there is no other.
    assert len(files) == len(walk.scripts)
    assert files == set((walk.packet / "replay").glob("*_functions.py"))
    found = {model: check(path.read_text(encoding="utf-8"),
                          functions_file_of(path).read_text(encoding="utf-8"))
             for model, path in walk.scripts.items()}
    return {model: item for model, item in found.items() if item}


def test_a_script_holds_its_steps_and_one_call_and_nothing_else(walk: Explored) -> None:
    def beside_the_steps(script: str, _: str) -> list[str]:
        opening, path, imported, steps, call = ast.parse(script).body
        assert isinstance(opening.value, ast.Constant)
        assert ast.unparse(path) == "from pathlib import Path"
        assert isinstance(imported, ast.ImportFrom)
        assert steps.name == "make_again"
        assert ast.unparse(call) == ("if __name__ == '__main__':\n"
                                     "    run_and_compare(make_again, __file__)")
        return [line for line in script.splitlines() if len(line) > replay_script.LINE_WIDTH]

    assert for_each_script(walk, beside_the_steps) == {}


def test_a_script_s_files_hold_only_the_functions_its_model_needs(walk: Explored) -> None:
    def unused(script: str, beside: str) -> set[str]:
        functions = functions_in(beside)
        tree = ast.parse(script)
        (imported,) = [{alias.name for alias in node.names} for node in tree.body
                       if isinstance(node, ast.ImportFrom) and node.module != "pathlib"]
        called = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
        assert imported <= called
        assert imported - {"ROWS_FILE", "RAW_STATISTICS"} <= set(functions)
        # Constants and classes of a script can name a function too.
        named = {name: {node.id for node in ast.walk(ast.parse(source))
                        if isinstance(node, ast.Name)} for name, source in functions.items()}
        reached, waiting = set(), list(imported & set(functions))
        while waiting:
            name = waiting.pop()
            if name not in reached:
                reached.add(name)
                waiting += named[name] & set(functions)
        return set(functions) - reached

    assert for_each_script(walk, unused) == {}


def learned_numbers_in(value: object) -> set[float]:
    """Each number with a fraction anywhere in `value`: a whole one, such as a count of bins,
    can be a setting too."""
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list | tuple):
        return set().union(*(learned_numbers_in(item) for item in value))
    return {value} if isinstance(value, float) and not value.is_integer() else set()


def test_a_recipe_holds_nothing_a_feature_or_fill_learned_on_training(walk: Explored) -> None:
    """The script works each one out again from the Training rows, which shows how it was
    made."""
    learned = set(walk.table("model-fills", VISIT_COST)["value"]) - {"(missing)"}
    learned = {float(value) for value in learned if not float(value).is_integer()}
    for card in walk.cards().values():
        for made in card.get("features", []):
            learned |= learned_numbers_in({
                name: value for name, value in made["parameters"].items()
                if name in ("bounds", "centres", "edges", "knots", "loadings", "mapping",
                            "source_fill", "training_means")})
    assert len(learned) > 20
    recipes = {model: json.loads(script.with_suffix(".json").read_text(encoding="utf-8"))
               for model, script in walk.scripts.items()}
    assert {model for model in recipes if model.startswith(f"{VISIT_COST}-ols")}
    held = {model: learned & learned_numbers_in(recipe["steps"])
            for model, recipe in recipes.items()}
    assert {model: found for model, found in held.items() if found} == {}


def test_a_script_makes_each_feature_in_one_step_that_names_it(walk: Explored) -> None:
    unnamed = {}
    for model, card in walk.cards().items():
        assert model in walk.scripts, model
        steps = ast.parse(walk.scripts[model].read_text(encoding="utf-8")).body[3].body
        calls = [{node.value for node in ast.walk(step) if isinstance(node, ast.Constant)}
                 for step in steps
                 if isinstance(step, ast.Expr) and isinstance(step.value, ast.Call)]
        # The steps that name several columns, such as those of a bag of words, name what they
        # are made from.
        single = [made["names"][0] for made in card.get("features", [])
                  if len(made["names"]) == 1]
        found = [name for name in single if sum(name in named for named in calls) != 1]
        if found:
            unnamed[model] = found
    assert unnamed == {}


def test_a_script_names_only_the_columns_its_own_model_needs(walk: Explored) -> None:
    beyond = {}
    for model, card in walk.cards().items():
        if card["target"] != VISIT_COST:
            continue
        needed = {VISIT_COST, card["design"]["unit_key"]}
        needed |= {each["name"] for each in card["predictors"]}
        for made in [*card.get("features", []), *card.get("interactions", [])]:
            needed |= {*made.get("sources", []), *made.get("columns", [])}
        assert model in walk.scripts, model
        script = ast.parse(walk.scripts[model].read_text(encoding="utf-8"))
        named = {node.value for node in ast.walk(script) if isinstance(node, ast.Constant)}
        if found := named & set(visits()) - needed:
            beyond[model] = found
    assert beyond == {}


def test_a_script_compares_the_version_of_each_library_it_imports(walk: Explored) -> None:
    installed = metadata.packages_distributions()

    def not_compared(_: str, text: str) -> set[str]:
        imported, compared = set(), []
        for node in ast.parse(text).body:
            if isinstance(node, ast.Import):
                imported |= {alias.name.partition(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add(node.module.partition(".")[0])
            elif isinstance(node, ast.Assign) and node.targets[0].id == "PACKAGES":
                compared = ast.literal_eval(node.value)
        packages = {installed[name][0] for name in imported - sys.stdlib_module_names}
        return packages ^ set(compared)

    assert for_each_script(walk, not_compared) == {}


def test_a_script_s_copy_of_the_toolbox_s_code_is_the_original_s_text(walk: Explored) -> None:
    """A function that a functions file holds under the name of one in the Toolbox is that one,
    letter for letter. The ordered Logit's fit is the Toolbox's own, so its file holds one."""
    own = Path(replay_functions.__file__).resolve()
    originals = {}
    for path in TOOLBOX.rglob("*.py"):
        if path != own:
            for name, source in functions_in(path.read_text(encoding="utf-8")).items():
                originals.setdefault(name, set()).add(source)

    def changed(_: str, text: str) -> set[str]:
        return {name for name, source in functions_in(text).items()
                if name in originals and source not in originals[name]}

    assert for_each_script(walk, changed) == {}
    ordered = walk.scripts[model_of("condition", "ordered_logit (full)")]
    copied = functions_in(functions_file_of(ordered).read_text(encoding="utf-8"))
    fitting = functions_in((TOOLBOX / "suite_models.py").read_text(encoding="utf-8"))
    assert [name for name, source in copied.items() if fitting.get(name) == source]


# --- Without the Raw data ---------------------------------------------------------------------


def test_without_the_raw_data_each_target_type_starts_from_the_clean_dataset(
        walk: Explored, tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(walk.study_folder, folder)
    for name in (RAW_FILE, VISITS_FILE):
        (folder / "raw" / name).unlink()
    copied = Explored(study_folder=folder, run_folder=folder / walk.run_folder.name)
    models = [model_of(target, name) for target, name in {
        "items": "poisson (full)", "late": "logit (full)",
        "carrier": "multinomial_logit (full)", "condition": "ordered_logit (full)",
        "order_value": f"{NETWORK} (full)", UNTIL_CLOSED: "cox (full)",
        VISIT_COST: "ols (full)"}.items()]
    assert set(models) <= set(copied.scripts)
    ran = ran_without_the_toolbox([copied.scripts[model] for model in models],
                                  tmp_path / "away")
    for model in models:
        result = ran[model].result
        assert result is not None, ran[model].printed
        assert result["verdict"] != "matches"
        assert "cleaning wasn't checked" in result["verdict"], model
        for score in result["scores"]:
            assert score["reproduced"] == pytest.approx(score["published"], rel=TOLERANCE,
                                                        abs=1e-9), (model, score)


# --- Models that straighten a skewed column, and pairs of straightened ones (ticket 42) -------


# The models that choose a preparation, by the Target of the small Study below each reads.
STRAIGHTENING = [(row, "cost") for row in ("ols", "quantile_median", "elastic_net",
                                           "linear_svr", "knn")]
STRAIGHTENING += [(row, "late") for row in ("logit", "linear_svm", "knn")]
SKEWED = {"amount": {"transform": "box_cox", "lambda": 0.0},
          "dose": {"transform": "yeo_johnson", "lambda": -0.25}}
STRAIGHTENED_PAIRS = [
    {"name": "amount times dose", "operation": "centered product",
     "columns": ["amount", "dose"], "notes": "",
     "parameters": {"centers": [3.0, 0.5], "straightened": SKEWED}},
    *({"name": f"amount {word} site", "operation": operation, "columns": ["amount", "site"],
       "notes": "", "parameters": {"straightened": {"amount": SKEWED["amount"]}}}
      for word, operation in (("by", "slope by level"), ("less", "deviation from group")))]


def skewed_orders() -> pd.DataFrame:
    """Synthetic orders as Raw data: two numbers with a long right tail, one with zeros, a
    site, and a number and a yes/no Target that rise with their logs."""
    rng = np.random.default_rng(42)
    rows = 900
    size, share, noise = rng.normal(size=(3, rows))
    site = rng.choice(["north", "south", "east"], rows)
    linear = 3 * size + 2 * share + (site == "north") * size
    dose = np.where(share < -1.5, 0, np.exp(share))
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, rows), "D")
    return pd.DataFrame({
        "order_id": [f"A{number:05d}" for number in range(rows)],
        "order_date": days.strftime("%Y-%m-%d"),
        "amount": np.char.mod("%.4f", np.exp(3 + size)), "dose": np.char.mod("%.4f", dose),
        "site": site, "cost": np.char.mod("%.3f", 50 + linear + noise),
        "late": np.where(linear + 2 * rng.logistic(size=rows) > 0, "yes", "no"),
    }, dtype=object)


def every_preparation(content: dict[str, object]) -> None:
    """Pin each model that chooses a preparation to the straightened columns, and give the
    plain fits each pair of them."""
    models = list(dict.fromkeys(row for row, _ in STRAIGHTENING))
    narrowed_run_file(content, models)
    content["combinations"] = STRAIGHTENED_PAIRS
    content["suite"] |= {
        "search": "default", "rounds": "off", "budget": "2 minutes", "interactions": 0,
        "pin": {row: {"preparation": "straightened", "interactions": 0} for row in models}}
    # Bins and curves of the same numbers would leave Logit no fit.
    content["decisions"] |= {f"feature:{target}:{kind}:{name}": decided("reject")
                             for target in ("cost", "late") for name in ("amount", "dose")
                             for kind in ("clipping", "quantile_bins", "splines")}


@pytest.fixture(scope="module")
def straightened(tmp_path_factory: pytest.TempPathFactory
                 ) -> tuple[Explored, dict[str, Replayed]]:
    """The skewed Study explored with each model straightened, and what every script left."""
    folder = prepared_study(tmp_path_factory.mktemp("skewed") / "study",
                            {RAW_FILE: skewed_orders()})
    run = new_explore_run(folder, dict.fromkeys(["cost", "late"], ["amount", "dose", "site"]),
                          slug="models")
    edit_run_file(run._folder, every_preparation)
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    explored = Explored(study_folder=folder, run_folder=run._folder)
    return explored, ran_without_the_toolbox(explored.scripts.values(),
                                             tmp_path_factory.mktemp("away"))


@pytest.mark.parametrize(("row", "target"), STRAIGHTENING)
def test_a_model_that_straightens_its_columns_replays(
        straightened: tuple[Explored, dict[str, Replayed]], row: str, target: str) -> None:
    explored, ran = straightened
    models = straightened_models_of(explored, row, target)
    assert_each_replays(models, ran)
    logged = [found for found in run_log.read_log(explored.packet)
              if found.action == "model_fitted" and found.model in models]
    assert logged and all("straightened" in json.dumps(found.parameters) for found in logged)


@pytest.mark.parametrize("pair", [item["name"] for item in STRAIGHTENED_PAIRS])
def test_a_model_that_reads_a_pair_of_straightened_columns_replays(
        straightened: tuple[Explored, dict[str, Replayed]], pair: str) -> None:
    explored, ran = straightened
    assert_each_replays([model for model, card in explored.cards().items()
                         if [item for item in card.get("interactions", [])
                             if item["name"] == pair and item["parameters"]["straightened"]]],
                        ran)


def straightened_models_of(explored: Explored, row: str, target: str) -> list[str]:
    """Each model of the kind `row` of `target` that reads its columns through a power."""
    models = [model for model, card in explored.cards().items()
              if (card["model"], card["target"]) == (row, target)
              and card.get("choices", {}).get("preparation") == "straightened"]
    assert models, "The study's own check: the run fitted none."
    return models


@pytest.fixture(scope="module")
def predicted_straightened(straightened: tuple[Explored, dict[str, Replayed]],
                           tmp_path_factory: pytest.TempPathFactory) -> dict[str, Predicted]:
    """What every predicting script of the skewed Study gave of all its orders, by model."""
    explored, _ = straightened
    folder = tmp_path_factory.mktemp("predicted")
    skewed_orders().drop(columns=["cost", "late"]).to_csv(folder / "new.csv", index=False)
    scripts = predicting_scripts_of(explored)
    left = predicted_by_each([[script, folder / "new.csv", folder / f"{model}.csv"]
                              for model, script in scripts.items()], folder)
    return dict(zip(scripts, left, strict=True))


def assert_predicts_as_the_run_did(explored: Explored, models: list[str],
                                   predicted: dict[str, Predicted]) -> None:
    """The script of each of `models` gives the rows held back what the run published."""
    assert models, "The study's own check: no model of the run reads it."
    assert_each_predicts(models, predicted)
    for model in models:
        card = explored.cards()[model]
        expected = published_predictions_of(explored.run_folder, card)
        rows = raw_rows_of(explored.run_folder, card, expected.index)
        assert_it_predicts(predicted[model].table.iloc[rows], expected, model)


@pytest.mark.parametrize(("row", "target"), STRAIGHTENING)
def test_a_model_that_straightens_its_columns_predicts_as_the_run_did(
        straightened: tuple[Explored, dict[str, Replayed]],
        predicted_straightened: dict[str, Predicted], row: str, target: str) -> None:
    explored, _ = straightened
    assert_predicts_as_the_run_did(explored, straightened_models_of(explored, row, target),
                                   predicted_straightened)


@pytest.mark.parametrize("pair", [item["name"] for item in STRAIGHTENED_PAIRS])
def test_a_model_that_reads_a_pair_of_straightened_columns_predicts_as_the_run_did(
        straightened: tuple[Explored, dict[str, Replayed]],
        predicted_straightened: dict[str, Predicted], pair: str) -> None:
    explored, _ = straightened
    assert_predicts_as_the_run_did(explored, [
        model for model, card in explored.cards().items()
        if [item for item in card.get("interactions", [])
            if item["name"] == pair and item["parameters"]["straightened"]]],
        predicted_straightened)


@pytest.mark.parametrize(("row", "target"), STRAIGHTENING)
def test_a_straightened_model_predicts_with_no_study_and_reads_a_number_too_low_for_its_power(
        straightened: tuple[Explored, dict[str, Replayed]], tmp_path: Path, row: str,
        target: str) -> None:
    """Box-Cox takes no number at or below 0. The run reads one below the smallest of Training
    as that smallest, which the script has to hold, with the power."""
    explored, _ = straightened
    model = straightened_models_of(explored, row, target)[0]
    card = explored.cards()[model]
    assert "box_cox" in json.dumps(card), "The study's own check: amount is read by its log."
    places = table_at(explored.packet / "rows.csv")
    used = places[(places["part"] == "training") & (places[f"models_read:{target}"] == "True")]
    raw = skewed_orders().drop(columns=["cost", "late"])
    lowest = min(raw["amount"].iloc[used["row"].astype(int)], key=float)
    new = raw.iloc[[3] * 4].reset_index(drop=True).assign(amount=["-5", "0", lowest, "60"])
    script = predicting_scripts_of(explored).get(model)
    assert script is not None, f"The packet has no script that predicts with {model}."
    table = predicted_alone(script, weights_of(explored.run_folder, card), new,
                            tmp_path / "alone")
    values = numbers_of(table, ["prediction" if target == "cost" else "chance_yes"]).ravel()
    np.testing.assert_allclose(values[:2], values[2], rtol=1e-9)
    assert abs(values[3] - values[2]) > 1e-3 * abs(values[2])
    assert table["outside_training"].tolist() == ["yes", "yes", "no", "no"]


def test_a_pair_the_search_straightened_is_logged_without_what_it_learned() -> None:
    def product(name: str) -> dict[str, object]:
        return {"name": name, "operation": "centered product", "columns": ["amount", "dose"],
                "parameters": {"centers": [3.0, 0.5], "straightened": SKEWED}, "made": [name]}

    rows = []
    setup = {"target": "cost", "features": [], "interactions": [product("asked")],
             "interaction_names": ["asked"], "search": {"interactions": [product("found")]}}
    steps_explore_run_log._log_interactions(
        rows, SimpleNamespace(levels={}), setup,
        [{"interactions": [product("asked"), product("found")]}])
    logged = {row.column: row.parameters["settings"] for row in rows}
    assert logged["asked"]["straightened"] == SKEWED, "a person's own, as the Run file says"
    # A script learns the power again, and must know which columns to straighten.
    assert set(logged["found"]["straightened"]) == {"amount", "dose"}
    assert "-0.25" not in json.dumps(logged["found"])
