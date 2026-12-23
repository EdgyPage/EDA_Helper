"""The byte check: the gate a speed-up passes. Build the same small runs at two commits and
compare their Report folders and Data packets file by file.

    .venv/Scripts/python tools/byte_check.py check BEFORE [AFTER]

builds each commit (AFTER is HEAD unless given) in a git worktree of its own, at once, then
compares them and writes the result to .scratch/byte-check/<before>-<after>.md, where a
ticket can cite it; it exits 1 when they differ. The runs are the seven Workflows on the
example Study's small walks (tests/toolbox/explore_walks.py): prepare on the small example,
explore fitting SMALL_SUITE, explore again with the guided search on, fitting SEARCHED_SUITE,
then describe, periods, experiment, forecast and effects as the full walks run them
(ORDERS_RUNS), each gone to its end. A build holds one folder per Workflow, each holding its
runs' Report folders and Data packets:

    .venv/Scripts/python tools/byte_check.py build COMMIT FOLDER
    .venv/Scripts/python tools/byte_check.py compare BEFORE_FOLDER AFTER_FOLDER

build makes one commit's runs into the new FOLDER; compare compares two builds and prints the
result. Before comparing, each file has its per-run noise taken out, as NOISE names it, and
nothing else: a rounding, a reordering or any other number that changed is a difference. The
builds run together, so a date a run stamps (a Decision's, a confirmation
opening's) is the same day in both unless they straddle midnight. The times and hashes are
taken out wherever they stand, so a value in the data written as a time to the second or as
a 64-character hex string is out too: the example Study's raw data holds days, never
times to the second, and no such string.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from export_main import git, run_in_fresh_python

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / ".scratch" / "byte-check"
# The folder a walk imports its walks from, beside pyproject.toml's pythonpath.
WALKS_FOLDER = "tests/toolbox"
EXCERPT_CHARACTERS = 80
# The searched explore run: a straight-line model of each Target, the nearest neighbours and one
# tree ensemble, at a budget that buys each several candidates.
SEARCHED_SUITE = ["baseline", "ols", "logit", "ordered_logit", "knn", "gradient_boosting"]
SEARCHED_BUDGET = "4 minutes"
SEARCHED_SLUG = "searched"

TIME = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?"
NUMBER = r"-?\d+(?:\.\d+)?(?:e[-+]?\d+)?"
# What stands between two cells of a Run summary's line: a CSV comma or quote, an HTML table
# cell's tags, or a JSON key.
BETWEEN = r'(?:</td><td[^>]*>|"[a-z_]+":|[",\s])+?'


@dataclass(frozen=True, kw_only=True)
class Noise:
    """One kind of per-run noise: what differs between two runs of the same code, and why."""

    name: str
    reason: str
    pattern: re.Pattern[str]
    replacement: str | Callable[[re.Match[str]], str]


def _overview_with_total_as_padding(match: re.Match[str]) -> str:
    """Move the total's width into the padding so a change to their sum still shows."""
    notice = match.expand(r"\1<bytes>\3")
    padding = " " * len(match[2])
    return f"{notice}{padding}"


