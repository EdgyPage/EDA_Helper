"""What 0.3 adds to the Copilot files for choosing models and for writing a Run file,
`copilot/08-choosing-models.md` and `copilot/02-writing-a-run-file.md` (0.3 build ticket 42,
G2, G16).

The checks every Copilot file keeps (its header's version, at most 9,000 characters, the
instruction rules' shape, ids given once, no banned wording, notebook cells calling only
public names, dev and held-out tasks, file 02's JSON blocks taking the Run file check) run
over the whole folder in `test_copilot_files.py`, and every task's good answer passes in
`test_copilot_eval.py`. This file pins what 0.3 adds to the two files:

- 08 teaches the search and its keys (`suite.search`, `suite.pin` by its stages,
  `suite.budget` in minutes only, with no "overnight" word, `suite.interactions`,
  `suite.fit_weights`, `suite.coverage`), the techniques that run only when `suite.add` names
  them, and reading the leaderboard and the search's path by the Artifacts the Report cites;
  its JSON blocks are sections the Run file check takes.
- 02 teaches `objective.costs`, `effects.what_if` and the feature requests in
  `columns.features`, each in a JSON block.
- Neither names a planning record, and each task set gains 2 to 4 tasks that ask for what the
  file now teaches, in dev and in held-out.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import copilot_eval
from eda_helper.run_file import (ALLOWED_VALUES, NAMED_TECHNIQUES, SECTION_KEYS, SECTIONS,
                                 problems_in_run_file, starting_run_file)
from eda_helper.run_plan import LEADERBOARD_PREFIX
from eda_helper.steps_explore import SEARCH_PATH, SEARCH_STAGES

ROOT = Path(__file__).resolve().parents[2]
CHOOSING_MODELS = ROOT / "copilot" / "08-choosing-models.md"
# The file 08 split its search into (0.4 build ticket 39).
GUIDED_SEARCH = ROOT / "copilot" / "20-the-guided-search.md"
WRITING_A_RUN_FILE = ROOT / "copilot" / "02-writing-a-run-file.md"
BLOCK = re.compile(r"```(\w*)\n(.*?)```", re.DOTALL)
DOTTED_NAME = re.compile(r"`([a-z_]+)\.([a-z_]+)")
# What a shipped file never names: a planning record, its tickets, gaps or questions.
PLANNING_RECORD = re.compile(r"\.scratch|\bticket\b|\bG\d+\b|\bD\d\d\b|\bQ\d+\b|"
                             r"\bv0\d?b-\d+|build map", re.IGNORECASE)
# The suite keys the search brings.
SEARCH_KEYS = ("search", "pin", "budget", "interactions", "fit_weights", "coverage")
# Those file 20, the Guided search, owns, and those 08 keeps: its tasks edit each owner's keys.
GUIDED_SEARCH_KEYS = ("search", "pin", "budget")
CHOOSING_MODELS_KEYS = tuple(key for key in SEARCH_KEYS if key not in GUIDED_SEARCH_KEYS)
# The requests `suite.add` takes with a value after the colon.
NAMED_REQUESTS = ("without_years:", "learning_curve:")
# The feature requests G2 names, and the folder the holiday table sits in.
FEATURE_REQUESTS = ("date_pairs", "holidays", "lags")
# The task counts 0.2 left, before 0.3 adds 2 to 4 to each file, and those 0.3 left: a later
# version's tasks are numbered after them.
TASKS_BEFORE = {"08-choosing-models": 6, "02-writing-a-run-file": 8}
TASKS_AFTER = {"08-choosing-models": 9, "02-writing-a-run-file": 11}
# The tasks 0.3 added to 08 that moved to file 20 when 20 took the search alone, by new id.
MOVED_TO_GUIDED_SEARCH = {"08-choosing-models": ("T2004", "T2005")}


def text_of(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def json_blocks(path: Path) -> list[dict[str, object]]:
    return [json.loads(code) for found, code in BLOCK.findall(text_of(path))
            if found == "json"]


def tasks_of(stem: str) -> list[copilot_eval.Task]:
    task_file = ROOT / copilot_eval.TASKS / f"{stem}.toml"
    return copilot_eval.tasks_from_text(task_file.read_text(encoding="utf-8"), task_file.name)


def edits_expecting(stem: str, paths: tuple[str, ...]) -> list[copilot_eval.Task]:
    """The Run file edit tasks whose expected values sit under one of `paths`."""
    return [task for task in tasks_of(stem) if task.kind == "run_file_edit"
            and any(expected == path or expected.startswith(f"{path}.")
                    for expected in task.expect for path in paths)]


# File 08, choosing models.

@pytest.mark.parametrize("key", SEARCH_KEYS)
def test_choosing_models_names_each_key_of_the_search(key: str) -> None:
    assert f"`suite.{key}`" in text_of(CHOOSING_MODELS), key


def test_choosing_models_names_each_stage_a_pin_fixes() -> None:
    text = text_of(CHOOSING_MODELS) + text_of(GUIDED_SEARCH)
    for stage in ALLOWED_VALUES["pin"]:
        assert f'"{stage}"' in text or f"`{stage}`" in text, stage


def test_choosing_models_writes_a_budget_in_minutes_and_never_overnight() -> None:
    text = text_of(CHOOSING_MODELS) + text_of(GUIDED_SEARCH)
    assert re.search(r'"\d+ minutes"', text)
    assert "overnight" not in text.lower()
    assert not re.search(r'"\d+(?:\.\d+)? hours?"', text)


def test_choosing_models_names_each_technique_that_runs_only_when_named() -> None:
    text = text_of(CHOOSING_MODELS)
    for technique in NAMED_TECHNIQUES:
        assert f'"{technique}"' in text or f"`{technique}`" in text, technique
    for request in NAMED_REQUESTS:
        assert request in text, request


def test_choosing_models_teaches_reading_the_leaderboard_and_the_search_s_path() -> None:
    text = text_of(CHOOSING_MODELS)
    for artifact in (LEADERBOARD_PREFIX, SEARCH_STAGES, SEARCH_PATH):
        assert f"`{artifact}" in text, artifact
    assert "The search's path" in text


def test_choosing_models_names_only_the_run_file_s_keys() -> None:
    named = DOTTED_NAME.findall(text_of(CHOOSING_MODELS))
    assert named
    for section, key in named:
        if section in SECTIONS:
            assert key in SECTION_KEYS.get(section, ()), f"{section}.{key}"


def test_choosing_models_shows_the_search_s_keys_in_json_blocks_the_check_takes() -> None:
    blocks = json_blocks(CHOOSING_MODELS) + json_blocks(GUIDED_SEARCH)
    shown = {key for sections in blocks for key in sections.get("suite", {})}
    assert {"search", "pin", "budget"} <= shown
    for sections in blocks:
        assert set(sections) <= set(SECTIONS)
        workflow = sections.get("workflow", "explore")
        assert problems_in_run_file({**starting_run_file(workflow), **sections}) == []


# File 02, writing a Run file.

def test_writing_a_run_file_names_costs_what_if_and_the_feature_requests() -> None:
    text = text_of(WRITING_A_RUN_FILE)
    for name in ("objective.costs", "effects.what_if", "columns.features"):
        assert f"`{name}`" in text, name
    for request in FEATURE_REQUESTS:
        assert f'"{request}"' in text or f"`{request}`" in text, request
    assert "holidays/" in text


def test_writing_a_run_file_shows_costs_what_if_and_features_in_json_blocks() -> None:
    blocks = json_blocks(WRITING_A_RUN_FILE)
    assert any(sections.get("objective", {}).get("costs") for sections in blocks)
    assert any(sections.get("effects", {}).get("what_if") for sections in blocks)
    assert any(sections.get("columns", {}).get("features") for sections in blocks)


# Both files.

@pytest.mark.parametrize("path", (CHOOSING_MODELS, WRITING_A_RUN_FILE), ids=lambda p: p.stem)
def test_the_file_names_no_planning_record(path: Path) -> None:
    assert PLANNING_RECORD.findall(text_of(path)) == []


@pytest.mark.parametrize("stem", TASKS_BEFORE)
def test_each_task_set_gains_two_to_four_tasks(stem: str) -> None:
    added = [task for task in tasks_of(stem)
             if TASKS_BEFORE[stem] < int(task.id[-2:]) <= TASKS_AFTER[stem]]
    moved = MOVED_TO_GUIDED_SEARCH.get(stem, ())
    added += [task for task in tasks_of(GUIDED_SEARCH.stem) if task.id in moved]
    assert 2 <= len(added) <= 4


@pytest.mark.parametrize(("stem", "keys"), (("08-choosing-models", CHOOSING_MODELS_KEYS),
                                           (GUIDED_SEARCH.stem, GUIDED_SEARCH_KEYS)))
def test_each_owner_s_tasks_edit_its_search_keys_in_dev_and_held_out(
        stem: str, keys: tuple[str, ...]) -> None:
    paths = tuple(f"suite.{key}" for key in keys)
    assert {task.split for task in edits_expecting(stem, paths)} == {"dev", "held_out"}


def test_choosing_models_tasks_explain_the_search_s_path() -> None:
    assert any(task.kind == "report_explanation"
               and any(SEARCH_PATH in cited or SEARCH_STAGES in cited
                       for cited in task.must_cite)
               for task in tasks_of("08-choosing-models"))


@pytest.mark.parametrize("path", ("objective.costs", "effects.what_if", "columns.features"))
def test_writing_a_run_file_tasks_edit_each_new_key(path: str) -> None:
    assert edits_expecting("02-writing-a-run-file", (path,))


def test_writing_a_run_file_s_new_tasks_sit_in_dev_and_held_out() -> None:
    paths = ("objective.costs", "effects.what_if", "columns.features")
    assert {task.split for task in edits_expecting("02-writing-a-run-file", paths)} == {
        "dev", "held_out"}
