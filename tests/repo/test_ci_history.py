"""CI's run history (`tools/ci_history.py`, run as `tools/run_tests.py history <folder>`): a row
for each downloaded run's job, kept once its run can no longer be downloaded, with its planned
minutes, its slowest file and walk wait, nothing of its runner, and the page drawing them.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

import ci_history
import offline_policy
import run_tests

ROOT = run_tests.ROOT
sys.path.insert(0, str(ROOT / ".claude" / "hooks"))

from drift_list import git  # noqa: E402  (.claude/hooks, put on the path above)

# What a job's log says of the runner it ran on, which the history never keeps.
RUNNER = ("GitHub Actions 1000001", "fv-az123-456")
# The line a job stopped at its 30 minutes ends its log with.
AT_THE_LIMIT = "##[error]The job has exceeded the maximum execution time of 30m0s"
# A commit no repo holds, so no seconds file was planned from.
UNKNOWN_COMMIT = "0" * 40
JOB_NAME = "EDA Helper (Python {python}, {libraries}, shard {shard})"
# A job's `--durations=0` lines: a reader of the full example's walk, waiting 510.5 s for it,
# and a file reading no walk that holds its worker longest, 740 s.
WALK_READER = "tests/toolbox/test_report_explore_fills.py"
SLOWEST = "tests/repo/test_one_way.py"
DURATIONS = f"""\
2026-12-10T07:01:31.92Z 510.50s setup    {WALK_READER}::test_one
2026-12-10T07:01:31.92Z 12.00s call     {WALK_READER}::test_one
2026-12-10T07:01:31.92Z 40.00s setup    {SLOWEST}::test_rule
2026-12-10T07:01:31.92Z 700.00s call     {SLOWEST}::test_rule
"""


def job(number: int, shard: int, conclusion: str, minutes: float, *,
        python: str = "3.12", libraries: str = "requirements.txt") -> dict[str, object]:
    """One job as `gh run view <id> --json databaseId,headSha,createdAt,jobs` lists it,
    starting at 07:00 and running `minutes`."""
    end = 7 * 60 + minutes
    return {"databaseId": number, "status": "completed", "conclusion": conclusion,
            "name": JOB_NAME.format(python=python, libraries=libraries, shard=shard),
            "startedAt": "2026-12-10T07:00:00Z",
            "completedAt": f"2026-12-10T{int(end // 60):02d}:{int(end % 60):02d}:"
                           f"{round(end % 1 * 60):02d}Z",
            "steps": []}


def plant_run(folder: Path, run: int, commit: str, jobs: list[tuple[dict[str, object], str]],
              created: str = "2026-12-10T06:59:00Z") -> None:
    """Run `run` as the download step leaves it in `folder`: `<run>/run.json`, the run's
    commit, date and job list, and `<run>/<job>.log`, each job's log."""
    held = folder / str(run)
    held.mkdir(parents=True)
    listed = {"databaseId": run, "headSha": commit, "createdAt": created,
              "jobs": [listed_job for listed_job, _ in jobs]}
    (held / "run.json").write_text(json.dumps(listed), encoding="utf-8")
    for listed_job, log in jobs:
        runner = (f"2026-12-10T07:00:01.00Z Runner name: '{RUNNER[0]}'\n"
                  f"2026-12-10T07:00:01.00Z Machine name: '{RUNNER[1]}'\n")
        (held / f"{listed_job['databaseId']}.log").write_text(runner + log, encoding="utf-8")


def head_commit() -> str:
    return git(ROOT, "rev-parse", "HEAD").strip()


def planted_runs(folder: Path) -> None:
    """Two runs: 111 at this checkout's commit, its two shards passing; 222 at a commit no repo
    holds, one job stopped at the limit and one cancelled before it."""
    plant_run(folder, 111, head_commit(), [
        (job(901, 1, "success", 12.5), DURATIONS),
        (job(902, 2, "success", 9.0, python="3.13", libraries="requirements-newest.txt"),
         DURATIONS)])
    plant_run(folder, 222, UNKNOWN_COMMIT, [
        (job(903, 1, "cancelled", 30.0), DURATIONS + AT_THE_LIMIT + "\n"),
        (job(904, 2, "cancelled", 4.0), "")], created="2026-12-11T06:59:00Z")


def history_rows(out: Path) -> list[dict[str, str]]:
    with (out / ci_history.RUNS_NAME).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def written_history(tmp_path: Path) -> Path:
    """The history folder `history` writes from the planted runs."""
    folder, out = tmp_path / "runs", tmp_path / "ci-history"
    planted_runs(folder)
    ci_history.write_history(folder, out)
    return out


