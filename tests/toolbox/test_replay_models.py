"""A Replay script for every kind of model explore fits (0.6 build ticket 25, part 1).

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
- A model that waits for part 2, such as one that reads interactions, has no script, and the
  Report says "<model> has no Replay script yet, because ...".

The columns and features are those the first Replay script (ticket 24) could already read. All
the scripts run one after another in one Python that refuses to import the Toolbox.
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

from eda_helper import (replay_functions, replay_recipe, replay_script, report_publish,
                        steps_explore_run_log, suite_models)
from eda_helper.artifacts import id_name_of
from eda_helper.clean_dataset import LEFT_OUT_COLUMN, CleanOrigin, open_clean_dataset
from eda_helper.graph import AttachedDataset, CausalGraph, Node, write_causal_graph
from eda_helper.records import ArtifactData, LineageEntry, LogRow, StepInputs
from eda_helper.report_history import published_generation
from eda_helper.run_file import starting_run_file, target_name
from eda_helper.steps_explore import WITH_INTERACTIONS
from eda_helper.steps_explore_model_replay import _network_curve_rows_of
from eda_helper.steps_explore_model_time_to_event import followed_rows_mark_of
from explore_walks import (decide_warned, edit_run_file, fewer_resamples, go_to_the_end,
                           narrowed_run_file, new_explore_run, opened_run, prepared_study)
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
    distance, one site, one priority and the weight. One class of the yes/no and of the
    categorical Target is rare, the counts spread more than Poisson's, and an order still open
    at the data's end has no closing date."""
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
        "carrier": cut_at(linear + noise[1], [0.5, 0.9], ["parcel", "pallet", "letter"]),
        "condition": cut_at(linear + noise[2], [0.33, 0.66], ["Poor", "Fair", "Good"]),
    }, dtype=object)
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


def decided(answer: str) -> dict[str, object]:
    """A Decision made before its Proposal, so the models are fitted once."""
    return {"answer": answer, "reason": "Decided ahead.", "date": "2026-12-25",
            "new_value": None, "made_in_bulk": False, "stale": False}


def every_model(content: dict[str, object]) -> None:
    """Fit each model plain, on each Target it reads, and again as the search does, with the
    class balance pinned for it. A few are fitted with an interaction too. No
    spline is made, since ticket 24's scripts can't make one."""
    narrowed_run_file(content, [row.name for row in FITTED])
    content["objective"]["targets"].append(
        {"target": dict(FOLLOW_UP), "predictors": MIXED, "notes": ""})
    content["combinations"] = [{"name": "km by site", "operation": "slope by level",
                                "columns": ["distance_km", "site"], "notes": ""}]
    # A pinned model keeps the Run file's settings; the search draws the other's own.
    pins = {row.name: {"interactions": 0} for row in FITTED
            if row.name not in {*NOT_SEARCHED, DRAWN}}
    for name, method in BALANCED.items():
        pins[name]["weights"] = method
    # QDA can't fit a list whose features repeat its categories.
    pins["qda"]["features"] = "off"
    pins["multinomial_logit"]["features"] = "off"
    pins["knn"]["predictors"] = "reduced"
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
                proposal = f"model:{TARGET_OF_TYPE[target_type]}:{row.name}"
                content["decisions"][proposal] = decided("accept")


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
        return {path.stem: path for path in sorted((self.packet / "replay").glob("*.py"))
                if not path.stem.endswith("_functions")}

    def cards(self) -> dict[str, dict[str, object]]:
        """Each Model card in the packet, by its model."""
        return {path.stem: json.loads(path.read_text(encoding="utf-8"))
                for path in sorted((self.packet / "model-card").glob("*.json"))}

    def table(self, name: str, target: str) -> pd.DataFrame:
        """The packet's table `name` of `target`, each cell as text, "" where it is empty."""
        return table_at(self.packet / "table" / f"{name}-{id_name_of(target)}.csv")


