"""Forecast Topics from saved weekly series, method comparisons and held-out scores."""

from __future__ import annotations

import dataclasses

import pandas as pd

from . import page, report, report_shared_topics
from .artifacts import artifact_id_of
from .lineage import read_lineage
from .records import ArtifactData, LineageEntry, StepInputs
from .report_explore_shared import _available_guide_links, _evidence, _table_html
from .report_pages import Section
from .report_shared_topics import Part
from .steps_forecast import (
    FORWARD_PREFIX,
    METHODS_PREFIX,
    READ_ID,
    SCORES_PREFIX,
    WEEKS_PREFIX,
    clean_folder_of,
    forecast_columns,
    scores_of,
)
from .split import ALL_ROWS
from .wording import joined_as_list

GUIDE_ENTRIES = ("seasonal-naive", "ets", "arima", "stl", "mase", "rolling-origin")


def forecast_report(inputs: StepInputs) -> report.ReportPlan:
    """Route each first week ahead to its series and record exposure across dated rows."""
    links = report.links_of(inputs, forecast_columns(inputs.run_file["forecast"]))
    scores = scores_of(inputs)
    read = _read_table(links)
    scored = {(score["measure"], score["series"]) for score in scores}
    for measure in read["measure"]:
        weekly = links.artifacts[artifact_id_of(WEEKS_PREFIX, measure)]
        for series in weekly.data["series"].unique():
            if (measure, series) not in scored:
                raise ValueError(f"Missing Forecast scores for {measure}, {series}. "
                                 "Run Forecast again to restore the missing results.")
    dataset = str(read["clean_dataset"].iloc[0])
    graphs, notices, seconds = report.requested_graphs(inputs, links)
    scope = ("Forecast made its own Split by week from all dated rows, including "
             "rows held out in the Clean dataset. "
             "It compared methods on Validation weeks and checked the selected method on "
             "later Confirmation weeks. Future values are estimates that assume the weekly "
             "pattern continues.")
    context = f"<p>{scope}</p>"
    findings = []
    for score in scores:
        series = str(score["series"])
        findings.append(report.Finding(
            topic="forecast_results", measure=str(score["measure"]),
            group="" if series == ALL_ROWS else series,
            text=f"{_series_label(score)} — {score['ahead_line']}",
            warnings=tuple(score["warnings"]),
            evidence=f"forecast_results#{_series_key(score)}"))
    return report.ReportPlan(
        graph_seconds=seconds, qualifications=(scope,),
        context=context, opening=f"{context}{report.topic_notices(inputs, links)}{notices}",
        links=links, graphs=graphs, findings=tuple(findings),
        previews=report.exposure_scopes(inputs, {dataset: list(read["measure"])}),
        lineage=_lineage_of(inputs), rows_dropped=_rows_dropped(links),
        data_names=_data_names(links, scores))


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


def temporal_structure(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Show observed weeks and their Split parts before any method comparisons."""
    parts = [Part(key="read", heading="What Forecast read", body=_read_html(links))]
    for measure in _read_table(links)["measure"]:
        weeks = links.artifacts[artifact_id_of(WEEKS_PREFIX, measure)]
        parts.append(Part(key=weeks.id, heading=weeks.title,
                          body=_table_html(_with_dated_weeks(weeks))))
    return report_shared_topics.temporal_structure(parts)


def _series_key(score: dict[str, object]) -> str:
    return artifact_id_of("series", str(score["measure"]), str(score["series"]))


def _series_part(score: dict[str, object], body: str, links: report.ReportLinks) -> Part:
    warnings = "".join(f'<p class="notice">{page.escaped_text(str(warning))}</p>'
                       for warning in score["warnings"])
    scores = artifact_id_of(SCORES_PREFIX, str(score["measure"]), str(score["series"]))
    return Part(key=_series_key(score), heading=_series_label(score),
                body=f"{warnings}{body}{_evidence([scores], links)}")


def _series_section(score: dict[str, object], body: str, links: report.ReportLinks) -> Section:
    return _series_part(score, body, links).section()


def model_selection(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Compare the candidates on the same Validation weeks."""
    guide = _available_guide_links(GUIDE_ENTRIES, links)
    parts = []
    for score in scores_of(inputs):
        key = artifact_id_of(METHODS_PREFIX, str(score["measure"]), str(score["series"]))
        choice = page.escaped_text(str(score["choice_line"]))
        body = f"<p>{choice}</p>{_table_html(links.artifacts[key])}<p>{guide}</p>"
        parts.append(_series_part(score, body, links))
    return report_shared_topics.model_selection(parts)


def forecast_results(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Keep each week's estimate and available interval types in one row."""
    sections = []
    for score in scores_of(inputs):
        key = artifact_id_of(FORWARD_PREFIX, str(score["measure"]), str(score["series"]))
        ahead = page.escaped_text(str(score["ahead_line"]))
        body = (f"<p>{ahead} Empirical intervals use the selected method's errors on "
                "Validation weeks. Where available, the model's own intervals assume "
                "that its errors follow a normal distribution.</p>"
                f"{_table_html(_with_dated_weeks(links.artifacts[key]))}")
        sections.append(_series_section(score, body, links))
    return sections


def confirmation(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Show the independent check for the selected method alone."""
    guide = _available_guide_links(("mase",), links)
    parts = []
    for score in scores_of(inputs):
        line = page.escaped_text(str(score["confirmation_line"]))
        body = (f"<p>{line} This count checks the empirical interval calibrated using "
                "errors on Validation weeks.</p><p>MAE is the mean size of the misses "
                "in the measure's units. MASE divides this MAE by seasonal naive's "
                f"MAE before Confirmation. {guide}</p>")
        parts.append(_series_part(score, body, links))
    return report_shared_topics.confirmation(parts)


def _series_label(one: dict[str, object]) -> str:
    """A series as the page names it, from its scores: its measure, and its level where it
    has one."""
    measure, series = str(one["measure"]), str(one["series"])
    if series == ALL_ROWS:
        return measure
    return f"{measure}, {series}"


def _with_dated_weeks(artifact: ArtifactData) -> ArtifactData:
    """A weekly table as the page shows it: each week's Monday as its date alone."""
    shown = artifact.data.copy()
    shown["week"] = pd.to_datetime(shown["week"]).dt.strftime("%Y-%m-%d")
    return dataclasses.replace(artifact, data=shown)
