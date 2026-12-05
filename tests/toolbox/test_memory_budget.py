"""The memory budget (build ticket 54; v1-17 Q80): each Workflow, run on a million orders, keeps
to the work computer's memory, about 1 GB in use and 2 GB at its peak.

The Study is the example's (`eh.example_study`) with `SCALE` times its orders, about 1,000,000
rows over the same two years and six sites, beside the same staffing files. Each Workflow runs
as `test_end_to_end.py` runs it on the example, through its real steps and Report: prepare (the
orders, then the staffing), then explore, periods and effects on its Clean datasets.

What is held is the runner's own record: each step's piece's `memory_peak_mib`, the most memory
Python allocated while the piece ran, counted from the piece's start (the runner starts
`tracemalloc` for it), so nothing an earlier test left in memory counts. Each is held under
`IN_USE_MIB`, 1 GiB. That leaves the other GiB of the 2 GB peak for what the record doesn't
count: Python itself and its libraries (about 250 MB) and the columns mapped from their files
(about 8 bytes a value). A fresh Python per run, which would measure its whole peak too, needs
an `ALLOWED` entry for `subprocess` (the user's OK; ticket 54's Answer).

Each Report lists every step's run time and memory peak (v1-30 Q123). The suite's bootstraps
draw `test_end_to_end.RESAMPLES` resamples here rather than 2,000: a bootstrap measures its
resamples a batch at a time, within `intervals.WEIGHT_CELLS` cells, and at these rows a batch
holds fewer resamples than that, so its memory is the same and only its time is shorter. The
file takes about ten minutes, on one pytest-xdist worker (`--dist loadscope`).
"""

from __future__ import annotations

import csv

import pytest

import eda_helper as eh
import test_end_to_end as end_to_end
from eda_helper import cache, example, workflows
from eda_helper.graph import write_causal_graph

# How many times the example's orders the Study holds: about a million rows.
SCALE = 20
MILLION = 1_000_000
# The work computer's memory in use, in MiB: about 1 GB (v1-17 Q80).
IN_USE_MIB = 1024
# Each run, in order: its Workflow, its name, and how its Run file is written.
RUNS = {
    "prepare-orders": ("prepare", "orders", end_to_end.name_the_orders),
    "prepare-staffing": ("prepare", "staffing", end_to_end.name_the_staffing),
    "explore": ("explore", "orders", end_to_end.explore_the_orders),
    "periods": ("periods", "busy-weeks", end_to_end.search_the_orders),
    "effects": ("effects", "staffing", end_to_end.estimate_staffing),
}


@pytest.fixture(scope="module")
def million(tmp_path_factory: pytest.TempPathFactory) -> dict[str, end_to_end.Ran]:
    folder = tmp_path_factory.mktemp("memory-budget") / "million"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(example, "QUIET_DAY_ORDERS",
                      {site: SCALE * orders for site, orders in
                       example.QUIET_DAY_ORDERS.items()})
        study = eh.example_study(folder)
    done = {}
    for name, (workflow, slug, write_the_run_file) in RUNS.items():
        if workflow == "effects":
            write_causal_graph(end_to_end.staffing_graph(), folder)
        run = end_to_end.new_run(study, workflow, slug)
        end_to_end.edit_run_file(run, write_the_run_file)
        with end_to_end.fewer_resamples():
            done[name] = end_to_end.go_to_the_end(run, workflow)
    return done


def test_the_study_holds_a_million_orders(million: dict[str, end_to_end.Ran]) -> None:
    clean = million["prepare-orders"].folder.parent / "clean-orders-1"
    assert cache.read_column_index(clean)["rows"] >= MILLION


@pytest.mark.parametrize("name", list(RUNS))
def test_each_step_keeps_within_a_gigabyte_in_use(million: dict[str, end_to_end.Ran],
                                                  name: str) -> None:
    for entry in million[name].step_times:
        assert entry["memory_peak_mib"] < IN_USE_MIB, entry


@pytest.mark.parametrize("name", list(RUNS))
def test_each_report_lists_every_step_s_run_time_and_memory_peak(
        million: dict[str, end_to_end.Ran], name: str) -> None:
    done = million[name]
    steps = [step.function.__name__ for step in workflows.WORKFLOWS[RUNS[name][0]].steps]
    step_times = done.folder / end_to_end.STEP_TIMES_FILE
    with step_times.open(encoding="utf-8", newline="") as file:
        assert {row["step"] for row in csv.DictReader(file)} == set(steps)
    assert end_to_end.STEP_TIMES_FILE in done.text

