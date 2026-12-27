"""The test registry, `tools/test_registry.py`: the one place the test facts live.

It holds the walks `copied_build` builds, each walk's sources (its builder's import closure),
the tests of each non-Python Toolbox file, the level rules and the contract lists the
parametrized contract tests read. Each is checked here against what it names in the repo.
"""

from __future__ import annotations

import ast
import os
import re
import sys
import time
from pathlib import Path

import pytest

import conftest
import run_tests
import test_registry
import toolbox_registry

ROOT = Path(__file__).resolve().parents[2]
TOOLBOX_TESTS = ROOT / "tests" / "toolbox"
sys.path.insert(0, str(TOOLBOX_TESTS))

import walked_runs  # noqa: E402  (tests/toolbox, put on the path above)

TOOLBOX = ROOT / toolbox_registry.FOLDER
# The folders a test module's own imports are found in: its own, and tests/ on the pythonpath.
TEST_FOLDERS = (TOOLBOX_TESTS, ROOT / "tests", ROOT / "tests" / "repo")
# The seven Workflows' full walks, each the run its `test_end_to_end_<workflow>.py` makes on the
# example Study as a person runs it, one per Workflow (05).
WORKFLOWS = ("prepare", "explore", "describe", "periods", "effects", "experiment", "forecast")
FULL_WALKS = {workflow: f"example-{workflow}" for workflow in WORKFLOWS}
# Today's walks as they are (06 and 08 reshape them): Workflow, size and kind. 05 put the seven
# full walks in the place of the explore walks with the search off (`prepared-example`,
# `explored-example`) and of the searched variant, which the full explore walk holds; 07 moved
# the variants to the small example, each rerun from the small walk's models step.
TODAY_S_WALKS = {
    **{name: (workflow, "full", "walk") for workflow, name in FULL_WALKS.items()},
    "prepared-small-example": ("prepare", "small", "walk"),
    "explored-small-example": ("explore", "small", "walk"),
    "narrowed-example": ("explore", "small", "variant"),
    "explored-example-99": ("explore", "small", "variant"),
    "planted-models": ("explore", "small", "variant"),
    "filled-models": ("explore", "small", "variant"),
    "report-fills-models": ("explore", "small", "variant"),
    "planted-blanket": ("explore", "small", "planted"),
    "compared-small-example": ("explore", "small", "planted"),
}
# The walks explore_walks.py builds, whose closure holds test_run_plan.py (research 02 found
# it missing from the hand-kept SOURCES).
BUILT_IN_EXPLORE_WALKS = (set(TODAY_S_WALKS) - {"compared-small-example"}
                          - set(FULL_WALKS.values()))
# The end-to-end tests, one file per Workflow (14), each reading its Workflow's full walk and
# the prepare walk it builds on, so each full walk's readers shard apart.
END_TO_END_FILES = {workflow: f"tests/toolbox/test_end_to_end_{workflow}.py"
                    for workflow in WORKFLOWS}


def end_to_end_file_of(test: str) -> str:
    """The end-to-end file that defines the test function `test`."""
    holding = [name for name in END_TO_END_FILES.values()
               if re.search(rf"^def {test}\(", (ROOT / name).read_text(encoding="utf-8"),
                            re.MULTILINE)]
    assert len(holding) == 1, (test, holding)
    return holding[0]


def workflow_names() -> set[str]:
    from eda_helper import workflows
    return set(workflows.WORKFLOWS)


def modules_imported_by(path: Path) -> set[Path]:
    """The test modules `path` imports by name, found in TEST_FOLDERS."""
    # Its own walk of the imports, apart from the registry's parser, so the closure
    # `sources_of` finds is checked by a second reading rather than by itself.
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        names = ([alias.name for alias in node.names] if isinstance(node, ast.Import)
                 else [node.module] if isinstance(node, ast.ImportFrom) and node.level == 0
                 else [])
        for name in names:
            for folder in (path.parent, *TEST_FOLDERS):
                module = folder / f"{name.split('.')[0]}.py"
                if module.is_file():
                    found.add(module.resolve())
                    break
    return found


