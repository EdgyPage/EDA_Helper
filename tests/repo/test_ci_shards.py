"""CI's shards (`tools/ci_shards.py`): every test file is measured, the files that read the same
walk go to one shard, and the shards are found the same way every time, each file whole in one
shard, balanced by CI's own times.
"""

from __future__ import annotations

import argparse
import re
import textwrap
from pathlib import Path

import pytest

import ci_shards
import conftest
from ci_shards import Group, Measured

WORKFLOW = ci_shards.ROOT / ".github" / "workflows" / "dev.yml"


def group(name: str, own: float, *, walk: float = 0.0) -> Group:
    """A group of the one file `name`, its own seconds `own`, waiting `walk` for its walks."""
    return Group(files=[name], walk=walk, own={name: own}, waits={name: walk})


def test_every_test_file_has_a_measured_time_and_no_measured_file_is_gone() -> None:
    times = ci_shards.measured()
    files = ci_shards.test_files()
    unmeasured = sorted(set(files) - set(times.own))
    gone = sorted((set(times.own) | set(times.walk)) - set(files))
    assert (unmeasured, gone) == ([], []), (
        "measure the times again: tools/ci_shards.py measure-log <a --durations=0 log>")


def test_each_file_goes_to_exactly_one_shard_and_every_shard_gets_one() -> None:
    files = ci_shards.test_files()
    plan = ci_shards.repo_plan(files, ci_shards.SHARDS)
    assert sorted(plan.shard) == files
    assert set(plan.shard.values()) == set(range(1, ci_shards.SHARDS + 1))
    assert sorted(plan.order()) == files


def test_the_repo_s_files_that_read_the_full_example_s_walk_go_to_one_shard() -> None:
    files = ci_shards.test_files()
    walks = ci_shards.walks_read(files)
    readers = [name for name in files if "explored-example" in walks[name]]
    assert {"tests/toolbox/test_report_explore_fills.py",
            "tests/toolbox/test_report_explore_narrowed.py",
            "tests/toolbox/test_steps_explore_best_run.py"} <= set(readers)
    plan = ci_shards.repo_plan(files, ci_shards.SHARDS)
    assert len({plan.shard[name] for name in readers}) == 1


def write_modules(folder: Path, modules: dict[str, str]) -> None:
    for name, text in modules.items():
        (folder / name).write_text(textwrap.dedent(text), encoding="utf-8")


# A walk builder, helpers that build a walk on another and pick one by a flag, and test files
# reading them as the explore tests do.
WALK_MODULES = {
    "walked_runs.py": """
        def copied_build(factory, name, build, into, *, sources=()):
            return into
        """,
    "walks.py": """
        import walked_runs

        def prepared(factory, into):
            return walked_runs.copied_build(factory, "prepared", print, into)

        def prepared_small(factory, into):
            return walked_runs.copied_build(factory, "prepared-small", print, into)

        def explored(factory, into, *, small=False):
            def walk(tree):
                if small:
                    prepared_small(factory, tree)
                else:
                    prepared(factory, tree)
            name = "explored-small" if small else "explored"
            return walked_runs.copied_build(factory, name, walk, into)
        """,
    "test_fills.py": """
        from walks import explored

        def test_fills(tmp_path_factory):
            explored(tmp_path_factory, None)
        """,
    "test_narrowed.py": """
        import walked_runs
        import walks

        def narrowed_example(factory):
            def walk(tree):
                walks.explored(factory, tree)
            return walked_runs.copied_build(factory, "narrowed", walk, None)

        def test_narrowed(tmp_path_factory):
            narrowed_example(tmp_path_factory)
        """,
    "test_small.py": """
        from walks import explored

        def test_small(tmp_path_factory):
            explored(tmp_path_factory, None, small=True)
        """,
    "test_plain.py": """
        def test_plain():
            pass
        """,
}


def test_a_file_reads_the_walks_its_calls_build_and_those_they_are_built_on(
        tmp_path: Path) -> None:
    write_modules(tmp_path, WALK_MODULES)
    files = ["test_fills.py", "test_narrowed.py", "test_small.py", "test_plain.py"]
    assert ci_shards.walks_read(files, tmp_path) == {
        "test_fills.py": {"explored", "prepared"},
        "test_narrowed.py": {"narrowed", "explored", "prepared"},
        "test_small.py": {"explored-small", "prepared-small"},
        "test_plain.py": set()}