def test_history_keeps_a_row_for_each_run_s_job_with_its_commit_configuration_and_minutes(
        tmp_path: Path) -> None:
    rows = {(row["run"], row["shard"]): row for row in history_rows(written_history(tmp_path))}
    assert set(rows) == {("111", "1"), ("111", "2"), ("222", "1"), ("222", "2")}
    first = rows["111", "1"]
    assert first["commit"] == head_commit()
    assert first["date"].startswith("2026-12-10")
    assert first["configuration"] == "Python 3.12, requirements.txt"
    assert rows["111", "2"]["configuration"] == "Python 3.13, requirements-newest.txt"
    assert float(first["wall_minutes"]) == pytest.approx(12.5)
    assert rows["222", "1"]["date"].startswith("2026-12-11")


def test_a_job_stopped_at_the_limit_is_said_so_apart_from_one_cancelled_before_it(
        tmp_path: Path) -> None:
    conclusions = {(row["run"], row["shard"]): row["conclusion"]
                   for row in history_rows(written_history(tmp_path))}
    assert conclusions == {("111", "1"): "success", ("111", "2"): "success",
                           ("222", "1"): "cancelled at the limit", ("222", "2"): "cancelled"}


def test_a_job_s_slowest_file_and_walk_wait_come_from_its_durations_lines(
        tmp_path: Path) -> None:
    rows = {(row["run"], row["shard"]): row for row in history_rows(written_history(tmp_path))}
    assert rows["111", "1"]["slowest_file"] == SLOWEST
    assert float(rows["111", "1"]["walk_wait"]) == pytest.approx(510.5)
    # A job whose log holds no durations lines has neither.
    assert rows["222", "2"]["slowest_file"] == rows["222", "2"]["walk_wait"] == ""


def test_a_job_s_planned_minutes_are_its_shard_s_at_its_commit_s_seconds(
        tmp_path: Path) -> None:
    rows = {(row["run"], row["shard"]): row for row in history_rows(written_history(tmp_path))}
    for shard in ("1", "2"):
        assert float(rows["111", shard]["planned_minutes"]) > run_tests.JOB_START_MINUTES
    # A commit the repo doesn't hold has no seconds file to plan from.
    assert rows["222", "1"]["planned_minutes"] == ""


def test_history_over_the_same_folder_twice_writes_the_same_bytes(tmp_path: Path) -> None:
    folder, out = tmp_path / "runs", tmp_path / "ci-history"
    planted_runs(folder)
    names = (ci_history.RUNS_NAME, ci_history.REPORT_NAME)
    ci_history.write_history(folder, out)
    first = [(out / name).read_bytes() for name in names]
    ci_history.write_history(folder, out)
    assert [(out / name).read_bytes() for name in names] == first


def test_a_run_no_longer_downloadable_keeps_its_rows(tmp_path: Path) -> None:
    folder, out = tmp_path / "runs", tmp_path / "ci-history"
    planted_runs(folder)
    ci_history.write_history(folder, out)
    kept = [row for row in history_rows(out) if row["run"] == "222"]
    for name in (folder / "222").iterdir():
        name.unlink()
    (folder / "222").rmdir()
    plant_run(folder, 333, head_commit(), [(job(905, 1, "failure", 20.0), DURATIONS)],
              created="2026-12-12T06:59:00Z")
    ci_history.write_history(folder, out)
    rows = history_rows(out)
    assert [row for row in rows if row["run"] == "222"] == kept
    assert {row["run"] for row in rows} == {"111", "222", "333"}


def test_nothing_naming_a_runner_reaches_the_history_or_its_page(tmp_path: Path) -> None:
    out = written_history(tmp_path)
    for name in (ci_history.RUNS_NAME, ci_history.REPORT_NAME):
        text = (out / name).read_text(encoding="utf-8")
        assert not [said for said in RUNNER if said in text], name


def test_the_history_page_keeps_the_page_rules_loads_nothing_and_shows_each_run(
        tmp_path: Path) -> None:
    from eda_helper import page

    shown = (written_history(tmp_path) / ci_history.REPORT_NAME).read_text(encoding="utf-8")
    assert page.problems_in_page(shown) == []
    assert offline_policy.external_references(shown) == []
    assert "<svg" in shown
    assert "111" in shown and "222" in shown and SLOWEST in shown


def test_the_history_entry_writes_into_the_history_folder(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder, out = tmp_path / "runs", tmp_path / "ci-history"
    planted_runs(folder)
    monkeypatch.setattr(ci_history, "HISTORY", out)
    assert run_tests.main(["history", str(folder)]) == 0
    assert {row["run"] for row in history_rows(out)} == {"111", "222"}
    assert (out / ci_history.REPORT_NAME).is_file()


def test_the_module_says_the_download_step_that_makes_the_one_network_call() -> None:
    assert "gh run view" in ci_history.__doc__
    assert "run_tests.py history <folder>" in ci_history.__doc__
    assert "run_tests.py history <folder>" in run_tests.__doc__


def test_the_repo_s_history_holds_dev_s_runs_since_the_0_4_build_and_its_page_draws_them(
        ) -> None:
    rows = history_rows(ci_history.HISTORY)
    assert len({row["run"] for row in rows}) >= 43
    drawn = (ci_history.HISTORY / ci_history.REPORT_NAME).read_text(encoding="utf-8")
    assert drawn == ci_history.history_page(rows)
