"""Copilot file 28, `copilot/28-the-run-log.md`, teaches how to read the run log
(0.6 build ticket 45), and file 29, `copilot/29-what-a-log-holds.md`, loaded with it, what each
kind of run logs and how to read the rows of an effects or an experiment run (ticket 34) and of
a forecast, a periods or a describe run (ticket 35). Where 29 is split by Workflow, each file it
is split into is named for what a log holds too, and is read here with it.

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
# 29, and any file it was split into.
HOLDS_FILES = sorted(path.name for path in (ROOT / "copilot").glob("*log-holds*.md"))
# An action written in backticks, by the words the log's actions start with.
ACTION_NAMED = re.compile(r"`((?:choice|cleaning|column|confirmation|constants|dataset|"
                          r"feature|fill|interactions|leakage|link|model|node|predictor|"
                          r"proposal|rows|search|settings|split|target|type|warning|graph|"
                          r"units|adjustment|effect|dependence|design|randomization|term|"
                          r"levels|series|forecast|periods|period|lead|leads|columns|"
                          r"distribution|pairs|headline|collinearity|adjusted|unusual|drift|"
                          r"capability|top)"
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


@pytest.mark.parametrize("name", [RUN_LOG, *HOLDS_FILES])
def test_the_file_names_only_actions_and_names_the_log_holds(name: str) -> None:
    held = {*run_log.ACTIONS, *COLUMNS, "model_id"}
    for action in run_log.ACTIONS.values():
        held |= {*action.parameters, *action.may_fill}
    named = set(ACTION_NAMED.findall(text_of(name)))
    if name == RUN_LOG:
        assert {"model_fitted", "model_dropped", "model_picked", "predictor_removed"} <= named
    assert named, "the file names no action"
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


def one_file_teaches(*words: str) -> bool:
    """Whether one passage of 29, or of a file it was split into, holds every one of `words`."""
    return any(has_passage(name, *words) for name in HOLDS_FILES)


@pytest.mark.parametrize("workflow", ["describe", "periods", "forecast"])
def test_the_file_says_what_each_of_these_logs_leaves_out(workflow: str) -> None:
    """Their steps log their choices now (ticket 35), and the Report has the rest."""
    assert one_file_teaches(workflow, "doesn't hold", "Report")
    assert not one_file_teaches("describe, periods and forecast", "doesn't hold")


@pytest.mark.parametrize("words", [
    ("`series_built`", "`parts`", "held out"),
    ("`forecast_method_kept`", "`kept`", "`scores`", "seasonal naive"),
    ("`forecast_scored`", "Confirmation"),
    ("`forecast_made`", "`interval_multiples`"),
    ("`periods_tested`", "`kept`", "`p_value`"),
    ("`period_count_chosen`", "`first_steps`"),
    ("`periods_not_searched`", "too few"),
    ("`period_change_measured`", "in-sample"),
    ("`lead_offered`", "`lead_left_out`"),
    ("`distribution_chosen`", "`kept`", "AIC"),
    ("`pairs_ranked`", "`left_out`", "never", "p-value"),
    ("`headline_chosen`", "`headline_left_out`", "made"),
    ("`graph_read`", "only if the graph is right"),
    ("`adjustment_set_chosen`", "`held_fixed`", "`reasons`", "bias"),
    ("`effect_estimated`", "`estimate`", "`low`", "`high`", "`contrast_text`"),
    ("`levels_compared`", "`better`", "most Units", "furthest"),
    ("`effect_not_estimated`", "`reason`"),
    ("consistent", "`change_low`", "`change_high`", "holds 0"),
    ("`graph_checked`", "`contradicted`"),
    ("`dependence_tested`", "`found`", "`modifier`"),
    ("`design_read`", "`randomization_checked`", "`design_fitted`", "`terms_left_out`"),
    ("`term_tested`", "`adjusted_p_value`", "size"),
    ("`levels_compared`", "`best`", "`tied_for_best`", "worse")])
def test_a_file_teaches_the_rows_of_each_workflow_s_steps(words: tuple[str, ...]) -> None:
    assert one_file_teaches(*words)


def test_each_of_the_files_sends_its_reader_to_the_other() -> None:
    for name in HOLDS_FILES:
        assert name in text_of(RUN_LOG)
        assert RUN_LOG in text_of(name)


@pytest.mark.parametrize("name", ["CONTEXT.md", "CHANGES.md"])
def test_no_note_says_that_a_workflow_doesn_t_log_its_steps(name: str) -> None:
    """Every Workflow does, since tickets 34 and 35."""
    said = " ".join((ROOT / name).read_text(encoding="utf-8").split())
    assert re.findall(r"[^.]*don't log the choices inside their[^.]*\.", said) == []


def test_the_file_says_which_rows_hold_prepare_s_choices() -> None:
    assert one_file_teaches("prepare", "`type_chosen`", "`split_drawn`", "`rows_removed`",
                            "`column_left_out`", "`cleaning_script_run`")
    assert not one_file_teaches("prepare", "doesn't hold", "how the data was split")


# --- The way there ----------------------------------------------------------------------------


@pytest.mark.parametrize("typed", ["run-log.csv", "run log"])
def test_start_here_s_index_sends_the_run_log_to_the_file(typed: str) -> None:
    lines = [line for line in start_here_text().splitlines() if INDEX_ROW.match(line)]
    sent_to = [[name.strip() for name in INDEX_ROW.match(line).group(2).split(",")]
               for line in lines if typed in line]
    assert any(names[:2] == ["28", "29"] for names in sent_to)


def test_the_file_says_which_row_holds_a_join() -> None:
    assert has_passage(RUN_LOG, "`link_used`", "another dataset")


def test_what_explore_left_out_sends_a_reader_of_the_log_to_the_file() -> None:
    assert RUN_LOG in text_of("26-what-explore-left-out.md")


# --- The tasks --------------------------------------------------------------------------------


def shown_log_of(*words: str) -> Callable[[copilot_eval.Task], bool]:
    """A task of these files whose shown log holds each of `words`."""
    return lambda task: (task.kind == "report_explanation"
                         and task.file in (RUN_LOG, *HOLDS_FILES)
                         and all(word in task.report for word in words))


TASKS_NEEDED = {
    "follow a run": shown_log_of("dataset_used", "model_picked"),
    "follow one model": shown_log_of("model_fitted", "settings_chosen"),
    "why a model was dropped": shown_log_of("model_dropped"),
    "who left a column out": lambda task: (shown_log_of("predictor_removed")(task)
                                           or shown_log_of("drop:")(task)),
    "an effect of a category": shown_log_of("effect_estimated", "levels_compared"),
    "an effects run's other rows": lambda task: (
        shown_log_of("effect_not_estimated")(task)
        or shown_log_of("change_from_earlier")(task)),
    "an experiment": shown_log_of("design_fitted"),
    "a forecast": shown_log_of("forecast_method_kept"),
    "a periods run": shown_log_of("periods_tested"),
    "a describe run": lambda task: (shown_log_of("distribution_chosen")(task)
                                    or shown_log_of("headline_left_out")(task)),
    "the log doesn't hold it": lambda task: (shown_log_of()(task)
                                             and "doesn't hold" in task.good_answer),
}


@pytest.mark.parametrize("wanted", TASKS_NEEDED.values(), ids=list(TASKS_NEEDED))
def test_each_way_of_reading_has_a_dev_task_and_a_held_out_one(
        wanted: Callable[[copilot_eval.Task], bool]) -> None:
    assert {task.split for task in tasks() if wanted(task)} == {"dev", "held_out"}


def test_every_action_a_task_shows_is_one_the_log_holds() -> None:
    mine = [task for task in tasks() if task.file in (RUN_LOG, *HOLDS_FILES)]
    assert {task.file for task in mine} == {RUN_LOG, *HOLDS_FILES}
    # 28 is loaded with what a log holds, and what a log holds with 28.
    held_in = {name[:2] for name in HOLDS_FILES}
    for task in mine:
        assert (held_in & set(task.loads_with) if task.file == RUN_LOG
                else RUN_LOG[:2] in task.loads_with), task.id
    for task in mine:
        named = set(ACTION_NAMED.findall(task.good_answer)) - {"model_id"}
        held = set(run_log.ACTIONS).union(*(action.parameters | action.may_fill
                                            for action in run_log.ACTIONS.values()))
        assert named <= held, (task.id, named - held)


def test_start_here_has_a_routing_task_to_the_file() -> None:
    held_in = {name[:2] for name in HOLDS_FILES}
    routed = [set(task.routes_to) for task in tasks() if task.kind == "routing"
              and {"28", *held_in} & set(task.routes_to)]
    assert routed and all("28" in each and held_in & each for each in routed)
