"""Periods Topics from saved searches, temporal checks and accepted Period columns.

The timeline reads uncertain boundaries and incomplete weeks from Artifact captions.
"""

from __future__ import annotations

import re
from dataclasses import replace

import numpy as np
import pandas as pd

from . import page, report, report_shared_topics
from .artifacts import artifact_id_of
from .charts_findings import CSS as CHART_CSS
from .charts_findings import (
    BEYOND_THE_LIMITS,
    control_chart,
    distance_heatmap_chart,
    period_timeline_chart,
    segment_gaps_chart,
)
from .lineage import read_lineage, run_lineage_of, stands
from .paths import LINEAGE_FILE
from .period_search import SHORTEST_WEEKS, PeriodSearch, TimelinePeriods, TimeTable
from .period_search import id_name_of_parts, percentile_column_of, searches_of
from .period_tests import HELD_OUT, IN_SAMPLE, TARGET_QUANTILES
from .records import ArtifactData, Claim, LineageEntry, StepInputs
from .report_pages import Section
from .report_shared_topics import Part
from .run_plan import PROPOSAL_ID as RUN_PLAN_ID
from .run_plan import STEP as RUN_PLAN_STEP
from .segments import SEGMENT_TEST_METHOD
from .steps_periods import (BAND_QUANTILES, DATED_DATA_ID, PERIOD_COLUMNS_ID, PROPOSAL_STEP,
                            SEARCHES_ID)
from .suite_control_charts import CHARTS, ChartPanel, ControlChart
from .text import number_text, percent_text
from .wording import count_of

# The Statistics guide entries the sections link.
PERIODS_ENTRY = "periods"
SEARCH_ENTRY = "dynamic-programming-periods"
DISTANCE_ENTRY = "wasserstein-distance"
TIMELINE_TEST_ENTRY = "block-permutation-test"
HELD_OUT_ENTRY = "held-out-year-test"
BOOTSTRAP_ENTRY = "block-bootstrap"
LEADS_ENTRY = "leads"
MISSES_ENTRY = "segment-error-measures"
UNIT_INTERVAL_ENTRY = "unit-resampled-interval"
RUN_RULES_ENTRY = "western-electric-rules"
# The Statistics guide entry of each Test ledger method steps_periods names.
METHOD_ENTRIES = {
    "block permutation test (period_tests.timeline_test)": TIMELINE_TEST_ENTRY,
    "held-out-year test (period_tests.recurring_test)": HELD_OUT_ENTRY,
    "block permutation test of a held-out effect (period_tests.recurring_test)":
        HELD_OUT_ENTRY,
    "day-of-week groups on held-out weeks (period_tests.day_groups_test)": HELD_OUT_ENTRY,
    SEGMENT_TEST_METHOD: MISSES_ENTRY,
}
# What steps_periods writes in a caption before the boundaries the cross-check moves (in the
# Periods found) and around the weeks cut short (in the bands), which its Artifacts hold in
# no other field.
FRAGILE_WORDS = "so read them as uncertain: "
DROPPED_WORDS = re.compile(r"The weeks starting (.+?) are cut short by the first or last date")
# The steps whose results the Report reads, by their functions' names.
DATED_STEP = "dated_clean_dataset"
DISTANCES_STEP = "weekly_distances"
TESTS_STEP = "held_out_tests"
# The measures of a Segment table drawn as dots, a number's then a yes or no's, where the
# table has them.
MISS_MEASURES = ("median_error", "p90_error", "large_miss_share", "auc")
# The tables whose columns are named from the data (a level, such as "channel share web"),
# and the columns of a table that list groups, Segments or Periods by their names.
NAMED_FROM_THE_DATA = ("table:bands-", "table:targets-by-period-")
GROUP_COLUMNS = ("group", "segment", "period")
# The panel of an I-MR chart that measures each jump from one week to the next.
MOVING_RANGE = "moving range"
MANY_BEYOND = 4  # more than one week in this many beyond the limits is many
# What a search's data are when its test keeps no Period: the default.
ONE_PERIOD = "one Period"
# What a Predictor's bands are, said once, where the page first shows them: the percentiles
# are steps_periods' BAND_QUANTILES, and {grain} is the search's week or day.
BANDS_GLOSS = ("A Predictor's bands are the 5th, 25th, 50th (the median), 75th and 95th "
               "percentiles of each {grain}'s values, in the Predictor's own units, which mark "
               "out the middle half of them and the middle 90%; for a category, they are each "
               "level's share of the {grain}'s rows that hold a level.")
# The id of the gloss's paragraph, which every later search's bands link back to.
BANDS_ANCHOR = "what-bands-are"