# --- The walks -----------------------------------------------------------------------------


def test_the_registry_holds_today_s_walks_as_they_are() -> None:
    held = {name: (walk.workflow, walk.size, walk.kind)
            for name, walk in test_registry.WALKS.items()}
    assert {name: held.get(name) for name in TODAY_S_WALKS} == TODAY_S_WALKS
    # Beyond them, only a Workflow's own small walk, such as the one 07's resume and edit runs
    # may read: one small walk per Workflow at most.
    for name in set(held) - set(TODAY_S_WALKS):
        assert held[name][1:] == ("small", "walk"), name
    small_walks = [walk.workflow for walk in test_registry.WALKS.values()
                   if (walk.size, walk.kind) == ("small", "walk")]
    assert len(small_walks) == len(set(small_walks)), small_walks


def test_no_full_size_variant_or_planted_walk_is_left() -> None:
    full = {name for name, walk in test_registry.WALKS.items()
            if walk.kind != "walk" and walk.size == "full"}
    assert full == set()


def test_every_walk_the_tests_build_is_registered() -> None:
    built = set().union(*run_tests.walks_read(run_tests.test_files()).values())
    assert built - set(test_registry.WALKS) == set()
    assert set(test_registry.WALKS) - built == set()


@pytest.mark.parametrize("name", sorted(TODAY_S_WALKS))
def test_each_walk_names_a_workflow_and_an_own_walk_states_no_reason(name: str) -> None:
    # A variant's or planted walk's reason is the walk rule's to hold (`walk_rule_breaks`).
    walk = test_registry.WALKS[name]
    assert walk.size in ("small", "full")
    assert walk.kind in ("walk", "variant", "planted")
    assert walk.workflow in workflow_names()
    if walk.kind == "walk":
        assert not walk.reason


# --- The walk rule (08) -------------------------------------------------------------------
# `walk_rule_breaks` is the registry's guard: given walks by name, it says each way they break
# the walk rule, as text a person reads, and says nothing of walks that keep it.


def a_walk(workflow: str, size: str, kind: str, reason: str = "") -> test_registry.Walk:
    # The rule reads no builder, so every made-up walk borrows the explore builder.
    return test_registry.Walk(workflow, size, kind, test_registry.EXPLORE_WALKS, reason)


def test_the_walk_rule_holds_on_the_registry_as_it_stands() -> None:
    breaks = test_registry.walk_rule_breaks(test_registry.WALKS)
    assert list(breaks) == [], "\n".join(breaks)


def test_one_small_and_one_full_walk_of_a_workflow_keep_the_rule() -> None:
    walks = {"small-explore": a_walk("explore", "small", "walk"),
             "full-explore": a_walk("explore", "full", "walk"),
             "full-prepare": a_walk("prepare", "full", "walk")}
    assert list(test_registry.walk_rule_breaks(walks)) == []


def test_the_walk_rule_refuses_a_second_full_walk_of_one_workflow() -> None:
    walks = {"full-explore": a_walk("explore", "full", "walk"),
             "full-explore-again": a_walk("explore", "full", "walk"),
             "full-prepare": a_walk("prepare", "full", "walk")}
    breaks = list(test_registry.walk_rule_breaks(walks))
    assert len(breaks) == 1, breaks
    assert "explore" in breaks[0]
    assert "full-explore" in breaks[0] and "full-explore-again" in breaks[0]
    assert "prepare" not in breaks[0]


def test_the_walk_rule_refuses_a_second_small_walk_of_one_workflow() -> None:
    walks = {"small-effects": a_walk("effects", "small", "walk"),
             "small-effects-again": a_walk("effects", "small", "walk")}
    breaks = list(test_registry.walk_rule_breaks(walks))
    assert len(breaks) == 1, breaks
    assert "small-effects-again" in breaks[0]


