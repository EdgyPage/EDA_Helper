"""The Copilot evaluation, `tools/copilot_eval.py` (build ticket 49; v1-28 Q115, Q116).

Each scorer is held on a passing and a failing planted answer per kind, on tasks this file
writes; every task in `tools/copilot_tasks/` is held to its own good answer; a round runs end
to end (plan, batch, collect, score) under the offline trap; the memo asks only what changed;
and the export check fires when `copilot/`, a public name or the Run file's shape changed
since the last export. Every test builds its own repo root in a temporary folder.
"""

from __future__ import annotations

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
    assert copilot_eval.numbers_in("-0.01 to 0.03, 10-20") == ["0.01", "0.03", "10", "20"]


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
    "Run this:\n\n```python\nrun = study.new_run(seed=7)\nprint(run.table(12))\n```",
])
def test_names_list_markers_steps_and_code_are_not_numbers_the_reply_gives(text: str) -> None:
    assert copilot_eval.numbers_in(text) == []


@pytest.mark.parametrize(("text", "number"), [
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
        "copilot/24-when-two-index-lines-fit.md")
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
    tasks = copilot_eval.tasks_in(root / "tools" / "copilot_tasks")
    replies = {task.id: task.good_answer for task in tasks}
    for proxy in (root / ".eval-local" / "copilot" / "runs" / name).iterdir():
        if proxy.is_dir():
            (proxy / "answers.md").write_text(answers_text(replies), encoding="utf-8")
    copilot_eval.collect_round(root, name)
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
