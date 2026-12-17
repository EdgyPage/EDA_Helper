"""CI's run history, kept in ci-history/ and drawn: the `history` entry of `tools/run_tests.py`.

    .venv/Scripts/python tools/run_tests.py history <folder>  # rewrite ci-history/

`history <folder>` reads every run the download step left in `folder` and rewrites, whole,
`ci-history/runs.csv` (one row per run and job: its commit, date, configuration, shard,
minutes, conclusion, the minutes the plan at that commit's seconds gave its shard, and its
slowest file and walk wait) and `ci-history/report.html`, the page drawing it. A run no
longer in `folder` keeps the rows runs.csv held. The download step is the maintainer's,
outside the repo's code, and makes the one network call; from a scratch folder:

    for run in $(gh run list -b dev -L 1000 --json databaseId --jq '.[].databaseId'); do
      mkdir -p "$run"
      gh run view "$run" --json databaseId,headSha,createdAt,jobs > "$run/run.json"
      for job in $(gh run view "$run" --json jobs --jq '.jobs[].databaseId'); do
        gh run view --job "$job" --log > "$run/$job.log"
      done
    done

Each job's planned minutes are the plan `tools/run_tests.py` makes, from the seconds file and
shard count the run's commit held; its slowest file and walk wait are read from the job's log
as `run_tests` reads a log's `--durations` lines.
"""

from __future__ import annotations

import csv
import dataclasses
import json
import math
import re
from collections import defaultdict
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from run_tests import (DURATION, MOST_JOB_MINUTES, ROOT, SECONDS_FILE, SHARD_OPTION, WORKFLOW,
                       Measured, job_minutes, plan_of, seconds_in, test_files, timed_groups,
                       walks_read)

# Importing run_tests put .claude/hooks on the path.
from drift_list import git  # noqa: E402

# The folder `history` rewrites, dev-only like usage/, and its two files.
HISTORY = ROOT / "ci-history"
RUNS_NAME = "runs.csv"
REPORT_NAME = "report.html"
# runs.csv's columns, one row per run and job.
HISTORY_COLUMNS = ("run", "commit", "date", "configuration", "shard", "wall_minutes",
                   "conclusion", "planned_minutes", "slowest_file", "walk_wait")
# dev.yml's `timeout-minutes`: GitHub cancels a job that runs this long.
LIMIT_MINUTES = 30
# What a job's log says where GitHub stopped it at the limit.
AT_THE_LIMIT = "exceeded the maximum execution time"
STOPPED = "cancelled at the limit"
# A job's name in dev.yml, "EDA Helper (Python 3.12, requirements.txt, shard 1)": its
# configuration and, once the jobs were sharded, its shard.
JOB_NAME = re.compile(r"\((Python [^,()]+, [^,()]+)(?:, shard (\d+))?\)")


def _job_minutes_of(job: dict[str, object]) -> float | None:
    """The minutes `job`, as `gh run view --json jobs` lists it, ran from start to end, or None
    where it holds no times."""
    if not job.get("startedAt") or not job.get("completedAt"):
        return None
    start = datetime.fromisoformat(str(job["startedAt"]))
    return (datetime.fromisoformat(str(job["completedAt"])) - start).total_seconds() / 60


def planned_at(commit: str, walks: dict[str, frozenset[str]]) -> dict[int, float]:
    """Each shard's estimated minutes (`job_minutes`) at `commit`, planned from the seconds file
    and shard count it held: `walks` the walks each test file reads today, and a file gone
    since that waited on a walk read a walk of its own. Empty at a commit the repo doesn't hold
    or before the seconds file; an early seconds file is one file's seconds each."""
    seconds_text = git(ROOT, "show", f"{commit}:{SECONDS_FILE.relative_to(ROOT).as_posix()}")
    if not seconds_text:
        return {}
    seconds = json.loads(seconds_text)
    if "own" not in seconds:
        seconds = {"own": seconds}
    times = Measured(own=seconds["own"], walk=seconds.get("walk", {}),
                     tests=seconds.get("tests", {}))
    found = SHARD_OPTION.search(git(ROOT, "show",
                                    f"{commit}:{WORKFLOW.relative_to(ROOT).as_posix()}"))
    count = int(found.group(1)) if found else 1
    files: dict[str, frozenset[str]] = {}
    for name in times.own:
        if name in walks:
            files[name] = walks[name]
        elif name in times.walk:
            files[name] = frozenset({name})
        else:
            files[name] = frozenset()
    plan = plan_of(timed_groups(times, files, times.tests), count)
    return {shard: job_minutes(plan.groups_in(shard)) for shard in range(1, count + 1)}


