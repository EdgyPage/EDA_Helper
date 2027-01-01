"""The run log (0.6 build ticket 44): `packet/run-log.csv`, one row for each thing a run
decided, in order, and `packet/run-log-actions.csv`, the dictionary of the actions a row can
hold.

These tests set the submodule's interface, `eda_helper.run_log`:

- `ACTIONS`: each action's name with its `meaning`, `by` (who can take it: "person",
  "toolbox"), the `columns` and `parameters` its row must fill, and those it `may_fill`, each
  parameter with what it holds.
- `record_action(rows, action, *, by, reason, parameters=None, replaces=None, **columns)`
  adds the next row to the list `rows` and returns it. A row has an attribute for each of
  `COLUMNS`, its `parameters` a dict and `replaces` a number or None. A Toolbox file writes
  an action's name in full where it records it.
- `read_log(packet)`: a packet's rows, or None where it has no log.
- `follow_model(rows, model)` and `follow_column(rows, column)`: the rows that made one, in
  order, but for any a later row overrules.
- `follow_file(packet, name)`: what a packet file came from, nearest first: the step that made
  it, then steps, Study items and Raw data files.

`replay_recipe.recipe_from_log(rows, model)` makes a model's recipe from the log alone. A
model's identifier is its Model card's name, such as "order_value-ols-searched-1".

One small Study is explored with a search, the gate and the rounds, for a Target its Predictors
explain and one that is noise, so models are both kept and dropped.
"""

from __future__ import annotations

import ast
import csv
import datetime
import json
import re
import shutil
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from importlib.util import find_spec
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import report_checks

import eda_helper as eh
from eda_helper import features, moves, replay_recipe, replay_script, run_log
from eda_helper.artifacts import packet_files_of
from eda_helper.model_cards import card_id_of
from eda_helper.records import ArtifactData, Proposal, StepResult
from eda_helper.refusals import Refused
from eda_helper.report_share import export_topics
from eda_helper.run import Run
from eda_helper.run_log.actions import about_the_log
from eda_helper.run_log.log import ANSWERS, standing_rows, with_answers, with_step_rows
from eda_helper.steps_explore_run_log_search import _lead_text_of, log_picks
from eda_helper.steps_explore_run_log_search import (
    _log_stage, _settings_reason_of, log_judged_models,
)
from eda_helper.text import number_text
from explore_walks import (Stopped, decide_warned, edit_run_file, fewer_resamples,
                           go_to_the_end, narrowed_run_file, new_explore_run, opened_run,
                           prepared_study, printed_by, read_content,
                           save_as_before_0_6, stopped_at, stub_report_in_place)
from report_checks import file_names_in
from scaling import check_time_scales
from test_replay_script import lists_in
from test_report_run_log import (
    how_this_run_decided_problems, lives_of, numbers_of, pages_of, topic_key,
)
from test_steps_explore_links import report_words
from test_steps_explore_node_gains import finished_run, write_study

TOOLBOX = Path(eh.__file__).resolve().parent
COLUMNS = ["number", "step", "target", "model", "column", "dataset", "action", "by", "answer",
           "parameters", "reason", "evidence", "replaces"]
ROWS = 1_500
# The Target the Predictors explain, and one that is noise.
EXPLAINED, NOISE = "order_value", "weight_kg"
TARGETS = {EXPLAINED: ["site", "priority", "distance_km", "weight_kg",
                       "order_date_day_of_week"],
           NOISE: ["site", "distance_km"]}
DECIDED = {"accept": "proposal_accepted", "change": "proposal_changed",
           "reject": "proposal_rejected"}

# --- The walk ---------------------------------------------------------------------------------


def orders(rows: int = ROWS) -> pd.DataFrame:
    """Synthetic orders as Raw data, every value a string. The value depends on the distance,
    the site and the priority, the weight on nothing; some values are missing."""
    rng = np.random.default_rng(44)
    days = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, rows), "D")
    site = rng.choice(["Łódź", "north", "east"], rows)
    priority = rng.choice(["Low", "Medium", "High"], rows)
    distance = rng.normal(50, 9, rows)
    weight = rng.normal(20, 4, rows)
    value = (200 + 2 * distance + 30 * (site == "north") + 25 * (priority == "High")
             + 3 * np.maximum(distance - 55, 0) * (site == "east") + rng.normal(0, 12, rows))
    raw = pd.DataFrame({
        "order_id": [f"A{number:05d}" for number in range(rows)],
        "order_date": days.strftime("%Y-%m-%d"), "site": site, "priority": priority,
        "distance_km": np.round(distance, 3).astype(str),
        "weight_kg": np.round(weight, 3).astype(str),
        "order_value": np.round(value, 2).astype(str)}, dtype=object)
    raw.loc[::43, "distance_km"] = ""
    raw.loc[::53, "site"] = ""
    raw.loc[::31, "order_value"] = ""
    return raw


def table_at(path: Path) -> list[dict[str, str]]:
    """The rows of the CSV file at `path`, each cell as text."""
    with path.open(encoding="utf-8", newline="") as opened:
        return list(csv.DictReader(opened))


@dataclass(frozen=True)
class Logged:
    """A Study's folder, its explore run's folder, and the run's log."""

    study_folder: Path
    run_folder: Path
    rows: list[run_log.LogRow]

    @property
    def packet(self) -> Path:
        """The run's Data packet."""
        return self.run_folder / "packet"

    def table(self, name: str) -> list[dict[str, str]]:
        """The packet's table `name`, each cell as text."""
        return table_at(self.packet / "table" / f"{name}.csv")

    def profile(self, name: str) -> dict[str, object]:
        """The packet's profile `name`."""
        return json.loads((self.packet / "profile" / f"{name}.json").read_text("utf-8"))

    def cards(self) -> dict[str, dict[str, object]]:
        """Each Model card, by its model's identifier."""
        return {path.stem: json.loads(path.read_text("utf-8"))
                for path in sorted((self.packet / "model-card").glob("*.json"))}

    def having(self, **where: object) -> list[run_log.LogRow]:
        """The rows whose columns hold what `where` says, but for any a later row overrules:
        the models are fitted again once their Proposals are answered."""
        overruled = {row.replaces for row in self.rows}
        return [row for row in self.rows if row.number not in overruled
                and all(getattr(row, name) == value for name, value in where.items())]

    def of(self, action: str, **where: object) -> list[run_log.LogRow]:
        """`having`'s rows of `action`."""
        return self.having(action=action, **where)


def explore(folder: Path) -> Run:
    """A new explore run of the prepared Study in `folder`, at this file's Run file."""
    run = new_explore_run(folder, TARGETS, slug="models", search="default")

    def two_models_searched(content: dict[str, object]) -> None:
        narrowed_run_file(content, ["ols", "shallow_tree"])
        content["suite"]["budget"] = "2 minutes"
        # A fill for both Targets, whatever features the checks propose.
        content["columns"]["fills"] = {"site": "missing_level"}

    edit_run_file(run._folder, two_models_searched)
    return opened_run(folder, "models")


