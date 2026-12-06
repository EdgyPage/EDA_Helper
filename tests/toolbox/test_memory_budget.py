"""The memory budget (build tickets 54 and 60; v1-17 Q80): each Workflow, run on a million
orders, keeps to the work computer's memory, about 1 GB in use and 2 GB at its peak.

The Study is the example's (`eh.example_study`) with `SCALE` times its orders, about 1,000,000
rows over the same two years and six sites, beside the same staffing files, its orders widened
from the example's 14 columns to 40 (`wider_raw_orders`, ticket 64: 13 more numbers, 7
categories, 3 dates and 3 yes/no columns, seeded, every value a string). Each Workflow runs as
`test_end_to_end.py` runs it on the example, through its real steps and Report: prepare (the
orders, then the staffing), then explore, periods and effects on its Clean datasets, each
offered the new columns that keep CI's time in bounds (`WIDE_NUMBERS`, `WIDE_NODE_COLUMNS`):
20 Predictors for order_value and 17 for late, which held every Pair of a Target at once would
take past 1 GB. The categories of many levels and the yes/no Predictors of a yes/no Target,
whose tests take minutes each at these rows, are in the Study for prepare but offered to no
test.

Each run is made in a fresh Python of its own (`in_a_fresh_python`, 0.2 ticket 19's Q23), so
nothing the test's Python holds counts: the two prepare runs one after the other, then explore,
periods and effects at once, each in its own copy of the prepared Study (`million_runs`), as a
fresh Python measures only itself. Two things are held:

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
file runs on one pytest-xdist worker (`--dist loadscope`), and is the suite's longest: its time
is the prepare runs' plus the longest of the three it makes at once, which must fit within
CI's budget for a job, `JOB_MINUTES`, 30 minutes (0.2 D09 Q8), as dev.yml gives each job.
It took 15 to 18 minutes of one worker on every job, so, as the scaling tests do, it carries
the `memory` mark and runs on one of CI's four jobs (the user's call, 2026-12-06): Python 3.12
at the floor, since with the scaling tests on one job the two passed 30 minutes.
"""

from __future__ import annotations

import csv
import dataclasses
import json
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import test_end_to_end as end_to_end
from eda_helper import cache, example, workflows
from eda_helper.graph import CausalGraph, write_causal_graph

# CI runs this file on one of its four jobs (.github/workflows/dev.yml).
pytestmark = pytest.mark.memory

# How many times the example's orders the Study holds: about a million rows.
SCALE = 20
# The seed of the 26 columns the Study's orders gain beyond the example's 14.
WIDE_SEED = 808
WIDE_LEVELS = {
    "region": ["north-east", "north-west", "south-east", "south-west"],
    "customer_segment": ["consumer", "small-business", "corporate", "public", "education"],
    "payment_method": ["card", "invoice", "cash", "voucher", "transfer"],
    "courier": [f"courier-{letter}" for letter in "ABCDEFGH"],
    "packaging": ["box", "envelope", "pallet"],
    "warehouse_zone": [chr(code) for code in range(ord("A"), ord("Z") + 1)],
    "product_category": [f"category-{number:02d}" for number in range(1, 41)],
}
# The new number columns, which every Workflow is offered as Predictors.
WIDE_NUMBERS = ["weight_kg", "package_volume_l", "discount_pct", "customer_age",
                "customer_tenure_days", "basket_lines", "handling_minutes", "temperature_c",
                "rating", "returns_last_year", "loyalty_points", "tax_rate", "cost_of_goods"]
# The new columns the effects Causal graph's orders Node gains, measured before an order.
WIDE_NODE_COLUMNS = ["weight_kg", "discount_pct", "customer_age", "customer_tenure_days",
                     "loyalty_points", "region", "customer_segment", "payment_method",
                     "courier", "packaging"]
MILLION = 1_000_000
# The work computer's memory in use, in MiB: about 1 GB (v1-17 Q80).
IN_USE_MIB = 1024
# The most memory a whole run may hold at its peak, in MiB: about 2 GB (v1-17 Q80).
PEAK_MIB = 2048


