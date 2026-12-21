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

Each Report's overview leads with Principal findings, each a number with its interval, or
says it has none, and each Topic draws its essential graph, the one showing its Headline's
number (D04, D06, D41).

periods on the example Study, prepare's Clean dataset before it, is
`test_end_to_end_periods.py`'s.
"""

from __future__ import annotations

import dataclasses
import html
import json
import re
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

import report_checks
from test_report_overview import published_index_problems
from test_report_run import how_this_run_ran_problems
from test_chart_contract import report_contract_problems_in
from test_report import assert_claim_ledger_row, claim_blocks_of
from test_report_describe import (headlines_not_drawn_in, sections_of,
                                  topic_pages_without_a_figure)
import test_steps_periods as periods_study
from eda_helper import (checkpoints, leads, period_search, period_tests, report_periods,
                        report_periods_searches, report_periods_weeks)
from eda_helper import report, report_claims, run, workflows
from eda_helper.report_overview import Finding
from eda_helper.records import StepInputs
from eda_helper.run import Run
from test_report_explore import topic_text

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
PACKET_LINK = re.compile(r'href="(packet/[^"]+)"')


@dataclasses.dataclass
class Written:
    """A periods run's Report as the runner wrote it, and its run."""

    run: Run
    report_file: Path
    text: str

    def topic(self, key: str) -> str:
        """All pages of a Topic reached from the overview."""
        first = report_checks.topic_path(self.run._folder, key)
        overview = self.report_file.read_text(encoding="utf-8")
        assert f"{first.parent.name}/{first.name}" in overview
        return topic_text(first)

    def packet_rows(self, artifact_id: str) -> list[dict[str, str]]:
        """A table Artifact the run wrote, one dict of text per row."""
        return periods_study.packet_rows(self.run, artifact_id)


def written_to_the_end(run: Run) -> Written:
    """Run `run` to its end, every Proposal accepted, and read the Report it wrote."""
    periods_study.go_to_the_end(run)
    report_file = report_checks.report_path(run._folder)
    return Written(run=run, report_file=report_file,
                   text=report_checks.published_text(run._folder))


def inputs_of(written: Written) -> StepInputs:
    """What `written`'s Report was made from: its run file and each step's saved result."""
    folder = written.run._folder
    content = run.read_run_file(folder / run.RUN_FILE)
    earlier = {}
    for key, fingerprint in run.step_fingerprints_of(folder.parent, content).items():
        saved = checkpoints.saved_result(folder, key, fingerprint)
        assert saved is not None, key
        earlier[key] = saved
    return StepInputs(run_file=content, earlier=earlier, study_folder=folder.parent)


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


@pytest.fixture(scope="module")
def two_targets(tmp_path_factory: pytest.TempPathFactory) -> Written:
    """`planted`'s shifts, read for two Targets: staffing, from volume and channel, then
    overtime, from volume alone, so both searches find the same Periods."""
    volume = periods_study.levels_of_periods(PLANTED_WEEKS, periods_study.PLANTED_LEVELS)
    weeks = sum(PLANTED_WEEKS)
    table = periods_study.shifts_table(
        {"north": volume, "south": np.full(7 * weeks, 2.0)}, seed=3, weeks=weeks,
        lead_site="south")
    table = table[table["shift_date"] < CUT_AFTER].reset_index(drop=True)
    table["overtime"] = [f"{float(value) / 4:.3f}" for value in table["staffing"]]
    with patch.dict(periods_study.TYPES, {"overtime": {"type": "numeric"}}):
        run = periods_study.new_periods_run(tmp_path_factory.mktemp("two"), table,
                                            grouping=["site"])
        periods_study.edit_run_file(run, lambda content: content["objective"]["targets"].append(
            {"target": "overtime", "predictors": ["volume"], "notes": ""}))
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
        folder = report_checks.publication_folder(planted.run._folder)
        assert (folder / html.unescape(link)).is_file(), link


def test_periods_publish_five_topics_without_opening_confirmation(planted: Written) -> None:
    folder = planted.run._folder
    inputs = inputs_of(planted)
    content = inputs.run_file
    plan = workflows.PERIODS.report(inputs)
    assert isinstance(plan, report.ReportPlan)
    assert {(scope.dataset, scope.target) for scope in plan.previews} == {
        (dataset, "staffing") for dataset in content["inputs"]["clean_datasets"]}
    assert not (folder / "report.html").exists()
    for key in ("temporal_structure", "change_detection", "period_comparisons",
                "recurrence_and_validation", "segments_and_leads"):
        assert planted.topic(key)
    assert not report_checks.saved_report_inventory(planted.run).dangling_citations
    missing = "table:targets-by-period-period_staffing_site_north"
    assert plan.links is not None
    del plan.links.artifacts[missing]
    sections = report_periods.period_comparisons(inputs, plan.links)
    assert any("period_staffing_site_north" in section.finding and
               "comparison table is missing" in section.finding for section in sections)