def _csv_number(value: float | None) -> str:
    """`value` as runs.csv holds it: one decimal place, empty for none."""
    if value is None:
        return ""
    return f"{value:.1f}"


def _number_or_none(value: str) -> float | None:
    """A number runs.csv holds, None where its cell is empty."""
    if not value:
        return None
    return float(value)


def _shard_number(shard: str) -> int:
    """A job's shard as a number, 0 for a job of no shard."""
    if not shard:
        return 0
    return int(shard)


def job_row(run: dict[str, object], job: dict[str, object], log: str,
            planned: dict[int, float]) -> dict[str, str]:
    """runs.csv's row of `job` in `run`, read from `run.json` and the job's `log`, `planned`
    the shards' minutes at the run's commit. The slowest file is the one whose `--durations`
    lines add to the most seconds; the walk wait is the longest set-up, a file's first test
    waiting for the walks it reads. Nothing of the runner is kept."""
    named = JOB_NAME.search(str(job["name"]))
    configuration, shard = "", ""
    if named:
        configuration = named.group(1)
        if named.group(2):
            shard = named.group(2)
    wall = _job_minutes_of(job)
    conclusion = ""
    for field in ("conclusion", "status"):
        if job.get(field):
            conclusion = str(job[field])
            break
    if AT_THE_LIMIT in log or (conclusion == "cancelled" and wall is not None
                               and wall >= LIMIT_MINUTES):
        conclusion = STOPPED
    whole = seconds_in(log, {}).own
    slowest = max(whole, key=lambda name: (whole[name], name)) if whole else ""
    setups = [float(found.group(1)) for found in DURATION.finditer(log)
              if found.group(2) == "setup"]
    longest_setup = max(setups) if setups else None
    # An unsharded job ran the whole plan, its one shard.
    planned_shard = 1
    if shard:
        planned_shard = int(shard)
    return {"run": str(run["databaseId"]), "commit": str(run["headSha"]),
            "date": str(run["createdAt"]), "configuration": configuration, "shard": shard,
            "wall_minutes": _csv_number(wall), "conclusion": conclusion,
            "planned_minutes": _csv_number(planned.get(planned_shard)),
            "slowest_file": slowest, "walk_wait": _csv_number(longest_setup)}


def runs_in(folder: Path) -> list[dict[str, str]]:
    """runs.csv's rows of every run the download step left in `folder`: `<run>/run.json` and
    `<run>/<job>.log`."""
    walks = walks_read(test_files())
    planned: dict[str, dict[int, float]] = {}
    rows = []
    for run_folder in sorted(path.parent for path in folder.glob("*/run.json")):
        run = json.loads((run_folder / "run.json").read_text(encoding="utf-8"))
        commit = str(run["headSha"])
        if commit not in planned:
            planned[commit] = planned_at(commit, walks)
        for job in run["jobs"]:
            log = run_folder / f"{job['databaseId']}.log"
            text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
            rows.append(job_row(run, job, text, planned[commit]))
    return rows


def read_history(path: Path) -> list[dict[str, str]]:
    """runs.csv's rows at `path`, none where it isn't."""
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_history(folder: Path, out: Path) -> None:
    """Rewrite `out`'s runs.csv and report.html, whole, from the runs in `folder`, keeping the
    rows runs.csv held of each run `folder` no longer holds."""
    fresh_rows = runs_in(folder)
    fresh_runs = {row["run"] for row in fresh_rows}
    kept_rows = [row for row in read_history(out / RUNS_NAME) if row["run"] not in fresh_runs]
    rows = sorted([*kept_rows, *fresh_rows],
                  key=lambda row: (row["date"], int(row["run"]), row["configuration"],
                                   _shard_number(row["shard"])))
    out.mkdir(parents=True, exist_ok=True)
    with (out / RUNS_NAME).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, HISTORY_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (out / REPORT_NAME).write_text(history_page(rows), encoding="utf-8", newline="\n")


