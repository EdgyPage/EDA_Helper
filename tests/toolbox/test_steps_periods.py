"""periods' steps, `eda_helper/steps_periods.py` (build ticket 42), run through the runner
(ticket 37) as a person runs them: `go`, a Decision on the Run plan, `go` again, then a
Decision on each Period column proposed, and `go` to the end.

The tests make a small synthetic dated Clean dataset with Periods the test plants, written
as prepare exports one. periods' Report is ticket 46's, so each run here writes a stub Report in
its place. prepare and then periods on the example Study (`eh.example_study`), with each step's
memory, is `test_end_to_end_periods.py`'s.
"""

from __future__ import annotations

import ast
import contextlib
import csv
import dataclasses
import io
import json
import re
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import report_checks
from eda_helper import cache, clean_dataset, leads, period_search, run_file, run_plan
from eda_helper import period_tests, steps_effects, steps_periods
from eda_helper import (steps_explore, steps_explore_confirmation,
                        steps_explore_control_charts, steps_explore_dataset,
                        steps_explore_distributions, steps_explore_drift,
                        steps_explore_features, steps_explore_grid, steps_explore_interactions,
                        steps_explore_model_cards, steps_explore_model_costs,
                        steps_explore_model_details, steps_explore_model_fills,
                        steps_explore_model_intervals, steps_explore_model_leaderboards,
                        steps_explore_model_replay, steps_explore_model_rows,
                        steps_explore_model_sizes, steps_explore_model_time_to_event,
                        steps_explore_models, steps_explore_node_gains, steps_explore_pruning,
                        steps_explore_run_plan, steps_explore_search,
                        steps_explore_search_candidates,
                        steps_explore_search_families, steps_explore_search_fits,
                        steps_explore_search_gate, steps_explore_search_halving,
                        steps_explore_search_lists, steps_explore_search_moves,
                        steps_explore_search_neighbours, steps_explore_search_path,
                        steps_explore_search_rounds,
                        steps_explore_segments)
from eda_helper import steps_prepare, wording, workflows
from eda_helper.clean_dataset import open_clean_dataset
from eda_helper.run_log.lineage import lineage_of, read_lineage
from eda_helper.records import StepInputs
from eda_helper.refusals import Refused
from eda_helper.run import Run
from eda_helper.suite_control_charts import weekly_chart_of

import scaling
from test_run_summary import stated_work_not_counted

CLEAN = "clean-shifts-1"
# A Monday, the first day of ISO year 2024; 104 weeks run to 2025-12-28, two full ISO years.
FIRST_MONDAY = "2024-01-01"
WEEKS = 104
ROWS_PER_DAY = 6
# The planted Periods along the timeline: their lengths in weeks, and the level of `volume` in
# each, and the first day of each.
PLANTED_WEEKS = [30, 22, 30, 22]
PLANTED_LEVELS = [0.0, 3.0, 1.0, 4.0]
PLANTED_FIRSTS = ["2024-01-01", "2024-07-29", "2024-12-30", "2025-07-28"]
TYPES = {
    "shift_date": {"type": "date"},
    "site": {"type": "categorical"},
    "region": {"type": "categorical"},
    "worker_id": {"type": "identifier"},
    "volume": {"type": "numeric"},
    "channel": {"type": "categorical"},
    "staffing": {"type": "numeric"},
}


@contextlib.contextmanager
def stub_report_in_place() -> Iterator[None]:
    """periods' Workflow (and prepare's, for the example) with a stub Report."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "periods",
                      dataclasses.replace(workflows.PERIODS,
                                          report=report_checks.stub_report, topics=()))
        patch.setitem(workflows.WORKFLOWS, "prepare",
                      dataclasses.replace(workflows.PREPARE,
                                          report=report_checks.stub_report, topics=()))
        yield


def printed_by(call: Callable[[], None]) -> str:
    """What `call` prints."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        call()
    return printed.getvalue()


def read_content(run: Run) -> dict[str, object]:
    """The run's Run file."""
    return run_file.read_run_file(run._folder / "run.json")


def edit_run_file(run: Run, change: Callable[[dict[str, object]], None]) -> None:
    """Change the run's Run file by hand, as a text editor would."""
    content = read_content(run)
    change(content)
    run_file.write_run_file(content, run._folder / "run.json")


def proposals_of(run: Run, step: str) -> dict[str, dict[str, object]]:
    """The run's Proposals made by `step`, by id."""
    return {proposal["id"]: proposal for proposal in read_content(run)["proposals"]
            if proposal["step"] == step}


def decide_the_run_plan(run: Run) -> None:
    """Accept the Run plan with a reason, which its warnings need."""
    if "run-plan" not in read_content(run)["decisions"]:
        run.decide("run-plan", "accept", reason="The groups below the floors are expected.")