@pytest.mark.slow
def test_later_year_effects_are_labelled_in_recurrence(recurring: Written) -> None:
    validation = shown_text(recurring.topic("recurrence_and_validation"))
    assert period_tests.HELD_OUT in validation
    assert "Confirmation" in validation


# --- The timeline strip comes first -----------------------------------------------------------


def test_the_summary_opens_on_the_timeline_strip(planted: Written) -> None:
    summary = planted.topic("change_detection")
    first_figure = figures_in(summary)[0]
    assert first_figure in summary
    assert 'class="chart period-timeline"' in first_figure
    assert summary.index(first_figure) < summary.index('<div class="claim')
    assert "Weeks start on Monday" in shown_text(first_figure)


def test_the_strip_shows_the_periods_kept_and_the_week_left_out(planted: Written) -> None:
    strips = [figure for figure in figures_in(planted.topic("change_detection"))
              if "period-timeline" in figure and "site = north" in shown_text(figure)]
    (strip,) = strips
    shown = shown_text(strip)
    for first in periods_study.PLANTED_FIRSTS:
        assert first in shown
    left_out = ("Left out, cut by the data's first or last date: the weeks starting "
                f"{CUT_SHORT_WEEK}")
    assert left_out in shown


def test_a_search_taken_as_one_period_says_so_and_draws_no_strip(flat: Written) -> None:
    summary = flat.topic("change_detection")
    assert 'class="chart period-timeline"' not in summary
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
    target = shown_text(planted.topic("change_detection"))
    assert "optimistic" in target
    assert period_tests.IN_SAMPLE in target
    assert "rows" in target and "weeks_or_days" in target


def test_each_predictor_s_bands_are_shown_with_the_period_of_each_week(
        planted: Written) -> None:
    target = planted.topic("change_detection")
    assert "<th>Period</th>" in target
    assert "Period 4 (2025-07-28" in shown_text(target)


def test_a_band_heading_formats_only_the_named_predictor_percentile() -> None:
    headings = report_periods_searches._shown_percentile_columns(("minutes ",), (0.05,))
    bands = pd.DataFrame({"minutes 5%": [20.0], "site share 5%": [0.12]})
    assert bands.rename(columns=headings).columns.to_list() == ["minutes 5.0%", "site share 5%"]
    assert bands.columns.to_list() == ["minutes 5%", "site share 5%"]


def test_a_group_s_bands_are_cited_from_their_data_packet_file_not_laid_out_on_the_page(
        planted: Written) -> None:
    # Ticket 64: a bands table for each group of the Grouping column, a column for each
    # Predictor's percentile and each level's share, took a 40-column Report past 5 MB.
    target = planted.topic("change_detection")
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
    article = shown_text(written.topic("change_detection"))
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
    article = written.topic("change_detection")
    anchor = report_periods_searches.BANDS_ANCHOR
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
    recurring = [claim for claim in claims_in(planted.topic("recurrence_and_validation"))
                 if period_search.SEEN_IN_BOTH_YEARS in shown_text(claim)]
    assert len(recurring) >= 2
    for claim in recurring:
        assert "badge exploratory" in claim
        assert "primary" not in claim.split(">", 1)[0]
        assert "badge primary" not in claim


def test_each_target_is_shown_per_period_once_its_column_is_accepted(planted: Written) -> None:
    target = planted.topic("period_comparisons")
    artifact = "table:targets-by-period-period_staffing_site_north"
    assert artifact in target
    assert "<th>5.0%</th>" in target
    assert "5%" in planted.packet_rows(artifact)[0]
    assert "Shown only once the column was accepted" in shown_text(target)


def test_day_of_week_groups_are_shown_with_their_labels(flat: Written) -> None:
    target = shown_text(flat.topic("temporal_structure"))
    assert "Mon, Tue, Wed, Thu, Fri" in target and "Sat, Sun" in target
    assert "period_column:day_group_staffing" in target


# --- The grid and its Leads -------------------------------------------------------------------


def test_the_grid_shows_each_group_s_size_and_its_lead(planted: Written) -> None:
    grid = planted.packet_rows("table:grid-clean-shifts-1-shift_date-site")
    rows_of = {"north": 0, "south": 0}
    for row in grid:
        rows_of[row["group"]] += int(row["rows"])
    shown = shown_text(planted.topic("segments_and_leads"))
    for count in rows_of.values():
        assert f"{count:,}" in shown
    assert "Partial Lead for qualitative research" in shown
    assert "site = south" in shown
    assert leads.GAP_CLOSED_WORDS in shown


