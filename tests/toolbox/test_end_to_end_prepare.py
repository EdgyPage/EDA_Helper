"""End to end: prepare's run of the orders on the example Study, as the README's tutorial
prepares them (`end_to_end` says what every end-to-end file checks). The staffing's prepare run
is in effects' walk, so effects' file reads it.
"""

from __future__ import annotations

import pytest

from eda_helper import workflows
from end_to_end import Ran, ran, tutorial_unwritten, walk_folder, WORKFLOW_OF_EACH_RUN
from explore_walks import prepared_example
# The tests every end-to-end file runs on its RUNS (`end_to_end.pytest_generate_tests`), and
# the fixture giving each its run (`end_to_end.named_run`).
from end_to_end import (  # noqa: F401 (collected here)
    named_run, pytest_generate_tests,
    test_each_report_lists_every_step_s_run_time_and_memory_peak,
    test_each_report_passes_every_report_check, test_each_report_rebuilds_from_checkpoints,
    test_each_run_is_of_its_workflow, test_every_citation_and_packet_link_opens_its_file,
    test_every_step_keeps_far_under_the_memory_budget_on_the_example)

RUNS = ("prepared",)


@pytest.fixture(scope="module")
def prepared(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    folder = prepared_example(tmp_path_factory, walk_folder(tmp_path_factory, "prepare"))
    return ran(folder, "prepare", "orders")


def test_the_runs_take_in_every_workflow() -> None:
    assert set(WORKFLOW_OF_EACH_RUN.values()) == set(workflows.WORKFLOWS)
    assert set(workflows.WORKFLOWS) <= set(workflows.BUILT_WORKFLOWS)


def test_prepare_is_the_run_the_readme_tutorial_walks(prepared: Ran) -> None:
    assert tutorial_unwritten(prepared, "split") == []
