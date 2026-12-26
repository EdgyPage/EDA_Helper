"""The Workflows, `eda_helper/workflows.py`: each Workflow's start materials, end goal and
ordered steps, each step naming its function, the Run file sections it reads and whether it is
a Decision; and the overview it draws, `docs/workflows.md` (v1-23 Q44).

The tests read the definitions only: no step runs, so no data is needed.
"""

from __future__ import annotations

import dataclasses
import inspect
import re
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

from eda_helper import (
    report_describe,
    report_effects,
    report_explore,
    report_periods,
    report_prepare,
    run_file,
    steps_describe,
    steps_effects,
    steps_explore_confirmation,
    steps_explore_dataset,
    steps_explore_distributions,
    steps_explore_drift,
    steps_explore_grid,
    steps_explore_models,
    steps_explore_pruning,
    steps_explore_run_plan,
    steps_explore_segments,
    steps_periods,
    steps_prepare,
    workflows,
)

OVERVIEW = Path(__file__).resolve().parents[2] / "docs" / "workflows.md"

# Each Workflow's steps files, in the order its steps run: explore's steps each have their own.
STEPS_FILES = {"prepare": (steps_prepare,),
               "explore": (steps_explore_run_plan, steps_explore_dataset,
                           steps_explore_distributions, steps_explore_drift, steps_explore_grid,
                           steps_explore_pruning, steps_explore_models, steps_explore_segments,
                           steps_explore_confirmation),
               "effects": (steps_effects,), "periods": (steps_periods,),
               "describe": (steps_describe,)}
REPORTS = {"prepare": report_prepare.prepare_report, "explore": report_explore.explore_report,
           "effects": report_effects.effects_report, "periods": report_periods.periods_report,
           "describe": report_describe.describe_report}
# The Decision steps, ◆ in v1-23 Q44 and build ticket 09, with the Run plan (v1-31 Q130), and
# explore's models, whose Proposals Segments and the Confirmation part wait on (0.2 ticket 19,
# Q8).
DECISION_STEPS = {
    "prepare": ["type_proposals", "column_proposals", "data_quality", "transform_proposals",
                "split_proposal"],
    "explore": ["run_plan_proposal", "collinearity_and_pruning", "models"],
    "effects": ["run_plan_proposal"],
    "periods": ["run_plan_proposal", "period_column_proposal"],
    "describe": [],
}
# describe's steps, in order, as its decision names them (0.2 build ticket 11, D46 Q1 and Q2).
DESCRIBE_STEPS = ["distributions", "missingness", "associations", "collinearity",
                  "row_groups", "weekly_charts"]
UNUSUAL_ROWS_STEP = "Find unusual rows and measure drift"
# The Workflows whose Report shows Graph requests (D15, D16 Q5, gap G8); every Workflow's
# Report can compare with an earlier run (D44 Q18).
REPORTS_WITH_GRAPHS = ["explore", "effects", "periods", "describe"]
# The steps that judge an interval or a test, each reading the run's confidence level (D49
# Q10): the whole Objective, or its confidence alone.
JUDGING_STEPS = {
    "prepare": ["transform_proposals"],
    "explore": ["distributions", "predictors_against_targets", "collinearity_and_pruning",
                "models", "segments_and_leads", "confirmation"],
    "effects": ["graph_checks", "graph_search", "adjustment_sets", "node_effects",
                "robustness", "confirmation"],
    "periods": ["dated_clean_dataset", "weekly_distances", "found_periods", "held_out_tests",
                "period_column_proposal"],
    "describe": ["distributions", "associations"],
}
# The Workflows whose suite waits on a Run plan (v1-31 Q130, Q131).
ANALYSIS = ["explore", "effects", "periods"]


def functions_in_file_order(modules: tuple[ModuleType, ...]) -> list[Callable[..., object]]:
    """Every public function each of `modules` defines itself, module by module, in the order
    its file defines them: a steps file's helpers start with an underscore (build ticket 40)."""
    in_order = []
    for module in modules:
        defined_here = []
        for name, function in inspect.getmembers(module, inspect.isfunction):
            if function.__module__ == module.__name__ and not name.startswith("_"):
                defined_here.append(function)
        in_order += sorted(defined_here, key=lambda function: function.__code__.co_firstlineno)
    return in_order


