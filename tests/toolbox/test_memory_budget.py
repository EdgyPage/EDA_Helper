"""The memory budget (build tickets 54 and 60; v1-17 Q80): each Workflow, run on a million
orders, keeps to the work computer's memory, about 1 GB in use and 2 GB at its peak.

The Study is the example's (`eh.example_study`) with `SCALE` times its orders, about 1,000,000
rows over the same two years and six sites, beside the same staffing files. Each Workflow runs
as `test_end_to_end.py` runs it on the example, through its real steps and Report: prepare (the
orders, then the staffing), then explore, periods and effects on its Clean datasets.

Each run is made in a fresh Python of its own (`in_a_fresh_python`, 0.2 ticket 19's Q23), so
nothing the test's Python holds counts, and two things are held:

- **Each step, under `IN_USE_MIB`, 1 GiB:** the runner's own record of each step's piece,
  `memory_peak_mib`, the most memory Python allocated while the piece ran, counted from the
  piece's start (the runner starts `tracemalloc` for it).
- **The whole run, under `PEAK_MIB`, 2 GiB:** the fresh Python's peak resident memory, as
  Linux counts it (`VmHWM` in `/proc/self/status`), which also counts what the record doesn't:
  Python itself and its libraries, and the columns mapped from their files. Linux is what the
  work computer and CI run. Windows' standard library can't read a process's peak, so there
  this test is skipped, saying why.

Each Report lists every step's run time and memory peak (v1-30 Q123). The suite's bootstraps
draw `test_end_to_end.RESAMPLES` resamples here rather than 2,000: a bootstrap measures its
resamples a batch at a time, within `intervals.WEIGHT_CELLS` cells, and at these rows a batch
holds fewer resamples than that, so its memory is the same and only its time is shorter. The
file takes about ten minutes, on one pytest-xdist worker (`--dist loadscope`).
"""

from __future__ import annotations

import csv
import dataclasses
import json
import subprocess
import sys
from pathlib import Path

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
# The most memory a whole run may hold at its peak, in MiB: about 2 GB (v1-17 Q80).
PEAK_MIB = 2048
# Each run, in order: its Workflow, its name, and how its Run file is written.
RUNS = {
    "prepare-orders": ("prepare", "orders", end_to_end.name_the_orders),
    "prepare-staffing": ("prepare", "staffing", end_to_end.name_the_staffing),
    "explore": ("explore", "orders", end_to_end.explore_the_orders),
    "periods": ("periods", "busy-weeks", end_to_end.search_the_orders),
    "effects": ("effects", "staffing", end_to_end.estimate_staffing),
}
# The most seconds one run's fresh Python may take: explore took about 7 minutes at -n 2.
LONGEST_RUN_SECONDS = 3600
# Where Linux keeps a process's memory figures; its VmHWM line is the peak resident memory.
STATUS_FILE = Path("/proc/self/status")
NO_PEAK = ("This computer's standard library can't read a process's peak memory (Linux reads "
           "it from /proc/self/status); CI's Linux runs hold it.")
# The folders the fresh Python imports from, as pytest's own (`pyproject.toml`): the repo's
# top, tools/, tests/ (the offline trap) and tests/toolbox/ (this file and its helpers).
TESTS = Path(__file__).resolve().parents[1]
IMPORT_FOLDERS = [str(TESTS.parent), str(TESTS.parent / "tools"), str(TESTS),
                  str(TESTS / "toolbox")]
# What the fresh Python runs, given the Study's folder and the run's name: the Toolbox first,
# as tests/conftest.py imports it, then the offline trap, then the run; it prints the run's
# folder and its whole peak, as JSON, on its last line.
ONE_RUN = f"""
import json, sys
sys.path[:0] = {IMPORT_FOLDERS!r}
sys.dont_write_bytecode = True
import eda_helper
import offline_trap
offline_trap.install()
import test_memory_budget
print(json.dumps(test_memory_budget.run_in_this_python(sys.argv[1], sys.argv[2])))
"""


