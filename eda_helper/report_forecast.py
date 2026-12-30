"""Forecast Topics from saved weekly series, method comparisons and held-out scores.

The overview leads with each series' first week ahead, its expected value with its 80%
interval (`_principal_findings`), and each Topic draws its essential graph: each measure's
weeks, each series' weeks by the part of forecast's own Split they fell in, and each series'
forecast with its bands, whose caption states its Headline's number and interval.
"""

from __future__ import annotations

import dataclasses
import math

import pandas as pd

from . import page, report, report_claims, report_shared_topics
from .report_figures import (
    drawn_from, figure_drawn_from, requested_graphs, table_or_collapsed_html,
)
from .report_overview import Finding
from .report_results import clean_folder_of, exposure_scopes, folder_lineage
from .artifacts import artifact_id_of
from .charts_distributions import Chart
from .charts_findings import weekly_line_chart
from .charts_models import method_scores_chart
from .charts_time import forecast_chart
from .forecasting import FEW_WEEKS, LEVELS, Forecast
from .records import ArtifactData, StepInputs
from .replay_recipe import script_parts
from .replay_workflows import FORECAST
from .report_pages import Section
from .report_shared_topics import Part
from .steps_forecast import (
    FORWARD_PREFIX,
    METHODS_PREFIX,
    PART_NAMES,
    READ_ID,
    SCORES_PREFIX,
    WEEKS_PREFIX,
    forecast_columns,
    scores_of,
)
from .split import ALL_ROWS
from .wording import count_of, joined_as_list

GUIDE_ENTRIES = ("seasonal-naive", "ets", "arima", "stl", "mase", "rolling-origin")
# The interval a first week ahead is stated with: the one forecast's sentence on it gives, and
# the one its Confirmation weeks were counted against.
STATED_LEVEL = 80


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
    graphs, notices, seconds = requested_graphs(inputs, links)
    scope = ("Forecast made its own Split by week from all dated rows, including "
             "rows held out in the Clean dataset. "
             "It compared methods on Validation weeks and checked the selected method on "
             "later Confirmation weeks. Future values are estimates that assume the weekly "
             "pattern continues.")
    return report.plan_of(
        inputs, links, scope, notices, levels=LEVELS, graph_seconds=seconds, graphs=graphs,
        findings=tuple(_principal_findings(inputs, links)[:report_claims.MOST_FINDINGS]),
        findings_left_out=report_claims.findings_left_out_text(
            len(scores), "series forecast", "forecast_results",
            names=[_series_name(score) for score in scores[report_claims.MOST_FINDINGS:]]),
        previews=exposure_scopes(inputs, {dataset: list(read["measure"])}),
        lineage=folder_lineage([clean_folder_of(inputs)]),
        rows_dropped=_rows_dropped(links), data_names=_data_names(links, scores))


def _principal_findings(inputs: StepInputs, links: report.ReportLinks) -> list[Finding]:
    """The results the overview's Principal findings are the first of: the first week ahead of
    each series, in the order forecast made them. A forecast's use is the weeks ahead, and the
    first is the one its intervals were checked for."""
    return [_ahead_finding(score, links) for score in scores_of(inputs)]


def _series_name(score: dict[str, object]) -> str:
    """A series as the overview names it: its measure, and its group where it has one."""
    group = _group_of(score)
    return f"{score['measure']} at {group}" if group else str(score["measure"])


def _ahead_finding(score: dict[str, object], links: report.ReportLinks) -> Finding:
    """A series' first week ahead as a claim: its expected value with its `STATED_LEVEL`
    interval, never checked, since the week hasn't happened, with how many Confirmation weeks
    fell inside that interval said beside it."""
    measure, group = str(score["measure"]), _group_of(score)
    forward = _forward_of(score, links)
    first = forward.data.iloc[0]
    week = pd.Timestamp(first["week"])
    where = f" at {group}" if group else ""
    held = int(score["held_out_weeks"])
    interval = report_claims.interval_words(STATED_LEVEL / 100)
    reason = (f"the week ahead hasn't happened yet. The method was checked instead: of the "
              f"{held} Confirmation weeks held back to check {score['kept']}, "
              f"{int(score[f'inside_{STATED_LEVEL}'])} fell inside its {interval}")
    if held < FEW_WEEKS:
        reason += (f". With only {count_of(held, 'week')}, that can't show whether the "
                   "interval holds its share")
    return Finding(
        topic="forecast_results", evidence=f"forecast_results#{_series_key(score)}",
        what=(f"the expected {_taken_by(links, measure)} of {measure}{where} in the week of "
              f"{week:%Y-%m-%d}"),
        number=float(first["forecast"]),
        interval=(float(first[f"lower_{STATED_LEVEL}"]), float(first[f"upper_{STATED_LEVEL}"])),
        unit=links.units.get(measure, ""), level=STATED_LEVEL / 100,
        pointer=report_claims.Pointer(table=forward.id),
        how_sure=report_claims.not_checked(reason), warnings=tuple(score["warnings"]),
        measure=measure, group=group)