def explore_the_wide_orders(content: dict[str, object]) -> None:
    """explore's Run file of the example, each Target offered the new number columns too."""
    end_to_end.explore_the_orders(content)
    for target in content["objective"]["targets"]:
        target["predictors"] = [*target["predictors"], *WIDE_NUMBERS]


def search_the_wide_orders(content: dict[str, object]) -> None:
    """periods' Run file of the example, its Target offered the new number columns too."""
    end_to_end.search_the_orders(content)
    target = content["objective"]["targets"][0]
    target["predictors"] = [*target["predictors"], *WIDE_NUMBERS]


# The example's own writer of its orders as Raw data, which `wider_raw_orders` widens.
EXAMPLE_RAW_ORDERS = example._raw_orders
# Each run, in order: its Workflow, its name, and how its Run file is written.
RUNS = {
    "prepare-orders": ("prepare", "orders", end_to_end.name_the_orders),
    "prepare-staffing": ("prepare", "staffing", end_to_end.name_the_staffing),
    "explore": ("explore", "orders", explore_the_wide_orders),
    "periods": ("periods", "busy-weeks", search_the_wide_orders),
    "effects": ("effects", "staffing", end_to_end.estimate_staffing),
}
# The runs that build what the others read, made one after another in the Study itself.
PREPARE_RUNS = ["prepare-orders", "prepare-staffing"]
# The runs that only read what the prepare runs made, made at once in copies of the Study.
RUNS_AT_ONCE = ["explore", "periods", "effects"]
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
# CI's budget for each of its four jobs, in minutes (0.2 D09 Q8), which dev.yml gives each job.
JOB_MINUTES = 30
CI_WORKFLOW = TESTS.parent / ".github" / "workflows" / "dev.yml"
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
    (None where it can't be read), when it started and ended (`time.monotonic`, in this
    Python), and the runner's record of each step's time and memory."""

    folder: Path
    peak_mib: float | None
    started: float
    ended: float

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


def _numbers_as_text(values: np.ndarray, decimals: int) -> np.ndarray:
    """Numbers as an export writes them, rounded to `decimals` places."""
    if decimals == 0:
        return np.round(values).astype(np.int64).astype(str).astype(object)
    return np.round(values, decimals).astype(str).astype(object)


def _with_missing(values: np.ndarray, rng: np.random.Generator, share: float,
                  marker: str) -> np.ndarray:
    """`values` with about `share` of them missing, written as `marker`."""
    values = values.copy()
    values[rng.random(len(values)) < share] = marker
    return values


def _days_as_text(days: pd.Series) -> np.ndarray:
    """Dates written year first."""
    return days.dt.strftime("%Y-%m-%d").to_numpy(dtype=object)


def wide_columns(orders: pd.DataFrame, rng: np.random.Generator) -> dict[str, np.ndarray]:
    """The 26 columns the Study's orders gain, every value a string: 13 numbers (some skewed,
    some with gaps), 7 categories, 3 dates and 3 yes/no columns, a few following the
    Targets."""
    n = len(orders)
    late = orders["late"].to_numpy()
    items = orders["items"].to_numpy()
    weight = rng.lognormal(np.log(2.0) + 0.3 * np.log(items), 0.7)
    columns = {
        "weight_kg": _numbers_as_text(weight, 2),
        "package_volume_l": _numbers_as_text(weight * rng.lognormal(1.2, 0.3, n), 1),
        "discount_pct": _with_missing(_numbers_as_text(rng.uniform(0, 30, n), 1), rng, 0.05,
                                      "NULL"),
        "customer_age": _with_missing(
            _numbers_as_text(np.clip(rng.normal(44, 14, n), 18, 95), 0), rng, 0.02, ""),
        "customer_tenure_days": _numbers_as_text(rng.exponential(600, n), 0),
        "basket_lines": _numbers_as_text(rng.poisson(items * 1.5) + 1, 0),
        "handling_minutes": _numbers_as_text(rng.gamma(2.0, 6.0, n) + 8 * late, 1),
        "temperature_c": _with_missing(_numbers_as_text(rng.normal(14, 8, n), 1), rng, 0.01,
                                       "N/A"),
        "rating": _with_missing(_numbers_as_text(rng.integers(1, 6, n), 0), rng, 0.2, ""),
        "returns_last_year": _numbers_as_text(rng.poisson(0.3, n) * (rng.random(n) < 0.4), 0),
        "loyalty_points": _numbers_as_text((rng.pareto(1.5, n) + 1) * 50, 0),
        "tax_rate": _numbers_as_text(rng.choice([0.05, 0.07, 0.1, 0.2], n), 2),
        "cost_of_goods": _with_missing(
            _numbers_as_text(orders["order_value"].to_numpy() * rng.uniform(0.4, 0.8, n), 2),
            rng, 0.03, "NULL"),
    }
    for name, levels in WIDE_LEVELS.items():
        weights = 1 / np.arange(1, len(levels) + 1)
        columns[name] = rng.choice(levels, n, p=weights / weights.sum()).astype(object)
    days = orders["order_date"]
    columns["ship_date"] = _days_as_text(
        days + pd.to_timedelta(rng.integers(0, 6, n) + 2 * late, unit="D"))
    columns["promised_date"] = _days_as_text(
        days + pd.to_timedelta(rng.integers(2, 8, n), unit="D"))
    columns["customer_since"] = _with_missing(_days_as_text(
        pd.Timestamp("2015-01-01") + pd.to_timedelta(pd.Series(rng.integers(0, 3650, n)),
                                                     unit="D")), rng, 0.01, "")
    columns["gift_wrap"] = np.where(rng.random(n) < 0.1, "yes", "no").astype(object)
    columns["express"] = np.where(rng.random(n) < 0.2 + 0.1 * late, "yes", "no").astype(object)
    columns["first_order"] = np.where(rng.random(n) < 0.15, "true", "false").astype(object)
    return columns


def wider_raw_orders(orders: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """The example's orders as Raw data (`example._raw_orders`, drawing from `rng` as it
    does), widened by `wide_columns` from a seed of their own: 40 columns."""
    raw = EXAMPLE_RAW_ORDERS(orders, rng)
    wide = wide_columns(orders, np.random.default_rng(WIDE_SEED))
    return pd.concat([raw, pd.DataFrame(wide, index=raw.index, dtype=object)], axis=1)


def wide_staffing_graph() -> CausalGraph:
    """The README's Causal graph (`test_end_to_end.staffing_graph`), its orders Node holding
    `WIDE_NODE_COLUMNS` too."""
    graph = end_to_end.staffing_graph()
    staffing, orders = graph.nodes
    dataset = orders.datasets[0]
    wide = dataclasses.replace(dataset, columns=[*dataset.columns, *WIDE_NODE_COLUMNS])
    return dataclasses.replace(graph, nodes=[staffing, dataclasses.replace(orders,
                                                                          datasets=[wide])])


def run_in_this_python(folder: str, name: str) -> dict[str, object]:
    """Make the run `name` of RUNS in the Study at `folder`, as test_end_to_end.py makes it;
    return its folder and this Python's whole peak in MiB. The fresh Python calls it."""
    workflow, slug, write_the_run_file = RUNS[name]
    study_folder = Path(folder)
    studies = []
    end_to_end.printed_by(lambda: studies.append(eh.open_study(study_folder)))
    if workflow == "effects":
        write_causal_graph(wide_staffing_graph(), study_folder)
    run = end_to_end.new_run(studies[0], workflow, slug)
    end_to_end.edit_run_file(run, write_the_run_file)
    with end_to_end.fewer_resamples():
        done = end_to_end.go_to_the_end(run, workflow)
    return {"folder": str(done.folder), "peak_mib": whole_peak_mib()}


