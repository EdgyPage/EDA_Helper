"""The scaling helper, `tests/toolbox/scaling.py`: the two checks a scaling test makes.

Time is held with jobs that sleep for a time set by their size, so the check reads a growth it
knows, whatever else the computer is doing: a linear job doubles, a quadratic one quadruples.
Memory is held with jobs that hold one block of memory per item, or every item's at once.
"""

from __future__ import annotations

import time
from collections.abc import Callable

import numpy as np
import pytest

import scaling

# One mebibyte of float64 values.
MIB_OF_FLOATS = 2**20 // 8


def sleeping_for(seconds: float) -> Callable[[], None]:
    """A job that sleeps for `seconds`."""

    def job() -> None:
        time.sleep(seconds)

    return job


def linear_job(size: int) -> Callable[[], None]:
    """A job whose time grows as its size: 20 ms at 250,000."""
    return sleeping_for(size / 12_500_000)


def quadratic_job(size: int) -> Callable[[], None]:
    """A job whose time grows as its size squared: 10 ms at 100."""
    return sleeping_for(size**2 / 1_000_000)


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
def test_a_linear_job_passes_doubling_its_rows() -> None:
    scaling.check_time_scales(linear_job, scaling.ROWS)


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
def test_a_quadratic_job_fails_doubling_its_count() -> None:
    with pytest.raises(AssertionError, match="2.5 times"):
        scaling.check_time_scales(quadratic_job, (100, 200))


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
    with pytest.raises(ValueError, match="twice"):
        scaling.check_time_scales(linear_job, (250_000, 400_000))


def test_a_job_that_holds_one_item_at_a_time_keeps_its_peak_flat() -> None:
    scaling.check_peak_flat(one_at_a_time, (4, 8))


def test_a_job_that_holds_every_item_at_once_fails_the_flat_peak() -> None:
    with pytest.raises(AssertionError, match="peak"):
        scaling.check_peak_flat(all_at_once, (4, 8))
