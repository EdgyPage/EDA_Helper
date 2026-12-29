"""What 0.6 adds to the Copilot files and to the tasks that measure them (0.6 build ticket 30).

The checks every Copilot file keeps (its header's version, at most 9,000 characters, the
instruction rules' shape, ids given once, no banned wording, dev and held-out tasks) run over
the whole folder in `test_copilot_files.py`, and every task's good answer passes in
`test_copilot_eval.py`. The files on the run log are in `test_copilot_run_log_file.py`. This
file pins what else 0.6 adds:

- File 31 writes the Run file's `links`, 32 its `columns.known_times`, and 33 reads what an
  explore Report says of its links and of what each dataset adds.
- File 34 runs and reads a Replay script, 35 a predicting script, and 36 says which file of a
  run holds what.
- File 37 reads a column a model straightened, and 38, loaded beside 06, an effect that depends
  on another column and a question the data ask of a graph.
- Files 39 and 40 are parts moved out of 26 and 00, which outgrew their limits.
- File 41, loaded beside 34, has the scripts of a forecast, periods or describe run.
- No file says what 0.6 no longer does: that a Target's search stops, or that a fit reads
  `suite.fit_weights`.
- Each thing these files teach has a dev task and a held-out one.
"""

from __future__ import annotations

import json
import re

import pytest

import copilot_eval
from eda_helper import links, predict_functions
from eda_helper.predict_linked import WITHOUT_STUDY_ROWS
from eda_helper.replay_forecast import NEWER_FILE
from eda_helper.replay_functions import replay_verdict_of
from eda_helper.replay_tables import SCRIPT_FOLDER
from eda_helper.replay_workflows import FORECAST
from eda_helper.run_file import SECTION_KEYS, SECTIONS, problems_in_run_file, starting_run_file
from eda_helper.run_plan import KNOWN_TIMES_ID, LEAKAGE_CHECKS_ID
from eda_helper.steps_effects import (ARROW_MISSING, DEPENDENCE_CONFIRMATION_ID,
                                      GRAPH_QUESTIONS_ID)
from test_copilot_files import FILES, blocks_of, tasks_of, text_of
from test_copilot_files_for_0_5 import COPILOT, RUN_FILE_KEY, all_tasks, has_passage

LINKING = "31-linking-datasets.md"
KNOWN_TIMES = "32-when-a-value-was-known.md"
LINKS_AND_NODES = "33-reading-links-and-nodes.md"
REPLAY = "34-a-replay-script.md"
PREDICTING = "35-a-predicting-script.md"
FILES_BEHIND = "36-the-files-behind-a-report.md"
STRAIGHTENED = "37-straightened-columns.md"
DEPENDS_ON = "38-what-an-effect-depends-on.md"
OTHER_SCRIPTS = "41-forecast-periods-and-describe-scripts.md"
ADDED = (LINKING, KNOWN_TIMES, LINKS_AND_NODES, REPLAY, PREDICTING, FILES_BEHIND, STRAIGHTENED,
         DEPENDS_ON, OTHER_SCRIPTS)
# What 0.6 teaches, by a word an Index line of file 00 sends to the files named.
TOPICS = {"link it by": "31", "its values never change": "31", "known_times": "32",
          "leakage": "32", "what each node adds": "33", "with the keys shuffled": "33",
          "replay script": "34", "not reproduced": "34", "-predict.py": "35", "as_of": "35",
          "trace.json": "36", "versions.json": "36", "straightened": "37",
          "is an arrow missing?": "06, 38", "the smallest list": "39",
          "forecast on from newer weeks": "34, 41"}
# What a file no longer true of 0.6 said, in the words it said it in.
NO_LONGER = re.compile(r"(?i)search stopped|stops? (?:a|the|that) Target's search|"
                       r"its search stops|original share of the fit")


def flat(name: str) -> str:
    return " ".join(text_of(COPILOT / name).split())


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_no_file_says_what_0_6_no_longer_does(path: object) -> None:
    assert NO_LONGER.findall(flat(path.name)) == []


@pytest.mark.parametrize("name", [LINKING, KNOWN_TIMES])
def test_each_json_block_is_sections_the_run_file_check_takes(name: str) -> None:
    blocks = blocks_of(COPILOT / name, "json")
    assert blocks
    for code in blocks:
        assert problems_in_run_file({**starting_run_file("explore"), **json.loads(code)}) == []


@pytest.mark.parametrize("name", ADDED)
def test_the_new_files_name_only_the_run_file_s_keys(name: str) -> None:
    for section, key in RUN_FILE_KEY.findall(text_of(COPILOT / name)):
        if section in SECTIONS:
            assert key in SECTION_KEYS.get(section, ()), f"{section}.{key}"


@pytest.mark.parametrize("words", [
    ("`keys`", "same name in both"), ("match doesn't show it",),
    ("`known_at`", "end of its day"), ("share a day", "reads the row and warns"),
    ("later day is never read",), ("`fixed`", "only where the person says"),
    ("`links.cutoff_column`", "earlier time")],
    ids=["the key", "a match", "known at", "the same day", "a later day", "fixed", "a cutoff"])
def test_linking_teaches_each_rule_of_a_link(words: tuple[str, ...]) -> None:
    assert has_passage(LINKING, *words)


