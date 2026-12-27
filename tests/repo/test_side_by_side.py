"""Running a development measurement's jobs side by side: the numbers stay those of one process,
and what a job used is given back as soon as it is done.

The jobs here are tiny, since each process takes about a second to start. A job's function is at
the top of this file, where the processes that run it can import it.
"""

import json
import os
import time
from pathlib import Path

import numpy as np
import pytest

from tools import side_by_side
from tools.side_by_side import JobsFailed, results_in, run_side_by_side

JOBS = {f"seed-{seed}": {"seed": seed} for seed in range(4)}


def draw_mean(job: dict, folder: Path) -> dict:
    """The mean of numbers drawn from the job's seed, by way of a file in its own folder."""
    np.save(folder / "drawn.npy", np.random.default_rng(job["seed"]).normal(size=1_000))
    return {"mean": float(np.load(folder / "drawn.npy").mean())}


def say_where(job: dict, folder: Path) -> dict:
    """The job's process, its folder, and how many threads its maths libraries may start."""
    (folder / "left-behind.txt").write_text("anything", encoding="utf-8")
    return {"process": os.getpid(), "folder": str(folder),
            "threads": os.environ["OPENBLAS_NUM_THREADS"]}


def fail_on_some(job: dict, folder: Path) -> dict:
    """Raises on seed 1, ends its whole process on seed 2, and works on the rest."""
    if job["seed"] == 1:
        raise ValueError("seed 1 can't be drawn")
    if job["seed"] == 2:
        os._exit(7)
    return {"seed": job["seed"]}


def say_when(job: dict, folder: Path) -> dict:
    """When the job ran."""
    return {"at": time.time_ns()}


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list:
    """Every process the run starts."""
    processes = []
    start = side_by_side._started

    def noted(*args: object) -> object:
        processes.append(start(*args))
        return processes[-1]

    monkeypatch.setattr(side_by_side, "_started", noted)
    return processes


def all_let_go(processes: list) -> bool:
    """Whether each process has ended and its handle is closed, so Python can't ask after it."""
    for process in processes:
        with pytest.raises(ValueError, match="closed"):
            process.is_alive()
    return len(processes) > 0


def _saved(folder: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in folder.iterdir()}


def test_several_processes_give_the_results_of_one_byte_for_byte(tmp_path: Path) -> None:
    run_side_by_side(JOBS, draw_mean, tmp_path / "one", processes=1)
    run_side_by_side(JOBS, draw_mean, tmp_path / "three", processes=3, jobs_a_process=1)
    assert _saved(tmp_path / "one") == _saved(tmp_path / "three")
    assert list(results_in(tmp_path / "three")) == list(JOBS)


def test_a_process_ends_after_its_share_and_leaves_no_folder(tmp_path: Path,
                                                             started: list) -> None:
    run_side_by_side(JOBS, say_where, tmp_path, processes=2, jobs_a_process=2)
    said = list(results_in(tmp_path).values())
    used = [result["process"] for result in said]
    assert max(used.count(process) for process in used) <= 2
    assert os.getpid() not in used
    assert not [result["folder"] for result in said if Path(result["folder"]).exists()]
    assert {result["threads"] for result in said} == {"1"}
    assert all_let_go(started)


def test_the_caller_s_own_thread_settings_are_put_back(tmp_path: Path,
                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "5")
    monkeypatch.delenv("OMP_NUM_THREADS", raising=False)
    run_side_by_side({"seed-0": {"seed": 0}}, say_where, tmp_path, processes=1)
    assert os.environ["OPENBLAS_NUM_THREADS"] == "5"
    assert "OMP_NUM_THREADS" not in os.environ


def test_a_failed_job_is_named_and_stops_no_other(tmp_path: Path, started: list) -> None:
    with pytest.raises(JobsFailed) as failed:
        run_side_by_side(JOBS, fail_on_some, tmp_path, processes=2, jobs_a_process=1)
    assert "seed-1: ValueError: seed 1 can't be drawn" in str(failed.value)
    assert "seed-2: its process ended with code 7" in str(failed.value)
    assert list(results_in(tmp_path)) == ["seed-0", "seed-3"]
    assert all_let_go(started)


def test_a_job_whose_process_died_doesn_t_take_the_rest_of_its_share(tmp_path: Path) -> None:
    with pytest.raises(JobsFailed) as failed:
        run_side_by_side(JOBS, fail_on_some, tmp_path, processes=1, jobs_a_process=4)
    assert list(results_in(tmp_path)) == ["seed-0", "seed-3"]
    assert "seed-3" not in str(failed.value)


def test_a_run_that_is_stopped_ends_its_processes(tmp_path: Path, started: list,
                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    def stopped(seconds: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(side_by_side.time, "sleep", stopped)
    with pytest.raises(KeyboardInterrupt):
        run_side_by_side(JOBS, draw_mean, tmp_path, processes=2)
    assert all_let_go(started)


def test_a_run_again_does_only_what_is_missing_or_changed(tmp_path: Path) -> None:
    run_side_by_side(JOBS, say_when, tmp_path, processes=2)
    before = results_in(tmp_path)
    (tmp_path / "seed-1.json").unlink()
    run_side_by_side(JOBS | {"seed-3": {"seed": 30}}, say_when, tmp_path, processes=2)
    after = results_in(tmp_path)
    changed = [name for name in JOBS if before[name] != after[name]]
    assert changed == ["seed-1", "seed-3"]


def test_the_saved_file_says_which_job_it_answers(tmp_path: Path) -> None:
    run_side_by_side({"seed-5": {"seed": 5}}, draw_mean, tmp_path, processes=1)
    saved = json.loads((tmp_path / "seed-5.json").read_text(encoding="utf-8"))
    assert saved["job"] == {"seed": 5}
    assert set(saved["result"]) == {"mean"}


@pytest.mark.parametrize(("jobs", "processes", "share", "said"), [
    ({"a/b": {}}, 1, 1, "a/b"), ({"": {}}, 1, 1, "name"), (JOBS, 0, 1, "processes"),
    (JOBS, 1, 0, "jobs_a_process")])
def test_a_name_no_file_can_have_or_a_count_below_one_is_refused(
        tmp_path: Path, jobs: dict, processes: int, share: int, said: str) -> None:
    with pytest.raises(ValueError, match=said):
        run_side_by_side(jobs, draw_mean, tmp_path, processes=processes, jobs_a_process=share)