@dataclasses.dataclass
class FreshRun:
    """A run done to its end in a fresh Python: its folder, that Python's whole peak in MiB
    (None where it can't be read), and the runner's record of each step's time and memory."""

    folder: Path
    peak_mib: float | None

    @property
    def text(self) -> str:
        return (self.folder / "report.html").read_text(encoding="utf-8")

    @property
    def step_times(self) -> list[dict[str, object]]:
        record = json.loads((self.folder / "run-record.json").read_text(encoding="utf-8"))
        return record["step_times"]


def whole_peak_mib() -> float | None:
    """The most memory this Python has held resident at once, in MiB, as Linux counts it;
    None where there is no /proc/self/status to read it from, as on Windows."""
    if not STATUS_FILE.is_file():
        return None
    for line in STATUS_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1]) / 1024
    return None


def run_in_this_python(folder: str, name: str) -> dict[str, object]:
    """Make the run `name` of RUNS in the Study at `folder`, as test_end_to_end.py makes it;
    return its folder and this Python's whole peak in MiB. The fresh Python calls it."""
    workflow, slug, write_the_run_file = RUNS[name]
    study_folder = Path(folder)
    studies = []
    end_to_end.printed_by(lambda: studies.append(eh.open_study(study_folder)))
    if workflow == "effects":
        write_causal_graph(end_to_end.staffing_graph(), study_folder)
    run = end_to_end.new_run(studies[0], workflow, slug)
    end_to_end.edit_run_file(run, write_the_run_file)
    with end_to_end.fewer_resamples():
        done = end_to_end.go_to_the_end(run, workflow)
    return {"folder": str(done.folder), "peak_mib": whole_peak_mib()}


def in_a_fresh_python(folder: Path, name: str) -> FreshRun:
    """Make the run `name` in the Study at `folder` in a fresh Python, this same one, every
    warning an error as in the suite, after checking it ran without one."""
    done = subprocess.run([sys.executable, "-W", "error", "-c", ONE_RUN, str(folder), name],
                          capture_output=True, text=True, timeout=LONGEST_RUN_SECONDS)
    assert done.returncode == 0, done.stderr
    made = json.loads(done.stdout.strip().splitlines()[-1])
    return FreshRun(folder=Path(made["folder"]), peak_mib=made["peak_mib"])


def million_runs(folder: Path) -> dict[str, FreshRun]:
    """Make the million-row Study in `folder`, then each of RUNS in it, in order, each in a
    fresh Python."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(example, "QUIET_DAY_ORDERS",
                      {site: SCALE * orders for site, orders in
                       example.QUIET_DAY_ORDERS.items()})
        eh.example_study(folder)
    return {name: in_a_fresh_python(folder, name) for name in RUNS}


@pytest.fixture(scope="module")
def million(tmp_path_factory: pytest.TempPathFactory) -> dict[str, FreshRun]:
    return million_runs(tmp_path_factory.mktemp("memory-budget") / "million")


def test_the_study_holds_a_million_orders(million: dict[str, FreshRun]) -> None:
    clean = million["prepare-orders"].folder.parent / "clean-orders-1"
    assert cache.read_column_index(clean)["rows"] >= MILLION


@pytest.mark.parametrize("name", list(RUNS))
def test_each_step_keeps_within_a_gigabyte_in_use(million: dict[str, FreshRun],
                                                  name: str) -> None:
    for entry in million[name].step_times:
        assert entry["memory_peak_mib"] < IN_USE_MIB, entry


@pytest.mark.parametrize("name", list(RUNS))
def test_each_whole_run_keeps_within_two_gigabytes_at_its_peak(million: dict[str, FreshRun],
                                                               name: str) -> None:
    peak = million[name].peak_mib
    if peak is None:
        pytest.skip(NO_PEAK)
    assert peak < PEAK_MIB


@pytest.mark.parametrize("name", list(RUNS))
def test_each_report_lists_every_step_s_run_time_and_memory_peak(
        million: dict[str, FreshRun], name: str) -> None:
    done = million[name]
    steps = [step.function.__name__ for step in workflows.WORKFLOWS[RUNS[name][0]].steps]
    step_times = done.folder / end_to_end.STEP_TIMES_FILE
    with step_times.open(encoding="utf-8", newline="") as file:
        assert {row["step"] for row in csv.DictReader(file)} == set(steps)
    assert end_to_end.STEP_TIMES_FILE in done.text
