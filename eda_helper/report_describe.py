"""Describe's exploratory findings, grouped by the questions each Topic answers."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable

import numpy as np
import pandas as pd

from . import page, report, report_claims, report_shared_topics
from .artifacts import artifact_id_of, artifact_of, packet_path_of
from .charts_distributions import CSS as DISTRIBUTION_CSS
from .charts_distributions import Chart, association_heatmap_chart, level_counts_chart_of_counts
from .charts_findings import (BEYOND_THE_LIMITS, control_chart, stability_index_chart,
                              undirected_graph_chart)
from .charts_findings import CSS as FINDINGS_CSS
from .charts_quality import capability_chart, pareto_chart
from .graphical_models import VISIBLE_PARTIAL_CORRELATION
from .intervals import level_text
from .records import ArtifactData, LineageEntry, StepInputs, UndirectedEdge
from .report_explore_control_charts import (
    CONTROL_CHART_ENTRIES, _control_chart_of, _unusual_weeks_html,
)
from .report_explore_drift import drift_html, unusual_rows_html
from .report_explore_shared import (
    _available_guide_links, _evidence, _figure_drawn_from, _guide_links, _table_html,
)
from .paths import PACKET_FOLDER
from .report_pages import Section, nothing_to_draw_note
from .report_shared_topics import Part, impact_graph, impact_html
from .report_prepare import preparation_id, register_preparation
from .report_prepare_cards import missing_shares_of
from .report_topics import setting_reason, unmade_reason
from .run_file import population_text, whole_population
from .run_summary import DRIFT_READ_ID
from .steps_explore import PSI_PARTS_ID
from .suite_transforms import days_since_first_date
from .steps_describe import (
    ASSOCIATIONS_ID,
    CAPABILITY_ID,
    CAPABILITY_READ_ID,
    GGM_FIT_ID,
    GGM_ID,
    PROFILE,
    TOP_TERMS_ID,
    VIF_ID,
    _capability_reading_of,
    _strongest_rows,
)
from .text import number_text
from .wording import count_of, joined_as_list

# Stable section keys keep notes attached to their findings.
DISTRIBUTIONS = ("distributions", "Each column's distribution")
MISSINGNESS = ("warnings", "Missing values")
PAIRS = ("relationships", "The strongest pairs of columns")
CLUSTERS = ("overlap", "Columns that overlap (collinear clusters)")
ADJUSTED_GRAPH = ("gaussian-graphical-model", "Gaussian graphical model")
ROW_GROUPS = ("similar_rows", "Groups of rows alike")
UNUSUAL_ROWS = ("unusual_rows", "Unusual rows")
DRIFT = ("drift", "Drift")
WEEKLY = ("control_charts", "Weekly control charts and process capability")
QUESTIONS = ("candidate_targets", "Questions worth asking")
# The Statistics guide's entries each part links.
DISTRIBUTION_ENTRIES = ("why-no-mean-for-skewed-data", "skew-and-qq-correlation", "aic",
                        "anderson-darling")
COLLINEARITY_ENTRIES = ("vif", "gvif", "condition-indices")
ROW_GROUP_ENTRIES = ("segment-clusters",)
CAPABILITY_ENTRIES = ("process-capability",)
TOP_TERMS_ENTRIES = ("top-terms",)
# The tables each part shows, by id.
QUANTILES_ID = "table:quantiles"
LEVELS_ID = "table:levels"
FITS_PREFIX = "table:fits-"
MISSING_IDS = ("table:missing-by-column", "table:missing-patterns")
CONDITION_ID = "table:condition-indices"
CLUSTERS_ID = "table:collinear-clusters"
ROW_GROUPS_ID = "table:row-groups"
CHART_PREFIX = "table:control-chart-"
# The id each weekly chart's graph is given, before its measure's name; and each category's
# Pareto and each capability graph, before its column's.
GRAPH_PREFIX = "graph:control-chart"
PARETO_PREFIX = "graph:pareto"
CAPABILITY_GRAPH_PREFIX = "graph:capability"
# The steps whose results the parts read.
WEEKLY_STEP = "weekly_charts"
ROW_GROUPS_STEP = "row_groups"
# The weekly_charts step's size that counts the weeks its date holds.
WEEKS_SIZE = "W"
# The page's bounds. Full results remain in the Data packet.
LEVELS_SHOWN = 10
CHARTS_DRAWN = 20
ADJUSTED_GRAPH_COLUMNS_SHOWN = 40
ADJUSTED_GRAPH_EDGES_SHOWN = 200
# The most strongest pairs the overview leads with as its Principal findings (D04, D44).
MOST_PAIR_FINDINGS = 5
# A pair's measure (a correlation, Cramer's V) has no unit.
PAIR_UNIT = ""
# What each pair's finding is shown with.
PAIR_WARNINGS = ("Exploratory, found by measuring every pair: a lead to check on new rows, "
                 "not a settled effect.",
                 "Two columns that go together don't show that either one sets the other.")
# The ids of the graphs the Report draws as the strongest pairs', the groups' and the
# Predictors' stability's essential graphs.
PAIRS_GRAPH_ID = "graph:strongest-pairs"
ROW_GROUPS_GRAPH_ID = "graph:group-sizes"
STABILITY_GRAPH_ID = "graph:stability-index"


def describe_report(inputs: StepInputs) -> report.ReportPlan:
    """Record possible exposure across all columns when Describe used held-out rows."""
    links = report.links_of(inputs, _columns_of(inputs))
    whole = whole_population(inputs.run_file)
    context = (f"<p>Describe used the {page.escaped_text(population_text(whole))}. Findings "
               "are exploratory.")
    previews = ()
    qualifications = ()
    if whole:
        previews = report.exposure_scopes(inputs, {_clean_dataset_of(links): [None]})
        warning = ("This whole population analysis includes held-out rows. "
                   "Use fresh data to check questions it suggested.")
        qualifications = (warning,)
        context += f" {warning}"
    context = f"{context}</p>"
    graphs, notices, seconds = report.requested_graphs(inputs, links)
    if inputs.run_file["analysis"].get("compare_preparation"):
        register_preparation(inputs.study_folder / _clean_dataset_of(links), links)
    findings = _principal_findings(inputs, links)
    unavailable = {}
    if DRIFT_READ_ID not in links.artifacts:
        if whole:
            reason = unmade_reason("Describe did not compare Split parts for drift.")
        else:
            reason = setting_reason(
                "Describe compares Split parts for drift only over the whole population.",
                "analysis.describe", 'Choose "whole_population"')
        unavailable["data_stability"] = reason
    return report.ReportPlan(
        graph_seconds=seconds,
        context=context, links=links, previews=previews, graphs=graphs,
        findings=tuple(findings), qualifications=qualifications,
        opening=(f"{context}{report.topic_notices(inputs, links)}"
                 f"{_drift_read_html(links)}{notices}"),
        inapplicable=unavailable,
        lineage=report.folder_lineage([inputs.study_folder / _clean_dataset_of(links)]),
        rows_dropped=_rows_dropped(links), data_names=_data_names(links),
        css=[*DISTRIBUTION_CSS, *FINDINGS_CSS])


def _part(section: tuple[str, str], body: str, *, graph: str = "",
          headline: report_claims.NumberClaim | None = None) -> Part:
    """A part under `section`'s key and heading, its `body`, its essential `graph` and its
    `headline`: with no `headline`, its plain label leads it."""
    key, heading = section
    return Part(key=key, heading=heading, body=body, graph=graph, headline=headline)


def data_quality(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    source = ("<p>See Data quality in the Prepare Report for the source checks on "
              f"<code>{page.escaped_text(_clean_dataset_of(links))}</code>. "
              "The counts below cover only the rows Describe used.</p>")
    return report_shared_topics.data_quality(
        [_part(MISSINGNESS, f"{source}{_missingness_html(links)}",
               graph=_missing_shares_figure(links))])


def eda(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    parts = [_part(DISTRIBUTIONS, _distributions_html(inputs, links)),
             _pairs_part(inputs, links),
             _part(CLUSTERS, _clusters_html(links)),
             _part(ADJUSTED_GRAPH, _adjusted_graph_html(links))]
    if inputs.run_file["analysis"].get("compare_preparation"):
        key = preparation_id(_clean_dataset_of(links))
        key = key if key in links.artifacts else None
        parts.append(Part(key="preparation_comparison", heading="Before and after preparation",
                          body=impact_html(links, key), graph=impact_graph(links, key)))
    return report_shared_topics.eda(parts)


def data_stability(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    return report_shared_topics.data_stability(
        [_part(DRIFT, f"{_drift_read_html(links)}{drift_html(links)}",
               graph=_stability_figure(links))])


def process_performance(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    return report_shared_topics.process_performance(
        [_part(WEEKLY, _weekly_html(inputs, links))])


def population_structure(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    groups = report.section(*ROW_GROUPS, _row_groups_html(inputs, links),
                            graph=_row_groups_figure(links))
    return [groups, report.section(*UNUSUAL_ROWS, unusual_rows_html(links))]


def research_opportunities(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    return [report.section(*QUESTIONS, _questions_html(links), graph=nothing_to_draw_note(
        "Each block is a question to test on new rows, not a finding, so this page draws no "
        "graph."))]


# --- What the results hold --------------------------------------------------------------------


def _columns_of(inputs: StepInputs) -> list[str]:
    """Every column describe read, in the Clean dataset's order, as `missingness` lists them:
    each is given its Lineage on the page."""
    counts = artifact_of(inputs.earlier["missingness"], MISSING_IDS[0]).data
    return counts["column"].astype(str).tolist()


def _clean_dataset_of(links: report.ReportLinks) -> str:
    """The name of the Clean dataset describe read, as `distributions` wrote it."""
    return str(links.artifacts[PROFILE].data["clean_dataset"])


def _graph_link_html(chart: Chart) -> str:
    """A requested graph as it shows past the size limit: its id, title and Source line, and a
    link to its SVG in the Data packet."""
    svg_file = packet_path_of(chart.artifact, PACKET_FOLDER)[0]
    return (f'<p class="graph-link"><b>{page.escaped_text(chart.artifact.id)}</b> '
            f"{page.escaped_text(chart.artifact.title)}. Open the graph: "
            f"{page.link_html(page.packet_href(svg_file), svg_file.rsplit('/', 1)[-1])}"
            f'<span class="figure-source">{page.escaped_text(chart.source_line)}</span></p>')


def _artifacts_from(inputs: StepInputs, step: str, prefix: str) -> list[ArtifactData]:
    """The Artifacts the step `step` made whose ids start with `prefix`, in the order it made
    them."""
    return [artifact for artifact in inputs.earlier[step].artifacts
            if artifact.id.startswith(prefix)]


# --- Each column's distribution ---------------------------------------------------------------


def _distributions_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """The columns, each linking its Lineage; each measure's quantiles and the family that
    fits it best by AIC, with each fit's table; and each category's levels."""
    columns = links.predictors
    named = ", ".join(report.predictor_link(column) for column in columns)
    shown = [f"<p>describe read the selected rows of the Clean dataset "
             f"<code>{page.escaped_text(_clean_dataset_of(links))}</code>: "
             f"{count_of(len(columns), 'column')}, each linking how it was made, its "
             f"Lineage: {named}.</p>"]
    if QUANTILES_ID in links.artifacts:
        shown.append("<p>Each measure is shown whole, by its median and quantiles rather "
                     "than one mean, then by the families of distributions fitted to it: the "
                     "lower a fit's AIC among its kind, the better it fits. None of this is a "
                     f"test. {_guide_links(DISTRIBUTION_ENTRIES, links)}</p>")
        shown.append(_evidence([QUANTILES_ID], links))
        shown.append(_table_html(links.artifacts[QUANTILES_ID]))
    fits = _artifacts_from(inputs, "distributions", FITS_PREFIX)
    if fits:
        items = "".join(_best_fit_item(fit, links) for fit in fits)
        shown.append(f"<p>The family that fits each measure best, by AIC:</p><ul>{items}</ul>")
    if LEVELS_ID in links.artifacts:
        levels = links.artifacts[LEVELS_ID]
        levels_shown = _levels_shown(levels)
        sentence = ("Each category's levels, with their rows and share of the selected rows "
                    "that have a value.")
        if len(levels_shown) < len(levels.data):
            sentence += (f" Each category shows its {number_text(LEVELS_SHOWN)} most common "
                         "levels; the table's Data packet file, which its Citation chip opens, "
                         f"holds all {count_of(len(levels.data), 'level')}.")
        shown.append(f"<p>{sentence}</p>")
        shown.append(_evidence([LEVELS_ID], links))
        shown.append(_table_html(dataclasses.replace(levels, data=levels_shown)))
        shown += _paretos_html(levels, links)
    return "\n".join(shown)


def _paretos_html(levels: ArtifactData, links: report.ReportLinks) -> list[str]:
    """Each category's levels drawn as a Pareto from the levels table `levels`, the first
    `CHARTS_DRAWN` categories', with a sentence for the rest where there are more."""
    data = levels.data
    columns = data["column"].astype(str).unique().tolist()
    shown = ["<p>Each category's levels drawn as a Pareto: the most common level first, and "
             "the line the cumulative share of the rows, to show which few levels hold most of "
             "them.</p>"]
    if len(columns) > CHARTS_DRAWN:
        shown.append(f"<p>Of the {count_of(len(columns), 'category')}, the first "
                     f"{number_text(CHARTS_DRAWN)} are drawn as a Pareto; the levels table's "
                     "Data packet file holds every level of each.</p>")
    for column in columns[:CHARTS_DRAWN]:
        own = data[data["column"].astype(str) == column]
        rows = own["rows"].to_numpy(dtype=np.int64)
        # The Pareto counts its rows from each row's level, -1 for a selected row with none.
        codes = np.concatenate([np.repeat(np.arange(len(rows), dtype=np.int32), rows),
                                np.full(max(levels.n - int(rows.sum()), 0), -1, np.int32)])
        chart = pareto_chart(codes, own["level"].astype(str).tolist(), column,
                             artifact_id_of(PARETO_PREFIX, column),
                             drawn_for=report.drawn_from(links, LEVELS_ID))
        shown.append(_figure_drawn_from(chart, levels, links))
    return shown


