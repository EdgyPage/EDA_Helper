"""Copilot file 28, `copilot/28-the-run-log.md`, teaches how to read the run log
(0.6 build ticket 45).

A person pastes rows of `packet/run-log.csv`, or names a model or a column, and Copilot follows
the run, says why a model was dropped or a column left out and by whom, or says that the log
doesn't hold the answer. The log's own dictionary (`run_log.ACTIONS`) and columns are what the
file is held to. If it outgrows the editing limit it is split, never cut.

The checks every Copilot file keeps run over the whole folder in `test_copilot_files.py` and
`test_copilot_content_complete.py`, and every task's good answer passes in
`test_copilot_eval.py`. The tasks themselves are measured by ticket 30's sweep.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

import pytest

import copilot_eval
from eda_helper import run_log
from eda_helper.run_log.actions import COLUMNS
from test_copilot_content_complete import INDEX_ROW, start_here_text
from test_copilot_files_for_0_5 import has_passage, text_of

ROOT = Path(__file__).resolve().parents[2]
RUN_LOG = "28-the-run-log.md"
# An action written in backticks, by the words the log's actions start with.
ACTION_NAMED = re.compile(r"`((?:choice|cleaning|column|confirmation|constants|dataset|"
                          r"feature|fill|interactions|leakage|link|model|node|predictor|"
                          r"proposal|rows|search|settings|split|target|type|warning|graph|"
                          r"units|adjustment|effect|dependence|design|randomization|term|"
                          r"levels)"
                          r"_[a-z_]+)`")


def tasks() -> list[copilot_eval.Task]:
    return copilot_eval.tasks_in(ROOT / copilot_eval.TASKS)


# --- What the file teaches --------------------------------------------------------------------


@pytest.mark.parametrize("column", COLUMNS)
def test_the_file_says_what_each_column_of_the_log_holds(column: str) -> None:
    assert f"`{column}`" in text_of(RUN_LOG)


def test_the_file_names_the_log_its_dictionary_and_the_report_s_page() -> None:
    for name in ("run-log.csv", "run-log-actions.csv", "How this run decided"):
        assert name in text_of(RUN_LOG), name


def test_the_file_names_only_actions_and_names_the_log_holds() -> None:
    held = {*run_log.ACTIONS, *COLUMNS, "model_id"}
    for action in run_log.ACTIONS.values():
        held |= {*action.parameters, *action.may_fill}
    named = set(ACTION_NAMED.findall(text_of(RUN_LOG)))
    assert {"model_fitted", "model_dropped", "model_picked", "predictor_removed"} <= named
    assert named <= held, named - held


@pytest.mark.parametrize("words", [
    ("`model`", "identifier", "order"),
    ("`model_id`", "Leaderboard"),
    ("`replaces`", "later"),
    ("`model_dropped`", "baseline", "interval"),
    ("`predictor_removed`", "`by`"),
    ("person", "toolbox", "`by`"),
    ("`leakage_checked`", "ran", "not"),
    ("`weight_files`", "weights"),
    ("full", "every Predictor"),
    ("levels", "share")],
    ids=["follow a model", "a model's identifier", "a row overruled", "a model dropped",
         "a column left out", "who decided", "a leakage check", "a model's weights",
         "the full list", "before sharing"])
def test_the_file_teaches_each_way_of_reading_the_log(words: tuple[str, ...]) -> None:
    assert has_passage(RUN_LOG, *words)


@pytest.mark.parametrize("workflow", ["describe", "periods", "forecast"])
def test_the_file_says_whose_log_doesn_t_hold_its_steps_choices(workflow: str) -> None:
    """These three don't log the choices inside their steps: the Report has them."""
    assert has_passage(RUN_LOG, workflow, "doesn't hold", "Report")


@pytest.mark.parametrize(("workflow", "actions"), [
    ("effects", ("`graph_read`", "`adjustment_set_chosen`", "`effect_estimated`",
                 "`effect_not_estimated`", "`dependence_tested`")),
    ("experiment", ("`design_read`", "`randomization_checked`", "`design_fitted`",
                    "`term_tested`"))])
def test_the_file_says_which_rows_hold_what_effects_and_experiment_chose(
        workflow: str, actions: tuple[str, ...]) -> None:
    assert has_passage(RUN_LOG, workflow, *actions)
    assert not has_passage(RUN_LOG, workflow, "describe", "periods", "doesn't hold")


@pytest.mark.parametrize("name", ["CONTEXT.md", "CHANGES.md"])
def test_no_note_says_that_effects_or_experiment_don_t_log_their_steps(name: str) -> None:
    said = " ".join((ROOT / name).read_text(encoding="utf-8").split())
    unlogged = re.findall(r"[^.]*don't log the choices inside their[^.]*\.", said)
    assert unlogged, "describe, periods and forecast still don't"
    for sentence in unlogged:
        assert "ffects" not in sentence and "xperiment" not in sentence, sentence


def test_the_file_says_which_rows_hold_prepare_s_choices() -> None:
    assert has_passage(RUN_LOG, "prepare", "`type_chosen`", "`split_drawn`", "`rows_removed`",
                       "`column_left_out`", "`cleaning_script_run`")
    assert not has_passage(RUN_LOG, "prepare", "doesn't hold", "how the data was split")


# --- The way there ----------------------------------------------------------------------------


@pytest.mark.parametrize("typed", ["run-log.csv", "run log"])
def test_start_here_s_index_sends_the_run_log_to_the_file(typed: str) -> None:
    lines = [line for line in start_here_text().splitlines() if INDEX_ROW.match(line)]
    assert any(typed in line and "28" in INDEX_ROW.match(line).group(2) for line in lines)


def test_what_explore_left_out_sends_a_reader_of_the_log_to_the_file() -> None:
    assert RUN_LOG in text_of("26-what-explore-left-out.md")


# --- The tasks --------------------------------------------------------------------------------


def shown_log_of(*words: str) -> Callable[[copilot_eval.Task], bool]:
    """A task of this file whose shown log holds each of `words`."""
    return lambda task: (task.kind == "report_explanation" and task.file.startswith("28")
                         and all(word in task.report for word in words))


TASKS_NEEDED = {
    "follow a run": shown_log_of("dataset_used", "model_picked"),
    "follow one model": shown_log_of("model_fitted", "settings_chosen"),
    "why a model was dropped": shown_log_of("model_dropped"),
    "who left a column out": lambda task: (shown_log_of("predictor_removed")(task)
                                           or shown_log_of("drop:")(task)),
    "the log doesn't hold it": lambda task: (shown_log_of()(task)
                                             and "doesn't hold" in task.good_answer),
}


@pytest.mark.parametrize("wanted", TASKS_NEEDED.values(), ids=list(TASKS_NEEDED))
def test_each_way_of_reading_has_a_dev_task_and_a_held_out_one(
        wanted: Callable[[copilot_eval.Task], bool]) -> None:
    assert {task.split for task in tasks() if wanted(task)} == {"dev", "held_out"}


def test_every_action_a_task_shows_is_one_the_log_holds() -> None:
    mine = [task for task in tasks() if task.file.startswith("28")]
    assert mine
    for task in mine:
        named = set(ACTION_NAMED.findall(task.good_answer)) - {"model_id"}
        held = set(run_log.ACTIONS).union(*(action.parameters | action.may_fill
                                            for action in run_log.ACTIONS.values()))
        assert named <= held, (task.id, named - held)


def test_start_here_has_a_routing_task_to_the_file() -> None:
    assert [task.id for task in tasks() if task.kind == "routing" and "28" in task.routes_to]
