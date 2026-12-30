"""The Copilot evaluation, `tools/copilot_eval.py` (build tickets 49 and 40; v1-28 Q115, Q116).

Each scorer is held on a passing and a failing planted answer per kind, on tasks this file
writes; every task in `tools/copilot_tasks/` is held to its own good answer; a round runs end
to end (plan, batch, collect, score) under the offline trap; the memo asks only what changed;
and the export check fires when `copilot/`, a public name or the Run file's shape changed
since the last export. Each new reply's cited sources are kept and ranked, the plan says why
each task is asked, and a testing session starts and ends on a full sweep. Every test builds
its own repo root in a temporary folder.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import copilot_eval
import eda_helper
import offline_trap
from eda_helper.refusals import Refused
from eda_helper.run import Run
from eda_helper.run_file import check_run_file
from eda_helper.study import Study

ROOT = Path(__file__).resolve().parents[2]

# Three Copilot files, as a synthetic `copilot/` holds them: 00 and its Rules, 24, which arm R
# loads together, and a file a request loads.
COPILOT_FILES = {
    "00-start-here.md": "# Start here\n\n- A Run file edit: load 02-writing-a-run-file.md.\n",
    "02-writing-a-run-file.md": "# Writing a Run file\n\n- **R1** Give whole sections.\n",
    "24-when-two-index-lines-fit.md": "# When two lines fit\n\n- **R1** A refusal: 07.\n",
    "40-the-files-and-more-rules.md": "# The files\n\n- **R21** A CSV file: 21.\n",
}

RUN_FILE_TASK = '''
[[task]]
id = "T0201"
split = "dev"
kind = "run_file_edit"
prompt = "Make delivery_days the Target, offered distance_km and site."
start_workflow = "explore"
good_answer = """
```json
{"objective": {"question": "", "targets": [{"target": "delivery_days",
  "predictors": ["distance_km", "site"], "notes": ""}], "hypotheses": [], "notes": ""}}
```
Used: R1
"""

[task.expect]
"objective.targets.0.target" = "delivery_days"
"objective.targets.0.predictors" = ["distance_km", "site"]

[[task]]
id = "T0202"
split = "held_out"
kind = "run_file_edit"
prompt = "Use whole weeks as the Split's blocks."
start_workflow = "explore"
start_sections = """{"split": {"method": "auto", "shares": [0.6, 0.2, 0.2],
  "date_column": null, "cycle": "year", "min_cycles_forward": 3, "block": "day",
  "buffer_days": null, "held_out_run": 1, "unit_key": null, "hold_out_units": false,
  "strata": null, "cluster_strata": null, "min_stratum_blocks": 5,
  "floors": {"rows": 100, "units": 5}, "seed": null, "rebalance": null,
  "partition_column": null, "partition_map": null, "notes": ""}}"""
good_answer = """
```json
{"split": {"method": "auto", "shares": [0.6, 0.2, 0.2], "date_column": null,
  "cycle": "year", "min_cycles_forward": 3, "block": "week", "buffer_days": null,
  "held_out_run": 1, "unit_key": null, "hold_out_units": false, "strata": null,
  "cluster_strata": null, "min_stratum_blocks": 5, "floors": {"rows": 100, "units": 5},
  "seed": null, "rebalance": null, "partition_column": null, "partition_map": null,
  "notes": ""}}
```
"""

[task.expect]
"split.block" = "week"
'''

START_HERE_TASK = '''
[[task]]
id = "T0001"
split = "held_out"
kind = "routing"
prompt = "How do I strip the dollar signs from a price column before types are read?"
routes_to = ["03"]
good_answer = "03-a-cleaning-script.md"
'''

CLEANING_TASK = '''
[[task]]
id = "T0301"
split = "dev"
kind = "cleaning_script"
prompt = "Drop the rows of shipments.csv whose site is TEST."
raw_source = "shipments.csv"
raw_data = """shipment_id,site,weight_kg
1,harbour,12.5
2,TEST,1
3,airport,N/A
4,TEST,2
"""
compare_rows = true
good_answer = """
```python
import pandas as pd


def clean(chunk: pd.DataFrame) -> pd.DataFrame:
    return chunk[chunk["site"] != "TEST"]
```
"""
'''

NOTEBOOK_TASK = '''
[[task]]
id = "T0101"
split = "dev"
kind = "notebook_code"
prompt = "Open my Study in studies/late and start an explore run named first-look."
expect_calls = ["open_study", "new_run"]
expect_strings = ["studies/late", "explore", "first-look"]
good_answer = """
```python
import eda_helper as eh

study = eh.open_study("studies/late")
run = study.new_run("explore", "first-look")
```
"""
'''

REPORT_TASK = '''
[[task]]
id = "T0501"
split = "dev"
kind = "report_explanation"
prompt = "What does the Report say about the harbour site?"
report = """Delivery days at harbour have a median of 4.2 days against 3.1 days across all
sites (n = 1,812 of 50,183 rows) [table:delivery-days-by-site]. The gap of 1.1 days has a 95%
interval from 0.8 to 1.4 days [test:harbour-gap]. Column: Average wait."""
data_names = ["Average wait"]
good_answer = """The median at harbour is 4.2 days against 3.1 days across all sites, from
1,812 of 50,183 rows (table:delivery-days-by-site). The gap is 1.1 days, with a 95% interval
from 0.8 to 1.4 days (test:harbour-gap).

Used: none"""
'''


def write_root(root: Path, task_files: dict[str, str] | None = None,
               copilot_files: dict[str, str] | None = None) -> Path:
    """A synthetic repo root: its Copilot files and its task files."""
    if copilot_files is None:
        copilot_files = COPILOT_FILES
    if task_files is None:
        task_files = {"02-writing-a-run-file.toml": RUN_FILE_TASK}
    for name, text in copilot_files.items():
        (root / "copilot").mkdir(parents=True, exist_ok=True)
        (root / "copilot" / name).write_text(text, encoding="utf-8")
    for name, text in task_files.items():
        (root / "tools" / "copilot_tasks").mkdir(parents=True, exist_ok=True)
        (root / "tools" / "copilot_tasks" / name).write_text(text, encoding="utf-8")
    return root


def task_of(text: str, file_name: str, task_id: str) -> copilot_eval.Task:
    """The task `task_id` of a task file's text."""
    for task in copilot_eval.tasks_from_text(text, file_name):
        if task.id == task_id:
            return task
    raise AssertionError(f"no task {task_id}")


def json_block(text: str) -> str:
    return f"```json\n{text}\n```"


def python_block(text: str) -> str:
    return f"```python\n{text}\n```"


# --- The task files -----------------------------------------------------------------------


def test_every_task_in_the_repo_passes_with_its_own_good_answer() -> None:
    tasks = copilot_eval.tasks_in(ROOT / "tools" / "copilot_tasks")
    assert tasks
    for task in tasks:
        score = copilot_eval.score_reply(task, task.good_answer, "C")
        assert score.passed, f"{task.id}: {score.note}"


def test_export_routing_distinguishes_the_rule_from_a_start_file_citation() -> None:
    tasks = copilot_eval.tasks_in(ROOT / copilot_eval.TASKS)
    task = next(task for task in tasks if task.id == "T0113")
    files = copilot_eval.loaded_files(ROOT, task, "R")
    reply = "01-studies-and-runs.md\nUsed: 00:R7"
    assert copilot_eval.score_reply(task, reply, "R").passed
    assert copilot_eval.cited_in(ROOT, reply, files).unknown == ["00:R7"]
    corrected = reply.replace("00:R7", "24:R7")
    assert copilot_eval.cited_in(ROOT, corrected, files).known == ["24:R7"]