def _levels_shown(levels: ArtifactData) -> pd.DataFrame:
    """The `LEVELS_SHOWN` most common levels of each category in the levels table `levels`,
    each category's in the table's order of categories, most rows first."""
    data = levels.data
    order = pd.Categorical(data["column"], categories=data["column"].unique()).codes
    ranked = data.assign(order=order).sort_values(["order", "rows"], ascending=[True, False],
                                                  kind="stable")
    return ranked.groupby("order", sort=False).head(LEVELS_SHOWN).drop(columns="order")


def _best_fit_item(fit: ArtifactData, links: report.ReportLinks) -> str:
    """One measure's best fit by AIC, as a list item, with its fits' table behind a line that
    opens it."""
    measure = fit.title.removeprefix("Distributions fitted to ")
    best = [page.escaped_text(str(name))
            for name in fit.data[fit.data["aic_rank"] == 1]["distribution"]]
    best_fit = "no family of distributions could be fitted to it"
    if int(fit.data["aic_rank"].notna().sum()) == 1:
        best_fit = (f"could be fitted only as the {best[0]} family, so AIC had no other "
                    "family to rank it against")
    elif len(best) > 1:
        best_fit = (f"fits best as the {joined_as_list(best)} families, AIC ranking the "
                    "continuous families and the count families apart")
    elif best:
        best_fit = f"fits best as the {best[0]} family"
    table = page.collapsed(f"{fit.title}: open to read", report.artifact_table_html(fit))
    return (f"<li><code>{page.escaped_text(measure)}</code> {best_fit}. "
            f"{report.citation_chips([fit.id], links)}{table}</li>")