@pytest.mark.parametrize("words", [
    ("`before_outcome`", "nothing checks it"), ("`known_at`", "outcome time"),
    ("no warning", "isn't shown to be safe"), ("doesn't withdraw the Proposal",)])
def test_known_times_teaches_what_no_check_can_say(words: tuple[str, ...]) -> None:
    assert has_passage(KNOWN_TIMES, *words)


def test_known_times_names_the_run_plan_s_two_tables() -> None:
    for artifact in (KNOWN_TIMES_ID, LEAKAGE_CHECKS_ID):
        assert f"`{artifact}`" in text_of(COPILOT / KNOWN_TIMES)


def test_reading_links_gives_each_mark_and_never_calls_a_key_right() -> None:
    text = flat(LINKS_AND_NODES)
    assert "Finding a match doesn't show that a key is right" in text
    for mark in (links.WRITTEN_TWO_WAYS.removeprefix("keys "), "two processes",
                 links.NO_BETTER_THAN_SHUFFLED):
        assert mark in text, mark


def test_a_replay_script_s_verdicts_are_the_ones_it_prints() -> None:
    text = flat(REPLAY)
    with_a_change = replay_verdict_of(["a"], [], 3).removesuffix(". a")
    for verdict in (replay_verdict_of([], [], 3), with_a_change, "doesn't match",
                    "Not reproduced"):
        assert f'"{verdict}"' in text, verdict
    assert replay_verdict_of([], ["b"], 3).startswith("doesn't match")
    assert has_passage(REPLAY, "doesn't say that the choices were good")


@pytest.mark.parametrize("words", [
    ("`types` lists", "Unit key"), ("ended midweek", "again from both"),
    ("never shows that they were used",), ("left out", "first week forecast"),
    ("Validation weeks", "far off"), ("never every number of the Report",),
    ("no fault by itself",)],
    ids=["the columns", "the last week", "the last line", "a week left out", "the intervals",
         "what it lists", "not everything"])
def test_the_other_scripts_teach_newer_weeks_and_what_they_leave_out(words: tuple[str, ...]
                                                                     ) -> None:
    assert has_passage(OTHER_SCRIPTS, *words)


def test_the_other_scripts_name_the_files_the_scripts_write() -> None:
    text = text_of(COPILOT / OTHER_SCRIPTS)
    assert f"`{SCRIPT_FOLDER}/{NEWER_FILE}`" in text
    assert f"`{SCRIPT_FOLDER}/{FORECAST}-tables`" in text


def test_a_predicting_script_s_columns_and_command_are_the_ones_it_has() -> None:
    text = text_of(COPILOT / PREDICTING)
    for name in (predict_functions.OUTSIDE_COLUMN, predict_functions.CHECK_COLUMN,
                 predict_functions.LEVEL_COLUMN, WITHOUT_STUDY_ROWS, "AS_OF"):
        assert f"`{name}`" in text, name
    # What says whether to trust a row comes first.
    assert text.index("1. `outside_training`") < text.index("3. `prediction_interval_level`")


def test_the_files_behind_a_report_names_each_file_of_the_packet() -> None:
    for name in ("trace.json", "rows.csv", "versions.json", "requirements.txt", "README.md",
                 "run-log.csv"):
        assert f"`packet/{name}`" in text_of(COPILOT / FILES_BEHIND), name


def test_what_an_effect_depends_on_reads_the_finds_and_the_questions() -> None:
    text = text_of(COPILOT / DEPENDS_ON)
    for word in (DEPENDENCE_CONFIRMATION_ID, GRAPH_QUESTIONS_ID, ARROW_MISSING):
        assert word in text, word
    assert has_passage(DEPENDS_ON, "until the person answers", "graph's own estimate")


@pytest.mark.parametrize(("name", "leads_to"), [
    ("02-writing-a-run-file.md", LINKING), ("02-writing-a-run-file.md", KNOWN_TIMES),
    ("06-the-causal-graph.md", DEPENDS_ON), ("10-a-run-s-models-afterwards.md", PREDICTING),
    ("26-what-explore-left-out.md", "39-fewer-predictors.md"),
    ("27-an-effects-report-s-events-and-units.md", LINKING)])
def test_the_files_before_0_6_send_a_reader_to_the_new_ones(name: str, leads_to: str) -> None:
    assert leads_to in text_of(COPILOT / name)


# --- The tasks --------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ADDED)
def test_each_new_file_has_two_dev_tasks_and_two_held_out_ones(name: str) -> None:
    splits = [task.split for task in tasks_of(name.removesuffix(".md"))]
    assert splits.count("dev") >= 2 and splits.count("held_out") >= 2, splits


@pytest.mark.parametrize("number", [name[:2] for name in (*ADDED, "39-")])
def test_a_dev_and_a_held_out_routing_task_go_to_each_new_file(number: str) -> None:
    routed = {task.split for task in all_tasks()
              if task.kind == "routing" and number in task.routes_to}
    assert routed == {"dev", "held_out"}


def test_no_task_s_text_says_what_0_6_no_longer_does() -> None:
    for task in all_tasks():
        for text in (task.prompt, task.report, task.good_answer):
            assert NO_LONGER.findall(" ".join(text.split())) == [], task.id


def test_each_routing_task_loads_the_three_routing_files() -> None:
    for task in all_tasks():
        if task.kind == "routing":
            assert {task.file[:2], *task.loads_with} == set(copilot_eval.ROUTING_FILES), task.id
