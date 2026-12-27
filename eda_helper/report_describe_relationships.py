"""Describe's relationships between columns and the questions they suggest."""

from __future__ import annotations

import dataclasses
import json

import pandas as pd

from . import page, report, report_claims
from .artifacts import packet_path_of
from .associations import STRENGTH_RULE, strength_sentence_of
from .charts_distributions import Chart, association_heatmap_chart
from .charts_findings import undirected_graph_chart
from .graphical_models import VISIBLE_PARTIAL_CORRELATION
from .intervals import level_text
from .paths import PACKET_FOLDER
from .records import ArtifactData, StepInputs, UndirectedEdge
from .report_describe_distributions import QUANTILES_ID
from .report_describe_shared import clean_dataset_of, part_of
from .report_figures import (
    add_figure, drawn_from, figure_drawn_from, register_drawing, table_or_collapsed_html,
)
from .report_overview import Finding
from .report_results import folder_lineage
from .report_shared_topics import Part
from .report_statements import claims_html
from .run_file import whole_population
from .steps_describe import (
    ASSOCIATIONS_ID, GGM_FIT_ID, GGM_ID, VIF_ID, _headline_pairs, _strongest_rows,
)
from .steps_describe_run_log import HeadlinePairs
from .text import number_text
from .wording import count_of, joined_as_list

PAIRS = ("relationships", "The strongest pairs of columns")
COLLINEARITY_ENTRIES = ("vif", "gvif", "condition-indices")
CONDITION_ID = "table:condition-indices"
CLUSTERS_ID = "table:collinear-clusters"
ADJUSTED_GRAPH_COLUMNS_SHOWN = 40
ADJUSTED_GRAPH_EDGES_SHOWN = 200
# A pair's measure (a correlation, Cramer's V) has no unit.
PAIR_UNIT = ""
# What each pair's finding is shown with.
PAIR_WARNINGS = ("Exploratory, found by measuring every pair: a lead to check on new rows, "
                 "not a settled effect.",
                 "Two columns that go together don't show that either one sets the other.")
PAIRS_GRAPH_ID = "graph:strongest-pairs"


# --- The strongest pairs ----------------------------------------------------------------------


def _pairs_html(inputs: StepInputs, links: report.ReportLinks, leading: pd.DataFrame) -> str:
    """The strongest pairs, ranked by effect size, each an exploratory claim with its interval
    at the run's level, and which of them the Headline and graph (the `leading` pairs) leave
    out."""
    training_claims = inputs.earlier["associations"].claims
    level = level_text(links.level)
    pairs = links.artifacts[ASSOCIATIONS_ID].data.drop_duplicates(["first", "second"])
    shown = [f"<p>Every pair of the number and category columns, "
             f"{count_of(len(pairs), 'pair')}, was measured on the selected "
             "rows, each by the measure its two types call for, and the pairs ranked by "
             "effect size: the size of that measure, whichever way it points. The "
             f"{count_of(len(training_claims), 'strongest pair')} are listed below in rank "
             f"order, strongest first, each with its {level} interval. {STRENGTH_RULE} Each is "
             "exploratory: "
             "found by looking at every pair, it says two columns are associated, not that "
             "one sets the other.</p>",
             _left_out_html(inputs, links, leading),
             report.evidence_html([ASSOCIATIONS_ID], links),
             claims_html(training_claims, links)]
    return "\n".join(shown)


def _left_out_html(inputs: StepInputs, links: report.ReportLinks, leading: pd.DataFrame
                   ) -> str:
    """Which pairs stronger than the weakest of the `leading` ones go together by
    construction, so the Headline and graph leave them out; empty where none does."""
    if leading.empty:
        return ""
    left_out = [_columns_text([pair.first, pair.second])
                for pair in _pairs_to_lead(inputs, links).left_out if pair.is_made_together]
    if not left_out:
        return ""
    return ("<p>The Headline and the graph leave out each pair whose columns go together by "
            "how they were made, such as two dates of one row or two columns made from one, "
            "since its strength says little new. Among the pairs ranked high enough to lead, "
            f"that is {'; '.join(left_out)}. A weaker pair in the list below can be of this "
            "kind too.</p>")


def pairs_part(inputs: StepInputs, links: report.ReportLinks) -> Part:
    """The strongest pairs' part: its Headline the strongest pair whose interval was measured,
    and its graph the association grid of the pairs the overview leads with."""
    leading = leading_pairs(inputs, links)
    findings = pair_findings(inputs, links, leading)
    headline = findings[0] if findings else None
    return part_of(PAIRS, _pairs_html(inputs, links, leading), headline=headline,
                   graph=_pairs_figure(links, leading, headline))


def leading_pairs(inputs: StepInputs, links: report.ReportLinks) -> pd.DataFrame:
    """The pairs the Report leads with, strongest first, by the step's own rule
    (`steps_describe._headline_pairs`)."""
    return _pairs_to_lead(inputs, links).leading


def _pairs_to_lead(inputs: StepInputs, links: report.ReportLinks) -> HeadlinePairs:
    """The pairs the Report leads with and the stronger ones it leaves out."""
    lineage = folder_lineage([inputs.study_folder / clean_dataset_of(links)])
    return _headline_pairs(links.artifacts[ASSOCIATIONS_ID].data, lineage)