# --- Missing values ---------------------------------------------------------------------------


def _missingness_html(links: report.ReportLinks) -> str:
    """Each column's missing values, and the sets of columns missing together."""
    shown = ["<p>How many values each column is missing on the rows Describe used, then which "
             "columns go missing together, the most common sets first. Nothing here is "
             "filled in.</p>",
             _evidence(list(MISSING_IDS), links)]
    shown += [_table_html(links.artifacts[artifact_id]) for artifact_id in MISSING_IDS]
    return "\n".join(shown)


def _missing_shares_figure(links: report.ReportLinks) -> str:
    """Each column's missing share of the rows Describe used, with its interval."""
    table = links.artifacts[MISSING_IDS[0]]
    shares = missing_shares_of(table, "Rows Describe used", table.n, links)
    return _figure_drawn_from(shares, table, links)


# --- The strongest pairs ----------------------------------------------------------------------


def _pairs_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """The strongest pairs, ranked by effect size, each an exploratory claim with its interval
    at the run's level."""
    training_claims = inputs.earlier["associations"].claims
    level = level_text(links.level)
    pairs = links.artifacts[ASSOCIATIONS_ID].data.drop_duplicates(["first", "second"])
    shown = [f"<p>Every pair of the number and category columns, "
             f"{count_of(len(pairs), 'pair')}, was measured on the selected "
             "rows, each by the measure its two types call for, and the pairs ranked by "
             "effect size: the size of that measure, whichever way it points. The "
             f"{count_of(len(training_claims), 'strongest pair')} are shown in rank order, "
             f"strongest first, each with its {level} interval. Each is exploratory: found by "
             "looking at every pair, it says two columns are associated, not that one sets "
             "the other.</p>",
             _evidence([ASSOCIATIONS_ID], links),
             report.claims_html(training_claims, links)]
    return "\n".join(shown)


