"""The performance log in explore's Report: for each Target, a graph of how much of the signal
each model recovered against its size, what the two estimates of it can and can't say, and a
table to sort and filter of every model that has a Model card, on each part it was scored on
(`performance_log`).
"""

from __future__ import annotations

import pandas as pd

from . import intervals, page, report
from .artifacts import artifact_id_of
from .charts_models import signal_recovered_chart
from .performance_log import (
    CLASS_MEASURES, LOG_FILE, NUMBER_MEASURES, YES_NO_MEASURES,
)
from .raw_statistics import STANDARD
from .report_figures import LONG_TABLE_ROWS, add_figure, drawn_from
from .steps_explore_run_log import CONFIRMED_SCORES
from .text import number_text
from .wording import count_of

# How the table heads each measure's column.
_TITLES = {
    "mean_absolute_error": "MAE", "root_mean_squared_error": "RMSE", "r_squared": "R²",
    "median_error": "median miss", "p90_error": "90th percentile miss",
    "mean_error": "mean bias", "bias": "median bias", "auc": "AUC", "log_loss": "log loss",
    "brier": "Brier score", "calibration": "calibration", "accuracy": "accuracy",
    "balanced_accuracy": "balanced accuracy", "recall": "sensitivity",
    "specificity": "specificity", "precision": "precision", "f1": "F1", "macro_f1": "macro F1"}
# What the table can be put in the order of: the fit's number, or a column of the log.
_SORTED_BY = {"fit": "model number", "size": "Predictors read",
              "gain_over_baseline": "gain over the baseline",
              "share_of_best": "share of the best found"}
# The Statistics guide's entry on the two estimates.
_ENTRY = "signal-recovered"
_FILTERED_BY = {"part": "Part", "search": "Search"}


def performance_log_html(links: report.ReportLinks, log: pd.DataFrame | None, target: str
                         ) -> str:
    """The rows of `target` in the run's performance `log`; empty for a run with none, such as
    one from before the run log held its counts."""
    if log is None:
        return ""
    log = log[(log["target"] == target) & (log["set"] == "")]
    if log.empty:
        return ""
    carded = log[log["kept"].astype(bool)]
    checked = carded[(carded["part"] == "confirmation") & (carded["policy"] == STANDARD.name)]
    # Named, not linked: a shared copy of the Report leaves the file out.
    opening = (f"<p>Every model of {page.escaped_text(target)} that has a Model card, on each "
               "part of the Split it was scored on. The run's own Data packet has "
               f"{LOG_FILE}, with every other model the run tried too, the set of models "
               "that served, and why a gain, a share or a measure of this kind of Target is "
               "missing.</p>"
               "<p>The run picked its models on the Validation rows, and only those it picked "
               "are checked on Confirmation: the part above says how. So a model it didn't "
               "settle on can have the larger gain on Confirmation.</p>"
               "<p>A gain is the percent by which a model's squared misses are below the "
               "baseline's, or below those of the all-rows model, on the same rows. The "
               "all-rows model is the one the run settled on from every row. Below 0 is "
               "worse.</p>")
    return "\n".join([opening, _signal_html(links, target, checked), _table_html(carded)])


def _signal_html(links: report.ReportLinks, target: str, checked: pd.DataFrame) -> str:
    """What the two estimates of the signal recovered say of the models `checked` on
    Confirmation, and the graph of the first."""
    parts = [
        "<h4>How much of the signal each model recovered</h4>",
        "<p>No model can predict the noise in a Target. Signal recovered is how much of the "
        "rest a model does predict. The truth isn't known here, so both readings are "
        "estimates, from the Confirmation rows. Neither changes a score, and the log chooses "
        "no model.</p>",
        "<ul><li><b>Share of the best found:</b> the model's gain over the baseline as a "
        "percent of the largest gain of any model checked there. Above 0, read it as at most: "
        "if every model missed something, the true share is lower. Below 0, the model did "
        "worse than the baseline.</li>"
        "<li><b>Share of the ceiling:</b> its gain as a percent of the most there was to gain, "
        "once the noise is taken away. The noise is how far rows with the same Predictor "
        "values differ, so it needs rows that repeat them. It is given as a range, its "
        f"{intervals.level_text(links.level)} interval. The ceiling is that of the Predictors "
        "offered: a column nobody collected could raise it.</li>"
        f"</ul><p>{report.guide_links((_ENTRY,), links)}</p>"]
    for name, title in (("share_of_best", "share of the best found"),
                        ("share_of_ceiling", "share of the ceiling")):
        reasons = checked["reasons"].str.get(name).dropna().unique().tolist()
        parts += [f"<p>The {title}: {page.escaped_text(reason)}</p>" for reason in reasons]
    if checked["share_of_best"].notna().any():
        scores_id = artifact_id_of(CONFIRMED_SCORES, target)
        chart = signal_recovered_chart(checked, target,
                                       artifact_id_of("graph:signal-recovered", target),
                                       drawn_for=drawn_from(links, scores_id))
        best = checked.loc[checked["gain_over_baseline"].idxmax()]
        parts += [f"<p>The best found is {page.escaped_text(best['full_name'])}, whose gain "
                  f"over the baseline is {number_text(best['gain_over_baseline'])}%. A share "
                  "of 100 is that gain, however small it is.</p>", add_figure(chart, links)]
    return "\n".join(parts)