# Applied in this order, each to every line of every text file and to each file's path.
NOISE = (
    Noise(name="Report folder name",
          reason="Each publication writes its Report into a folder with a random name, which "
                 "its path, its pages' links and its publication.json hold.",
          pattern=re.compile(r"report-[a-z0-9_]{8}\b"), replacement="report-<name>"),
    Noise(name="start and end times",
          reason="Each step stamps the time it started and ended, to the second.",
          pattern=re.compile(TIME), replacement="<time>"),
    Noise(name="Run summary seconds and memory",
          reason="The Run summary's line gives each step's elapsed seconds and peak memory "
                 "just after its start and end times, as a CSV row or a table row.",
          pattern=re.compile(rf"(<time>{BETWEEN}<time>{BETWEEN}){NUMBER}({BETWEEN}){NUMBER}"),
          replacement=r"\1<seconds>\2<memory>"),
    Noise(name="seconds",
          reason="Elapsed seconds, saved under a key or written in the Report generation's "
                 "paragraph, the time the steps took in all, the time the Run plan's "
                 "estimate says its counted steps took, and the rate the Dashboard reads "
                 "from them, are measured each run.",
          pattern=re.compile(rf'("(?:seconds|graph_seconds|assembly_seconds|'
                             rf'verification_seconds|seconds_per_operation)": ){NUMBER}|'
                             rf"((?:Graph|Assembly|Verification) seconds )(?:below )?{NUMBER}|"
                             rf"(The steps took ){NUMBER} (?:seconds?|minutes?|hours?)|"
                             rf"(Earlier sittings also spent ){NUMBER} "
                             rf"(?:seconds?|minutes?|hours?)|"
                             rf"(for the steps it could count, which took ){NUMBER} "
                             rf"(?:seconds?|minutes?|hours?)"),
          replacement=r"\1\2\3\4\5<seconds>"),
    Noise(name="memory",
          reason="A step's peak memory, in MiB, is measured each run.",
          pattern=re.compile(rf'("memory_peak_mib": ){NUMBER}'),
          replacement=r"\1<memory>"),
    Noise(name="overview total and padding",
          reason="The overview reserves 32 characters for its measured MiB total and the "
                 "spaces after the notice. Count them together before replacing other sizes.",
          pattern=re.compile(rf'(<p class="notice">HTML pages total )({NUMBER})'
                             r"( MiB\. Check the file size limit before sharing "
                             r"the Report\.</p>)"),
          replacement=_overview_with_total_as_padding),
    Noise(name="sizes of the noise",
          reason="The Report's page and packet sizes, in bytes, count the characters of the "
                 "seconds and memory above, whose lengths differ run to run.",
          pattern=re.compile(r'("(?:html_bytes|largest_page_bytes|packet_bytes)": )\d+|'
                             r"((?:HTML bytes|Largest page bytes|Packet bytes) )[\d,]+|"
                             rf"(HTML pages total ){NUMBER}( MiB)"),
          replacement=r"\1\2\3<bytes>\4"),
    Noise(name="Report generation padding",
          reason="The Report generation's paragraph is padded with spaces to a fixed size, so "
                 "the padding is as long as the seconds and sizes above leave it.",
          pattern=re.compile(r'(<p class="generation-metrics">.*?</p>) *'),
          replacement=r"\1"),
    Noise(name="hashes",
          reason="SHA-256 hashes and fingerprints of files and pages that hold the noise "
                 "above differ with it; the files they hash are compared themselves.",
          pattern=re.compile(r"\b[0-9a-f]{64}\b"), replacement="<hash>"),
)


@dataclass(frozen=True, kw_only=True)
class Difference:
    """A file that differs: its Workflow, its path in the build, and its first differing
    line, counted from 1, before and after, with the noise out. A file on one side only, or a
    binary file, differs whole: its line is 0."""

    workflow: str
    path: str
    line: int
    before: str
    after: str


@dataclass(frozen=True, kw_only=True)
class Comparison:
    """How many files were compared, and those that differ, sorted by Workflow."""

    files: int
    differences: list[Difference]

    @property
    def passed(self) -> bool:
        return not self.differences


def without_noise(text: str) -> str:
    """`text` with every kind of NOISE replaced by its name."""
    for noise in NOISE:
        text = noise.pattern.sub(noise.replacement, text)
    return text


# Files that are a run's own record of its time and memory, left out whole: their numbers, and
# the order and choice of what they show (the longest lines, the step at the peak), are
# measured each run, so no pattern takes the noise out and leaves the rest to compare.
PER_RUN_FILES = {
    "how_this_run_ran.html": "The Topic How this run ran shows the run's times, shares, "
                             "longest lines and memory peak, measured each run.",
    "run-step-times.csv": "The data of How this run ran's graph: each step's seconds.",
    "run-step-times.svg": "How this run ran's graph of each step's seconds.",
}


def _files_by_path(build: Path) -> dict[str, Path]:
    """Each file in `build`, by its path from `build` with the noise out, but those
    PER_RUN_FILES names."""
    return {without_noise(file.relative_to(build).as_posix()): file
            for file in sorted(build.rglob("*"))
            if file.is_file() and file.name not in PER_RUN_FILES}


def _text_of(file: Path) -> str | None:
    """The file's text with the noise out, or None for a binary file."""
    try:
        return without_noise(file.read_bytes().decode("utf-8"))
    except UnicodeDecodeError:
        return None


def _difference(workflow: str, path: str, before: Path | None, after: Path | None
                ) -> Difference | None:
    """How the file at `path` differs between `before` and `after`, either of them missing,
    or None when they are the same once the noise is out."""
    if before is None or after is None:
        return Difference(workflow=workflow, path=path, line=0,
                          before="(no file)" if before is None else "(the file)",
                          after="(no file)" if after is None else "(the file)")
    if before.read_bytes() == after.read_bytes():
        return None
    before_text, after_text = _text_of(before), _text_of(after)
    if before_text is None or after_text is None:
        return Difference(workflow=workflow, path=path, line=0, before="(binary file)",
                          after="(binary file, changed)")
    if before_text == after_text:
        return None
    # Lines keep their endings, so a changed ending is a difference too, shown without them.
    before_lines = before_text.splitlines(keepends=True)
    after_lines = after_text.splitlines(keepends=True)
    line = _first_difference(before_lines, after_lines)
    return Difference(workflow=workflow, path=path, line=line + 1,
                      before=_line_shown(before_lines, line),
                      after=_line_shown(after_lines, line))


