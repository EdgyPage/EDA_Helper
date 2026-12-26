"""The two checks a scaling test makes, written once for every Toolbox test that needs one.

A change that loops over a count (Predictors, Targets, models, Segments, requests, rules) or
changes a hot path adds a scaling test (docs/agents/standards.md, "No Python loop over rows"
and "Memory at size"):

- `check_time_scales`: doubling the rows from 250,000 to 500,000 (`ROWS`), and doubling the
  count, each takes at most 2.5 times as long, times `SHARED_RUNNER_ROOM` on CI.
  Use `pytest --full -m scaling -n 0 -rP` to see the observed ratios with the test names.
- `check_peak_flat`: a step's memory peak stays nearly flat as the count it loops over doubles.

A Workflow's test of its steps' memory as the rows grow reads each step's peak from its Run's
record, at a smaller size and twice at a larger: `keep_smaller_peaks` keeps each step's smaller
peak of the two, and `bytes_a_row_more` is what it grew for each row more, which a step that
reads whole typed columns holds under `COLUMN_COPIES_BYTES`.

Each takes `job_at`, which is given a size and returns the job to measure at that size, so the
data a job needs is made before it is timed, and each size's is let go before the next.

Keep checks specific to a single feature in that feature's test file.
See performance.md alongside this helper for choosing and reviewing growth evidence.
"""

from __future__ import annotations

import gc
import os
import tempfile
import time
import tracemalloc
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

# The rows a scaling test doubles, from and to.
ROWS = (250_000, 500_000)
# How many times as long the doubled size may take.
GROWTH_LIMIT = 2.5
# How many times this repo's own computer's times a GitHub shared runner may take, as
# test_graph_data.py and test_suite_models.py give their timed tests.
SHARED_RUNNER_ROOM = 3
# How many times the peak at the smaller count the peak at the doubled count may be: a step
# that holds one item at a time stays near 1, and one that holds every item at once nears 2.
FLAT_PEAK_GROWTH = 1.5
# How many times each job is timed; the fastest is kept, as the least disturbed.
TIMINGS = 3
# The shortest batch of runs a timing reads, in seconds: a job quicker than this is run again
# and again until its runs add up to it, and its time per run kept, since one run of a few
# milliseconds is mostly the clock's and a busy machine's noise.
SHORTEST_TIMING = 0.05
# The most bytes a step that reads whole typed columns may grow for each row more: a few copies
# of the few columns it reads, 32 numbers.
COLUMN_COPIES_BYTES = 256


def allowed_growth() -> float:
    """How many times as long the doubled size may take: `GROWTH_LIMIT`, times
    `SHARED_RUNNER_ROOM` on a GitHub runner."""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return GROWTH_LIMIT * SHARED_RUNNER_ROOM
    return GROWTH_LIMIT


def check_time_scales(job_at: Callable[[int], Callable[[], object]],
                      sizes: tuple[int, int], *, turns: int = 0) -> None:
    """Fail unless the job `job_at` gives at the second of `sizes` takes at most
    `allowed_growth()` times as long as the one at the first. The second size must be twice
    the first: `ROWS` for rows, or a count and its double. Each job is timed `TIMINGS` times
    and the fastest kept, a quick job over a batch of runs. A job whose quiet growth is near the
    limit, as one that sorts or looks keys up is, asks for `turns`: both sizes' data are then
    held, and the two are timed in turn that many times each, so a slow spell of the machine
    falls on both."""
    smaller, larger = sizes
    if larger != 2 * smaller:
        raise ValueError(f"A scaling test doubles its size, so {larger} must be twice "
                         f"{smaller}.")
    if turns:
        jobs = [job_at(smaller), job_at(larger)]
        timed = [[_fastest_seconds_of(job, timings=1) for job in jobs] for _ in range(turns)]
        smaller_seconds, larger_seconds = map(min, zip(*timed, strict=True))
    else:
        smaller_seconds = _fastest_seconds_of(job_at(smaller))
        larger_seconds = _fastest_seconds_of(job_at(larger))
    limit = allowed_growth()
    growth = larger_seconds / smaller_seconds
    print(f"Runtime growth: {smaller:,} to {larger:,}: {growth:.2f}x (test bound {limit:g}x)")
    assert growth <= limit, (
        f"At {larger} the job took {larger_seconds:.4f} s, more than {limit} times the "
        f"{smaller_seconds:.4f} s it took at {smaller} (the limit is {GROWTH_LIMIT} times, "
        "times the shared runner's room on CI).")


def check_peak_flat(job_at: Callable[[int], Callable[[], object]],
                    counts: tuple[int, int]) -> None:
    """Fail unless the most memory Python allocates running the job `job_at` gives at the
    second of `counts` is at most `FLAT_PEAK_GROWTH` times that at the first: a step that loops
    over a count builds, uses and lets go of each item before the next ("Memory at size")."""
    smaller, larger = counts
    smaller_peak = _peak_bytes_at(job_at, smaller)
    larger_peak = _peak_bytes_at(job_at, larger)
    assert larger_peak <= FLAT_PEAK_GROWTH * smaller_peak, (
        f"The memory peak at {larger} was {larger_peak / 2**20:.1f} MiB, more than "
        f"{FLAT_PEAK_GROWTH} times the {smaller_peak / 2**20:.1f} MiB at {smaller}: the job "
        "holds what grows with the count at once.")