# The page's charts: their width, the labels' column, a job's row and the gap below the axis
# for its labels.
CHART_WIDTH, LABEL_WIDTH, ROW_HEIGHT, AXIS_HEIGHT = 760, 270, 16, 22
# The space above a chart's first mark, a text's baseline below its row's top or its tick,
# the gap between a text and what it labels, and the trend chart's height.
CHART_TOP, TEXT_DROP, TEXT_GAP, TREND_HEIGHT = 6, 11, 5, 220
# The minutes between a chart's grid lines.
GRID_MINUTES = 5
HISTORY_CSS = """\
.jobs{display:block;width:100%;max-width:760px;height:auto;margin:8px 0}
.jobs .bar{fill:var(--primary-fill);stroke:var(--axis)} .jobs .bar.stopped{fill:var(--flagged)}
.jobs .planned{stroke:var(--text);stroke-width:2}
.jobs .limit{stroke:var(--limit);stroke-width:1.5;stroke-dasharray:6 3}
.jobs .target{stroke:var(--reference);stroke-width:1.5}
.jobs .grid{stroke:var(--grid)} .jobs .trend{fill:none;stroke:var(--axis);stroke-width:1.5}
.jobs .point{fill:var(--reference)} .jobs .point.stopped{fill:var(--flagged)}
.jobs text{fill:var(--text);font-size:11px} .jobs text.tick{fill:var(--text-muted)}"""


@dataclasses.dataclass(frozen=True)
class MinuteScale:
    """A chart's minutes axis: 0 minutes drawn at `start` and `minutes` at `end`, across or
    up the chart."""

    start: float
    end: float
    minutes: float

    def at(self, minutes: float) -> float:
        return self.start + (self.end - self.start) * minutes / self.minutes

    def lines(self) -> Iterator[tuple[float, str]]:
        """The minutes of each line the axis draws, and its class: the grid, the target and
        the limit."""
        for minutes in range(0, int(self.minutes) + 1, GRID_MINUTES):
            yield minutes, "grid"
        yield MOST_JOB_MINUTES, "target"
        yield LIMIT_MINUTES, "limit"


def _longest_minutes(rows: list[dict[str, str]]) -> float:
    """The minutes every chart's axis runs to: past the limit, and past the longest job."""
    longest = float(LIMIT_MINUTES + GRID_MINUTES)
    for row in rows:
        for column in ("wall_minutes", "planned_minutes"):
            minutes = _number_or_none(row[column])
            if minutes is not None:
                longest = max(longest, minutes)
    return GRID_MINUTES * math.ceil(longest / GRID_MINUTES)


def _svg(marks: list[str], height: float) -> str:
    return (f'<svg class="jobs" role="img" viewBox="0 0 {CHART_WIDTH} {height}" '
            f'width="{CHART_WIDTH}" height="{height}">{"".join(marks)}</svg>')


