"""Describe's exploratory findings, grouped by the questions each Topic answers."""

from __future__ import annotations

from pathlib import Path

from . import page, report, report_shared_topics
from .artifacts import artifact_of
from .charts_distributions import CSS as DISTRIBUTION_CSS
from .charts_findings import CSS as FINDINGS_CSS
from .clean_dataset import (
    LEFT_OUT_COLUMN, PART_COLUMN, open_clean_dataset, population_parts, rows_in_parts,
)
from .records import StepInputs
from .report_describe_distributions import (
    data_names, distributions_html, missing_shares_figure, missingness_html,
)
from .report_describe_process import (
    drift_read_html, row_groups_figure, row_groups_html, stability_figure, weekly_html,
)
from .report_describe_relationships import (
    adjusted_graph_html, clusters_html, leading_pairs, pair_findings, pairs_part,
    questions_html,
)
from .replay_recipe import script_parts
from .replay_workflows import DESCRIBE
from .report_describe_shared import MISSING_IDS, clean_dataset_of, part_of
from .report_explore_drift import drift_html, unusual_rows_html
from .report_figures import requested_graphs
from .report_overview import Finding
from .report_pages import Section, nothing_to_draw_note
from .report_prepare import preparation_id, register_preparation
from .report_results import exposure_scopes, folder_lineage
from .report_shared_topics import Part, impact_graph, impact_html
from .report_topics import setting_reason, unmade_reason
from .run_file import whole_population
from .run_summary import DRIFT_READ_ID
from .steps_describe import ROW_GROUPS_ID, VIF_ID
from .text import number_text

# Stable section keys keep notes attached to their findings.
DISTRIBUTIONS = ("distributions", "Each column's distribution")
MISSINGNESS = ("warnings", "Missing values")
CLUSTERS = ("overlap", "Columns that overlap (collinear clusters)")
ADJUSTED_GRAPH = ("gaussian-graphical-model", "Gaussian graphical model")
ROW_GROUPS = ("similar_rows", "Groups of rows alike")
UNUSUAL_ROWS = ("unusual_rows", "Unusual rows")
DRIFT = ("drift", "Drift")
WEEKLY = ("control_charts", "Weekly control charts and process capability")
QUESTIONS = ("candidate_targets", "Questions worth asking")


def describe_report(inputs: StepInputs) -> report.ReportPlan:
    """Record possible exposure across all columns when Describe used held-out rows."""
    links = report.links_of(inputs, _columns_of(inputs))
    whole = whole_population(inputs.run_file)
    rows_read = _rows_read_text(inputs.study_folder / clean_dataset_of(links), whole)
    context = f"<p>{rows_read} Findings are exploratory."
    previews = ()
    qualifications = ()
    if whole:
        previews = exposure_scopes(inputs, {clean_dataset_of(links): [None]})
        warning = ("This whole population analysis includes held-out rows. "
                   "Use fresh data to check questions it suggested.")
        qualifications = (warning,)
        context += f" {warning}"
    context = f"{context}</p>"
    graphs, notices, seconds = requested_graphs(inputs, links)
    if inputs.run_file["analysis"].get("compare_preparation"):
        register_preparation(inputs.study_folder / clean_dataset_of(links), links)
    findings = _principal_findings(inputs, links)
    unavailable = {}
    if DRIFT_READ_ID not in links.artifacts:
        if whole:
            reason = unmade_reason("Describe did not compare Split parts for drift.")
        else:
            reason = setting_reason(
                "This run read the Training part alone, so it has no other part of the Split "
                "to compare for drift.",
                "analysis.describe", 'Choose "whole_population"')
        unavailable["data_stability"] = reason
    return report.ReportPlan(
        graph_seconds=seconds,
        context=context, links=links, previews=previews, graphs=graphs,
        findings=tuple(findings), qualifications=qualifications,
        opening=(f"{context}{report.topic_notices(inputs, links)}"
                 f"{drift_read_html(links)}{notices}"),
        inapplicable=unavailable,
        lineage=folder_lineage([inputs.study_folder / clean_dataset_of(links)]),
        rows_dropped=_rows_dropped(links), data_names=data_names(links),
        css=[*DISTRIBUTION_CSS, *FINDINGS_CSS])


def _rows_read_text(folder: Path, whole: bool) -> str:
    """How many rows of the Clean dataset in `folder` describe read, of its Training rows or,
    where `whole`, of them all, and that the Split left out the others. It opens every page,
    so why the Split did is said where the rows are counted (`data_quality`)."""
    split = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
    parts = population_parts(whole)
    of_parts = int(split[PART_COLUMN].isin(parts).sum())
    read = int(rows_in_parts(split, parts).sum())
    kind = "rows" if whole else "Training rows"
    if read == of_parts:
        return (f"Describe read all {number_text(read)} {kind}, which this Report calls the "
                "selected rows.")
    return (f"Describe read {number_text(read)} of the {number_text(of_parts)} {kind}, which "
            "this Report calls the selected rows: the Split left the rest out, for the reason "
            "Data quality gives.")


def _columns_of(inputs: StepInputs) -> list[str]:
    """Every column describe read, in the Clean dataset's order, as `missingness` lists them:
    each is given its Lineage on the page."""
    counts = artifact_of(inputs.earlier["missingness"], MISSING_IDS[0]).data
    return counts["column"].astype(str).tolist()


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


def _principal_findings(inputs: StepInputs, links: report.ReportLinks) -> list[Finding]:
    """Describe chooses the leading pairs as the overview's Principal findings, however few.
    The overview says when it has only 1 or 2."""
    return pair_findings(inputs, links, leading_pairs(inputs, links))


def data_quality(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    source = ("<p>See Data quality in the Prepare Report for the source checks on "
              f"<code>{page.escaped_text(clean_dataset_of(links))}</code>. "
              "The counts below cover only the rows Describe used. A row the Split left out "
              "falls within days of a week held out for another part, or belongs to a Unit "
              "(one thing followed over time, such as a customer) held out in another "
              "part.</p>")
    return report_shared_topics.data_quality(
        [part_of(MISSINGNESS, f"{source}{missingness_html(links)}",
                 graph=missing_shares_figure(links))])


def eda(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    parts = [part_of(DISTRIBUTIONS, distributions_html(inputs, links)),
             pairs_part(inputs, links),
             part_of(CLUSTERS, clusters_html(links)),
             part_of(ADJUSTED_GRAPH, adjusted_graph_html(links))]
    if inputs.run_file["analysis"].get("compare_preparation"):
        key = preparation_id(clean_dataset_of(links))
        key = key if key in links.artifacts else None
        parts.append(Part(key="preparation_comparison", heading="Before and after preparation",
                          body=impact_html(links, key), graph=impact_graph(links, key)))
    parts += script_parts(links, DESCRIBE)
    return report_shared_topics.eda(parts)


def data_stability(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    return report_shared_topics.data_stability(
        [part_of(DRIFT, f"{drift_read_html(links)}{drift_html(links)}",
                 graph=stability_figure(links))])


def process_performance(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    return report_shared_topics.process_performance(
        [part_of(WEEKLY, weekly_html(inputs, links))])


def population_structure(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    groups = report.section(*ROW_GROUPS, row_groups_html(inputs, links),
                            graph=row_groups_figure(links))
    return [groups, report.section(*UNUSUAL_ROWS, unusual_rows_html(links))]


def research_opportunities(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    return [report.section(*QUESTIONS, questions_html(links), graph=nothing_to_draw_note(
        "Each block is a question to test on new rows, not a finding, so this page draws no "
        "graph."))]
