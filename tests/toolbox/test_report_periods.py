"""periods' Report, `eda_helper/report_periods.py` (build ticket 46), written by the runner at
the end of a periods run, as a person runs one: `go`, a Decision on the Run plan, `go`, a
Decision on each Period column proposed, and `go` to the end.

Each fixture is one run, made once for the file, from ticket 42's synthetic shifts
(`test_steps_periods`):

- `planted`: Periods planted at the site north over two full ISO years, site the Grouping
  column, south missed five times wider (a Lead), and the first five days of a third year, a
  week cut short and left out; every Period column accepted.
- `flat`: 30 weeks at day grain with no Period along the timeline, the weekend apart, one
  unusual week, and a level of `channel` built to break a page.
- `three_years`: Periods planted at north over three full ISO years, never in the same weeks
  of two years, so none recurs, and no Lead is raised.

The last test runs prepare and periods on the example Study (about four minutes).
"""

from __future__ import annotations

import contextlib
import dataclasses
import html
import re
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
import report_checks
import test_steps_periods as periods_study
from eda_helper import period_search, period_tests, report_periods, workflows
from eda_helper.run import Run

HOSTILE = '</script><script>alert("x")</script><b onmouseover="y">&amp; \'q\' <!--'
# The planted run's two full ISO years, then a week cut short after its fifth day, so left out
# of every search.
PLANTED_WEEKS = [*periods_study.PLANTED_WEEKS[:-1], periods_study.PLANTED_WEEKS[-1] + 1]
CUT_SHORT_WEEK = "2025-12-29"
CUT_AFTER = "2026-01-03"
# Three full ISO years: 2024 and 2025 have 52 weeks, 2026 has 53. Its planted Periods' lengths
# put their boundaries in ISO weeks 46, 34 and 27 of the three years.
THREE_YEARS_WEEKS = 157
THREE_YEARS_PLANTED_WEEKS = [45, 40, 45, 27]
# The flat run's unusual week: every row's volume this much higher.
UNUSUAL_WEEK = "2024-04-15"
UNUSUAL_SHIFT = 8.0
# G9: the example Study's Report stays under this many bytes.
MOST_BYTES = 5 * 1024 * 1024
SECTION = re.compile(r'<section id="([^"]+)"><h2>.*?</h2>\n(.*?)\n</section>', re.DOTALL)
PACKET_LINK = re.compile(r'href="(packet/[^"]+)"')


@dataclasses.dataclass
class Written:
    """A periods run's Report as the runner wrote it, and its run."""

    run: Run
    report_file: Path
    text: str

    def section(self, anchor: str) -> str:
        """The HTML of the Report's own section `anchor`."""
        sections = dict(SECTION.findall(self.text))
        return sections[anchor]

    def packet_rows(self, artifact_id: str) -> list[dict[str, str]]:
        """A table Artifact the run wrote, one dict of text per row."""
        return periods_study.packet_rows(self.run, artifact_id)


@contextlib.contextmanager
def prepare_stubbed() -> Iterator[None]:
    """prepare's Workflow with a stub Report, for the example; periods' Report is the real
    one."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(workflows.WORKFLOWS, "prepare",
                      dataclasses.replace(workflows.PREPARE,
                                          report=periods_study.stub_report))
        yield


def written_to_the_end(run: Run) -> Written:
    """Run `run` to its end, every Proposal accepted, and read the Report it wrote."""
    periods_study.go_to_the_end(run)
    report_file = run._folder / "report.html"
    return Written(run=run, report_file=report_file,
                   text=report_file.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def planted(tmp_path_factory: pytest.TempPathFactory) -> Written:
    planted_volume = periods_study.levels_of_periods(PLANTED_WEEKS,
                                                     periods_study.PLANTED_LEVELS)
    weeks = sum(PLANTED_WEEKS)
    table = periods_study.shifts_table(
        {"north": planted_volume, "south": np.full(7 * weeks, 2.0)}, seed=3, weeks=weeks,
        lead_site="south")
    table = table[table["shift_date"] < CUT_AFTER].reset_index(drop=True)
    run = periods_study.new_periods_run(tmp_path_factory.mktemp("planted"), table,
                                        grouping=["site"])
    return written_to_the_end(run)


@pytest.fixture(scope="module")
def flat(tmp_path_factory: pytest.TempPathFactory) -> Written:
    weeks = 30
    table = periods_study.shifts_table({"north": np.full(7 * weeks, 1.0)}, seed=11,
                                       weeks=weeks, weekend_shift=3.0)
    unusual = pd.to_datetime(table["shift_date"]).dt.to_period("W-SUN").dt.start_time == (
        pd.Timestamp(UNUSUAL_WEEK))
    volume = table["volume"].astype(float) + UNUSUAL_SHIFT * unusual
    table["volume"] = [f"{value:.3f}" for value in volume]
    table["channel"] = table["channel"].replace("store", HOSTILE)
    run = periods_study.new_periods_run(tmp_path_factory.mktemp("flat"), table, grouping=[],
                                        grain="day")
    return written_to_the_end(run)


@pytest.fixture(scope="module")
def three_years(tmp_path_factory: pytest.TempPathFactory) -> Written:
    planted_volume = periods_study.levels_of_periods(THREE_YEARS_PLANTED_WEEKS,
                                                     periods_study.PLANTED_LEVELS)
    table = periods_study.shifts_table(
        {"north": planted_volume, "south": np.full(7 * THREE_YEARS_WEEKS, 2.0)}, seed=4,
        weeks=THREE_YEARS_WEEKS, lead_site="south")
    run = periods_study.new_periods_run(tmp_path_factory.mktemp("three"), table,
                                        grouping=["site"])
    return written_to_the_end(run)


# --- Helpers that read the page ---------------------------------------------------------------


def figures_in(html_text: str) -> list[str]:
    """Each figure's HTML in `html_text`, in order."""
    return re.findall(r'<figure class="figure">.*?</figure>', html_text, re.DOTALL)


