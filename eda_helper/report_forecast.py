"""The Report of the `forecast` Workflow, built in the Report's shell (`report.py`) from the
results of forecast's steps and their Artifacts.

Its own sections, between the shell's Summary and its Lineage:

- **What forecast read**: the Clean dataset, every row of it, by each measure it forecasts
  (`table:forecast-read`).
- **Each measure's forecast**, one section per measure, and in it each series (each level of
  the Grouping column where the Run file names one): its warnings, such as the seasonal
  methods left out under two years; the methods compared on the Validation weeks with their
  MAE and MASE, and which was kept and why, saying when seasonal naive was kept; the kept
  method's one score on the Confirmation weeks and how many held-out weeks fell inside its
  80% interval; and the weeks ahead, each expected value with its 80% and 95% intervals and
  the model's own beside them.

The Summary opens with each series' first week ahead. The shell adds the rest: the Lineage
of the columns read, rows left out and why, run times and the Methods appendix. A forecast is
said as what is expected if the weekly pattern continues, never as certain; the Report
computes nothing beyond what it shows.
"""

from __future__ import annotations

import dataclasses

import pandas as pd

from . import page, report
from .artifacts import artifact_id_of, id_name_of
from .lineage import read_lineage
from .records import ArtifactData, LineageEntry, StepInputs
from .report_explore_shared import _available_guide_links, _table_html
from .steps_forecast import (
    FORWARD_PREFIX,
    METHODS_PREFIX,
    READ_ID,
    clean_folder_of,
    forecast_columns,
    scores_of,
)
from .split import ALL_ROWS
from .wording import count_of, joined_as_list

TITLE = "forecast's Report"
READ = ("read", "What forecast read")
# The Statistics guide's entries each series links: its methods, then how they are scored.
GUIDE_ENTRIES = ("seasonal-naive", "ets", "arima", "stl", "mase", "rolling-origin")


def forecast_report(inputs: StepInputs) -> report.ReportPage:
    """forecast's Report, from the earlier steps' results in `inputs`: its HTML page and the
    graphs it drew, which the runner writes."""
    links = report.links_of(inputs, forecast_columns(inputs.run_file["forecast"]))
    scores = scores_of(inputs)
    measures = list(dict.fromkeys(str(each["measure"]) for each in scores))
    sections = [(*READ, _read_html(links)),
                *[_measure_section(measure, scores, links) for measure in measures]]
    return report.report_page(
        title=TITLE, inputs=inputs, links=links, sections=sections,
        lineage=_lineage_of(inputs), method_entries={}, rows_dropped=_rows_dropped(links),
        data_names=_data_names(links, scores), css=[], lineage_of_what="column",
        opening=_opening_html(scores))


# --- What the results hold --------------------------------------------------------------------


def _read_table(links: report.ReportLinks) -> pd.DataFrame:
    """The table of what the first step read, a row per measure."""
    return links.artifacts[READ_ID].data


def _lineage_of(inputs: StepInputs) -> list[LineageEntry]:
    """The Lineage of the Clean dataset forecast read, as its folder holds it: a forecast run
    changes no column, so it adds none."""
    return read_lineage(clean_folder_of(inputs))[0]


def _rows_dropped(links: report.ReportLinks) -> list[tuple[str, int, int, str]]:
    """The rows without a date, which fall in no week."""
    read = _read_table(links).iloc[0]
    return [("weekly_series", int(read["rows"]), int(read["rows_with_a_date"]),
             "a row without a date falls in no week, so no weekly series reads it; nothing "
             "is filled in")]


def _data_names(links: report.ReportLinks, scores: list[dict[str, object]]) -> list[str]:
    """The names from the person's data the page shows beyond its columns: the Clean
    dataset's and each series'."""
    names = [str(_read_table(links)["clean_dataset"].iloc[0])]
    names += [str(each["series"]) for each in scores]
    return list(dict.fromkeys(names))


# --- The page's parts -------------------------------------------------------------------------


