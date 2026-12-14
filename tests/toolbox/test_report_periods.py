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

periods on the example Study, prepare's Clean dataset before it, is
`test_end_to_end_periods.py`'s.
"""

from __future__ import annotations

import dataclasses
import html
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import report_checks
from test_chart_contract import report_contract_problems_in
from test_report import assert_claim_ledger_row, claim_blocks_of
import test_steps_periods as periods_study
from eda_helper import checkpoints, leads, period_search, period_tests, report_periods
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


@pytest.fixture(scope="module")
def recurring(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """Three complete years with the same changes in weeks 13 and 31."""
    dates = pd.date_range(periods_study.FIRST_MONDAY, periods=7 * THREE_YEARS_WEEKS, freq="D")
    week = dates.isocalendar()["week"].to_numpy()
    volume = np.select([week < 13, week < 31], [0.0, 3.0], 1.0)
    table = periods_study.shifts_table({"north": volume}, seed=6, weeks=THREE_YEARS_WEEKS)
    folder = tmp_path_factory.mktemp("recurring")
    run = periods_study.new_periods_run(folder, table, grouping=[])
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


@pytest.mark.parametrize(("name", "method"), [
    ("planted", "block permutation test ("),
    ("flat", "day-of-week groups on held-out weeks ("),
    pytest.param("recurring", "held-out-year test (", marks=pytest.mark.slow),
])
def test_period_claims_with_p_values_link_their_test_ledger_rows(
        name: str, method: str, request: pytest.FixtureRequest) -> None:
    written = request.getfixturevalue(name)
    run_folder = written.report_file.parent
    path = run_folder / "checkpoints" / "held_out_tests.json"
    fingerprint = json.loads(path.read_text(encoding="utf-8"))["fingerprint"]
    result = checkpoints.saved_result(run_folder, "held_out_tests", fingerprint)
    assert result is not None
    root = report_checks.tree_of(written.text)
    tested = [entry for entry in result.ledger_entries
              if entry.p_value is not None and entry.method.startswith(method)]
    assert tested
    for entry in tested:
        claims = [claim for claim in result.claims if entry.artifact_id in claim.citations
                  and claim.ledger_id is not None]
        assert claims, entry
        for claim in claims:
            blocks = claim_blocks_of(root, claim.text)
            assert blocks, claim.text
            for block in blocks:
                assert_claim_ledger_row(root, block, entry)


@pytest.mark.parametrize("name", ["planted", "flat"])
def test_the_report_passes_every_report_check(name: str,
                                              request: pytest.FixtureRequest) -> None:
    written = request.getfixturevalue(name)
    assert report_checks.problems_in_report(written.report_file, is_effects=False) == []


@pytest.mark.parametrize("name", ["planted", "flat"])
def test_every_graph_of_the_report_keeps_the_chart_contract(name: str,
                                                           request: pytest.FixtureRequest
                                                           ) -> None:
    written = request.getfixturevalue(name)
    assert written.text.count('<figure class="figure">') > 0
    assert report_contract_problems_in(written.text) == []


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


def test_a_band_heading_formats_only_the_named_predictor_percentile() -> None:
    headings = report_periods._shown_percentile_columns(("minutes ",), (0.05,))
    bands = pd.DataFrame({"minutes 5%": [20.0], "site share 5%": [0.12]})
    assert bands.rename(columns=headings).columns.to_list() == ["minutes 5.0%", "site share 5%"]
    assert bands.columns.to_list() == ["minutes 5%", "site share 5%"]


def test_a_group_s_bands_are_cited_from_their_data_packet_file_not_laid_out_on_the_page(
        planted: Written) -> None:
    # Ticket 64: a bands table for each group of the Grouping column, a column for each
    # Predictor's percentile and each level's share, took a 40-column Report past 5 MB.
    target = planted.section("target-staffing")
    assert target.count("Each Predictor&#x27;s bands, ") == 1
    group_bands = "table:bands-clean-shifts-1-shift_date-staffing-site-north"
    assert f'data-artifact="{group_bands}"' in target
    assert "Each Predictor's bands at site = north" in shown_text(target)


@pytest.mark.parametrize(("name", "grain"), [("planted", "week"), ("flat", "day")])
def test_bands_are_glossed_once_where_the_report_first_says_the_word(
        name: str, grain: str, request: pytest.FixtureRequest) -> None:
    # The bands table keeps each measured Predictor's 5th, 25th, 50th, 75th and 95th
    # percentiles of each step, and each category's share of each level.
    written: Written = request.getfixturevalue(name)
    article = shown_text(written.text.split("<article>", 1)[1])
    gloss = "A Predictor's bands are "
    assert article.count(gloss) == 1
    start = article.index(gloss)
    assert article.index("bands") == start + len("A Predictor's ")
    first = article[start:article.index(". ", start)]
    assert ("5th, 25th, 50th (the median), 75th and 95th percentiles of each "
            f"{grain}'s values") in first
    assert f"each level's share of the {grain}'s rows" in first


@pytest.mark.parametrize(("name", "pointers"), [("planted", 2), ("flat", 0)])
def test_every_later_search_s_bands_link_back_to_the_gloss(
        name: str, pointers: int, request: pytest.FixtureRequest) -> None:
    # A reader who jumps to a later search, or a later Target's section, meets its bands with a
    # link to the one sentence that says what they are. planted's bands: every row, then each
    # site of its Grouping column, so the gloss and two links.
    written: Written = request.getfixturevalue(name)
    article = written.text.split("<article>", 1)[1]
    anchor = report_periods.BANDS_ANCHOR
    assert article.count(f'id="{anchor}"') == 1
    gloss_at = article.index(f'id="{anchor}"')
    assert shown_text(article[article.index(">", gloss_at) + 1:]).startswith(
        "A Predictor's bands are ")
    link = f'href="#{anchor}"'
    assert article.count(link) == pointers
    assert shown_text(article).count("Each Predictor's bands") == pointers + 1
    if pointers:
        assert article.index(link) > gloss_at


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
    artifact = "table:targets-by-period-period_staffing_site_north"
    assert artifact in target
    assert "<th>5.0%</th>" in target
    assert "5%" in planted.packet_rows(artifact)[0]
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
    assert leads.GAP_CLOSED_WORDS in shown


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


# --- One way per recurring choice -------------------------------------------------------------


def test_a_week_beyond_the_limits_is_read_from_its_flags_by_name_alone() -> None:
    panel = pd.DataFrame({"flagged": ["western_electric_1", "western_electric_12", None,
                                      "western_electric_2 western_electric_1", ""]})
    assert report_periods._beyond_the_limits(panel).tolist() == [True, False, False, True,
                                                                  False]