def test_two_files_that_share_a_walk_always_get_one_shard(tmp_path: Path) -> None:
    write_modules(tmp_path, WALK_MODULES)
    files = ["test_fills.py", "test_narrowed.py", "test_small.py", "test_plain.py"]
    walks = ci_shards.walks_read(files, tmp_path)
    # Alone, fills and narrowed are the two slowest files and would go to two shards.
    times = Measured(own={"test_fills.py": 100.0, "test_narrowed.py": 100.0,
                          "test_small.py": 60.0, "test_plain.py": 60.0},
                     walk={"test_fills.py": 30.0, "test_narrowed.py": 50.0})
    groups = ci_shards.timed_groups(times, walks)
    assert [held.files for held in groups] == [
        ["test_fills.py", "test_narrowed.py"], ["test_plain.py"], ["test_small.py"]]
    # The walks count once, as the longest wait: 50 + 100 + 100.
    assert groups[0].seconds == 250.0
    for count in (2, 3, 4):
        plan = ci_shards.plan_of(groups, count)
        assert plan.shard["test_fills.py"] == plan.shard["test_narrowed.py"]


def test_a_walk_reader_with_no_measured_wait_waits_as_long_as_one_reading_the_same_walks(
        ) -> None:
    walks = {"a.py": frozenset({"w"}), "b.py": frozenset({"w"}),
             "c.py": frozenset({"w", "v"}), "d.py": frozenset({"v", "w"})}
    times = Measured(own=dict.fromkeys(walks, 1.0), walk={"a.py": 40.0, "c.py": 90.0})
    (held,) = ci_shards.timed_groups(times, walks)
    assert held.waits == {"a.py": 40.0, "b.py": 40.0, "c.py": 90.0, "d.py": 90.0}


def test_the_shards_do_not_depend_on_the_order_the_groups_come_in() -> None:
    groups = [group("a.py", 500.0), group("b.py", 500.0), group("c.py", 300.0),
              group("d.py", 100.0)]
    assert (ci_shards.plan_of(groups, 2).shard
            == ci_shards.plan_of(list(reversed(groups)), 2).shard)


def test_the_slowest_groups_go_first_each_to_the_shard_quickest_with_it() -> None:
    groups = [group("a.py", 1000.0), group("b.py", 700.0), group("c.py", 400.0)]
    assert ci_shards.plan_of(groups, 2).shard == {"a.py": 1, "b.py": 2, "c.py": 2}
    # One slow file holds shard 1 up: the rest fit on shard 2's workers well within it.
    quick = [group(f"{at}.py", 200.0) for at in range(8)]
    plan = ci_shards.plan_of([group("slow.py", 1000.0), *quick], 2)
    assert plan.shard == {"slow.py": 1} | {held.files[0]: 2 for held in quick}


def test_a_job_takes_its_workers_share_or_its_slowest_file_with_its_wait() -> None:
    start = ci_shards.JOB_START_MINUTES
    many = [group(f"{at}.py", 600.0) for at in range(ci_shards.WORKERS * 2)]
    assert ci_shards.job_minutes(many) == pytest.approx(start + 20.0)
    one = [group("slow.py", 900.0, walk=300.0), group("quick.py", 60.0)]
    assert ci_shards.job_minutes(one) == pytest.approx(start + 20.0)


def test_a_job_starts_the_file_holding_its_worker_longest_first() -> None:
    plan = ci_shards.plan_of([group("a.py", 100.0), group("b.py", 50.0, walk=200.0),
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
    groups = {held.files[0]: held for held in ci_shards.timed_groups(times, walks)}
    assert groups["new.py"].own == {"new.py": 2.0}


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
    one = ci_shards.seconds_in(LOG_ONE, walks)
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
    times = ci_shards.measured_from([LOG_ONE, LOG_TWO], walks, before)
    assert times.own == {"tests/repo/test_readme.py": 44.2,
                         "tests/toolbox/test_fills.py": 17.6,
                         "tests/toolbox/test_memory_budget.py": 120.0}
    assert times.walk == {"tests/toolbox/test_fills.py": 600.0}


def test_ci_runs_each_shard_as_a_job_of_its_own_listing_every_test_s_time() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    (shards,) = re.findall(r"^\s*shard: \[([^\]]*)\]", text, re.MULTILINE)
    assert [int(shard) for shard in shards.split(",")] == list(range(1, ci_shards.SHARDS + 1))
    assert f"--shard ${{{{ matrix.shard }}}}/{ci_shards.SHARDS} --durations=0" in text
