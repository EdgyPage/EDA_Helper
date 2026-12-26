"""The scaling helper, `tests/toolbox/scaling.py`: the two checks a scaling test makes.

Time is held with jobs that advance a simulated clock by a time set by their size. A linear
job doubles, and a quadratic one quadruples. The batching check also uses the real clock.
Memory is held with jobs that hold one block of memory per item, or every item's at once.
"""

from __future__ import annotations

from collections.abc import Callable
from types import SimpleNamespace

import numpy as np
import pytest

import scaling

# Every test here is a scaling bound's own, so it runs where the scaling tests run.
pytestmark = pytest.mark.scaling

# One mebibyte of float64 values.
MIB_OF_FLOATS = 2**20 // 8


@pytest.fixture
def modeled_job(monkeypatch: pytest.MonkeyPatch) -> Callable[[float], Callable[[], None]]:
    """A job factory whose runs advance the clock used by the timing helper."""
    elapsed = 0.0

    def counter() -> float:
        return elapsed

    def job_for(seconds: float) -> Callable[[], None]:
        def job() -> None:
            nonlocal elapsed
            elapsed += seconds

        return job

    monkeypatch.setattr(scaling, "time", SimpleNamespace(perf_counter=counter))
    return job_for


def one_at_a_time(count: int) -> Callable[[], None]:
    """A job that makes one block of memory per item and lets each go before the next."""

    def job() -> None:
        for _ in range(count):
            block = np.ones(MIB_OF_FLOATS)
            block.sum()

    return job


def all_at_once(count: int) -> Callable[[], None]:
    """A job that makes one block of memory per item and holds every one until the end."""

    def job() -> None:
        blocks = [np.ones(MIB_OF_FLOATS) for _ in range(count)]
        assert len(blocks) == count

    return job


@pytest.fixture
def off_ci(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run as on this repo's own computer, not a CI runner, so no room is added."""
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)


def test_rows_double_from_250_000_to_500_000() -> None:
    assert scaling.ROWS == (250_000, 500_000)


@pytest.mark.usefixtures("off_ci")
def test_a_linear_job_passes_doubling_its_rows(
        modeled_job: Callable[[float], Callable[[], None]]) -> None:
    def job_at(size: int) -> Callable[[], None]:
        return modeled_job(size / 12_500_000)

    scaling.check_time_scales(job_at, scaling.ROWS)


@pytest.mark.usefixtures("off_ci")
def test_the_growth_report_shows_the_sizes_ratio_and_bound(
        monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def measured_size(job: Callable[[], int]) -> float:
        return float(job())

    monkeypatch.setattr(scaling, "_fastest_seconds_of", measured_size)

    def job_at(size: int) -> Callable[[], int]:
        return lambda: size

    scaling.check_time_scales(job_at, scaling.ROWS)

    assert capsys.readouterr().out == (
        "Runtime growth: 250,000 to 500,000: 2.00x (test bound 2.5x)\n")


@pytest.mark.usefixtures("off_ci")
def test_a_quadratic_job_fails_doubling_its_count(
        modeled_job: Callable[[float], Callable[[], None]]) -> None:
    def job_at(size: int) -> Callable[[], None]:
        return modeled_job(size**2 / 1_000_000)

    with pytest.raises(AssertionError, match="2.5 times"):
        scaling.check_time_scales(job_at, (100, 200))


def test_on_ci_the_second_size_gets_the_shared_runner_s_room(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert scaling.allowed_growth() == 2.5 * scaling.SHARED_RUNNER_ROOM
    monkeypatch.delenv("GITHUB_ACTIONS")
    assert scaling.allowed_growth() == 2.5


def test_a_job_too_quick_to_time_once_is_timed_over_runs_that_add_up_to_a_measurable_time(
) -> None:
    # A job of a few microseconds is mostly the clock's and the machine's noise when timed
    # once, so a busy machine could fail a linear job. Its runs are batched until the batch
    # takes at least SHORTEST_TIMING, and the time per run is what's compared.
    calls = []
    scaling._fastest_seconds_of(lambda: calls.append(1))
    assert len(calls) > scaling.TIMINGS
    seconds = scaling._fastest_seconds_of(lambda: None)
    assert 0 < seconds < scaling.SHORTEST_TIMING


def test_the_second_size_must_be_twice_the_first() -> None:
    def unexpected_job(size: int) -> Callable[[], None]:
        pytest.fail(f"Expected the sizes to be rejected before building the job at {size:,}.")

    with pytest.raises(ValueError, match="twice"):
        scaling.check_time_scales(unexpected_job, (250_000, 400_000))


def test_a_job_that_holds_one_item_at_a_time_keeps_its_peak_flat() -> None:
    scaling.check_peak_flat(one_at_a_time, (4, 8))


def test_a_job_that_holds_every_item_at_once_fails_the_flat_peak() -> None:
    with pytest.raises(AssertionError, match="peak"):
        scaling.check_peak_flat(all_at_once, (4, 8))


def test_a_table_the_process_keeps_growing_once_isn_t_the_job_s_peak() -> None:
    kept = []

    def job() -> None:
        # As Python's table of interned strings grows: once, in whichever run fills it.
        if not kept:
            kept.append(np.ones(8 * MIB_OF_FLOATS))
        np.ones(MIB_OF_FLOATS).sum()

    assert scaling.peak_bytes_of(job) < 2 * 2**20


def test_what_a_job_leaves_on_its_own_data_stays_in_its_peak() -> None:
    def job_at(count: int) -> Callable[[], None]:
        left = []

        def job() -> None:
            # As pandas keeps a column's hash table: made once, for as long as the data live.
            if not left:
                left.extend(np.ones(MIB_OF_FLOATS) for _ in range(count))

        return job

    with pytest.raises(AssertionError, match="peak"):
        scaling.check_peak_flat(job_at, (4, 8))
