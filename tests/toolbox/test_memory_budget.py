"""Check the memory budget across the Workflows on about 7,500 orders and 40 columns.

The Study multiplies the example's daily order rates by HOSTED_SCALE and keeps the same
two years, six sites and staffing files. The added columns and the Run files exercise
the same Workflow and Report steps as the million-row stress run: explore offers both
Targets every number column and accepts all its Proposals at once, so its models step
refits about 125 terms. Width, terms, models and Proposals are what this Study holds at
full size; its rows are few. Call wide_runs with 20 for the million-row stress measurement.

The rows are few on the premise that the Toolbox reads, caches and fits in chunks, so a
step's peak stays flat as the rows grow. That holds only for the steps that read chunk by
chunk, most of them prepare's. These scaling tests measure each Workflow's steps as their rows
double or more:
- every prepare step: test_steps_prepare.py's test_memory_stays_flat_as_the_rows_grow, with
  the chunked reading and caching every Workflow reads through (test_read.py's
  test_reading_holds_one_chunk_at_a_time_within_the_measured_peak and test_cache.py's
  test_caching_more_rows_than_a_chunk_holds_memory_to_a_few_chunks);
- explore's steps: test_steps_explore.py's
  test_each_step_s_memory_grows_by_a_few_column_copies_as_the_rows_double;
- describe's steps: test_steps_describe.py's
  test_each_step_s_memory_grows_only_by_a_few_copies_of_its_columns_as_the_rows_grow;
- effects' steps: test_steps_effects.py's test_memory_stays_flat_as_the_rows_grow;
- periods' steps: test_steps_periods.py's
  test_each_step_s_memory_stays_flat_but_for_its_columns_as_the_rows_double.
Most steps' memory grows with the rows: they read whole columns, not chunks, and the tests
hold them under 256 bytes for each row more, a few copies of the columns a step reads, as
prepare's test holds its column readers. Explore's distributions, models,
confirmation and segments_and_leads, describe's weekly_charts and effects' steps that hold the
Unit table grow faster; the tests name them as findings for 0.5, with their numbers in
.scratch/eda-helper-v0.5/notes.md. These hold only a routine inside a step flat, while the
whole step grows:
- unusual_rows_and_drift's scoring: test_outliers.py's
  test_isolation_forest_uses_bounded_scoring_memory_as_wide_training_orders_double;
- models' fits: test_streamed_fits.py's test_memory_stays_flat_as_the_rows_grow and
  test_suite_models.py's test_a_million_row_number_target_fits_with_memory_flat_as_rows_grow;
- segments_and_leads' search: test_segments.py's
  test_finding_segments_holds_memory_flat_as_rows_grow.
So the peaks measured here are this Study's: they do not bound the work computer's at a
million rows.

The Study held about 100,000 orders until explore's bulk accept made its second models
sitting refit 125 terms on 58,024 Training rows (about 2,100 seconds), and its runs passed
the job's 60 minutes. The user chose, 2026-12-14: "If the memory is stable with the auto
chunking, there really isn't a reason to do a full million rows. Change the test." At about
6,300 orders and fewer, explore's model search warns that a yes/no model has no Validation
score, which the suite turns into an error, so the Study keeps some room above that.

Each prepare run precedes the next. Explore, periods and effects run in parallel after
prepare, each in its own copy of the Study. Describe follows them so its subprocess does
not add to their simultaneous memory use. Every run uses a fresh Python subprocess.
Each step's traced allocation peak must stay under 1 GiB, and each subprocess's Linux
peak resident memory must stay under 2 GiB. The suite uses the end-to-end test's resample
count. The Report checks cover step records and output size.

The memory mark keeps these tests off every push's CI jobs (.github/workflows/dev.yml): they
run once a night and on request in .github/workflows/nightly.yml, on Python 3.12 at the floor,
whose job has 60 minutes. That timeout is a runner limit.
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
import end_to_end
import report_checks
from explore_walks import (decide_the_dates, edit_run_file, estimate_staffing, fewer_resamples,
                           go_to_the_end, name_described_orders, name_the_orders,
                           name_the_staffing, new_run, search_the_orders, staffing_graph)
from eda_helper import cache, example, workflows
from eda_helper.graph import CausalGraph, write_causal_graph

# CI runs this file on one of its four jobs (.github/workflows/dev.yml).
pytestmark = pytest.mark.memory

# Multiply the example's daily order rates (about 50,000 rows) to make about 7,500 rows.
HOSTED_SCALE = 0.15
HOSTED_ROW_RANGE = range(7_000, 8_001)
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
# The work computer's memory in use, in MiB: about 1 GB (v1-17 Q80).
IN_USE_MIB = 1024
# The most memory a whole run may hold at its peak, in MiB: about 2 GB (v1-17 Q80).
PEAK_MIB = 2048


# The example's number and category columns explore offers each Target's Predictors.
ORDER_PREDICTORS = ["site", "channel", "priority", "items", "distance_km", "travel_minutes",
                    "fuel_cost"]


def explore_the_wide_orders(content: dict[str, object]) -> None:
    """explore's Run file of the example, two Targets and a Hypothesis, each Target offered
    the new number columns too."""
    content["objective"]["question"] = "What goes with an order's value, and with its lateness?"
    content["objective"]["targets"] = [
        {"target": "order_value", "predictors": [*ORDER_PREDICTORS, *WIDE_NUMBERS],
         "notes": ""},
        {"target": "late", "predictors": ["site", "channel", "priority", "items",
                                          *WIDE_NUMBERS], "notes": ""}]
    content["objective"]["hypotheses"] = [
        {"target": "order_value", "predictors": ["priority"],
         "claim": "Orders of higher priority are worth more.", "notes": ""}]
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["columns"]["grouping_columns"] = ["site"]


def search_the_wide_orders(content: dict[str, object]) -> None:
    """periods' Run file of the example, its Target offered the new number columns too."""
    search_the_orders(content)
    target = content["objective"]["targets"][0]
    target["predictors"] = [*target["predictors"], *WIDE_NUMBERS]