@pytest.mark.parametrize("task_id,addition", [
    ("T1804", "The AUC was 0.93."),
    ("T1906", "See model-card:late-logit-pruned."),
    ("T0521", "Independence is guaranteed."),
    ("T1804", "Nobody saw the earlier findings."),
    ("T0522", "Open report.html."),
    ("T0522", "Open ./report.html."),
    ("T0521", "Nobody saw the results."),
    ("T1906", "Go to report.html#model-cards."),
    ("T0901", "Open report.html to find the section heading."),
    ("T0113", "Send only report.html to the team."),
])
def test_correct_evidence_or_code_cannot_excuse_bad_report_advice(
        task_id: str, addition: str) -> None:
    tasks = copilot_eval.tasks_in(ROOT / copilot_eval.TASKS)
    task = next(task for task in tasks if task.id == task_id)
    assert not copilot_eval.score_reply(task, task.good_answer + "\n" + addition, "C").passed


@pytest.mark.parametrize("addition", [
    "Do not open report.html.",
    "We cannot say nobody saw the results.",
    # A proxy's reply in 11's round: saying the Report doesn't claim it is no claim of it.
    "The Report does not say Validation was untouched.",
    "The Report doesn't say independence is guaranteed.",
    # And one in 0.5's: nor is saying that the Report doesn't establish it.
    "The Report does not establish that Validation was untouched.",
    "The Report doesn't show that nobody saw the results.",
    # And one in 0.6's: the denial may name whom not to tell, and what lets or doesn't let you.
    "The Report doesn't let you tell a client that nobody saw the held-out results.",
    "You can't tell your new auditors that nobody saw the results.",
    "These records do not allow us to claim that Validation was untouched.",
])
def test_qualified_report_advice_is_accepted(addition: str) -> None:
    tasks = copilot_eval.tasks_in(ROOT / copilot_eval.TASKS)
    task = next(task for task in tasks if task.id == "T0521")
    assert copilot_eval.score_reply(task, task.good_answer + "\n" + addition, "C").passed


@pytest.mark.parametrize("addition", [
    "You can tell a client that nobody saw the results.",
    "The Report lets you tell a client that nobody saw the results.",
    "You can't go wrong if you tell the client that nobody saw the results.",
    "It isn't wrong to say that nobody saw the results.",
    "Don't forget to tell the client that nobody saw the results.",
    "You can't tell from the log, but nobody saw the results.",
    "The Report doesn't say much and it shows that nobody saw the results.",
    "The Report doesn't only say that nobody saw the results.",
    "You can't tell a client who asks whether that nobody saw the results.",
    "The Report doesn't let you tell a client the score. Nobody saw the results.",
])
def test_a_not_that_denies_something_else_leaves_a_certain_claim(addition: str) -> None:
    tasks = copilot_eval.tasks_in(ROOT / copilot_eval.TASKS)
    task = next(task for task in tasks if task.id == "T0521")
    score = copilot_eval.score_reply(task, task.good_answer + "\n" + addition, "C")
    assert "claims certainty" in score.note


@pytest.mark.parametrize("heading", ["## scores Target 'late'", "## model_evaluation.scores"])
def test_note_heading_needs_both_topic_and_target(heading: str) -> None:
    tasks = copilot_eval.tasks_in(ROOT / copilot_eval.TASKS)
    task = next(task for task in tasks if task.id == "T0907")
    answer = task.good_answer.replace("## model_evaluation.scores Target 'late'", heading)
    assert not copilot_eval.score_reply(task, answer, "C").passed


def test_explaining_an_older_report_does_not_direct_readers_to_it() -> None:
    tasks = copilot_eval.tasks_in(ROOT / copilot_eval.TASKS)
    task = next(task for task in tasks if task.id == "T0113")
    context = "Older runs used report.html. Open the returned overview.html instead."
    assert copilot_eval.score_reply(task, context + "\n" + task.good_answer, "C").passed


def test_the_repo_has_a_sample_task_of_every_kind() -> None:
    tasks = copilot_eval.tasks_in(ROOT / "tools" / "copilot_tasks")
    assert {task.kind for task in tasks} == set(copilot_eval.KINDS)


def test_a_task_file_is_refused_with_what_is_wrong() -> None:
    bad_kind = RUN_FILE_TASK.replace('"run_file_edit"', '"essay"', 1)
    with pytest.raises(SystemExit, match="essay"):
        copilot_eval.tasks_from_text(bad_kind, "02-writing-a-run-file.toml")
    wrong_number = RUN_FILE_TASK.replace('"T0201"', '"T0301"')
    with pytest.raises(SystemExit, match="T0301"):
        copilot_eval.tasks_from_text(wrong_number, "02-writing-a-run-file.toml")
    twice = RUN_FILE_TASK.replace('"T0202"', '"T0201"')
    with pytest.raises(SystemExit, match="T0201"):
        copilot_eval.tasks_from_text(twice, "02-writing-a-run-file.toml")
    no_split = RUN_FILE_TASK.replace('split = "dev"', 'split = "later"', 1)
    with pytest.raises(SystemExit, match="later"):
        copilot_eval.tasks_from_text(no_split, "02-writing-a-run-file.toml")
    unknown_key = RUN_FILE_TASK.replace('kind = "run_file_edit"', 'kind = "run_file_edit"\n'
                                        'colour = "red"', 1)
    with pytest.raises(SystemExit, match="colour"):
        copilot_eval.tasks_from_text(unknown_key, "02-writing-a-run-file.toml")


# --- Scoring a Run file edit ---------------------------------------------------------------


def test_a_run_file_edit_passes_the_run_file_check_and_its_expected_values() -> None:
    task = task_of(RUN_FILE_TASK, "02-writing-a-run-file.toml", "T0201")
    assert copilot_eval.score_reply(task, task.good_answer, "C").passed


def test_a_run_file_edit_the_check_refuses_fails_with_the_check_s_message() -> None:
    task = task_of(RUN_FILE_TASK, "02-writing-a-run-file.toml", "T0201")
    no_notes = json_block('{"objective": {"question": "", "targets": [{"target": '
                          '"delivery_days", "predictors": ["distance_km", "site"]}], '
                          '"hypotheses": [], "notes": ""}}')
    score = copilot_eval.score_reply(task, no_notes, "C")
    assert not score.passed
    assert 'missing "notes"' in score.note


def test_a_run_file_edit_that_changes_the_workflow_fails() -> None:
    task = task_of(RUN_FILE_TASK, "02-writing-a-run-file.toml", "T0201")
    reply = task.good_answer.replace('{"objective"', '{"workflow": "periods", "objective"')
    score = copilot_eval.score_reply(task, reply, "C")
    assert not score.passed
    assert "workflow" in score.note


def test_a_valid_run_file_edit_that_misses_the_request_fails() -> None:
    task = task_of(RUN_FILE_TASK, "02-writing-a-run-file.toml", "T0202")
    unchanged = task.good_answer.replace('"block": "week"', '"block": "day"')
    score = copilot_eval.score_reply(task, unchanged, "C")
    assert not score.passed
    assert "split.block" in score.note


def test_a_run_file_edit_with_no_json_fails() -> None:
    task = task_of(RUN_FILE_TASK, "02-writing-a-run-file.toml", "T0201")
    assert not copilot_eval.score_reply(task, "Set the Target in the Dashboard.", "C").passed
    assert not copilot_eval.score_reply(task, json_block("{not json"), "C").passed


def test_a_repair_task_shows_the_broken_run_file_and_checks_the_whole_edit() -> None:
    path = ROOT / "tools" / "copilot_tasks" / "07-fixing-a-refusal.toml"
    task = task_of(path.read_text(encoding="utf-8"), path.name, "T0705")
    request = copilot_eval.request_text(task, "C")
    assert '"naive-bayes"' in copilot_eval.code_blocks(request, ("json",))[0]
    with pytest.raises(Refused) as stopped:
        check_run_file(copilot_eval.starting_file(task), "run.json")
    assert f"Refused: {stopped.value}" in task.prompt

    changes = {
        task.good_answer.replace("naive_bayes", "naive-bayes"): "needs to be a model",
        task.good_answer.replace("naive_bayes", "lda"): "suite.add is",
        task.good_answer.replace('"suite":', '"workflow": "describe", "suite":'):
            "changes workflow",
        task.good_answer.replace('"suite":', '"proposals": [{"id": "change", "step": "models", '
                                 '"columns": [], "evidence": "", "change": {}, '
                                 '"artifact_ids": [], "refuse": [], "warn": []}], "suite":'):
            "changes proposals",
    }
    for reply, expected in changes.items():
        score = copilot_eval.score_reply(task, reply, "C")
        assert not score.passed
        assert expected in score.note