def _run_chart(jobs: list[dict[str, str]], longest: float) -> str:
    """One run's jobs as bars of their minutes, each with a tick at its planned minutes,
    against the target and the limit."""
    from eda_helper import page, text

    across = MinuteScale(LABEL_WIDTH, CHART_WIDTH - 60, longest)
    bottom = CHART_TOP + ROW_HEIGHT * len(jobs)
    marks = []
    for minutes, kind in across.lines():
        x = across.at(minutes)
        marks.append(f'<line class="{kind}" x1="{x:.1f}" y1="2" x2="{x:.1f}" y2="{bottom}"/>')
        if kind == "grid":
            marks.append(f'<text class="tick" x="{x:.1f}" y="{bottom + TEXT_DROP + 3}" '
                         f'text-anchor="middle">{minutes}</text>')
    for at, row in enumerate(jobs):
        top = CHART_TOP + ROW_HEIGHT * at
        label = row["configuration"]
        if row["shard"]:
            label = f"{label}, shard {row['shard']}"
        marks.append(f'<text x="{across.start - TEXT_GAP}" y="{top + TEXT_DROP}" '
                     f'text-anchor="end">{page.escaped_text(label)}</text>')
        wall = _number_or_none(row["wall_minutes"])
        if wall is not None:
            end = across.at(wall)
            kind = "bar stopped" if row["conclusion"] == STOPPED else "bar"
            said = f"{text.duration_text(wall, 'minute')}, {row['conclusion']}"
            marks.append(f'<rect class="{kind}" x="{across.start}" y="{top + 2}" '
                         f'width="{end - across.start:.1f}" height="{ROW_HEIGHT - 4}"/>'
                         f'<text x="{end + TEXT_GAP:.1f}" y="{top + TEXT_DROP}">'
                         f"{page.escaped_text(said)}</text>")
        planned = _number_or_none(row["planned_minutes"])
        if planned is not None:
            x = across.at(planned)
            marks.append(f'<line class="planned" x1="{x:.1f}" y1="{top + 1}" x2="{x:.1f}" '
                         f'y2="{top + ROW_HEIGHT - 1}"/>')
    return _svg(marks, bottom + AXIS_HEIGHT)


def _slowest_job(jobs: list[dict[str, str]]) -> tuple[float, str]:
    """The minutes and conclusion of the longest of a run's `jobs`; 0 minutes where none
    holds its minutes."""
    slowest = (0.0, "")
    for row in jobs:
        wall = _number_or_none(row["wall_minutes"])
        if wall is not None and wall > slowest[0]:
            slowest = (wall, row["conclusion"])
    return slowest


def _date_of(jobs: list[dict[str, str]]) -> str:
    """The day a run's `jobs` ran."""
    return jobs[0]["date"][:10]


def _trend_chart(runs: list[tuple[str, list[dict[str, str]]]], longest: float) -> str:
    """The slowest job of each run, oldest first, against the target and the limit."""
    left, right = 40, CHART_WIDTH - 20
    bottom = CHART_TOP + TREND_HEIGHT
    up = MinuteScale(bottom, CHART_TOP, longest)
    marks = []
    for minutes, kind in up.lines():
        y = up.at(minutes)
        marks.append(f'<line class="{kind}" x1="{left}" y1="{y:.1f}" x2="{right}" '
                     f'y2="{y:.1f}"/>')
        if kind == "grid":
            marks.append(f'<text class="tick" x="{left - TEXT_GAP}" y="{y + 4:.1f}" '
                         f'text-anchor="end">{minutes}</text>')
    step = (right - left) / max(len(runs) - 1, 1)
    points = []
    for at, (_, jobs) in enumerate(runs):
        wall, conclusion = _slowest_job(jobs)
        x, y = left + step * at, up.at(wall)
        points.append(f"{x:.1f},{y:.1f}")
        kind = "point stopped" if conclusion == STOPPED else "point"
        marks.append(f'<circle class="{kind}" cx="{x:.1f}" cy="{y:.1f}" r="3"/>')
    if runs:
        marks.insert(0, f'<polyline class="trend" points="{" ".join(points)}"/>')
        for at in sorted({0, len(runs) - 1}):
            marks.append(f'<text class="tick" x="{left + step * at:.1f}" '
                         f'y="{bottom + TEXT_DROP + 5}" text-anchor="middle">'
                         f"{_date_of(runs[at][1])}</text>")
    return _svg(marks, bottom + AXIS_HEIGHT + 4)


def _run_charts(runs: list[tuple[str, list[dict[str, str]]]], longest: float) -> str:
    """Each run's jobs as one captioned chart, newest first."""
    from eda_helper import page

    charts = []
    for run, jobs in reversed(runs):
        stopped = sum(row["conclusion"] == STOPPED for row in jobs)
        caption = (f"Run {run}, {jobs[0]['date'][:16].replace('T', ' ')} UTC, commit "
                   f"{jobs[0]['commit'][:7]}: {len(jobs)} jobs, {stopped} {STOPPED}")
        charts.append(f'<figure><figcaption>{page.escaped_text(caption)}</figcaption>'
                      f"{_run_chart(jobs, longest)}</figure>")
    return "".join(charts)