def go_until_the_period_columns(run: Run) -> list[str]:
    """`go`, accept the Run plan, and `go` again: to the stop at the Period columns'
    Proposals, or to the end where none is proposed. What each `go` printed."""
    printed = [printed_by(run.go)]
    printed_by(lambda: decide_the_run_plan(run))
    printed.append(printed_by(run.go))
    return printed


def go_to_the_end(run: Run) -> list[str]:
    """`go_until_the_period_columns`, then `accept_all` and `go` until the run is done."""
    printed = go_until_the_period_columns(run)
    for _ in range(3):
        if "The run is done" in printed[-1]:
            return printed
        printed_by(run.accept_all)
        printed.append(printed_by(run.go))
    raise AssertionError("The run never finished:\n" + "\n".join(printed))


def packet_json(run: Run, artifact_id: str) -> dict[str, object]:
    """A test result Artifact the run wrote, as JSON."""
    prefix, name = artifact_id.split(":", 1)
    # The recurring test is available at the Proposal stop, before publication.
    return json.loads((run._folder / "packet" / prefix / f"{name}.json").read_text(
        encoding="utf-8"))


def packet_rows(run: Run, artifact_id: str) -> list[dict[str, str]]:
    """A table Artifact the run wrote, one dict of text per row."""
    prefix, name = artifact_id.split(":", 1)
    folder = report_checks.publication_folder(run._folder)
    with (folder / "packet" / prefix / f"{name}.csv").open(
            encoding="utf-8", newline="") as opened:
        return list(csv.DictReader(opened))


# --- A synthetic dated Clean dataset ----------------------------------------------------------


def shifts_table(volume_of_day: dict[str, np.ndarray], seed: int, *, weeks: int = WEEKS,
                 lead_site: str | None = None, weekend_shift: float = 0.0,
                 rows_per_day: int = ROWS_PER_DAY) -> pd.DataFrame:
    """Shifts as Raw data strings, `rows_per_day` a day for `weeks` weeks from
    `FIRST_MONDAY`, the day's rows shared among the sites `volume_of_day` names: `volume`,
    drawn near its site's level that day (plus `weekend_shift` on Saturdays and Sundays);
    `channel`, a category drawn alike every day; `region`, a column no Run file names as a
    Grouping column; and `staffing`, a Target that follows `volume`, missed five times wider
    at `lead_site`, which no column measures."""
    rng = np.random.default_rng(seed)
    days = pd.date_range(FIRST_MONDAY, periods=7 * weeks, freq="D")
    sites = list(volume_of_day)
    rows = len(days) * rows_per_day
    day_of_row = np.repeat(np.arange(len(days)), rows_per_day)
    site_of_row = np.array(sites)[np.arange(rows) % len(sites)]
    level = np.empty(rows)
    for site, levels in volume_of_day.items():
        here = site_of_row == site
        level[here] = levels[day_of_row[here]]
    weekend = np.asarray(days.day_of_week >= 5)[day_of_row]
    volume = rng.normal(level + weekend_shift * weekend, 1.0)
    noise = np.where(site_of_row == lead_site, 5.0, 1.0)
    staffing = 10 + 2 * volume + rng.normal(0.0, noise)
    return pd.DataFrame({
        "shift_date": days[day_of_row].strftime("%Y-%m-%d"),
        "site": site_of_row,
        "region": np.where(np.arange(rows) % 3 == 0, "upper", "lower"),
        "worker_id": [f"W{number:03d}" for number in rng.integers(0, 200, rows)],
        "volume": [f"{value:.3f}" for value in volume],
        "channel": rng.choice(["web", "phone", "store"], rows),
        "staffing": [f"{value:.3f}" for value in staffing],
    })


def levels_of_periods(period_weeks: list[int], levels: list[float]) -> np.ndarray:
    """Each day's level, Period by Period: `levels[i]` for the `period_weeks[i]` weeks of
    Period i."""
    return np.repeat(np.array(levels, dtype=float), [7 * weeks for weeks in period_weeks])


def parts_of(dates: pd.Series) -> np.ndarray:
    """Each row's part of the Split, whole weeks held out: of every five weeks, the third is
    Validation and the fifth Confirmation."""
    days = pd.to_datetime(dates).to_numpy().astype("datetime64[D]").astype(np.int64)
    week = (days - days.min()) // 7
    return np.select([week % 5 == 2, week % 5 == 4], ["validation", "confirmation"],
                     "training")


def write_shifts(study: Path, table: pd.DataFrame, name: str = CLEAN) -> Path:
    """A Clean dataset of `table` in the Study `study`, as prepare exports one, its Unit key
    `worker_id`."""
    cache_folder = study / f"typed-columns-{name}"
    cache.write_column_cache([table], TYPES, cache_folder)
    prepared = run_file.starting_run_file("prepare")
    prepared["split"]["unit_key"] = "worker_id"
    prepared["split"]["date_column"] = "shift_date"
    prepare_path = study / f"prepare-{name}.json"
    run_file.write_run_file(prepared, prepare_path)
    clean_dataset.write_clean_dataset(
        study / name, cache_folder=cache_folder, cached_columns=list(table), new_columns={},
        part=pd.Series(parts_of(table["shift_date"])),
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepare_path)
    prepare_path.unlink()
    return study / name