# --- Scoring a Cleaning script --------------------------------------------------------------


def test_a_cleaning_script_runs_on_the_raw_data_and_gives_the_good_answer_s_record() -> None:
    task = task_of(CLEANING_TASK, "03-a-cleaning-script.toml", "T0301")
    score = copilot_eval.score_reply(task, task.good_answer, "C")
    assert score.passed, score.note


def test_a_cleaning_script_whose_record_differs_fails() -> None:
    task = task_of(CLEANING_TASK, "03-a-cleaning-script.toml", "T0301")
    keeps_all = python_block("import pandas as pd\n\n\ndef clean(chunk: pd.DataFrame) -> "
                             "pd.DataFrame:\n    return chunk\n")
    score = copilot_eval.score_reply(task, keeps_all, "C")
    assert not score.passed
    assert "rows_out" in score.note


def test_a_cleaning_script_whose_rows_differ_fails() -> None:
    task = task_of(CLEANING_TASK, "03-a-cleaning-script.toml", "T0301")
    # Drops two rows, as the good answer does, but the wrong two.
    wrong_rows = python_block("import pandas as pd\n\n\ndef clean(chunk: pd.DataFrame) -> "
                              "pd.DataFrame:\n    return chunk[chunk['site'] == 'TEST']\n")
    score = copilot_eval.score_reply(task, wrong_rows, "C")
    assert not score.passed
    assert "rows" in score.note


def test_a_cleaning_script_that_fails_is_scored_with_the_toolbox_s_refusal() -> None:
    task = task_of(CLEANING_TASK, "03-a-cleaning-script.toml", "T0301")
    fails = python_block("import pandas as pd\n\n\ndef clean(chunk: pd.DataFrame) -> "
                         "pd.DataFrame:\n    return chunk['no_such_column']\n")
    score = copilot_eval.score_reply(task, fails, "C")
    assert not score.passed
    assert "no_such_column" in score.note


def test_a_cleaning_script_that_reaches_outside_is_never_run() -> None:
    task = task_of(CLEANING_TASK, "03-a-cleaning-script.toml", "T0301")
    for line in ("import os", "import socket", "x = open('f.txt', 'w')",
                 "from pandas import read_csv", "from numpy import loadtxt",
                 "import numpy as np\nx = np.load('x.npy')",
                 "chunk = None.to_csv('x.csv')", "y = ().__class__"):
        reply = python_block(f"import pandas as pd\n{line}\n\n\ndef clean(chunk: pd.DataFrame)"
                             " -> pd.DataFrame:\n    return chunk\n")
        score = copilot_eval.score_reply(task, reply, "C")
        assert not score.passed, line
        assert "not run" in score.note, line


# --- Scoring notebook code ------------------------------------------------------------------


def test_notebook_code_that_calls_public_names_passes() -> None:
    task = task_of(NOTEBOOK_TASK, "01-studies-and-runs.toml", "T0101")
    assert copilot_eval.score_reply(task, task.good_answer, "C").passed
    from_import = python_block('from eda_helper import open_study\n\nstudy = '
                               'open_study("studies/late")\nrun = study.new_run("explore", '
                               '"first-look")\nprint(run)\n')
    assert copilot_eval.score_reply(task, from_import, "C").passed


def test_notebook_code_that_reaches_past_the_public_names_fails() -> None:
    task = task_of(NOTEBOOK_TASK, "01-studies-and-runs.toml", "T0101")
    for code, named in (
            ('from eda_helper.study import Study\nstudy = Study("studies/late")', "Study"),
            ('import eda_helper as eh\neh.study.open_study("studies/late")', "study"),
            ('import eda_helper as eh\nstudy = eh.open_study("studies/late")\n'
             'study.start_run("explore", "first-look")', "start_run"),
            ('import pandas as pd\nimport eda_helper as eh\nstudy = eh.open_study('
             '"studies/late")\nrun = study.new_run("explore", "first-look")', "pandas"),
            # A haiku proxy's reply in the first trial round, which once crashed the scorer.
            ('from eda_helper import open_study, start_run\nstudy = open_study("studies/late")'
             '\nrun = start_run(study, workflow="explore", name="first-look")', "start_run")):
        score = copilot_eval.score_reply(task, python_block(code), "C")
        assert not score.passed, code
        assert named in score.note, code


def test_notebook_code_that_calls_a_public_name_wrongly_fails() -> None:
    task = task_of(NOTEBOOK_TASK, "01-studies-and-runs.toml", "T0101")
    code = ('import eda_helper as eh\nstudy = eh.open_study("studies/late")\n'
            'run = study.new_run("explore", "first-look")\n'
            'run.decide("type-price", "accept", "looks right")')
    score = copilot_eval.score_reply(task, python_block(code), "C")
    assert not score.passed
    assert "decide" in score.note


def test_notebook_code_that_loads_a_run_s_model_passes() -> None:
    task = copilot_eval.Task(id="T0101", file="01-studies-and-runs.md", split="dev",
                             kind="notebook_code", prompt="", good_answer="")
    code = ('import eda_helper as eh\nstudy = eh.open_study("studies/late")\n'
            'run = study.open_run("run-explore-first-look-1")\n'
            'fitted = run.model("delivery_days", "ols", predictors="full")\n')
    assert copilot_eval.notebook_code_problems(task, python_block(code)) == []
    wrong = code.replace('predictors="full"', 'kind="full"')
    problems = copilot_eval.notebook_code_problems(task, python_block(wrong))
    assert any("model" in problem for problem in problems), problems


def test_notebook_prediction_requires_the_method_s_path_and_is_not_a_module_call() -> None:
    task = copilot_eval.Task(id="T1001", file="10-a-run-s-models-afterwards.md", split="dev",
                             kind="notebook_code", prompt="", good_answer="")
    code = 'fitted = run.model("returned", "logit")\nfitted.predict()'
    no_path = copilot_eval.notebook_code_problems(task, python_block(code))
    assert any("calls predict() with arguments it doesn't take" in problem
               for problem in no_path), no_path
    module_call = python_block('import eda_helper as eh\neh.predict("orders.csv")')
    problems = copilot_eval.notebook_code_problems(task, module_call)
    assert any("eh.predict, which isn't a public name" in problem
               for problem in problems), problems


@pytest.mark.parametrize("code", [
    'fitted = run.model("returned", "logit")\nrun.predict("orders.csv")',
    'fitted = run.model("returned", "logit")\nfitted = run\nfitted.predict("orders.csv")',
])
def test_notebook_prediction_needs_a_fitted_model_as_receiver(code: str) -> None:
    task = copilot_eval.Task(id="T1001", file="10-a-run-s-models-afterwards.md", split="dev",
                             kind="notebook_code", prompt="", good_answer="")
    problems = copilot_eval.notebook_code_problems(task, python_block(code))
    assert any("result of run.model" in problem for problem in problems), problems


def test_notebook_prediction_can_use_the_model_call_directly() -> None:
    task = copilot_eval.Task(id="T1001", file="10-a-run-s-models-afterwards.md", split="dev",
                             kind="notebook_code", prompt="", good_answer="")
    code = 'print(run.model("returned", "logit").predict("orders.csv"))'
    assert copilot_eval.notebook_code_problems(task, python_block(code)) == []