def _pairs_part(inputs: StepInputs, links: report.ReportLinks) -> Part:
    """The strongest pairs' part: its Headline the strongest pair whose interval was measured,
    and its graph the association grid of the pairs the overview leads with."""
    leading = _leading_pairs(inputs, links)
    findings = _pair_findings(inputs, links, leading)
    headline = findings[0] if findings else None
    return _part(PAIRS, _pairs_html(inputs, links), headline=headline,
                 graph=_pairs_figure(links, leading, headline))


def _principal_findings(inputs: StepInputs, links: report.ReportLinks) -> list[report.Finding]:
    """The overview's Principal findings, the leading pairs' (`_leading_pairs`), however few:
    the overview says so under 1 or 2 (D44). This is describe's side of the seam where what
    leads a Report is chosen (D45)."""
    return _pair_findings(inputs, links, _leading_pairs(inputs, links))


def _leading_pairs(inputs: StepInputs, links: report.ReportLinks) -> pd.DataFrame:
    """The `MOST_PAIR_FINDINGS` strongest pairs, strongest first, whose interval was measured
    and holds the pair's estimate (an interval made on a sample of the rows can leave out the
    estimate made on all of them, and states no finding), and whose columns don't go together
    by construction (`_tied_by_construction`), as a column and the column made from it do:
    such a pair would lead with a strength the Study put there, so the next strongest pair
    takes its place. The pairs are read strongest first only until that many are found."""
    rows = _strongest_rows(links.artifacts[ASSOCIATIONS_ID].data)
    held = rows[(rows["low"] <= rows["estimate"]) & (rows["estimate"] <= rows["high"])]
    tied = _tied_by_construction(
        report.folder_lineage([inputs.study_folder / _clean_dataset_of(links)]))
    leading: list[int] = []
    pairs = zip(held["first"].to_numpy(), held["second"].to_numpy(), strict=True)
    for position, (first, second) in enumerate(pairs):
        if len(leading) == MOST_PAIR_FINDINGS:
            break
        if not tied(str(first), str(second)):
            leading.append(position)
    return held.iloc[leading]


def _tied_by_construction(lineage: list[LineageEntry]) -> Callable[[str, str], bool]:
    """Whether two columns go together by construction, by the `lineage` of the Clean dataset
    they are in: one made from the other, or both made from one Raw column (a column only cast
    or cleaned is made from itself), or both counts of the days since a date's first
    (`suite_transforms.days_since_first_date`, whose Proposals' ids start with its name), as
    the dates of one order go together."""
    made: dict[str, set[str]] = {}
    day_counts = set()
    day_count_ids = f"{days_since_first_date.__name__}:"
    for entry in lineage:
        if entry.left_as_it_was:
            continue
        if entry.column not in entry.raw_columns:
            made.setdefault(entry.column, set()).update(entry.raw_columns)
        if entry.decision_id is not None and entry.decision_id.startswith(day_count_ids):
            day_counts.add(entry.column)

    def tied(first: str, second: str) -> bool:
        if {first, second} <= day_counts:
            return True
        return bool(made.get(first, {first}) & made.get(second, {second}))
    return tied