def test_a_variant_or_planted_walk_with_its_reason_keeps_the_rule() -> None:
    # A variant or planted walk is not the Workflow's own walk: it doesn't count against the one
    # small walk, so long as it states why it is walked.
    walks = {"small-explore": a_walk("explore", "small", "walk"),
             "a-variant": a_walk("explore", "small", "variant", "For the narrowed Report."),
             "a-planted": a_walk("explore", "small", "planted", "For the known blankets.")}
    assert list(test_registry.walk_rule_breaks(walks)) == []


@pytest.mark.parametrize("kind", ["variant", "planted"])
@pytest.mark.parametrize("reason", ["", "   "])
def test_the_walk_rule_refuses_a_variant_or_planted_walk_without_a_reason(
        kind: str, reason: str) -> None:
    walks = {"small-explore": a_walk("explore", "small", "walk"),
             "reasonless": a_walk("explore", "small", kind, reason)}
    breaks = list(test_registry.walk_rule_breaks(walks))
    assert len(breaks) == 1, breaks
    assert "reasonless" in breaks[0]
    # A new row of either kind is the user's to approve, and the refusal says so.
    assert re.search(r"\buser\b", breaks[0], re.IGNORECASE), breaks[0]
    assert "reason" in breaks[0]


def test_the_registry_s_docstring_states_the_growth_rule() -> None:
    # The one place a builder adding a walk reads (the testing map's Notes).
    doc = " ".join((test_registry.__doc__ or "").split())
    assert re.search(r"once per Workflow", doc), doc
    assert re.search(r"new walk needs a new Workflow", doc), doc
    assert re.search(r"small shared fixture", doc), doc
    assert re.search(r"user'?s? (OK|to approve|approv)", doc, re.IGNORECASE), doc


def test_the_workflows_are_the_seven_each_with_one_full_walk() -> None:
    assert set(WORKFLOWS) == workflow_names()
    for workflow in WORKFLOWS:
        full = {name for name, walk in test_registry.WALKS.items()
                if walk.workflow == workflow and walk.size == "full" and walk.kind == "walk"}
        assert full == {FULL_WALKS[workflow]}, workflow


def test_the_seven_full_walks_are_built_by_one_builder() -> None:
    builders = {test_registry.WALKS[name].builder for name in FULL_WALKS.values()}
    assert len(builders) == 1, builders


def test_end_to_end_is_one_file_per_workflow() -> None:
    assert not (TOOLBOX_TESTS / "test_end_to_end.py").exists()
    found = {f"tests/toolbox/{path.name}"
             for path in TOOLBOX_TESTS.glob("test_end_to_end_*.py")}
    assert found == set(END_TO_END_FILES.values())


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_each_end_to_end_file_reads_its_workflow_s_full_walk_and_prepare_s(
        workflow: str) -> None:
    test_file = END_TO_END_FILES[workflow]
    read = run_tests.walks_read([test_file])[test_file]
    assert full_walks_in(read) == {FULL_WALKS[workflow], FULL_WALKS["prepare"]}


def test_the_end_to_end_files_together_read_the_seven_full_walks() -> None:
    files = list(END_TO_END_FILES.values())
    read = set().union(*run_tests.walks_read(files).values())
    assert set(FULL_WALKS.values()) <= read


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_each_end_to_end_file_is_a_slow_file_left_out_of_standard(workflow: str) -> None:
    test_file = END_TO_END_FILES[workflow]
    assert Path(test_file).name in conftest.SLOW_FILES
    assert test_file in test_registry.LEFT_OUT_OF_STANDARD_FILES


@pytest.mark.parametrize("test_file", ["tests/toolbox/test_report_explore_full.py",
                                       "tests/toolbox/test_steps_explore_full.py"])
def test_the_full_explore_report_and_steps_tests_read_the_shared_explore_walk(
        test_file: str) -> None:
    read = run_tests.walks_read([test_file])[test_file]
    assert FULL_WALKS["explore"] in read
    assert {"explored-example", "searched-example"} & read == set()


# The variants' files, which read the small example alone once 07 moved them (no walk of
# theirs is built on a full walk).
VARIANT_FILES = ("tests/toolbox/test_report_explore_99.py",
                 "tests/toolbox/test_report_explore_narrowed.py",
                 "tests/toolbox/test_report_explore_fills.py")