def new_periods_run(tmp_path: Path, table: pd.DataFrame, *, grouping: list[str],
                    grain: str = "week") -> Run:
    """A periods run in a new Study holding `table` as its Clean dataset: Target `staffing`
    with the Predictors `volume` and `channel`, along `shift_date`, each Grouping column
    `grouping` names, at `grain`."""
    study = eh.new_study(tmp_path / "study")
    write_shifts(tmp_path / "study", table)
    run = None

    def start() -> None:
        nonlocal run
        run = study.new_run("periods", "shifts")

    printed_by(start)

    def name_the_data(content: dict[str, object]) -> None:
        content["objective"]["targets"] = [
            {"target": "staffing", "predictors": ["volume", "channel"], "notes": ""}]
        content["inputs"]["clean_datasets"] = [CLEAN]
        content["columns"]["period_columns"] = ["shift_date"]
        content["columns"]["grouping_columns"] = grouping
        content["periods"]["grain"] = grain

    edit_run_file(run, name_the_data)
    return run


@dataclasses.dataclass
class Finished:
    """A periods run on planted Periods, run to its end, and what each `go` printed."""

    run: Run
    study_folder: Path
    printed: list[str]


@pytest.fixture(scope="module")
def planted(tmp_path_factory: pytest.TempPathFactory) -> Finished:
    """Planted Periods at the site north and none at south, whose Target is missed five
    times wider; site is the Grouping column, so each site is searched apart."""
    planted_volume = levels_of_periods(PLANTED_WEEKS, PLANTED_LEVELS)
    table = shifts_table({"north": planted_volume, "south": np.full(7 * WEEKS, 2.0)},
                         seed=3, lead_site="south")
    folder = tmp_path_factory.mktemp("planted")
    run = new_periods_run(folder, table, grouping=["site"])
    with stub_report_in_place():
        printed = go_to_the_end(run)
    return Finished(run=run, study_folder=folder / "study", printed=printed)


# --- The Run plan comes first ---------------------------------------------------------------


def test_the_run_plan_is_the_first_stop(tmp_path: Path) -> None:
    table = shifts_table({"north": np.full(7 * 30, 1.0)}, seed=1, weeks=30)
    run = new_periods_run(tmp_path, table, grouping=[])
    with stub_report_in_place():
        printed = printed_by(run.go)
    assert "Step 1 of 6" in printed and "Step 2 of 6" not in printed
    assert list(proposals_of(run, "run_plan_proposal")) == [run_file.RUN_PLAN_ID]


# --- Planted Periods are found, kept and proposed ---------------------------------------------


def test_planted_periods_are_found_kept_and_proposed_as_a_period_column(
        planted: Finished) -> None:
    proposals = proposals_of(planted.run, "period_column_proposal")
    north = proposals["period_column:period_staffing_site_north"]
    labels = north["change"]["periods"]
    assert [label.split("(")[1][:10] for label in labels] == PLANTED_FIRSTS
    assert north["change"]["kind"] == "timeline"
    assert "kept" in north["evidence"] and "Accepting writes" in north["evidence"]


@pytest.mark.slow
def test_three_years_of_a_recurring_period_are_tested_on_the_held_out_year(
        tmp_path: Path) -> None:
    # ISO years 2024 to 2026: 157 weeks, each year low in weeks 1 to 12, high in 13 to 30.
    dates = pd.date_range(FIRST_MONDAY, periods=7 * 157, freq="D")
    week = dates.isocalendar()["week"].to_numpy()
    yearly = np.select([week < 13, week < 31], [0.0, 3.0], 1.0)
    table = shifts_table({"north": yearly}, seed=6, weeks=157)
    run = new_periods_run(tmp_path, table, grouping=[])
    with stub_report_in_place():
        go_until_the_period_columns(run)
    tested = packet_json(run, "test:recurring-test-clean-shifts-1-shift_date-staffing")
    assert tested["years"] == [2024, 2025, 2026]
    assert tested["held_out_year"] == 2026
    assert tested["tested"] is True
    assert tested["proposed"] is True
    assert tested["exploratory_only"] is False
    proposals = proposals_of(run, "period_column_proposal")
    assert "period_column:recurring_period_staffing" in proposals


