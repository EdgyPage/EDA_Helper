"""The *Distributions* part of each Target's section in explore's Report, shown whole
rather than as one average: each measure's quantiles, each category's rows at each level
(drawn), each measure's distribution fits as read and after its transform, and the box plots'
five numbers per level; the control charts are in `report_explore_control_charts`.
"""

from __future__ import annotations

import numpy as np

from . import report
from .artifacts import artifact_id_of
from .charts_distributions import level_counts_chart
from .records import ArtifactData, StepInputs
from .report_explore_control_charts import _control_charts_html
from .report_explore_shared import (
    DISTRIBUTIONS, _artifacts_from, _figure_drawn_from, _guide_links, _partners_of,
    _table_html,
)


# The Statistics guide's entries this part links.
DISTRIBUTION_ENTRIES = ("why-no-mean-for-skewed-data", "skew-and-qq-correlation", "aic",
                        "anderson-darling", "qq-plot")


# --- Distributions ----------------------------------------------------------------------------


def _distributions_html(inputs: StepInputs, links: report.ReportLinks,
                        profile: dict[str, object]) -> str:
    """Each column's whole distribution: the measures' quantiles, each category's rows at
    each level, each measure's fits as read and after its transform, the box plots' five
    numbers, and the weekly control charts."""
    target = str(profile["target"])
    shown = ["<p>Each column's whole distribution, from the Training and Validation rows. A "
             "measure is read by its median and quantiles, never its mean alone, since most "
             "business measures are skewed; a category by its rows at each level. "
             f"{_guide_links(DISTRIBUTION_ENTRIES, links)}</p>"]
    quantiles = links.artifacts.get(artifact_id_of("table:quantiles", target))
    if quantiles is not None:
        shown.append(report.artifact_table_html(quantiles))
    levels = links.artifacts.get(artifact_id_of("table:levels", target))
    if levels is not None:
        shown += _level_figures(levels, profile, links)
    shown += _fits_html(links, profile)
    shown += _boxes_html(inputs, links, target)
    shown += _control_charts_html(inputs, links, profile)
    return "\n".join(shown)


def _level_figures(levels: ArtifactData, profile: dict[str, object],
                   links: report.ReportLinks) -> list[str]:
    """Each category's rows at each level, drawn with `charts_distributions`' level counts from
    the levels table: the rows of the Training and Validation parts with no value are those the
    table doesn't count."""
    figures = []
    table = levels.data
    for column in dict.fromkeys(table["column"]):
        rows = table[table["column"] == column]
        counts = rows["rows"].astype(np.int64).to_numpy()
        no_value = max(levels.n - int(counts.sum()), 0)
        codes = np.concatenate([np.repeat(np.arange(len(counts), dtype=np.int32), counts),
                                np.full(no_value, -1, dtype=np.int32)])
        chart = level_counts_chart(
            codes, [str(level) for level in rows["level"]], str(column),
            artifact_id_of("graph:levels", str(profile["target"]), str(column)),
            drawn_for=report.drawn_from(links, levels.id),
            ordered=profile["types"].get(column) == "ordinal")
        figures.append(_figure_drawn_from(chart, levels, links))
    return figures


def _fits_html(links: report.ReportLinks, profile: dict[str, object]) -> list[str]:
    """Each measure's distribution fits, a column and its transform partner side by side:
    the one as read, then the one transformed, each fitted on the same rows."""
    target = str(profile["target"])
    shown = []
    done = set()
    for column in [target, *profile["predictors"], *_partners_of(profile)]:
        if column in done:
            continue
        pair = [column]
        if column in profile["transforms"]:
            pair.append(profile["transforms"][column])
        done.update(pair)
        tables = [links.artifacts.get(artifact_id_of("table:fits", target, str(name)))
                  for name in pair]
        shown += [_table_html(artifact) for artifact in tables if artifact is not None]
    if shown:
        shown.insert(0, "<p>The distributions fitted to each measure, by maximum likelihood: "
                        "the lower a fit's AIC among its kind, the better it fits, and the "
                        "nearer its Q–Q correlation is to 1, the straighter its Q–Q plot. A "
                        "measure and its transform's column come one after the other, fitted "
                        "on the same rows, so the fit before and after the transform can be "
                        "compared. None of this is a test of normality.</p>")
    return shown


def _boxes_html(inputs: StepInputs, links: report.ReportLinks, target: str) -> list[str]:
    """The box plots' five numbers at each level, as tables: the Data packet holds those
    numbers, not the rows, so no box is drawn."""
    boxes = _artifacts_from(inputs, DISTRIBUTIONS, artifact_id_of("table:box", target))
    if not boxes:
        return []
    shown = ["<p>A box plot's five numbers (minimum, quartiles, median and maximum) of the "
             "measure at each level of a category. The steps keep these numbers rather than "
             "the rows, so they are shown as tables rather than drawn as boxes. "
             f"{_guide_links(('brown-forsythe',), links)}</p>"]
    return shown + [_table_html(artifact) for artifact in boxes]