# The example's own writer of its orders as Raw data, which `wider_raw_orders` widens.
EXAMPLE_RAW_ORDERS = example._raw_orders
# Each run, in order: its Workflow, its name, and how its Run file is written.
RUNS = {
    "prepare-orders": ("prepare", "orders", name_the_orders),
    "prepare-staffing": ("prepare", "staffing", name_the_staffing),
    "explore": ("explore", "orders", explore_the_wide_orders),
    "periods": ("periods", "busy-weeks", search_the_wide_orders),
    "effects": ("effects", "staffing", estimate_staffing),
    "describe": ("describe", "orders", name_described_orders),
}
# The runs that build what the others read, made one after another in the Study itself.
PREPARE_RUNS = ["prepare-orders", "prepare-staffing"]
# The runs that only read what the prepare runs made, made at once in copies of the Study.
RUNS_AT_ONCE = ["explore", "periods", "effects"]
# The most seconds one run's fresh Python may take, so a run that hangs fails here inside the
# nightly job's 60 minutes: explore, the longest, took about 10 minutes on Windows.
LONGEST_RUN_SECONDS = 1800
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
        return report_checks.published_text(self.folder)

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
    """The README's Causal graph (`explore_walks.staffing_graph`), its orders Node holding
    `WIDE_NODE_COLUMNS` too."""
    graph = staffing_graph()
    staffing, orders = graph.nodes
    dataset = orders.datasets[0]
    wide = dataclasses.replace(dataset, columns=[*dataset.columns, *WIDE_NODE_COLUMNS])
    return dataclasses.replace(graph, nodes=[staffing, dataclasses.replace(orders,
                                                                          datasets=[wide])])


