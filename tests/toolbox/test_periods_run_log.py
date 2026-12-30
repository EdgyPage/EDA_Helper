"""What periods writes in its run log (0.6's ticket 35, part 1): a row for each choice inside
its steps, with what a script needs to make the same choice again.

The rows are read from the packet's log after a run through the runner, and are held to the
Artifacts the same run published. The actions, each with the parameters these tests read:

- `dataset_used`, as explore writes it;
- `periods_searched`, one for each search, the person's: `search` (its key), `date_column`,
  `predictors`, `grouping_column` and `segment` (both None on every row) and `rows`;
- `periods_not_searched`, for a search with too few weeks: `search`, `segment`, `grain` and
  `weeks` (or days), its reason why;
- `period_count_chosen`, how many Periods the timeline's search found: `search`, `segment`,
  `grain`, `count`, `runner_up`, `marked_by_bic`, `first_steps` (the first day of each Period)
  and `uncertain_first_steps`;
- `periods_tested`, one for each test: `search`, `segment`, `kind` ("timeline", "recurring" or
  "day_group"), `tested`, `kept`, `share_removed`, `p_value`, `block_length`, `seed`,
  `confidence`, and what was kept: `periods` for the timeline, `first_weeks`, `years`,
  `held_out_year` and `exploratory_only` for recurring Periods, `day_groups` for days;
- `period_change_measured`, its `column` the Predictor: `search`, `segment`, `earlier`, `later`,
  `measure`, `estimate`, `low`, `high`, `interval_method`, `rows_read`, `weeks_or_days`,
  `label`, `p_value`, `adjusted_p_value` and `confidence`;
- `lead_offered` and `lead_left_out`, its `column` the Grouping column: `segment` and `models`
  (those whose misses were compared), and for a Lead the numbers of its table; and
  `leads_not_sought`, where no group could be one, its reason why;
- `column_charted`: `chart` and `date_column`.

A Period column's Proposal, its answer and the column made have the rows every Workflow's do.
A published number is in its row as published, and is None where the table has none.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import run_log_checks
import scaling
import test_steps_periods as periods_study
from eda_helper import steps_periods, suite_control_charts
from eda_helper.artifacts import artifact_id_of
from eda_helper.period_search import (PeriodSearch, TimelinePeriods, TimeTable,
                                      id_name_of_parts, searches_of)
from eda_helper.records import ArtifactData, StepResult
from eda_helper.run import Run
from eda_helper.run_log import LogRow
from eda_helper.steps_periods_run_log import (log_changes, log_period_count, log_search_chart,
                                              log_searches, log_test)
from eda_helper.text import percent_text
from run_log_checks import as_logged
from test_steps_effects import results_of

THREE_YEARS_WEEKS = 157
SHORT_WEEKS = 8
# Each kind of test: how its Artifact's id starts, and the name there of what it kept.
TESTS = {"timeline": ("test:timeline", "kept"),
         "recurring": ("test:recurring-test", "proposed"),
         "day_group": ("test:day-groups", "holds")}
# What a test's row holds of its Artifact, by the same name, where the Artifact has it.
TEST_NUMBERS = ("share_removed", "p_value", "block_length", "seed", "periods", "first_weeks",
                "years", "held_out_year", "exploratory_only")


@dataclasses.dataclass(frozen=True)
class Logged:
    """A periods run: its folder, its steps' results and its log's rows that still hold."""

    run_folder: Path
    results: dict[str, StepResult]
    rows: list[LogRow]

    def of(self, action: str) -> list[LogRow]:
        """The rows of `action`."""
        return [row for row in self.rows if row.action == action]

    @property
    def searches(self) -> dict[str, PeriodSearch]:
        """Every search of the run, by its key."""
        return {search.key: search for search in searches_of(self.results)}

    def published(self, prefix: str) -> dict[str, ArtifactData]:
        """The run's Artifacts of one kind, by id: `prefix`, then what each is about."""
        return {artifact.id: artifact for result in self.results.values()
                for artifact in result.artifacts if artifact.id.startswith(f"{prefix}-")}


def logged_run(run: Run) -> Logged:
    """`run` taken to its end, every Period column accepted."""
    with periods_study.stub_report_in_place():
        periods_study.go_to_the_end(run)
    return Logged(run_folder=run._folder, results=results_of(run._folder),
                  rows=run_log_checks.standing_rows_of(run._folder))


