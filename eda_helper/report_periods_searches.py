"""Each Target's searches in periods' Report: each search's distances, effects and bands, the
periods that recur and the day groups, with the Claims and the period columns they cite.

Each change from one Period to the next whose interval was measured is a claim
(`effect_findings`), and a search's changes are drawn Predictor by Predictor
(`effects_figure`), the graph a section led by one of them draws.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

import pandas as pd

from . import page, report, report_claims
from .report_figures import add_figure, artifact_table_html, drawn_from, source_sentence
from .report_overview import Finding
from .report_results import decision_of
from .report_statements import claim_html, proposal_html
from .artifacts import artifact_id_of
from .charts_findings import RowsDrawn, distance_heatmap_chart, effect_sizes_chart
from .effect_sizes import Effect
from .period_search import PeriodSearch
from .period_search import percentile_column_of
from .period_tests import HELD_OUT, IN_SAMPLE
from .records import ArtifactData, StepInputs
from .report_periods_shared import (
    _summary_sentence, ONE_PERIOD, _artifact, _claims_citing, _periods_of,
    _time_table_of, _timeline_test, _where, _where_long,
)
from .steps_periods import BAND_QUANTILES, PROPOSAL_STEP
from .text import percent_text
from .wording import count_of


SEARCH_ENTRY = "dynamic-programming-periods"


DISTANCE_ENTRY = "wasserstein-distance"


HELD_OUT_ENTRY = "held-out-year-test"


BOOTSTRAP_ENTRY = "block-bootstrap"


# What a Predictor's bands are, said once, where the page first shows them: the percentiles
# are steps_periods' BAND_QUANTILES, and {grain} is the search's week or day.
BANDS_GLOSS = ("A Predictor's bands are the 5th, 25th, 50th (the median), 75th and 95th "
               "percentiles of each {grain}'s values, in the Predictor's own units, which mark "
               "out the middle half of them and the middle 90%; for a category, they are each "
               "level's share of the {grain}'s rows that hold a level.")


# The id of the gloss's paragraph, which every later search's bands link back to.
BANDS_ANCHOR = "what-bands-are"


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
    shown.append(_effects_html(links, in_sample_effects_id(search), IN_SAMPLE))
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
                                   artifact_id_of("graph:distance-heatmap", search.key),
                                   drawn_for=drawn_from(links, distances.id))
    found = links.artifacts[artifact_id_of("table:period-search", search.key)]
    caption = f"{_where_long(search)}. {chart.artifact.caption}"
    if not test.data["kept"]:
        caption = (f"{caption} The test kept none of these "
                   f"{count_of(periods.count, 'Period')}, so these rows are {ONE_PERIOD}.")
    return (f"<p>How far apart each two {table.grain}s are, and where the search put its "
            f"boundaries. {report.guide_links([DISTANCE_ENTRY, SEARCH_ENTRY], links)}</p>"
            f"{add_figure(chart, links, sources=[distances], caption=caption)}"
            f"{artifact_table_html(found)}")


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
            f"{report.guide_links([BOOTSTRAP_ENTRY], links)}</p>{artifact_table_html(effects)}")


def in_sample_effects_id(search: PeriodSearch) -> str:
    """The id of the table of a search's in-sample changes from Period to Period."""
    return artifact_id_of("table:in-sample-effects", search.key)


def held_out_effects_id(search: PeriodSearch) -> str:
    """The id of the table of a search's changes measured on its held-out year."""
    return artifact_id_of("table:held-out-effects", search.key)


def _measured_rows(links: report.ReportLinks, table_id: str) -> pd.DataFrame:
    """The rows of the effects table `table_id` whose interval was measured and holds its
    estimate, in the table's order; none where the run made no such table."""
    effects = _artifact(links, table_id)
    if effects is None:
        return pd.DataFrame()
    rows = effects.data
    low, high = rows["interval_low"].astype(float), rows["interval_high"].astype(float)
    estimate = rows["estimate"].astype(float)
    return rows[np.isfinite(low) & np.isfinite(high) & (low <= estimate) & (estimate <= high)]


def _change_text_of(row: dict[str, object]) -> str:
    """What a change from one Period to the next measures, in words: "the median of the
    weekly medians of load, Period 2 minus Period 1", or for a category level's shares, "the
    median of the weekly shares of store in channel, ..."."""
    measured = str(row["measure"]).removeprefix("difference in ")
    joined = "in" if "weekly shares of " in measured else "of"
    return (f"{measured} {joined} {row['predictor']}, Period {row['later']} minus Period "
            f"{row['earlier']}")