def periods_report(inputs: StepInputs) -> report.ReportPlan:
    """Record possible exposure to held-out results without opening Confirmation."""
    searches = searches_of(inputs.earlier)
    links = report.links_of(inputs, _predictors_of(inputs))
    graphs, notices, seconds = report.requested_graphs(inputs, links)
    scope = ("Periods searches dated rows using Predictors alone. "
             "It checks model errors on Validation rows. For a later-year check, "
             "the search fixes the boundaries before checking whether they recur "
             "in the year set aside. A periods run never opens Confirmation.")
    context = f"<p>{scope}</p>"
    datasets: dict[str, list[str | None]] = {}
    for search in searches:
        if search.segment is None:
            datasets.setdefault(search.clean_dataset, []).append(search.target)
    findings = tuple(report.Finding(
        topic="change_detection", evidence=PERIOD_COLUMNS_ID,
        text=f"{_where_long(search)}. {_summary_sentence(links, search)}")
        for search in searches if search.segment is None)
    return report.ReportPlan(
        graph_seconds=seconds, qualifications=(scope,),
        context=context, links=links, findings=findings, graphs=graphs,
        opening=f"{context}{report.topic_notices(inputs, links)}{notices}",
        previews=report.exposure_scopes(inputs, datasets),
        lineage=_run_lineage_of(inputs), method_entries=METHOD_ENTRIES,
        rows_dropped=_rows_dropped(links), data_names=_data_names(inputs, links, searches),
        css=list(CHART_CSS))


