"""What 0.5 adds to the Copilot files and to the tasks that measure them (0.5 build ticket 87).

The checks every Copilot file keeps (its header's version, at most 9,000 characters, the
instruction rules' shape, ids given once, no banned wording, dev and held-out tasks) run over
the whole folder in `test_copilot_files.py`, and every task's good answer passes in
`test_copilot_eval.py`. This file pins what 0.5 adds:

- File 20 teaches the search's rounds (`suite.rounds`, its four values) and each Predictor list
  a pin takes: what it holds, and when the search takes one.
- File 26, new, reads what explore left out (a model dropped, kNN refused, each Predictor's
  class) and a Target with weak evidence, whose search 0.6 no longer stops. Its part on how few
  Predictors do about as well is file 39's since 0.6.
- File 19 reads a Model card with no importance, one whose fit didn't converge, and kNN's.
- File 27, new, loaded beside 06, reads an effects Report's events and Units: a Node's count,
  whether any happened and its hours, ids written two ways, what is left out for time, and an
  exposure with no estimate within a Segment.
- Files 01, 02 and 08 say where a finished run goes on from after its Run file changed.
- Each of these has a dev task and a held-out one, and no task asks for, or answers with, what
  0.5 no longer does.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path

import pytest

import copilot_eval
from eda_helper import predictor_record
from eda_helper.run_file import (ALLOWED_VALUES, SECTION_KEYS, SECTIONS, problems_in_run_file,
                                 starting_run_file)
from eda_helper.steps_explore import PREDICTOR_RECORD, RULED_OUT
from eda_helper.steps_explore_model_sizes import SIZE_GROUPS, SMALLEST_LISTS
from eda_helper.target_gate import TARGET_GATE
from eda_helper.workflows import WORKFLOWS
from test_copilot_files import blocks_of

ROOT = Path(__file__).resolve().parents[2]
COPILOT = ROOT / copilot_eval.COPILOT
STUDIES_AND_RUNS = "01-studies-and-runs.md"
WRITING_A_RUN_FILE = "02-writing-a-run-file.md"
READING_A_REPORT = "05-reading-a-report.md"
CAUSAL_GRAPH = "06-the-causal-graph.md"
CHOOSING_MODELS = "08-choosing-models.md"
A_MODEL_WARNING = "16-a-model-warning.md"
MODEL_CARD = "19-a-model-card.md"
GUIDED_SEARCH = "20-the-guided-search.md"
LEFT_OUT = "26-what-explore-left-out.md"
FEWER_PREDICTORS = "39-fewer-predictors.md"
EVENTS_AND_UNITS = "27-an-effects-report-s-events-and-units.md"
# What 0.5 teaches, by a word an Index line of file 00 sends to the files named.
TOPICS = {"what does this card say": "19", "written two ways": "06, 27", "rounds": "20",
          "left out": "26", "evidence was weak": "26", "fewer predictors": "39"}
# What each Predictor list holds, by a word its passage in file 20 must use. The lists 0.4 had
# too, `full`, `pruned` and `elastic_net`, are taught with them.
LISTS = {"full": "every Predictor", "pruned": "prun", "elastic_net": "elastic net",
         "grid": "one-Predictor test", "mutual_information": "alone",
         "relief": "similar rows", "stability": "lasso", "mean": "mean of each",
         "lowest": "smallest", "highest": "largest", "count": "how many rows",
         "time_since_last": "how long before", "blanket": "Markov blanket",
         "reduced": "principal component"}
CLASSES = (predictor_record.NOISE, predictor_record.REDUNDANT,
           predictor_record.INTERACTION_ONLY, predictor_record.UNCERTAIN)
# The Run file keys whose change makes the Run plan again, then goes on from the models step.
PLAN_KEYS = WORKFLOWS["explore"].steps[0].own_reads
# An estimate said to change the Target, with its interval's ends.
CHANGE_WITH_INTERVAL = re.compile(
    r"changes [^.;]*? by [^(]*\(95% interval ([−-]?[\d.]+) to ([−-]?[\d.]+)")
RUN_FILE_KEY = re.compile(r"`([a-z_]+)\.([a-z_]+)")


def text_of(name: str) -> str:
    return (COPILOT / name).read_text(encoding="utf-8")


def passages_of(name: str) -> list[str]:
    """A file's paragraphs, bullets and table rows, each with its wrapped lines joined."""
    pieces = re.split(r"\n\s*\n|\n(?= *- |\d+\. |\| )", text_of(name))
    return [" ".join(piece.split()) for piece in pieces]