def _pair_findings(inputs: StepInputs, links: report.ReportLinks, leading: pd.DataFrame
                   ) -> list[report.Finding]:
    """The `leading` pairs (`_leading_pairs`) as Principal findings, each its measure with its
    interval at the run's level."""
    how_sure = report_claims.not_checked(_not_checked_reason(inputs))
    return [report.Finding(
                topic="eda", evidence=ASSOCIATIONS_ID,
                what=f"{row['measure']} of {row['first']} and {row['second']}",
                number=float(row["estimate"]), interval=(float(row["low"]), float(row["high"])),
                unit=PAIR_UNIT, level=links.level,
                pointer=report_claims.Pointer(table=ASSOCIATIONS_ID),
                how_sure=how_sure, warnings=PAIR_WARNINGS)
            for row in leading.to_dict("records")]


def _not_checked_reason(inputs: StepInputs) -> str:
    """Why a Describe run's pair was not checked on the rows set aside."""
    if whole_population(inputs.run_file):
        return ("this Describe run read every part of the Split, Validation and Confirmation "
                "among them, so no part was left to check it on")
    return ("a Describe run reads only the Training part, not the Validation and Confirmation "
            "parts it would be checked on")


def _pairs_figure(links: report.ReportLinks, leading: pd.DataFrame,
                  headline: report_claims.NumberClaim | None) -> str:
    """The association grid of the `leading` pairs' columns, every pair among them, each cell
    its measure, its caption stating the `headline` pair's number and interval where there is
    one; the data behind it holds each leading pair's interval. Nothing where no pair's
    interval was measured."""
    if leading.empty:
        return ""
    columns = set(leading["first"]) | set(leading["second"])
    matrix = links.artifacts[ASSOCIATIONS_ID]
    data = matrix.data
    among = data[data["first"].isin(columns) & data["second"].isin(columns)]
    chart = association_heatmap_chart(among.reset_index(drop=True), PAIRS_GRAPH_ID,
                                      drawn_for=report.drawn_from(links, ASSOCIATIONS_ID))
    caption = report_claims.caption_stating(chart.artifact.caption, headline)
    chart = dataclasses.replace(chart, artifact=dataclasses.replace(chart.artifact,
                                                                    caption=caption))
    return _figure_drawn_from(chart, matrix, links)


# --- Columns that overlap ---------------------------------------------------------------------


def _clusters_html(links: report.ReportLinks) -> str:
    """Each cluster of columns that overlap, by its columns, then each column's VIF and the
    condition indices."""
    shown = ["<p>How much the number and category columns overlap: each column's variance "
             "inflation factor (VIF), how many times its overlap with the others multiplies "
             "the variance of its estimated effect, and the condition indices, the "
             "combinations that nearly cancel out. A model given all of a cluster's columns "
             f"finds their effects hard to tell apart. "
             f"{_guide_links(COLLINEARITY_ENTRIES, links)}</p>",
             _evidence([CLUSTERS_ID, VIF_ID, CONDITION_ID], links)]
    clusters = _clusters_of(links)
    if not clusters:
        shown.append("<p>No columns overlap enough to make a cluster.</p>")
    else:
        items = [f"<li>Cluster {number_text(number)}: {_columns_text(columns)}.</li>"
                 for number, columns in enumerate(clusters, start=1)]
        rule = page.escaped_text(links.artifacts[CLUSTERS_ID].caption)
        shown.append(f"<p>The clusters of columns that overlap. {rule}</p>"
                     f"<ul>{''.join(items)}</ul>")
    shown += [_table_html(links.artifacts[artifact_id])
              for artifact_id in (VIF_ID, CONDITION_ID)]
    return "\n".join(shown)


def _clusters_of(links: report.ReportLinks) -> list[list[str]]:
    """Each cluster of columns that overlap, by its columns, in the order the step numbered
    them."""
    clusters = links.artifacts[CLUSTERS_ID].data
    return [group["column"].astype(str).tolist()
            for _, group in clusters.groupby("cluster", sort=True)]


def _columns_text(columns: list[str]) -> str:
    """`columns` named in a sentence, each set as code."""
    return joined_as_list([f"<code>{page.escaped_text(column)}</code>" for column in columns])


# --- Groups of rows alike ---------------------------------------------------------------------


def _row_groups_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """Each group of rows alike, with its rows, then its medians against the other rows';
    then the top terms of each free-text column by each Grouping column's levels."""
    return "\n".join([_groups_alike_html(links), *_top_terms_html(inputs, links)])


def _groups_alike_html(links: report.ReportLinks) -> str:
    """Each group of rows alike, with its rows, then its medians against the other rows'."""
    shown = [f"<p>Groups of selected rows alike in their measures, each told by its median of "
             "each measure against the other rows'. A group describes the rows; it is never "
             f"tested. {_guide_links(ROW_GROUP_ENTRIES, links)}</p>"]
    if ROW_GROUPS_ID not in links.artifacts:
        shown.append("<p>No groups of rows alike in their measures were found.</p>")
        return "\n".join(shown)
    groups = links.artifacts[ROW_GROUPS_ID]
    sizes = groups.data.drop_duplicates("group")
    items = "".join(f"<li>Group {number_text(int(row['group']))}: "
                    f"{count_of(int(row['rows']), 'row')}.</li>"
                    for row in sizes.to_dict("records"))
    shown += [f"<ul>{items}</ul>",
              "<p>What sets each group apart is in the table below: each group's median of "
              "each measure beside the other rows'.</p>",
              _evidence([ROW_GROUPS_ID], links), _table_html(groups)]
    return "\n".join(shown)