def claims_in(html_text: str) -> list[str]:
    """Each claim's HTML in `html_text`, in order."""
    return re.findall(r'<div class="claim[^"]*">.*?</div>', html_text, re.DOTALL)


def shown_text(html_text: str) -> str:
    """The text `html_text` shows, its tags taken out and its spaces run together."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", html_text)).split())


# --- Every Report passes the checks -----------------------------------------------------------


@pytest.mark.parametrize("name", ["planted", "flat"])
def test_the_report_passes_every_report_check(name: str,
                                              request: pytest.FixtureRequest) -> None:
    written = request.getfixturevalue(name)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


def test_every_data_packet_link_opens_a_file(planted: Written) -> None:
    links = set(PACKET_LINK.findall(planted.text))
    assert len(links) > 20
    for link in links:
        assert (planted.report_file.parent / html.unescape(link)).is_file(), link


# --- The timeline strip comes first -----------------------------------------------------------


def test_the_summary_opens_on_the_timeline_strip(planted: Written) -> None:
    summary = planted.section("summary")
    first_figure = figures_in(planted.text)[0]
    assert first_figure in summary
    assert 'class="chart period-timeline"' in first_figure
    assert summary.index(first_figure) < summary.index('<div class="claim')
    assert "Weeks start on Monday" in shown_text(first_figure)


def test_the_strip_shows_the_periods_kept_and_the_week_left_out(planted: Written) -> None:
    strips = [figure for figure in figures_in(planted.section("summary"))
              if "period-timeline" in figure and "site = north" in shown_text(figure)]
    (strip,) = strips
    shown = shown_text(strip)
    for first in periods_study.PLANTED_FIRSTS:
        assert first in shown
    left_out = ("Left out, cut by the data's first or last date: the weeks starting "
                f"{CUT_SHORT_WEEK}")
    assert left_out in shown


def test_a_search_taken_as_one_period_says_so_and_draws_no_strip(flat: Written) -> None:
    summary = flat.section("summary")
    assert "period-timeline" not in summary
    assert "one Period" in shown_text(summary)


# --- Each search's evidence -------------------------------------------------------------------


def test_the_heatmap_shows_the_runner_up(planted: Written) -> None:
    rows = planted.packet_rows("table:period-search-clean-shifts-1-shift_date-staffing-"
                               "site-north")
    (runner_up,) = [row["periods"] for row in rows if row["runner_up"] == "True"]
    heatmaps = [figure for figure in figures_in(planted.text)
                if "distance-heatmap" in figure and "site = north" in shown_text(figure)]
    (heatmap,) = heatmaps
    assert f"of the runner-up, {runner_up} Periods" in shown_text(heatmap)


def test_in_sample_effects_are_labelled_optimistic_and_count_rows_and_weeks(
        planted: Written) -> None:
    target = shown_text(planted.section("target-staffing"))
    assert "optimistic" in target
    assert period_tests.IN_SAMPLE in target
    assert "rows" in target and "weeks_or_days" in target


def test_each_predictor_s_bands_are_shown_with_the_period_of_each_week(
        planted: Written) -> None:
    target = planted.section("target-staffing")
    assert "<th>Period</th>" in target
    assert "Period 4 (2025-07-28" in shown_text(target)


def test_a_two_year_recurring_period_is_seen_in_both_years_and_never_primary(
        planted: Written) -> None:
    recurring = [claim for claim in claims_in(planted.text)
                 if period_search.SEEN_IN_BOTH_YEARS in shown_text(claim)]
    assert len(recurring) >= 2
    for claim in recurring:
        assert "badge exploratory" in claim
        assert "primary" not in claim.split(">", 1)[0]
        assert "badge primary" not in claim


def test_each_target_is_shown_per_period_once_its_column_is_accepted(planted: Written) -> None:
    target = planted.section("target-staffing")
    assert "table:targets-by-period-period_staffing_site_north" in target
    assert "Shown only once the column was accepted" in shown_text(target)


def test_day_of_week_groups_are_shown_with_their_labels(flat: Written) -> None:
    target = shown_text(flat.section("target-staffing"))
    assert "Mon, Tue, Wed, Thu, Fri" in target and "Sat, Sun" in target
    assert "period_column:day_group_staffing" in target


# --- The grid and its Leads -------------------------------------------------------------------


def test_the_grid_shows_each_group_s_size_and_its_lead(planted: Written) -> None:
    grid = planted.packet_rows("table:grid-clean-shifts-1-shift_date-site")
    rows_of = {"north": 0, "south": 0}
    for row in grid:
        rows_of[row["group"]] += int(row["rows"])
    shown = shown_text(planted.section("grid"))
    for count in rows_of.values():
        assert f"{count:,}" in shown
    assert "Partial Lead for qualitative research" in shown
    assert "site = south" in shown
    assert "share of its gap the Predictors close" in shown


def test_with_three_years_no_lead_is_raised_and_the_report_says_why(
        three_years: Written) -> None:
    assert report_checks.problems_in_report(three_years.report_file, is_effects=False) == []
    grid = shown_text(three_years.section("grid"))
    assert "a periods run never opens" in grid
    # The Leads guide entry in the Methods appendix quotes a Lead's wording; no Lead is raised.
    for anchor in ("summary", "grid"):
        assert "Lead for qualitative research" not in shown_text(three_years.section(anchor))
    target = shown_text(three_years.section("target-staffing"))
    assert "No recurring Period is proposed" in target


# --- Weeks the data can't explain -------------------------------------------------------------


def test_an_unusual_week_is_named_as_a_calendar_effect(flat: Written) -> None:
    named = shown_text(flat.section(report_periods.CALENDAR[0]))
    assert f"Not explained by the data: the week of {UNUSUAL_WEEK}" in named


# --- The person's data, escaped ---------------------------------------------------------------


def test_a_level_built_to_break_the_page_is_escaped(flat: Written) -> None:
    assert '<script>alert("x")' not in flat.text
    assert "onmouseover=\"y\"" not in flat.text
    assert html.escape(HOSTILE, quote=False)[:20] in flat.text


# --- The example Study ------------------------------------------------------------------------


def test_the_example_study_s_report_passes_every_check_within_the_size_budget(
        tmp_path: Path) -> None:
    study = eh.example_study(tmp_path / "study")
    prepare = None

    def start_prepare() -> None:
        nonlocal prepare
        prepare = study.new_run("prepare", "first-look")

    periods_study.printed_by(start_prepare)

    def name_the_raw_data(content: dict[str, object]) -> None:
        content["inputs"]["raw_data_sources"] = ["orders.zip"]
        content["split"]["date_column"] = "order_date"

    periods_study.edit_run_file(prepare, name_the_raw_data)
    with prepare_stubbed():
        for _ in range(8):
            if "The run is done" in periods_study.printed_by(prepare.go):
                break
            periods_study.printed_by(prepare.accept_all)
            if "type:billing_date" not in periods_study.read_content(prepare)["decisions"]:
                periods_study.printed_by(lambda: prepare.decide(
                    "type:billing_date", {"type": "date", "format": "%d/%m/%Y"},
                    reason="Billing is on the first of each month."))
    periods = None

    def start_periods() -> None:
        nonlocal periods
        periods = study.new_run("periods", "busy-weeks")

    periods_study.printed_by(start_periods)

    def name_the_data(content: dict[str, object]) -> None:
        content["objective"]["targets"] = [
            {"target": "order_value", "predictors": ["channel", "items", "distance_km"],
             "notes": ""}]
        content["inputs"]["clean_datasets"] = ["clean-orders-1"]
        content["columns"]["period_columns"] = ["order_date"]
        content["columns"]["grouping_columns"] = ["site"]

    periods_study.edit_run_file(periods, name_the_data)
    written = written_to_the_end(periods)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []
    assert written.report_file.stat().st_size < MOST_BYTES
    # The example Study's orders carry no planted Periods, so its Summary opens on each
    # search's timeline test saying the data are taken as one Period, with no strip.
    assert "the data are taken as one Period" in shown_text(written.section("summary"))