def run_in_this_python(folder: str, name: str) -> dict[str, object]:
    """Make the run `name` of RUNS in the Study at `folder`, as explore_walks.py's full walks
    make it; return its folder and this Python's whole peak in MiB. The fresh Python calls
    it."""
    workflow, slug, write_the_run_file = RUNS[name]
    study_folder = Path(folder)
    if workflow == "effects":
        write_causal_graph(wide_staffing_graph(), study_folder)
    run = new_run(study_folder, workflow, slug)
    edit_run_file(run._folder, write_the_run_file)
    with fewer_resamples():
        go_to_the_end(run, decide_the_dates)
    return {"folder": str(run._folder), "peak_mib": whole_peak_mib()}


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


def wide_runs(folder: Path, scale: float) -> dict[str, FreshRun]:
    """Multiply example order rates by `scale` for a 40-column Study in `folder`; prepare it,
    then explore, periods and effects at once, each in its own copy of the prepared Study.

    Each run is a fresh Python that measures only itself, so running three at once leaves each
    one's peaks measurable and lets the three overlap. Each
    copy is a folder of the Study's own name, so nothing the runs write can meet. Describe
    follows the three in its own Python process."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(example, "QUIET_DAY_ORDERS",
                      {site: scale * orders for site, orders in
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
    made["describe"] = in_a_fresh_python(folder, "describe")
    return made


@pytest.fixture(scope="module")
def wide_study(tmp_path_factory: pytest.TempPathFactory) -> dict[str, FreshRun]:
    return wide_runs(tmp_path_factory.mktemp("memory-budget") / "wide", HOSTED_SCALE)


def test_the_study_holds_about_seven_and_a_half_thousand_wide_orders(
        wide_study: dict[str, FreshRun]) -> None:
    clean = wide_study["prepare-orders"].folder.parent / "clean-orders-1"
    index = cache.read_column_index(clean)
    assert index["rows"] in HOSTED_ROW_RANGE
    names = {entry["name"] for entry in index["columns"]}
    assert {*WIDE_NUMBERS, *WIDE_LEVELS, "ship_date", "first_order"} <= names


@pytest.mark.parametrize("name", list(RUNS))
def test_each_step_keeps_within_a_gigabyte_in_use(wide_study: dict[str, FreshRun],
                                                 name: str) -> None:
    for entry in wide_study[name].step_times:
        assert entry["memory_peak_mib"] < IN_USE_MIB, entry


@pytest.mark.parametrize("name", list(RUNS))
def test_each_whole_run_keeps_within_two_gigabytes_at_its_peak(wide_study: dict[str, FreshRun],
                                                               name: str) -> None:
    peak = wide_study[name].peak_mib
    if peak is None:
        pytest.skip(NO_PEAK)
    assert peak < PEAK_MIB


@pytest.mark.parametrize("name", list(RUNS))
def test_each_report_lists_every_step_s_run_time_and_memory_peak(
        wide_study: dict[str, FreshRun], name: str) -> None:
    done = wide_study[name]
    steps = [step.function.__name__ for step in workflows.WORKFLOWS[RUNS[name][0]].steps]
    step_times = done.folder / end_to_end.STEP_TIMES_FILE
    with step_times.open(encoding="utf-8", newline="") as file:
        assert {row["step"] for row in csv.DictReader(file)} == set(steps)
    assert end_to_end.STEP_TIMES_FILE in done.text


def test_ci_gives_each_job_its_thirty_minute_budget() -> None:
    workflow = CI_WORKFLOW.read_text(encoding="utf-8")
    budgets = re.findall(r"^\s+timeout-minutes: (\d+)$", workflow, re.MULTILINE)
    assert budgets == [str(JOB_MINUTES)], (
        f"dev.yml's timeout-minutes are {budgets}, not [{JOB_MINUTES}]")


def test_the_runs_after_prepare_run_at_once(wide_study: dict[str, FreshRun]) -> None:
    at_once = [wide_study[name] for name in RUNS_AT_ONCE]
    last_to_start = max(run.started for run in at_once)
    first_to_end = min(run.ended for run in at_once)
    assert last_to_start < first_to_end, "a run after prepare ended before another started"