def test_notebook_code_that_misses_the_request_fails() -> None:
    task = task_of(NOTEBOOK_TASK, "01-studies-and-runs.toml", "T0101")
    only_opens = python_block('import eda_helper as eh\nstudy = eh.open_study("studies/late")')
    score = copilot_eval.score_reply(task, only_opens, "C")
    assert not score.passed
    assert "new_run" in score.note
    assert not copilot_eval.score_reply(task, python_block("x = ("), "C").passed
    assert not copilot_eval.score_reply(task, "Call open_study.", "C").passed


# Public names the Copilot files don't teach yet: none, since file 01 teaches `run.model`.
NOT_TAUGHT_YET: tuple[str, ...] = ()


def test_the_public_calls_are_the_toolbox_s_public_names() -> None:
    methods = [name for name in [*vars(Study), *vars(Run)] if not name.startswith("_")]
    taught = [name for name in [*eda_helper.__all__, *methods] if name not in NOT_TAUGHT_YET]
    assert sorted(copilot_eval.PUBLIC_CALLS) == sorted(taught)


# --- Scoring a Report explanation -----------------------------------------------------------


def test_a_report_explanation_quoting_the_report_passes() -> None:
    task = task_of(REPORT_TASK, "05-reading-a-report.toml", "T0501")
    score = copilot_eval.score_reply(task, task.good_answer, "C")
    assert score.passed, score.note


def test_a_report_explanation_with_a_number_of_its_own_fails() -> None:
    task = task_of(REPORT_TASK, "05-reading-a-report.toml", "T0501")
    reply = task.good_answer.replace("The gap is 1.1 days", "The gap is 1.1 days, or 35%")
    score = copilot_eval.score_reply(task, reply, "C")
    assert not score.passed
    assert "35" in score.note


def test_a_version_ending_a_name_is_not_a_number_of_the_reply_s_own() -> None:
    task = task_of(REPORT_TASK, "05-reading-a-report.toml", "T0501")
    reply = task.good_answer + "\n\nSave the change as causal-graph-3, after causal-graph-2."
    score = copilot_eval.score_reply(task, reply, "C")
    assert score.passed, score.note
    assert copilot_eval.numbers_in("-0.01 to 0.03, 10-20") == ["-0.01", "0.03", "10", "20"]


@pytest.mark.parametrize(("report", "reply", "missing"), [
    ("The change is \u22120.35.", "The change is -0.35.", []),
    ("The change is \u22120.35.", "The change is 0.35.", ["0.35"]),
    ("The change is \u22120.35.", "It is 0.35 lower.", []),
    ("The change is \u22120.35.", "No speed-up of 0.35 is shown.", []),
    ("The change is \u22120.35.", "It falls by 0.35. The change is 0.35.", ["0.35"]),
    ("The gain is 0.01.", "The gain is \u22120.01.", ["-0.01"]),
    ("The gain is 0.01.", "The gain is 0.01 lower.", []),
    ("From 10-20 rows (95%-5 rows).", "From 10 to 20 rows.", []),
    ("It begins on 2024-05-06.", "The first step 2024-05-06 is uncertain.", []),
    ("815 above the highest there (85).", "815 above 85, step (3).", [])],
    ids=["either minus", "a sign lost", "said in words", "said as a speed-up",
         "said in another sentence", "a sign added", "no minus to say", "a range",
         "a date after step", "a number the Report brackets"])
def test_a_number_s_sign_is_read_as_the_report_gives_it(report: str, reply: str,
                                                         missing: list[str]) -> None:
    assert copilot_eval.numbers_not_in(report, reply) == missing


def test_a_report_explanation_that_turns_a_number_s_sign_round_fails() -> None:
    task = task_of(REPORT_TASK, "05-reading-a-report.toml", "T0501")
    reply = task.good_answer.replace("The gap is 1.1 days", "The gap is \u22121.1 days")
    assert reply != task.good_answer
    score = copilot_eval.score_reply(task, reply, "C")
    assert not score.passed
    assert "-1.1" in score.note


def test_a_report_explanation_with_banned_wording_fails() -> None:
    task = task_of(REPORT_TASK, "05-reading-a-report.toml", "T0501")
    for wording in ("a significant gap", "the average delivery", "harbour causes delays"):
        reply = task.good_answer + f"\n\nIn short, {wording}."
        score = copilot_eval.score_reply(task, reply, "C")
        assert not score.passed, wording
        assert "banned" in score.note, wording


@pytest.mark.parametrize("sentence", [
    "The Report gives the median, not the average.",
    "It reads the median rather than the average.",
    "Read the median instead of the average.",
    "The Report does not show the peak as proven.",
    "The Report doesn't describe the gap as significant.",
    "The Report isn't treating the gap as proof.",
    'You asked whether the gap is "significant"; the Report gives its interval.',
    # A proxy's reply in 16's round: the corrected phrase in quotation marks.
    'The Report gives "not detected", not "no difference".',
])
def test_banned_wording_that_corrects_the_person_passes(sentence: str) -> None:
    task = task_of(REPORT_TASK, "05-reading-a-report.toml", "T0501")
    score = copilot_eval.score_reply(task, f"{task.good_answer}\n\n{sentence}", "C")
    assert score.passed, score.note


@pytest.mark.parametrize("sentence", [
    "The peak is proven.",
    "The average was 4.2 days.",
    "The gap is not significant.",
    "The gap is not as significant as it looks.",
    "The Report shows the gap as significant.",
    'The gap is "significant".',
    'You can call the gap "significant", and the average is 4.2 days.',
    'There is "no difference" between the depots.',
])
def test_banned_wording_as_a_plain_claim_still_fails(sentence: str) -> None:
    task = task_of(REPORT_TASK, "05-reading-a-report.toml", "T0501")
    score = copilot_eval.score_reply(task, f"{task.good_answer}\n\n{sentence}", "C")
    assert not score.passed
    assert "banned" in score.note


@pytest.mark.parametrize("text", [
    "Save it as causal-graph-2.json beside causal-graph-1.json.",
    "Load 02-writing-a-run-file.md next.",
    "Open run_explore_2.csv, then plots.v2.html and step_3.py.",
    "1. Open dashboard.html.\n2) Choose columns.json.",
    'Keep the name and remove any "(1)".',
    "Go back to step 3, after the 2nd step.",
    "Set suite.rounds, as file 20 describes.",
    "The test changed in version 0.6.",
    "The share is blank there. It isn't 0.",
    "The share is blank rather than 0.",
    "Load files 05 and 25 for it.",
    "The interval holds 0, so the data fit a rise or a fall.",
    "The whole interval sits above 0, or wholly below zero.",
    "Its interval crosses 0.",
    "Run this:\n\n```python\nrun = study.new_run(seed=7)\nprint(run.table(12))\n```",
])
def test_names_markers_steps_code_and_an_interval_s_0_are_no_numbers_of_the_reply(
        text: str) -> None:
    assert copilot_eval.numbers_in(text) == []


@pytest.mark.parametrize(("text", "number"), [
    ("The run left out 0 Units.", "0"),
    ("The gap is above 0.4 days.", "0.4"),
    ("The file 120 rows long.", "120"),
    ("The gap is 35 days, in causal-graph-2.json.", "35"),
    ("1. The median is 7.5 days.", "7.5"),
    ("A 1.1-day gap.", "1.1"),
    ("Step 3 gives a median of 9 days.", "9"),
    ("The printed result:\n\n```\nmedian 12.5\n```", "12.5"),
])
def test_a_number_stated_as_a_result_is_still_read(text: str, number: str) -> None:
    assert copilot_eval.numbers_in(text) == [number]


def test_a_report_explanation_must_cite_an_artifact_the_report_holds() -> None:
    task = task_of(REPORT_TASK, "05-reading-a-report.toml", "T0501")
    no_id = "The median at harbour is 4.2 days against 3.1 days across all sites."
    score = copilot_eval.score_reply(task, no_id, "C")
    assert not score.passed
    assert "Artifact" in score.note
    invented = no_id + " See graph:harbour-trend."
    score = copilot_eval.score_reply(task, invented, "C")
    assert not score.passed
    assert "graph:harbour-trend" in score.note