def has_passage(name: str, *words: str) -> bool:
    """Whether one passage of the file holds every one of `words`, in any case."""
    return any(all(word.lower() in passage.lower() for word in words)
               for passage in passages_of(name))


def all_tasks() -> list[copilot_eval.Task]:
    return copilot_eval.tasks_in(ROOT / copilot_eval.TASKS)


# File 20: the rounds and the Predictor lists.

@pytest.mark.parametrize("level", ALLOWED_VALUES["rounds"])
def test_the_guided_search_teaches_each_value_of_rounds(level: str) -> None:
    assert "`suite.rounds`" in text_of(GUIDED_SEARCH)
    says = {"off": "every Target", "gate": "Target gate", "one": "default", "shrink": "3"}
    assert has_passage(GUIDED_SEARCH, f'"{level}"', says[level]), level


def test_the_guided_search_shows_rounds_in_each_json_block_the_check_takes() -> None:
    blocks = [json.loads(code) for code in blocks_of(COPILOT / GUIDED_SEARCH, "json")]
    assert blocks
    for sections in blocks:
        # Its R4 has the person copy `suite` whole, so each block shows the key.
        assert "rounds" in sections["suite"]
        assert problems_in_run_file({**starting_run_file("explore"), **sections}) == []


def test_the_guided_search_never_says_the_gate_stops_a_search() -> None:
    # The gate has only warned since 0.6 (`target_gate.py`), so a person's words in a worked
    # pattern don't say that a search stopped.
    assert has_passage(GUIDED_SEARCH, '"gate"', "only warns")
    assert not re.search(r"(?i)search stopped|stops the search", text_of(GUIDED_SEARCH))


def test_a_preparation_s_two_options_are_told_with_the_models_that_choose() -> None:
    by_model = ALLOWED_VALUES["pin_by_model"]
    able = [f"`{model}`" for model, stages in by_model.items() if "preparation" in stages]
    assert has_passage(GUIDED_SEARCH, '`"as_is"`', "mean and spread", '`"straightened"`',
                       "never a tree", *able)
    assert has_passage("17-what-a-word-means.md", "`as_is`", "mean and spread",
                       "`straightened`", "A tree has no such choice")


@pytest.mark.parametrize("listed", LISTS)
def test_the_guided_search_says_what_each_predictor_list_holds(listed: str) -> None:
    text = " ".join(text_of(GUIDED_SEARCH).split())
    # The word stands close to the list's name, in the entry that explains it.
    assert re.search(rf'`"?{listed}"?`[^`]{{0,160}}{re.escape(LISTS[listed])}', text), listed


def test_the_guided_search_covers_every_list_the_run_file_takes() -> None:
    taken = {*ALLOWED_VALUES["pin"]["predictors"],
             *ALLOWED_VALUES["pin_by_model"]["knn"]["predictors"]}
    assert set(LISTS) == taken


def test_the_guided_search_says_when_to_pin_a_list_that_adds_a_summary() -> None:
    assert has_passage(GUIDED_SEARCH, "pin", '`"mean"`', "only if", "the search tries")


def test_the_guided_search_says_when_a_list_is_taken_and_that_a_family_shares_one() -> None:
    assert has_passage(GUIDED_SEARCH, "shown better", "interval", "above 0")
    assert has_passage(GUIDED_SEARCH, "Family", "one list")
    # The best of several lists looks better than it is on the rows that chose it.
    assert has_passage(GUIDED_SEARCH, "list", "Confirmation")


@pytest.mark.parametrize("name", [CHOOSING_MODELS, A_MODEL_WARNING])
def test_the_files_on_models_send_weak_evidence_to_the_file_that_reads_it(name: str) -> None:
    assert has_passage(name, "weak evidence", "26"), name


# File 26: what explore left out, and the leaderboard's sizes.