def full_walks_in(read: frozenset[str]) -> set[str]:
    return {name for name in read if test_registry.WALKS[name].size == "full"}


@pytest.mark.parametrize("test_file", VARIANT_FILES)
def test_each_variant_s_file_reads_the_small_example_and_no_full_walk(test_file: str) -> None:
    read = run_tests.walks_read([test_file])[test_file]
    assert "prepared-small-example" in read
    assert full_walks_in(read) == set()


def fixtures_reached(test_file: str, test: str) -> set[str]:
    """The fixtures the test function `test` in `test_file` asks for, directly or through the
    fixtures `test_file` defines, by name."""
    tree = ast.parse((ROOT / test_file).read_text(encoding="utf-8"))
    functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    assert test in functions, f"{test} is not in {test_file}"
    reached: set[str] = set()
    to_read = [test]
    while to_read:
        function = functions[to_read.pop()]
        for argument in function.args.args:
            if argument.arg not in reached:
                reached.add(argument.arg)
                if argument.arg in functions:
                    to_read.append(argument.arg)
    return reached


STEPS_FULL = "tests/toolbox/test_steps_explore_full.py"
# test_steps_explore_full.py's fill tests, which move to the small example; the file's other
# tests read the full explore walk (`explored_full`), since only the full example plants what
# they hold.
FILL_TESTS = ("test_a_fill_is_proposed_past_10_percent_ranked_by_the_rows_each_column_costs",
              "test_an_accepted_fill_fills_its_columns_beside_their_indicators_with_lineage",
              "test_the_models_read_the_rows_a_fill_keeps")


@pytest.mark.parametrize("test", FILL_TESTS)
def test_the_full_steps_fill_tests_read_the_small_example(test: str) -> None:
    assert "explored_full" not in fixtures_reached(STEPS_FULL, test)


def test_the_full_steps_tests_still_read_the_full_explore_walk() -> None:
    assert "explored_full" in fixtures_reached(
        STEPS_FULL, "test_explore_scores_period_levels_as_separate_segments")


# The end-to-end files' fixtures of the full walks, and its resume and edit runs, which move to
# the small example.
END_TO_END_FULL_FIXTURES = frozenset({"study", "prepared", "staffing_prepared", "explored",
                                      "described", "searched", "estimated", "experimented",
                                      "forecasted"})
RESUME_AND_EDIT_TESTS = (
    "test_a_run_stopped_inside_a_step_carries_on_and_writes_the_same_report",
    "test_explore_stopped_mid_search_carries_on_and_writes_the_same_report",
    "test_a_dashboard_edit_changes_what_the_next_go_does")


@pytest.mark.parametrize("test", RESUME_AND_EDIT_TESTS)
def test_end_to_end_s_resume_and_edit_runs_read_the_small_example(test: str) -> None:
    test_file = end_to_end_file_of(test)
    assert fixtures_reached(test_file, test) & END_TO_END_FULL_FIXTURES == set()
    assert "prepared-small-example" in run_tests.walks_read([test_file])[test_file]


def test_the_searched_variant_s_file_is_folded_into_the_full_report_tests() -> None:
    assert not (TOOLBOX_TESTS / "test_report_explore_searched.py").exists()
    full = (TOOLBOX_TESTS / "test_report_explore_full.py").read_text(encoding="utf-8")
    assert "def test_the_example_at_default_shows_each_target_s_search_path(" in full


