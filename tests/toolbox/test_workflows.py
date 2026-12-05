"""The Workflows, `eda_helper/workflows.py`: each Workflow's start materials, end goal and
ordered steps, each step naming its function, the Run file sections it reads and whether it is
a Decision; and the overview it draws, `docs/workflows.md` (v1-23 Q44).

The tests read the definitions only: no step runs, so no data is needed.
"""

from __future__ import annotations

import dataclasses
import inspect
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

from eda_helper import (
    report_effects,
    report_explore,
    report_periods,
    report_prepare,
    steps_effects,
    steps_explore,
    steps_periods,
    steps_prepare,
    workflows,
)

OVERVIEW = Path(__file__).resolve().parents[2] / "docs" / "workflows.md"

STEPS_FILES = {"prepare": steps_prepare, "explore": steps_explore,
               "effects": steps_effects, "periods": steps_periods}
REPORTS = {"prepare": report_prepare.prepare_report, "explore": report_explore.explore_report,
           "effects": report_effects.effects_report, "periods": report_periods.periods_report}
# The Decision steps, ◆ in v1-23 Q44 and build ticket 09, with the Run plan (v1-31 Q130), and
# explore's models, whose Proposals Segments and the Confirmation part wait on (0.2 ticket 19,
# Q8).
DECISION_STEPS = {
    "prepare": ["type_proposals", "column_proposals", "transform_proposals", "split_proposal"],
    "explore": ["run_plan_proposal", "collinearity_and_pruning", "models"],
    "effects": ["run_plan_proposal"],
    "periods": ["run_plan_proposal", "period_column_proposal"],
}
# The Workflows whose suite waits on a Run plan (v1-31 Q130, Q131).
ANALYSIS = ["explore", "effects", "periods"]


def functions_in_file_order(module: ModuleType) -> list[Callable[..., object]]:
    """Every public function `module` defines itself, in the order its file defines them: a
    steps file's helpers start with an underscore (build ticket 40)."""
    defined_here = []
    for name, function in inspect.getmembers(module, inspect.isfunction):
        if function.__module__ == module.__name__ and not name.startswith("_"):
            defined_here.append(function)
    return sorted(defined_here, key=lambda function: function.__code__.co_firstlineno)


def test_there_are_the_four_workflows_each_under_its_own_name() -> None:
    assert list(workflows.WORKFLOWS) == ["prepare", "explore", "effects", "periods"]
    for name, workflow in workflows.WORKFLOWS.items():
        assert workflow.name == name


def test_each_workflow_says_what_it_starts_from_and_its_end_goal() -> None:
    for workflow in workflows.WORKFLOWS.values():
        assert workflow.start_materials
        assert all(material.strip() for material in workflow.start_materials)
        assert workflow.end_goal.strip()


@pytest.mark.parametrize("name", list(STEPS_FILES))
def test_the_steps_are_every_function_of_the_steps_file_in_its_order(name: str) -> None:
    workflow = workflows.WORKFLOWS[name]
    functions = [step.function for step in workflow.steps]
    assert functions == functions_in_file_order(STEPS_FILES[name])


@pytest.mark.parametrize("name", list(REPORTS))
def test_the_report_is_the_report_function_of_its_workflow(name: str) -> None:
    assert workflows.WORKFLOWS[name].report is REPORTS[name]


@pytest.mark.parametrize("name", list(DECISION_STEPS))
def test_exactly_the_decision_steps_are_marked(name: str) -> None:
    workflow = workflows.WORKFLOWS[name]
    marked = [step.function.__name__ for step in workflow.steps if step.decision]
    assert marked == DECISION_STEPS[name]


@pytest.mark.parametrize("name", ANALYSIS)
def test_the_run_plan_comes_before_any_suite_step(name: str) -> None:
    first = workflows.WORKFLOWS[name].steps[0]
    assert first.function is STEPS_FILES[name].run_plan_proposal
    assert first.decision
    later = [step.function.__name__ for step in workflows.WORKFLOWS[name].steps[1:]]
    assert "run_plan_proposal" not in later


def test_prepare_has_no_run_plan() -> None:
    names = [step.function.__name__ for step in workflows.WORKFLOWS["prepare"].steps]
    assert "run_plan_proposal" not in names


def test_each_step_and_the_report_has_a_title_and_reads_each_section_once() -> None:
    for workflow in workflows.WORKFLOWS.values():
        for step in workflow.steps:
            assert step.title.strip()
            assert len(set(step.reads)) == len(step.reads)
        assert len(set(workflow.report_reads)) == len(workflow.report_reads)


def test_prepare_proposes_transforms_and_the_split_without_reading_the_objective() -> None:
    # Transforms are Target-blind (v1-23 Q43), and the Split never reads the Target (v1-26).
    steps = {step.function.__name__: step for step in workflows.WORKFLOWS["prepare"].steps}
    assert "objective" not in steps["transform_proposals"].reads
    assert "objective" not in steps["split_proposal"].reads


def test_no_step_can_be_switched_off() -> None:
    # A Workflow always runs its full list (v1-23 Q26): a step holds nothing that could skip it.
    fields = [field.name for field in dataclasses.fields(workflows.Step)]
    assert fields == ["function", "title", "reads", "decision"]


def test_each_decision_and_only_a_decision_is_marked_in_the_overview() -> None:
    text = workflows.overview_text()
    for workflow in workflows.WORKFLOWS.values():
        for step in workflow.steps:
            row = f"| `{step.function.__module__.split('.')[-1]}.{step.function.__name__}` |"
            lines = [line for line in text.splitlines() if row in line]
            assert len(lines) == 1, row
            assert is_decision_row(lines[0]) == step.decision, row


def is_decision_row(line: str) -> bool:
    """Whether an overview table row's last cell is the Decision mark."""
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return cells[-1] == "◆"


def test_the_committed_overview_is_what_workflows_draws() -> None:
    assert OVERVIEW.read_text(encoding="utf-8") == workflows.overview_text(), (
        "docs/workflows.md is out of date: run the line at its top to write it again.")
