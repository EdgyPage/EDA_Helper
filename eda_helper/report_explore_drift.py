"""The unusual rows and drift sections of explore's Report, one for each Clean dataset:
the unusual rows found and how they differ, the stability of the Predictors between parts and
years, and the adversarial validation; describe's Report writes them too
(`unusual_rows_html`, `drift_html`).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from . import page, report
from .report_figures import artifact_table_html
from .artifacts import artifact_id_of
from .clean_dataset import PARTS
from .drift import ADVERSARIAL_AUC, ADVERSARIAL_PREDICTORS, STABILITY_INDEX_BOUNDS
from .records import ArtifactData
from .report_shared_topics import Part
from .report_explore_shared import _available_guide_links, _counts_figure, _evidence
from .steps_explore import (
    ADVERSARIAL_ID, PSI_PARTS_ID, PSI_YEARS_ID, UNUSUAL_DIFFERENCES_ID, UNUSUAL_ROWS_ID,
)
from .text import number_text
from .wording import count_of


FINDINGS_ROWS_SHOWN = 10


def unusual_rows_html(links: report.ReportLinks, dataset: str = "") -> str:
    """Show how the unusual rows differ and link the original row numbers."""
    rows = links.artifacts.get(artifact_id_of(UNUSUAL_ROWS_ID, dataset))
    if rows is None:
        return "<p>No unusual-row results were recorded for this run.</p>"
    guide = _available_guide_links(("isolation-forest", "robust-mahalanobis-distance"), links)
    shown = (f"<p>Exploratory. {page.escaped_text(rows.caption)} {guide}</p>"
             f"{_evidence([rows.id], links)}")
    if "part" in rows.data and rows.n:
        counts = rows.data["part"].value_counts()
        marks = ", ".join(f"{number_text(counts.get(part, 0))} in {part.title()}"
                          for part in PARTS)
        shown += (f"<p>Rows marked unusual: {marks}. "
                  "The Data packet lists their row numbers.</p>")
    differences = links.artifacts.get(artifact_id_of(UNUSUAL_DIFFERENCES_ID, dataset))
    if differences is None:
        return shown
    data = differences.data.rename(columns={
        "group median": "Unusual rows median", "rest median": "Other scored rows median",
    })
    preview = replace(differences, data=data)
    return f"{shown}{_bounded_findings_table(preview, links, column_names='column')}"


def _bounded_findings_table(artifact: ArtifactData, links: report.ReportLinks, *,
                            column_names: str = "") -> str:
    """Show the first rows of a finding and link its full Data packet table."""
    data = artifact.data
    caption = artifact.caption
    if len(data) > FINDINGS_ROWS_SHOWN:
        caption += (f" Showing {number_text(FINDINGS_ROWS_SHOWN)} of "
                    f"{count_of(len(data), 'table row')}. The Data packet has the full table.")
        data = data.head(FINDINGS_ROWS_SHOWN)
    if column_names:
        data = data.assign(**{column_names: [
            page.HtmlCell(html=report.column_html(name, links)) for name in data[column_names]
        ]})
    preview = replace(artifact, caption=caption, data=data)
    return f"{_evidence([artifact.id], links)}{artifact_table_html(preview)}"


def drift_html(links: report.ReportLinks, dataset: str = "") -> str:
    """Show what the Predictor comparisons measure, with bounded previews and full evidence."""
    parts = links.artifacts.get(artifact_id_of(PSI_PARTS_ID, dataset))
    if parts is None:
        return "<p>No drift results were recorded for this run.</p>"
    guide = _available_guide_links(("population-stability-index", "adversarial-validation"),
                                   links)
    moderate, large = STABILITY_INDEX_BOUNDS
    shown = [f"<p>Exploratory. The population stability index (PSI) compares the distribution "
             "of each measured column used as a Predictor in these checks. Larger values show "
             "more difference. Values below "
             f"{number_text(moderate)} are read as stable, {number_text(moderate)} to "
             f"{number_text(large)} as moderate, and above {number_text(large)} as large. "
             f"{guide}</p>",
             _stability_preview(parts, links)]
    years = links.artifacts.get(artifact_id_of(PSI_YEARS_ID, dataset))
    if years is None or years.data.empty:
        shown.append("<p>Comparing years needs a date with rows in at least two years.</p>")
    else:
        dates = years.data.astype({"reference": str, "comparison": str})
        shown.append(_stability_preview(replace(years, data=dates), links))
    compared = links.artifacts.get(artifact_id_of(ADVERSARIAL_ID, dataset))
    if compared is not None:
        shown.append(_adversarial_html(compared, links))
    return "\n".join(shown)


def _stability_preview(artifact: ArtifactData, links: report.ReportLinks) -> str:
    """Give the largest measured or unbounded differences priority in the Report."""
    data = artifact.data
    shown = data["psi"].mask(data["psi"].isna() & data["reading"].eq("large"), np.inf)
    positions = shown.sort_values(ascending=False, kind="stable").index
    preview = replace(artifact, data=data.loc[positions],
                      caption=f"{artifact.caption} The largest differences appear first.")
    return _bounded_findings_table(preview, links, column_names="predictor")


def _adversarial_html(compared: ArtifactData, links: report.ReportLinks) -> str:
    """Explain the held-out score and present the comparisons with readable headings."""
    data = compared.data.rename(columns={
        "reference": "Reference part", "comparison": "Compared part", "auc": "AUC",
        "predictors": "Leading Predictors", "fit_rows": "Rows used to fit",
        "score_rows": "Rows used to score", "reason": "Reason",
    })
    leading = []
    for names in data["Leading Predictors"]:
        cell = ", ".join(report.column_html(name, links) for name in names)
        leading.append(page.HtmlCell(html=cell))
    data["Leading Predictors"] = leading
    preview = replace(compared, data=data)
    return ("<p>Adversarial validation uses Predictor values to tell Training from each later "
            "part. The area under the curve (AUC) measures how well the model ranked pairs of "
            "rows, one from each part, on rows held aside for scoring. An AUC near 0.5 means "
            "it did about as well as chance. Above "
            f"{number_text(ADVERSARIAL_AUC)}, the table lists up to "
            f"{number_text(ADVERSARIAL_PREDICTORS)} Predictors whose shuffled values lowered "
            "held-out AUC most. The table's n adds the scoring rows from the "
            "two comparisons. A Training row can count in both.</p>"
            f"{_bounded_findings_table(preview, links)}")


def _unusual_rows_figure(links: report.ReportLinks, dataset: str) -> str:
    """The rows marked unusual in each part of the Split, drawn as bars: where the unusual
    rows fall. Empty where the run marked none."""
    rows = links.artifacts.get(artifact_id_of(UNUSUAL_ROWS_ID, dataset))
    if rows is None or "part" not in rows.data or rows.data.empty:
        return ""
    counts = rows.data["part"].value_counts()
    return _counts_figure(links, [int(counts.get(part, 0)) for part in PARTS],
                          [part.title() for part in PARTS], "Split part",
                          artifact_id_of("graph:unusual-rows-by-part", dataset), rows,
                          title="Unusual rows by Split part",
                          counted="Each bar counts the rows marked unusual in one part of the "
                                  "Split; a part with none isn't drawn.",
                          ordered=True)


def _unusual_and_drift_parts(profiles: list[dict[str, object]], links: report.ReportLinks
                             ) -> list[Part]:
    """Show the shared drift and unusual-row evidence once per Clean dataset."""
    shown = []
    for dataset in dict.fromkeys(profile["dataset"] for profile in profiles):
        if artifact_id_of(PSI_PARTS_ID, dataset) not in links.artifacts:
            continue
        shown.extend([f"<h3>{page.escaped_text(dataset)}</h3>",
                      _unusual_rows_figure(links, dataset), unusual_rows_html(links, dataset),
                      drift_html(links, dataset)])
    if not shown:
        return []
    shown.append("<p>Use a periods run to look for shifts inside a year and see when "
                 "they happened.</p>")
    return [Part(key="unusual-rows-and-drift", heading="Unusual rows and drift",
                 body="\n".join(shown))]