def pair_findings(inputs: StepInputs, links: report.ReportLinks, leading: pd.DataFrame
                  ) -> list[Finding]:
    """The `leading` pairs (`leading_pairs`) as Principal findings, each its measure with its
    interval at the run's level."""
    how_sure = report_claims.not_checked(_not_checked_reason(inputs))
    return [Finding(
                topic="eda", evidence=ASSOCIATIONS_ID,
                what=f"{row['measure']} of {row['first']} and {row['second']}",
                number=float(row["estimate"]), interval=(float(row["low"]), float(row["high"])),
                unit=PAIR_UNIT, level=links.level,
                pointer=report_claims.Pointer(table=ASSOCIATIONS_ID),
                how_sure=how_sure,
                warnings=(strength_sentence_of(row["estimate"], row["low"], row["high"]),
                          *PAIR_WARNINGS))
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
                                      drawn_for=drawn_from(links, ASSOCIATIONS_ID))
    caption = report_claims.caption_stating(chart.artifact.caption, headline)
    chart = dataclasses.replace(chart, artifact=dataclasses.replace(chart.artifact,
                                                                    caption=caption))
    return figure_drawn_from(chart, matrix, links)


# --- Columns that overlap ---------------------------------------------------------------------


def clusters_html(links: report.ReportLinks) -> str:
    """Each cluster of columns that overlap, by its columns, then each column's VIF and the
    condition indices."""
    shown = ["<p>How much the number and category columns overlap: each column's variance "
             "inflation factor (VIF), how many times its overlap with the others multiplies "
             "the variance of its estimated effect, and the condition indices, the "
             "combinations that nearly cancel out. A model given all of a cluster's columns "
             f"finds their effects hard to tell apart. "
             f"{report.guide_links(COLLINEARITY_ENTRIES, links)}</p>",
             report.evidence_html([CLUSTERS_ID, VIF_ID, CONDITION_ID], links)]
    clusters = _clusters_of(links)
    if not clusters:
        shown.append("<p>No columns overlap enough to make a cluster.</p>")
    else:
        items = [f"<li>Cluster {number_text(number)}: {_columns_text(columns)}.</li>"
                 for number, columns in enumerate(clusters, start=1)]
        rule = page.escaped_text(links.artifacts[CLUSTERS_ID].caption)
        shown.append(f"<p>The clusters of columns that overlap. {rule}</p>"
                     f"<ul>{''.join(items)}</ul>")
    shown += [table_or_collapsed_html(links.artifacts[artifact_id])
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


# --- Adjusted associations -------------------------------------------------------------------


def _graph_link_html(chart: Chart) -> str:
    """A requested graph as it shows past the size limit: its id, title and Source line, and a
    link to its SVG in the Data packet."""
    svg_file = packet_path_of(chart.artifact, PACKET_FOLDER)[0]
    return (f'<p class="graph-link"><b>{page.escaped_text(chart.artifact.id)}</b> '
            f"{page.escaped_text(chart.artifact.title)}. Open the graph: "
            f"{page.packet_link(svg_file)}"
            f'<span class="figure-source">{page.escaped_text(chart.source_line)}</span></p>')


def adjusted_graph_html(links: report.ReportLinks) -> str:
    """Draw the fitted adjusted associations or show the reason the fit was unavailable."""
    status = links.artifacts.get(GGM_FIT_ID)
    edges = links.artifacts.get(GGM_ID)
    if status is None or edges is None:
        return "<p>No adjusted graph was recorded for this run.</p>"
    guide = report.available_guide_links(("gaussian-graphical-model",), links)
    reason = status.data.get("reason")
    if reason:
        return (f"<p>{page.escaped_text(reason)} {guide}</p>"
                f"{report.evidence_html([GGM_FIT_ID], links)}")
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
        "graph:gaussian-graphical-model", drawn_for=drawn_from(links, GGM_ID),
        rows_drawn=edges.n, rows_left_out=selected_rows - edges.n,
    )
    caption = _adjusted_graph_caption(status, edges)
    intro = f"<p>Exploratory. {guide}</p>"
    evidence = report.evidence_html([GGM_ID], links)
    if (len(columns) > ADJUSTED_GRAPH_COLUMNS_SHOWN
            or len(chart.artifact.data) > ADJUSTED_GRAPH_EDGES_SHOWN):
        chart = dataclasses.replace(chart, artifact=dataclasses.replace(
            chart.artifact, caption=caption))
        register_drawing(chart, links.drawn)
        return (f"{intro}<p>{page.escaped_text(caption)} The full graph is in the "
                f"Data packet.</p>{_graph_link_html(chart)}{evidence}")
    return f"{intro}{add_figure(chart, links, caption=caption)}{evidence}"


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


# --- Questions worth asking -------------------------------------------------------------------


def questions_html(links: report.ReportLinks) -> str:
    """Each of the strongest pairs as a declared hypothesis about a suggested Target, then each
    cluster of columns that overlap as a suggested Target, each as the JSON a person copies into
    a new explore run's Run file; nothing runs from them."""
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
                     f'{report.evidence_html([source], links)}'
                     f'<pre class="question">{page.escaped_text(written)}</pre>')
    return "\n".join(shown)


def _pair_questions(links: report.ReportLinks) -> list[tuple[str, dict[str, object]]]:
    """Each of the strongest pairs, in rank order, as a heading and the `objective` keys of a
    declared hypothesis about a suggested Target: only one whose interval lies wholly on one
    side of 0."""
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