def test_there_are_the_seven_workflows_each_under_its_own_name() -> None:
    assert list(workflows.WORKFLOWS) == ["prepare", "explore", "effects", "periods",
                                         "describe", "experiment", "forecast"]
    assert tuple(workflows.WORKFLOWS) == run_file.WORKFLOWS
    for name, workflow in workflows.WORKFLOWS.items():
        assert workflow.name == name


def test_every_workflow_is_built() -> None:
    assert list(workflows.BUILT_WORKFLOWS) == list(workflows.WORKFLOWS)


def test_describe_s_steps_are_named_in_order_and_none_waits_for_a_decision() -> None:
    steps = workflows.WORKFLOWS["describe"].steps
    named = [step.function.__name__ for step in steps if step.title != UNUSUAL_ROWS_STEP]
    assert named == DESCRIBE_STEPS
    assert not any(step.decision for step in steps)


@pytest.mark.parametrize(("workflow", "previous"), [
    ("explore", "distributions"), ("describe", "row_groups"),
])
def test_unusual_rows_and_drift_has_one_non_decision_step_after_its_predecessor(
        workflow: str, previous: str) -> None:
    steps = workflows.WORKFLOWS[workflow].steps
    (position,) = [index for index, step in enumerate(steps) if step.title == UNUSUAL_ROWS_STEP]
    assert position > 0
    assert steps[position - 1].function.__name__ == previous
    assert not steps[position].decision


@pytest.mark.parametrize("workflow", ["prepare", "effects", "periods"])
def test_only_explore_and_describe_have_an_unusual_rows_and_drift_step(workflow: str) -> None:
    assert all(step.title != UNUSUAL_ROWS_STEP for step in workflows.WORKFLOWS[workflow].steps)


def test_no_describe_step_reads_a_target() -> None:
    # A describe Run file needs no Target, so its steps read the Objective's confidence level
    # at most, and never split by Target.
    for step in workflows.WORKFLOWS["describe"].steps:
        objective = [read for read in step.reads if read.partition(".")[0] == "objective"]
        assert objective in ([], ["objective.confidence"]), step.title


@pytest.mark.parametrize("name", DESCRIBE_STEPS)
def test_each_describe_step_says_its_job(name: str) -> None:
    # What each finds is tests/toolbox/test_steps_describe.py's.
    assert inspect.getdoc(getattr(steps_describe, name))


def test_each_read_names_a_section_one_key_of_a_section_or_a_prefix_of_its_keys() -> None:
    for workflow in workflows.WORKFLOWS.values():
        for reads in [*(step.reads for step in workflow.steps), workflow.report_reads]:
            for read in reads:
                section, _, key = read.partition(".")
                assert section in run_file.SECTIONS, read
                named = key == "" or key.endswith(":")
                assert named or key in run_file.SECTION_KEYS[section], read
            whole = {read for read in reads if "." not in read}
            assert not any(read.partition(".")[0] in whole for read in reads if "." in read)


def test_a_step_sees_whole_sections_and_the_keys_it_names() -> None:
    content = run_file.starting_run_file("explore")
    content["suite"]["only"] = ["ols"]
    read = workflows.run_file_sections(("objective.confidence", "suite.add", "suite.only",
                                    "inputs"), content)
    assert read == {"objective": {"confidence": 0.95},
                    "suite": {"add": [], "only": ["ols"]}, "inputs": content["inputs"]}


def test_a_prefix_read_sees_the_keys_starting_with_it() -> None:
    content = run_file.starting_run_file("explore")
    content["decisions"] = {"leave_out:revenue:echo": {"answer": "accept"},
                            "prune:revenue:1": {"answer": "accept"}}
    read = workflows.run_file_sections(("decisions.leave_out:",), content)
    assert read == {"decisions": {"leave_out:revenue:echo": {"answer": "accept"}}}


