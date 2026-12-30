"""Periods Topics from saved searches, temporal checks and accepted Period columns.

The timeline reads uncertain boundaries and incomplete weeks from Artifact captions.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import replace

from . import page, report, report_claims, report_shared_topics
from .report_figures import (
    add_figure, artifact_table_html, counts_figure, drawn_from, requested_graphs,
)
from .report_overview import Finding
from .report_results import (
    decided_lineage, decision_of, exposure_scopes, folder_lineage, reasons_of,
)
from .report_statements import proposal_html
from .artifacts import artifact_id_of
from .charts_findings import CSS as CHART_CSS
from .charts_findings import period_timeline_chart
from .run_log.lineage import stands
from .paths import LINEAGE_FILE
from .period_search import PeriodSearch
from .period_search import searches_of
from .period_tests import TARGET_QUANTILES
from .records import ArtifactData, LineageEntry, StepInputs
from .replay_recipe import script_parts
from .replay_workflows import PERIODS
from .report_pages import Section, nothing_to_draw_note
from .report_periods_searches import (
    HELD_OUT_ENTRY, _claims_html, _day_groups_html, _period_columns_html, _recurring_html,
    _search_html, _shown_percentile_columns, effect_findings, effects_figure,
    held_out_effects_id, in_sample_effects_id,
)
from .report_periods_shared import (
    _summary_sentence, ONE_PERIOD, _artifact, _artifacts_starting, _periods_of,
    _time_table_of, _timeline_test, _where_long,
)
from .report_periods_weeks import MISSES_ENTRY, _calendar_html, _grid_html, _week_by_week_html
from .report_shared_topics import Part
from .run_file import RUN_PLAN_ID
from .run_plan import STEP as RUN_PLAN_STEP
from .segments import SEGMENT_TEST_METHOD
from .steps_periods import DATED_DATA_ID, PERIOD_COLUMNS_ID, PROPOSAL_STEP, SEARCHES_ID
from .wording import count_of


# The Statistics guide entries the sections link.
PERIODS_ENTRY = "periods"
TIMELINE_TEST_ENTRY = "block-permutation-test"
# The Statistics guide entry of each Test ledger method steps_periods names.
METHOD_ENTRIES = {
    "block permutation test (period_tests.timeline_test)": TIMELINE_TEST_ENTRY,
    "held-out-year test (period_tests.recurring_test)": HELD_OUT_ENTRY,
    "block permutation test of a held-out effect (period_tests.recurring_test)":
        HELD_OUT_ENTRY,
    "day-of-week groups on held-out weeks (period_tests.day_groups_test)": HELD_OUT_ENTRY,
    SEGMENT_TEST_METHOD: MISSES_ENTRY,
}
# The step whose results the Report reads, by its function's name.
DATED_STEP = "dated_clean_dataset"
# The tables whose columns are named from the data (a level, such as "channel share web"),
# and the columns of a table that list groups, Segments or Periods by their names.
NAMED_FROM_THE_DATA = ("table:bands-", "table:targets-by-period-")
GROUP_COLUMNS = ("group", "segment", "period")


def periods_report(inputs: StepInputs) -> report.ReportPlan:
    """Record possible exposure to held-out results without opening Confirmation."""
    searches = searches_of(inputs.earlier)
    links = report.links_of(inputs, _predictors_of(inputs))
    graphs, notices, seconds = requested_graphs(inputs, links)
    scope = ("Periods searches dated rows using Predictors alone. "
             "It checks model errors on Validation rows. For a later-year check, "
             "the search fixes the boundaries before checking whether they recur "
             "in the year set aside. A periods run never opens Confirmation.")
    datasets: dict[str, list[str | None]] = {}
    for search in searches:
        if search.segment is None:
            datasets.setdefault(search.clean_dataset, []).append(search.target)
    findings = _principal_findings(inputs, links)
    return report.plan_of(
        inputs, links, scope, notices, graph_seconds=seconds,
        findings=tuple(findings[:report_claims.MOST_FINDINGS]),
        findings_left_out=report_claims.findings_left_out_text(
            len(findings), "changes from one Period to the next", "change_detection"),
        graphs=graphs, previews=exposure_scopes(inputs, datasets),
        lineage=_read_and_decided_lineage(inputs), method_entries=METHOD_ENTRIES,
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
             body=_week_by_week_html(links, searches, inputs.study_folder)),
        Part(key="not-explained", heading="Weeks the data can't explain",
             body=_calendar_html(links, searches))])
    return report_shared_topics.temporal_structure(parts)


def change_detection(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    searches = searches_of(inputs.earlier)
    sections = [Section(key="timeline", label="Periods along the timeline",
                        finding=_opening_html(links, searches)),
                Section(key="searched", label="What periods searched",
                        finding=_searched_html(inputs, links))]
    says_bands = True
    for search in searches:
        body = _search_html(inputs, links, search, says_bands)
        if _timeline_test(links, search) is not None:
            says_bands = False
        found = effect_findings(links, search)
        headline = found[0] if found else None
        sections.append(Section(
            key=f"change-{search.key}", label=_where_long(search), finding=body,
            headline=headline,
            graph=effects_figure(links, search, in_sample_effects_id(search), headline)))
    return sections + [part.section() for part in script_parts(links, PERIODS)]


def _principal_findings(inputs: StepInputs, links: report.ReportLinks
                        ) -> list[Finding]:
    """The results the overview's Principal findings are the first of: the
    in-sample changes from one Period to the next whose interval was measured
    (`effect_findings`), from the searches on every row. Each Target's changes are ranked
    strongest first (`_strength`), and the Targets take turns in the order the searches ran,
    so each Target has a finding before any has a second. The overview says when there are
    only 1 or 2, and that there are none where no Period was kept."""
    by_target: dict[str, list[Finding]] = {}
    for search in searches_of(inputs.earlier):
        if search.segment is None:
            by_target.setdefault(search.target, []).extend(effect_findings(links, search))
    ranked = [sorted(found, key=_strength, reverse=True) for found in by_target.values()]
    taken = []
    for turn in itertools.zip_longest(*ranked):
        taken += [finding for finding in turn if finding is not None]
    return taken


def _strength(finding: Finding) -> float:
    """How strong a change is, free of its Predictor's units, so changes of different
    Predictors compare: its distance from no change over its interval's width."""
    low, high = finding.interval
    width = high - low
    return abs(finding.number) / width if width > 0 else math.inf


