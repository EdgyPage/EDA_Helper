"""Run a development measurement's jobs side by side, each in a process of its own.

    from tools.side_by_side import results_in, run_side_by_side

    if __name__ == "__main__":
        run_side_by_side({"line-0": {"plan": "line", "seed": 0}}, measure, results, processes=5)
        scores = results_in(results)

For measuring only: it never ships, and the Toolbox starts no process and no thread (0.5's
D06). `measure(job, folder)` takes one job and an empty folder for its files, and returns what
to keep. It must be at the top of a module, and the call under `if __name__ == "__main__":`,
since each process imports them for itself.

**The numbers are those of one process.** Each job runs whole in one process, whose maths
libraries start one thread, as the Toolbox's do. A job draws from its own seed and reads
nothing another job wrote.

**What a job used is given back at once.** Its folder is deleted when it is done. A process
does `jobs_a_process` jobs and ends, which returns all its memory, and one is started in its
place only while jobs are left. So the last jobs hold only the processes they run in.

**A run that stopped goes on.** Each result is a file, written whole when its job is done, that
also says which job it answers. Run again, only the jobs without one are done, or whose job has
changed. A change to `measure` isn't seen: give those results a new folder.
"""

from __future__ import annotations

import json
import multiprocessing
import os
import re
import tempfile
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path

Job = dict[str, object]
Measure = Callable[[Job, Path], dict[str, object]]

# How often the ends of processes are looked for, in seconds.
LOOK_EVERY = 0.1
# The variables that set how many threads numpy's maths libraries start.
THREAD_VARIABLES = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
_NAME = re.compile(r"[\w.,=+-]+")


class JobsFailed(RuntimeError):
    """Some jobs gave no result. The rest are saved."""


def run_side_by_side(jobs: Mapping[str, Job], measure: Measure, results: Path, *,
                     processes: int, jobs_a_process: int = 5) -> None:
    """Do each of `jobs`, by name, and save what `measure` returns as `<name>.json` in
    `results`, with at most `processes` at once. Raises `JobsFailed` at the end, once every
    other job is done, naming each that gave no result and why."""
    _check(jobs, processes, jobs_a_process)
    results.mkdir(parents=True, exist_ok=True)
    left = [name for name, job in jobs.items() if not _is_done(results / f"{name}.json", job)]
    failures: dict[str, str] = {}
    # Beside the results, so a finished file is moved into place on one disk.
    with tempfile.TemporaryDirectory(dir=results) as notes, _one_thread_each():
        running: dict[multiprocessing.process.BaseProcess, list[str]] = {}
        try:
            while left or running:
                while left and len(running) < processes:
                    share, left = left[:jobs_a_process], left[jobs_a_process:]
                    running[_started(share, jobs, measure, results, Path(notes))] = share
                time.sleep(LOOK_EVERY)
                for process in [one for one in running if not one.is_alive()]:
                    left += _settle(process, running.pop(process), results, Path(notes),
                                    failures, jobs)
        finally:
            for process in running:
                process.terminate()
                process.join()
                process.close()
    if failures:
        told = "\n".join(f"  {name}: {why}" for name, why in failures.items())
        raise JobsFailed(f"{len(failures)} of {len(jobs)} jobs gave no result:\n{told}")


def results_in(results: Path) -> dict[str, dict[str, object]]:
    """What each job done so far returned, by the job's name, in the names' order."""
    return {path.stem: json.loads(path.read_text(encoding="utf-8"))["result"]
            for path in sorted(results.glob("*.json"))}


def _check(jobs: Mapping[str, Job], processes: int, jobs_a_process: int) -> None:
    for name in jobs:
        if not _NAME.fullmatch(name):
            raise ValueError(f"A job's name is its file's name, which {name!r} can't be.")
    for label, count in (("processes", processes), ("jobs_a_process", jobs_a_process)):
        if count < 1:
            raise ValueError(f"{label} must be 1 or more, not {count}.")


def _is_done(path: Path, job: Job) -> bool:
    if not path.exists():
        return False
    saved = json.loads(path.read_text(encoding="utf-8"))["job"]
    return saved == json.loads(json.dumps(job))


@contextmanager
def _one_thread_each() -> Iterator[None]:
    """Processes started inside inherit one thread for each maths library."""
    before = {name: os.environ.get(name) for name in THREAD_VARIABLES}
    os.environ.update(dict.fromkeys(THREAD_VARIABLES, "1"))
    try:
        yield
    finally:
        for name, value in before.items():
            if value is None:
                del os.environ[name]
            else:
                os.environ[name] = value


def _started(share: list[str], jobs: Mapping[str, Job], measure: Measure, results: Path,
             notes: Path) -> multiprocessing.process.BaseProcess:
    """A new process at work on `share`. It ends with this one, if this one is stopped."""
    process = multiprocessing.get_context("spawn").Process(
        target=_do_share, daemon=True,
        args=({name: jobs[name] for name in share}, measure, results, notes))
    process.start()
    return process


def _do_share(share: dict[str, Job], measure: Measure, results: Path, notes: Path) -> None:
    """Do each job of `share` in turn. One that raises leaves a note saying why."""
    for name, job in share.items():
        try:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
                result = measure(job, Path(folder))
            written = notes / f"{name}.json"
            written.write_text(json.dumps({"job": job, "result": result}), encoding="utf-8")
            os.replace(written, results / f"{name}.json")
        except Exception as error:
            (notes / f"{name}.txt").write_text(f"{type(error).__name__}: {error}",
                                               encoding="utf-8")


def _settle(process: multiprocessing.process.BaseProcess, share: list[str], results: Path,
            notes: Path, failures: dict[str, str], jobs: Mapping[str, Job]) -> list[str]:
    """Let go of a process that ended, add its failed jobs to `failures`, and return the jobs
    of its share it never came to, because one before them ended it."""
    code = process.exitcode
    process.join()
    process.close()
    undone = []
    for name in share:
        note = notes / f"{name}.txt"
        if note.exists():
            failures[name] = note.read_text(encoding="utf-8")
        elif not _is_done(results / f"{name}.json", jobs[name]):
            undone.append(name)
    if undone:
        failures[undone[0]] = f"its process ended with code {code}"
    return undone[1:]