def test_explore_s_model_choices_are_read_from_its_models_step_on() -> None:
    steps = {step.function.__name__: step for step in workflows.WORKFLOWS["explore"].steps}
    for name in ("distributions", "predictors_against_targets"):
        assert "suite" not in steps[name].reads
        assert "suite.add" in steps[name].reads
    assert {"suite.add", "suite.only", "suite.settings", "suite.leaderboard"} <= set(
        steps["models"].reads)
    assert "suite" not in steps["models"].reads
    thresholds = {"suite.winner_min_first_share", "suite.winner_max_lead_share",
                  "suite.winner_small_bin_share", "suite.winner_min_distinct"}
    assert all(thresholds.isdisjoint(step.reads) for step in steps.values())
    assert "suite" in workflows.WORKFLOWS["explore"].report_reads
    assert "columns.fills" in steps["models"].reads
    before = list(steps)[:list(steps).index("models")]
    for name in before:
        assert "columns.fills" not in steps[name].reads, name
        assert "suite" not in steps[name].reads, name


@pytest.mark.parametrize(("workflow", "section", "key", "value", "first_step"), [
    ("explore", "suite", "search", "off", "run_plan_proposal"),
    ("explore", "suite", "rounds", "off", "run_plan_proposal"),
    ("explore", "suite", "pin", {"logit": {"weights": "balanced"}}, "models"),
    ("explore", "suite", "budget", "90 minutes", "run_plan_proposal"),
    ("explore", "suite", "fit_weights", "stratum", "run_plan_proposal"),
    ("explore", "suite", "interactions", 25, "models"),
    ("explore", "suite", "interaction_models", 1, "run_plan_proposal"),
    ("explore", "suite", "coverage", 0.95, "models"),
    ("explore", "objective", "costs", {"late": {"yes": {"no": 40}}, "units": "$"}, "models"),
    ("effects", "effects", "what_if", [{"node": "staffing", "value": 12}], "node_effects"),
])
def test_each_new_key_restarts_at_the_first_step_that_needs_it(
        workflow: str, section: str, key: str, value: object, first_step: str) -> None:
    before = run_file.starting_run_file(workflow)
    after = {**before, section: {**before[section], key: value}}
    changed = [step.function.__name__ for step in workflows.WORKFLOWS[workflow].steps
               if workflows.run_file_sections(step.reads, before)
               != workflows.run_file_sections(step.reads, after)]
    assert changed and changed[0] == first_step, changed


@pytest.mark.parametrize("name", list(workflows.WORKFLOWS))
def test_graph_requests_and_compare_with_are_read_by_no_step_only_the_report(
        name: str) -> None:
    workflow = workflows.WORKFLOWS[name]
    for step in workflow.steps:
        assert not {"graphs", "compare_with"} & set(step.reads), step.title
    assert ("graphs" in workflow.report_reads) == (name in REPORTS_WITH_GRAPHS)
    assert "compare_with" in workflow.report_reads


def test_only_prepare_s_data_quality_step_reads_the_data_quality_rules() -> None:
    for name, workflow in workflows.WORKFLOWS.items():
        readers = [step.function.__name__ for step in workflow.steps
                   if "quality_rules" in step.reads]
        assert readers == (["data_quality"] if name == "prepare" else []), name
        assert "quality_rules" not in workflow.report_reads, name


@pytest.mark.parametrize("name", list(JUDGING_STEPS))
def test_every_step_that_judges_reads_the_confidence_level(name: str) -> None:
    for step in workflows.WORKFLOWS[name].steps:
        if step.function.__name__ in JUDGING_STEPS[name]:
            assert {"objective", "objective.confidence"} & set(step.reads), step.title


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
    assert first.function is STEPS_FILES[name][0].run_plan_proposal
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
    # A Workflow always runs its full list (v1-23 Q26). A rejected no-op Decision may
    # preserve a completed checkpoint, but it cannot skip a step that has yet to run.
    # per_target controls checkpoint partitioning, never whether the step runs. own_reads and
    # added_kinds say which Run file changes run a completed step again, never whether it runs.
    fields = [field.name for field in dataclasses.fields(workflows.Step)]
    assert fields == ["function", "title", "reads", "decision", "per_target",
                      "reuse_on_rejection", "own_reads", "added_kinds"]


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


# --- The 0.4 Workflows and keys ---------------------------------------------------------------