def period_comparisons(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    sections = []
    for proposal in inputs.earlier[PROPOSAL_STEP].proposals:
        if not stands(decision_of(proposal.id, inputs), ("accept",)):
            continue
        column = str(proposal.change["column"])
        table_id = artifact_id_of("table:targets-by-period", column)
        targets = _artifact(links, table_id)
        if targets is None:
            sections.append(Section(
                key=table_id, label="Missing comparison",
                finding=f"<p>You accepted {report.predictor_link(column)}, but its "
                     "comparison table is missing.</p>",
                graph=nothing_to_draw_note("Its comparison table is missing, so there is "
                                           "nothing to draw.")))
            continue
        headings = _shown_percentile_columns(("",), TARGET_QUANTILES)
        shown = replace(targets, data=targets.data.rename(columns=headings))
        body = (f"<p>Accepted Period column {report.predictor_link(column)}. "
                "The search used Predictors alone. These differences describe outcomes "
                "in the observed rows. They cannot tell us why the outcomes differ.</p>"
                f"{artifact_table_html(shown)}")
        sections.append(Section(key=targets.id, label=targets.title, finding=body,
                                graph=_period_rows_figure(links, targets, column)))
    if not sections:
        sections.append(Section(key="no-comparisons", label="Period columns",
                                finding="<p>No accepted Period column to compare.</p>",
                                graph=nothing_to_draw_note(
                                    "No Period column was accepted, so there is nothing "
                                    "to draw.")))
    return sections


def _period_rows_figure(links: report.ReportLinks, targets: ArtifactData, column: str) -> str:
    """The rows in each Period of the accepted Period column `column`, and outside them,
    counted from the comparison table `targets`: how many rows each Period's percentiles
    rest on."""
    data = targets.data
    return counts_figure(
        links, [int(rows) for rows in data["rows"]], [str(period) for period in data["period"]],
        column, artifact_id_of("graph:period-rows", column), targets, ordered=True,
        counted=f"Each bar counts the rows in one Period of {column}, or outside them, that "
                "its Target's percentiles in the table rest on.")


def recurrence_and_validation(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    sections = []
    for search in searches_of(inputs.earlier):
        if _timeline_test(links, search) is not None:
            cited = [artifact_id_of("test:recurring-test", search.key),
                     held_out_effects_id(search)]
            body = (f"{_recurring_html(links, search)}{_claims_html(inputs, links, cited)}"
                    f"{_period_columns_html(inputs, links, cited)}")
            graph = effects_figure(links, search, held_out_effects_id(search))
            if not graph:
                graph = nothing_to_draw_note("No change from one Period to the next was "
                                             "measured with an interval on a held-out year, "
                                             "so there is nothing to draw.")
            sections.append(Section(key=f"recurrence-{search.key}",
                                    label=_where_long(search), finding=body, graph=graph))
    if not sections:
        sections.append(Section(
            key="no-recurrence", label="Recurring Periods",
            finding="<p>Too few weeks or days had rows to search for changes, so there "
                 "were no Period boundaries to test for recurrence.</p>",
            graph=nothing_to_draw_note("No Period boundary was tested for recurrence, so "
                                       "there is nothing to draw.")))
    return sections


def segments_and_leads(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    targets = [str(target["target"]) for target in inputs.run_file["objective"]["targets"]]
    graph = ""
    if not _artifacts_starting(links, "table:grid-"):
        graph = nothing_to_draw_note("The Run file names no Grouping column, so there are no "
                                     "groups to draw.")
    return report_shared_topics.segments_and_leads(
        [Part(key="grid", heading="Each group week by week, and its Leads",
              body=_grid_html(inputs, links, searches_of(inputs.earlier), targets),
              graph=graph)])


# --- What the results hold --------------------------------------------------------------------


def _predictors_of(inputs: StepInputs) -> list[str]:
    """The columns the page gives a Lineage: each Target's Predictors, then each Period column
    a Decision accepted."""
    predictors = []
    for target in inputs.run_file["objective"]["targets"]:
        predictors += target["predictors"]
    predictors += [record.column for record in inputs.earlier[PROPOSAL_STEP].change_records]
    return list(dict.fromkeys(predictors))


def _read_and_decided_lineage(inputs: StepInputs) -> list[LineageEntry]:
    """The Lineage the page shows: each Clean dataset's and Derived set's the run read, as
    its folder holds it, then the run's own (`report_results.decided_lineage`): an entry for
    each Period column accepted, and a "left as it was" entry for each column a rejected
    Proposal (but the Run plan's) would have changed."""
    named = inputs.run_file["inputs"]
    folders = [inputs.study_folder / name for name in [*named["clean_datasets"],
                                                       *named["derived_sets"]]]
    read = folder_lineage(folder for folder in folders
                          if (folder / LINEAGE_FILE).is_file())
    return read + decided_lineage(inputs, changing_no_column=(RUN_PLAN_ID,))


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
             f"{report.guide_links([PERIODS_ENTRY, TIMELINE_TEST_ENTRY], links)}</p>"]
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


def _strip_html(links: report.ReportLinks, search: PeriodSearch, test: ArtifactData) -> str:
    """The Periods a search's test kept, on a timeline."""
    table = _time_table_of(links, search)
    periods = replace(_periods_of(links, search, table),
                      count=int(test.data["count"]))
    found = links.artifacts[artifact_id_of("table:period-search", search.key)]
    chart = period_timeline_chart(table, periods,
                                  artifact_id_of("graph:timeline", search.key),
                                  drawn_for=drawn_from(links, found.id,
                                                               ledger_ids=[test.id]))
    caption = f"{_where_long(search)}. {chart.artifact.caption}"
    return add_figure(chart, links, sources=[found, test], caption=caption)


# --- What periods searched --------------------------------------------------------------------


def _searched_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """The Run plan, each date column read, and every search with what its test said and the
    Period columns proposed from it, and which of its changes lead the overview."""
    searches = links.artifacts[SEARCHES_ID]
    shown = [f"<p>{page.escaped_text(searches.caption)} Evidence: "
             f"{report.citation_chips([SEARCHES_ID], links)}</p>",
             "<p>The overview's Principal findings are the changes found on every row, not "
             "within a Segment: each Target's strongest first, the Targets taking turns, a "
             "change's strength being its size over its interval's width.</p>"]
    for proposal in inputs.earlier[RUN_PLAN_STEP].proposals:
        shown.append(proposal_html(proposal, decision_of(proposal.id, inputs),
                                   links))
    shown.append(artifact_table_html(links.artifacts[DATED_DATA_ID]))
    shown.append(artifact_table_html(links.artifacts[PERIOD_COLUMNS_ID]))
    return "\n".join(shown)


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
    names += reasons_of(inputs)
    return [name for name in dict.fromkeys(names) if name]