def _row_groups_figure(links: report.ReportLinks) -> str:
    """Each group of rows alike drawn by its rows, most first; nothing where none was found.
    Its loops are over the groups, `segments.CLUSTERS` at most, as `_groups_alike_html`'s
    are. The selected rows missing a measure are in no group, so the graph counts them as
    left out."""
    groups = links.artifacts.get(ROW_GROUPS_ID)
    if groups is None:
        return ""
    sizes = groups.data.drop_duplicates("group")
    rows = [int(count) for count in sizes["rows"]]
    names = [f"Group {number_text(int(group))}" for group in sizes["group"]]
    in_no_group = max(links.artifacts[MISSING_IDS[0]].n - groups.n, 0)
    chart = level_counts_chart_of_counts(
        rows, names, in_no_group, "group", ROW_GROUPS_GRAPH_ID,
        drawn_for=report.drawn_from(links, ROW_GROUPS_ID), title="Rows in each group",
        counted="the rows in one group of rows alike",
        added_caption=("They are the rows missing a measure, which are in no group."
                       if in_no_group else ""))
    return _figure_drawn_from(chart, groups, links)


def _top_terms_html(inputs: StepInputs, links: report.ReportLinks) -> list[str]:
    """The top terms of each free-text column by each Grouping column's levels, each table
    with its caption; nothing where the run found none to read."""
    tables = _artifacts_from(inputs, ROW_GROUPS_STEP, TOP_TERMS_ID)
    if not tables:
        return []
    shown = ["<p>The words of each free-text column that set the rows of one level of a "
             "Grouping column apart from the rest, on the selected rows. Each describes the "
             "rows. None is a significance test. "
             f"{_available_guide_links(TOP_TERMS_ENTRIES, links)}</p>"]
    for table in tables:
        # A table with no word shows its caption, which says so, in place of an empty table.
        shown += [_evidence([table.id], links), _table_html(table) if len(table.data)
                  else f"<p>{page.escaped_text(table.caption)}</p>"]
    return shown


# --- Adjusted associations, unusual rows and drift --------------------------------------------


def _adjusted_graph_html(links: report.ReportLinks) -> str:
    """Draw the fitted adjusted associations or show the reason the fit was unavailable."""
    status = links.artifacts.get(GGM_FIT_ID)
    edges = links.artifacts.get(GGM_ID)
    if status is None or edges is None:
        return "<p>No adjusted graph was recorded for this run.</p>"
    guide = _available_guide_links(("gaussian-graphical-model",), links)
    reason = status.data.get("reason")
    if reason:
        return (f"<p>{page.escaped_text(reason)} {guide}</p>"
                f"{_evidence([GGM_FIT_ID], links)}")
    if status.data.get("penalty") is None:
        return "<p>No adjusted graph was recorded for this run.</p>"
    columns = status.data["columns"]
    selected_rows = status.data["selected rows"]
    chart = undirected_graph_chart(
        columns, [
            UndirectedEdge(first=row["first column"], second=row["second column"],
                           partial_correlation=row["partial correlation"])
            for row in edges.data.to_dict("records")
        ],
        "graph:gaussian-graphical-model", drawn_for=report.drawn_from(links, GGM_ID),
        rows_drawn=edges.n, rows_left_out=selected_rows - edges.n,
    )
    caption = _adjusted_graph_caption(status, edges)
    intro = f"<p>Exploratory. {guide}</p>"
    evidence = _evidence([GGM_ID], links)
    if (len(columns) > ADJUSTED_GRAPH_COLUMNS_SHOWN
            or len(chart.artifact.data) > ADJUSTED_GRAPH_EDGES_SHOWN):
        chart = dataclasses.replace(chart, artifact=dataclasses.replace(
            chart.artifact, caption=caption))
        report.add_packet_figure(chart, links)
        return (f"{intro}<p>{page.escaped_text(caption)} The full graph is in the "
                f"Data packet.</p>{_graph_link_html(chart)}{evidence}")
    return f"{intro}{report.add_figure(chart, links, caption=caption)}{evidence}"


def _adjusted_graph_caption(status: ArtifactData, edges: ArtifactData) -> str:
    """Explain the graph and distinguish rows outside the draw from unusable sampled rows."""
    threshold = number_text(VISIBLE_PARTIAL_CORRELATION)
    text = ("Each arc shows the partial correlation between two number columns after adjusting "
            "for the other fitted number columns. Thicker arcs show stronger relationships, "
            f"with a magnitude of at least {threshold}. {edges.caption}")
    sampled_rows = status.data.get("sample rows")
    if sampled_rows is None:
        return text
    outside = count_of(status.data["selected rows"] - sampled_rows, "selected row")
    unusable = count_of(sampled_rows - edges.n, "sampled row")
    return (f"{text} The draw left out {outside}. The fit left out "
            f"{unusable} with missing or unusable numbers.")