def _table_html(carded: pd.DataFrame) -> str:
    """The table of the log's rows `carded`, with what filters and sorts it."""
    measures = [name for name in dict.fromkeys(
        [*NUMBER_MEASURES, *YES_NO_MEASURES, *CLASS_MEASURES])
        if carded[name].notna().any()]
    shown = pd.DataFrame({
        "number": carded["number"].astype(int), "model": carded["full_name"],
        "search": carded["search"], "part": carded["part"], "rows": carded["rows"],
        "Units": carded["units"], "Predictors read": carded["size"]})
    if carded["policy"].nunique() > 1:
        shown["classes decided by"] = carded["policy"].str.replace("_", " ")
    for name in measures:
        shown[_TITLES[name]] = carded[name]
    shown["gain over the baseline (%)"] = carded["gain_over_baseline"]
    shown["gain over the all-rows model (%)"] = carded["gain_over_all_rows"]
    shown["share of the best found, at most (%)"] = carded["share_of_best"]
    rows = carded.to_dict("records")
    shown["share of the ceiling (%)"] = [_ceiling_text(row) for row in rows]
    row_data = [_row_data_of(row) for row in rows]
    filters = []
    for name, label in _FILTERED_BY.items():
        values = carded[name].unique()
        filters.append(page.filter_html(name, label, dict(zip(values, values, strict=True))))
    controls = "".join([*filters,
                        *(f'<button type="button" data-sort="{name}">Sort by {title}</button> '
                          for name, title in _SORTED_BY.items())])
    table = (f'<div class="performance-log"><p class="log-filters">{controls}</p>'
             f'<div class="table-scroll">{page.data_table(shown, row_data=row_data)}</div>'
             "</div>")
    if len(shown) > LONG_TABLE_ROWS:
        table = page.collapsed("Every model with a Model card, on each part: "
                               f"{count_of(len(shown), 'table row')}, open to read", table)
    return f"<p>{_column_notes_of(shown)}</p>\n{table}"


def _column_notes_of(shown: pd.DataFrame) -> str:
    """What the table `shown` has in the columns whose names don't say it."""
    notes = ["In the table, search says which models the search could use: both is those a "
             "person can read and the black-box ones."]
    if "classes decided by" in shown:
        notes.append("Classes are decided by the standard rule (yes at a chance of 0.5, or the "
                     "most likely class) or by the error costs you stated.")
    if _TITLES["calibration"] in shown:
        notes.append("Calibration is the share of rows that are yes less the mean chance the "
                     "model gave, so 0 is best.")
    notes.append("Sort by model number to see one model's parts together.")
    return " ".join(notes)


def _ceiling_text(row: dict[str, object]) -> str:
    """The range of the share of the ceiling in one `row` of the log, empty without one."""
    if pd.isna(row["share_of_ceiling_low"]):
        return ""
    return (f"{number_text(row['share_of_ceiling_low'])} to "
            f"{number_text(row['share_of_ceiling_high'])}")


def _row_data_of(row: dict[str, object]) -> dict[str, str]:
    """The `data-` attributes of one `row` of the log: its fit, what each filter reads, and what
    each button sorts by, where it has a value."""
    data = {name: row[name] for name in _FILTERED_BY}
    sorted_by = row | {"fit": row["number"]}
    for name in _SORTED_BY:
        if pd.notna(sorted_by[name]):
            data[name.replace("_", "-")] = str(sorted_by[name])
    return data