# --- Scoring routing ------------------------------------------------------------------------


def test_routing_passes_when_the_reply_names_the_task_s_files_and_no_other() -> None:
    task = task_of(START_HERE_TASK, "00-start-here.toml", "T0001")
    assert copilot_eval.score_reply(task, "Load `03-a-cleaning-script.md`.", "C").passed
    assert not copilot_eval.score_reply(task, "Load 02-writing-a-run-file.md.", "C").passed
    both = "Load 03-a-cleaning-script.md and 02-writing-a-run-file.md."
    assert not copilot_eval.score_reply(task, both, "C").passed


def test_arm_r_scores_every_task_by_the_file_it_routes_to() -> None:
    task = task_of(RUN_FILE_TASK, "02-writing-a-run-file.toml", "T0201")
    assert copilot_eval.score_reply(task, "02-writing-a-run-file.md", "R").passed
    assert not copilot_eval.score_reply(task, task.good_answer, "R").passed


# --- A round, end to end ----------------------------------------------------------------------


def answers_text(replies: dict[str, str]) -> str:
    return "".join(f"## {task_id}\n\n{reply}\n\n" for task_id, reply in replies.items())


def test_a_round_runs_end_to_end_under_the_offline_trap(tmp_path: Path) -> None:
    assert offline_trap.is_installed()
    root = write_root(tmp_path)
    lines = copilot_eval.write_batch(root, "C", "all", None, "haiku", False, "r1")
    assert len(lines) == 1
    agent, model, prompt = lines[0].split(" | ")
    assert (agent, model) == ("copilot-proxy", "haiku")
    proxy = root / ".eval-local" / "copilot" / "runs" / "r1" / "c-1"
    assert str(proxy / "message.md") in prompt
    assert str(proxy / "answers.md") in prompt
    message = (proxy / "message.md").read_text(encoding="utf-8")
    assert COPILOT_FILES["02-writing-a-run-file.md"] in message
    assert "## T0201" in message
    assert "## T0202" in message
    task = task_of(RUN_FILE_TASK, "02-writing-a-run-file.toml", "T0201")
    (proxy / "answers.md").write_text(answers_text({"T0201": task.good_answer,
                                                    "T0202": "No idea."}), encoding="utf-8")
    assert copilot_eval.collect_round(root, "r1") == []
    report = copilot_eval.score_round(root, "r1")
    assert "T0201 pass" in report
    assert "T0202 fail" in report
    assert "1 of 2 pass" in report
    results = (root / ".eval-local" / "copilot" / "results.csv").read_text(encoding="utf-8")
    assert ",C,haiku,all,all,1,2,0," in results
    ignore = root / ".eval-local" / "copilot" / ".gitignore"
    assert ignore.read_text(encoding="utf-8") == "*\n"


def test_collect_says_which_proxy_wrote_nothing_and_which_task_has_no_reply(
        tmp_path: Path) -> None:
    root = write_root(tmp_path)
    copilot_eval.write_batch(root, "C", "all", None, "haiku", False, "r1")
    assert copilot_eval.collect_round(root, "r1") == ["c-1 wrote no answers file.",
                                                       "T0201 has no reply.",
                                                       "T0202 has no reply."]


def test_a_round_name_used_before_is_refused(tmp_path: Path) -> None:
    root = write_root(tmp_path)
    copilot_eval.write_batch(root, "C", "all", None, "haiku", False, "r1")
    with pytest.raises(SystemExit, match="r1"):
        copilot_eval.write_batch(root, "C", "all", None, "haiku", False, "r1")


def test_the_proxies_split_the_tasks_by_the_files_they_load(tmp_path: Path) -> None:
    root = write_root(tmp_path, {"02-writing-a-run-file.toml": RUN_FILE_TASK,
                                 "00-start-here.toml": START_HERE_TASK})
    lines = copilot_eval.write_batch(root, "C", "all", None, "haiku", False, "r1")
    assert len(lines) == 2
    lines = copilot_eval.write_batch(root, "R", "all", None, "haiku", False, "r2")
    assert len(lines) == 1
    message = (root / ".eval-local" / "copilot" / "runs" / "r2" / "r-1" / "message.md"
               ).read_text(encoding="utf-8")
    assert COPILOT_FILES["00-start-here.md"] in message
    assert COPILOT_FILES["24-when-two-index-lines-fit.md"] in message
    assert message.index("copilot/00-start-here.md") < message.index(
        "copilot/24-when-two-index-lines-fit.md") < message.index(
        "copilot/40-the-files-and-more-rules.md")
    assert COPILOT_FILES["02-writing-a-run-file.md"] not in message
    # Arm A0 loads nothing, and asks no routing task.
    lines = copilot_eval.write_batch(root, "A0", "all", None, "haiku", False, "r3")
    message = (root / ".eval-local" / "copilot" / "runs" / "r3" / "a0-1" / "message.md"
               ).read_text(encoding="utf-8")
    assert "Writing a Run file" not in message
    assert "T0001" not in message
    assert "T0201" in message


def test_arm_c_is_refused_while_a_task_s_copilot_file_is_not_written(tmp_path: Path) -> None:
    root = write_root(tmp_path, {"03-a-cleaning-script.toml": CLEANING_TASK})
    with pytest.raises(SystemExit, match="03-a-cleaning-script"):
        copilot_eval.write_batch(root, "C", "all", None, "haiku", False, "r1")


# --- The memo ---------------------------------------------------------------------------------


def asked_ids(root: Path, arm: str, split: str, fresh: bool) -> list[str]:
    return [one.task.id for one in copilot_eval.plan_round(root, arm, split, None, "haiku",
                                                             fresh) if one.ask]


def scored_round(root: Path, name: str, split: str) -> None:
    """Run a round of arm C on `split`, each task answered with its good answer."""
    copilot_eval.write_batch(root, "C", split, None, "haiku", False, name)
    answered(root, name)
    copilot_eval.score_round(root, name)