def _drift_read_html(links: report.ReportLinks) -> str:
    """State in the Summary which parts supplied Predictor values to the drift checks."""
    read = links.artifacts.get(DRIFT_READ_ID)
    if read is None or not read.data.get("parts"):
        return ""
    parts = joined_as_list([part.capitalize() for part in read.data["parts"]], "and")
    shown = (f"<p>The drift checks read measured column values from {page.escaped_text(parts)}."
             " These columns serve as Predictors for comparing the Split parts.")
    return f"{shown}</p>{_evidence([DRIFT_READ_ID], links)}"


def _stability_figure(links: report.ReportLinks) -> str:
    """Each Predictor's PSI between the Training part and each later part; a line saying why
    there is nothing to draw where no Predictor was compared."""
    table = links.artifacts.get(PSI_PARTS_ID)
    if table is None or table.data.empty:
        return nothing_to_draw_note("No Predictor was compared between the Split parts, so "
                                    "there is no PSI to draw.")
    chart = stability_index_chart(table.data, table.n, STABILITY_GRAPH_ID,
                                  drawn_for=report.drawn_from(links, table.id))
    return _figure_drawn_from(chart, table, links)


# --- Each measure week by week ----------------------------------------------------------------


def _weekly_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """Each weekly control chart, the first `CHARTS_DRAWN` drawn from their tables, with a
    sentence for each week beyond its limits; a sentence saying why there is none where there
    is none."""
    tables = _artifacts_from(inputs, WEEKLY_STEP, CHART_PREFIX)
    requests = {str(artifact.data["column"]): artifact.data
                for artifact in _artifacts_from(inputs, WEEKLY_STEP, f"{CAPABILITY_READ_ID}-")}
    charted = [table.title.removesuffix(" week by week") for table in tables]
    shown = []
    if requests:
        shown.append("<p>Capability alone cannot establish process stability. "
                     "You can report the fraction outside specification for the rows observed. "
                     "Before using capability to predict future performance, check that the "
                     "process is stable on a control chart for that measure.</p>")
    if not tables:
        why = ("no column the Run file's period_columns names is a date of the Clean "
               "dataset, so nothing is charted week by week")
        if inputs.earlier[WEEKLY_STEP].sizes.get(WEEKS_SIZE, 0):
            why = ("no measure or yes/no column holds values in 2 or more weeks of its date, "
                   "so none is charted week by week")
        shown.append(f"<p>There is no weekly chart: {why}.</p>")
    if len(tables) > CHARTS_DRAWN:
        shown.append(f"<p>Of the {count_of(len(tables), 'weekly chart')}, the first "
                     f"{number_text(CHARTS_DRAWN)} are drawn. Each of the others is told by "
                     "its weeks beyond the limits, and its Citation chip opens its table's "
                     "Data packet file, which holds every week.</p>")
    for drawn_so_far, (table, name) in enumerate(zip(tables, charted, strict=True)):
        chart = _control_chart_of(_with_weeks_beyond_the_limits(table))
        shown.append(f"<p>{page.escaped_text(table.caption)} "
                     f"{_guide_links(CONTROL_CHART_ENTRIES, links)}</p>")
        if drawn_so_far < CHARTS_DRAWN:
            graph_id = artifact_id_of(GRAPH_PREFIX, table.id.removeprefix(CHART_PREFIX))
            drawn = control_chart(chart, name, graph_id,
                                  drawn_for=report.drawn_from(links, table.id))
            shown.append(_figure_drawn_from(drawn, table, links))
        shown.append(_evidence([table.id], links))
        shown.append(_unusual_weeks_html(chart, name))
        if name in requests:
            shown.append(_capability_html(requests[name], inputs, links))
    shown += [_capability_html(request, inputs, links)
              for column, request in requests.items() if column not in charted]
    return "\n".join(shown)


def _capability_html(request: dict[str, object], inputs: StepInputs,
                     links: report.ReportLinks) -> str:
    """A measure's capability against its spec limits, as the capability request `request`
    (a `CAPABILITY_READ_ID` Artifact's data) asked for it: its wording, the share outside
    spec first, its graph, drawn from the values the step read, and its table."""
    column = str(request["column"])
    table = artifact_of(inputs.earlier[WEEKLY_STEP], artifact_id_of(CAPABILITY_ID, column))
    values, reading = _capability_reading_of(
        inputs.study_folder / _clean_dataset_of(links), request, links.level)
    chart = capability_chart(values, reading, column,
                             artifact_id_of(CAPABILITY_GRAPH_PREFIX, column),
                             drawn_for=report.drawn_from(links, table.id))
    guide = _available_guide_links(CAPABILITY_ENTRIES, links)
    return "\n".join([f"<p>{guide}</p>" if guide else "",
                       _figure_drawn_from(chart, table, links), _evidence([table.id], links),
                       _table_html(table)])


def _with_weeks_beyond_the_limits(table: ArtifactData) -> ArtifactData:
    """A weekly chart's table, each week whose point (the first panel's) lies beyond the
    limits the table holds for it flagged, as the chart draws it: describe's step tabulates
    the points and limits, not the flags."""
    data = table.data.copy()
    statistic = next(column for column in data.columns if f"{column} centre" in data.columns)
    points = data[statistic].to_numpy(dtype=float)
    data[BEYOND_THE_LIMITS] = ((points > data[f"{statistic} upper limit"].to_numpy(dtype=float))
                               | (points < data[f"{statistic} lower limit"]
                                  .to_numpy(dtype=float)))
    return dataclasses.replace(table, data=data)