@pytest.fixture(scope="module")
def planted(tmp_path_factory: pytest.TempPathFactory) -> Logged:
    """Planted Periods at the site north and none at south, whose Target is missed wider."""
    volume = periods_study.levels_of_periods(periods_study.PLANTED_WEEKS,
                                             periods_study.PLANTED_LEVELS)
    table = periods_study.shifts_table(
        {"north": volume, "south": np.full(7 * periods_study.WEEKS, 2.0)}, seed=3,
        lead_site="south")
    return logged_run(periods_study.new_periods_run(tmp_path_factory.mktemp("log-planted"),
                                                    table, grouping=["site"]))


@pytest.fixture(scope="module")
def daily(tmp_path_factory: pytest.TempPathFactory) -> Logged:
    """One level all along but for the weekends, searched day by day."""
    table = periods_study.shifts_table({"north": np.full(7 * 30, 1.0)}, seed=11, weeks=30,
                                       weekend_shift=3.0)
    return logged_run(periods_study.new_periods_run(tmp_path_factory.mktemp("log-daily"),
                                                    table, grouping=[], grain="day"))


@pytest.fixture(scope="module")
def short(tmp_path_factory: pytest.TempPathFactory) -> Logged:
    """Too few weeks to search."""
    table = periods_study.shifts_table({"north": np.full(7 * SHORT_WEEKS, 1.0)}, seed=2,
                                       weeks=SHORT_WEEKS)
    return logged_run(periods_study.new_periods_run(tmp_path_factory.mktemp("log-short"),
                                                    table, grouping=["site"]))


@pytest.fixture(scope="module")
def recurring(tmp_path_factory: pytest.TempPathFactory) -> Logged:
    """Three full years with the same changes in weeks 13 and 31, at one site."""
    dates = pd.date_range(periods_study.FIRST_MONDAY, periods=7 * THREE_YEARS_WEEKS, freq="D")
    week = dates.isocalendar()["week"].to_numpy()
    volume = np.select([week < 13, week < 31], [0.0, 3.0], 1.0)
    table = periods_study.shifts_table({"north": volume}, seed=6,
                                       weeks=THREE_YEARS_WEEKS)
    return logged_run(periods_study.new_periods_run(tmp_path_factory.mktemp("log-recurring"),
                                                    table, grouping=["site"]))


@pytest.fixture(params=["planted", "daily", "short"])
def periods(request: pytest.FixtureRequest) -> Logged:
    """Each of the shorter runs in turn."""
    return request.getfixturevalue(request.param)


# --- What was searched ------------------------------------------------------------------------


def test_the_clean_dataset_has_a_row_that_is_the_person_s(periods: Logged) -> None:
    [row] = periods.of("dataset_used")
    assert (row.dataset, row.by) == (periods_study.CLEAN, "person")


def test_each_search_has_a_row_that_is_the_person_s(periods: Logged) -> None:
    rows = {row.parameters["search"]: row for row in periods.of("periods_searched")}
    assert list(rows) == list(periods.searches)
    for key, search in periods.searches.items():
        row = rows[key]
        assert (row.by, row.target, row.dataset, row.evidence) == (
            "person", search.target, search.clean_dataset, steps_periods.SEARCHES_ID)
        for name in ("date_column", "predictors", "grouping_column", "segment", "rows"):
            assert row.parameters[name] == getattr(search, name), name


def test_a_search_with_too_few_weeks_has_a_row_with_the_reason(short: Logged, planted: Logged
                                                               ) -> None:
    rows = {row.parameters["search"]: row for row in short.of("periods_not_searched")}
    assert set(rows) == set(short.searches)
    for row in rows.values():
        assert (row.parameters["grain"], row.parameters["weeks"]) == ("week", SHORT_WEEKS)
        assert "taken as one Period" in row.reason
        assert row.target == "staffing"
    assert not short.of("period_count_chosen") and not short.of("periods_tested")
    assert planted.of("periods_searched") and not planted.of("periods_not_searched")


# --- The Periods found and tested -------------------------------------------------------------


