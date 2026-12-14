"""The test runner (`tools/run_tests.py`): its three levels, each holding the one before it;
`near`'s files picked by the import graph from the changed files, with the registry's tests for
the Toolbox's non-Python files; and CI's shards, each test file whole in one shard, the files
that read the same walk in one shard together, balanced by CI's own times and guarded at 15
minutes a job.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path

import pytest

import conftest
import run_tests
import test_registry
import toolbox_registry
from run_tests import Group, Measured

ROOT = run_tests.ROOT
WORKFLOW = ROOT / ".github" / "workflows" / "dev.yml"
TOOLBOX = ROOT / toolbox_registry.FOLDER
sys.path.insert(0, str(ROOT / ".claude" / "hooks"))

from drift_list import git  # noqa: E402  (.claude/hooks, put on the path above)


def group(name: str, own: float, *, walk: float = 0.0) -> Group:
    """A group of the one file `name`, its own seconds `own`, waiting `walk` for its walks."""
    return Group(files=[name], walk=walk, own={name: own}, waits={name: walk})


def readers(files: list[str]) -> dict[str, frozenset[str]]:
    """Each of `files` that reads a walk, with the walks it reads."""
    return {name: walks for name, walks in run_tests.walks_read(files).items() if walks}


# --- the walks each file reads --------------------------------------------------------------


def test_each_file_reads_only_registered_walks_and_every_walk_has_a_reader() -> None:
    walks = run_tests.walks_read(run_tests.test_files())
    assert set().union(*walks.values()) == set(test_registry.WALKS)


def test_the_repo_s_files_that_read_the_full_example_s_walk_go_to_one_shard() -> None:
    files = run_tests.test_files()
    walks = run_tests.walks_read(files)
    full_readers = [name for name in files if "explored-example" in walks[name]]
    assert {"tests/toolbox/test_report_explore_fills.py",
            "tests/toolbox/test_report_explore_narrowed.py",
            "tests/toolbox/test_steps_explore_best_run.py"} <= set(full_readers)
    assert "narrowed-example" in walks["tests/toolbox/test_report_explore_narrowed.py"]
    assert "compared-small-example" in walks["tests/toolbox/test_comparing_runs_paired.py"]
    plan = run_tests.repo_plan(files, run_tests.shard_count())
    assert len({plan.shard[name] for name in full_readers}) == 1


# --- the shards -----------------------------------------------------------------------------


def test_each_file_goes_to_exactly_one_shard_and_every_shard_gets_one() -> None:
    files = run_tests.test_files()
    count = run_tests.shard_count()
    plan = run_tests.repo_plan(files, count)
    assert sorted(plan.shard) == files
    assert set(plan.shard.values()) == set(range(1, count + 1))
    assert sorted(plan.order()) == files


def test_two_files_that_share_a_walk_always_get_one_shard() -> None:
    walks = {"test_fills.py": frozenset({"explored", "prepared"}),
             "test_narrowed.py": frozenset({"narrowed", "explored", "prepared"}),
             "test_small.py": frozenset({"explored-small", "prepared-small"}),
             "test_plain.py": frozenset()}
    # Alone, fills and narrowed are the two slowest files and would go to two shards.
    times = Measured(own={"test_fills.py": 100.0, "test_narrowed.py": 100.0,
                          "test_small.py": 60.0, "test_plain.py": 60.0},
                     walk={"test_fills.py": 30.0, "test_narrowed.py": 50.0})
    groups = run_tests.timed_groups(times, walks)
    assert [held.files for held in groups] == [
        ["test_fills.py", "test_narrowed.py"], ["test_plain.py"], ["test_small.py"]]
    # The walks count once, as the longest wait: 50 + 100 + 100.
    assert groups[0].seconds == 250.0
    for count in (2, 3, 4):
        plan = run_tests.plan_of(groups, count)
        assert plan.shard["test_fills.py"] == plan.shard["test_narrowed.py"]


def test_a_walk_reader_with_no_measured_wait_waits_as_long_as_one_reading_the_same_walks(
        ) -> None:
    walks = {"a.py": frozenset({"w"}), "b.py": frozenset({"w"}),
             "c.py": frozenset({"w", "v"}), "d.py": frozenset({"v", "w"})}
    times = Measured(own=dict.fromkeys(walks, 1.0), walk={"a.py": 40.0, "c.py": 90.0})
    (held,) = run_tests.timed_groups(times, walks)
    assert held.waits == {"a.py": 40.0, "b.py": 40.0, "c.py": 90.0, "d.py": 90.0}


def test_the_shards_do_not_depend_on_the_order_the_groups_come_in() -> None:
    groups = [group("a.py", 500.0), group("b.py", 500.0), group("c.py", 300.0),
              group("d.py", 100.0)]
    assert (run_tests.plan_of(groups, 2).shard
            == run_tests.plan_of(list(reversed(groups)), 2).shard)


def test_the_slowest_groups_go_first_each_to_the_shard_quickest_with_it() -> None:
    groups = [group("a.py", 1000.0), group("b.py", 700.0), group("c.py", 400.0)]
    assert run_tests.plan_of(groups, 2).shard == {"a.py": 1, "b.py": 2, "c.py": 2}
    # One slow file holds shard 1 up: the rest fit on shard 2's workers well within it.
    quick = [group(f"{at}.py", 200.0) for at in range(8)]
    plan = run_tests.plan_of([group("slow.py", 1000.0), *quick], 2)
    assert plan.shard == {"slow.py": 1} | {held.files[0]: 2 for held in quick}


def test_a_job_takes_its_workers_share_or_its_slowest_file_with_its_wait() -> None:
    start = run_tests.JOB_START_MINUTES
    many = [group(f"{at}.py", 600.0) for at in range(run_tests.WORKERS * 2)]
    assert run_tests.job_minutes(many) == pytest.approx(start + 20.0)
    one = [group("slow.py", 900.0, walk=300.0), group("quick.py", 60.0)]
    assert run_tests.job_minutes(one) == pytest.approx(start + 20.0)


def test_a_job_starts_the_file_holding_its_worker_longest_first() -> None:
    plan = run_tests.plan_of([group("a.py", 100.0), group("b.py", 50.0, walk=200.0),
                              group("c.py", 100.0)], 1)
    assert plan.order() == ["b.py", "a.py", "c.py"]


class Worker:
    """A pytest-xdist worker as its scheduler sees it, keeping the tests it is sent."""

    def __init__(self, name: str, collection: list[str]) -> None:
        self.gateway = argparse.Namespace(id=name)
        self.collection = collection
        self.shutting_down = False
        self.sent: list[str] = []

    def send_runtest_some(self, indices: list[int]) -> None:
        self.sent += [self.collection[at] for at in indices]

    def shutdown(self) -> None:
        self.shutting_down = True


def test_a_shard_hands_its_files_out_in_order_and_one_waiting_on_its_first_test_the_quickest(
        ) -> None:
    # The shard's order, the slowest first: one test waiting on its walks, then the rest.
    collection = ["walk.py::a", *(f"big.py::{at}" for at in "abcde"),
                  *(f"mid.py::{at}" for at in "abc"), "quick.py::a"]
    config = argparse.Namespace(option=argparse.Namespace(loadscopereorder=True),
                                getvalue={"tx": ["2*popen"]}.get)
    scheduler = conftest.ShardScheduling(config)
    first, second = Worker("gw0", collection), Worker("gw1", collection)
    for worker in (first, second):
        scheduler.add_node(worker)
        scheduler.add_node_collection(worker, collection)
    scheduler.schedule()
    # loadscope would start big.py, its most tests, first, and give walk.py's worker mid.py.
    assert first.sent == ["walk.py::a", "quick.py::a"]
    assert second.sent == [f"big.py::{at}" for at in "abcde"]
    for at in range(3):
        scheduler.mark_test_complete(second, collection.index(f"big.py::{'abc'[at]}"))
    assert second.sent[5:] == [f"mid.py::{at}" for at in "abc"]


def test_a_file_with_no_measured_time_counts_as_the_median_file() -> None:
    walks = dict.fromkeys(["a.py", "b.py", "c.py", "new.py"], frozenset())
    times = Measured(own={"a.py": 9.0, "b.py": 1.0, "c.py": 2.0}, walk={})
    groups = {held.files[0]: held for held in run_tests.timed_groups(times, walks)}
    assert groups["new.py"].own == {"new.py": 2.0}


def test_the_plan_prints_each_shard_s_estimate_and_files(
        capsys: pytest.CaptureFixture[str]) -> None:
    assert run_tests.main(["plan", "2"]) == 0
    shards = re.findall(r"^shard (\d): about [\d.]+ min on CI", capsys.readouterr().out,
                        re.MULTILINE)
    assert shards == ["1", "2"]


# --- the 15-minute guard --------------------------------------------------------------------


def test_the_guard_passes_a_plan_whose_slowest_job_fits_in_15_minutes() -> None:
    plan = run_tests.plan_of([group(f"{at}.py", 200.0) for at in range(8)], 2)
    assert run_tests.slow_plan_message(plan) == ""


def test_the_guard_fails_a_plan_whose_slowest_job_passes_15_minutes_saying_to_raise_the_count(
        ) -> None:
    # One job: its start, then 4,800 worker-seconds on 4 workers, 21.5 minutes.
    plan = run_tests.plan_of([group(f"{at}.py", 600.0) for at in range(8)], 1)
    message = run_tests.slow_plan_message(plan)
    assert "15" in message and "raise" in message and ".github/workflows/dev.yml" in message


@pytest.mark.xfail(strict=True, reason=(
    "Today one file, test_report_explore_searched.py, takes about 19.5 minutes alone on its "
    "job: 05 (one full walk per Workflow) takes its walk out and 03 sets dev.yml's count to "
    "what the guard asks for. Drop this mark when it passes."))
def test_the_repo_s_shards_at_dev_yml_s_count_each_fit_in_15_minutes() -> None:
    plan = run_tests.repo_plan(run_tests.test_files(), run_tests.shard_count())
    assert run_tests.slow_plan_message(plan) == ""


def test_ci_runs_each_shard_as_a_job_of_its_own_listing_every_test_s_time() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    count = run_tests.shard_count()
    (shards,) = re.findall(r"^\s*shard: \[([^\]]*)\]", text, re.MULTILINE)
    assert [int(shard) for shard in shards.split(",")] == list(range(1, count + 1))
    assert f"--shard ${{{{ matrix.shard }}}}/{count} --durations=0" in text


# --- CI's times -----------------------------------------------------------------------------


# Two jobs' `--durations=0` lines as CI's log shows them, each after its time stamp.
LOG_ONE = """\
2026-12-10T07:01:31.92Z 510.53s setup    tests/toolbox/test_fills.py::test_one
2026-12-10T07:01:31.92Z 12.10s call     tests/toolbox/test_fills.py::test_one
2026-12-10T07:01:31.92Z 3.00s setup    tests/toolbox/test_fills.py::test_two[x]
2026-12-10T07:01:31.92Z 2.00s call     tests/toolbox/test_fills.py::test_two[x]
2026-12-10T07:01:31.92Z 0.50s teardown tests/toolbox/test_fills.py::test_two[x]
2026-12-10T07:01:31.92Z 40.00s setup    tests/repo/test_readme.py::test_tutorial
2026-12-10T07:01:31.92Z 4.20s call     tests/repo/test_readme.py::test_tutorial
2026-12-10T07:01:31.92Z 3268 passed, 1 skipped in 583.77s (0:09:43)
"""
LOG_TWO = """\
2026-12-10T07:06:54.52Z 600.00s setup    tests/toolbox/test_fills.py::test_one
2026-12-10T07:06:54.52Z 10.00s call     tests/toolbox/test_fills.py::test_one
"""


def test_a_log_s_times_are_summed_by_file_a_walk_reader_s_longest_set_up_its_walk() -> None:
    walks = {"tests/toolbox/test_fills.py": frozenset({"explored"}),
             "tests/repo/test_readme.py": frozenset()}
    one = run_tests.seconds_in(LOG_ONE, walks)
    assert one.own == pytest.approx({"tests/toolbox/test_fills.py": 17.6,
                                     "tests/repo/test_readme.py": 44.2})
    assert one.walk == {"tests/toolbox/test_fills.py": 510.53}


def test_the_most_any_log_gives_is_kept_and_a_file_no_log_reached_keeps_its_time() -> None:
    walks = {"tests/toolbox/test_fills.py": frozenset({"explored"}),
             "tests/repo/test_readme.py": frozenset(),
             "tests/toolbox/test_memory_budget.py": frozenset()}
    before = Measured(own={"tests/toolbox/test_fills.py": 900.0,
                           "tests/toolbox/test_memory_budget.py": 120.0,
                           "tests/toolbox/test_gone.py": 5.0},
                      walk={"tests/toolbox/test_fills.py": 1.0})
    times = run_tests.measured_from([LOG_ONE, LOG_TWO], walks, before)
    assert times.own == {"tests/repo/test_readme.py": 44.2,
                         "tests/toolbox/test_fills.py": 17.6,
                         "tests/toolbox/test_memory_budget.py": 120.0}
    assert times.walk == {"tests/toolbox/test_fills.py": 600.0}


def test_measure_writes_the_seconds_file_from_a_log(tmp_path: Path,
                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    seconds = tmp_path / "file_seconds.json"
    monkeypatch.setattr(run_tests, "SECONDS_FILE", seconds)
    log = tmp_path / "job.log"
    log.write_text(LOG_ONE, encoding="utf-8")
    assert run_tests.main(["measure", str(log)]) == 0
    held = json.loads(seconds.read_text(encoding="utf-8"))
    # The log's other file isn't one the repo holds, so only test_readme.py is kept.
    assert held == {"own": {"tests/repo/test_readme.py": 44.2}, "walk": {}}


# --- the levels -----------------------------------------------------------------------------


def test_each_level_holds_the_one_before_it_and_full_runs_every_test_file() -> None:
    changed = ["eda_helper/segments.py", "eda_helper/rules.json"]
    near = set(run_tests.files_at("near", changed))
    standard = set(run_tests.files_at("standard", changed))
    full = run_tests.files_at("full", changed)
    assert near and near <= standard <= set(full)
    assert full == run_tests.test_files()


def test_near_runs_no_walk_and_standard_no_full_size_walk_or_slow_file() -> None:
    files = run_tests.test_files()
    walks = run_tests.walks_read(files)
    small = test_registry.walks_in("standard")
    near = set(run_tests.files_at("near", ["eda_helper/run.py"]))
    standard = set(run_tests.files_at("standard"))
    assert not {name for name in near if walks[name]}
    assert not {name for name in standard if walks[name] - small}
    assert not standard & set(test_registry.LEFT_OUT_OF_STANDARD_FILES)
    # The small-example walks stay in.
    assert {name for name in files if walks[name] and walks[name] <= small} <= standard
    assert "tests/toolbox/test_comparing_runs_paired.py" in standard


def test_each_level_s_pytest_arguments_run_its_files_standard_without_the_slow_marks() -> None:
    changed = ["eda_helper/version.txt"]
    near = run_tests.pytest_arguments("near", changed)
    assert set(run_tests.files_at("near", changed)) <= set(near)
    standard = run_tests.pytest_arguments("standard")
    marks = standard[standard.index("-m") + 1]
    assert all(f"not {mark}" in marks for mark in test_registry.LEFT_OUT_OF_STANDARD_MARKS)
    assert not set(standard) & set(test_registry.LEFT_OUT_OF_STANDARD_FILES)
    full = run_tests.pytest_arguments("full")
    assert "--full" in full and "-m" not in full


def test_near_takes_the_registry_s_tests_of_a_changed_non_python_file_and_the_cheap_checks(
        ) -> None:
    for name, tests in test_registry.NON_PYTHON_TESTS.items():
        picked = run_tests.near_files([f"eda_helper/{name}"])
        assert set(tests) - set(readers(list(tests))) <= set(picked), name
    cheap = set(run_tests.CHEAP_CHECKS)
    assert cheap and all(name.startswith("tests/repo/") for name in cheap)
    assert cheap <= set(run_tests.near_files([]))
    assert not readers(sorted(cheap))


def test_near_takes_a_changed_test_file_and_the_files_that_import_a_changed_module() -> None:
    changed = ["tests/toolbox/test_intervals.py", "eda_helper/survival.py"]
    picked = set(run_tests.near_files(changed))
    assert {"tests/toolbox/test_intervals.py", "tests/toolbox/test_survival.py"} <= picked


def test_the_changed_files_are_the_diff_against_a_base_and_the_untracked_files(
        tmp_path: Path) -> None:
    def in_tmp(*arguments: str) -> None:
        git(tmp_path, "-c", "user.name=test", "-c", "user.email=test@example.com",
            "-c", "commit.gpgsign=false", *arguments)

    in_tmp("init", "-q")
    (tmp_path / "kept.py").write_text("a = 1\n", encoding="utf-8")
    (tmp_path / "edited.py").write_text("b = 1\n", encoding="utf-8")
    in_tmp("add", ".")
    in_tmp("commit", "-q", "--no-verify", "-m", "base")
    (tmp_path / "edited.py").write_text("b = 2\n", encoding="utf-8")
    (tmp_path / "new.py").write_text("c = 1\n", encoding="utf-8")
    assert run_tests.changed_since("HEAD", tmp_path) == ["edited.py", "new.py"]


# --- near against research 03's import graph ------------------------------------------------

# Three 0.4 build merges, each with the Toolbox and test files it changed that the repo still
# holds: 13 the detectable difference in reports, 26 Cox in explore's models, and 41 a resumed
# explore search keeping its fits.
REPLAYED_MERGES = {
    "0.4-build 13": ("eda_helper/dashboard.html", "eda_helper/report.py",
                     "eda_helper/run_plan.py", "eda_helper/segments_detectable.py",
                     "eda_helper/steps_explore_grid.py", "tests/file_seconds.json",
                     "tests/repo/test_toolbox_registry.py", "tests/toolbox/test_run_plan.py",
                     "tests/toolbox/test_segments.py",
                     "tests/toolbox/test_segments_detectable.py",
                     "tests/toolbox/test_steps_explore.py"),
    "0.4-build 26": ("eda_helper/dashboard.html", "eda_helper/guide.html",
                     "eda_helper/report_explore.py", "eda_helper/report_explore_cards.py",
                     "eda_helper/report_explore_models.py", "eda_helper/rules.json",
                     "eda_helper/steps_explore_models.py", "eda_helper/suite_models.py",
                     "tests/toolbox/test_dashboard.py",
                     "tests/toolbox/test_steps_explore_time_to_event.py",
                     "tests/toolbox/test_suite_models.py"),
    "0.4-build 41": ("eda_helper/run.py", "eda_helper/search.py",
                     "eda_helper/steps_explore_models.py", "tests/toolbox/test_end_to_end.py",
                     "tests/toolbox/test_run.py", "tests/toolbox/test_steps_explore_search.py"),
}


def toolbox_imports() -> dict[str, set[str]]:
    """Each Toolbox module, with the Toolbox modules it imports relatively."""
    modules = {path.stem for path in TOOLBOX.glob("*.py")}
    imports = {}
    for path in TOOLBOX.glob("*.py"):
        found: set[str] = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.level == 1:
                found |= ({alias.name for alias in node.names} if node.module is None
                          else {node.module.split(".")[0]})
        imports[path.stem] = found & modules
    return imports


def imports_of_a_test_module(path: Path, modules: set[str]) -> tuple[set[str], set[Path]]:
    """The Toolbox modules a test-side module imports (the package itself as `__init__`), and
    the test-side modules it imports, each found in its own folder, else in tests/."""
    toolbox: set[str] = set()
    helpers: set[Path] = set()
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for name, statement in toolbox_registry.imported(tree):
        parts = name.split(".")
        if parts[0] == toolbox_registry.FOLDER:
            if len(parts) > 1:
                toolbox.add(parts[1])
            elif isinstance(statement, ast.ImportFrom):
                toolbox |= {alias.name if alias.name in modules else "__init__"
                            for alias in statement.names}
            else:
                toolbox.add("__init__")
            continue
        for folder in (path.parent, ROOT / "tests"):
            if (folder / f"{parts[0]}.py").is_file():
                helpers.add((folder / f"{parts[0]}.py").resolve())
                break
    return toolbox, helpers


def import_graph_picks(changed: Iterable[str]) -> set[str]:
    """Research 03's import graph: the test files reaching a changed Toolbox or test module
    through their imports, with the registry's tests of each changed non-Python Toolbox file,
    leaving out the files that read a walk and those `standard` leaves out."""
    changed = set(changed)
    imports = toolbox_imports()
    touched = {Path(name).stem for name in changed
               if name.startswith("eda_helper/") and name.endswith(".py")}
    while more := {module for module, found in imports.items() if found & touched} - touched:
        touched |= more
    top = ROOT.resolve()
    test_side = {path.resolve(): imports_of_a_test_module(path, set(imports))
                 for path in (ROOT / "tests").rglob("*.py")}
    reached = {path for path in test_side if path.relative_to(top).as_posix() in changed}
    while more := {path for path, (toolbox, helpers) in test_side.items()
                   if toolbox & touched or helpers & reached} - reached:
        reached |= more
    picks = {path.relative_to(top).as_posix() for path in reached
             if path.name.startswith("test_")}
    for name in changed:
        if name.startswith("eda_helper/") and not name.endswith(".py"):
            picks |= set(test_registry.NON_PYTHON_TESTS.get(name.split("/", 1)[1], ()))
    picks &= set(run_tests.test_files())
    return (picks - set(readers(sorted(picks)))
            - set(test_registry.LEFT_OUT_OF_STANDARD_FILES))


@pytest.mark.parametrize("merge", sorted(REPLAYED_MERGES))
def test_near_picks_at_least_what_research_03_s_import_graph_picked(merge: str) -> None:
    changed = REPLAYED_MERGES[merge]
    expected = import_graph_picks(changed)
    assert expected, merge
    assert sorted(expected - set(run_tests.near_files(changed))) == []


# --- the test map and the old shard script are gone -----------------------------------------

# Their names, spelled in parts so this file doesn't name them; each matched where no word
# goes on from it, so a test named `test_mapped_...` is not one.
RETIRED = ("test" + "_map", ".test" + "-map", "ci" + "_shards")
# Files that name them still, each left for the ticket that owns it.
LEFT_FOR_THEIR_TICKETS = {".github/workflows/dev.yml": "03",
                          ".claude/workflows/phased-build.js": "11"}


def test_no_file_names_the_test_map_or_the_old_shard_script() -> None:
    listed = git(ROOT, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    naming = set()
    for name in sorted(set(filter(None, listed.split("\0")))):
        path = ROOT / name
        if name.startswith(".scratch/") or not path.is_file():
            continue
        text = path.read_bytes().decode("utf-8", errors="replace")
        if any(re.search(rf"{re.escape(retired)}(?!\w)", f"{name}\n{text}")
               for retired in RETIRED):
            naming.add(name)
    assert naming == set(LEFT_FOR_THEIR_TICKETS)
