"""End to end: periods' run on the example Study (`end_to_end` says what every end-to-end
file checks).
"""

from __future__ import annotations

import pytest

from end_to_end import packet_rows, Ran, walked_run
# The tests every end-to-end file runs on its RUNS (`end_to_end.pytest_generate_tests`), and
# the fixture giving each its run (`end_to_end.named_run`).
from end_to_end import (  # noqa: F401 (collected here)
    named_run, pytest_generate_tests,
    test_each_report_lists_every_step_s_run_time_and_memory_peak,
    test_each_report_passes_every_report_check, test_each_report_rebuilds_from_checkpoints,
    test_each_run_is_of_its_workflow, test_every_citation_and_packet_link_opens_its_file,
    test_every_step_keeps_far_under_the_memory_budget_on_the_example)

RUNS = ("searched",)


@pytest.fixture(scope="module")
def searched(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    return walked_run(tmp_path_factory, "example-periods")


def test_periods_takes_the_orders_as_one_period_and_raises_the_harbour_lead(
        searched: Ran) -> None:
    assert "Clean datasets: clean-orders-1." in searched.text  # prepare's, which it reads
    # The orders carry no planted Periods, so each search's timeline test keeps none; no
    # Period column is proposed, so no Derived set is written.
    assert "the data are taken as one Period" in searched.text
    leads = packet_rows(searched, "table/leads-clean-orders-1-order_value-site.csv")
    assert "site = harbour" in {row["segment"] for row in leads}
    assert not list(searched.folder.parent.glob("periods-*"))