def test_how_many_periods_were_found_has_a_row_with_where_each_begins(planted: Logged,
                                                                      daily: Logged) -> None:
    for run, grain in ((planted, "week"), (daily, "day")):
        rows = {row.parameters["search"]: row for row in run.of("period_count_chosen")}
        assert set(rows) == set(run.searches)
        for key, row in rows.items():
            table_id = artifact_id_of("table:period-search", key)
            assert (row.by, row.evidence) == ("toolbox", table_id)
            tried = run.published("table:period-search")[table_id].data.set_index("periods")
            held = row.parameters
            assert held["grain"] == grain
            for name, column in (("count", "at_the_bend"), ("runner_up", "runner_up"),
                                 ("marked_by_bic", "modified_bic")):
                assert [held[name]] == list(tried.index[tried[column]]), name
            chosen = tried.loc[held["count"]]
            assert ", ".join(held["first_steps"]) == chosen["first_steps"]
            assert ", ".join(held["uncertain_first_steps"]) == chosen["fragile_first_steps"]


def check_tests(run: Logged) -> set[str]:
    """Hold each test's row to its Artifact; the kinds of test the run made."""
    rows = {row.evidence: row for row in run.of("periods_tested")}
    assert len(rows) == len(run.of("periods_tested"))
    held_out = run.results["held_out_tests"]
    made = {artifact.id: (kind, artifact.data[kept], artifact.data)
            for kind, (start, kept) in TESTS.items() for artifact in held_out.artifacts
            if artifact.id.startswith(f"{start}-")}
    assert set(rows) == set(made)
    for test_id, (kind, kept, data) in made.items():
        row = rows[test_id]
        assert (row.by, row.parameters["kind"]) == ("toolbox", kind)
        assert row.parameters["kept"] == kept
        assert run.searches[row.parameters["search"]].target == row.target
        assert row.parameters["segment"] == run.searches[row.parameters["search"]].segment
        assert row.parameters["tested"] == (data["p_value"] is not None)
        assert row.parameters["confidence"] == 0.95
        for name in TEST_NUMBERS:
            if name in data:
                assert row.parameters[name] == data[name], (test_id, name)
        if kind == "day_group":
            assert row.parameters["day_groups"] == data["groups"]
        for sentence in data.get("sentences", [data.get("sentence")]):
            assert " ".join(sentence.split()) in row.reason, test_id
    return {kind for kind, _, _ in made.values()}


def test_each_test_of_the_periods_has_a_row_with_what_it_kept_and_why(planted: Logged,
                                                                      daily: Logged) -> None:
    assert check_tests(planted) == {"timeline", "recurring"}
    assert check_tests(daily) == {"timeline", "recurring", "day_group"}
    kept = {row.parameters["segment"]: row.parameters["kept"]
            for row in planted.of("periods_tested") if row.parameters["kind"] == "timeline"}
    assert kept["site = north"] is True and kept["site = south"] is False
    [groups] = [row for row in daily.of("periods_tested")
                if row.parameters["kind"] == "day_group"]
    assert groups.parameters["kept"] is True


@pytest.mark.slow
def test_a_test_on_a_held_out_year_has_a_row_and_its_changes_too(recurring: Logged) -> None:
    check_tests(recurring)
    held_out = [row for row in recurring.of("periods_tested")
                if row.parameters["kind"] == "recurring"]
    assert held_out
    assert all(row.parameters["held_out_year"] == 2026 and row.parameters["tested"]
               for row in held_out)
    assert check_changes(recurring) == {"table:in-sample-effects", "table:held-out-effects"}


def check_changes(run: Logged) -> set[str]:
    """Hold each change's row to its table's; the kinds of table the run published."""
    rows = {(row.evidence, row.column, row.parameters["earlier"], row.parameters["later"],
             row.parameters["measure"]): row for row in run.of("period_change_measured")}
    assert len(rows) == len(run.of("period_change_measured"))
    kinds = set()
    expected = set()
    for start in ("table:in-sample-effects", "table:held-out-effects"):
        for table_id, table in run.published(start).items():
            kinds.add(start)
            for each in table.data.to_dict("records"):
                key = (table_id, *(each[name] for name in ("predictor", "earlier", "later",
                                                           "measure")))
                expected.add(key)
                held = rows[key].parameters
                assert rows[key].target == run.searches[held["search"]].target
                assert (held["rows_read"], held["weeks_or_days"], held["label"]) == (
                    each["rows"], each["weeks_or_days"], each["label"])
                assert held["interval_method"] == each["interval_method"]
                assert held["confidence"] == 0.95
                for name, column in (("estimate", "estimate"), ("low", "interval_low"),
                                     ("high", "interval_high"), ("p_value", "p_value"),
                                     ("adjusted_p_value", "adjusted_p_value")):
                    assert held[name] == as_logged(each[column]), (key, name)
    assert set(rows) == expected
    return kinds