def effect_findings(links: report.ReportLinks, search: PeriodSearch) -> list[Finding]:
    """Each in-sample change from one Period to the next of `search` whose interval was
    measured, as a claim: a difference with its interval at the run's level, not checked,
    since the same weeks found the Periods and measured it."""
    how_sure = report_claims.not_checked(
        "the same weeks found the Periods and measured this change, so it is likely further "
        "from zero, and its interval narrower, than on new weeks")
    table_id = in_sample_effects_id(search)
    return [Finding(
                topic="change_detection", evidence=f"change_detection#change-{search.key}",
                what=_change_text_of(row), number=float(row["estimate"]),
                interval=(float(row["interval_low"]), float(row["interval_high"])), unit="",
                level=links.level, difference=True,
                pointer=report_claims.Pointer(table=table_id), how_sure=how_sure)
            for row in _measured_rows(links, table_id).to_dict("records")]


def effects_figure(links: report.ReportLinks, search: PeriodSearch, table_id: str,
                   headline: report_claims.NumberClaim | None = None) -> str:
    """The changes from Period to Period in the effects table `table_id` whose interval was
    measured, each a dot with its interval: the first such change's Predictor's alone, in its
    own units. A `headline` is that first change as a claim (`effect_findings`' first), and
    the caption states its number and interval. Empty where no change's interval was
    measured."""
    rows = _measured_rows(links, table_id)
    if rows.empty:
        return ""
    predictor = rows["predictor"].iloc[0]
    changes = rows[rows["predictor"] == predictor].to_dict("records")
    effects = [Effect(measure=str(row["measure"]), estimate=float(row["estimate"]),
                      interval=(float(row["interval_low"]), float(row["interval_high"])),
                      interval_method=str(row["interval_method"]), standardized=False,
                      n=int(row["rows"]))
               for row in changes]
    names = [f"Period {row['later']} minus Period {row['earlier']}" for row in changes]
    source = links.artifacts[table_id]
    chart = effect_sizes_chart(names, effects, "", artifact_id_of(
        "graph:changes", table_id.removeprefix("table:"), str(predictor)),
        drawn_for=drawn_from(links, table_id),
        rows_drawn=RowsDrawn(title=f"Change in {predictor} from Period to Period",
                             row_axis="Periods compared", columns=(str(predictor),)))
    caption = (f"{_where_long(search)}. Each dot is {predictor}'s change from one Period to "
               "the next, in its own units, and its line the "
               f"{report_claims.interval_words(links.level)}; the dashed line is no change. "
               f"Each change is {changes[0]['label']}.")
    if headline is not None:
        stated = report_claims.estimate_text(headline.number, headline.interval, headline.unit,
                                             level=headline.level)
        caption = f"{caption} The change the section leads with is {stated}."
    caption = f"{caption} {source_sentence('Drawn', source.id)}"
    return add_figure(chart, links, sources=[source], caption=caption)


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
        first = page.link_html(f"#{BANDS_ANCHOR}", "where the page first shows them")
        gloss = f"<p>For what bands are, see {first}.</p>"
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
    return f"{gloss}{page.collapsed(summary, artifact_table_html(shown))}"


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
    held_out = held_out_effects_id(search)
    return (f"<p><b>Recurring Periods.</b> {page.escaped_text(searched)} "
            f"{page.escaped_text(sentences)} "
            f"{report.guide_links([HELD_OUT_ENTRY], links)} Evidence: "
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
            f"{report.guide_links([HELD_OUT_ENTRY], links)} Evidence: "
            f"{report.citation_chips([found.id, tested.id], links)}</p>")


def _claims_html(inputs: StepInputs, links: report.ReportLinks, cited: list[str]) -> str:
    return "".join(claim_html(claim, links) for claim in _claims_citing(inputs, cited))


def _period_columns_html(inputs: StepInputs, links: report.ReportLinks,
                         cited: list[str]) -> str:
    """Show the Proposal and Decision beside the test that suggested the column."""
    shown = []
    for proposal in inputs.earlier[PROPOSAL_STEP].proposals:
        if proposal.artifact_ids[0] not in cited:
            continue
        shown.append(proposal_html(proposal, decision_of(proposal.id, inputs),
                                   links))
    return "\n".join(shown)