def in_a_fresh_python(folder: Path, name: str) -> FreshRun:
    """Make the run `name` in the Study at `folder` in a fresh Python, this same one, every
    warning an error as in the suite, after checking it ran without one."""
    started = time.monotonic()
    done = subprocess.run([sys.executable, "-W", "error", "-c", ONE_RUN, str(folder), name],
                          capture_output=True, text=True, timeout=LONGEST_RUN_SECONDS)
    ended = time.monotonic()
    assert done.returncode == 0, done.stderr
    made = json.loads(done.stdout.strip().splitlines()[-1])
    return FreshRun(folder=Path(made["folder"]), peak_mib=made["peak_mib"], started=started,
                    ended=ended)


def million_runs(folder: Path) -> dict[str, FreshRun]:
    """Make the million-row, 40-column Study in `folder` and its two prepare runs, in order;
    then explore, periods and effects at once, each in its own copy of the prepared Study.

    Each run is a fresh Python that measures only itself, so running three at once leaves each
    one's peaks as they were, and CI waits for the longest of the three, not their sum. Each
    copy is a folder of the Study's own name, so nothing the runs write can meet."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(example, "QUIET_DAY_ORDERS",
                      {site: SCALE * orders for site, orders in
                       example.QUIET_DAY_ORDERS.items()})
        patch.setattr(example, "_raw_orders", wider_raw_orders)
        eh.example_study(folder)
    made = {name: in_a_fresh_python(folder, name) for name in PREPARE_RUNS}
    copies = {name: folder.parent / name / folder.name for name in RUNS_AT_ONCE}
    for copy in copies.values():
        shutil.copytree(folder, copy)
    with ThreadPoolExecutor(max_workers=len(RUNS_AT_ONCE)) as pool:
        running = {name: pool.submit(in_a_fresh_python, copy, name)
                   for name, copy in copies.items()}
        made.update({name: run.result() for name, run in running.items()})
    return made


@pytest.fixture(scope="module")
def million(tmp_path_factory: pytest.TempPathFactory) -> dict[str, FreshRun]:
    return million_runs(tmp_path_factory.mktemp("memory-budget") / "million")


def test_the_study_holds_a_million_orders_of_forty_columns(
        million: dict[str, FreshRun]) -> None:
    clean = million["prepare-orders"].folder.parent / "clean-orders-1"
    index = cache.read_column_index(clean)
    assert index["rows"] >= MILLION
    names = {entry["name"] for entry in index["columns"]}
    assert {*WIDE_NUMBERS, *WIDE_LEVELS, "ship_date", "first_order"} <= names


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


@pytest.mark.parametrize("name", list(RUNS))
def test_each_report_stays_under_five_megabytes(million: dict[str, FreshRun],
                                                name: str) -> None:
    # Ticket 64: periods' Report weighed 6.88 MB at a million rows by 40 columns.
    assert (million[name].folder / "report.html").stat().st_size < end_to_end.MOST_BYTES


def test_ci_gives_each_job_its_thirty_minute_budget() -> None:
    workflow = CI_WORKFLOW.read_text(encoding="utf-8")
    budgets = re.findall(r"^\s+timeout-minutes: (\d+)$", workflow, re.MULTILINE)
    assert budgets == [str(JOB_MINUTES)], (
        f"dev.yml's timeout-minutes are {budgets}, not [{JOB_MINUTES}]")


def test_the_runs_after_prepare_run_at_once(million: dict[str, FreshRun]) -> None:
    at_once = [million[name] for name in RUNS_AT_ONCE]
    last_to_start = max(run.started for run in at_once)
    first_to_end = min(run.ended for run in at_once)
    assert last_to_start < first_to_end, "a run after prepare ended before another started"


def test_every_run_of_the_file_fits_within_a_ci_job(million: dict[str, FreshRun]) -> None:
    runs = million.values()
    seconds = max(run.ended for run in runs) - min(run.started for run in runs)
    assert seconds < JOB_MINUTES * 60, f"the runs took {seconds / 60:.1f} minutes"