@pytest.fixture(scope="module")
def walk(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The small Study, prepared, then explored with every model. No test changes it."""
    folder = prepared_study(tmp_path_factory.mktemp("models") / "study", {RAW_FILE: orders()})
    (clean_folder,) = folder.glob("clean-*")
    write_causal_graph(order_graph(clean_folder.name), folder)
    run = new_explore_run(folder, TARGETS, slug="models")
    edit_run_file(run._folder, every_model)
    with fewer_resamples():
        go_to_the_end(opened_run(folder, "models"), decide_warned)
    return Explored(study_folder=folder, run_folder=run._folder)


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
        left[path.stem] = Replayed(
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
             if name.partition(" (")[0] == row and WITH_INTERACTIONS not in name]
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
    drawn = {setting["value"] for card in cards if card["model"] == DRAWN
             for setting in card["settings"] if setting["setting"] == "C"}
    assert drawn - {1.0}


def test_each_model_shown_or_confirmed_has_a_script_or_the_report_says_why(
        walk: Explored) -> None:
    named = {}
    for target in [*TARGETS, UNTIL_CLOSED]:
        # A Target of several classes has a Leaderboard for each.
        boards = sorted((walk.packet / "table").glob(f"leaderboard-{id_name_of(target)}*.csv"))
        assert boards, target
        names = set().union(*(table_at(path)["model"] for path in boards))
        if target != UNTIL_CLOSED:
            names |= set(walk.table("confirmation-scores", target)["model"])
        named |= {model_of(target, name): name for name in names}
    waiting = {model for model in named if model not in walk.scripts}
    assert waiting, "The run fitted a model with an interaction."
    assert {model for model in waiting if WITH_INTERACTIONS not in named[model]} == set()
    text = report_text_of(walk.run_folder)
    for model in waiting:
        assert f"{model} has no Replay script yet, because it reads interactions" in text, model
    assert "only a shallow tree" not in text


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


def waiting_model(folder: Path, card: dict[str, object] | None = None, *,
                  name: str = "distance_km",
                  lineage: list[LineageEntry] | None = None, top_levels: object = None,
                  types: dict[str, str] | None = None) -> replay_recipe.ReplayedModel:
    """An OLS of `order_value` on the column `name` of the Clean dataset in `folder`,
    with these parts of its Model card, of prepare's Lineage and types, and of the levels
    explore read, as the run log's rows give them."""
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
    saved = steps_explore_run_log._saved_columns_of(origin)
    steps_explore_run_log._log_dataset(rows, folder, is_one_of_several=False)
    steps_explore_run_log._log_target(rows, ArtifactData(
        id="profile:explore-order_value", kind="test result", title="", caption="", n=2,
        data=profile))
    for column in ("order_value", name):
        steps_explore_run_log._log_column(rows, origin, profile, column, saved, date=None,
                                          reason="It was so.")
    steps_explore_run_log._log_constants(
        rows, StepInputs(run_file=starting_run_file("explore")), "order_value")
    steps_explore_run_log._log_fit(rows, fitted | (card or {}), {}, {"training": 2})
    model = replay_recipe.replayed_model_of(rows, "order_value-ols-full")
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


def test_the_reason_says_how_many_levels_explore_read(orders_dataset: Path) -> None:
    reason = replay_recipe.reason_without_script_of(waiting_model(
        orders_dataset, name="site", types={"site": "categorical"},
        top_levels={"levels": ["north", "south"], "other": "elsewhere"}))
    assert "site" in reason and "2 most common levels" in reason and '"elsewhere"' in reason


def test_the_reason_says_what_a_column_a_script_cannot_read_is(orders_dataset: Path) -> None:
    text = replay_recipe.reason_without_script_of(waiting_model(
        orders_dataset, name="remarks", types={"remarks": "free text"}))
    assert "remarks" in text and "free text" in text
    added = replay_recipe.reason_without_script_of(waiting_model(
        orders_dataset, name="visits_last"))
    assert "visits_last" in added and "after prepare" in added


@pytest.mark.parametrize(("method", "words"), [
    ("balanced", "each class counts alike"),
    ("rare_class_sample", "every row of the rare classes")])
def test_a_model_with_class_weights_says_on_its_card_and_in_the_readme_it_has_no_script(
        orders_dataset: Path, tmp_path: Path, method: str, words: str) -> None:
    card = {"weights": {"class_balance": method}}
    model = waiting_model(orders_dataset, card)
    reason = replay_recipe.reason_without_script_of(model)
    assert words in reason and method in reason
    assert replay_recipe.reason_in_the_card_of(card) == reason
    replay_recipe._write_replay_files(tmp_path, {"order_value-ols-full": model})
    readme = " ".join((tmp_path / "README.md").read_text(encoding="utf-8").split())
    assert f"`order_value-ols-full` has no Replay script yet, because {reason}." in readme
    assert "python replay/" not in readme


def test_the_readme_and_the_card_name_each_model_that_reads_interactions(
        walk: Explored) -> None:
    readme = " ".join((walk.packet / "README.md").read_text(encoding="utf-8").split())
    text = report_text_of(walk.run_folder)
    waiting = [model for model, card in walk.cards().items() if card.get("interactions")]
    assert waiting
    for model in waiting:
        said = f"`{model}` has no Replay script yet, because it reads interactions."
        assert said in readme, model
    said = "This model has no Replay script yet, because it reads interactions."
    assert text.count(said) == len(waiting)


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
    (folder,) = walk.study_folder.glob("clean-*")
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
        assert imported - {"ROWS_FILE"} <= set(functions)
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
    (folder / "raw" / RAW_FILE).unlink()
    copied = Explored(study_folder=folder, run_folder=folder / walk.run_folder.name)
    models = [model_of(target, name) for target, name in {
        "items": "poisson (full)", "late": "logit (full)",
        "carrier": "multinomial_logit (full)", "condition": "ordered_logit (full)",
        "order_value": f"{NETWORK} (full)", UNTIL_CLOSED: "cox (full)"}.items()]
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