def test_no_recurring_period_is_proposed_where_the_timeline_test_kept_none(
        tmp_path: Path) -> None:
    # The planted change falls in the same week of both years, so it recurs; with the
    # timeline's test made to keep no Period, the rows are one Period, recurring or not.
    timeline_test = period_tests.timeline_test

    def timeline_test_keeping_none(*args: object) -> period_tests.TimelineTest:
        found = timeline_test(*args)
        return dataclasses.replace(found, kept=False, count=1,
                                   sentence="The data are one Period.")

    table = shifts_table({"north": levels_of_periods(PLANTED_WEEKS, PLANTED_LEVELS)}, seed=3)
    run = new_periods_run(tmp_path, table, grouping=[])
    with stub_report_in_place(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(period_tests, "timeline_test", timeline_test_keeping_none)
        go_until_the_period_columns(run)
    found = packet_json(run, "test:recurring-clean-shifts-1-shift_date-staffing")
    assert found["proposed"] is True
    tested = packet_json(run, "test:recurring-test-clean-shifts-1-shift_date-staffing")
    assert tested["proposed"] is False
    assert tested["exploratory_only"] is False
    assert tested["sentences"][-1] == steps_periods.NO_TIMELINE_PERIOD_WORDS
    assert proposals_of(run, "period_column_proposal") == {}
    (summary,) = packet_rows(run, steps_periods.PERIOD_COLUMNS_ID)
    assert summary["proposed"] == ""


def test_a_search_with_no_periods_is_one_period_and_proposes_no_column(
        tmp_path: Path) -> None:
    table = shifts_table({"north": np.full(7 * WEEKS, 1.0)}, seed=5)
    run = new_periods_run(tmp_path, table, grouping=[])
    with stub_report_in_place():
        printed = go_until_the_period_columns(run)
    assert "The run is done" in printed[-1]
    assert proposals_of(run, "period_column_proposal") == {}
    (summary,) = packet_rows(run, steps_periods.PERIOD_COLUMNS_ID)
    assert "one Period" in summary["sentence"]
    assert summary["proposed"] == ""
    assert not (run._folder.parent / "periods-shifts-1").exists()


# --- Each step's stated work ------------------------------------------------------------------


def test_each_periods_step_leaves_no_size_of_its_stated_cost_not_known(
        planted: Finished) -> None:
    # Each search's weeks, series and years are the step's own counts.
    assert stated_work_not_counted(planted.run._folder) == []


# --- The accepted Period column is a Derived set ----------------------------------------------


def test_the_accepted_period_column_lands_as_a_derived_set_row_for_row(
        planted: Finished) -> None:
    folder = planted.study_folder / "periods-shifts-1"
    assert "Wrote the Derived set periods-shifts-1" in planted.printed[-1]
    columns = open_clean_dataset(folder)
    clean_rows = cache.read_column_index(planted.study_folder / CLEAN)["rows"]
    north = columns["period_staffing_site_north"]
    assert len(north) == clean_rows
    sites = open_clean_dataset(planted.study_folder / CLEAN, ["site"])["site"]
    # Only the rows of the Segment searched are labelled; every other row is "outside".
    assert set(north[(sites == "south").to_numpy()]) == {period_search.OUTSIDE}
    assert period_search.OUTSIDE not in set(north[(sites == "north").to_numpy()])
    lineage, _ = read_lineage(folder)
    entry = lineage_of(lineage, "period_staffing_site_north")[-1]
    assert entry.decision_id == "period_column:period_staffing_site_north"
    assert "kept by the block permutation test" in entry.reason
    # Seen in two years only, the recurring column's Lineage says it was never tested.
    recurring = lineage_of(lineage, "recurring_period_staffing_site_north")[-1]
    assert "never tested on a held-out year" in recurring.reason
    assert "kept by" not in recurring.reason
    tested = packet_json(planted.run,
                         "test:timeline-clean-shifts-1-shift_date-staffing-site-north")
    assert isinstance(tested["fragile_first_steps"], list)
    assert tested["cut_short_weeks"] == []


def test_a_later_explore_run_can_name_the_period_column(planted: Finished) -> None:
    explore = run_file.starting_run_file("explore")
    explore["objective"]["targets"] = [{"target": "staffing", "predictors": ["volume"],
                                        "notes": ""}]
    explore["inputs"]["clean_datasets"] = [CLEAN]
    explore["inputs"]["derived_sets"] = ["periods-shifts-1"]
    explore["columns"]["period_columns"] = ["period_staffing_site_north"]
    plan = run_plan.run_plan_result(StepInputs(run_file=explore,
                                               study_folder=planted.study_folder), "explore")
    (proposal,) = plan.proposals
    assert proposal.refuse == []


def test_each_target_is_shown_per_period_once_the_column_is_accepted(
        planted: Finished) -> None:
    shown = packet_rows(planted.run, "table:targets-by-period-period_staffing_site_north")
    assert {row["target"] for row in shown} == {"staffing"}
    assert [row["period"] for row in shown][-1] == period_search.OUTSIDE
    assert len(shown) == len(PLANTED_WEEKS) + 1


# --- Named Segments are searched apart; nothing else is -------------------------------------


def test_a_named_segment_is_searched_apart_and_an_unnamed_one_is_not(
        planted: Finished) -> None:
    searches = packet_json(planted.run, steps_periods.SEARCHES_ID)["searches"]
    segments = [search["segment"] for search in searches]
    assert segments == [None, "site = north", "site = south"]
    assert not any("region" in str(search["segment"]) for search in searches)
    summary = {row["segment"]: row for row in packet_rows(planted.run,
                                                          steps_periods.PERIOD_COLUMNS_ID)}
    assert "one Period" in summary["site = south"]["sentence"]
    # The planted change falls in the same week of both years, so it also recurs: seen in
    # two years, a recurring Period column is proposed as exploratory only.
    assert summary["site = north"]["proposed"] == (
        "period_staffing_site_north, recurring_period_staffing_site_north")
    assert summary["site = south"]["proposed"] == ""
    # What accepting an exploratory column means is said where it is proposed.
    recurring = proposals_of(planted.run, "period_column_proposal")[
        "period_column:recurring_period_staffing_site_north"]
    assert steps_periods.EXPLORATORY_COLUMN_WORDS in recurring["evidence"]
    # south has no Periods, so it is offered no column of its own.
    proposals = proposals_of(planted.run, "period_column_proposal")
    assert not any("south" in proposal_id for proposal_id in proposals)


# --- The Grouping column by week grid, with its Leads -----------------------------------------


def test_the_grid_gives_each_group_s_size_week_by_week(planted: Finished) -> None:
    grid = packet_rows(planted.run, "table:grid-clean-shifts-1-shift_date-site")
    clean_rows = cache.read_column_index(planted.study_folder / CLEAN)["rows"]
    assert sum(int(row["rows"]) for row in grid) == clean_rows
    assert {row["group"] for row in grid} == {"north", "south"}
    assert len({row["week"] for row in grid}) == WEEKS
    assert all(int(row["validation_rows"]) <= int(row["rows"]) for row in grid)


def test_the_grid_raises_a_lead_where_every_model_misses_more(planted: Finished) -> None:
    found = packet_rows(planted.run, "table:leads-clean-shifts-1-staffing-site")
    assert [row["segment"] for row in found] == ["site = south"]
    sentence = found[0]["sentence"]
    assert sentence.startswith("Partial Lead for qualitative research")
    assert "not testable with this much history" in sentence
    captions = []
    for path in sorted((planted.run._folder / "checkpoints").glob("*.json")):
        captions += texts_in(json.loads(path.read_text(encoding="utf-8")))
    # A Lead's claim counts its group's rows, not every Validation row.
    claims = []
    for path in sorted((planted.run._folder / "checkpoints").glob("*.json")):
        claims += claims_in(json.loads(path.read_text(encoding="utf-8")))
    claims = [claim for claim in claims if claim["text"].startswith("Partial Lead")]
    assert claims
    validation_rows = sum(int(row["validation_rows"]) for row in packet_rows(
        planted.run, "table:grid-clean-shifts-1-shift_date-site") if row["group"] == "south")
    assert {claim["n"] for claim in claims} == {validation_rows}
    leads_captions = [text for text in captions if text.startswith("The Leads among")]
    assert leads_captions
    assert all(leads.GAP_CLOSED_WORDS in caption for caption in leads_captions)


# --- Control charts week by week --------------------------------------------------------------


def test_a_measured_predictor_with_many_rows_a_week_is_charted_by_its_weekly_means(
        planted: Finished) -> None:
    chart = packet_rows(planted.run,
                        "table:control-chart-clean-shifts-1-shift_date-volume-i_mr")
    values = [row for row in chart if row["panel"] == "value"]
    assert len(values) == WEEKS
    assert {row["rows"] for row in values} == {str(7 * ROWS_PER_DAY)}
    # As the chart holds them, the rows left out with no value and the notes on its limits.
    assert {row["rows_missing"] for row in chart} == {"0"}
    assert {row["notes"] for row in chart} == {""}


def test_a_measured_predictor_with_a_few_rows_a_week_is_charted_by_its_weekly_means_too(
        tmp_path: Path) -> None:
    # 0.2 ticket 19, Q9: each week's mean on an I-MR chart in place of any weekly X-bar
    # chart, here the X-bar and R chart that 7 rows a week would take.
    table = shifts_table({"north": np.full(7 * 30, 1.0)}, seed=4, weeks=30)
    one_a_day = table.iloc[::ROWS_PER_DAY].reset_index(drop=True)
    run = new_periods_run(tmp_path, one_a_day, grouping=[])
    with stub_report_in_place():
        go_until_the_period_columns(run)
    charts = sorted(path.stem for path in (run._folder / "packet" / "table").glob(
        "control-chart-*-volume-*.csv"))
    assert charts == ["control-chart-clean-shifts-1-shift_date-volume-i_mr"]
    chart = packet_rows(run, "table:control-chart-clean-shifts-1-shift_date-volume-i_mr")
    values = [row for row in chart if row["panel"] == "value"]
    assert len(values) == 30
    assert {row["rows"] for row in values} == {"7"}


# --- Day grain: day-of-week groups ------------------------------------------------------------


def test_at_day_grain_day_of_week_groups_are_tested_and_proposed(tmp_path: Path) -> None:
    table = shifts_table({"north": np.full(7 * 20, 1.0)}, seed=9, weeks=20, weekend_shift=3.0)
    run = new_periods_run(tmp_path, table, grouping=[], grain="day")
    with stub_report_in_place():
        go_until_the_period_columns(run)
    proposal = proposals_of(run, "period_column_proposal")[
        "period_column:day_group_staffing"]
    assert proposal["change"]["periods"] == ["Mon, Tue, Wed, Thu, Fri", "Sat, Sun"]


# --- Refusals ---------------------------------------------------------------------------------


def test_the_leads_models_leave_out_the_rows_the_split_left_out(tmp_path: Path) -> None:
    # Build 54: periods' Leads fitted and scored on the rows the Split marks to leave out
    # (buffer rows beside a held-out span), which explore's models never read.
    table = shifts_table({"north": np.full(7 * 30, 1.0), "south": np.full(7 * 30, 2.0)},
                         seed=5, weeks=30, lead_site="south")
    study_folder = tmp_path / "study"
    eh.new_study(study_folder)
    cache_folder = study_folder / "typed-columns-shifts"
    cache.write_column_cache([table], TYPES, cache_folder)
    prepared = run_file.starting_run_file("prepare")
    prepared["split"]["unit_key"] = "worker_id"
    prepare_path = tmp_path / "prepare.json"
    run_file.write_run_file(prepared, prepare_path)
    part = pd.Series(parts_of(table["shift_date"]))
    left_out = pd.Series(np.arange(len(table)) % 2 == 0)
    clean_dataset.write_clean_dataset(
        study_folder / CLEAN, cache_folder=cache_folder, cached_columns=list(table),
        new_columns={"split_left_out": left_out}, part=part,
        lineage={"entries": [], "cleaning_scripts": []}, profile={}, run_file=prepare_path)
    sections = {
        "objective": {"question": "", "hypotheses": [], "confidence": 0.95, "targets": [
            {"target": "staffing", "predictors": ["volume", "channel"], "notes": ""}]},
        "inputs": {"clean_datasets": [CLEAN], "derived_sets": [], "raw_data_sources": [],
                   "causal_graphs": []},
        "columns": {"grouping_columns": ["site"], "period_columns": ["shift_date"]}}
    result = steps_periods.dated_clean_dataset(StepInputs(run_file=sections,
                                                          study_folder=study_folder))
    (found,) = [artifact for artifact in result.artifacts
                if artifact.id == "table:leads-clean-shifts-1-staffing-site"]
    kept_validation_rows = int(((part == "validation") & ~left_out).sum())
    assert found.n == kept_validation_rows
    # The grid says that Leads are measured on the rows it counts, so it counts the same.
    (grid,) = [artifact for artifact in result.artifacts
               if artifact.id == "table:grid-clean-shifts-1-shift_date-site"]
    assert grid.data["validation_rows"].sum() == kept_validation_rows


def test_a_run_with_no_date_column_to_search_along_is_refused(tmp_path: Path) -> None:
    table = shifts_table({"north": np.full(7 * 30, 1.0)}, seed=1, weeks=30)
    run = new_periods_run(tmp_path, table, grouping=[])
    edit_run_file(run, lambda content: content["columns"].update(period_columns=[]))
    with stub_report_in_place():
        printed_by(run.go)
        printed_by(lambda: decide_the_run_plan(run))
        with pytest.raises(Refused, match="columns.period_columns"):
            printed_by(run.go)


# --- Memory at size ---------------------------------------------------------------------------


# The steps that read the Clean dataset's columns, whole and mapped from their files rather than
# chunk by chunk, so no chunk size is set: each holds a few copies of the few columns a search
# reads (a date and its Predictors), however many weeks those rows fill. Measured 2026-12-14
# from 17,472 rows to 34,944, in MiB: weekly_distances 4.0 to 7.8 (about 228 bytes for each row
# more), found_periods 1.0 to 2.0, held_out_tests 1.0 to 2.0,
# period_column_proposal 1.2 to 2.2.
COLUMN_READERS = ("weekly_distances", "found_periods", "held_out_tests",
                  "period_column_proposal")


@pytest.mark.scaling
def test_each_step_s_memory_stays_flat_but_for_its_columns_as_the_rows_double(
        tmp_path: Path) -> None:
    # The same 104 weeks of planted Periods, 24 rows a day and then 48: the rows double while
    # the weeks a search compares, and so its permutation tests, stay as they are. The larger
    # size runs twice and each step keeps its smaller peak, as prepare's memory test does: a
    # table Python keeps for the whole process grows now and then, in whichever step is
    # running; memory that grows with the rows is in both runs.
    volume = levels_of_periods(PLANTED_WEEKS, PLANTED_LEVELS)
    peaks: dict[int, dict[str, float]] = {}
    for number, rows_per_day in enumerate((24, 48, 48)):
        table = shifts_table({"north": volume}, seed=3, rows_per_day=rows_per_day)
        run = new_periods_run(tmp_path / str(number), table, grouping=[])
        del table
        with stub_report_in_place():
            go_to_the_end(run)
        record = json.loads((run._folder / "run-record.json").read_text(encoding="utf-8"))
        measured = {entry["step"]: entry["memory_peak_mib"] for entry in record["step_times"]}
        scaling.keep_smaller_peaks(peaks, rows_per_day, measured)
    rows_more = 7 * WEEKS * (48 - 24)
    for step in COLUMN_READERS:
        small, large = peaks[24][step], peaks[48][step]
        # A few copies of a date and two Predictors: under 256 bytes for each row more.
        grew = scaling.bytes_a_row_more(small, large, rows_more)
        assert grew < scaling.COLUMN_COPIES_BYTES, (step, small, large)


# --- Wording ----------------------------------------------------------------------------------


def test_every_proposal_claim_caption_and_print_passes_the_banned_wording_check(
        planted: Finished) -> None:
    texts = list(planted.printed)
    for proposal in read_content(planted.run)["proposals"]:
        texts += [proposal["evidence"], *proposal["warn"], *proposal["refuse"]]
    for path in sorted((planted.run._folder / "checkpoints").glob("*.json")):
        texts += texts_in(json.loads(path.read_text(encoding="utf-8")))
    assert len(texts) > 20
    for text in texts:
        assert wording.banned_phrases_in(text, is_effects=False,
                                         inside_conditional=False) == [], text


def claims_in(saved: object) -> list[dict[str, object]]:
    """Every claim in a Checkpoint: each dict holding a claim's text, n and citations."""
    if isinstance(saved, dict) and {"text", "n", "citations"} <= set(saved):
        return [saved]
    values = []
    if isinstance(saved, dict):
        values = list(saved.values())
    elif isinstance(saved, list):
        values = saved
    found = []
    for value in values:
        found += claims_in(value)
    return found


def texts_in(saved: object) -> list[str]:
    """Every claim's text, Artifact's caption and title, sentence and note in a Checkpoint."""
    found = []
    if isinstance(saved, dict):
        for key, value in saved.items():
            is_text = key in ("text", "caption", "title", "sentence", "note", "evidence")
            if is_text and isinstance(value, str):
                found.append(value)
            else:
                found += texts_in(value)
    elif isinstance(saved, list):
        for value in saved:
            found += texts_in(value)
    return found


# --- One way per recurring choice -------------------------------------------------------------

# Four Workflows' steps, and with every Report module the files that write their numbers,
# Artifact ids and text one way each (`docs/agents/standards.md`, "One way per recurring
# choice"). The Report modules are found, not listed, so one split off or added is read too.
STEPS = [steps_prepare, steps_explore, steps_explore_confirmation,
         steps_explore_control_charts, steps_explore_dataset, steps_explore_distributions,
         steps_explore_drift, steps_explore_features, steps_explore_grid,
         steps_explore_interactions, steps_explore_models,
         steps_explore_model_cards, steps_explore_model_costs, steps_explore_model_details,
         steps_explore_model_fills, steps_explore_model_intervals,
         steps_explore_model_leaderboards, steps_explore_model_replay,
         steps_explore_model_rows, steps_explore_model_sizes,
         steps_explore_model_time_to_event, steps_explore_node_gains, steps_explore_search,
         steps_explore_search_candidates, steps_explore_search_families,
         steps_explore_search_fits, steps_explore_search_gate, steps_explore_search_halving,
         steps_explore_search_lists, steps_explore_search_moves,
         steps_explore_search_neighbours, steps_explore_search_path,
         steps_explore_search_rounds, steps_explore_pruning,
         steps_explore_run_plan, steps_explore_segments, steps_periods, steps_effects]
STEPS_AND_REPORTS = [*(Path(module.__file__) for module in STEPS),
                     *report_checks.report_modules()]


def a_search(**changed: object) -> period_search.PeriodSearch:
    """A search of the shifts along shift_date, from staffing's Predictors, on every row."""
    search = period_search.PeriodSearch(
        key="clean-shifts-1-shift_date-staffing", clean_dataset=CLEAN, derived_sets=[],
        date_column="shift_date", target="staffing", predictors=["volume"],
        types={"volume": "numeric"}, grouping_column=None, segment=None, rows=100,
        column_stem="staffing")
    return dataclasses.replace(search, **changed)


@pytest.mark.parametrize("path", STEPS_AND_REPORTS, ids=lambda path: path.stem)
def test_the_steps_and_reports_write_numbers_ids_and_text_one_way(path: Path) -> None:
    assert one_way_findings(path) == []


def one_way_findings(path: Path) -> list[str]:
    """Each line where the module at `path` writes a number by an f-string format spec rather
    than `text.number_text` (a date's format, such as `%Y-%m-%d`, is no number, and `x` writes a
    character's code in hex, not a number a person reads), builds an Artifact id by hand
    rather than by `artifacts.artifact_id_of`, or joins text with `+`."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FormattedValue) and node.format_spec is not None and not (
                re.search(r"%[A-Za-z]|^f'x'$", ast.unparse(node.format_spec))):
            found.append(f"{node.lineno}: a format spec")
        first = None
        if isinstance(node, ast.JoinedStr) and node.values and isinstance(node.values[0],
                                                                          ast.Constant):
            first = str(node.values[0].value)
        if first is not None and first.startswith(("table:", "graph:", "test:", "check:")):
            found.append(f"{node.lineno}: an id made by hand")
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) and any(
                isinstance(side, ast.JoinedStr)
                or (isinstance(side, ast.Constant) and isinstance(side.value, str))
                for side in (node.left, node.right)):
            found.append(f"{node.lineno}: text joined by +")
    return found


def test_two_searches_named_alike_take_their_date_columns_and_are_left_as_they_were() -> None:
    searches = [a_search(), a_search(key="clean-shifts-1-paid_date-staffing",
                                     date_column="paid date")]
    unique = steps_periods._with_unique_stems(searches)
    assert [search.column_stem for search in unique] == ["staffing_shift_date",
                                                          "staffing_paid_date"]
    assert [search.column_stem for search in searches] == ["staffing", "staffing"]


def test_a_lead_s_misses_are_written_as_every_number_a_person_reads() -> None:
    lead = leads.Lead(segment="site = south", error_here=1234.5678, error_overall=0.123456,
                      gap_closed_by_columns=0.0, not_passed=[], data_problems=[])
    sentence = steps_periods._lead_text(lead, steps_periods.LeadBasis(
        share=0.283, low=0.221, high=0.345, overall=0.1, largest_p_value=0.0123, level=0.9))
    assert "1,235" in sentence
    assert "0.1235" in sentence
    assert "28.3% of its rows" in sentence and "(90% interval 22.1% to 34.5%)" in sentence
    assert "10.0% of all rows" in sentence and "is 0.012." in sentence


def test_a_test_ledger_entry_for_each_ranked_group_reads_its_row() -> None:
    table = pd.DataFrame({"segment": ["overall", "site = north", "site = south"],
                          "rows": [30, 10, 20], "ranked": [False, True, True],
                          "p_value": [np.nan, np.nan, 0.01],
                          "bh_adjusted_p_value": [np.nan, np.nan, 0.02]})
    entries = steps_periods._segment_ledger_entries(
        {"ols": table}, {"target": "staffing"}, "site", "table:leads-x")
    assert [(entry.n, entry.p_value, entry.adjusted_p_value, entry.note)
            for entry in entries] == [(10, None, None, "ols at site = north"),
                                      (20, 0.01, 0.02, "ols at site = south")]
    assert all(type(entry.n) is int for entry in entries)


def test_a_week_with_no_rows_parts_the_control_chart_s_moving_ranges(tmp_path: Path) -> None:
    table = shifts_table({"north": np.full(7 * 30, 1.0)}, seed=4, weeks=30)
    days = pd.to_datetime(table["shift_date"])
    missing = days.between("2024-04-08", "2024-04-28")
    run = new_periods_run(tmp_path, table[~missing].reset_index(drop=True), grouping=[])
    with stub_report_in_place():
        go_until_the_period_columns(run)
    chart = pd.DataFrame(packet_rows(
        run, "table:control-chart-clean-shifts-1-shift_date-volume-i_mr"))
    chart[["point", "center"]] = chart[["point", "center"]].apply(pd.to_numeric)
    moving = chart[chart["panel"] == "moving range"]
    assert len(moving) == 27
    assert moving.loc[moving["point"].isna(), "week"].tolist() == ["2024-01-01", "2024-04-29"]
    assert moving["center"].iloc[0] == pytest.approx(moving["point"].mean())
    assert "27 of the 30 weeks" in chart["notes"].iloc[0]


@pytest.mark.parametrize(("days_apart", "has_limits"), [(7, True), (14, False)])
def test_a_control_chart_s_caption_reads_its_limits_only_where_it_has_some(
        days_apart: int, has_limits: bool) -> None:
    dates = pd.Series(pd.Timestamp("2024-01-01")
                      + pd.to_timedelta(days_apart * np.arange(12), unit="D"))
    chart = weekly_chart_of(pd.Series([10.0, 11.0] * 6), dates, [])
    assert chart is not None
    search = period_search.PeriodSearch(
        key="shifts", clean_dataset="clean-shifts-1", derived_sets=[], date_column="shift_date",
        target="volume", predictors=["volume"], types={"volume": "numeric"},
        grouping_column=None, segment=None, rows=12, column_stem="shift_date")
    caption = steps_periods._chart_artifact(search, "volume", chart, chart.sizes).caption
    assert ("A point beyond its limits" in caption) == has_limits
    assert ("no limits" in caption) != has_limits