def _group_of(score: dict[str, object]) -> str:
    """The level of the Grouping column a series' scores are for; empty for every row's."""
    series = str(score["series"])
    return "" if series == ALL_ROWS else series


# --- What the results hold --------------------------------------------------------------------


def _read_table(links: report.ReportLinks) -> pd.DataFrame:
    """The table of what the first step read, a row per measure."""
    return links.artifacts[READ_ID].data


def _taken_by(links: report.ReportLinks, measure: str) -> str:
    """How a week's rows of `measure` were taken into its one weekly value: sum or mean."""
    read = _read_table(links)
    return str(read.loc[read["measure"] == measure, "how"].iloc[0])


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
            f"{table_or_collapsed_html(links.artifacts[READ_ID])}")


def temporal_structure(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Show observed weeks and their Split parts before any method comparisons, each
    measure's weeks drawn, a line for each series."""
    parts = [Part(key="read", heading="What Forecast read", body=_read_html(links))]
    for measure in _read_table(links)["measure"]:
        weeks = links.artifacts[artifact_id_of(WEEKS_PREFIX, measure)]
        parts.append(Part(key=weeks.id, heading=weeks.title,
                          body=table_or_collapsed_html(_with_dated_weeks(weeks)),
                          graph=_weeks_figure(weeks, str(measure), links)))
    return report_shared_topics.temporal_structure(parts)


def _weeks_figure(weeks: ArtifactData, measure: str, links: report.ReportLinks) -> str:
    """The weekly series of `measure`, `weeks`, drawn week by week, a line for each series where
    the run forecast each level of a Grouping column."""
    grouping_column = _read_table(links)["grouping_column"].iloc[0]
    group = None
    lines = ""
    counted = "weeks"
    if grouping_column:
        series = weeks.data["series"].astype(str)
        group = _lines_by(series, list(dict.fromkeys(series)), str(grouping_column))
        lines = f" A line for each level of {grouping_column}."
        counted = "weekly values"
    chart = _weekly_chart(weeks, measure, group, artifact_id_of("graph:weeks", measure), links,
                          counted=counted)
    caption = (f"Each point is one week's {measure}, as the table of its weeks gives it, weeks "
               "running from Monday to Sunday, and its line joins neighbouring weeks; a week "
               f"with no value breaks the line.{lines}")
    return _with_caption(chart, weeks, caption, links)


def _lines_by(values: pd.Series, categories: list[str], name: str) -> pd.Series:
    """`values`, one for each week, as the grouping a weekly line chart draws a line for each
    of, its lines in the order of `categories`, the grouping named `name`."""
    return pd.Series(pd.Categorical(values, categories=categories), name=name)


def _series_key(score: dict[str, object]) -> str:
    return artifact_id_of("series", str(score["measure"]), str(score["series"]))


def _series_part(score: dict[str, object], body: str, links: report.ReportLinks) -> Part:
    warnings = "".join(f'<p class="notice">{page.escaped_text(str(warning))}</p>'
                       for warning in score["warnings"])
    scores = artifact_id_of(SCORES_PREFIX, str(score["measure"]), str(score["series"]))
    return Part(key=_series_key(score), heading=_series_label(score),
                body=f"{warnings}{body}{report.evidence_html([scores], links)}")


def _series_section(score: dict[str, object], body: str, links: report.ReportLinks) -> Section:
    return _series_part(score, body, links).section()


def model_selection(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Compare the candidates on the same Validation weeks, each series' weeks drawn by the
    part of the Split they fell in."""
    guide = report.available_guide_links(GUIDE_ENTRIES, links)
    parts = []
    for score in scores_of(inputs):
        key = artifact_id_of(METHODS_PREFIX, str(score["measure"]), str(score["series"]))
        choice = page.escaped_text(str(score["choice_line"]))
        body = f"<p>{choice}</p>{table_or_collapsed_html(links.artifacts[key])}<p>{guide}</p>"
        parts.append(dataclasses.replace(_series_part(score, body, links),
                                         graph=_parts_figure(score, links)))
    return report_shared_topics.model_selection(parts)


def _parts_figure(score: dict[str, object], links: report.ReportLinks) -> str:
    """A series' weeks drawn by the part of forecast's own Split each fell in: the methods
    were compared on its Validation weeks, and the kept one scored on its Confirmation
    weeks."""
    measure, series = str(score["measure"]), str(score["series"])
    weeks = links.artifacts[artifact_id_of(WEEKS_PREFIX, measure)]
    series_weeks = _series_weeks(score, links)
    group = _lines_by(series_weeks.data["part"], list(PART_NAMES.values()), "part")
    chart = _weekly_chart(series_weeks, measure, group,
                          artifact_id_of("graph:forecast-parts", measure, series), links)
    where = f" at {_group_of(score)}" if _group_of(score) else ""
    caption = (f"Each point is one week's {measure}{where}, weeks running from Monday to "
               "Sunday, a line for each part of forecast's own Split: the methods were "
               "compared on the Validation weeks, and the kept one, "
               f"{score['kept']}, scored once on the Confirmation weeks.")
    return _with_caption(chart, weeks, caption, links)


def _series_weeks(score: dict[str, object], links: report.ReportLinks) -> ArtifactData:
    """The weekly table of a series' measure, cut to that series' own weeks."""
    weeks = links.artifacts[artifact_id_of(WEEKS_PREFIX, str(score["measure"]))]
    own_rows = weeks.data["series"].astype(str) == str(score["series"])
    return dataclasses.replace(weeks, data=weeks.data[own_rows].reset_index(drop=True))


def _weekly_chart(weeks: ArtifactData, measure: str, group: pd.Series | None,
                  graph_id: str, links: report.ReportLinks, *, counted: str = "weeks") -> Chart:
    """The weeks of the weekly table `weeks` as a weekly line under `graph_id`, its values
    named `measure`, a line for each level of `group` where given; its Source line counts
    the table's rows as `counted`: weeks, or weekly values where it holds a week of each of
    several series."""
    date_column = str(_read_table(links)["date_column"].iloc[0])
    drawn_for = dataclasses.replace(drawn_from(links, weeks.id), rows_noun=counted)
    return weekly_line_chart(
        pd.Series(pd.to_datetime(weeks.data["week"]), name=date_column),
        weeks.data["value"].astype(float).rename(measure), graph_id, drawn_for=drawn_for,
        group=group, taken_by=_taken_by(links, measure))


def _with_caption(chart: Chart, source: ArtifactData, caption: str,
                  links: report.ReportLinks) -> str:
    """`chart`, drawn from the step's table `source`, as a figure with `caption` in place of
    its own."""
    chart = dataclasses.replace(chart, artifact=dataclasses.replace(chart.artifact,
                                                                    caption=caption))
    return figure_drawn_from(chart, source, links)


def forecast_results(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Keep each week's estimate and available interval types in one row, each series led by
    its first week ahead and its forecast drawn."""
    sections = []
    for score in scores_of(inputs):
        ahead = page.escaped_text(str(score["ahead_line"]))
        body = (f"<p>{ahead} Empirical intervals use the selected method's errors on "
                "Validation weeks. Where available, the model's own intervals assume "
                "that its errors follow a normal distribution.</p>"
                f"{table_or_collapsed_html(_with_dated_weeks(_forward_of(score, links)))}")
        headline = _ahead_finding(score, links)
        sections.append(dataclasses.replace(
            _series_section(score, body, links), headline=headline,
            graph=_forecast_figure(score, links, headline)))
    return sections + [part.section() for part in script_parts(links, FORECAST)]


def _forward_of(score: dict[str, object], links: report.ReportLinks) -> ArtifactData:
    """A series' forward weeks, from its scores."""
    return links.artifacts[artifact_id_of(FORWARD_PREFIX, str(score["measure"]),
                                          str(score["series"]))]


def _forecast_figure(score: dict[str, object], links: report.ReportLinks,
                     headline: report_claims.NumberClaim | None = None) -> str:
    """A series' weeks so far and its forecast with its 80% and 95% bands, saying how many
    Confirmation weeks fell inside each; with `headline`, its caption states the first week
    ahead's number and interval."""
    measure, series = str(score["measure"]), str(score["series"])
    series_weeks = _series_weeks(score, links).data
    history = pd.Series(series_weeks["value"].to_numpy(dtype=float),
                        index=pd.DatetimeIndex(pd.to_datetime(series_weeks["week"])),
                        name=measure)
    forward = _forward_of(score, links)
    chart = forecast_chart(history, _forecast_of(score, links),
                           artifact_id_of("graph:forecast", measure, series),
                           drawn_for=drawn_from(links, forward.id),
                           taken_by=_taken_by(links, measure))
    if headline is None:
        return figure_drawn_from(chart, forward, links)
    stated = report_claims.estimate_text(headline.number, headline.interval, headline.unit,
                                         level=headline.level)
    caption = f"{chart.artifact.caption} The first week ahead is expected at {stated}."
    return _with_caption(chart, forward, caption, links)


def _forecast_of(score: dict[str, object], links: report.ReportLinks) -> Forecast:
    """A series' `Forecast` as forecast saved it: its scores, the methods it compared and its
    forward weeks, read back from the three Artifacts it wrote."""
    measure, series = str(score["measure"]), str(score["series"])
    methods = links.artifacts[artifact_id_of(METHODS_PREFIX, measure, series)].data
    forward = _forward_of(score, links).data
    return Forecast(
        measure=measure, kept=str(score["kept"]),
        methods=methods.drop(columns="kept").set_index("method"),
        confirmation_mae=_number_of(score["confirmation_mae"]),
        confirmation_mase=_number_of(score["confirmation_mase"]),
        held_out_weeks=int(score["held_out_weeks"]),
        coverage={level: int(score[f"inside_{level}"]) for level in LEVELS},
        forward=forward.drop(columns="week").set_index(
            pd.DatetimeIndex(pd.to_datetime(forward["week"]))),
        warnings=tuple(score["warnings"]),
        lines=(str(score["choice_line"]), str(score["confirmation_line"]),
               str(score["ahead_line"])))


def _number_of(saved: object) -> float:
    """A number as an Artifact's JSON saved it, NaN where it was missing or endless."""
    if saved is None:
        return math.nan
    return float(saved)


def confirmation(inputs: StepInputs, links: report.ReportLinks) -> list[Section]:
    """Show the independent check for the selected method alone."""
    guide = report.available_guide_links(("mase",), links)
    parts = []
    for score in scores_of(inputs):
        line = page.escaped_text(str(score["confirmation_line"]))
        body = (f"<p>{line} This count checks the empirical interval calibrated using "
                "errors on Validation weeks.</p><p>MAE is the mean size of the misses "
                "in the measure's units. MASE divides this MAE by seasonal naive's "
                "MAE over all the weeks before Confirmation, so seasonal naive's own MASE "
                f"on the Validation weeks need not be 1. {guide}</p>"
                "<p>The graph below is of the Validation weeks, where the methods were "
                "compared, so it doesn't show the MAE above. On the Confirmation weeks only "
                f"the method kept, {page.escaped_text(str(score['kept']))}, was scored.</p>")
        parts.append(dataclasses.replace(_series_part(score, body, links),
                                         graph=_methods_figure(score, links)))
    return report_shared_topics.confirmation(parts)


def _methods_figure(score: dict[str, object], links: report.ReportLinks) -> str:
    """A series' methods' scores on the Validation weeks, the kept one marked: what chose
    the method the Confirmation weeks then checked."""
    measure, series = str(score["measure"]), str(score["series"])
    methods = links.artifacts[artifact_id_of(METHODS_PREFIX, measure, series)]
    chart = method_scores_chart(methods.data, str(score["kept"]), measure,
                                artifact_id_of("graph:forecast-method-scores", measure, series),
                                drawn_for=drawn_from(links, methods.id))
    return figure_drawn_from(chart, methods, links)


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