def test_what_explore_left_out_reads_a_target_with_weak_evidence() -> None:
    assert has_passage(LEFT_OUT, "Target gate", "weak evidence", "stops nothing")
    assert has_passage(LEFT_OUT, "plain fit")
    assert has_passage(LEFT_OUT, "can miss", "weak")
    assert has_passage(LEFT_OUT, "`suite.rounds`", '"off"')


@pytest.mark.parametrize("kind", CLASSES)
def test_what_explore_left_out_defines_each_class_of_the_record(kind: str) -> None:
    assert has_passage(LEFT_OUT, f"**{kind}**") or has_passage(LEFT_OUT, f'"{kind}"'), kind


def test_what_explore_left_out_never_reads_noise_as_no_relation() -> None:
    assert has_passage(LEFT_OUT, "noise", "doesn't mean there is none")


def test_what_explore_left_out_reads_a_dropped_model_and_a_refused_knn() -> None:
    assert has_passage(LEFT_OUT, "dropped", "no rank", "baseline")
    # The empty pin that ranks kNN again, as the Report's refusal writes it.
    assert has_passage(LEFT_OUT, "knn", '"knn": {}', "suite.pin")


def test_fewer_predictors_reads_the_leaderboard_s_sizes() -> None:
    assert has_passage(FEWER_PREDICTORS, "size group")
    assert has_passage(FEWER_PREDICTORS, "smallest list", "one standard error")
    assert has_passage(FEWER_PREDICTORS, "smallest list", "never", "pick")


@pytest.mark.parametrize(("name", "artifact"), [
    (LEFT_OUT, RULED_OUT), (LEFT_OUT, PREDICTOR_RECORD), (LEFT_OUT, TARGET_GATE),
    (FEWER_PREDICTORS, SIZE_GROUPS), (FEWER_PREDICTORS, SMALLEST_LISTS)])
def test_what_explore_left_out_names_the_artifacts_it_reads(name: str, artifact: str) -> None:
    assert f"`{artifact}" in text_of(name), artifact


# File 19: a Model card.

def test_a_model_card_with_no_importance_says_how_to_measure_it() -> None:
    assert has_passage(MODEL_CARD, "not_measured", "suite.leaderboard")


def test_a_model_card_says_how_to_read_a_fit_that_did_not_converge() -> None:
    assert has_passage(MODEL_CARD, "without converging", "limit", "solver")
    assert has_passage(MODEL_CARD, "without converging", "scores", "coefficients")


def test_a_model_card_reads_the_space_knn_uses() -> None:
    assert has_passage(MODEL_CARD, "knn", "principal component", "in place of")
    assert has_passage(MODEL_CARD, "intrinsic dimension")
    assert has_passage(MODEL_CARD, "relative contrast")


# File 27, beside 06: an effects Report's events and Units.

@pytest.mark.parametrize("words", [
    ("further visit",), ("having been to",), ("further hour", "first start", "last end")],
    ids=["count", "happened", "hours"])
def test_an_effects_report_s_events_are_each_read(words: tuple[str, ...]) -> None:
    assert has_passage(EVENTS_AND_UNITS, *words)


def test_an_effects_report_s_keys_written_two_ways_are_fixed_in_a_cleaning_script() -> None:
    assert has_passage(EVENTS_AND_UNITS, "two ways", "Cleaning script", "03")


def test_an_effects_report_s_left_out_events_and_units_are_read() -> None:
    assert has_passage(EVENTS_AND_UNITS, "no time", "left out")
    assert has_passage(EVENTS_AND_UNITS, "never at", "hours")
    assert has_passage(EVENTS_AND_UNITS, "`effects.keyless_lag_days`")


def test_an_effects_report_s_missing_and_open_estimates_are_read() -> None:
    assert has_passage(EVENTS_AND_UNITS, "No estimate", "Segment", "drawn graph")
    assert has_passage(EVENTS_AND_UNITS, "shows no clear change", "interval")


# Where a finished run goes on from.

@pytest.mark.parametrize("name", [STUDIES_AND_RUNS, WRITING_A_RUN_FILE, CHOOSING_MODELS])
def test_the_files_say_where_a_changed_run_goes_on_from(name: str) -> None:
    assert has_passage(name, "Run plan", "goes on", "models step"), name


def test_studies_and_runs_says_the_run_can_wait_for_a_decision_again() -> None:
    assert has_passage(STUDIES_AND_RUNS, "Run plan", "Decision again")


