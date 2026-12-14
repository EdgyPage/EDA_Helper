"""End to end: experiment's run on the example Study (`end_to_end` says what every end-to-end
file checks).
"""

from __future__ import annotations

import re

import pytest

from end_to_end import Ran, walked_run
from explore_walks import EXPERIMENT_FACTORS
# The tests every end-to-end file runs on its RUNS (`end_to_end.pytest_generate_tests`), and
# the fixture giving each its run (`end_to_end.named_run`).
from end_to_end import (  # noqa: F401 (collected here)
    named_run, pytest_generate_tests,
    test_each_report_lists_every_step_s_run_time_and_memory_peak,
    test_each_report_passes_every_report_check, test_each_report_rebuilds_from_checkpoints,
    test_each_run_is_of_its_workflow, test_every_citation_and_packet_link_opens_its_file,
    test_every_step_keeps_far_under_the_memory_budget_on_the_example)

RUNS = ("experimented",)


@pytest.fixture(scope="module")
def experimented(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    return walked_run(tmp_path_factory, "example-experiment")


def test_experiment_reads_every_order_and_cuts_no_split(experimented: Ran) -> None:
    text = re.sub(r"\s+", " ", experimented.text)
    assert ("experiment read every row of the Clean dataset <code>clean-orders-1</code>: "
            "no Split is cut") in text
    for factor in EXPERIMENT_FACTORS:
        assert factor in text
