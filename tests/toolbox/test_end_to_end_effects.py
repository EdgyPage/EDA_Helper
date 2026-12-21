"""End to end: effects' run on the example Study, with the staffing's prepare run it reads,
and on the small example a run stopped inside a step and a run taking a Dashboard edit
(`end_to_end` says what every end-to-end file checks).
"""

from __future__ import annotations

import contextlib
import dataclasses
import functools
from collections.abc import Callable, Iterator

import pytest

from eda_helper import run_file, workflows
from eda_helper.records import StepInputs, StepResult
from eda_helper.study import Study
from end_to_end import (assert_prior_exposure, comparable_text_of, packet_rows, Ran, ran,
                        small_example_study, walk_folder)
from explore_walks import (apply_dashboard_edit, decide_the_dates, edit_run_file,
                           estimate_staffing, go_to_the_end, new_run, opened_study, ORDERS_RUNS,
                           printed_by, Stopped, walked_study)
# The tests every end-to-end file runs on its RUNS (`end_to_end.pytest_generate_tests`), and
# the fixture giving each its run (`end_to_end.named_run`).
from end_to_end import (  # noqa: F401 (collected here)
    named_run, pytest_generate_tests,
    test_each_report_lists_every_step_s_run_time_and_memory_peak,
    test_each_report_passes_every_report_check, test_each_report_rebuilds_from_checkpoints,
    test_each_run_is_of_its_workflow, test_every_citation_and_packet_link_opens_its_file,
    test_every_step_keeps_far_under_the_memory_budget_on_the_example)

RUNS = ("staffing_prepared", "estimated")
# What effects warns of a dataset with no Unit key: a day's rows of several sites, and the
# Unit key it lacks.
STAFFING_ROWS_A_DAY = "staffing has more than one row on"
STAFFING_HAS_NO_UNIT_KEY = "staffing has no Unit key"


@pytest.fixture(scope="module")
def study(tmp_path_factory: pytest.TempPathFactory) -> Study:
    """effects' Study: the orders and the staffing prepared, the Causal graph drawn and
    effects run."""
    return opened_study(walked_study(tmp_path_factory, "example-effects",
                                     walk_folder(tmp_path_factory, "effects")))


@pytest.fixture(scope="module")
def staffing_prepared(study: Study) -> Ran:
    return ran(study._folder, "prepare", "staffing")


@pytest.fixture(scope="module")
def estimated(study: Study) -> Ran:
    return ran(study._folder, "effects", ORDERS_RUNS["example-effects"].name)


@pytest.fixture(scope="module")
def small_study(tmp_path_factory: pytest.TempPathFactory) -> Study:
    return small_example_study(tmp_path_factory)


@pytest.fixture(scope="module")
def small_estimated(small_study: Study) -> Ran:
    """effects' run in `small_study`: the run the resume and edit runs are compared with."""
    return ran(small_study._folder, "effects", ORDERS_RUNS["example-effects"].name)


def test_prepare_writes_each_clean_dataset_the_later_runs_read(
        study: Study, staffing_prepared: Ran, estimated: Ran) -> None:
    folder = study._folder
    assert (folder / "clean-orders-1").is_dir()
    assert (folder / "clean-staffing-1").is_dir()
    assert "Clean datasets: clean-staffing-1, clean-orders-1;" in estimated.text


def test_effects_gives_each_order_its_own_site_s_staff_with_no_keyless_warning(
        estimated: Ran) -> None:
    assert "If the drawn graph is right" in estimated.text
    # staffing is keyed by order_id, so no Unit takes another site's row of the day.
    assert STAFFING_ROWS_A_DAY not in estimated.text
    assert STAFFING_HAS_NO_UNIT_KEY not in estimated.text
    run = run_file.read_run_file(estimated.folder / "run.json")
    assert not any(proposal["id"].startswith("calendar_node:")
                   for proposal in run["proposals"])
    # Every order counted at orders has its own staffing row counted too.
    nodes = {row["Node"]: row for row in packet_rows(estimated, "table/units-by-node.csv")}
    assert nodes["staffing"]["Unit key"] == "order_id"
    assert (nodes["staffing"]["Units with an event counted"]
            == nodes["orders"]["Units with an event counted"])


# --- A run stopped inside a step, and run again -----------------------------------------------


@contextlib.contextmanager
def stopped_at(workflow: str, step_name: str, target: str) -> Iterator[None]:
    """`workflow` with its step `step_name` stopping when it reaches `target`'s piece, for as
    long as the block runs."""
    real = workflows.WORKFLOWS[workflow]

    def stop_at_the_target(step_function: Callable[[StepInputs], StepResult]
                           ) -> Callable[[StepInputs], StepResult]:
        @functools.wraps(step_function)
        def stopping(inputs: StepInputs) -> StepResult:
            if inputs.run_file["objective"]["targets"][0]["target"] == target:
                raise Stopped(f"stopped inside {step_name} at {target}")
            return step_function(inputs)
        return stopping

    steps = tuple(dataclasses.replace(step, function=stop_at_the_target(step.function))
                  if step.function.__name__ == step_name else step for step in real.steps)
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, workflow, dataclasses.replace(real, steps=steps))
        yield


def test_a_run_stopped_inside_a_step_carries_on_and_writes_the_same_report(
        small_study: Study, small_estimated: Ran) -> None:
    run = new_run(small_study._folder, "effects", "staffing")
    edit_run_file(run._folder, estimate_staffing)
    answered = run_file.read_run_file(small_estimated.folder / "run.json")["decisions"]
    edit_run_file(run._folder, lambda content: content.update(decisions=answered))
    with stopped_at("effects", "node_effects", "order_value"), pytest.raises(Stopped):
        printed_by(run.go)
    assert not (run._folder / "overview.html").is_file()
    printed = go_to_the_end(run, decide_the_dates)
    assert "late: done before, kept from its Checkpoint." in printed[0]
    resumed = Ran(run, "effects")
    assert_prior_exposure(resumed, small_estimated)
    assert "measured on the reference machine" in small_estimated.text
    assert "in this Workflow&#x27;s last finished runs in the Study" in resumed.text
    for done, source in ((small_estimated, "the reference machine"),
                         (resumed, "this Study's finished runs")):
        rows = packet_rows(done, "table/run-plan-estimate.csv")
        assert {row["rates_from"] for row in rows if row["seconds"]} == {source}
    rates = f"The latest run used for rates was {small_estimated.folder.name}. "
    text = comparable_text_of(resumed)
    assert rates in text
    assert text.replace(rates, "", 1) == comparable_text_of(small_estimated)


# --- A Dashboard edit -------------------------------------------------------------------------


def test_a_dashboard_edit_changes_what_the_next_go_does(small_study: Study) -> None:
    run = new_run(small_study._folder, "effects", "staffing-by-priority")
    edit_run_file(run._folder, estimate_staffing)
    go_to_the_end(run, decide_the_dates)
    first = Ran(run, "effects")
    assert "site = harbour" in first.text
    printed = apply_dashboard_edit(run, lambda content: content["columns"].update(
        grouping_columns=["priority"]))
    assert "grouping_columns" in printed
    # The Run plan's Decision went stale with the change, so the next go stops there again.
    again = printed_by(run.go)
    assert "run-plan" in again and "The run is done" not in again
    # Its estimates are made again, so the Confirmation part opens a second time, and says so.
    with pytest.warns(UserWarning, match="opened 2 times"):
        go_to_the_end(run, decide_the_dates)
    edited = Ran(run, "effects")
    assert "priority = High" in edited.text
    assert "site = harbour" not in edited.text