def test_each_change_between_the_periods_kept_has_a_row(planted: Logged) -> None:
    assert check_changes(planted) == {"table:in-sample-effects"}
    # The same data chose the Periods, and the row says so.
    assert all("in-sample" in row.parameters["label"] or "in-sample" in row.reason
               for row in planted.of("period_change_measured"))


# --- The Leads --------------------------------------------------------------------------------


def test_each_group_is_a_lead_offered_or_left_out_with_the_reason(planted: Logged) -> None:
    name = id_name_of_parts(periods_study.CLEAN, "staffing", "site")
    leads_id = artifact_id_of("table:leads", name)
    [leads] = planted.published("table:leads").values()
    [misses] = planted.published("table:segment-misses").values()
    offered = {row.parameters["segment"]: row for row in planted.of("lead_offered")}
    left_out = {row.parameters["segment"]: row for row in planted.of("lead_left_out")}
    assert set(offered) == set(leads.data["segment"]) == {"site = south"}
    assert set(left_out) == set(misses.data["segment"]) - {"overall"} - set(offered)
    models = {entry.note.split(" at ")[0]
              for entry in planted.results["dated_clean_dataset"].ledger_entries}
    for row in (*offered.values(), *left_out.values()):
        assert (row.target, row.column, row.evidence) == ("staffing", "site", leads_id)
        assert set(row.parameters["models"]) == models and len(models) > 1
    for each in leads.data.to_dict("records"):
        held = offered[each["segment"]].parameters
        for number in ("error_here", "error_overall", "gap_closed_by_columns"):
            assert held[number] == as_logged(each[number]), number
        assert "; ".join(held["not_passed"]) == each["not_passed"]
        best = misses.data.set_index("segment").loc[each["segment"]]
        assert (held["large_miss_share"], held["low"], held["high"]) == tuple(
            as_logged(best[name]) for name in (
                "large_miss_share", "large_miss_share_low", "large_miss_share_high"))
        assert held["low"] > held["large_miss_share_overall"]
        assert held["largest_adjusted_p_value"] < 1 - held["confidence"]
        interval = f"{percent_text(held['low'])} to {percent_text(held['high'])}"
        for said in (offered[each["segment"]].reason, each["sentence"]):
            assert interval in said
        assert " ".join(held["data_problems"]) == each["data_problems"]


def test_a_group_left_out_says_whether_it_was_too_small_or_not_missed_more(planted: Logged
                                                                         ) -> None:
    [row] = planted.of("lead_left_out")
    assert "miss" in row.reason and "overall" in row.reason


@pytest.mark.slow
def test_with_three_years_no_lead_is_sought_and_a_row_says_why(recurring: Logged) -> None:
    [row] = recurring.of("leads_not_sought")
    [leads] = recurring.published("table:leads").values()
    assert (row.target, row.column, row.evidence) == ("staffing", "site", leads.id)
    assert "Confirmation part" in row.reason
    assert row.reason in leads.caption
    assert not recurring.of("lead_offered") and not recurring.of("lead_left_out")


# --- The charts and the Period columns --------------------------------------------------------


def test_each_control_chart_has_a_row_with_the_chart_chosen(periods: Logged) -> None:
    charts = periods.published("table:control-chart")
    rows = {row.evidence: row for row in periods.of("column_charted")}
    assert set(rows) == set(charts) and rows
    for chart_id, row in rows.items():
        assert row.parameters["date_column"] == "shift_date"
        assert chart_id == artifact_id_of("table:control-chart", periods_study.CLEAN,
                                          "shift_date", row.column, row.parameters["chart"])


def test_a_period_column_accepted_can_be_followed_from_its_test(planted: Logged) -> None:
    """The Proposal, its answer, the column and the test that kept its Periods."""
    made = {row.column: row for row in planted.of("column_changed")}
    assert "period_staffing_site_north" in made
    tests = {row.evidence: row for row in planted.of("periods_tested")}
    proposals = {row.parameters["proposal"]: row for row in planted.of("proposal_made")}
    answers = {row.parameters["proposal"] for row in planted.of("proposal_accepted")}
    for column, row in made.items():
        proposal = row.parameters["proposal"]
        assert proposal == f"period_column:{column}" and proposal in answers
        assert proposals[proposal].evidence == row.evidence
        assert tests[row.evidence].parameters["kept"] is True