# --- Questions worth asking -------------------------------------------------------------------


def _questions_html(links: report.ReportLinks) -> str:
    """Each strong pair as a declared hypothesis about a suggested Target, then each cluster of
    columns that overlap as a suggested Target, each as the JSON a person copies into a new
    explore run's Run file; nothing runs from them."""
    pairs = _pair_questions(links)
    questions = [*pairs, *_cluster_questions(links)]
    shown = ["<p>What this run found, written as questions an explore run can ask. Each "
             "block is JSON: to ask one, start a new explore run and, in its Run file's "
             "<code>objective</code>, copy the items of the block's <code>targets</code> and "
             "<code>hypotheses</code> lists into the lists of the same name, which start "
             "empty; to ask more than one block, copy all their items into those same two "
             "lists. Write your own question in <code>objective</code>'s "
             "<code>question</code>. Nothing runs from a block on its own.</p>",
             "<p>Each of the strongest pairs whose interval leaves out 0 becomes a "
             "declared hypothesis. "
             "Its Target is the pair's number column, or its first column when both or "
             "neither are numbers. A cluster of columns that overlap becomes a suggested "
             "Target, its first column the Target and the others its Predictors.</p>",
             "<p>These questions come from this run's selected rows. They are best asked of "
             "rows this run didn't read, "
             "such as a later Clean dataset.</p>"]
    if not questions:
        shown.append("<p>No pair held on one side of 0, and no columns "
                     "overlap in a cluster, so there is no question to suggest.</p>")
    for number, (heading, question) in enumerate(questions, start=1):
        source = ASSOCIATIONS_ID if number <= len(pairs) else CLUSTERS_ID
        written = json.dumps(question, ensure_ascii=False, indent=1)
        shown.append(f"<h3>Question {number_text(number)}: {page.escaped_text(heading)}</h3>"
                     f'{_evidence([source], links)}'
                     f'<pre class="question">{page.escaped_text(written)}</pre>')
    return "\n".join(shown)


def _pair_questions(links: report.ReportLinks) -> list[tuple[str, dict[str, object]]]:
    """Each strong pair, in rank order, as a heading and the `objective` keys of a declared
    hypothesis about a suggested Target: a pair among the strongest whose interval lies wholly
    on one side of 0."""
    strongest = _strongest_rows(links.artifacts[ASSOCIATIONS_ID].data)
    measures = _measures_of(links)
    questions = []
    for row in strongest.to_dict("records"):
        if not (row["low"] > 0 or row["high"] < 0):
            continue
        target, predictor = str(row["first"]), str(row["second"])
        if target not in measures and predictor in measures:
            target, predictor = predictor, target
        measured = (f"{row['measure']} {number_text(row['estimate'])} on its selected rows")
        questions.append((f"is {predictor} associated with {target} on new rows?", {
            "targets": [{"target": target, "predictors": [predictor],
                         "notes": f"Suggested by the describe run {links.run}: {measured}."}],
            "hypotheses": [{"target": target, "predictors": [predictor],
                            "claim": f"{target} and {predictor} are associated.",
                            "direction": "two-sided", "notes": ""}]}))
    return questions


def _measures_of(links: report.ReportLinks) -> set[str]:
    """The number columns describe read, as its quantiles table lists them."""
    if QUANTILES_ID not in links.artifacts:
        return set()
    return set(links.artifacts[QUANTILES_ID].data["column"].astype(str))


def _cluster_questions(links: report.ReportLinks) -> list[tuple[str, dict[str, object]]]:
    """Each cluster of columns that overlap as a heading and the `objective` keys of a
    suggested Target: its first column, with the others its Predictors. A cluster of one
    column, which overlaps with no other column flagged, has no Predictors to ask of."""
    questions = []
    for target, *predictors in _clusters_of(links):
        if not predictors:
            continue
        verb = "does" if len(predictors) == 1 else "do"
        questions.append((f"how far {verb} {joined_as_list(predictors)} go with {target}?", {
            "targets": [{"target": target, "predictors": predictors,
                         "notes": (f"Suggested by the describe run {links.run}: these columns "
                                   "overlap, a collinear cluster.")}]}))
    return questions


# --- What the shell shows -------------------------------------------------------------------


def _rows_dropped(links: report.ReportLinks) -> list[tuple[str, int, int, str]]:
    """The selected rows the overlap and the groups of rows leave out, and why."""
    training = links.artifacts[MISSING_IDS[0]].n
    dropped = [("collinearity", training, links.artifacts[VIF_ID].n,
              "a row missing any of the columns measured isn't read when their overlap is "
              "measured; nothing is filled in")]
    if ROW_GROUPS_ID in links.artifacts:
        dropped.append(("row_groups", training, links.artifacts[ROW_GROUPS_ID].n,
                      "a row missing any measure is in no group of rows; nothing is filled "
                      "in"))
    return dropped


def _data_names(links: report.ReportLinks) -> list[str]:
    """The names from the person's data the page shows beyond its columns, for the honesty
    checks: the Clean dataset's and each category's levels the page shows."""
    names = [_clean_dataset_of(links)]
    if LEVELS_ID in links.artifacts:
        levels = _levels_shown(links.artifacts[LEVELS_ID])["level"]
        names += levels.dropna().astype(str).tolist()
    return [name for name in names if name]