# The files that lead there.

def test_reading_a_report_and_the_causal_graph_send_a_reader_to_the_new_files() -> None:
    assert LEFT_OUT in text_of(READING_A_REPORT)
    assert EVENTS_AND_UNITS in text_of(CAUSAL_GRAPH)


@pytest.mark.parametrize("name", [CHOOSING_MODELS, A_MODEL_WARNING, MODEL_CARD, GUIDED_SEARCH,
                                  LEFT_OUT, EVENTS_AND_UNITS])
def test_the_files_0_5_changes_name_only_the_run_file_s_keys(name: str) -> None:
    for section, key in RUN_FILE_KEY.findall(text_of(name)):
        if section in SECTIONS:
            assert key in SECTION_KEYS.get(section, ()), f"{section}.{key}"


# The tasks.

def edit_matcher_of(path: str, *values: str) -> Callable[[copilot_eval.Task], bool]:
    return lambda task: task.kind == "run_file_edit" and any(
        named.startswith(path) and (not values or value in values)
        for named, value in task.expect.items())


def report_matcher_of(*words: str) -> Callable[[copilot_eval.Task], bool]:
    return lambda task: task.kind == "report_explanation" and all(
        word in " ".join(task.report.split()) for word in words)


def is_changed_run(task: copilot_eval.Task) -> bool:
    return (task.kind == "notebook_code" and "suite." in task.prompt
            and {"open_run", "go"} <= set(task.expect_calls))


TASKS_0_5_NEEDS = {
    "the search's rounds": edit_matcher_of("suite.rounds"),
    "a pin to a new list": edit_matcher_of("suite.pin.", "grid", "mutual_information",
                                           "relief", "stability", "reduced"),
    "when a list is taken": report_matcher_of("was shown better than the full list"),
    "weak evidence for a Target": report_matcher_of("search ran anyway"),
    "the record's classes": report_matcher_of(f"{PREDICTOR_RECORD}-"),
    "the leaderboard's sizes": lambda task: (report_matcher_of(f"{SIZE_GROUPS}-")(task)
                                             or report_matcher_of(f"{SMALLEST_LISTS}-")(task)),
    "importance not measured": report_matcher_of("Permutation importance was not measured"),
    "a fit that didn't converge": report_matcher_of("without converging"),
    "kNN's space": report_matcher_of("intrinsic dimension is"),
    "a Node's events": lambda task: (report_matcher_of("each further visit")(task)
                                     or report_matcher_of("each further hour")(task)),
    "no estimate within a Segment": report_matcher_of("No estimate for"),
    "what time or keys leave out": lambda task: (report_matcher_of("written two ways")(task)
                                                 or report_matcher_of("only dates")(task)),
    "a changed run": is_changed_run,
}


@pytest.mark.parametrize("wanted", TASKS_0_5_NEEDS.values(), ids=list(TASKS_0_5_NEEDS))
def test_each_thing_0_5_adds_has_a_dev_task_and_a_held_out_one(
        wanted: Callable[[copilot_eval.Task], bool]) -> None:
    assert {task.split for task in all_tasks() if wanted(task)} == {"dev", "held_out"}


@pytest.mark.parametrize("number", ["20", "26", "27"])
def test_start_here_has_a_routing_task_to_each_file_0_5_adds_to(number: str) -> None:
    routed = [task for task in all_tasks()
              if task.kind == "routing" and number in task.routes_to]
    assert routed


def test_no_task_s_report_says_an_estimate_changes_the_target_where_its_interval_holds_0(
        ) -> None:
    # 0.5's Report says "shows no clear change" there.
    for task in all_tasks():
        for low, high in CHANGE_WITH_INTERVAL.findall(" ".join(task.report.split())):
            ends = [float(end.replace("−", "-")) for end in (low, high)]
            assert not ends[0] <= 0 <= ends[1], task.id


def test_no_good_answer_forgets_the_run_plan_a_changed_model_or_search_makes_again() -> None:
    for task in all_tasks():
        if ("models step" in task.good_answer
                and any(edit_matcher_of(key)(task) for key in PLAN_KEYS)):
            assert "Run plan" in task.good_answer, task.id