def _first_difference(before: Sequence[str], after: Sequence[str]) -> int:
    """Where `before` and `after` first differ, counted from 0, or the shorter one's length
    where one starts the other."""
    for place, (old, new) in enumerate(zip(before, after)):
        if old != new:
            return place
    return min(len(before), len(after))


def _line_shown(lines: list[str], line: int) -> str:
    """The line at `line`, counted from 0, without its ending, or "" past the file's end."""
    return lines[line].rstrip("\r\n") if line < len(lines) else ""


def compare(before: Path, after: Path) -> Comparison:
    """Compare the builds in the folders `before` and `after` file by file, each file's path
    and text with the noise out, in order of path, so by Workflow. A difference names the
    file's path in `after`, or in `before` where `after` has none."""
    before_files, after_files = _files_by_path(before), _files_by_path(after)
    differences = []
    paths = sorted(before_files.keys() | after_files.keys())
    for path in paths:
        shown = (after_files[path].relative_to(after) if path in after_files
                 else before_files[path].relative_to(before)).as_posix()
        difference = _difference(path.split("/")[0], shown, before_files.get(path),
                                 after_files.get(path))
        if difference is not None:
            differences.append(difference)
    return Comparison(files=len(paths), differences=differences)


def _excerpts(before: str, after: str) -> tuple[str, str]:
    """`before` and `after` cut to EXCERPT_CHARACTERS characters each side of where they
    first differ."""
    start = _first_difference(before, after)
    first, end = max(0, start - EXCERPT_CHARACTERS), start + EXCERPT_CHARACTERS
    return _excerpt(before, first, end), _excerpt(after, first, end)


def _excerpt(text: str, first: int, end: int) -> str:
    """`text` from `first` to `end`, with "..." where it goes on past either."""
    return f"{'...' if first else ''}{text[first:end]}{'...' if end < len(text) else ''}"


def _result_lines(difference: Difference) -> list[str]:
    """The result's lines for one file that differs."""
    if difference.line == 0:
        return [f"- {difference.path}, the whole file: before {difference.before}, after "
                f"{difference.after}"]
    before, after = _excerpts(difference.before, difference.after)
    return [f"- {difference.path}, line {difference.line}", f"  before: {before}",
            f"  after:  {after}"]


def result_text(comparison: Comparison) -> str:
    """The check's result: "pass", or each file that differs with its first differing line,
    by Workflow."""
    if comparison.passed:
        lines = [f"pass: {comparison.files} files are the same once per-run noise is out."]
    else:
        lines = [f"differ: {len(comparison.differences)} of {comparison.files} files differ "
                 f"once per-run noise is out."]
        workflow = None
        for difference in comparison.differences:
            if difference.workflow != workflow:
                workflow = difference.workflow
                lines.extend(["", f"{workflow}:"])
            lines.extend(_result_lines(difference))
    return "\n".join(lines) + "\n"


def walk(folder: Path) -> None:
    """Make the runs into the new `folder` with the code `build` runs this in, a commit's
    worktree: each run's Report folders, its Data packet and the files of the run folder
    itself (the Report's overview page among them), in the folder of its Workflow."""
    import explore_walks as walks
    import pytest
    from eda_helper import example as example_data

    study = Path(tempfile.mkdtemp(prefix="byte-check-study-")) / walks.STUDY
    try:
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(example_data, "QUIET_DAY_ORDERS",
                          {site: orders / 10 for site, orders in
                           example_data.QUIET_DAY_ORDERS.items()})
            walks.prepared_study(study)
        (prepared,) = study.glob("run-prepare-*")
        walks.report_rebuilt(prepared)
        # The searched run is a copy's first explore run, so its Run plan reads no finished
        # run's measured speed, which differs each time.
        searched_study = study.with_name(SEARCHED_SLUG)
        shutil.copytree(study, searched_study)
        _searched_run_walked(searched_study)
        explored = walks.explored_to_the_end(study, only=walks.SMALL_SUITE,
                                             decide=walks.keep_hypotheses_predictors)
        walks.report_rebuilt(explored.run_folder)
        for name in ("example-describe", "example-periods", "example-experiment",
                     "example-forecast", "example-effects"):
            walks.orders_run_walked(study, walks.ORDERS_RUNS[name],
                                    partial(walks.go_to_the_end, decide=walks.decide_the_dates))
        for run_folder in [*sorted(study.glob("run-*")),
                           *searched_study.glob("run-explore-*")]:
            workflow = run_folder.name.split("-")[1]
            copied = folder / workflow / run_folder.name
            for part in [*run_folder.glob("report-*"), run_folder / "packet"]:
                shutil.copytree(part, copied / part.name)
            for file in run_folder.iterdir():
                if file.is_file():
                    shutil.copyfile(file, copied / file.name)
    finally:
        shutil.rmtree(study.parent, ignore_errors=True)


