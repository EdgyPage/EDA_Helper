"""The test runner (`tools/run_tests.py`): its three levels, each holding the one before it;
`near`'s files picked by the import graph from the changed files, with the registry's tests for
the Toolbox's non-Python files; and CI's shards, each test file whole in one shard but for the
per-model tests' cases, dealt by test id, the files that read the same walk in one shard
together, balanced by CI's own times and guarded at 15 minutes a job.
"""

from __future__ import annotations

import argparse
import ast
import csv
import dataclasses
import json
import re
import shlex
import sys
from collections.abc import Iterable
from pathlib import Path
from types import ModuleType

import pytest

import ci_history
import conftest
import run_tests
import test_registry
import toolbox_registry
from eda_helper import suite_models
from run_tests import Group, Measured

ROOT = run_tests.ROOT
WORKFLOW = ROOT / ".github" / "workflows" / "dev.yml"
NIGHTLY = ROOT / ".github" / "workflows" / "nightly.yml"
# The scaling bounds' own file, every test of it marked `scaling` by its module's `pytestmark`.
SCALING_FILE = "tests/toolbox/test_scaling.py"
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
    full_readers = [name for name in files if "example-explore" in walks[name]]
    assert {"tests/toolbox/test_report_explore_full.py",
            "tests/toolbox/test_steps_explore_best_run.py"} <= set(full_readers)
    assert "narrowed-example" in walks["tests/toolbox/test_report_explore_narrowed.py"]
    assert "compared-small-example" in walks["tests/toolbox/test_comparing_runs_paired.py"]
    plan = run_tests.repo_plan(files, run_tests.shard_count())
    assert len({plan.shard[name] for name in full_readers}) == 1


def test_each_workflow_s_walk_is_built_on_the_walks_its_build_builds_first() -> None:
    built_on = run_tests.built_on()
    for name, walk in test_registry.WALKS.items():
        if walk.size == "full" and name != "example-prepare":
            assert built_on[name] == {"example-prepare"}, name
    assert built_on["example-prepare"] == frozenset()
    assert built_on["explored-small-example"] == {"prepared-small-example"}
    assert built_on["narrowed-example"] == {"explored-small-example", "prepared-small-example"}


def test_a_walk_a_workflow_s_walk_is_built_on_is_not_its_reader_s_own_but_a_variant_s_is(
        ) -> None:
    assert run_tests.own_walks(frozenset({"example-prepare", "example-explore"})) == {
        "example-explore"}
    assert run_tests.own_walks(frozenset({"example-prepare"})) == {"example-prepare"}
    # A variant's readers read the walk it changes for itself too: built once, on one shard.
    assert run_tests.own_walks(frozenset({
        "narrowed-example", "explored-small-example", "prepared-small-example"})) == {
        "narrowed-example", "explored-small-example"}


def test_two_files_reading_workflow_walks_built_on_one_prepare_walk_go_to_two_groups() -> None:
    walks = {"explore.py": frozenset({"example-prepare", "example-explore"}),
             "effects.py": frozenset({"example-prepare", "example-effects"}),
             "prepare.py": frozenset({"example-prepare"})}
    # Each wait is cold, as on a CI job: prepare's 100 seconds, then the file's own walk.
    times = Measured(own=dict.fromkeys(walks, 10.0),
                     walk={"explore.py": 600.0, "effects.py": 400.0, "prepare.py": 100.0})
    groups = run_tests.timed_groups(times, walks)
    assert [held.files for held in groups] == [["effects.py"], ["explore.py"], ["prepare.py"]]
    # Each group pays for prepare's walk, which it builds before its own.
    assert [held.walk for held in groups] == [400.0, 600.0, 100.0]
    plan = run_tests.plan_of(groups, 3)
    assert len({plan.shard[name] for name in walks}) == 3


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


