"""End to end: explore's run on the example Study, the README tutorial's run, and a narrow
explore stopped mid-search on the small example (`end_to_end` says what every end-to-end file
checks).
"""

from __future__ import annotations

import re

import pytest

from eda_helper import page, run_file, run_plan, wording
from eda_helper.study import Study
from end_to_end import (assert_prior_exposure, comparable_text_of, Ran, tutorial_unwritten,
                        walk_folder)
from explore_walks import (decide_the_dates, edit_run_file, explored_study, fewer_resamples,
                           go_to_the_end, new_run, opened_run, opened_study,
                           prepared_small_example, run_folder_in)
from test_steps_explore_search import StoppedSearch, stage_fits_counted
# The tests every end-to-end file runs on its RUNS (`end_to_end.pytest_generate_tests`), and
# the fixture giving each its run (`end_to_end.named_run`).
from end_to_end import (  # noqa: F401 (collected here)
    named_run, pytest_generate_tests,
    test_each_report_lists_every_step_s_run_time_and_memory_peak,
    test_each_report_passes_every_report_check, test_each_report_rebuilds_from_checkpoints,
    test_each_run_is_of_its_workflow, test_every_citation_and_packet_link_opens_its_file,
    test_every_step_keeps_far_under_the_memory_budget_on_the_example)

RUNS = ("explored",)


@pytest.fixture(scope="module")
def explored(tmp_path_factory: pytest.TempPathFactory) -> Ran:
    folder = explored_study(tmp_path_factory, walk_folder(tmp_path_factory, "explore"))
    return Ran(run=opened_run(folder, run_folder_in(folder).name), workflow="explore")


@pytest.fixture(scope="module")
def small_study(tmp_path_factory: pytest.TempPathFactory) -> Study:
    """The small example prepared (`prepared_small_example`), prepare's small walk, which
    explore's small walk is built on too: no other Workflow's walk, so this file shards apart
    from theirs."""
    return opened_study(prepared_small_example(tmp_path_factory,
                                               walk_folder(tmp_path_factory, "small")))


def test_explore_is_the_run_the_readme_tutorial_walks(explored: Ran) -> None:
    assert tutorial_unwritten(explored, "objective") == []


def test_explore_has_two_targets_a_declared_hypothesis_and_site_as_its_grouping(
        explored: Ran) -> None:
    content = run_file.read_run_file(explored.folder / "run.json")
    assert len(content["objective"]["targets"]) >= 2
    assert content["objective"]["hypotheses"]
    assert content["columns"]["grouping_columns"] == ["site"]


def test_explore_finds_the_lead_planted_at_harbour(explored: Ran) -> None:
    assert "Clean datasets: clean-orders-1." in explored.text  # prepare's, which it reads
    assert "site = harbour" in explored.text
    # A partial Lead as the Leads part shows it (wording.PARTIAL_LEAD_SHOWN).
    shown = page.escaped_text(f"{wording.PARTIAL_LEAD_SHOWN}for qualitative research")
    assert shown in explored.text


# --- A run stopped mid-search, and run again --------------------------------------------------


STAGE_FITS_BEFORE_THE_STOP = 2
# The narrow explore both runs of the stopped search's test make: one Target, one model and a
# small budget, so each spends little beyond its guided search's stage fits, which its
# stand-ins make whatever models the suite names.
NARROW_SUITE = {"only": ["ols"], "budget": "2 minutes", "interaction_models": 1}


def explore_the_orders_narrowly(content: dict[str, object]) -> None:
    content["objective"]["question"] = "What goes with an order's value?"
    content["objective"]["targets"] = [
        {"target": "order_value", "predictors": ["site", "channel", "priority", "items"],
         "notes": ""}]
    content["inputs"]["clean_datasets"] = ["clean-orders-1"]
    content["suite"].update(NARROW_SUITE)


def decided_on_any_day(done: Ran) -> str:
    """`comparable_text_of` the run, the days its Decisions were given set aside: two runs
    answered at their stops may answer on either side of midnight."""
    text = comparable_text_of(done)
    decisions = run_file.read_run_file(done.folder / "run.json")["decisions"]
    for day in {decision["date"] for decision in decisions.values()}:
        text = re.sub(rf"(</b> on |<td>){re.escape(day)}\b", r"\1<day>", text)
    return text


def test_explore_stopped_mid_search_carries_on_and_writes_the_same_report(
        small_study: Study) -> None:
    # Two narrow explore runs started the same way, one never stopped and one stopped
    # mid-search: each with its Decisions answered at its stops, since Decisions given before
    # the first go change which stages the search tries, and its plans reading no earlier
    # finished run's rates, since its Search plan's fits follow them.
    with fewer_resamples(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(run_plan, "earlier_rates", lambda *args: [])
        never_stopped = new_run(small_study._folder, "explore", "narrow")
        edit_run_file(never_stopped._folder, explore_the_orders_narrowly)
        with stage_fits_counted() as whole:
            go_to_the_end(never_stopped, decide_the_dates)
        unstopped = Ran(never_stopped, "explore")
        run = new_run(small_study._folder, "explore", "narrow")
        edit_run_file(run._folder, explore_the_orders_narrowly)
        with (stage_fits_counted(stop_after=STAGE_FITS_BEFORE_THE_STOP),
              pytest.raises(StoppedSearch, match="mid-search")):
            go_to_the_end(run, decide_the_dates)
        assert not (run._folder / "overview.html").is_file()
        with stage_fits_counted() as after:
            printed = go_to_the_end(run, decide_the_dates)
        resumed = Ran(run, "explore")
    assert "done before, kept from its Checkpoint." in printed[0]
    assert after.made == whole.made - STAGE_FITS_BEFORE_THE_STOP, (
        "the stage fits made before the stop, kept from their Checkpoints")
    assert_prior_exposure(resumed, unstopped)
    assert decided_on_any_day(resumed) == decided_on_any_day(unstopped)