def _opening_html(scores: list[dict[str, object]]) -> str:
    """The Summary's opening: each series' first week ahead, as expected."""
    items = "".join(f"<li><b>{page.escaped_text(_series_label(each))}</b>: "
                    f"{page.escaped_text(str(each['ahead_line']))}</li>" for each in scores)
    made = count_of(len(scores), "weekly forecast")
    return (f"<p>The forecast Workflow made {made}. Each is expected, not certain: its first "
            f"week ahead, with its 80% interval:</p><ul>{items}</ul>")


def _read_html(links: report.ReportLinks) -> str:
    """What forecast read: the Clean dataset, every row, by each measure, each column
    linking its Lineage."""
    read = _read_table(links)
    first = read.iloc[0]
    measures = joined_as_list([report.predictor_link(str(measure))
                               for measure in read["measure"]])
    grouped = ""
    if first["grouping_column"]:
        grouped = (f", a series for each level of "
                   f"{report.predictor_link(str(first['grouping_column']))}")
    return (f"<p>forecast read every row of the Clean dataset "
            f"<code>{page.escaped_text(str(first['clean_dataset']))}</code>: {measures} week "
            f"by week along {report.predictor_link(str(first['date_column']))}{grouped}. It "
            "cuts its own Split from the weeks, never from the Clean dataset's parts: the last "
            "weeks are held out as two separate blocks, the earlier to compare the methods on "
            "(Validation) and the last to score the kept one on (Confirmation).</p>"
            f"{_table_html(links.artifacts[READ_ID])}")


def _measure_section(measure: str, scores: list[dict[str, object]],
                     links: report.ReportLinks) -> tuple[str, str, str]:
    """One measure's section, its anchor, heading and body: each of its series in turn, then
    the guide's entries."""
    parts = [_series_html(each, links) for each in scores if each["measure"] == measure]
    guide = _available_guide_links(GUIDE_ENTRIES, links)
    if guide:
        parts.append(f"<p>{guide}</p>")
    return (f"forecast-{id_name_of(measure)}", f"The forecast of {measure}", "".join(parts))


def _series_html(one: dict[str, object], links: report.ReportLinks) -> str:
    """One series, from its scores: its warnings, the methods compared, the kept one's score
    on the Confirmation weeks, and the weeks ahead with their intervals."""
    measure, series = str(one["measure"]), str(one["series"])
    choice, confirmation, ahead = (page.escaped_text(str(one[line])) for line in
                                   ("choice_line", "confirmation_line", "ahead_line"))
    warnings = "".join(f'<p class="notice">{page.escaped_text(str(warning))}</p>'
                       for warning in one["warnings"])
    methods = links.artifacts[artifact_id_of(METHODS_PREFIX, measure, series)]
    forward = links.artifacts[artifact_id_of(FORWARD_PREFIX, measure, series)]
    return (f"<h3>{page.escaped_text(_series_label(one))}</h3>{warnings}"
            f"<p>{choice}</p>{_table_html(methods)}"
            f"<p>{confirmation}</p>"
            f"<p>{ahead} The 95% interval is wider; the model's own intervals, which assume "
            "its errors follow a normal distribution, stand beside the empirical ones, which "
            "are read from how far the kept method missed on the Validation weeks.</p>"
            f"{_table_html(_with_dated_weeks(forward))}")


def _series_label(one: dict[str, object]) -> str:
    """A series as the page names it, from its scores: its measure, and its level where it
    has one."""
    measure, series = str(one["measure"]), str(one["series"])
    if series == ALL_ROWS:
        return measure
    return f"{measure}, {series}"


def _with_dated_weeks(artifact: ArtifactData) -> ArtifactData:
    """A forward table as the page shows it: each week's Monday as its date alone."""
    shown = artifact.data.copy()
    shown["week"] = pd.to_datetime(shown["week"]).dt.strftime("%Y-%m-%d")
    return dataclasses.replace(artifact, data=shown)