def test_copied_build_refuses_a_name_the_registry_does_not_hold(
        tmp_path_factory: pytest.TempPathFactory, tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(walked_runs.CACHE_VARIABLE, str(tmp_path / "cache"))
    built = []
    with pytest.raises(ValueError, match="never-registered") as refused:
        walked_runs.copied_build(tmp_path_factory, "never-registered", built.append,
                                 tmp_path / "into")
    assert "tools/test_registry.py" in str(refused.value)
    assert built == []


# --- Each walk's sources -------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(TODAY_S_WALKS))
def test_each_walk_s_sources_are_its_builder_s_import_closure(name: str) -> None:
    sources = set(test_registry.sources_of(name))
    builder = (ROOT / test_registry.WALKS[name].builder).resolve()
    assert builder in sources
    assert (TOOLBOX_TESTS / "walked_runs.py").resolve() in sources
    followed = {(ROOT / path).resolve() for path in test_registry.WALKS[name].follows}
    assert followed <= sources
    modules = sources - followed
    assert all(source.is_relative_to(ROOT / "tests") for source in modules)
    for source in modules:
        assert modules_imported_by(source) <= modules, source


@pytest.mark.parametrize("name", sorted(BUILT_IN_EXPLORE_WALKS))
def test_a_walk_explore_walks_builds_reads_test_run_plan(name: str) -> None:
    sources = set(test_registry.sources_of(name))
    assert (TOOLBOX_TESTS / "explore_walks.py").resolve() in sources
    assert (TOOLBOX_TESTS / "test_run_plan.py").resolve() in sources


def test_a_walk_built_in_a_test_file_reads_that_file_and_explore_walks() -> None:
    sources = set(test_registry.sources_of("compared-small-example"))
    assert (TOOLBOX_TESTS / "test_comparing_runs_paired.py").resolve() in sources
    assert (TOOLBOX_TESTS / "explore_walks.py").resolve() in sources


def test_a_walk_s_build_is_named_by_the_fingerprint_of_its_import_closure(
        tmp_path_factory: pytest.TempPathFactory, tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch) -> None:
    cache = tmp_path / "cache"
    monkeypatch.setenv(walked_runs.CACHE_VARIABLE, str(cache))
    # Any registered walk, its build stubbed: named here by no constant, so `walks_read`
    # counts this file a reader of none.
    name = sorted(test_registry.WALKS)[0]

    def build(tree: Path) -> None:
        tree.mkdir(parents=True)
        (tree / "made.txt").write_text("made", encoding="utf-8")

    into = walked_runs.copied_build(tmp_path_factory, name, build, tmp_path / "into")
    assert (into / "made.txt").read_text(encoding="utf-8") == "made"
    fingerprint = walked_runs.fingerprint_of(tuple(test_registry.sources_of(name)))
    assert (cache / f"{name}-{fingerprint}" / walked_runs.DONE_FILE).is_file()


def test_reading_a_kept_build_touches_its_done_file(
        tmp_path_factory: pytest.TempPathFactory, tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch) -> None:
    # The prune (`_remove_old`, and dev.yml's walk cache step) keeps a build by its `done`
    # file's time, so a read, not only a build, must move it on.
    cache = tmp_path / "cache"
    monkeypatch.setenv(walked_runs.CACHE_VARIABLE, str(cache))
    name = sorted(test_registry.WALKS)[0]
    fingerprint = walked_runs.fingerprint_of(tuple(test_registry.sources_of(name)))
    done = cache / f"{name}-{fingerprint}" / walked_runs.DONE_FILE
    (done.parent / walked_runs.TREE).mkdir(parents=True)
    done.touch()
    unused = time.time() - (walked_runs.UNUSED_DAYS + 1) * 86_400
    os.utime(done, (unused, unused))
    built = []

    walked_runs.copied_build(tmp_path_factory, name, built.append, tmp_path / "into")
    assert built == []
    assert done.stat().st_mtime > time.time() - 60


def test_the_prune_passes_a_folder_another_session_removes_first(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    part, unused = tmp_path / "walk.part-1", tmp_path / "walk"
    for folder in (part, unused):
        folder.mkdir()
    (unused / walked_runs.DONE_FILE).touch()
    stat_of = Path.stat

    def gone(path: Path, **options: object) -> os.stat_result:
        if path in (part, unused / walked_runs.DONE_FILE):
            raise FileNotFoundError(path)
        return stat_of(path, **options)

    monkeypatch.setattr(Path, "stat", gone)
    walked_runs._remove_old(tmp_path)


# --- The non-Python Toolbox files ----------------------------------------------------------


def test_every_non_python_toolbox_file_is_mapped_to_tests_that_exist() -> None:
    non_python = {name for name in toolbox_registry.FILES if not name.endswith(".py")}
    assert set(test_registry.NON_PYTHON_TESTS) == non_python
    for name, tests in test_registry.NON_PYTHON_TESTS.items():
        assert tests, name
        for test in tests:
            assert (ROOT / test).is_file(), f"{name}: {test}"


@pytest.mark.parametrize(("name", "test"), [
    ("dashboard.html", "tests/toolbox/test_dashboard.py"),
    ("guide.html", "tests/repo/test_build_guide.py"),
    ("rules.json", "tests/toolbox/test_rules.py"),
])
def test_a_non_python_file_maps_to_the_test_that_reads_it(name: str, test: str) -> None:
    assert test in test_registry.NON_PYTHON_TESTS[name]


# --- The level rules -----------------------------------------------------------------------


def test_the_levels_each_hold_the_one_before_it() -> None:
    assert test_registry.LEVELS == ("near", "standard", "full")


def test_near_reads_no_walk_standard_the_small_ones_and_full_every_one() -> None:
    small = {name for name, walk in test_registry.WALKS.items() if walk.size == "small"}
    assert test_registry.walks_in("near") == frozenset()
    assert test_registry.walks_in("standard") == small
    assert test_registry.walks_in("full") == set(test_registry.WALKS)


def test_standard_leaves_out_the_end_to_end_readme_scaling_and_memory_tests() -> None:
    assert {*END_TO_END_FILES.values(), "tests/repo/test_readme.py",
            "tests/toolbox/test_scaling.py", "tests/toolbox/test_memory_budget.py"
            } <= set(test_registry.LEFT_OUT_OF_STANDARD_FILES)
    assert {"scaling", "memory"} <= set(test_registry.LEFT_OUT_OF_STANDARD_MARKS)
    for test in test_registry.LEFT_OUT_OF_STANDARD_FILES:
        assert (ROOT / test).is_file(), test


# --- The contract lists --------------------------------------------------------------------


def test_the_chart_modules_are_every_chart_module() -> None:
    assert set(test_registry.CHART_MODULES) == {path.stem
                                                for path in TOOLBOX.glob("charts_*.py")}


def test_the_workflows_reports_and_steps_are_one_module_each() -> None:
    workflows = workflow_names()
    assert set(test_registry.WORKFLOW_REPORTS) == {f"report_{name}" for name in workflows}
    assert set(test_registry.WORKFLOW_STEPS) == {f"steps_{name}" for name in workflows}
    for module in (*test_registry.WORKFLOW_REPORTS, *test_registry.WORKFLOW_STEPS):
        assert (TOOLBOX / f"{module}.py").is_file(), module


def test_each_method_with_a_guide_entry_has_one() -> None:
    entries = set(test_registry.GUIDE_ENTRIES)
    # The methods test_designs.py and test_report_forecast.py each check today.
    assert {"factorial-designs", "aliasing", "sample-ratio-mismatch", "lenth-pse",
            "seasonal-naive", "ets", "arima", "stl", "mase", "rolling-origin"} <= entries
    for name in entries:
        assert (ROOT / "docs" / "guide" / f"{name}.md").is_file(), name


def test_the_copilot_files_are_every_copilot_file() -> None:
    assert set(test_registry.COPILOT_FILES) == {path.name
                                                for path in (ROOT / "copilot").iterdir()}


def test_each_release_s_copilot_index_names_files_start_here_loads() -> None:
    assert {"0.3", "0.4"} <= set(test_registry.COPILOT_INDEXES)
    start_here = (ROOT / "copilot" / "00-start-here.md").read_text(encoding="utf-8")
    for release, files in test_registry.COPILOT_INDEXES.items():
        assert files, release
        for name in files:
            assert name in test_registry.COPILOT_FILES, f"{release}: {name}"
            assert re.search(rf"\b{name[:2]}\b", start_here), f"{release}: {name}"