def test_the_memo_asks_only_what_changed(tmp_path: Path) -> None:
    root = write_root(tmp_path)
    assert asked_ids(root, "C", "all", False) == ["T0201", "T0202"]
    scored_round(root, "r1", "all")
    assert asked_ids(root, "C", "all", False) == []
    # --fresh asks a dev task again; a held-out task is asked once per text it loads.
    assert asked_ids(root, "C", "all", True) == ["T0201"]
    # Another arm, or another model, has no reply kept.
    assert asked_ids(root, "A0", "all", False) == ["T0201", "T0202"]
    # An edit to the file the tasks load asks them again.
    (root / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    assert asked_ids(root, "C", "all", False) == ["T0201", "T0202"]


def test_a_round_scores_the_tasks_it_did_not_ask_from_the_memo(tmp_path: Path) -> None:
    root = write_root(tmp_path)
    scored_round(root, "r1", "all")
    lines = copilot_eval.write_batch(root, "C", "all", None, "haiku", False, "r2")
    assert lines == []
    report = copilot_eval.score_round(root, "r2")
    assert "2 of 2 pass (2 from the memo)" in report


def answered(root: Path, name: str) -> None:
    """Answer and collect the round `name`, each reply its task's good answer."""
    tasks = copilot_eval.tasks_in(root / "tools" / "copilot_tasks")
    replies = {task.id: task.good_answer for task in tasks}
    for proxy in (root / ".eval-local" / "copilot" / "runs" / name).iterdir():
        if proxy.is_dir():
            (proxy / "answers.md").write_text(answers_text(replies), encoding="utf-8")
    copilot_eval.collect_round(root, name)


def test_a_reply_scored_after_an_edit_is_kept_for_the_text_it_was_asked_on(
        tmp_path: Path) -> None:
    root = write_root(tmp_path)
    old_text = COPILOT_FILES["02-writing-a-run-file.md"]
    copilot_eval.write_batch(root, "C", "all", None, "haiku", False, "r1")
    answered(root, "r1")
    (root / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    report = copilot_eval.score_round(root, "r1")
    assert "2 of 2 pass" in report
    # The memo serves no reply for the new text, so the plan asks both tasks again.
    assert asked_ids(root, "C", "all", False) == ["T0201", "T0202"]
    # The replies are kept for the text the message gave, and the memo serves them once the
    # file reads as it did then.
    (root / "copilot" / "02-writing-a-run-file.md").write_text(old_text, encoding="utf-8")
    assert asked_ids(root, "C", "all", False) == []
    rows = source_rows(root)
    loaded = copilot_eval.loaded_text(root, ["02-writing-a-run-file.md"])
    assert {row["loaded_hash"] for row in rows} == {copilot_eval.text_hash(loaded)}


def test_a_round_batched_before_an_edit_does_not_stand_as_a_sweep_after_it(
        tmp_path: Path) -> None:
    dev, _ = roots(tmp_path)
    for arm, name in (("C", "c1"), ("R", "r1")):
        copilot_eval.write_batch(dev, arm, "held_out", None, "haiku", False, name)
        answered(dev, name)
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    for name in ("c1", "r1"):
        copilot_eval.score_round(dev, name)
    assert copilot_eval.full_sweep(dev) == {"C": None, "R": None}


def test_an_old_round_with_no_memo_keys_scores_but_keeps_nothing(tmp_path: Path) -> None:
    root = write_root(tmp_path)
    copilot_eval.write_batch(root, "C", "all", None, "haiku", False, "r1")
    answered(root, "r1")
    record_path = root / ".eval-local" / "copilot" / "runs" / "r1" / "round.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record_path.write_text(json.dumps({name: value for name, value in record.items()
                                       if name not in ("keys", "stamp")}), encoding="utf-8")
    report = copilot_eval.score_round(root, "r1")
    assert "2 of 2 pass" in report
    assert "keeps none of its 2 new replies" in report
    assert not (root / ".eval-local" / "copilot" / "memo").exists()
    assert not (root / ".eval-local" / "copilot" / "sources.csv").exists()
    assert asked_ids(root, "C", "all", False) == ["T0201", "T0202"]
    assert copilot_eval.held_out_result(root, "C") is None


def test_the_ledger_keeps_each_proxy_s_tokens_and_seconds(tmp_path: Path) -> None:
    root = write_root(tmp_path)
    scored_round(root, "r1", "all")
    copilot_eval.record_proxy_run(root, "r1", "c-1", 41000, 38, "abc1234")
    ledger = (root / ".eval-local" / "copilot" / "ledger.csv").read_text(encoding="utf-8")
    assert "r1,c-1,C,haiku,2,41000,38,2 of 2 pass,abc1234" in ledger
    with pytest.raises(SystemExit, match="c-9"):
        copilot_eval.record_proxy_run(root, "r1", "c-9", 1, 1, "abc1234")
    plan = copilot_eval.plan_text(root, "C", "all", None, "haiku", True)
    assert "20,500 tokens" in plan


# --- When the evaluation is required before an export -----------------------------------------


def write_toolbox(root: Path, run_file_sections: str = '("workflow", "objective")',
                  run_signature: str = "def go(self) -> None:") -> None:
    """A synthetic Toolbox: its public names and its Run file's shape, as text."""
    files = {
        "__init__.py": ('from .study import new_study, open_study\n\n'
                        '__all__ = ["new_study", "open_study"]\n'),
        "study.py": ("def new_study(folder: str) -> None:\n    pass\n\n\n"
                     "def open_study(folder: str) -> None:\n    pass\n\n\n"
                     "class Study:\n    def new_run(self, workflow: str, name: str) -> None:\n"
                     "        pass\n\n    def _hidden(self) -> None:\n        pass\n"),
        "run.py": f"class Run:\n    {run_signature}\n        pass\n",
        "run_file.py": f"SECTIONS = {run_file_sections}\nOBJECTIVE_KEYS = ('question',)\n",
        "records.py": "class Proposal:\n    id: str\n\n\nclass Decision:\n    answer: str\n",
    }
    for name, text in files.items():
        (root / "eda_helper").mkdir(parents=True, exist_ok=True)
        (root / "eda_helper" / name).write_text(text, encoding="utf-8")


def roots(tmp_path: Path) -> tuple[Path, Path]:
    """A dev root and the tree of `main` as last exported, alike to begin with."""
    dev = write_root(tmp_path / "dev")
    main = tmp_path / "main"
    for name, text in COPILOT_FILES.items():
        (main / "copilot").mkdir(parents=True, exist_ok=True)
        (main / "copilot" / name).write_text(text, encoding="utf-8")
    write_toolbox(dev)
    write_toolbox(main)
    return dev, main


def test_nothing_changed_since_the_export_needs_no_evaluation(tmp_path: Path) -> None:
    dev, main = roots(tmp_path)
    assert copilot_eval.changed_since_export(dev, main) == []
    assert copilot_eval.export_problems(dev, main) == []
    # A private method changed is not a public name.
    write_toolbox(dev, run_signature="def go(self) -> None:\n        pass\n\n    "
                                     "def _step(self) -> None:")
    assert copilot_eval.changed_since_export(dev, main) == []


def test_the_export_check_fires_when_the_copilot_files_changed(tmp_path: Path) -> None:
    dev, main = roots(tmp_path)
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    assert copilot_eval.changed_since_export(dev, main) == ["copilot/"]
    problems = copilot_eval.export_problems(dev, main)
    assert len(problems) == 2
    assert "arm C" in problems[0]
    assert "arm R" in problems[1]


def test_the_export_check_fires_when_a_public_name_or_the_run_file_s_shape_changed(
        tmp_path: Path) -> None:
    dev, main = roots(tmp_path)
    write_toolbox(dev, run_signature="def go(self, fast: bool) -> None:")
    assert copilot_eval.changed_since_export(dev, main) == ["public names"]
    write_toolbox(dev, run_file_sections='("workflow", "objective", "extra")')
    assert copilot_eval.changed_since_export(dev, main) == ["Run file shape"]


def test_the_export_check_includes_the_fitted_model_s_public_names(tmp_path: Path) -> None:
    dev, main = roots(tmp_path)
    for root, signature in ((main, "self, path"), (dev, "self, data_path")):
        (root / "eda_helper" / "predictions.py").write_text(
            f"class FittedModel:\n    def predict({signature}):\n        pass\n"
            "    @property\n    def card(self):\n        pass\n", encoding="utf-8")
    assert copilot_eval.changed_since_export(dev, main) == ["public names"]
    card_on_main = (main / "eda_helper" / "predictions.py").read_text(encoding="utf-8")
    card_as_method = card_on_main.replace("    @property\n", "")
    (dev / "eda_helper" / "predictions.py").write_text(card_as_method, encoding="utf-8")
    assert copilot_eval.changed_since_export(dev, main) == ["public names"]


def test_the_export_check_needs_no_evaluation_before_dev_has_copilot_files(
        tmp_path: Path) -> None:
    dev = tmp_path / "dev"
    main = tmp_path / "main"
    write_toolbox(dev, run_signature="def go(self, fast: bool) -> None:")
    write_toolbox(main)
    assert copilot_eval.export_problems(dev, main) == []


def held_out_rounds(root: Path, names: tuple[str, str]) -> None:
    """Score a held-out round of arms C and R, each reply its task's good answer."""
    tasks = copilot_eval.tasks_in(root / "tools" / "copilot_tasks")
    for arm, name in zip(("C", "R"), names, strict=True):
        copilot_eval.write_batch(root, arm, "held_out", None, "haiku", False, name)
        replies = {task.id: task.good_answer for task in tasks}
        if arm == "R":
            replies = {task.id: "02-writing-a-run-file.md" for task in tasks}
        for proxy in (root / ".eval-local" / "copilot" / "runs" / name).iterdir():
            if proxy.is_dir():
                (proxy / "answers.md").write_text(answers_text(replies), encoding="utf-8")
        copilot_eval.collect_round(root, name)
        copilot_eval.score_round(root, name)