def test_with_three_years_no_lead_is_raised_and_the_report_says_why(
        three_years: Written) -> None:
    assert report_checks.problems_in_report(three_years.report_file, is_effects=False) == []
    grid = shown_text(three_years.topic("segments_and_leads"))
    assert "a periods run never opens" in grid
    # The Leads guide entry in the Methods appendix quotes a Lead's wording; no Lead is raised.
    for anchor in ("change_detection", "segments_and_leads"):
        assert "Lead for qualitative research" not in shown_text(three_years.topic(anchor))
    target = shown_text(three_years.topic("recurrence_and_validation"))
    assert "No recurring Period is proposed" in target


# --- Weeks the data can't explain -------------------------------------------------------------


def test_an_unusual_week_is_named_as_a_calendar_effect(flat: Written) -> None:
    named = shown_text(flat.topic("temporal_structure"))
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
    assert report_periods_weeks._beyond_the_limits(panel).tolist() == [True, False, False, True,
                                                                  False]



# --- Principal findings, Headlines and each Topic's essential graph ---------------------------


def test_every_principal_finding_is_a_number_claim(planted: Written) -> None:
    # The planted Periods' changes come with their intervals. Each finding goes through the one
    # shared type: its number, its interval, how sure it is and where its detail is, in
    # report_claims' words; none is written by periods itself.
    plan = workflows.PERIODS.report(inputs_of(planted))
    assert plan.findings
    for finding in plan.findings:
        assert isinstance(finding, Finding), finding
        assert finding.text == report_claims.finding_text(finding)


@pytest.mark.parametrize("name", ["planted", "flat"])
def test_the_overview_leads_with_its_principal_findings_or_says_it_has_none(
        name: str, request: pytest.FixtureRequest) -> None:
    written: Written = request.getfixturevalue(name)
    plan = workflows.PERIODS.report(inputs_of(written))
    assert all(isinstance(finding, Finding) for finding in plan.findings)
    overview = written.report_file.read_text(encoding="utf-8")
    assert report_checks.principal_findings_problems_in(overview) == []


@pytest.mark.parametrize("name", ["planted", "flat"])
def test_each_topic_page_draws_its_essential_graph(name: str,
                                                   request: pytest.FixtureRequest) -> None:
    written: Written = request.getfixturevalue(name)
    assert topic_pages_without_a_figure(written.report_file, workflows.PERIODS) == []


def test_each_section_with_a_headline_draws_its_number_and_interval(planted: Written) -> None:
    inputs = inputs_of(planted)
    plan = workflows.PERIODS.report(inputs)
    sections = sections_of(workflows.PERIODS, inputs, plan.links)
    assert any(section.headline is not None for section in sections)
    assert headlines_not_drawn_in(sections) == []


# --- Which findings lead, and the words (report-readability build 15) -------------------------


def test_each_target_gets_a_finding_before_any_target_a_second(two_targets: Written) -> None:
    # 10's reader: every slot came from the first search, so a later one's larger change never
    # reached the overview. Each Target's strongest change is taken in turn.
    inputs = inputs_of(two_targets)
    target_of = {f"change_detection#change-{search.key}": search.target
                 for search in period_search.searches_of(inputs.earlier)}
    findings = workflows.PERIODS.report(inputs).findings
    targets = [target_of[finding.evidence] for finding in findings]
    assert set(targets) == {"staffing", "overtime"}, targets
    firsts = targets[:len(set(targets))]
    assert len(set(firsts)) == len(firsts), targets


def test_the_changes_graph_is_titled_and_sourced_for_what_it_draws(planted: Written) -> None:
    # 10's reader, F10: "Effect size by Predictor" over one Predictor's changes, and a Source
    # line listing "columns: Period 2 minus Period 1, ..", which aren't columns.
    shown = shown_text(planted.topic("change_detection"))
    assert "Effect size by Predictor" not in shown
    assert not re.search(r"columns: Period \d+ minus Period", shown)


@pytest.mark.parametrize("name", ["planted", "flat"])
def test_a_caption_names_where_its_source_file_is_as_explore_does(
        name: str, request: pytest.FixtureRequest) -> None:
    # 14's build: "linked here after the graph's own" is worded as explore words it now.
    written: Written = request.getfixturevalue(name)
    assert "linked here after the graph's own" not in shown_text(written.text)


def test_the_index_lists_every_topic_filled_or_with_its_reason(planted: Written) -> None:
    """D11: periods's small walk publishes an index listing every Topic, each linking its page
    or saying why this run didn't fill it and what would, naming the Workflow that fills a
    Topic periods never does."""
    assert published_index_problems(planted.report_file, "periods") == []


def test_the_report_shows_how_this_run_ran(planted: Written) -> None:
    """D12: periods's small walk publishes "How this run ran", its numbers the Run
    summary's."""
    assert how_this_run_ran_problems(planted.report_file.parent, "periods") == []