# --- The whole log ----------------------------------------------------------------------------


def test_the_dictionary_explains_every_parameter(periods: Logged) -> None:
    assert periods.of("periods_searched")
    assert run_log_checks.unexplained_parameters(periods.rows) == set()


@pytest.mark.parametrize("step", ["dated_clean_dataset", "weekly_distances", "found_periods",
                                  "held_out_tests"])
def test_a_step_that_runs_again_replaces_each_choice_s_own_row(planted: Logged, step: str
                                                               ) -> None:
    rows = [row for row in planted.rows if row.step == step]
    assert rows
    assert run_log_checks.rows_that_replace_another(rows) == []


def test_the_page_tells_each_row_from_every_other(planted: Logged) -> None:
    assert planted.of("periods_tested")
    alike = run_log_checks.rows_alike_on_the_page(planted.rows, "periods",
                                                  planted.run_folder.parent)
    assert alike.empty, alike


def test_the_log_holds_no_row_of_the_data(periods: Logged) -> None:
    assert periods.of("periods_searched")
    text = (periods.run_folder / "packet" / "run-log.csv").read_text(encoding="utf-8")
    assert re.search(r"\bW\d{3}\b", text) is None, "a worker's id"


# --- The cost of the rows ---------------------------------------------------------------------


def _logged_at(weeks: int) -> Callable[[], list[LogRow]]:
    """The job that logs one search's rows over so many weeks, from results made beforehand:
    three Periods, with a change in each of two Predictors between them, and a chart of each."""
    starts = np.datetime64("2020-01-06") + 7 * np.arange(weeks)
    predictors = ["oven_temp", "speed"]
    search = PeriodSearch(key="k", clean_dataset="clean-batches-1", derived_sets=[],
                          date_column="made_on", target="scrap", predictors=predictors,
                          types=dict.fromkeys(predictors, "numeric"), grouping_column=None,
                          segment=None, rows=weeks, column_stem="scrap")
    table = TimeTable(grain="week", predictors=predictors, starts=starts,
                      rows=np.ones(weeks), dropped=[], quantiles={}, scales={}, medians={},
                      shares={}, levels={})
    found = TimelinePeriods(distances=np.zeros((weeks, weeks)), costs={},
                            starts={3: [0, weeks // 3, 2 * weeks // 3]}, count=3, runner_up=2,
                            marked_count=3, cross_check=[], fragile=[weeks // 3])
    changes = pd.DataFrame([{
        "predictor": name, "earlier": earlier, "later": earlier + 1, "measure": "difference",
        "estimate": 1.0, "interval_low": 0.5, "interval_high": 1.5, "interval_method": "blocks",
        "rows": weeks, "weeks_or_days": weeks, "label": "in-sample", "p_value": None,
        "adjusted_p_value": None} for name in predictors for earlier in (1, 2)])
    published = ArtifactData(id="table:effects", kind="table", title="", caption="", n=weeks,
                             data=changes)
    test = ArtifactData(id="test:timeline", kind="test result", title="", caption="", n=weeks,
                        data={"p_value": 0.01, "kept": True, "seed": 1, "share_removed": 0.4,
                              "sentence": "They are kept."})
    chart = suite_control_charts.weekly_chart_of(
        pd.Series(np.random.default_rng(3).normal(size=2 * weeks)),
        pd.Series(np.repeat(starts, 2)), [])

    def job() -> list[LogRow]:
        log: list[LogRow] = []
        log_searches(log, [search])
        for name in predictors:
            log_search_chart(log, search, name, chart, "table:chart")
        log_period_count(log, search, table, found, "table:search")
        log_test(log, search, "timeline", test, 0.95)
        log_changes(log, search, published, 0.95)
        return log
    return job


def test_twice_the_weeks_give_no_more_rows() -> None:
    """A search's rows go by its Periods and Predictors, never by its weeks."""
    assert len(_logged_at(104)()) == len(_logged_at(208)()) == 9


@pytest.mark.scaling
def test_logging_a_search_takes_no_more_than_as_long_again_for_twice_the_weeks() -> None:
    scaling.check_time_scales(_logged_at, (104, 208), turns=20)