def _holders_table(rows: list[dict[str, str]]) -> str:
    """The table of each shard's slowest files, with how many jobs each held and the longest
    walk wait among them."""
    import pandas as pd

    from eda_helper import page

    waits_by_shard_and_file: dict[tuple[str, str], list[float]] = defaultdict(list)
    for row in rows:
        if row["slowest_file"]:
            wait = _number_or_none(row["walk_wait"])
            if wait is None:
                wait = 0.0
            waits_by_shard_and_file[row["shard"], row["slowest_file"]].append(wait)
    holders = []
    for (shard, name), waits in sorted(waits_by_shard_and_file.items(), key=lambda item: (
            _shard_number(item[0][0]), -len(item[1]), item[0][1])):
        shown_shard = shard
        if not shard:
            shown_shard = "none"
        holders.append([shown_shard, name, len(waits), max(waits)])
    return page.data_table(pd.DataFrame(
        holders, columns=["Shard", "Slowest file", "Jobs", "Longest walk wait (s)"]))


def _every_job_table(rows: list[dict[str, str]]) -> str:
    """runs.csv's every row as a table, its number columns read as numbers."""
    import pandas as pd

    from eda_helper import page

    every_row = pd.DataFrame(rows, columns=list(HISTORY_COLUMNS))
    for column in ("shard", "wall_minutes", "planned_minutes", "walk_wait"):
        every_row[column] = pd.to_numeric(every_row[column].replace("", math.nan))
    return page.data_table(every_row)


def history_page(rows: list[dict[str, str]]) -> str:
    """report.html, drawn from runs.csv's `rows` alone: each run's jobs against the limit and
    the target, planned beside actual; the slowest job's trend across runs; and the files and
    walk waits holding each shard longest."""
    from eda_helper import page

    longest = _longest_minutes(rows)
    by_run: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_run[row["run"]].append(row)
    runs = sorted(by_run.items(), key=lambda item: (item[1][0]["date"], int(item[0])))
    chart_key = ("<p class=\"muted\">Minutes from each job's start to its end. The solid "
                 f"line is the {MOST_JOB_MINUTES}-minute target a plan keeps each job to, the "
                 f"dashed one the {LIMIT_MINUTES}-minute limit GitHub stops a job at; a job "
                 "stopped there is drawn in orange, and the dark tick on a bar is the minutes "
                 "the plan at that commit's seconds gave its shard.</p>")
    holders_key = ("<p class=\"muted\">Each job's slowest file, by its tests' seconds, "
                   "counted by shard; the walk wait is the longest set-up in those jobs, a "
                   "file's first test waiting for the walks it reads.</p>")
    sections = [
        page.ArticleSection(anchor="trend", label="The slowest job of each run",
                            finding=f"{chart_key}{_trend_chart(runs, longest)}"),
        page.ArticleSection(anchor="runs", label="Each run's jobs",
                            finding=_run_charts(runs, longest)),
        page.ArticleSection(anchor="holders", label="What holds each shard longest",
                            finding=f"{holders_key}{_holders_table(rows)}"),
        page.ArticleSection(anchor="every-job", label="Every job",
                            finding=page.collapsed(f"runs.csv's {len(rows)} rows",
                                                   _every_job_table(rows))),
    ]
    dates = ""
    if runs:
        dates = f"{_date_of(runs[0][1])} to {_date_of(runs[-1][1])}"
    body = ("<header><h1>CI's run history</h1><p class=\"muted\">"
            f"{len(runs)} runs of dev's CI, {page.escaped_text(dates)}, from "
            "tools/run_tests.py history.</p></header>\n<main>"
            f"{page.article(sections)}</main>")
    return page.page("CI's run history", body, [HISTORY_CSS], [])