def keep_smaller_peaks[Step](peaks: dict[int, dict[Step, float]], size: int,
                             measured: dict[Step, float]) -> None:
    """Put `measured`, each step's memory peak in a run at `size`, into `peaks` at `size`, each
    step keeping the smaller of it and the peak of a run at `size` before. A test runs its
    larger size twice: a table Python keeps for the whole process (its interned strings' among
    them) grows now and then, by megabytes at once, in whichever step is running; memory that
    grows with the rows is in both runs."""
    kept = peaks.setdefault(size, measured)
    peaks[size] = {step: min(peak, kept[step]) for step, peak in measured.items()}


def bytes_a_row_more(small_mib: float, large_mib: float, rows_more: int) -> float:
    """How many bytes a peak grew for each row more, from `small_mib` to `large_mib` MiB as the
    rows grew by `rows_more`."""
    return (large_mib - small_mib) * 2**20 / rows_more


def _fastest_seconds_of(job: Callable[[], object], timings: int = TIMINGS) -> float:
    """The fewest seconds one run of `job` took, in that many `timings`: each a batch of runs,
    doubled until the batch takes at least `SHORTEST_TIMING`, divided by its runs."""
    fastest = float("inf")
    runs = 1
    for _ in range(timings):
        while True:
            started = time.perf_counter()
            for _ in range(runs):
                job()
            took = time.perf_counter() - started
            if took >= SHORTEST_TIMING:
                break
            runs *= 2
        fastest = min(fastest, took / runs)
    return fastest


def check_peak_grows_at_most(job_at: Callable[[int], Callable[[], object]],
                             counts: tuple[int, int], bytes_each: int) -> None:
    """Hold the peak memory of `job_at(larger)` to that of `job_at(smaller)` and `bytes_each`
    more for each item the larger of `counts` adds."""
    smaller, larger = counts
    small, large = (_peak_bytes_at(job_at, count) for count in counts)
    print(f"Traced peak at {smaller:,} and {larger:,}: {small:,} and {large:,} bytes")
    assert large <= small + bytes_each * (larger - smaller)


def peak_bytes_of(job: Callable[[], object]) -> int:
    """The most memory, in bytes, Python allocated while `job` ran: the smaller of two runs. A
    table Python keeps for the whole process, its interned strings' among them, grows now and
    then by megabytes at once, in whichever run fills it; what the job itself holds is in both,
    unless it keeps some of it for its next run: a check that makes its job by size makes it
    anew for each run (`_peak_bytes_at`)."""
    return min(_traced_peak_of(job), _traced_peak_of(job))


def _peak_bytes_at(job_at: Callable[[int], Callable[[], object]], size: int) -> int:
    """`peak_bytes_of` for the job `job_at` gives at `size`, made anew for each of the two runs,
    so that what a job's first run leaves on its data, such as a column's hash table, is in
    both. A job that writes files writes them in a `new_folder_in` its test's folder."""
    return min(_traced_peak_of(job_at(size)), _traced_peak_of(job_at(size)))


def new_folder_in(folder: Path) -> Path:
    """An empty folder in `folder`, another at each call, for a job made more than once."""
    return Path(tempfile.mkdtemp(dir=folder))


def _traced_peak_of(job: Callable[[], object]) -> int:
    """The most memory, in bytes, Python allocated while `job` ran once. The garbage earlier
    work left is collected first: when Python next collects it by itself depends on how much
    there was, and a collection halfway through `job` would lower one size's peak and not the
    other's."""
    gc.collect()
    tracemalloc.start()
    try:
        job()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return peak


@dataclass(frozen=True)
class ReportSample:
    rows: int
    requests: int
    operations: int
    peak_bytes: int
    seconds: tuple[float, ...]


@dataclass(frozen=True)
class ReportCost:
    samples: tuple[ReportSample, ReportSample]
    ratios: tuple[float, ...]

    @property
    def observed_range(self) -> tuple[float, float]:
        return min(self.ratios), max(self.ratios)


def report_cost(jobs: list[tuple[int, int, Callable[[], object]]], rows: int,
                repeats: int) -> ReportCost:
    """Pair elapsed times at two request counts. Trace allocations in separate runs."""
    samples = []
    for requests, operations, job in jobs:
        samples.append(ReportSample(rows, requests, operations, peak_bytes_of(job), ()))
    small, large = samples
    durations = [[], []]
    for _ in range(repeats):
        for index, (_, _, job) in enumerate(jobs):
            start = time.perf_counter()
            job()
            durations[index].append(time.perf_counter() - start)
    baseline, increased = durations
    ratios = tuple(b / a for a, b in zip(baseline, increased, strict=True))
    return ReportCost((replace(small, seconds=tuple(baseline)),
                       replace(large, seconds=tuple(increased))), ratios)