def temporal_structure(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    searches = searches_of(inputs.earlier)
    parts = []
    for search in searches:
        days = _day_groups_html(links, search)
        if days:
            cited = [artifact_id_of("test:day-groups", search.key)]
            body = (f"{days}{_claims_html(inputs, links, cited)}"
                    f"{_period_columns_html(inputs, links, cited)}")
            parts.append(Part(key=f"days-{search.key}", heading=_where_long(search), body=body))
    parts.extend([
        Part(key="week-by-week", heading="Each Predictor week by week",
             body=_week_by_week_html(links, searches)),
        Part(key="not-explained", heading="Weeks the data can't explain",
             body=_calendar_html(links, searches))])
    return report_shared_topics.temporal_structure(parts)


def change_detection(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    searches = searches_of(inputs.earlier)
    sections = [Section(key="timeline", heading="Periods along the timeline",
                        body=_opening_html(links, searches)),
                Section(key="searched", heading="What periods searched",
                        body=_searched_html(inputs, links))]
    says_bands = True
    for search in searches:
        body = _search_html(inputs, links, search, says_bands)
        if _timeline_test(links, search) is not None:
            says_bands = False
        sections.append(Section(key=f"change-{search.key}", heading=_where_long(search),
                                body=body))
    return sections


def period_comparisons(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    sections = []
    for proposal in inputs.earlier[PROPOSAL_STEP].proposals:
        if not stands(report.decision_of(proposal.id, inputs), ("accept",)):
            continue
        column = str(proposal.change["column"])
        table_id = artifact_id_of("table:targets-by-period", column)
        targets = _artifact(links, table_id)
        if targets is None:
            sections.append(Section(
                key=table_id, heading="Missing comparison",
                body=f"<p>You accepted {report.predictor_link(column)}, but its "
                     "comparison table is missing.</p>"))
            continue
        headings = _shown_percentile_columns(("",), TARGET_QUANTILES)
        shown = replace(targets, data=targets.data.rename(columns=headings))
        body = (f"<p>Accepted Period column {report.predictor_link(column)}. "
                "The search used Predictors alone. These differences describe outcomes "
                "in the observed rows. They cannot tell us why the outcomes differ.</p>"
                f"{report.artifact_table_html(shown)}")
        sections.append(Section(key=targets.id, heading=targets.title, body=body))
    if not sections:
        sections.append(Section(key="no-comparisons", heading="Period columns",
                                body="<p>No accepted Period column to compare.</p>"))
    return sections


def recurrence_and_validation(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    sections = []
    for search in searches_of(inputs.earlier):
        if _timeline_test(links, search) is not None:
            cited = [artifact_id_of("test:recurring-test", search.key),
                     artifact_id_of("table:held-out-effects", search.key)]
            body = (f"{_recurring_html(links, search)}{_claims_html(inputs, links, cited)}"
                    f"{_period_columns_html(inputs, links, cited)}")
            sections.append(Section(key=f"recurrence-{search.key}",
                                    heading=_where_long(search), body=body))
    if not sections:
        sections.append(Section(
            key="no-recurrence", heading="Recurring Periods",
            body="<p>Too few weeks or days had rows to search for changes, so there "
                 "were no Period boundaries to test for recurrence.</p>"))
    return sections


def segments_and_leads(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    targets = [str(target["target"]) for target in inputs.run_file["objective"]["targets"]]
    return report_shared_topics.segments_and_leads(
        [Part(key="grid", heading="Each group week by week, and its Leads",
              body=_grid_html(inputs, links, searches_of(inputs.earlier), targets))])


# --- What the results hold --------------------------------------------------------------------


def _predictors_of(inputs: StepInputs) -> list[str]:
    """The columns the page gives a Lineage: each Target's Predictors, then each Period column
    a Decision accepted."""
    predictors = []
    for target in inputs.run_file["objective"]["targets"]:
        predictors += target["predictors"]
    predictors += [record.column for record in inputs.earlier[PROPOSAL_STEP].change_records]
    return list(dict.fromkeys(predictors))


def _run_lineage_of(inputs: StepInputs) -> list[LineageEntry]:
    """The Lineage the page shows: each Clean dataset's and Derived set's the run read, as
    its folder holds it, then the run's own, as the runner builds it
    (`lineage.run_lineage_of`): an entry for each Period column accepted, and a "left as it
    was" entry for each column a rejected Proposal (but the Run plan's) would have changed."""
    lineage: list[LineageEntry] = []
    named = inputs.run_file["inputs"]
    for folder_name in [*named["clean_datasets"], *named["derived_sets"]]:
        folder = inputs.study_folder / folder_name
        if (folder / LINEAGE_FILE).is_file():
            lineage += read_lineage(folder)[0]
    results = {step: result for step, result in inputs.earlier.items()
               if step != report.RUN_RECORD}
    run_lineage, _ = run_lineage_of(results, inputs.run_file.get("decisions", {}),
                                    changing_no_column=(RUN_PLAN_ID,))
    return lineage + run_lineage


def _artifact(links: report.ReportLinks, artifact_id: str) -> ArtifactData | None:
    """The Artifact `artifact_id`, or None where the run made none."""
    return links.artifacts.get(artifact_id)


def _artifacts_starting(links: report.ReportLinks, start: str) -> list[ArtifactData]:
    """Every Artifact whose id starts with `start`, in the order the steps made them."""
    return [artifact for artifact_id, artifact in links.artifacts.items()
            if artifact_id.startswith(start)]


def _claims_citing(inputs: StepInputs, artifact_ids: list[str]) -> list[Claim]:
    """The claims that cite any of `artifact_ids`, in step order."""
    return [claim for claim in report.claims_of(inputs)
            if set(claim.citations) & set(artifact_ids)]


def _where(search: PeriodSearch) -> str:
    """Which rows a search read, in words: "Every row" or "At site = north"."""
    if search.segment is None:
        return "Every row"
    return f"At {search.segment}"


def _where_long(search: PeriodSearch) -> str:
    """Where a search looked, in words, its Target named: "staffing's Predictors, every row
    of clean-shifts-1, along shift_date"."""
    rows = "every row"
    if search.segment is not None:
        rows = f"the rows at {search.segment}"
    return (f"{search.target}'s Predictors, {rows} of {search.clean_dataset}, along "
            f"{search.date_column}")


def _guides(entries: list[str], links: report.ReportLinks) -> str:
    """A method span linking each of `entries` in the Statistics guide."""
    shown = ", ".join(report.guide_link(entry, links) for entry in entries)
    return f'<span class="method">The Statistics guide explains: {shown}</span>'


# --- The timeline and the distances, rebuilt from their Artifacts -----------------------------


def _time_table_of(links: report.ReportLinks, search: PeriodSearch) -> TimeTable:
    """What the strip and the heatmap draw of a search's time table, from its bands: each
    step's first day and rows, and the steps cut short by the first or last date."""
    bands = links.artifacts[artifact_id_of("table:bands", search.key)]
    grain = str(bands.data.columns[0])
    dropped = []
    cut_short = DROPPED_WORDS.search(bands.caption)
    if cut_short is not None:
        dropped = [np.datetime64(day, "D") for day in cut_short.group(1).split(", ")]
    return TimeTable(grain=grain, predictors=list(search.predictors),
                     starts=bands.data[grain].to_numpy().astype("datetime64[D]"),
                     rows=bands.data["rows"].to_numpy(dtype=np.int64), dropped=dropped,
                     quantiles={}, scales={}, medians={}, shares={}, levels={})


def _periods_of(links: report.ReportLinks, search: PeriodSearch, table: TimeTable
                ) -> TimelinePeriods:
    """The search's Periods for each count, as step 4's table holds them, with its distances:
    the count at the cost curve's bend, the runner-up, the modified BIC's marker, and each
    first step the cross-check moves."""
    found = links.artifacts[artifact_id_of("table:period-search", search.key)]
    labels = [str(start) for start in table.starts]
    starts = {}
    for row in found.data.to_dict("records"):
        starts[int(row["periods"])] = [labels.index(day) for day in
                                       str(row["first_steps"]).split(", ")]
    fragile = []
    if FRAGILE_WORDS in found.caption:
        moved = found.caption.split(FRAGILE_WORDS, 1)[1].rstrip(".")
        fragile = [labels.index(day) for day in moved.split(", ")]
    distances = links.artifacts[artifact_id_of("table:distances", search.key)].data
    return TimelinePeriods(
        distances=distances.drop(columns=table.grain).to_numpy(dtype=float),
        costs=dict(zip(found.data["periods"], found.data["cost"], strict=True)),
        starts=starts, count=_count_where(found.data, "at_the_bend"),
        runner_up=_count_where(found.data, "runner_up"),
        marked_count=_count_where(found.data, "modified_bic"), cross_check=[],
        fragile=fragile)


def _count_where(found: pd.DataFrame, marked: str) -> int:
    """The count of Periods on the row of step 4's table that `marked` marks."""
    (count,) = found.loc[found[marked].astype(bool), "periods"]
    return int(count)


def _timeline_test(links: report.ReportLinks, search: PeriodSearch) -> ArtifactData | None:
    """The search's timeline test, or None where it wasn't searched."""
    return _artifact(links, artifact_id_of("test:timeline", search.key))


# --- The Summary's opening: the timeline strip -----------------------------------------------


def _opening_html(links: report.ReportLinks, searches: list[PeriodSearch]) -> str:
    """What periods looks for, then each search's Periods kept on a timeline, or a line
    saying its data are one Period (the test's own sentence is its claim, below)."""
    shown = [f"<p>periods looks for Periods: spans of weeks whose Predictors are distributed "
             "differently from the weeks beside them. It finds them from each Target's "
             "Predictors alone, never the Target, so a Target's values never shape where a "
             "Period begins. By default a dataset is one Period. The test shuffles weeks "
             "in blocks and repeats the search. It keeps Periods only when at most 5% "
             "of shuffled searches find a result at least as strong (p at most 0.05). "
             "Weeks start on Monday, "
             "since the calendar the business keeps isn't known. "
             f"{_guides([PERIODS_ENTRY, TIMELINE_TEST_ENTRY], links)}.</p>"]
    for search in searches:
        test = _timeline_test(links, search)
        heading = f"<h3>{page.escaped_text(_where_long(search))}</h3>"
        if test is None:
            shown.append(f"{heading}<p>{page.escaped_text(_summary_sentence(links, search))}"
                         "</p>")
        elif test.data["kept"]:
            shown.append(f"{heading}{_strip_html(links, search, test)}")
        else:
            found = count_of(int(test.data["found_count"]), "Period")
            shown.append(f"{heading}<p>Taken as {ONE_PERIOD}: its test kept none of the "
                         f"{found} found, as its claim below says. Evidence: "
                         f"{report.citation_chips([test.id], links)}</p>")
    return "\n".join(shown)


def _summary_sentence(links: report.ReportLinks, search: PeriodSearch) -> str:
    """The search's sentence in the summary of Period columns: what its test said, or why it
    wasn't searched."""
    summary = links.artifacts[PERIOD_COLUMNS_ID].data
    (sentence,) = summary.loc[summary["search"] == search.key, "sentence"]
    return str(sentence)


def _strip_html(links: report.ReportLinks, search: PeriodSearch, test: ArtifactData) -> str:
    """The Periods a search's test kept, on a timeline."""
    table = _time_table_of(links, search)
    periods = replace(_periods_of(links, search, table),
                      count=int(test.data["count"]))
    found = links.artifacts[artifact_id_of("table:period-search", search.key)]
    chart = period_timeline_chart(table, periods,
                                  artifact_id_of("graph:timeline", search.key),
                                  drawn_for=report.drawn_from(links, found.id,
                                                               ledger_ids=[test.id]))
    caption = f"{_where_long(search)}. {chart.artifact.caption}"
    return report.add_figure(chart, links, sources=[found, test], caption=caption)


# --- What periods searched --------------------------------------------------------------------


def _searched_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """The Run plan, each date column read, and every search with what its test said and the
    Period columns proposed from it."""
    searches = links.artifacts[SEARCHES_ID]
    shown = [f"<p>{page.escaped_text(searches.caption)} Evidence: "
             f"{report.citation_chips([SEARCHES_ID], links)}</p>"]
    for proposal in inputs.earlier[RUN_PLAN_STEP].proposals:
        shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                          links))
    shown.append(report.artifact_table_html(links.artifacts[DATED_DATA_ID]))
    shown.append(report.artifact_table_html(links.artifacts[PERIOD_COLUMNS_ID]))
    return "\n".join(shown)


# --- Each Target's searches -------------------------------------------------------------------




def _search_html(inputs: StepInputs, links: report.ReportLinks, search: PeriodSearch,
                 says_bands: bool) -> str:
    """One search's timeline test, distances, in-sample changes and bands."""
    predictors = ", ".join(report.predictor_link(name) for name in search.predictors)
    shown = [f"<h3>{page.escaped_text(_where(search))}</h3>",
             f"<p>Searched along <code>{page.escaped_text(search.date_column)}</code> in "
             f"{page.escaped_text(search.clean_dataset)}, over {count_of(search.rows, 'row')}"
             f", from {page.escaped_text(search.target)}'s Predictors: {predictors}.</p>"]
    test = _timeline_test(links, search)
    if test is None:
        shown.append(f"<p>{page.escaped_text(_summary_sentence(links, search))}</p>")
        return "\n".join(shown)
    cited = [test.id]
    shown.append(_claims_html(inputs, links, cited))
    shown.append(_distances_html(links, search, test))
    shown.append(_effects_html(links, artifact_id_of("table:in-sample-effects", search.key),
                               IN_SAMPLE))
    shown.append(_bands_html(links, search, test, says_bands))
    shown.append(_period_columns_html(inputs, links, cited))
    return "\n".join(part for part in shown if part)


def _distances_html(links: report.ReportLinks, search: PeriodSearch, test: ArtifactData) -> str:
    """The week-by-week distance heatmap, the Periods at the bend and the runner-up's
    boundaries drawn, and every count the search tried."""
    table = _time_table_of(links, search)
    periods = _periods_of(links, search, table)
    distances = links.artifacts[artifact_id_of("table:distances", search.key)]
    chart = distance_heatmap_chart(table, periods,
                                   artifact_id_of("graph:distances", search.key),
                                   drawn_for=report.drawn_from(links, distances.id))
    found = links.artifacts[artifact_id_of("table:period-search", search.key)]
    caption = f"{_where_long(search)}. {chart.artifact.caption}"
    if not test.data["kept"]:
        caption = (f"{caption} The test kept none of these "
                   f"{count_of(periods.count, 'Period')}, so these rows are {ONE_PERIOD}.")
    return (f"<p>How far apart each two {table.grain}s are, and where the search put its "
            f"boundaries. {_guides([DISTANCE_ENTRY, SEARCH_ENTRY], links)}.</p>"
            f"{report.add_figure(chart, links, sources=[distances], caption=caption)}"
            f"{report.artifact_table_html(found)}")


def _effects_html(links: report.ReportLinks, artifact_id: str, label: str) -> str:
    """Each Predictor's change from one Period to the next, with how it was measured; empty
    where none was measured."""
    effects = _artifact(links, artifact_id)
    if effects is None:
        return ""
    return (f"<p>Each Predictor's change from one Period to the next, "
            f"{page.escaped_text(label)}. Its interval rests on the weeks (or days) counted "
            "in the table's weeks_or_days column, not on the rows: a week's rows move "
            "together. "
            f"{_guides([BOOTSTRAP_ENTRY], links)}.</p>{report.artifact_table_html(effects)}")


def _bands_html(links: report.ReportLinks, search: PeriodSearch, test: ArtifactData,
                says_bands: bool) -> str:
    """Each Predictor's quantile bands, week by week, with the Period each week falls in,
    collapsed, for the search on every row; a search in a Segment cites its bands' Data packet
    file instead, as the paragraph says, since each table has a column for every Predictor's
    percentile and every level's share. Where `says_bands`, a sentence first says what bands
    are; elsewhere, a link back to it."""
    bands = links.artifacts[artifact_id_of("table:bands", search.key)]
    table = _time_table_of(links, search)
    if says_bands:
        gloss = (f'<p id="{BANDS_ANCHOR}">'
                 f"{page.escaped_text(BANDS_GLOSS.format(grain=table.grain))}</p>")
    else:
        gloss = (f'<p>For what bands are, see <a href="#{BANDS_ANCHOR}">where the page first '
                 "shows them</a>.</p>")
    if search.segment is not None:
        return (f"{gloss}<p>Each Predictor's bands at {page.escaped_text(search.segment)}, "
                f"{table.grain} by {table.grain} over "
                f"{count_of(len(bands.data), table.grain)}, are in their Data packet file "
                "rather than on this page, as a table for every Segment would make the page "
                "too large to open. The file has no Period column: each Period's first "
                f"{table.grain} is in the table of every count tried, above. "
                f"Evidence: {report.citation_chips([bands.id], links)}</p>")
    data = bands.data.rename(columns=_shown_percentile_columns(
        tuple(f"{name} " for name in table.quantiles), BAND_QUANTILES))
    labels = list(test.data["periods"])
    if not labels:
        labels = [ONE_PERIOD]
    firsts = _periods_of(links, search, table).starts[int(test.data["count"])]
    data.insert(1, "Period", [labels[position] for position in
                              np.searchsorted(firsts, np.arange(len(data)), "right") - 1])
    shown = replace(bands, data=data)
    summary = (f"Each Predictor's bands, {count_of(len(data), table.grain)}, with the Period "
               "of each: open to read")
    return f"{gloss}{page.collapsed(summary, report.artifact_table_html(shown))}"


def _shown_percentile_columns(prefixes: tuple[str, ...],
                              probabilities: tuple[float, ...]) -> dict[str, str]:
    """The displayed headings for the Data packet's percentile columns."""
    headings = {}
    for prefix in prefixes:
        for probability in probabilities:
            column = prefix + percentile_column_of(probability)
            headings[column] = prefix + percent_text(probability)
    return headings


def _recurring_html(links: report.ReportLinks, search: PeriodSearch) -> str:
    """The Periods each full year found on its own, and whether they recur, with any
    held-out effects."""
    found = links.artifacts[artifact_id_of("test:recurring", search.key)]
    tested = links.artifacts[artifact_id_of("test:recurring-test", search.key)]
    years = found.data["first_weeks_by_year"]
    by_year = "; ".join(f"{year}: weeks {_listed(weeks)}" for year, weeks in years.items())
    searched = (f"Each full year searched on its own put its Periods' first ISO weeks at: "
                f"{by_year}.")
    if not by_year:
        searched = "No full year was searched on its own."
    sentences = " ".join(tested.data["sentences"])
    held_out = artifact_id_of("table:held-out-effects", search.key)
    return (f"<p><b>Recurring Periods.</b> {page.escaped_text(searched)} "
            f"{page.escaped_text(sentences)} "
            f"{_guides([HELD_OUT_ENTRY], links)}. Evidence: "
            f"{report.citation_chips([found.id, tested.id], links)}</p>"
            f"{_effects_html(links, held_out, HELD_OUT)}")


def _listed(numbers: list[int]) -> str:
    """`numbers` as a list in a sentence."""
    return ", ".join(str(number) for number in numbers)


def _day_groups_html(links: report.ReportLinks, search: PeriodSearch) -> str:
    """The days of the week grouped, and whether the groups held on later weeks; empty at
    week grain."""
    found = _artifact(links, artifact_id_of("test:day-groups-found", search.key))
    tested = _artifact(links, artifact_id_of("test:day-groups", search.key))
    if found is None or tested is None:
        return ""
    groups = " against ".join(", ".join(group) for group in found.data["groups"])
    return (f"<p><b>Days of the week.</b> Grouped by how alike their Predictors are "
            f"distributed: {page.escaped_text(groups)}. "
            f"{page.escaped_text(str(tested.data['sentence']))} "
            f"{_guides([HELD_OUT_ENTRY], links)}. Evidence: "
            f"{report.citation_chips([found.id, tested.id], links)}</p>")


def _claims_html(inputs: StepInputs, links: report.ReportLinks, cited: list[str]) -> str:
    return "".join(report.claim_html(claim, links) for claim in _claims_citing(inputs, cited))


def _period_columns_html(inputs: StepInputs, links: report.ReportLinks,
                         cited: list[str]) -> str:
    """Show the Proposal and Decision beside the test that suggested the column."""
    shown = []
    for proposal in inputs.earlier[PROPOSAL_STEP].proposals:
        if proposal.artifact_ids[0] not in cited:
            continue
        shown.append(report.proposal_html(proposal, report.decision_of(proposal.id, inputs),
                                          links))
    return "\n".join(shown)


# --- The Grouping column week by week, and its Leads ------------------------------------------


def _grid_html(inputs: StepInputs, links: report.ReportLinks, searches: list[PeriodSearch],
               targets: list[str]) -> str:
    """Each Grouping column's groups week by week, with each group's size, and each Target's
    misses and Leads among them."""
    grids = _artifacts_starting(links, "table:grid-")
    if not grids:
        return ("<p>The Run file names no Grouping column, so there is no grid of groups "
                "week by week, and no Lead.</p>")
    shown = [f"<p>Beside the Periods, the groups of each Grouping column week by week, each "
             "with its size, and the groups where the models miss more, on the Validation "
             "part: Leads, pointers for qualitative research, never findings. A Lead's gap "
             "must persist into later data to pass every check. With under three years of "
             "history that can't be tested, so a Lead here is partial. With three or more "
             "years it is tested only on the Confirmation part, which a periods run never "
             "opens, so a periods run on three or more years raises no Lead, and explore "
             "raises it instead. "
             f"{_guides([LEADS_ENTRY, MISSES_ENTRY], links)}.</p>"]
    for grid in grids:
        shown.append(_group_sizes_html(grid, links))
    for target in targets:
        for name in _leads_names_of(searches, target):
            shown.append(_leads_html(inputs, links, name, target))
    return "\n".join(shown)


def _leads_names_of(searches: list[PeriodSearch], target: str) -> list[str]:
    """The name of each Leads table of `target`, one for each Clean dataset and Grouping
    column searched apart, as step 2 names it, such as `clean-shifts-1-staffing-site`."""
    names = [id_name_of_parts(search.clean_dataset, target, search.grouping_column)
             for search in searches
             if search.target == target and search.grouping_column is not None]
    return list(dict.fromkeys(names))


def _group_sizes_html(grid: ArtifactData, links: report.ReportLinks) -> str:
    """Each group's rows, Validation rows and weeks with rows, summed from the grid, then the
    whole grid, collapsed."""
    data = grid.data
    sizes = data.groupby("group", sort=False).agg(
        rows=("rows", "sum"), validation_rows=("validation_rows", "sum"),
        weeks_with_rows=("week", "count")).reset_index()
    collapsed = page.collapsed(
        f"{grid.title}: {count_of(len(data), 'table row')}, open to read",
        report.artifact_table_html(grid))
    return (f'<div class="numbers"><p><b>{page.escaped_text(grid.title)}</b>: each group\'s '
            f'size over every week (<span class="n">n = {number_text(grid.n)}</span> rows '
            f"with a date). Evidence: {report.citation_chips([grid.id], links)}</p>"
            f'<div class="table-scroll">{page.data_table(sizes)}</div></div>{collapsed}')


def _leads_html(inputs: StepInputs, links: report.ReportLinks, name: str, target: str) -> str:
    """One Target's misses in each group of a Grouping column, drawn as dots, and its Leads,
    each claim repeated; `name` names both tables."""
    leads = links.artifacts[artifact_id_of("table:leads", name)]
    shown = [f"<h3>{page.escaped_text(leads.title)}, for {page.escaped_text(target)}</h3>"]
    misses = _artifact(links, artifact_id_of("table:segment-misses", name))
    if misses is not None:
        measures = [measure for measure in MISS_MEASURES
                    if f"{measure}_low" in misses.data.columns]
        chart = segment_gaps_chart(misses.data, measures, target,
                                   artifact_id_of("graph:segment-misses", name),
                                   drawn_for=report.drawn_from(links, misses.id))
        caption = f"{misses.caption} {chart.artifact.caption}"
        figure = report.add_figure(chart, links, sources=[misses], caption=caption)
        shown.append(f"<p>{_guides([MISSES_ENTRY, UNIT_INTERVAL_ENTRY], links)}.</p>{figure}")
    shown += [report.claim_html(claim, links) for claim in _claims_citing(inputs, [leads.id])]
    shown.append(report.artifact_table_html(leads))
    return "\n".join(shown)


# --- Each Predictor week by week, and the weeks the data can't explain -----------------------


def _control_charts_of(links: report.ReportLinks, searches: list[PeriodSearch]
                       ) -> list[tuple[str, ArtifactData]]:
    """Each control chart step 3 made, with its Predictor, from the searches of every row."""
    charts = {}
    for search in searches:
        if search.segment is not None:
            continue
        for predictor in search.predictors:
            name = artifact_id_of("table:control-chart", search.clean_dataset,
                                  search.date_column, predictor)
            start = f"{name}-"
            for artifact in _artifacts_starting(links, start):
                charts[artifact.id] = (predictor, artifact)
    return list(charts.values())


def _chart_of(artifact: ArtifactData, chart_name: str) -> ControlChart:
    """A control chart as step 3's table holds it, one row per week and panel."""
    data = artifact.data
    panels = []
    for statistic, rows in data.groupby("panel", sort=False):
        flagged = rows["flagged"].fillna("").astype(str).tolist()
        signals: dict[str, list[int]] = {}
        for position, rules in enumerate(flagged):
            for rule in rules.split():
                signals.setdefault(rule, []).append(position)
        panels.append(ChartPanel(statistic=str(statistic),
                                 points=rows["point"].to_numpy(dtype=float),
                                 center=rows["center"].to_numpy(dtype=float),
                                 lower=rows["lower"].to_numpy(dtype=float),
                                 upper=rows["upper"].to_numpy(dtype=float), signals=signals))
    first = data[data["panel"] == panels[0].statistic]
    rows_missing, notes = report.chart_notes_of(first)
    return ControlChart(chart=chart_name, subgroups=first["week"].astype(str).to_numpy(),
                        sizes=first["rows"].to_numpy(dtype=np.int64), panels=panels,
                        n=artifact.n, rows_missing=rows_missing, notes=notes)


def _chart_name_of(artifact: ArtifactData) -> str:
    """A control chart's name, the end of its Artifact's id: "i_mr"."""
    return artifact.id.rsplit("-", 1)[1]


def _week_by_week_html(links: report.ReportLinks, searches: list[PeriodSearch]) -> str:
    """Each measured, counted or yes/no Predictor's control chart, week by week, on every
    row."""
    charts = _control_charts_of(links, searches)
    if not charts:
        return ("<p>No Predictor here is measured, counted or a yes or no with values that "
                "vary, so none is charted week by week.</p>")
    guides = {row.name: row.guide for row in CHARTS}
    shown = ["<p>Each Predictor that is measured, counted or a yes or no, week by week on "
             "every row, as a control chart: a week beyond its limits is unusual against "
             "this process's own spread, a week to look at, never a verdict.</p>"]
    for predictor, artifact in charts:
        name = _chart_name_of(artifact)
        chart = control_chart(_chart_of(artifact, name), predictor,
                              artifact.id.replace("table:", "graph:", 1),
                              drawn_for=report.drawn_from(links, artifact.id))
        figure = report.add_figure(chart, links, sources=[artifact],
                                   caption=artifact.caption)
        shown.append(f"<p>{report.predictor_link(predictor)}: "
                     f"{_beyond_html(artifact.data)} "
                     f"{_guides([guides[name], RUN_RULES_ENTRY], links)}.</p>{figure}")
    return "\n".join(shown)


def _beyond_html(data: pd.DataFrame) -> str:
    """How many weeks lie beyond the limits of a control chart's first panel, and what many
    of them mean."""
    first = data[data["panel"] == data["panel"].iloc[0]]
    beyond = int(_beyond_the_limits(first).sum())
    said = (f"{number_text(beyond)} of its {count_of(len(first), 'week')} lie beyond the "
            f"limits of its {page.escaped_text(str(first['panel'].iloc[0]))} panel.")
    if beyond * MANY_BEYOND > len(first):
        said = (f"{said} That many weeks beyond the limits means the weeks differ by more "
                "than their own week-to-week spread, as Periods would make them.")
    return said


def _calendar_html(links: report.ReportLinks, searches: list[PeriodSearch]) -> str:
    """Each spike on an I-MR chart: a run of one or two weeks beyond its limits, too short to
    be a Period, whose jump in and jump back its moving range both flag; named plainly as a
    calendar effect the data can't explain."""
    named = []
    for predictor, artifact in _control_charts_of(links, searches):
        named += _spikes_html(predictor, artifact, links)
    opening = (f"<p>A Period is at least {count_of(SHORTEST_WEEKS, 'week')} long, so a week "
               "or two that jumps beyond a control chart's limits and straight back can't be "
               "one: such as a holiday week. Each such spike on an I-MR chart, whose moving "
               "range flags both the jump in and the jump back, is named here rather than "
               "modelled away. A single week just beyond the limits, which the moving range "
               "doesn't flag, isn't named: with Periods in the data, the limits drawn over "
               "every week put some ordinary weeks of a high or low Period beyond them.</p>")
    if not named:
        return f"{opening}<p>No I-MR chart here has such a spike, so no week is named.</p>"
    spikes = "\n".join(named)
    return f"{opening}{spikes}"


def _spikes_html(predictor: str, artifact: ArtifactData, links: report.ReportLinks
                 ) -> list[str]:
    """Each spike on a control chart with a moving range panel, as its sentence: a run of
    fewer than SHORTEST_WEEKS neighbouring weeks its first panel flags beyond the limits,
    where the moving range also flags the jump into its first week and the jump out after its
    last; none for a chart with no moving range."""
    panels = {str(statistic): rows.reset_index(drop=True)
              for statistic, rows in artifact.data.groupby("panel", sort=False)}
    if MOVING_RANGE not in panels:
        return []
    location = list(panels.values())[0]
    beyond = _beyond_the_limits(location)
    jumps = _beyond_the_limits(panels[MOVING_RANGE])
    shown = []
    for run in _runs_of(beyond):
        after = run[-1] + 1
        if len(run) >= SHORTEST_WEEKS or after == len(jumps):
            continue
        if not (jumps[run[0]] and jumps[after]):
            continue
        weeks = location.iloc[run]
        span = f"the week of {weeks['week'].iloc[0]}"
        if len(run) > 1:
            span = f"the weeks of {' and '.join(weeks['week'].astype(str))}"
        points = " and ".join(number_text(float(point)) for point in weeks["point"])
        seen = (f"{predictor} stood at {points} on its control chart, beyond its limits of "
                f"{number_text(float(weeks['lower'].iloc[0]))} to "
                f"{number_text(float(weeks['upper'].iloc[0]))}")
        shown.append(f'<p class="numbers">'
                     f"{page.escaped_text(report.calendar_effect_sentence(span, seen))} "
                     f'<span class="n">n = {number_text(int(weeks["rows"].sum()))}</span> '
                     "rows. "
                     f"Evidence: {report.citation_chips([artifact.id], links)}</p>")
    return shown


def _beyond_the_limits(panel: pd.DataFrame) -> np.ndarray:
    """Whether each week of a control chart's panel lies beyond its limits (run rule 1): its
    `flagged` rules, each set apart by a space, name it."""
    named = rf"(?:^|\s){re.escape(BEYOND_THE_LIMITS)}(?:\s|$)"
    flagged = panel["flagged"].fillna("").astype(str)
    return flagged.str.contains(named, regex=True).to_numpy(dtype=bool)


def _runs_of(flags: np.ndarray) -> list[list[int]]:
    """The positions of `flags` that are set, in runs of neighbours."""
    runs: list[list[int]] = []
    for position in np.flatnonzero(flags):
        if runs and runs[-1][-1] == position - 1:
            runs[-1].append(int(position))
        else:
            runs.append([int(position)])
    return runs


# --- Rows dropped, and the data's names -------------------------------------------------------


def _rows_dropped(links: report.ReportLinks) -> list[tuple[str, int, int, str]]:
    """Each date column read, and the rows with no date, which no search reads."""
    step = links.step_titles.get(DATED_STEP, DATED_STEP.replace("_", " "))
    dated = links.artifacts[DATED_DATA_ID].data
    return [(f"{step}: {row['clean_dataset']}, {row['date_column']}", int(row["rows"]),
             int(row["rows_with_a_date"]),
             "a row with no date has no week, so no search reads it; it stays in the Clean "
             "dataset, and a Period column labels it \"outside\". A week cut short by the "
             "first or last date is left out of the search too, as each search's bands say")
            for row in dated.to_dict("records")]


def _data_names(inputs: StepInputs, links: report.ReportLinks, searches: list[PeriodSearch]
                ) -> list[str]:
    """The names from the person's data and Run file the page shows beyond its columns, for
    the honesty checks: each search's names and Segment, each Period column and its labels,
    the columns of the tables named from the data's levels, each group, Segment and Period
    a table lists, and each Decision's reason."""
    names = []
    for search in searches:
        names += [search.key, search.column_stem]
        if search.segment is not None:
            names.append(str(search.segment))
    for proposal in inputs.earlier[PROPOSAL_STEP].proposals:
        names += [str(proposal.change["column"]), *proposal.change["periods"]]
    for artifact in _artifacts_starting(links, "table:"):
        if artifact.id.startswith(NAMED_FROM_THE_DATA):
            names += [str(column) for column in artifact.data.columns]
        for column in GROUP_COLUMNS:
            if column in artifact.data.columns:
                names += artifact.data[column].dropna().astype(str).tolist()
    for decision in inputs.run_file["decisions"].values():
        names.append(str(decision["reason"]))
    return [name for name in dict.fromkeys(names) if name]
