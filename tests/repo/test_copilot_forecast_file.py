"""The Copilot file for a forecast run, `copilot/13-a-forecast-run.md` (0.4 build ticket 31,
G7).

The checks every Copilot file keeps (its header's version, at most 9,000 characters, the
instruction rules' shape, ids given once, no banned wording, notebook cells calling only
public names, dev and held-out tasks) run over it in `test_copilot_files.py`, which reads the
whole folder; the simulated rounds run once, in ticket 35. This file pins what it alone
teaches: starting a forecast run, the Run file's forecast section by its own keys and the ways
a week totals a measure, Run file blocks the check takes, the methods a forecast compares, and
a task set that asks for each of those.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import copilot_eval
from eda_helper.forecasting import METHODS, WAYS
from eda_helper.run_file import SECTION_KEYS, SECTIONS, problems_in_run_file, starting_run_file

ROOT = Path(__file__).resolve().parents[2]
NAME = "13-a-forecast-run.md"
FORECAST_FILE = ROOT / "copilot" / NAME
TASK_FILE = ROOT / copilot_eval.TASKS / f"{Path(NAME).stem}.toml"
BLOCK = re.compile(r"```(\w*)\n(.*?)```", re.DOTALL)
DOTTED_NAME = re.compile(r"`([a-z_]+)\.([a-z_]+)")


def text_of() -> str:
    assert FORECAST_FILE.is_file(), f"copilot/{NAME} isn't written yet"
    return FORECAST_FILE.read_text(encoding="utf-8")


def blocks(language: str) -> list[str]:
    return [code for found, code in BLOCK.findall(text_of()) if found == language]


def tasks() -> list[copilot_eval.Task]:
    assert TASK_FILE.is_file(), f"{copilot_eval.TASKS}/{TASK_FILE.name} isn't written yet"
    return copilot_eval.tasks_from_text(TASK_FILE.read_text(encoding="utf-8"), TASK_FILE.name)


def test_the_forecast_file_is_file_13_of_the_folder() -> None:
    assert FORECAST_FILE.is_file()
    assert sorted(path.name for path in FORECAST_FILE.parent.glob("13-*.md")) == [NAME]


def test_it_starts_a_forecast_run_and_runs_it() -> None:
    code = "\n".join(blocks("python"))
    assert 'new_run("forecast"' in code
    assert ".go()" in code


def test_it_names_each_key_of_the_forecast_section() -> None:
    text = text_of()
    for key in SECTION_KEYS["forecast"]:
        if key != "notes":
            assert f"`forecast.{key}`" in text, key


def test_it_names_each_way_a_week_totals_a_measure() -> None:
    text = text_of()
    for way in WAYS:
        assert f'"{way}"' in text or f"`{way}`" in text, way


def test_it_names_only_the_run_file_s_keys() -> None:
    named = DOTTED_NAME.findall(text_of())
    assert any(section == "forecast" for section, _ in named)
    for section, key in named:
        if section in SECTIONS:
            assert key in SECTION_KEYS.get(section, ()), f"{section}.{key}"


def test_each_json_block_is_a_forecast_run_file_s_sections_the_check_takes() -> None:
    found = blocks("json")
    assert found
    assert any("forecast" in json.loads(code) for code in found)
    for code in found:
        sections = json.loads(code)
        assert set(sections) <= set(SECTIONS)
        assert sections.get("workflow", "forecast") == "forecast"
        assert problems_in_run_file({**starting_run_file("forecast"), **sections}) == []


def test_it_names_the_methods_a_forecast_compares() -> None:
    text = text_of()
    for method in METHODS:
        assert method in text, method


def test_its_tasks_edit_a_forecast_run_file_write_its_cells_and_read_its_report() -> None:
    found = tasks()
    assert {task.split for task in found} == {"dev", "held_out"}
    for split in ("dev", "held_out"):
        edits = [task for task in found if task.split == split and task.kind == "run_file_edit"]
        assert any(task.start_workflow == "forecast"
                   and any(path.startswith("forecast.") for path in task.expect)
                   for task in edits), split
    cells = [task for task in found if task.kind == "notebook_code"]
    assert any("new_run" in task.expect_calls for task in cells)
    assert any(task.kind == "report_explanation" for task in found)