def test_a_job_counts_a_file_left_waiting_while_every_worker_waits_on_a_walk() -> None:
    start = run_tests.JOB_START_MINUTES
    waiting = {"a.py": 200.0, "b.py": 150.0, "c.py": 100.0, "d.py": 1.0}
    assert len(waiting) == run_tests.WORKERS
    walked = Group(files=[*waiting], walk=600.0, own=waiting,
                   waits=dict.fromkeys(waiting, 600.0))
    # d.py's worker is the first free, at 601 seconds, and only then runs the file left.
    behind = group("behind.py", 300.0)
    assert run_tests.job_minutes([walked, behind]) == pytest.approx(start + 901.0 / 60)
    # A fifth reader of the walk finds it built: it never waits the 600 seconds again.
    five = waiting | {"e.py": 0.5}
    read = Group(files=[*five], walk=600.0, own=five, waits=dict.fromkeys(five, 600.0))
    assert run_tests.job_minutes([read]) == pytest.approx(start + 800.0 / 60)


def test_a_job_hands_a_file_on_by_the_tests_it_runs_not_those_left_out_by_mark(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    left_out = "".join(f"@pytest.mark.scaling\ndef test_{at}() -> None: ...\n" for at in "ab")
    (tmp_path / "one_run.py").write_text(f"{left_out}def test_c() -> None: ...\n",
                                         encoding="utf-8")
    monkeypatch.setattr(run_tests, "ROOT", tmp_path)
    # one_run.py runs one test, so its worker is handed quick.py too, though d.py's is free.
    groups = [group("one_run.py", 100.0), group("b.py", 99.0), group("c.py", 98.0),
              group("d.py", 10.0), group("quick.py", 6.0)]
    assert run_tests.job_minutes(groups) == pytest.approx(
        run_tests.JOB_START_MINUTES + 106.0 / 60)


# The last nightly ci-history/ holds, and its explore shard's files on each configuration, from
# the jobs' `--durations` lines: each file's own seconds, then its wait for its walks.
RECORDED_NIGHTLY = "49767405833"
RECORDED_EXPLORE_SHARD = {
    "Python 3.12, requirements-newest.txt": {
        "tests/toolbox/test_steps_explore_full.py": (163.4, 560.6),
        "tests/toolbox/test_end_to_end_explore.py": (136.7, 557.5),
        "tests/toolbox/test_report_explore_full.py": (70.9, 562.1),
        "tests/repo/test_readme.py": (0.7, 557.3),
        "tests/toolbox/test_steps_explore_best_run.py": (297.2, 3.0),
        "tests/toolbox/test_steps_explore_quantiles.py": (173.8, 1.5)},
    "Python 3.12, requirements.txt": {
        "tests/toolbox/test_steps_explore_full.py": (186.4, 627.2),
        "tests/toolbox/test_end_to_end_explore.py": (141.5, 625.2),
        "tests/toolbox/test_report_explore_full.py": (72.4, 629.4),
        "tests/repo/test_readme.py": (1.3, 624.3),
        "tests/toolbox/test_steps_explore_best_run.py": (315.5, 2.5),
        "tests/toolbox/test_steps_explore_quantiles.py": (213.2, 1.6)},
    "Python 3.13, requirements.txt": {
        "tests/toolbox/test_steps_explore_full.py": (165.5, 618.7),
        "tests/toolbox/test_end_to_end_explore.py": (139.5, 616.7),
        "tests/toolbox/test_report_explore_full.py": (68.2, 621.9),
        "tests/repo/test_readme.py": (0.7, 616.3),
        "tests/toolbox/test_steps_explore_best_run.py": (323.2, 3.3),
        "tests/toolbox/test_steps_explore_quantiles.py": (211.8, 1.6)},
    "Python 3.13, requirements-newest.txt": {
        "tests/toolbox/test_steps_explore_full.py": (208.1, 651.9),
        "tests/toolbox/test_end_to_end_explore.py": (157.9, 647.9),
        "tests/toolbox/test_report_explore_full.py": (86.9, 654.9),
        "tests/repo/test_readme.py": (1.3, 647.3),
        "tests/toolbox/test_steps_explore_best_run.py": (329.2, 3.0),
        "tests/toolbox/test_steps_explore_quantiles.py": (200.5, 1.8)}}


@pytest.mark.parametrize("configuration", RECORDED_EXPLORE_SHARD)
def test_the_recorded_nightly_s_explore_shard_is_estimated_within_2_minutes_of_ci_s_time(
        configuration: str) -> None:
    with (ci_history.HISTORY / ci_history.RUNS_NAME).open(encoding="utf-8", newline="") as file:
        (took,) = [float(row["wall_minutes"]) for row in csv.DictReader(file)
                   if (row["run"], row["configuration"], row["shard"])
                   == (RECORDED_NIGHTLY, configuration, "1")]
    files = RECORDED_EXPLORE_SHARD[configuration]
    times = Measured(own={name: own for name, (own, _) in files.items()},
                     walk={name: wait for name, (_, wait) in files.items()})
    groups = run_tests.timed_groups(times, dict.fromkeys(files, frozenset({"example-explore"})))
    assert run_tests.job_minutes(groups) == pytest.approx(took, abs=2.0)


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


def ran_each(monkeypatch: pytest.MonkeyPatch, arguments: list[str]) -> list[list[str]]:
    """The arguments of each pytest run `run_tests.main(arguments)` starts, none run here."""
    handed: list[list[str]] = []
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(pytest, "main", lambda given: handed.append(list(given)) or 0)
    assert run_tests.main(arguments) == 0
    assert handed
    return handed


def ran_with(monkeypatch: pytest.MonkeyPatch, arguments: list[str]) -> list[str]:
    """The arguments `run_tests.main(arguments)` hands its one pytest run, which runs nothing
    here."""
    (given,) = ran_each(monkeypatch, arguments)
    return given


def files_of(arguments: list[str]) -> list[str]:
    """The test files pytest `arguments` name, or every test file where they name none."""
    named = [argument for argument in arguments if argument.endswith(".py")]
    return named or run_tests.test_files()


def push_files(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The test files a push's jobs run: the push's plan."""
    return files_of(ran_with(monkeypatch, ["standard"]))


def test_the_repo_s_push_shards_at_dev_yml_s_count_each_fit_in_15_minutes(
        monkeypatch: pytest.MonkeyPatch) -> None:
    plan = run_tests.repo_plan(push_files(monkeypatch), run_tests.shard_count())
    assert run_tests.slow_plan_message(plan) == ""


def nightly_files(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The test files the nightly's walks job runs: the nightly's plan."""
    return files_of(ran_with(monkeypatch, ["nightly"]))


def test_the_nightly_s_walks_shard_at_nightly_yml_s_count_each_fit_in_30_minutes(
        monkeypatch: pytest.MonkeyPatch) -> None:
    plan = run_tests.repo_plan(nightly_files(monkeypatch), run_tests.shard_count(NIGHTLY))
    assert run_tests.slow_plan_message(plan, run_tests.MOST_NIGHTLY_JOB_MINUTES, NIGHTLY) == ""


def test_the_nightly_puts_each_full_walk_s_group_on_a_shard_of_its_own(
        monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    files = nightly_files(monkeypatch)
    walks = run_tests.walks_read(files)
    plan = run_tests.repo_plan(files, run_tests.shard_count(NIGHTLY))
    full = [name for name, walk in test_registry.WALKS.items() if walk.size == "full"]
    shards = {walk: {plan.shard[name] for name in files
                     if walk in run_tests.own_walks(walks[name])} for walk in full}
    assert all(len(held) == 1 for held in shards.values()), shards
    assert len(set().union(*shards.values())) == len(full), shards
    # `plan nightly` prints the nightly's plan at nightly.yml's count.
    assert run_tests.main(["plan", "nightly"]) == 0
    printed = re.findall(r"^shard (\d+): about [\d.]+ min on CI", capsys.readouterr().out,
                         re.MULTILINE)
    assert printed == [str(shard) for shard in range(1, run_tests.shard_count(NIGHTLY) + 1)]


def test_every_nightly_shard_is_dealt_tests_the_nightly_runs(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # The plan deals only files with a test the nightly's `-m` keeps: a file whose every test it
    # leaves out (the memory test's) would be a shard that runs nothing.
    arguments = ran_with(monkeypatch, ["nightly"])
    files = run_tests.files_named(arguments)
    assert {name for name, _ in runs(arguments)} == set(files)
    plan = run_tests.repo_plan(files, run_tests.shard_count(NIGHTLY))
    assert set(plan.shard.values()) == set(range(1, plan.count + 1)), plan.shard


def test_the_nightly_guard_says_to_raise_nightly_yml_s_count() -> None:
    plan = run_tests.plan_of([group(f"{at}.py", 2400.0) for at in range(8)], 1)
    message = run_tests.slow_plan_message(plan, run_tests.MOST_NIGHTLY_JOB_MINUTES, NIGHTLY)
    assert "more than 30" in message and ".github/workflows/nightly.yml" in message


def test_the_push_s_plan_holds_no_full_size_walk(monkeypatch: pytest.MonkeyPatch,
                                                  capsys: pytest.CaptureFixture[str]) -> None:
    files = run_tests.test_files()
    walks = run_tests.walks_read(files)
    small = test_registry.walks_in("standard")
    full_size = {name for name in files if walks[name] - small}
    assert full_size
    assert not full_size & set(push_files(monkeypatch))
    # `plan` prints the push's plan, which the 15-minute guard reads.
    assert run_tests.main(["plan"]) == 0
    printed = capsys.readouterr().out
    assert not [name for name in full_size if name in printed]
    assert "more than 15" not in printed


def test_the_push_s_plan_carries_no_scaling_test(monkeypatch: pytest.MonkeyPatch,
                                                 capsys: pytest.CaptureFixture[str]) -> None:
    assert SCALING_FILE not in push_files(monkeypatch)
    assert "scaling" not in WORKFLOW.read_text(encoding="utf-8").split("\njobs:")[1]
    assert run_tests.main(["plan"]) == 0
    assert SCALING_FILE not in capsys.readouterr().out


# --- where each test runs: the push and the nightly -----------------------------------------


# The kinds of test the marks tell apart: those `standard` leaves out by mark, and the rest.
KINDS = ("plain", *test_registry.LEFT_OUT_OF_STANDARD_MARKS)


# A module's `pytestmark`, marking every test of the file, read apart from tools/run_tests.py.
MODULE_MARKS = re.compile(r"^pytestmark = (.*)$", re.MULTILINE)


def kinds_in(name: str) -> set[str]:
    """The kinds of test file `name` holds: those its module marks every test with, or any."""
    marked = {mark for line in MODULE_MARKS.findall((ROOT / name).read_text(encoding="utf-8"))
              for mark in re.findall(r"pytest\.mark\.(\w+)", line)}
    return marked & set(KINDS) or set(KINDS)


def runs(arguments: list[str]) -> set[tuple[str, str]]:
    """Each (test file, kind of test) pytest `arguments` run: their files, or every one, and
    the kinds of each that their `-m` expression keeps; none without `--full`, which runs the
    slow tests."""
    if "--full" not in arguments:
        return set()
    expression = arguments[arguments.index("-m") + 1] if "-m" in arguments else ""
    return {(name, kind) for name in files_of(arguments) for kind in kinds_in(name)
            if not expression or keeps_expression(expression, kind)}


def keeps_expression(expression: str, kind: str) -> bool:
    """Whether an `-m` expression, clauses of terms joined by `and` joined by `or`, keeps a
    test of `kind`."""
    return any(all(keeps(term, kind) for term in clause.split(" and "))
               for clause in expression.split(" or "))


def keeps(term: str, kind: str) -> bool:
    """Whether one term of an `-m` expression joined by `and`, "mark" or "not mark", keeps a
    test of `kind`."""
    mark = term.removeprefix("not ")
    assert re.fullmatch(r"\w+", mark), term
    return (kind == mark) != term.startswith("not ")


def memory_job_arguments() -> list[str]:
    """The pytest arguments nightly.yml's memory job runs, as written after `-m pytest`."""
    (step,) = re.findall(r"^\s+(?:- )?run: python -m pytest (.*)$",
                         NIGHTLY.read_text(encoding="utf-8"), re.MULTILINE)
    return shlex.split(step)


def test_a_push_passes_its_shard_and_pytest_options_on_to_pytest(
        monkeypatch: pytest.MonkeyPatch) -> None:
    given = ran_with(monkeypatch, ["standard", "--shard", "2/4", "--durations=0", "-rP"])
    standard = run_tests.pytest_arguments("standard")
    assert given[:len(standard)] == standard
    assert given[len(standard):] == ["--shard", "2/4", "--durations=0", "-rP"]


def scaling_runs(monkeypatch: pytest.MonkeyPatch, options: list[str]) -> set[tuple[str, str]]:
    """Each (test file, kind of test) `run_tests.py scaling` runs, given pytest `options`, each
    of its pytest runs checked to pass them on."""
    each = ran_each(monkeypatch, ["scaling", *options])
    assert all(given[len(given) - len(options):] == options for given in each), each
    return set().union(*(runs(given[:len(given) - len(options)]) for given in each))


def test_the_scaling_level_runs_every_scaling_test_and_nothing_else(
        monkeypatch: pytest.MonkeyPatch) -> None:
    scaling = scaling_runs(monkeypatch, ["-n", "0", "-rP"])
    full = runs(run_tests.pytest_arguments("full"))
    # Every test marked `scaling`, and test_scaling.py whole, the scaling bounds' own file.
    assert {(name, kind) for name, kind in full if kind == "scaling"} <= scaling
    assert {(name, kind) for name, kind in full if name == SCALING_FILE} <= scaling
    assert {(name, kind) for name, kind in scaling
            if kind != "scaling" and name != SCALING_FILE} == set()


def test_the_push_runs_no_scaling_test_and_keeps_no_scaling_option(
        monkeypatch: pytest.MonkeyPatch) -> None:
    push = runs(ran_with(monkeypatch, ["standard", "--shard", "1/4"]))
    assert {kind for _, kind in push} == {"plain"}
    assert SCALING_FILE not in {name for name, _ in push}
    assert "--scaling" not in run_tests.main.__doc__


def test_the_nightly_runs_what_standard_leaves_out_but_the_memory_test(
        monkeypatch: pytest.MonkeyPatch) -> None:
    given = ran_with(monkeypatch, ["nightly", "--shard", "1/2", "--durations=0"])
    assert given[-3:] == ["--shard", "1/2", "--durations=0"]
    nightly = runs(given[:-3])
    standard = set(run_tests.files_at("standard"))
    memory_only = {name for name in run_tests.test_files() if kinds_in(name) == {"memory"}}
    assert memory_only
    files = {name for name, _ in nightly}
    assert files == (set(run_tests.test_files()) - standard - memory_only
                     - {SCALING_FILE})
    # A file whose every test the run leaves out is not named, so no shard is dealt it.
    assert not (memory_only | {SCALING_FILE}) & set(run_tests.files_named(given))
    assert not {kind for _, kind in nightly} & {"memory", "scaling"}
    # Every full-size walk is read there.
    read = set().union(*run_tests.walks_read(sorted(files)).values())
    assert set(test_registry.WALKS) - test_registry.walks_in("standard") <= read


def test_ci_runs_no_scaling_test_and_ci_with_the_scaling_level_is_full_s(
        monkeypatch: pytest.MonkeyPatch) -> None:
    full = runs(run_tests.pytest_arguments("full"))
    push = runs(ran_with(monkeypatch, ["standard"]))
    nightly = runs(ran_with(monkeypatch, ["nightly"])) | runs(memory_job_arguments())
    ci = push | nightly
    assert not {(name, kind) for name, kind in ci
                if kind == "scaling" or name == SCALING_FILE}
    assert full == {(name, kind) for name in run_tests.test_files() for kind in kinds_in(name)}
    assert ci | scaling_runs(monkeypatch, []) == full


def test_agents_md_and_performance_md_name_the_scaling_level() -> None:
    for name in ("AGENTS.md", "tests/toolbox/performance.md"):
        assert "tools/run_tests.py scaling" in (ROOT / name).read_text(encoding="utf-8"), name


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
    # The log's other file isn't one the repo holds, so only test_readme.py is kept: a reader
    # of the full walks, its longest set-up its walk.
    assert held == {"own": {"tests/repo/test_readme.py": 4.2},
                    "walk": {"tests/repo/test_readme.py": 40.0}, "tests": {}}


# A marked test's cases and one test of their file, as a job's `--durations=0` lines show them.
LOG_CASES = """\
2026-12-10T07:01:31.92Z 2.00s call     tests/toolbox/test_models.py::test_each_row[ols]
2026-12-10T07:01:31.92Z 0.50s setup    tests/toolbox/test_models.py::test_each_row[ols]
2026-12-10T07:01:31.92Z 3.00s call     tests/toolbox/test_models.py::test_each_row[logit]
2026-12-10T07:01:31.92Z 1.00s call     tests/toolbox/test_models.py::test_the_ranking
"""
# The repo's own per-model fit test, one case of it, and a test of its file not marked.
FIT_CASE = ("tests/toolbox/test_suite_models.py::"
            "test_each_fittable_row_fits_and_predicts_each_target_type_it_reads[ols]")
UNMARKED = "tests/toolbox/test_suite_models.py::test_an_unknown_row_or_target_type_is_refused"
LOG_MODELS = f"""\
2026-12-10T07:01:31.92Z 1.50s call     {FIT_CASE}
2026-12-10T07:01:31.92Z 0.70s call     {UNMARKED}
"""


def test_a_marked_test_s_cases_are_timed_by_test_id_apart_from_their_file() -> None:
    walks = {"tests/toolbox/test_models.py": frozenset()}
    one = run_tests.seconds_in(LOG_CASES, walks,
                               marked=frozenset({"tests/toolbox/test_models.py::test_each_row"}))
    assert one.own == pytest.approx({"tests/toolbox/test_models.py": 1.0})
    case = "tests/toolbox/test_models.py::test_each_row"
    assert one.tests == pytest.approx({f"{case}[ols]": 2.5, f"{case}[logit]": 3.0})


def test_measure_keeps_each_per_model_case_s_seconds_by_its_test_id(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seconds = tmp_path / "file_seconds.json"
    monkeypatch.setattr(run_tests, "SECONDS_FILE", seconds)
    log = tmp_path / "job.log"
    log.write_text(LOG_MODELS, encoding="utf-8")
    assert run_tests.main(["measure", str(log)]) == 0
    held = json.loads(seconds.read_text(encoding="utf-8"))
    assert held["tests"] == {FIT_CASE: 1.5}
    assert held["own"] == {"tests/toolbox/test_suite_models.py": 0.7}


# --- the per-model cases --------------------------------------------------------------------


# The test files whose per-model tests take one case for each Model library row.
PER_MODEL_FILES = ("tests/toolbox/test_suite_models.py",
                   "tests/toolbox/test_suite_models_more.py")
FIT_TEST = "test_each_fittable_row_fits_and_predicts_each_target_type_it_reads"


def test_conftest_registers_the_per_model_mark() -> None:
    lines: list[tuple[str, str]] = []
    config = argparse.Namespace(addinivalue_line=lambda name, line: lines.append((name, line)))
    conftest.pytest_configure(config)
    assert any(name == "markers" and line.startswith("per_model:") for name, line in lines)


def fresh_per_model_modules(monkeypatch: pytest.MonkeyPatch) -> dict[str, ModuleType]:
    """The modules of PER_MODEL_FILES by file, each imported afresh so that it reads the Model
    library as it stands now; the ones pytest imported are put back when the test ends."""
    for name in PER_MODEL_FILES:
        monkeypatch.delitem(sys.modules, Path(name).stem, raising=False)
    monkeypatch.syspath_prepend(str(ROOT / "tests" / "toolbox"))
    import test_suite_models
    import test_suite_models_more
    return {PER_MODEL_FILES[0]: test_suite_models, PER_MODEL_FILES[1]: test_suite_models_more}


def per_model_tests(module: ModuleType) -> dict[str, list[object]]:
    """Each test of `module` marked `per_model`, with the rows it takes."""
    tests = {}
    for name, test in vars(module).items():
        marks = getattr(test, "pytestmark", [])
        if name.startswith("test_") and any(mark.name == "per_model" for mark in marks):
            (rows,) = [mark.args[1] for mark in marks
                       if mark.name == "parametrize" and mark.args[0] == "row"]
            tests[name] = list(rows)
    return tests


def test_a_row_added_to_the_model_library_gets_every_per_model_case_of_the_row_it_copies(
        monkeypatch: pytest.MonkeyPatch) -> None:
    added = dataclasses.replace(suite_models.model_row("ols"), name="added_model")
    monkeypatch.setattr(suite_models, "MODELS", (*suite_models.MODELS, added))
    modules = fresh_per_model_modules(monkeypatch)
    for name in PER_MODEL_FILES:
        tests = per_model_tests(modules[name])
        assert tests, name
        for test, rows in tests.items():
            assert ("added_model" in rows) == ("ols" in rows), (name, test)
        assert any("added_model" in rows for rows in tests.values()), name
    fitted = per_model_tests(modules[PER_MODEL_FILES[0]])[FIT_TEST]
    fittable = [row.name for row in suite_models.MODELS if row.tier != suite_models.OUT
                and set(row.target_types) - {suite_models.TIME_TO_EVENT}]
    assert fitted == fittable and "added_model" in fitted


def test_each_per_model_case_is_its_own_group_an_unmeasured_one_the_median() -> None:
    walks = {"tests/a.py": frozenset()}
    times = Measured(own={"tests/a.py": 5.0}, walk={},
                     tests={"tests/a.py::t[x]": 9.0, "tests/a.py::t[y]": 1.0,
                            "tests/a.py::t[z]": 2.0})
    cases = ["tests/a.py::t[x]", "tests/a.py::t[y]", "tests/a.py::t[z]", "tests/a.py::t[new]"]
    groups = {held.files[0]: held for held in run_tests.timed_groups(times, walks, cases)}
    assert set(groups) == {"tests/a.py", *cases}
    assert groups["tests/a.py"].own == {"tests/a.py": 5.0}
    assert groups["tests/a.py::t[x]"].seconds == 9.0
    assert groups["tests/a.py::t[new]"].own == {"tests/a.py::t[new]": 2.0}


def test_the_plan_deals_one_test_s_cases_slowest_first_across_the_shards() -> None:
    cases = [f"tests/a.py::t[{at}]" for at in range(4)]
    times = Measured(own={"tests/a.py": 50.0}, walk={},
                     tests={case: 400.0 - 100.0 * at for at, case in enumerate(cases)})
    plan = run_tests.plan_of(
        run_tests.timed_groups(times, {"tests/a.py": frozenset()}, cases), 2)
    assert plan.shard == {cases[0]: 1, cases[1]: 2, cases[2]: 2, cases[3]: 2, "tests/a.py": 2}


class Item:
    """A collected test as `keep_one_shard` reads it: its id, its file, and its `per_model`
    mark, where it has one."""

    def __init__(self, nodeid: str, *, marked: bool = False) -> None:
        self.nodeid = nodeid
        self.path = ROOT / nodeid.split("::")[0]
        self.marked = marked

    def get_closest_marker(self, name: str) -> object | None:
        return object() if self.marked and name == "per_model" else None


def kept_in_shard(items: list[Item], shard: str) -> list[Item]:
    """The tests of `items` that shard `shard` ("I/K") keeps, each other one deselected."""
    deselected: list[Item] = []
    config = argparse.Namespace(rootpath=ROOT, hook=argparse.Namespace(
        pytest_deselected=lambda items: deselected.extend(items)))
    kept = list(items)
    conftest.keep_one_shard(config, kept, shard)
    assert sorted(item.nodeid for item in [*kept, *deselected]) == sorted(
        item.nodeid for item in items)
    return kept


def test_a_shard_keeps_a_marked_test_s_cases_by_test_id_and_every_other_test_with_its_file(
        monkeypatch: pytest.MonkeyPatch) -> None:
    models, other = PER_MODEL_FILES[0], "tests/repo/test_one_way.py"
    cases = [Item(f"{models}::{FIT_TEST}[{at}]", marked=True) for at in "abcdefgh"]
    plain = [Item(f"{models}::test_an_unknown_row_or_target_type_is_refused"),
             Item(f"{other}::test_one")]
    monkeypatch.setattr(run_tests, "read_measured", lambda: Measured(
        own={models: 10.0, other: 10.0}, walk={},
        tests={case.nodeid: 300.0 for case in cases}))
    first, second = (kept_in_shard([*cases, *plain], f"{at}/2") for at in (1, 2))
    assert {item.nodeid for item in first}.isdisjoint(item.nodeid for item in second)
    # Eight cases of 300 seconds: four fill a job's four workers, so each shard takes four.
    assert sum(case in first for case in cases) == 4 == sum(case in second for case in cases)
    # The file's test not marked stays with its file, whole in one shard.
    assert (plain[0] in first) != (plain[0] in second)


def test_the_repo_plan_deals_the_per_model_cases_across_its_shards(
        capsys: pytest.CaptureFixture[str]) -> None:
    """At CI's own shard count, since a walk group may fill a shard on its own. The cases of
    some one test must part: those of one that all take no time may rightly share a shard."""
    assert run_tests.main(["plan"]) == 0
    shards = re.split(r"^shard \d+:", capsys.readouterr().out, flags=re.MULTILINE)[1:]
    assert len(shards) == run_tests.shard_count()
    dealt = [set(re.findall(r"(tests/\S+::\w+)\[", shard)) for shard in shards]
    assert any(sum(test in shard for shard in dealt) > 1 for test in set().union(*dealt))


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
    imports: dict[str, set[str]] = {}
    for path in TOOLBOX.rglob("*.py"):
        # A folder inside the Toolbox is one module, whose files reach out of it by more dots.
        parts = path.relative_to(TOOLBOX).with_suffix("").parts
        found = imports.setdefault(parts[0], set())
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.level == len(parts):
                found |= ({alias.name for alias in node.names} if node.module is None
                          else {node.module.split(".")[0]})
    return {module: found & imports.keys() for module, found in imports.items()}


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
    touched = {Path(name).with_suffix("").parts[1] for name in changed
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


@pytest.mark.parametrize("name", ["__init__", "log", "lineage"])
def test_near_takes_the_tests_that_reach_a_changed_file_in_a_folder_of_the_toolbox(
        name: str) -> None:
    """A folder inside the Toolbox is one module: importing any file in it runs its
    `__init__`."""
    picked = set(run_tests.near_files([f"eda_helper/run_log/{name}.py"]))
    assert "tests/toolbox/test_lineage.py" in picked
    # Through a module that imports the folder, and not only by its name.
    assert "tests/toolbox/test_model_cards.py" in picked
    assert picked > set(run_tests.near_files([]))


# --- the test map and the old shard script are gone -----------------------------------------

# Their names, spelled in parts so this file doesn't name them; each matched where no word
# goes on from it, so a test named `test_mapped_...` is not one.
RETIRED = ("test" + "_map", ".test" + "-map", "ci" + "_shards")


def test_no_file_names_the_test_map_or_the_old_shard_script() -> None:
    listed = git(ROOT, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    naming = []
    for name in sorted(set(filter(None, listed.split("\0")))):
        path = ROOT / name
        if name.startswith(".scratch/") or not path.is_file():
            continue
        text = path.read_bytes().decode("utf-8", errors="replace")
        if any(re.search(rf"{re.escape(retired)}(?!\w)", f"{name}\n{text}")
               for retired in RETIRED):
            naming.append(name)
    assert naming == []