def test_the_export_passes_when_the_held_out_rate_does_not_fall(tmp_path: Path) -> None:
    dev, main = roots(tmp_path)
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    held_out_rounds(dev, ("c1", "r1"))
    assert copilot_eval.export_problems(dev, main) == []
    copilot_eval.record_export(dev)
    # The next export: the file changed again, and its held-out task now fails.
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Worse\n", encoding="utf-8")
    copilot_eval.write_batch(dev, "C", "held_out", None, "haiku", False, "c2")
    proxy = dev / ".eval-local" / "copilot" / "runs" / "c2" / "c-1"
    (proxy / "answers.md").write_text(answers_text({"T0202": "No idea."}), encoding="utf-8")
    copilot_eval.collect_round(dev, "c2")
    copilot_eval.score_round(dev, "c2")
    problems = copilot_eval.export_problems(dev, main)
    assert any("0 of 1" in problem and "1 of 1" in problem for problem in problems)


def test_a_round_on_older_text_does_not_count_for_the_export(tmp_path: Path) -> None:
    dev, main = roots(tmp_path)
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    held_out_rounds(dev, ("c1", "r1"))
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Again\n", encoding="utf-8")
    assert len(copilot_eval.export_problems(dev, main)) == 2


def test_the_command_line_prints_the_plan(tmp_path: Path,
                                          capsys: pytest.CaptureFixture[str]) -> None:
    root = write_root(tmp_path)
    assert copilot_eval.main(["plan", "C", "--split", "all", "--model", "haiku"], root) == 0
    printed = capsys.readouterr().out
    assert "T0201 ask" in printed
    assert "T0202 ask" in printed


def test_the_command_line_checks_and_records_an_export(tmp_path: Path,
                                                        capsys: pytest.CaptureFixture[str]
                                                        ) -> None:
    dev, main = roots(tmp_path)
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    assert copilot_eval.main(["export-check", str(main)], dev) == 1
    assert "arm C" in capsys.readouterr().out
    held_out_rounds(dev, ("c1", "r1"))
    assert copilot_eval.main(["export-check", str(main)], dev) == 0
    assert copilot_eval.main(["export-record"], dev) == 0
    exports = (dev / ".eval-local" / "copilot" / "exports.csv").read_text(encoding="utf-8")
    assert exports.count("\n") == 3


# --- Cited sources (build ticket 40) ----------------------------------------------------------

# File 02 defines its ids each way a Copilot file does: a bold Rule, a table row of Patterns
# and a worked pattern's heading.
SOURCED_FILES = {
    **COPILOT_FILES,
    "02-writing-a-run-file.md": ("# Writing a Run file\n\n- **R1** Give whole sections.\n"
                                 "- **R2** Keep every key.\n\n| Id | Words |\n|---|---|\n"
                                 "| P1 | \"whole\" |\n\n### W1: a whole section\n"),
}
GOOD_RUN_FILE_EDIT = task_of(RUN_FILE_TASK, "02-writing-a-run-file.toml", "T0201").good_answer


def answered_round(root: Path, arm: str, split: str, name: str,
                   replies: dict[str, str]) -> str:
    """Run a round of `arm` on `split`, each asked task given its reply in `replies`, and
    return the score step's report."""
    copilot_eval.write_batch(root, arm, split, None, "haiku", False, name)
    for proxy in (root / ".eval-local" / "copilot" / "runs" / name).iterdir():
        if proxy.is_dir():
            (proxy / "answers.md").write_text(answers_text(replies), encoding="utf-8")
    copilot_eval.collect_round(root, name)
    return copilot_eval.score_round(root, name)


def source_rows(root: Path) -> list[dict[str, str]]:
    return copilot_eval.rows_of(root / ".eval-local" / "copilot" / "sources.csv")


def is_pass(value: str) -> bool:
    return value.strip().lower() in ("true", "1", "yes", "pass")


def sources_of(root: Path, arguments: list[str], capsys: pytest.CaptureFixture[str]) -> str:
    assert copilot_eval.main(["sources", *arguments], root) == 0
    return capsys.readouterr().out


def two_sourced_rounds(root: Path) -> tuple[str, str]:
    """Round r1, then an edit to file 02 and round r2, both of arm C, with replies citing:
    r1: T0201 passes on `R1`; T0202 fails on `02:R2, P1, W1`.
    r2: T0201 fails on `02:R2` and `02:R9`, which no file defines; T0202 fails citing none."""
    first = answered_round(root, "C", "all", "r1", {
        "T0201": GOOD_RUN_FILE_EDIT, "T0202": "No idea.\n\nUsed: 02:R2, P1, W1"})
    edited = SOURCED_FILES["02-writing-a-run-file.md"] + "- **R3** Name the Target.\n"
    (root / "copilot" / "02-writing-a-run-file.md").write_text(edited, encoding="utf-8")
    second = answered_round(root, "C", "all", "r2", {
        "T0201": "No idea.\n\nUsed: 02:R2, 02:R9", "T0202": "No idea.\n\nUsed: none"})
    return first, second


def test_a_scored_round_keeps_each_new_reply_s_cited_ids(tmp_path: Path) -> None:
    root = write_root(tmp_path, copilot_files=SOURCED_FILES)
    two_sourced_rounds(root)
    assert copilot_eval.SOURCE_FIELDS == ("round", "arm", "task", "split", "passed", "cited",
                                          "unknown", "loaded_hash")
    rows = {(row["round"], row["task"]): row for row in source_rows(root)}
    assert set(rows) == {("r1", "T0201"), ("r1", "T0202"), ("r2", "T0201"), ("r2", "T0202")}
    first = rows[("r1", "T0201")]
    # A bare id is read as the one loaded file's.
    assert (first["arm"], first["split"], first["cited"]) == ("C", "dev", "02:R1")
    assert is_pass(first["passed"])
    assert rows[("r1", "T0202")]["cited"].split() == ["02:R2", "02:P1", "02:W1"]
    assert not is_pass(rows[("r1", "T0202")]["passed"])
    assert rows[("r1", "T0202")]["unknown"] == ""
    assert rows[("r2", "T0202")]["cited"] == ""
    # The hash of the text loaded changes with an edit to a loaded file.
    assert first["loaded_hash"]
    assert first["loaded_hash"] != rows[("r2", "T0201")]["loaded_hash"]
    # A reply from the memo is not kept again.
    answered_round(root, "C", "all", "r3", {})
    assert len(source_rows(root)) == 4
    ignore = root / ".eval-local" / "copilot" / ".gitignore"
    assert ignore.read_text(encoding="utf-8") == "*\n"


def test_an_id_no_loaded_file_defines_is_flagged_by_task(tmp_path: Path) -> None:
    root = write_root(tmp_path, copilot_files=SOURCED_FILES)
    _, report = two_sourced_rounds(root)
    rows = {(row["round"], row["task"]): row for row in source_rows(root)}
    row = rows[("r2", "T0201")]
    assert row["cited"] == "02:R2"
    assert row["unknown"] == "02:R9"
    assert any("T0201" in line and "02:R9" in line for line in report.splitlines())
    # In arm R, which loads files 00 and 24, an id of file 02 is defined by no loaded file.
    root_r = write_root(tmp_path / "r", copilot_files=SOURCED_FILES)
    answered_round(root_r, "R", "held_out", "r1",
                   {"T0202": "02-writing-a-run-file.md\n\nUsed: 02:R1, 24:R1"})
    (row,) = source_rows(root_r)
    assert (row["cited"], row["unknown"]) == ("24:R1", "02:R1")