@pytest.fixture(scope="module")
def prepared(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The small Study, prepared. No test changes it."""
    return prepared_study(tmp_path_factory.mktemp("log") / "study", {"orders.csv": orders()})


@pytest.fixture(scope="module")
def walk(prepared: Path, tmp_path_factory: pytest.TempPathFactory) -> Logged:
    """The prepared Study explored to its end, with its real Report. No test changes it."""
    folder = tmp_path_factory.mktemp("explored") / "study"
    shutil.copytree(prepared, folder)
    run = explore(folder)
    with fewer_resamples():
        go_to_the_end(run, decide_warned)
    return Logged(folder, run._folder, run_log.read_log(run._folder / "packet"))


def model_named(target: str, label: str) -> str:
    """The identifier of `target`'s model that a table labels `label`, such as "ols (full)"."""
    return card_id_of(target, label).partition(":")[2]


# --- The file ---------------------------------------------------------------------------------


def test_the_log_has_its_columns_and_a_number_for_each_row_in_order(walk: Logged) -> None:
    table = table_at(walk.packet / "run-log.csv")
    assert list(table[0]) == COLUMNS
    assert [row["number"] for row in table] == [str(n) for n in range(1, len(table) + 1)]
    assert [row.number for row in walk.rows] == list(range(1, len(table) + 1))
    assert [json.loads(row["parameters"]) for row in table] == [
        row.parameters for row in walk.rows]


def test_every_row_says_who_did_it_and_why_in_one_line(walk: Logged) -> None:
    assert walk.rows
    for row in walk.rows:
        assert row.by in run_log.ACTIONS[row.action].by, row
        assert row.reason.strip() and "\n" not in row.reason, row
        if row.by == "toolbox":
            assert row.reason.endswith("."), row


def test_every_row_s_evidence_is_an_artifact_in_the_packet(walk: Logged) -> None:
    named = {row.evidence for row in walk.rows if row.evidence}
    assert named
    assert [name for name in named if not packet_files_of(name, walk.packet)] == []


def test_the_log_holds_no_cell_of_the_data_and_no_date_it_ran_on(walk: Logged) -> None:
    text = (walk.packet / "run-log.csv").read_text(encoding="utf-8")
    raw = orders()
    # A whole order id, or a number with enough digits that no rounded score or setting is it.
    cells = {cell for name in ("order_id", "distance_km", "weight_kg", "order_value")
             for cell in raw[name] if len(cell.replace(".", "")) >= 5}
    # A flag's cut is written in full, and the median of an odd number of rows is one's value.
    cuts = {str(row.parameters["settings"]["threshold"]) for row in walk.of("feature_made")
            if row.parameters["kind"] == features.MEDIAN_FLAG}
    assert cuts
    assert (cells - cuts) & set(re.findall(r"[A-Za-z0-9.]*[A-Za-z0-9]", text)) == set()
    assert datetime.date.today().isoformat() not in text
    # A column of numbers or codes would be as long as a part, and each has over 200 rows.
    assert max(len(held) for row in walk.rows for held in lists_in(row.parameters)) < 200


def test_the_packet_s_trace_lists_the_log_and_its_dictionary(walk: Logged) -> None:
    files = json.loads((walk.packet / "trace.json").read_text("utf-8"))["files"]
    assert {"run-log.csv", "run-log-actions.csv"} <= set(files)


# --- The dictionary ---------------------------------------------------------------------------


def test_the_packet_s_dictionary_is_the_module_s(walk: Logged) -> None:
    table = table_at(walk.packet / "run-log-actions.csv")
    assert list(table[0]) == ["action", "meaning", "taken_by", "columns_always_filled",
                              "parameters_always_filled", "parameters_sometimes_filled"]
    assert [(row["action"], row["meaning"]) for row in table] == [
        (name, action.meaning) for name, action in run_log.ACTIONS.items()]
    for name, action in run_log.ACTIONS.items():
        assert action.meaning.endswith("."), name
        assert action.by and set(action.by) <= {"person", "toolbox"}, name
        assert set(action.columns) <= set(COLUMNS), name


def test_the_dictionary_says_what_each_parameter_holds(walk: Logged) -> None:
    """Every parameter a run writes is explained in the packet's own file, whole."""
    table = {row["action"]: row for row in table_at(walk.packet / "run-log-actions.csv")}
    written = {(row.action, name) for row in walk.rows for name in row.parameters}
    assert written
    for action, name in written:
        entry = run_log.ACTIONS[action]
        held = (entry.parameters | entry.may_fill)[name]
        cells = table[action]
        said = f"{cells['parameters_always_filled']}; {cells['parameters_sometimes_filled']}"
        assert f"{name}: {held}" in said, (action, name)
    constants = run_log.ACTIONS["constants_used"].parameters["constants"]
    for row in walk.of("constants_used"):
        for name in row.parameters["constants"]:
            assert re.search(rf"\b{name}\b", constants), name


@pytest.mark.parametrize("workflow", ["prepare", "explore"])
def test_the_packet_s_readme_points_to_the_log_and_says_what_it_leaves_out(
        walk: Logged, prepared: Path, workflow: str) -> None:
    packet = walk.packet
    if workflow == "prepare":
        (packet,) = prepared.glob("run-prepare-*/packet")
    readme = " ".join((packet / "README.md").read_text(encoding="utf-8").split())
    assert "`run-log.csv`" in readme and "`run-log-actions.csv`" in readme
    assert "levels of a category" in readme
    # Prepare's log holds how the Split was drawn since 0.6's ticket 25.
    assert "how the Split was drawn" not in readme


@pytest.mark.parametrize(("workflow", "held"), [
    ("effects", ("holds fixed", "no estimate", "Confirmation", "network")),
    ("experiment", ("design", "terms", "randomization", "best level")),
    ("forecast", ("weekly series", "held out", "each method", "kept", "interval", "warning")),
    ("periods", ("search", "Periods", "kept", "changes", "Lead", "Period column")),
    ("describe", ("columns", "distribution", "pairs", "Headline", "left out"))])
def test_the_readme_says_what_each_workflow_logs_of_its_steps(
        workflow: str, held: tuple[str, ...]) -> None:
    """Tickets 34 and 35: every Workflow's steps log their choices now, and what still isn't
    logged is named, such as what effects' Bayesian network worked out."""
    said = " ".join(about_the_log(workflow).split())
    assert "isn't the whole list" not in said
    assert "the choices inside" not in said
    assert "It doesn't hold" in said
    for words in held:
        assert words in said, words


def test_every_action_in_the_code_is_in_the_dictionary_and_each_is_used() -> None:
    """An action's name is written in full where it is recorded, so the files' text shows it."""
    recorded = set()
    written = set()
    for path in TOOLBOX.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if path == TOOLBOX / "run_log" / "actions.py":
            continue
        written |= {node.value for node in ast.walk(tree)
                    if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        for call in ast.walk(tree):
            if (isinstance(call, ast.Call) and len(call.args) > 1
                    and ast.unparse(call.func).endswith("record_action")):
                recorded |= {node.value for node in ast.walk(call.args[1])
                             if isinstance(node, ast.Constant)}
    assert recorded
    assert recorded <= set(run_log.ACTIONS)
    assert set(run_log.ACTIONS) <= written


def filled_for(name: str) -> dict[str, object]:
    """What `record_action` must be given for the action `name`, and no more."""
    action = run_log.ACTIONS[name]
    columns = {column: "x" for column in action.columns
               if column not in {"number", "action", "by", "reason", "parameters", "replaces"}}
    return {"by": action.by[0], "reason": "It was so.", **columns,
            "parameters": dict.fromkeys(action.parameters, "x")}


def test_each_action_is_recorded_once_it_has_what_it_must_fill() -> None:
    rows = []
    for name in run_log.ACTIONS:
        more = {"replaces": 1} if "replaces" in run_log.ACTIONS[name].columns else {}
        assert run_log.record_action(rows, name, **filled_for(name), **more) is rows[-1]
    assert [row.number for row in rows] == list(range(1, len(run_log.ACTIONS) + 1))
    assert [row.action for row in rows] == list(run_log.ACTIONS)


def test_an_action_without_something_it_must_fill_is_refused_by_name() -> None:
    left_out = 0
    for name in run_log.ACTIONS:
        given = filled_for(name)
        for column in set(given) - {"by", "reason", "parameters"}:
            with pytest.raises(Refused, match=column):
                run_log.record_action([], name, **given | {column: ""})
            left_out += 1
        for parameter in given["parameters"]:
            fewer = {key: "x" for key in given["parameters"] if key != parameter}
            with pytest.raises(Refused, match=parameter):
                run_log.record_action([], name, **given | {"parameters": fewer})
            left_out += 1
        with pytest.raises(Refused, match="reason"):
            run_log.record_action([], name, **given | {"reason": ""})
    assert left_out


def test_an_action_the_dictionary_doesn_t_hold_is_refused() -> None:
    rows = []
    with pytest.raises(Refused, match="model_guessed"):
        run_log.record_action(rows, "model_guessed", by="toolbox", reason="It was so.")
    assert rows == []


def test_an_action_is_refused_from_anyone_who_can_t_take_it() -> None:
    given = filled_for("model_fitted")
    assert given["by"] == "toolbox"
    with pytest.raises(Refused, match="person"):
        run_log.record_action([], "model_fitted", **given | {"by": "person"})


def test_a_row_overrules_only_an_earlier_one() -> None:
    rows = []
    run_log.record_action(rows, "proposal_accepted", **filled_for("proposal_accepted"))
    with pytest.raises(Refused, match="2"):
        run_log.record_action(rows, "proposal_rejected", **filled_for("proposal_rejected"),
                              replaces=2)
    row = run_log.record_action(rows, "proposal_rejected", **filled_for("proposal_rejected"),
                                replaces=1)
    assert (row.number, row.replaces, rows[0].replaces) == (2, 1, None)


# --- Every choice has a row, held to the Report's own tables ----------------------------------


def test_each_decision_is_a_person_s_row_after_the_toolbox_s_proposal(walk: Logged) -> None:
    decisions = read_content(walk.run_folder)["decisions"]
    assert decisions
    for proposal, decision in decisions.items():
        (made,) = [row for row in walk.of("proposal_made", by="toolbox")
                   if row.parameters["proposal"] == proposal]
        (answered,) = answers_to(walk.rows, proposal)
        assert answered.action == DECIDED[decision["answer"]]
        assert made.number < answered.number


def test_each_leakage_check_and_known_time_has_a_row(walk: Logged) -> None:
    checks = walk.having(evidence="table:run-plan-leakage-checks")
    assert Counter((row.target, row.answer) for row in checks) == Counter(
        (row["Target"], row["Ran"]) for row in walk.table("run-plan-leakage-checks"))
    times = walk.having(evidence="table:run-plan-known-times")
    assert Counter((row.target, row.column, row.answer) for row in times) == Counter(
        (row["Target"], row["Predictor"], row["Known"])
        for row in walk.table("run-plan-known-times"))


def test_the_search_s_budget_has_a_row(walk: Logged) -> None:
    assert walk.having(evidence="table:run-plan-search")


@pytest.mark.parametrize("target", TARGETS)
def test_each_feature_made_and_each_fill_has_a_row(walk: Logged, target: str) -> None:
    made = {row.column: row.parameters["sources"]
            for row in walk.of("feature_made", target=target)}
    # The search makes its flags after the table of the rote features.
    flags = {name: list(flag["sources"]) for flag in moves.flags_made_by(
                 walk.profile(f"models-{target}")["search"]) for name in flag["names"]}
    assert made == flags | {row["predictors"]: [row["sources"]]
                            for row in walk.table(f"made-features-{target}")}
    fills = [(row.column, row.answer) for row in walk.of("fill_chosen", target=target)]
    assert sorted(fills) == sorted((row["predictor"], row["fill"])
                                   for row in walk.table(f"model-fills-{target}"))


@pytest.mark.parametrize("target", TARGETS)
def test_the_rows_left_out_of_each_part_have_a_row(walk: Logged, target: str) -> None:
    left_out = {row.parameters["part"]: row.parameters["left_out"]
                for row in walk.of("rows_left_out", target=target)}
    assert left_out == {row["part"]: int(row["left_out"])
                        for row in walk.table(f"model-rows-{target}") if int(row["left_out"])}


@pytest.mark.parametrize("target", TARGETS)
def test_the_gate_has_one_row_with_its_p_value(walk: Logged, target: str) -> None:
    gate = walk.profile(f"target-gate-{target}")
    (row,) = walk.having(evidence=f"profile:target-gate-{target}")
    assert (row.by, row.target) == ("toolbox", target)
    assert row.parameters["p"] == gate["p"]
    assert row.parameters["copies"] == gate["copies"]


def listed_names(tried: pd.DataFrame) -> dict[str, str]:
    """The log's name for each Predictor list of the stages' rows `tried`, by the table's: the
    table says in a column of its own that a list is without the rote features."""
    return {row["option"]: (f"{row['option']} without rote features"
                            if row["rote_features_left_out"] == "True" else row["option"])
            for row in tried.to_dict("records")}


@pytest.mark.parametrize("target", TARGETS)
def test_each_stage_of_the_search_has_a_row_for_what_it_chose_and_against_what(
        walk: Logged, target: str) -> None:
    evidence = f"table:search-stages-{target}"
    stages = pd.DataFrame(walk.table(evidence.partition(":")[2]))
    expected = {}
    for (stage, stand_in), tried in stages.groupby(["stage", "stand_in"]):
        for chosen in tried.loc[tried["chosen"] == "True", "option"]:
            names = listed_names(tried) if stage == "predictors" else dict(
                zip(tried["option"], tried["option"], strict=True))
            expected[stage, stand_in] = (names.pop(chosen), set(names.values()))
    rows = walk.having(evidence=evidence)
    assert len(rows) == len(expected)
    assert {(row.parameters["stage"], row.parameters["stand_in"]):
            (row.answer, set(row.parameters["compared_with"])) for row in rows} == expected
    assert {row.action for row in rows if row.parameters["stage"] == "predictors"} <= {
        "predictor_list_chosen"}


def test_each_searched_model_has_one_row_for_its_settings_that_names_the_tries(walk: Logged
                                                                               ) -> None:
    searched = {name: card for name, card in walk.cards().items() if "-searched-" in name}
    assert searched
    for name, card in searched.items():
        (row,) = walk.of("settings_chosen", model=name)
        assert row.parameters["settings"] == {
            entry["setting"]: entry["value"] for entry in card["settings"]}
        assert row.evidence.startswith("table:search-")


@pytest.mark.parametrize("target", TARGETS)
def test_the_rounds_keep_or_drop_each_model_in_a_row(walk: Logged, target: str) -> None:
    ruled_out = walk.profile(f"ruled-out-{target}")
    expected = {model_named(target, model["fit"]):
                "model_dropped" if model["dropped"] else "model_kept"
                for model in ruled_out["models"]}
    # The noise Target's models are all dropped, and the other's all kept.
    assert set(expected.values()) == {
        "model_dropped" if target == NOISE else "model_kept"}
    evidence = f"profile:ruled-out-{target}"
    rows = [row for row in walk.having(evidence=evidence)
            if row.action in {"model_dropped", "model_kept"}]
    assert {row.model: row.action for row in rows} == expected
    assert len(rows) == len(expected)
    compared = [(row.parameters["model"], row.answer, row.parameters["compared_with"])
                for row in walk.of("predictor_list_chosen", evidence=evidence)]
    chosen = []
    for each in ruled_out["list_comparisons"]:
        lists = [each["current_list"], each["alternative_list"]]
        if each["rote_features_left_out"]:
            lists = [f"{name} without rote features" for name in lists]
        if each["gain_low"] > 0:
            lists.reverse()
        chosen.append((each["model"], lists[0], lists[1:]))
    assert compared == chosen


def test_each_predictor_the_rounds_removed_has_a_row_with_its_cycle() -> None:
    cycles = [{"lists": {}, "removed": ["a", "b"]}, {"lists": {}, "removed": ["c"]},
              {"lists": {}, "removed": []}]
    ruled_out = ArtifactData(
        id="profile:ruled-out-late", kind="test result", title="Ruled out", caption="", n=10,
        data={"models": [], "list_comparisons": [], "cycles": cycles})
    rows = []
    log_judged_models(rows, "late", {}, StepResult(artifacts=[ruled_out]))
    assert [(row.action, row.target, row.column, row.parameters["cycle"], row.evidence)
            for row in rows] == [
        ("predictor_removed", "late", name, cycle, ruled_out.id)
        for name, cycle in (("a", 1), ("b", 1), ("c", 2))]


@pytest.mark.parametrize("target", TARGETS)
def test_the_rounds_removals_match_the_table_s(walk: Logged, target: str) -> None:
    removed = [(name, number)
               for number, cycle in enumerate(walk.profile(f"ruled-out-{target}")["cycles"], 1)
               for name in cycle["removed"]]
    assert [(row.column, row.parameters["cycle"]) for row in walk.of(
        "predictor_removed", evidence=f"profile:ruled-out-{target}")] == removed


def test_no_two_predictor_lists_share_a_name(walk: Logged) -> None:
    """The model fitted on the list the search chose names that list, and "full" is only the
    list of every Predictor offered."""
    (chosen,) = [row for row in walk.of("predictor_list_chosen", target=EXPLAINED)
                 if row.parameters.get("stand_in") == "ols"]
    searched, plain = (walk.of("model_fitted", model=model_named(EXPLAINED, name))[0]
                       for name in ("ols (searched 1)", "ols (full)"))
    assert searched.parameters["search_list"] == chosen.answer != "full"
    assert f'"{chosen.answer}"' in searched.reason
    count = len(searched.parameters["predictors"])
    assert f"{count} Predictors" in chosen.reason and f"{count} Predictors" in searched.reason
    assert count < len(plain.parameters["predictors"])
    assert plain.parameters["search_list"] is None and "every one offered" in plain.reason


def test_a_search_choice_gives_its_loss_the_best_other_one_and_the_rule(walk: Logged) -> None:
    stages = pd.DataFrame(walk.table(f"search-stages-{EXPLAINED}"))
    rows = walk.having(evidence=f"table:search-stages-{EXPLAINED}")
    assert rows
    for row in rows:
        tried = stages[(stages["stage"] == row.parameters["stage"])
                       & (stages["stand_in"] == row.parameters["stand_in"])]
        loss = tried["validation_score"].astype(float)
        chosen = tried["chosen"] == "True"
        assert f"was {number_text(loss[chosen].item())}. " in row.reason
        assert f"was {number_text(loss[~chosen].min())}, with" in row.reason
        assert "the median miss" in row.reason
        rule = "unless another is shown better"
        if (row.action == "search_option_chosen"
                and row.parameters["stage"] not in {"preparation", *moves.FLAGS_MEANING}):
            rule = "takes the smallest loss"
        assert rule in row.reason


def stage_rows(tried: list[dict[str, object]], stage: str) -> list[run_log.LogRow]:
    """The rows `_log_stage` adds for the options `tried` at `stage`."""
    rows = []
    _log_stage(rows, "late", "table:stages", stage, "ols", pd.DataFrame(tried),
               measure="log loss", cycle=2, made=["day_month", "hub_count"],
               neighbours_left_out=["depot", "site, zone"])
    return rows


def test_one_candidate_or_one_option_says_that_nothing_was_compared(walk: Logged) -> None:
    alone = [row for row in walk.of("settings_chosen") if row.parameters["tried"] == 1]
    assert alone
    for row in alone:
        assert "nothing was compared" in row.reason and "best" not in row.reason
    (row,) = stage_rows([{"option": "on", "validation_score": 0.5, "chosen": True}],
                        "rote_features")
    assert "nothing was compared" in row.reason and "smallest" not in row.reason
    assert row.parameters["compared_with"] == []


def test_the_settings_taken_from_many_give_their_loss_and_the_rule() -> None:
    said = _settings_reason_of("ols", 12, 0.51234, "log loss")
    assert "12 groups of settings" in said
    assert "smallest Validation loss" in said and "(the log loss) was 0.5123" in said


def test_a_later_cycle_s_lists_have_names_of_their_own() -> None:
    tried = [{"option": name, "validation_score": loss, "chosen": name == "full",
              "rote_features_left_out": False, "predictor_count": 3.0}
             for name, loss in (("full", 0.5), ("grid", 0.4))]
    (row,) = stage_rows(tried, "predictors")
    assert row.answer == "full in cycle 2"
    assert row.parameters["compared_with"] == ["grid in cycle 2"]


def test_a_choice_that_leaves_predictors_out_names_them() -> None:
    tried = [{"option": name, "validation_score": loss, "chosen": name == "grid",
              "rote_features_left_out": False, "predictor_count": 3.0}
             for name, loss in (("full", 0.5), ("grid", 0.4))]
    (row,) = stage_rows(tried, "knn_predictors")
    assert row.parameters["columns_left_out"] == ["depot", "site, zone"]
    # A stand-in's list only says which the Family's fits compare, so it leaves none out.
    (row,) = stage_rows(tried, "predictors")
    assert "columns_left_out" not in row.parameters and "Family's list" in row.reason
    for chosen, left_out in (("off", ["day_month", "hub_count"]), ("on", None)):
        (row,) = stage_rows([{"option": name, "validation_score": 0.5, "chosen": name == chosen}
                             for name in ("off", "on")], "rote_features")
        assert row.parameters.get("columns_left_out") == left_out


@pytest.mark.parametrize("target", TARGETS)
def test_who_left_a_column_out_has_a_row_for_every_column_of_the_dataset(
        walk: Logged, target: str) -> None:
    """Each column of the Clean dataset is read by a model or is one a row says was left out,
    and each Predictor a searched model goes without is one a choice left out."""
    standing = walk.having(target=target)
    (not_offered,) = walk.of("columns_not_offered", target=target)
    assert not_offered.by == "person"
    # 0.6's beginner reader, stop 13: the date was listed as left out, and then used.
    is_date_named = "order_date" not in not_offered.parameters["columns"]
    assert ("order_date is still read as the date of each row" in not_offered.reason
            ) != is_date_named
    read = {row.column for row in standing if row.action == "column_read"}
    everything = {"order_id", "order_date", "site", "priority", "distance_km", "weight_kg",
                  "order_value", "order_date_day_of_week"}
    assert everything <= read | set(not_offered.parameters["columns"])
    left_out = {column for row in standing
                for column in row.parameters.get("columns_left_out", [])}
    fitted = {row.model: set(row.parameters["predictors"]) for row in standing
              if row.action == "model_fitted" and row.parameters["row"] != "baseline"}
    offered = set().union(*fitted.values())
    for model, predictors in fitted.items():
        if "-searched-" in model:
            assert offered - predictors <= left_out, model


def test_each_family_s_list_has_a_row_with_the_leaderboard_s_list(walk: Logged) -> None:
    target = EXPLAINED
    given = {row["family"]: row["family_list"] for row in walk.table(f"leaderboard-{target}")
             if row["family_list"]}
    rows = {row.parameters["family"]: row for row in walk.of(
        "predictor_list_chosen", target=target) if "family" in row.parameters}
    assert given and given.keys() == rows.keys()
    lists = walk.profile(f"ruled-out-{target}")["cycles"][-1]["lists"]
    for family, row in rows.items():
        assert row.answer.partition(" in cycle ")[0] == given[family]
        assert family in row.reason
        assert row.parameters["columns_left_out"] == [
            name for name in lists["full"] if name not in lists[given[family]]]


def test_a_refused_check_and_a_fit_with_no_score_are_two_actions() -> None:
    cards = [ArtifactData(id="model-card:late-knn-full", kind="model card", title="",
                          caption="", n=1, data={"model_id": "late-knn-full",
                                     "refused_by_neighbour_check": True})]
    rows = []
    log_judged_models(rows, "late", {"refusals": {
        "knn (full)": "The search refused it.", "logit (full)": "A chance is missing."}},
        StepResult(artifacts=cards))
    assert [(row.action, row.model) for row in rows] == [
        ("model_refused", "late-knn-full"), ("model_not_scored", "late-logit-full")]
    # A category is several columns, so the check reads more of them than there are Predictors.
    assert "a category is one for each of its levels but the first" in rows[0].reason
    assert "category" not in rows[1].reason


def dropped_rows() -> dict[str, run_log.LogRow]:
    """The rows of a model dropped by its best fit, and of its other fit, by action and
    model."""
    found = {"model": "ols", "fit": "ols (full)", "gain": -0.0003, "gain_low": -0.02,
             "gain_high": 0.0004, "gain_level": 0.95, "dropped": True}
    scores = pd.DataFrame({"model": ["baseline (full)", "ols (full)", "ols (pruned)"],
                           "row": ["baseline", "ols", "ols"], "log_loss": [0.5, 0.5003, 0.61]})
    rows = []
    log_judged_models(rows, "late", {"ruled_out": {"ols (full)": "x", "ols (pruned)": "x"}},
                       StepResult(artifacts=[
        ArtifactData(id="profile:ruled-out-late", kind="test result", title="", caption="", n=1,
                     data={"measure": "log loss", "models": [found], "list_comparisons": [],
                           "cycles": []}),
        ArtifactData(id="table:model-scores-late", kind="table", title="", caption="", n=1,
                     data=scores)]))
    return {f"{row.action} {row.model}": row for row in rows}


def test_each_reason_of_a_dropped_model_gives_its_own_fit_s_numbers() -> None:
    rows = dropped_rows()
    other = rows["model_unranked late-ols-pruned"].reason
    assert "own log loss on Validation was 0.61, against the baseline's 0.5." in other
    assert "late-ols-full" in other and "0.0003" not in other
    judged = rows["model_unranked late-ols-full"].reason
    assert "since the search dropped its model" in judged and "0.0003" not in judged


def test_a_tiny_loss_can_t_be_read_as_a_gain() -> None:
    reason = dropped_rows()["model_dropped late-ols-full"].reason
    assert "is −0.0003 (95% interval −0.02 to 0.0004)" in reason
    assert "did worse than the baseline" in reason and "above −" not in reason


def board_of(medians: list[float], p90s: list[float], tied: bool) -> pd.DataFrame:
    """A leaderboard of two models of a number Target."""
    return pd.DataFrame({"slot": [1, 2], "model_id": ["late-a-full", "late-b-full"],
                         "median_error": medians, "p90_error": p90s,
                         "tied_with_winner": [False, tied]})


def test_the_lead_of_a_pick_gives_both_scores_and_the_margin_or_says_it_is_a_tie() -> None:
    said = _lead_text_of(board_of([45.0, 45.5], [9, 9], tied=True))
    assert "median error is 45. The next model, late-b-full, has 45.5" in said
    assert "0.5 lower" in said and "intervals overlap" in said
    assert "overlap" not in _lead_text_of(board_of([45.0, 45.5], [9, 9], tied=False))
    by_the_second = _lead_text_of(board_of([45.0, 45.0], [8, 9], tied=True))
    assert "ties with that of late-b-full" in by_the_second
    assert "smaller 90th-percentile error, 8 against 9" in by_the_second
    assert "It was listed first." in _lead_text_of(board_of([45.0, 45.0], [9, 9], tied=True))
    alone = _lead_text_of(board_of([45.0, 45.5], [9, 9], tied=True).iloc[:1])
    assert "No other model has a rank." in alone


def test_a_pick_for_a_class_names_it() -> None:
    result = StepResult(artifacts=[
        ArtifactData(id="table:model-scores-late", kind="table", title="", caption="", n=1,
                     data=pd.DataFrame({"class": ["Low", "High"]})),
        *(ArtifactData(id=f"table:leaderboard-late-{label}", kind="table", title="", caption="",
                       n=1, data=board_of([1.0, 2.0], [1, 1], tied=False))
          for label in ("Low", "High"))])
    rows = []
    log_picks(rows, "late", result)
    assert [row.parameters["class"] for row in rows] == ["Low", "High"]
    assert rows[0].reason.startswith("For the class Low, late-a-full ranks first")


def test_a_row_that_replaces_another_says_something_else(walk: Logged) -> None:
    """At the digits its sentence gives. A model's scores keep every digit, since its Replay
    script is checked against them, so there any digit counts."""
    by_number = {row.number: row for row in walk.rows}
    replacing = [row for row in walk.rows if row.replaces and row.action != "choice_withdrawn"]
    assert replacing
    for row in replacing:
        old = by_number[row.replaces]
        assert row.model != old.model or row.reason != old.reason or (
            to_4_digits(row.parameters) != to_4_digits(old.parameters)
            or row.action == "model_scored"), (old, row)


def to_4_digits(value: object) -> object:
    """`value`, of JSON's kinds, with each number to 4 significant digits."""
    if isinstance(value, dict):
        return {name: to_4_digits(held) for name, held in value.items()}
    if isinstance(value, list):
        return [to_4_digits(held) for held in value]
    return float(f"{value:.4g}") if isinstance(value, float) else value


def judged_rows(gain: float) -> list[run_log.LogRow]:
    """The rows of one model kept with `gain`, its interval 1 either side."""
    found = {"model": "ols", "fit": "ols (full)", "gain": gain, "gain_low": gain - 1,
             "gain_high": gain + 1, "gain_level": 0.95, "dropped": False}
    compared = {"model": "ols", "current_list": "full", "alternative_list": "grid",
                "rote_features_left_out": False, "gain": gain, "gain_low": gain - 1,
                "gain_high": gain + 1, "cycle": 1}
    rows = []
    log_judged_models(rows, "late", {}, StepResult(artifacts=[ArtifactData(
        id="profile:ruled-out-late", kind="test result", title="Ruled out", caption="", n=10,
        data={"measure": "log loss", "models": [found], "list_comparisons": [compared],
              "cycles": []})]))
    return rows


def test_a_choice_made_again_that_differs_only_by_rounding_adds_no_row() -> None:
    rows = with_step_rows([], "models", judged_rows(3.787835108046086), [], ["late"])
    assert len(rows) == 2
    assert with_step_rows(rows, "models", judged_rows(3.7878351080460844), [],
                          ["late"]) == rows
    changed = with_step_rows(rows, "models", judged_rows(3.79), [], ["late"])
    assert [row.replaces for row in changed[2:]] == [1, 2]


def test_a_judged_row_names_its_fit_and_gives_the_rule(walk: Logged) -> None:
    rows = [*walk.of("model_kept"), *walk.of("model_dropped")]
    assert {row.action for row in rows} == {"model_kept", "model_dropped"}
    for row in rows:
        assert row.model in row.reason
        assert "stays only where that whole interval is above 0" in row.reason


def test_a_fitted_or_kept_model_s_row_names_its_weights_files(walk: Logged) -> None:
    cards = walk.cards()
    named = 0
    # A pass after a Decision can withdraw a fit of the first one, which then has no card.
    for row in standing_rows(walk.rows):
        if row.action not in {"model_fitted", "model_kept", "model_dropped"}:
            continue
        files = [walk.run_folder / path for path in row.parameters.get("weight_files", [])]
        assert all(file.is_file() for file in files), row
        assert [file.name for file in files] == list(cards[row.model].get("weight_files", {}))
        named += bool(files) and row.action == "model_kept"
    assert named


def test_the_reasons_name_a_fit_by_its_identifier_alone(walk: Logged) -> None:
    labels = {f"{card['model']} ({card['predictor_set']})" for card in walk.cards().values()}
    toolbox = [row for row in walk.having(by="toolbox") if row.action != "warning_given"]
    assert [row for row in toolbox if any(label in row.reason for label in labels)] == []


def test_a_model_reads_the_target_only_to_fit_and_the_unit_key_not_at_all(walk: Logged
                                                                         ) -> None:
    (target,) = walk.of("column_read", target=EXPLAINED, column=EXPLAINED)
    assert "only to fit" in target.reason and "Predictor" not in target.reason
    (key,) = walk.of("column_read", target=EXPLAINED, column="order_id")
    assert "Unit key" in key.reason and "No model reads it" in key.reason
    (site,) = walk.of("column_read", target=EXPLAINED, column="site")
    assert "reads it as a Predictor" in site.reason


def test_the_model_picked_says_when_none_was_shown_to_beat_the_baseline(walk: Logged) -> None:
    said = {target: walk.of("model_picked", target=target)[0].reason for target in TARGETS}
    assert "No model was shown to beat the baseline." in said[NOISE]
    assert "baseline" not in said[EXPLAINED]


@pytest.mark.parametrize("target", TARGETS)
def test_the_interactions_the_search_read_have_a_row(walk: Logged, target: str) -> None:
    assert walk.having(evidence=f"table:interaction-candidates-{target}")


def test_each_model_fitted_has_one_row_with_its_settings_predictors_and_rows(walk: Logged
                                                                             ) -> None:
    cards = walk.cards()
    assert sorted(row.model for row in walk.of("model_fitted")) == sorted(cards)
    rows_file = pd.DataFrame(table_at(walk.packet / "rows.csv"))
    for row in walk.of("model_fitted"):
        card = cards[row.model]
        assert row.target == card["target"]
        assert row.parameters["settings"] == {
            entry["setting"]: entry["value"] for entry in card["settings"]}
        assert row.parameters["predictors"] == [each["name"] for each in card["predictors"]]
        read = rows_file.loc[rows_file[f"models_read:{row.target}"] == "True", "part"]
        assert row.parameters["rows_read"] == read.value_counts().to_dict()


@pytest.mark.parametrize("target", TARGETS)
def test_the_model_picked_is_the_leaderboard_s_first(walk: Logged, target: str) -> None:
    (first,) = [row for row in walk.table(f"leaderboard-{target}") if row["slot"] == "1"]
    (picked,) = walk.of("model_picked", target=target)
    assert picked.model == model_named(target, first["model"])
    assert picked.evidence == f"table:leaderboard-{target}"


@pytest.mark.parametrize("target", TARGETS)
def test_each_warning_of_a_model_has_a_row(walk: Logged, target: str) -> None:
    rows = walk.of("warning_given", evidence=f"table:model-warnings-{target}")
    assert len(rows) == len(walk.table(f"model-warnings-{target}")) > 0


def test_each_opening_of_confirmation_has_a_row_after_the_model_is_picked(walk: Logged) -> None:
    opened = walk.of("confirmation_opened")
    assert [row.target for row in opened] == [
        row["piece"] for row in walk.table("confirmation-openings")]
    for row in opened:
        (picked,) = walk.of("model_picked", target=row.target)
        assert picked.number < row.number


def test_a_model_has_one_identifier_in_the_log_its_card_the_leaderboard_and_its_script(
        walk: Logged) -> None:
    cards = walk.cards()
    named = {row.model for row in standing_rows(walk.rows)
             if row.model and row.action not in ("model_tried", "statistics_kept")}
    assert named == set(cards)
    assert {name: card["model_id"] for name, card in cards.items()} == {
        name: name for name in cards}
    boards = {row["model_id"]: row["model"] for target in TARGETS
              for row in walk.table(f"leaderboard-{target}")}
    assert set(boards) <= set(cards)
    assert all(boards.values())
    scripts = {path.stem for path in (walk.packet / "replay").glob("*.json")}
    names = file_names_in(walk.packet)
    assert scripts and scripts <= {names[model] for model in cards}


def test_each_link_used_and_each_node_added_has_a_row(
        tmp_path_factory: pytest.TempPathFactory) -> None:
    run = finished_run(write_study(tmp_path_factory.mktemp("nodes") / "study"))
    packet = run._folder / "packet"
    rows = run_log.read_log(packet)
    gains = table_at(packet / "table" / "node-gains-value.csv")
    assert [row.dataset for row in rows if row.evidence == "table:node-gains-value"] == [
        row["dataset"] for row in gains]
    used = {row.dataset for row in rows if row.action == "link_used"}
    assert used == {"clean-bakes-1", "clean-mixes-1"}


# --- Following a model, a column and a file ---------------------------------------------------


@pytest.mark.parametrize("name", ["ols (searched 1)", "shallow_tree (full)"])
def test_a_model_is_followed_through_its_own_rows_and_its_predictors(walk: Logged, name: str
                                                                     ) -> None:
    model = model_named(EXPLAINED, name)
    followed = run_log.follow_model(walk.rows, model)
    assert [row.number for row in followed] == sorted(row.number for row in followed)
    assert {row.model for row in followed} == {model, file_names_in(walk.packet)[model], ""}
    assert {row.target for row in followed} <= {EXPLAINED, ""}
    actions = Counter(row.action for row in followed)
    assert actions["model_fitted"] == 1
    assert actions["settings_chosen"] == int("searched" in name)
    read = {each["name"] for each in walk.cards()[model]["predictors"]}
    made = {row.column for row in walk.of("feature_made", target=EXPLAINED)}
    assert {row.column for row in followed if row.action == "feature_made"} == read & made


def test_a_column_is_followed_back_to_the_columns_it_was_made_from(walk: Logged) -> None:
    followed = run_log.follow_column(walk.rows, "order_date_month")
    assert [row.number for row in followed] == sorted(row.number for row in followed)
    columns = {row.column for row in followed}
    assert {"order_date_month", "order_date"} <= columns
    assert "site" not in columns


def test_a_file_is_followed_back_to_the_raw_data(walk: Logged) -> None:
    (clean_folder,) = walk.study_folder.glob("clean-*")
    trail = run_log.follow_file(walk.packet, f"table/leaderboard-{EXPLAINED}.csv")
    assert trail[0] == "models"
    assert {"raw/orders.csv", clean_folder.name} <= set(trail)
    assert len(trail) == len(set(trail))


@pytest.mark.parametrize("follow", [
    lambda walk: run_log.follow_model(walk.rows, "nothing-here"),
    lambda walk: run_log.follow_column(walk.rows, "nothing-here"),
    lambda walk: run_log.follow_file(walk.packet, "nothing-here")])
def test_a_name_the_run_doesn_t_hold_is_refused(walk: Logged,
                                                follow: Callable[[Logged], object]) -> None:
    with pytest.raises(Refused, match="nothing-here"):
        follow(walk)


# --- The recipe is read from the log ----------------------------------------------------------


def files_not_made_again(packet: Path, folder: Path) -> list[str]:
    """Which of a packet's Replay files a recipe made from its log alone doesn't give byte for
    byte, by name. The log is copied into `folder` on its own, so nothing else is read."""
    folder.mkdir()
    shutil.copy2(packet / "run-log.csv", folder)
    rows = run_log.read_log(folder)
    # A script that was run left its result beside its recipe.
    recipes = [path for path in sorted((packet / "replay").glob("*.json"))
               if not path.stem.endswith("-result")]
    assert recipes
    differing = []
    for saved in recipes:
        recipe = folder / saved.name
        recipe.write_text(
            json.dumps(replay_recipe.recipe_from_log(rows, saved.stem), ensure_ascii=False,
                       indent=1), encoding="utf-8", newline="\n")
        for path in (recipe, *replay_script.write_script(recipe)):
            if path.read_bytes() != (packet / "replay" / path.name).read_bytes():
                differing.append(path.name)
    return differing


def test_every_script_is_made_again_from_the_log_alone_byte_for_byte(walk: Logged,
                                                                     tmp_path: Path) -> None:
    names = file_names_in(walk.packet)
    assert {path.stem for path in (walk.packet / "replay").glob("*.json")} == {
        names[model] for model in walk.cards()}
    assert files_not_made_again(walk.packet, tmp_path / "again") == []


def test_a_recipe_keeps_the_constants_the_run_used_when_the_toolbox_s_change(
        walk: Logged, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("SEED", "ELASTIC_NET_FOLDS", "TREE_LEAF_ROWS", "TREE_LEAF_SHARE",
                 "BALANCE_BYTES"):
        monkeypatch.setattr(replay_recipe, name, 7, raising=False)
    assert files_not_made_again(walk.packet, tmp_path / "again") == []


def test_a_model_s_own_rows_are_enough_for_its_recipe(walk: Logged) -> None:
    for model in walk.cards():
        followed = run_log.follow_model(walk.rows, model)
        assert replay_recipe.recipe_from_log(followed, model) == (
            replay_recipe.recipe_from_log(walk.rows, model)), model


@pytest.mark.parametrize(("missing", "said"), [
    ("model_fitted", f"{EXPLAINED}-shallow_tree-full"),
    ("feature_made", "how the column order_date_month of clean-orders-1 is read or made")],
    ids=["model_fitted", "feature_made"])
def test_a_recipe_the_log_is_too_short_for_is_refused(walk: Logged, missing: str,
                                                      said: str) -> None:
    model = f"{EXPLAINED}-shallow_tree-full"
    followed = run_log.follow_model(walk.rows, model)
    short = [row for row in followed if row.action != missing]
    assert len(short) < len(followed)
    with pytest.raises(Refused, match=said):
        replay_recipe.recipe_from_log(short, model)


# --- A run that stops and goes on -------------------------------------------------------------


def test_a_run_stopped_in_a_step_adds_to_its_log_and_ends_with_one_sitting_s(
        walk: Logged, prepared: Path, tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(prepared, folder)
    run = explore(folder)
    log = run._folder / "packet" / "run-log.csv"
    with fewer_resamples():
        with stopped_at("explore", "confirmation", NOISE), pytest.raises(Stopped):
            go_to_the_end(run, decide_warned)
        stopped = log.read_bytes()
        go_to_the_end(run, decide_warned)
    assert stopped.count(b"\n") > 1
    whole = (walk.packet / "run-log.csv").read_bytes()
    assert whole.startswith(stopped) and len(stopped) < len(whole)
    assert log.read_bytes() == whole


def prepare_run(folder: Path) -> Run:
    """A new prepare run of a small Study in `folder`."""
    study = eh.new_study(folder)
    orders(400).to_csv(folder / "raw" / "orders.csv", index=False)
    printed_by(lambda: study.new_run("prepare", "first-look"))
    run = opened_run(folder, "first-look")

    def name_the_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = ["orders.csv"]
        content["split"]["date_column"] = "order_date"

    edit_run_file(run._folder, name_the_data)
    return run


def answers_to(rows: list[run_log.LogRow], proposal: str) -> list[run_log.LogRow]:
    """A person's answers to `proposal`, not what came of them, which is theirs too."""
    return [row for row in rows if row.action in ANSWERS.values()
            and row.parameters.get("proposal") == proposal]


def test_an_answer_changed_in_the_run_file_is_a_new_row_that_overrules_the_first(
        tmp_path: Path) -> None:
    """Every stop leaves a log, and each only adds to the one before it."""
    run = prepare_run(tmp_path / "study")
    packet = run._folder / "packet"
    days = "days_since_first_date:order_date"
    logs = []
    with stub_report_in_place([]):
        for _ in range(8):
            printed = printed_by(run.go)
            logs.append((packet / "run-log.csv").read_bytes())
            if "The run is done" in printed:
                break
            decisions = read_content(run._folder)["decisions"]
            if days in decisions and decisions[days]["answer"] == "accept":
                # The log has read this answer, and now a hand edit changes it.
                assert len(answers_to(run_log.read_log(packet), days)) == 1
                edit_run_file(run._folder, lambda content: content["decisions"][days].update(
                    answer="reject", reason="The date is enough."))
                continue
            printed_by(run.accept_all)
            decide_warned(run)
    assert "The run is done" in printed
    assert all(later.startswith(earlier)
               for earlier, later in zip(logs, logs[1:], strict=False))
    first, second = answers_to(run_log.read_log(packet), days)
    assert (first.action, first.replaces) == ("proposal_accepted", None)
    assert (second.action, second.replaces) == ("proposal_rejected", first.number)
    assert second.reason == "The date is enough."


def test_an_answer_taken_out_of_the_run_file_is_withdrawn(tmp_path: Path) -> None:
    run = prepare_run(tmp_path / "study")
    packet = run._folder / "packet"
    with stub_report_in_place([]):
        printed_by(run.go)
        proposal = read_content(run._folder)["proposals"][0]["id"]
        printed_by(run.accept_all)
        printed_by(run.go)
        (answered,) = answers_to(run_log.read_log(packet), proposal)
        edit_run_file(run._folder, lambda content: content["decisions"].pop(proposal))
        printed_by(run.go)
    withdrawn = [row for row in run_log.read_log(packet) if row.replaces == answered.number]
    assert [(row.action, row.by, row.reason) for row in withdrawn] == [
        ("choice_withdrawn", "toolbox", "The Run file no longer holds this answer.")]


def test_a_changed_answer_is_logged_with_its_new_value_and_reason(tmp_path: Path) -> None:
    run = prepare_run(tmp_path / "study")
    with stub_report_in_place([]):
        printed_by(run.go)
        printed_by(lambda: run.decide("type:priority", {"type": "categorical"},
                                      reason="Its order means nothing here."))
        printed_by(run.accept_all)
        printed_by(run.go)
    rows = run_log.read_log(run._folder / "packet")
    (row,) = answers_to(rows, "type:priority")
    assert (row.action, row.column) == ("proposal_changed", "priority")
    assert row.parameters["new_value"] == {"type": "categorical"}
    assert row.reason == "Its order means nothing here."


def test_an_accepted_pruning_answer_is_logged_with_the_columns_it_drops() -> None:
    """Its id names the whole group, the column it keeps among them."""
    group = Proposal(id="prune:late:depot,hub", step="collinearity", columns=["depot", "hub"],
                     change={"drop": ["hub"], "keep": ["depot"]}, evidence="They overlap.")
    rows = with_step_rows([], group.step, [], [group], ["late"])
    decision = {"answer": "accept", "new_value": None, "reason": "They are one place.",
                "date": "2026-12-26"}
    answered = with_answers(rows, [group], {group.id: decision}, ["late"])
    assert answered[-1].parameters == {"proposal": group.id, "columns_dropped": ["hub"]}
    # The same answer read again adds no row.
    assert with_answers(answered, [group], {group.id: decision}, ["late"]) == answered


# --- At size ----------------------------------------------------------------------------------


def logged_models(count: int) -> list[run_log.LogRow]:
    """The rows of a step that read `count` Predictors, each made from the one before it, and
    fitted a model that reads them all, then `count` models that read one."""
    rows = []
    names = [f"x{number}" for number in range(count)]
    run_log.record_action(rows, "target_read", by="person", target="late", dataset="orders",
                          evidence="profile:explore-late", reason="It was so.",
                          parameters={"target_type": "binary", "unit_key": None,
                                      "time_to_event": None})
    for number, name in enumerate(names):
        run_log.record_action(rows, "column_changed", by="person", target="late", column=name,
                              evidence="table:made", reason="It was so.",
                              parameters={"sources": names[max(number - 1, 0):number],
                                          "proposal": name})
    for number in range(count + 1):
        given = filled_for("model_fitted")
        given |= {"target": "late", "model": f"late-{number}"}
        given["parameters"] |= {"predictors": names if number == 0 else names[:1]}
        run_log.record_action(rows, "model_fitted", **given)
    return rows


def changed_again(count: int) -> Callable[[], None]:
    """A job that adds a step's rows to the log, then the same step's with half of them
    changed and a quarter gone, and follows the model that reads every Predictor."""
    made = logged_models(count)
    fewer = [replace(row, reason="It changed.") if number % 2 else row
             for number, row in enumerate(made[:-(len(made) // 4)])]

    def add_twice() -> None:
        rows = with_step_rows([], "models", made, [], ["late"])
        assert len(run_log.follow_model(rows, "late-0")) == count + 2
        assert len(with_step_rows(rows, "models", fewer, [], ["late"])) > len(rows)

    return add_twice


@pytest.mark.scaling
def test_the_log_s_time_follows_the_rows_a_step_adds() -> None:
    check_time_scales(changed_again, (1_000, 2_000), turns=12)


# --- A Study from before the log --------------------------------------------------------------


def test_a_study_from_before_0_6_opens_and_its_report_says_it_has_no_log(
        walk: Logged, tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(walk.study_folder, folder)
    run = opened_run(folder, "models")
    save_as_before_0_6(run._folder)
    with fewer_resamples():
        assert "no step ran" in printed_by(run.go)
    assert run_log.read_log(run._folder / "packet") is None
    assert "holds no run log" in report_words(run)
    assert "Runs before the run log was added wrote none" in report_words(run)
    assert "holds no run log" not in report_words(opened_run(walk.study_folder, "models"))


# --- The page that shows it, and the links to it (0.6 build ticket 45) ------------------------


@dataclass(frozen=True)
class LifeLink:
    """A link to a model's life: the page it is on, the element that holds it (a table's row or
    a Model card) with its text, and the model whose life it opens."""

    page: str
    holder: report_checks.Element
    model: str


def life_links_in(folder: Path) -> list[LifeLink]:
    """Each link to a model's life in the published pages in `folder`, from another page than
    the lives' own."""
    key = topic_key()
    lives = {}
    for path in folder.glob(f"{key}*.html"):
        for element in report_checks.elements_of(
                report_checks.tree_of(path.read_text(encoding="utf-8"))):
            if "data-life" in element.attributes:
                href = f"{path.name}#{element.attributes['id']}"
                lives[href] = element.attributes["data-life"]
    found = []
    for path in sorted(folder.glob("*.html")):
        if path.name.startswith(key):
            continue
        for holder in report_checks.elements_of(
                report_checks.tree_of(path.read_text(encoding="utf-8"))):
            if holder.tag == "tr" or "model-card" in holder.classes():
                found += [LifeLink(path.name, holder, lives[link.attributes["href"]])
                          for link in report_checks.elements_of(holder)
                          if link.tag == "a" and link.attributes.get("href", "") in lives]
    return found


def test_the_report_s_page_shows_the_whole_log_and_every_model_s_life(walk: Logged) -> None:
    assert how_this_run_decided_problems(walk.run_folder, "explore") == []
    lives = lives_of(pages_of(walk.run_folder))
    for model, life in lives.items():
        own = {row.number for row in walk.rows if row.model == model}
        assert [number for number in numbers_of(life) if number in own] == sorted(own), model
    assert report_checks.problems_in_report(walk.run_folder / report_checks.OVERVIEW,
                                            is_effects=False) == []


@pytest.mark.parametrize("target", TARGETS)
def test_each_row_of_a_leaderboard_links_its_model_s_life(walk: Logged, target: str) -> None:
    size = read_content(walk.run_folder)["suite"]["leaderboard"]
    shown = [row for row in walk.table(f"leaderboard-{target}")
             if row["slot"] and float(row["slot"]) <= size]
    assert shown
    links = [link for link in life_links_in(report_checks.publication_folder(walk.run_folder))
             if link.holder.tag == "tr"]
    for row in shown:
        model = row["model_id"]
        assert any(link.model == model and row["model"] in report_checks.text_of(link.holder)
                   for link in links), model


def test_each_model_card_links_its_model_s_life(walk: Logged) -> None:
    links = [link for link in life_links_in(report_checks.publication_folder(walk.run_folder))
             if "model-card" in link.holder.classes()]
    assert walk.cards()
    assert sorted(link.model for link in links) == sorted(walk.cards())


def leaderboard_topics(run_folder: Path) -> list[str]:
    """The Topics whose pages hold a Leaderboard that links its models' lives."""
    links = life_links_in(report_checks.publication_folder(run_folder))
    topics = sorted({re.sub(r"(-\d+)?\.html$", "", link.page) for link in links
                     if link.holder.tag == "tr"})
    assert topics
    return topics


def test_a_shared_copy_without_the_page_links_no_model_s_life(walk: Logged, tmp_path: Path
                                                              ) -> None:
    shared = export_topics(walk.run_folder, tmp_path / "shared",
                           leaderboard_topics(walk.run_folder))
    pages = list(shared.parent.rglob("*.html"))
    assert len(pages) > 1
    assert [path.name for path in pages if path.name.startswith(topic_key())] == []
    assert [path.name for path in pages
            if f'href="{topic_key()}' in path.read_text(encoding="utf-8")] == []


def test_a_shared_copy_of_every_topic_names_no_script_it_doesn_t_hold(walk: Logged,
                                                                     tmp_path: Path) -> None:
    said = "Its scripts in the Data packet"
    published = report_checks.publication_folder(walk.run_folder)
    assert any(said in path.read_text(encoding="utf-8") for path in published.glob("*.html"))
    shared = export_topics(walk.run_folder, tmp_path / "shared", None)
    pages = list(shared.parent.rglob("*.html"))
    assert any(path.name.startswith(topic_key()) for path in pages)
    assert [path.name for path in pages if said in path.read_text(encoding="utf-8")] == []


def test_a_report_whose_topics_leave_the_page_out_links_no_model_s_life(
        walk: Logged, tmp_path: Path) -> None:
    topics = leaderboard_topics(walk.run_folder)
    study = tmp_path / "study"
    shutil.copytree(walk.study_folder, study)
    run = opened_run(study, "models")
    edit_run_file(run._folder, lambda content: content["report"].update(topics=topics))
    with fewer_resamples():
        printed_by(run.go)
    folder = report_checks.publication_folder(run._folder)
    assert not list(folder.glob(f"{topic_key()}*.html"))
    assert report_checks.problems_in_report(run._folder / report_checks.OVERVIEW,
                                            is_effects=False) == []


# --- The submodule ----------------------------------------------------------------------------


def test_the_lineage_and_the_trace_moved_beside_the_log() -> None:
    assert find_spec("eda_helper.lineage") is None
    for name in ("actions", "lineage", "trace"):
        assert find_spec(f"eda_helper.run_log.{name}") is not None, name
    assert {"record_action", "read_log", "follow_model", "follow_column", "follow_file"} <= set(
        run_log.__all__)


def test_the_preparation_a_model_chose_has_a_row_with_its_rule_and_the_other_s_loss() -> None:
    for chosen in ("as_is", "straightened"):
        tried = [{"option": name, "validation_score": loss, "chosen": name == chosen}
                 for name, loss in (("as_is", 0.5), ("straightened", 0.4))]
        (row,) = stage_rows(tried, "preparation")
        assert (row.action, row.answer) == ("search_option_chosen", chosen)
        assert row.parameters["losses"] == {"as_is": 0.5, "straightened": 0.4}
        assert "0.5" in row.reason and "0.4" in row.reason
        assert "unless" in row.reason and "shown better" in row.reason
        assert "takes the smallest loss" not in row.reason
        assert "straighten" in row.reason, "what the choice is, in words"


def test_a_lead_is_called_better_only_where_the_intervals_show_it() -> None:
    # 0.6's beginner reader, stop 29: "which is better", then "this doesn't show ... better".
    assert "which is better" not in _lead_text_of(board_of([45.0, 45.5], [9, 9], tied=True))
    assert "which is better" in _lead_text_of(board_of([45.0, 45.5], [9, 9], tied=False))


def test_a_choice_a_later_pass_dropped_says_that_no_answer_was_undone() -> None:
    # 0.6's beginner reader, stop 26.
    rows = with_step_rows([], "models", judged_rows(3.79), [], ["late"])
    withdrawn = [row for row in with_step_rows(rows, "models", [], [], ["late"])
                 if row.action == "choice_withdrawn"]
    assert withdrawn
    for row in withdrawn:
        assert "its later rows hold what it chose" in row.reason
        assert "undoes no answer you gave" in row.reason