def _searched_run_walked(study: Path) -> None:
    """Explore the prepared Study in `study` with the guided search on. The search's clock is
    held still, so no build warns that its search went past the budget because the machine was
    busy: the budget buys fits by count."""
    import explore_walks as walks
    import pytest
    from eda_helper import search

    run = walks.new_explore_run(study, walks.TARGETS, slug=SEARCHED_SLUG,
                                hypotheses=walks.HYPOTHESES, grouping=["site"],
                                units=walks.UNITS, costs=walks.COSTS)

    def search_on(content: dict[str, object]) -> None:
        content["suite"].update(only=SEARCHED_SUITE, search="default", budget=SEARCHED_BUDGET)

    walks.edit_run_file(run._folder, search_on)
    with walks.fewer_resamples(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(search, "perf_counter", float)
        walks.go_to_the_end(run, decide=walks.keep_hypotheses_predictors)


def build(commit: str, folder: Path) -> None:
    """Make `commit`'s runs into the new `folder`, in a worktree of its own, removed after:
    this file is copied in, so its `walk` runs on the commit's code."""
    tree = Path(tempfile.mkdtemp(prefix="byte-check-tree-")) / "tree"
    git(ROOT, "worktree", "add", "--detach", str(tree), commit)
    try:
        shutil.copyfile(__file__, tree / "tools" / Path(__file__).name)
        settings = tomllib.loads((tree / "pyproject.toml").read_text(encoding="utf-8"))
        walk_path = [*settings["tool"]["pytest"]["ini_options"]["pythonpath"], WALKS_FOLDER]
        process = run_in_fresh_python(
            tree, f"sys.path[1:1] = {walk_path!r}; from pathlib import Path; "
                  f"from tools.byte_check import walk; walk(Path({str(folder.resolve())!r}))")
        if process.returncode != 0:
            raise ValueError(f"The build of {commit} failed:\n{process.stderr[-4000:]}")
    finally:
        git(ROOT, "worktree", "remove", "--force", str(tree))
        shutil.rmtree(tree.parent, ignore_errors=True)


def write_byte_check(before: str, after: str) -> tuple[Comparison, Path]:
    """Build `before` and `after` at once, compare them, and write the result where a ticket
    can cite it; return the comparison and the result's path."""
    commits = [git(ROOT, "rev-parse", "--short", commit) for commit in (before, after)]
    builds = Path(tempfile.mkdtemp(prefix="byte-check-"))
    try:
        folders = [builds / side for side in ("before", "after")]
        with ThreadPoolExecutor(max_workers=2) as pool:
            for made in [pool.submit(build, commit, folder)
                         for commit, folder in zip(commits, folders)]:
                made.result()
        comparison = compare(*folders)
    finally:
        shutil.rmtree(builds, ignore_errors=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    result = RESULTS / f"{commits[0]}-{commits[1]}.md"
    result.write_text(f"# The byte check: {commits[0]} against {commits[1]}\n\n"
                      f"{result_text(comparison)}", encoding="utf-8", newline="\n")
    return comparison, result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    checking = commands.add_parser("check")
    checking.add_argument("before")
    checking.add_argument("after", nargs="?", default="HEAD")
    building = commands.add_parser("build")
    building.add_argument("commit")
    building.add_argument("folder", type=Path)
    comparing = commands.add_parser("compare")
    comparing.add_argument("before", type=Path)
    comparing.add_argument("after", type=Path)
    args = parser.parse_args()
    sys.stdout.reconfigure(errors="replace")
    if args.command == "check":
        comparison, result = write_byte_check(args.before, args.after)
        print(result.read_text(encoding="utf-8"))
        return 0 if comparison.passed else 1
    if args.command == "build":
        build(args.commit, args.folder)
        return 0
    comparison = compare(args.before, args.after)
    print(result_text(comparison))
    return 0 if comparison.passed else 1


if __name__ == "__main__":
    sys.exit(main())