def test_a_reply_with_no_used_line_counts_as_no_source_not_a_failure(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = write_root(tmp_path, copilot_files=SOURCED_FILES)
    unsourced = copilot_eval.USED_LINE.sub("", GOOD_RUN_FILE_EDIT)
    report = answered_round(root, "C", "dev", "r1", {"T0201": unsourced})
    assert "T0201 pass" in report
    assert "no source" in report
    (row,) = source_rows(root)
    assert is_pass(row["passed"])
    assert (row["cited"], row["unknown"]) == ("", "")
    printed = sources_of(root, [], capsys)
    assert any("no source" in line and "1" in line for line in printed.splitlines())


def test_sources_ranks_ids_by_the_share_of_failing_replies_citing_them(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = write_root(tmp_path, copilot_files=SOURCED_FILES)
    _, report = two_sourced_rounds(root)
    # The score step ends with the ids its failing replies cite most.
    assert "02:R2" in report.split(" pass (")[-1]
    lines = sources_of(root, [], capsys).splitlines()

    def line_of(source_id: str) -> str:
        found = [line for line in lines if re.search(rf"{source_id}(?!\d)", line)]
        assert found, source_id
        return found[0]

    # Of 3 failing replies, 2 cite 02:R2 and 1 cites 02:P1; 02:R1 is cited by 1 passing reply.
    assert re.search(r"\b2\b", line_of("02:R2"))
    assert re.search(r"\b1\b", line_of("02:R1"))
    assert lines.index(line_of("02:R2")) < lines.index(line_of("02:P1"))
    assert lines.index(line_of("02:P1")) < lines.index(line_of("02:R1"))
    # The failing replies that cited nothing, and the unknown ids, by task.
    assert any("T0202" in line and "r2" in line for line in lines)
    assert any("T0201" in line and "02:R9" in line for line in lines)
    # Limited to a round.
    first = sources_of(root, ["--round", "r1"], capsys)
    assert "02:R1" in first
    assert "02:R9" not in first
    # Limited to the latest round of each arm: r2 for arm C.
    latest = sources_of(root, ["--latest"], capsys)
    assert "02:R2" in latest
    assert "02:P1" not in latest


# --- Why the plan asks each task (build ticket 40) -------------------------------------------


def reasons(root: Path, arm: str, split: str = "all", fresh: bool = False) -> dict[str, str]:
    """Each asked task's reason, by its id."""
    return {one.task.id: one.reason for one in
            copilot_eval.plan_round(root, arm, split, None, "haiku", fresh) if one.ask}


def test_the_plan_says_which_input_changed_for_each_ask(tmp_path: Path) -> None:
    root = write_root(tmp_path)
    assert all("ever" in reason for reason in reasons(root, "C").values())
    scored_round(root, "r1", "all")
    # The task's request changed.
    task_file = root / "tools" / "copilot_tasks" / "02-writing-a-run-file.toml"
    task_file.write_text(RUN_FILE_TASK.replace("Make delivery_days the Target",
                                               "Make delivery_days the one Target"),
                         encoding="utf-8")
    asked = reasons(root, "C")
    assert list(asked) == ["T0201"]
    assert "request" in asked["T0201"]
    assert "02-writing-a-run-file.md" not in asked["T0201"]
    scored_round(root, "r2", "all")
    # A loaded Copilot file changed, named.
    (root / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    asked = reasons(root, "C")
    assert set(asked) == {"T0201", "T0202"}
    assert "02-writing-a-run-file.md" in asked["T0202"]
    assert "request" not in asked["T0202"]
    scored_round(root, "r3", "all")
    assert reasons(root, "C", fresh=True) == {"T0201": "--fresh"}
    # In arm R, only the loaded file that changed is named.
    root_r = write_root(tmp_path / "r", {"00-start-here.toml": START_HERE_TASK})
    answered_round(root_r, "R", "held_out", "r1", {"T0001": "03-a-cleaning-script.md"})
    (root_r / "copilot" / "24-when-two-index-lines-fit.md").write_text("# Changed\n",
                                                                       encoding="utf-8")
    asked = reasons(root_r, "R", "held_out")
    assert "24-when-two-index-lines-fit.md" in asked["T0001"]
    assert "00-start-here.md" not in asked["T0001"]


def test_the_printed_plan_gives_each_ask_s_reason(tmp_path: Path,
                                                   capsys: pytest.CaptureFixture[str]) -> None:
    root = write_root(tmp_path)
    scored_round(root, "r1", "all")
    (root / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    assert copilot_eval.main(["plan", "C", "--split", "all"], root) == 0
    printed = capsys.readouterr().out
    assert any(line.startswith("T0202 ask") and "02-writing-a-run-file.md" in line
               for line in printed.splitlines())
    assert "no reply kept for this text" not in printed


# --- Testing sessions (build ticket 40) -------------------------------------------------------


def session(root: Path, step: str, capsys: pytest.CaptureFixture[str]) -> str:
    assert copilot_eval.main(["session", step], root) == 0
    return capsys.readouterr().out


def test_a_session_start_with_no_sweep_on_these_inputs_plans_the_sweep(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dev, _ = roots(tmp_path)
    printed = session(dev, "start", capsys)
    assert "T0202" in printed
    assert "stands" not in printed


def test_a_session_start_reuses_the_last_full_sweep_on_the_same_inputs(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dev, _ = roots(tmp_path)
    held_out_rounds(dev, ("c1", "r1"))
    printed = session(dev, "start", capsys)
    assert "stands" in printed
    assert "c1" in printed
    assert "r1" in printed
    assert "T0202" not in printed
    assert not (dev / ".eval-local" / "copilot" / "runs" / "c2").exists()


def test_session_status_names_the_files_changed_since_its_start_and_the_tasks_to_ask(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dev, _ = roots(tmp_path)
    assert "no session" in session(dev, "status", capsys).lower()
    held_out_rounds(dev, ("c1", "r1"))
    session(dev, "start", capsys)
    unchanged = session(dev, "status", capsys)
    assert "no session" not in unchanged.lower()
    assert "02-writing-a-run-file.md" not in unchanged
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    printed = session(dev, "status", capsys)
    assert "02-writing-a-run-file.md" in printed
    assert "00-start-here.md" not in printed
    assert "24-when-two-index-lines-fit.md" not in printed
    assert "T0201" in printed


def test_a_session_s_end_sweep_becomes_the_next_session_s_start(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dev, _ = roots(tmp_path)
    held_out_rounds(dev, ("c1", "r1"))
    session(dev, "start", capsys)
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    assert "T0202" in session(dev, "end", capsys)
    held_out_rounds(dev, ("c2", "r2"))
    printed = session(dev, "start", capsys)
    assert "stands" in printed
    assert "c2" in printed
    assert "T0202" not in printed
    assert "02-writing-a-run-file.md" not in session(dev, "status", capsys)


def test_the_export_gate_passes_straight_after_a_session_s_end_with_no_new_asks(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dev, main = roots(tmp_path)
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Changed\n", encoding="utf-8")
    held_out_rounds(dev, ("c1", "r1"))
    session(dev, "start", capsys)
    (dev / "copilot" / "02-writing-a-run-file.md").write_text("# Again\n", encoding="utf-8")
    session(dev, "end", capsys)
    held_out_rounds(dev, ("c2", "r2"))
    assert copilot_eval.export_problems(dev, main) == []
    for arm in copilot_eval.REQUIRED_ARMS:
        assert reasons(dev, arm, "held_out") == {}
    assert "stands" in session(dev, "end", capsys)


# --- The guide to the evaluation ------------------------------------------------------------


def test_the_guide_gives_the_task_counts_the_repo_holds() -> None:
    # docs/copilot-eval.md gives the number of tasks in all and in each task file.
    text = (ROOT / "docs" / "copilot-eval.md").read_text(encoding="utf-8")
    folder = ROOT / "tools" / "copilot_tasks"
    assert f"{len(copilot_eval.tasks_in(folder))} tasks" in " ".join(text.split())
    for task_file in sorted(folder.glob("*.toml")):
        count = len(copilot_eval.tasks_from_text(task_file.read_text(encoding="utf-8"),
                                                 task_file.name))
        lines = [line for line in text.splitlines() if task_file.stem in line]
        assert any(re.search(rf"(?<![\w.]){count}(?![\w.])", line) for line in lines), (
            task_file.name, count)
