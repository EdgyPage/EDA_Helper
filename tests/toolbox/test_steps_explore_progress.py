"""The lines explore's run record holds inside a long step, every sitting's, and the Progress
lines printed from them, read from the small example's explore run
(`explore_walks.walked_example`, the walk `test_steps_explore.py` reads too).
"""

from __future__ import annotations

import contextlib
import io
import re
import shutil
from pathlib import Path

import pytest

from eda_helper import steps_explore_models
from eda_helper import run_summary
from eda_helper.records import RunSummaryRow, StepInputs, StepResult

from test_run_summary import recorded_lines
from explore_walks import (COSTS, edit_run_file, Explored, explored_example, fewer_resamples,
                           go_to_the_end, HYPOTHESES, keep_hypotheses_predictors,
                           new_explore_run, opened_run, SMALL_SUITE, stub_report_in_place,
                           SUITE_ADD, TARGETS, UNITS)


@pytest.fixture(scope="module")
def explored(tmp_path_factory: pytest.TempPathFactory) -> Explored:
    """The same explore run of a smaller example (`prepared_small_example`) fitting only
    SMALL_SUITE: for the tests that read the run's shape (its stops, files, ids and wording),
    not what it finds."""
    return explored_example(tmp_path_factory, tmp_path_factory.mktemp("example-small"),
                            small=True)


# --- The lines inside a long step, every sitting, and Progress lines (0.5 ticket 03) ----------


# A line inside a step: its piece names its Target, what ended and its count, as
# "order_value · knn fit 9/14" (D03).
INNER_PIECE = re.compile(r"(?P<target>[^ ·]+) · (?P<what>.+) (?P<k>\d+)/(?P<n>\d+)")
# A printed Progress line starts with the time its line ended.
PROGRESS = re.compile(r"\[\d\d:\d\d:\d\d\] ")


def inner_lines(run_folder: Path) -> list[dict[str, object]]:
    """Each line of the run's record that is inside a step's piece, in the order written."""
    return [line for line in recorded_lines(run_folder) if " · " in line["piece"]]


def models_sittings(run_folder: Path) -> list[int]:
    """The sittings that ran explore's models step, by its piece's line."""
    return [line["sitting"] for line in recorded_lines(run_folder)
            if line["step"] == "models" and line["piece"] == "all"]


def test_a_walk_stopped_at_the_models_decision_and_carried_on_keeps_both_sittings(
        explored: Explored) -> None:
    # accept_all decides the models' Proposals at that stop, so the step runs again (D02).
    sittings = models_sittings(explored.run_folder)
    assert len(sittings) == 2 and sittings[0] < sittings[1], sittings


def test_each_inner_line_names_its_target_what_ended_and_its_count(explored: Explored) -> None:
    lines = inner_lines(explored.run_folder)
    assert lines
    for line in lines:
        found = INNER_PIECE.fullmatch(line["piece"])
        assert found is not None, line["piece"]
        assert found["target"] in TARGETS, line["piece"]
        assert 1 <= int(found["k"]) <= int(found["n"]), line["piece"]


@pytest.mark.slow
def test_each_sitting_of_the_models_step_holds_each_target_s_fits_and_search_stages(
        explored: Explored, tmp_path: Path) -> None:
    # The small walk's search is off, so the search runs in a run of its own
    # (`new_explore_run`'s `search`), on a copy of the walk's prepared Study. The Target gate is
    # off: the example draws `priority` at random, so the gate would stop its search.
    folder = tmp_path / "study"
    shutil.copytree(explored.study_folder, folder)
    run = new_explore_run(folder, TARGETS, slug="searched", hypotheses=HYPOTHESES,
                          grouping=["site"], suite_add=SUITE_ADD, units=UNITS, costs=COSTS,
                          search="default")
    edit_run_file(run._folder, lambda content: content["suite"].update(
        only=SMALL_SUITE, budget="2 minutes", rounds="off"))
    with stub_report_in_place([]), fewer_resamples():
        go_to_the_end(run, keep_hypotheses_predictors)
    lines = [line for line in inner_lines(run._folder) if line["step"] == "models"]
    for sitting in models_sittings(run._folder):
        for target in TARGETS:
            pieces = [INNER_PIECE.fullmatch(line["piece"]) for line in lines
                      if line["sitting"] == sitting
                      and line["piece"].startswith(f"{target} · ")]
            fits = [found for found in pieces if found["what"].endswith(" fit")]
            searched = [found for found in pieces if re.search(r"\bsearch\b", found["what"])]
            assert fits, (sitting, target)
            assert searched, (sitting, target)
            # Each fit is counted once, 1 to n, against the same n.
            assert sorted(int(found["k"]) for found in fits) == list(
                range(1, int(fits[0]["n"]) + 1)), (sitting, target)
            assert {found["n"] for found in fits} == {fits[0]["n"]}, (sitting, target)


def test_segments_and_confirmation_hold_lines_inside_each_target_s_piece(
        explored: Explored) -> None:
    lines = inner_lines(explored.run_folder)
    for step in ("segments_and_leads", "confirmation"):
        for target in TARGETS:
            assert any(line["step"] == step and line["piece"].startswith(f"{target} · ")
                       for line in lines), (step, target)


def test_the_printed_progress_lines_are_the_run_summary_s_inner_lines_one_for_one(
        explored: Explored) -> None:
    # D03: a run prints no progress it doesn't record, and each inner line is printed.
    printed = [text.strip() for go in explored.printed for text in go.splitlines()
               if PROGRESS.match(text.strip())]
    recorded = [run_summary.progress_line(RunSummaryRow(
        **{key: value for key, value in line.items() if key != "title"}))
        for line in inner_lines(explored.run_folder)]
    assert recorded
    assert printed == recorded


def test_a_crash_inside_the_models_step_keeps_the_lines_written_before_it(
        explored: Explored, tmp_path: Path) -> None:
    folder = tmp_path / "study"
    shutil.copytree(explored.study_folder, folder)
    run = opened_run(folder, "first-look-explore")
    # The leaderboard's size changes, so the models step and those after it run again.
    edit_run_file(run._folder, lambda content: content["suite"].update(leaderboard=11))
    before = len(recorded_lines(run._folder))
    real_models_of = steps_explore_models._models_of

    def crashes_at_late(inputs: StepInputs, target: str, **options: object) -> StepResult:
        if target == "late":
            raise MemoryError("the kernel ran out of memory")
        return real_models_of(inputs, target, **options)

    with stub_report_in_place([]), fewer_resamples(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(steps_explore_models, "_models_of", crashes_at_late)
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), pytest.raises(MemoryError):
            run.go()
    written = recorded_lines(run._folder)[before:]
    assert any(line["step"] == "models" and line["piece"].startswith("order_value · ")
               and INNER_PIECE.fullmatch(line["piece"]) for line in written), written
    assert not any(line["piece"].startswith("late · ") for line in written)
