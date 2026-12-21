"""Describe's Data quality and EDA sections on missing values and distributions."""

from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd

from . import page, report
from .artifacts import artifact_id_of
from .charts_quality import pareto_chart
from .records import ArtifactData, StepInputs
from .report_describe_shared import (
    CHARTS_DRAWN, MISSING_IDS, artifacts_with_prefix, clean_dataset_of,
)
from .report_explore_shared import _evidence, _figure_drawn_from, _guide_links, _table_html
from .report_figures import artifact_table_html, drawn_from
from .report_prepare_cards import missing_shares_of
from .text import number_text
from .wording import count_of, joined_as_list

# The Statistics guide's entries each part links.
DISTRIBUTION_ENTRIES = ("why-no-mean-for-skewed-data", "skew-and-qq-correlation", "aic",
                        "anderson-darling")
# The tables each part shows, by id.
QUANTILES_ID = "table:quantiles"
LEVELS_ID = "table:levels"
FITS_PREFIX = "table:fits-"
PARETO_PREFIX = "graph:pareto"
# The page's bounds. Full results remain in the Data packet.
LEVELS_SHOWN = 10


# --- Each column's distribution ---------------------------------------------------------------


def distributions_html(inputs: StepInputs, links: report.ReportLinks) -> str:
    """The columns, each linking its Lineage; each measure's quantiles and the family that
    fits it best by AIC, with each fit's table; and each category's levels."""
    columns = links.predictors
    named = ", ".join(report.predictor_link(column) for column in columns)
    shown = [f"<p>describe read the selected rows of the Clean dataset "
             f"<code>{page.escaped_text(clean_dataset_of(links))}</code>: "
             f"{count_of(len(columns), 'column')}, each linking how it was made, its "
             f"Lineage: {named}.</p>"]
    if QUANTILES_ID in links.artifacts:
        shown.append("<p>Each measure is shown whole, by its median and quantiles rather "
                     "than one mean, then by the families of distributions fitted to it: the "
                     "lower a fit's AIC among its kind, the better it fits. None of this is a "
                     f"test. {_guide_links(DISTRIBUTION_ENTRIES, links)}</p>")
        shown.append(_evidence([QUANTILES_ID], links))
        shown.append(_table_html(links.artifacts[QUANTILES_ID]))
    fits = artifacts_with_prefix(inputs, "distributions", FITS_PREFIX)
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
                             drawn_for=drawn_from(links, LEVELS_ID))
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
    table = page.collapsed(f"{fit.title}: open to read", artifact_table_html(fit))
    return (f"<li><code>{page.escaped_text(measure)}</code> {best_fit}. "
            f"{report.citation_chips([fit.id], links)}{table}</li>")


# --- Missing values ---------------------------------------------------------------------------


def missingness_html(links: report.ReportLinks) -> str:
    """Each column's missing values, and the sets of columns missing together."""
    shown = ["<p>How many values each column is missing on the rows Describe used, then which "
             "columns go missing together, the most common sets first. Nothing here is "
             "filled in.</p>",
             _evidence(list(MISSING_IDS), links)]
    shown += [_table_html(links.artifacts[artifact_id]) for artifact_id in MISSING_IDS]
    return "\n".join(shown)


def missing_shares_figure(links: report.ReportLinks) -> str:
    """Each column's missing share of the rows Describe used, with its interval."""
    table = links.artifacts[MISSING_IDS[0]]
    shares = missing_shares_of(table, "Rows Describe used", table.n, links)
    return _figure_drawn_from(shares, table, links)


def data_names(links: report.ReportLinks) -> list[str]:
    """The names from the person's data the page shows beyond its columns, for the honesty
    checks: the Clean dataset's and each category's levels the page shows."""
    names = [clean_dataset_of(links)]
    if LEVELS_ID in links.artifacts:
        levels = _levels_shown(links.artifacts[LEVELS_ID])["level"]
        names += levels.dropna().astype(str).tolist()
    return [name for name in names if name]