REPO = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("name", ["experiment", "forecast"])
def test_each_new_workflow_has_steps_a_report_and_reads_its_own_section(name: str) -> None:
    workflow = workflows.WORKFLOWS[name]
    assert workflow.steps
    assert workflow.report is not None
    reads = set(workflow.report_reads)
    for step in workflow.steps:
        reads |= {read.partition(".")[0] for read in step.reads}
    other = "forecast" if name == "experiment" else "experiment"
    assert name in reads
    assert other not in reads
    assert workflow.start_materials and workflow.end_goal.strip()


@pytest.mark.parametrize("name", ["prepare", "explore", "effects", "periods", "describe"])
def test_no_earlier_workflow_reads_the_new_workflows_sections(name: str) -> None:
    workflow = workflows.WORKFLOWS[name]
    reads = {read.partition(".")[0] for read in workflow.report_reads}
    for step in workflow.steps:
        reads |= {read.partition(".")[0] for read in step.reads}
    assert not {"experiment", "forecast"} & reads


def test_explore_s_models_step_reads_the_rounds() -> None:
    (models,) = [step for step in workflows.WORKFLOWS["explore"].steps
                 if step.function.__name__ == "models"]
    assert "suite.rounds" in models.reads


def test_explore_s_run_plan_reads_the_search_its_rounds_and_its_budget() -> None:
    first = workflows.WORKFLOWS["explore"].steps[0]
    assert first.function.__name__ == "run_plan_proposal"
    assert {"suite.search", "suite.rounds", "suite.budget"} <= set(first.reads)
    assert {"suite.add", "suite.only"} <= set(first.reads), "the models it counts"
    assert "suite" not in first.reads


def test_no_text_a_person_reads_still_counts_five_workflows() -> None:
    texts = {path: path.read_text(encoding="utf-8")
             for path in [*sorted((REPO / "eda_helper").rglob("*.py")),
                          REPO / "docs" / "main-readme.md", OVERVIEW]}
    counted = [str(path.relative_to(REPO)) for path, text in texts.items()
               if re.search(r"five Workflows|There are five:", text)]
    assert counted == []
    assert "experiment" in OVERVIEW.read_text(encoding="utf-8")
    assert "forecast" in OVERVIEW.read_text(encoding="utf-8")


PLAN_KEYS = ("only", "add", "search", "rounds", "budget", "interaction_models")


@pytest.mark.parametrize("key", PLAN_KEYS)
def test_a_run_plan_key_s_rerun_sentence_says_where_the_run_goes_on_from(key: str) -> None:
    # 0.5 build ticket 78: one function says it, for the Dashboard and the overview.
    text = workflows.rerun_text("explore", f"suite.{key}")
    assert "Run plan" in text and "models step" in text, text
    assert text in workflows.overview_text()


def test_each_name_suite_add_takes_reaches_the_step_that_runs_it() -> None:
    # A name no step lists reaches the models step alone, so one missing here never runs.
    run_by_the_models_step = {"smote", "smote_nc", "random_oversampling",
                              "without_unusual_rows"}
    listed = [kind for step in workflows.WORKFLOWS["explore"].steps
              for kind in step.added_kinds]
    named = {*run_file.NAMED_TECHNIQUES, *run_file.RUN_RULE_NAMES,
             *run_file.SUITE_ADD_ARGUMENTS}
    assert sorted(listed) == sorted(named - run_by_the_models_step)


def test_a_models_step_key_s_rerun_sentence_names_no_run_plan() -> None:
    text = workflows.rerun_text("explore", "suite.leaderboard")
    assert "models step" in text and "Run plan" not in text, text


@pytest.mark.parametrize(("file_name", "keys"), [
    ("08-choosing-models.md", PLAN_KEYS),
    ("16-a-model-warning.md", ("only", "add")),
])
def test_the_copilot_files_say_the_run_plan_is_made_again_then_the_models_step(
        file_name: str, keys: tuple[str, ...]) -> None:
    text = (REPO / "copilot" / file_name).read_text(encoding="utf-8")
    (rule,) = re.findall(r"^- \*\*A3\*\* .*?(?=^\S|\Z|^$)", text, re.MULTILINE | re.DOTALL)
    for key in keys:
        assert f"{key}`" in rule, key
    assert "Run plan" in rule and "models step" in rule, rule
    assert "its first step after" not in rule, rule
