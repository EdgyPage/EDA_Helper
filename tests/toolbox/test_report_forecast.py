"""The forecast Workflow's Report, `eda_helper/report_forecast.py`, written by the runner at the
end of a forecast run, as a person runs one: `go`, which runs every step, then the Report.

The tests read two Reports, each made once for the file: a forecast run of the example Study
(`eh.example_study`), its order values summed and its items averaged week by week, two years
of weeks; and a run of a small synthetic Study of weekly counts that follow no pattern, at nine
sites, under two years of weeks, one series for each of the top seven sites and one for the
other two. Each is held to the scores and tables saved by its steps.

What the Report must do: show each series' forecast with its 80% and 95% intervals and the
model's own beside them, how many held-out Confirmation weeks fell inside the 80% interval, and
the methods compared on Validation; say when seasonal naive was kept, and when the seasonal
methods were left out for want of two years; say a forecast as expected, never certain; link
the Statistics guide's entry for each method it names; and pass every Report check. Its
overview leads with Principal findings, each a number with its interval, and each of its four
Topics draws its essential graph, the one showing its Headline's number (D04, D06, D41).
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import report_checks
from test_report_overview import published_index_problems
from test_report_run import how_this_run_ran_problems
from eda_helper import (forecasting, report, report_claims, report_forecast, steps_forecast,
                        workflows)
from eda_helper.report_overview import Finding
from eda_helper.artifacts import artifact_id_of
from eda_helper.report_evidence import Evidence, EvidenceIndex
from eda_helper.report_publish import publish
from eda_helper.report_topics import TOPICS
from eda_helper.text import number_text
from test_chart_contract import report_contract_problems_in
from test_report_describe import (headlines_not_drawn_in, sections_of,
                                  topic_pages_without_a_figure)
from explore_walks import prepared_example, prepared_study, read_content
from test_steps_forecast import EXAMPLE_MEASURES, Forecasted, forecast_run

# The Statistics guide's entries the Report links, one for each method it names.
GUIDE_ENTRIES = ["seasonal-naive", "ets", "arima", "stl", "mase", "rolling-origin"]
# A forecast said as certain, where a Report says what is expected.
CERTAIN = re.compile(r"\bwill\b", re.IGNORECASE)
# What a planning record's name looks like, which nothing that ships names.
PLANNING_RECORD = re.compile(r"\b(?:D\d{2}|v0\db-\d+|v1b-\d+)\b|\bticket\b|work computer",
                             re.IGNORECASE)
# The synthetic Study's sites, by how many of its orders each takes: past eight levels, the
# top seven get a series each and the last two one "Other" series.
SITE_SHARES = {"north": 20, "south": 18, "east": 16, "west": 14, "central": 12,
               "harbour": 10, "valley": 8, "ridge": 1, "coast": 1}
NOISY_DAYS = 700
NOISY_ROWS = 12_000


def shown_text(text: str) -> str:
    """The text the Report shows outside its Methods appendix, its spaces made single."""
    return re.sub(r"\s+", " ", html.unescape(report_checks.text_outside_methods_of(text)))


def noisy_orders(seed: int = 5) -> pd.DataFrame:
    """Orders over 100 weeks at nine sites, each day's orders drawn alike all year: weekly
    counts that follow no pattern, with under two years to see a year's shape in."""
    rng = np.random.default_rng(seed)
    sites = rng.choice(list(SITE_SHARES), NOISY_ROWS,
                       p=np.array(list(SITE_SHARES.values())) / sum(SITE_SHARES.values()))
    day_numbers = rng.integers(0, NOISY_DAYS, NOISY_ROWS)
    day_numbers[:2] = [0, NOISY_DAYS - 1]
    days = pd.Timestamp("2024-01-01") + pd.to_timedelta(day_numbers, "D")
    return pd.DataFrame({
        "order_id": [f"o{number}" for number in range(NOISY_ROWS)],
        "order_date": days.strftime("%Y-%m-%d"), "site": sites,
        "order_value": np.round(rng.normal(50, 10, NOISY_ROWS), 2)})


@pytest.fixture(scope="module")
def example(tmp_path_factory: pytest.TempPathFactory) -> Forecasted:
    folder = prepared_example(tmp_path_factory, tmp_path_factory.mktemp("example") / "study")
    return forecast_run(folder, "weekly", {"date": "order_date", "measures": EXAMPLE_MEASURES},
                        report_forecast.forecast_report)


@pytest.fixture(scope="module")
def noisy(tmp_path_factory: pytest.TempPathFactory) -> Forecasted:
    folder = prepared_study(tmp_path_factory.mktemp("noisy") / "study",
                            {"orders.csv": noisy_orders()})
    return forecast_run(folder, "by-site", {
        "date": "order_date", "measures": [{"measure": "order_value", "how": "count"}],
        "group": "site"}, report_forecast.forecast_report)


def report_text(forecasted: Forecasted) -> str:
    return report_checks.published_text(forecasted.run_folder)


def topic(run: Forecasted, key: str) -> str:
    return report_checks.topic_path(run.run_folder, key).read_text(encoding="utf-8")


def series_tables(run: Forecasted, prefix: str
                  ) -> Iterator[tuple[dict[str, object], pd.DataFrame]]:
    """Pair saved scores with their own table, without fitting another model."""
    tables = {item.id: item.data for step in run.inputs.earlier.values()
              for item in step.artifacts}
    for score in steps_forecast.scores_of(run.inputs):
        yield score, tables[artifact_id_of(prefix, score["measure"], score["series"])]


def test_forecast_publishes_topics(example: Forecasted) -> None:
    assert isinstance(report_forecast.forecast_report(example.inputs), report.ReportPlan)
    assert report_checks.report_path(example.run_folder).name == "overview.html"
    history = shown_text(topic(example, "temporal_structure"))
    assert "order_date" in history
    for measure in EXAMPLE_MEASURES:
        assert measure["measure"] in history


def test_missing_group_score_refuses_incomplete_routes(noisy: Forecasted) -> None:
    inputs = noisy.inputs
    forecasts = inputs.earlier["forecasts"]
    missing = next(item for item in forecasts.artifacts
                   if item.id.startswith(steps_forecast.SCORES_PREFIX))
    partial = replace(forecasts, artifacts=[item for item in forecasts.artifacts
                                            if item is not missing])
    with pytest.raises(ValueError, match="Missing Forecast scores"):
        report_forecast.forecast_report(
            replace(inputs, earlier={**inputs.earlier, "forecasts": partial}))


def test_both_routes_reach_each_leading_series_once(noisy: Forecasted) -> None:
    # The overview leads with at most MOST_FINDINGS of noisy's 8 series; each it leads with
    # is reached once by its measure and once by its group, both to the same section.
    overview = report_checks.report_path(noisy.run_folder).read_text(encoding="utf-8")
    links = [(report_checks.text_of(a), a.attributes["href"])
             for a in report_checks.elements_of(report_checks.tree_of(overview))
             if a.tag == "a" and "forecast_results.html#" in a.attributes.get("href", "")]
    destinations = set()
    for score in steps_forecast.scores_of(noisy.inputs)[:report_claims.MOST_FINDINGS]:
        measure, group = score["measure"], score["series"]
        (by_measure,) = [href for label, href in links if label == f"{measure} · {group}"]
        (by_group,) = [href for label, href in links if label == f"{group} · {measure}"]
        assert by_measure == by_group
        destinations.add(by_group)
    assert len(destinations) == report_claims.MOST_FINDINGS


def test_second_page_finding_carries_its_linked_evidence(noisy: Forecasted,
                                                        tmp_path: Path) -> None:
    inputs = noisy.inputs
    plan = report_forecast.forecast_report(inputs)
    first, second, *_ = steps_forecast.scores_of(inputs)
    first_id = artifact_id_of(steps_forecast.FORWARD_PREFIX, first["measure"], first["series"])
    tables = plan.links.artifacts
    tables[first_id] = replace(tables[first_id], caption="Orders " * 150_000)
    content = read_content(noisy.run_folder)
    content["report"].update(preferred_page_mib=1, warning_page_mib=2,
                             topics=["forecast_results"])
    overview = publish(tmp_path, inputs, plan, workflows.FORECAST.topics,
                       content, rebuilt=False)
    folder, = tmp_path.glob("report-*")
    manifest = json.loads((folder / "publication.json").read_text(encoding="utf-8"))
    index = EvidenceIndex([Evidence(**item) for item in manifest["evidence"]])
    finding = plan.findings[1].evidence
    destination = f"forecast_results-2.html#{finding.split('#')[1]}"
    # Principal finding, measure route and group route.
    assert overview.read_text(encoding="utf-8").count(destination) == 3
    files = index.files([finding])
    assert "forecast_results-2.html" in files
    for prefix in (steps_forecast.FORWARD_PREFIX, steps_forecast.SCORES_PREFIX):
        key = artifact_id_of(prefix, second["measure"], second["series"])
        assert set(index.files([key])) <= set(files)
    assert set(index.files([first_id])).isdisjoint(files)


# --- Each series' forecast --------------------------------------------------------------------


def test_the_example_report_passes_every_report_check(example: Forecasted) -> None:
    report_file = report_checks.report_path(example.run_folder)
    assert report_checks.problems_in_report(report_file, is_effects=False) == []
    assert report_contract_problems_in(report_text(example)) == []


@pytest.mark.parametrize("fixture", ["example", "noisy"])
def test_each_week_shows_its_estimate_and_both_sets_of_intervals(
        fixture: str, request: pytest.FixtureRequest) -> None:
    run = request.getfixturevalue(fixture)
    text = topic(run, "forecast_results")
    shown = shown_text(text)
    rows = [[report_checks.text_of(cell).strip() for cell in report_checks.elements_of(row)
             if cell.tag == "td"]
            for row in report_checks.elements_of(report_checks.tree_of(text))
            if row.tag == "tr"]
    for score, table in series_tables(run, steps_forecast.FORWARD_PREFIX):
        assert score["ahead_line"] in shown
        assert len(table) == run.section["horizon"]
        for _, week in table.iterrows():
            expected = [f"{week['week']:%Y-%m-%d}"]
            expected.extend(number_text(week[key]) for key in
                            forecasting.INTERVAL_COLUMNS + forecasting.MODEL_COLUMNS
                            if pd.notna(week[key]))
            assert expected in [[value for value in row if value] for row in rows], (
                score["series"], expected)


def test_each_series_says_its_coverage_on_the_held_out_weeks(example: Forecasted) -> None:
    shown = shown_text(topic(example, "confirmation"))
    assert "empirical interval" in shown
    assert "Validation" in shown
    assert '#guide-mase"' in topic(example, "confirmation")
    for score in steps_forecast.scores_of(example.inputs):
        assert score["confirmation_line"] in shown
        assert (f"{score['inside_80']} of {score['held_out_weeks']} held-out weeks fell "
                "inside the 80% interval") in shown
        assert score["confirmation_line"] not in shown_text(topic(example, "model_selection"))


def test_each_series_shows_the_methods_compared_with_their_scores(example: Forecasted) -> None:
    shown = shown_text(topic(example, "model_selection"))
    assert "Validation" in shown
    for score, methods in series_tables(example, steps_forecast.METHODS_PREFIX):
        assert set(methods["method"]) <= set(forecasting.METHODS)
        assert forecasting.SEASONAL_NAIVE in set(methods["method"])
        for _, scores in methods.iterrows():
            assert scores["method"] in shown
            assert number_text(scores["mae"]) in shown
            assert number_text(scores["mase"]) in shown
        assert score["choice_line"] in shown


def test_a_forecast_is_said_as_expected_never_certain(example: Forecasted) -> None:
    shown = shown_text(report_text(example))
    assert "expected between" in shown
    assert CERTAIN.findall(shown) == []


def test_the_report_links_the_guide_entry_of_each_method(example: Forecasted) -> None:
    text = report_text(example)
    for entry in GUIDE_ENTRIES:
        assert f'#guide-{entry}"' in text, entry


def test_the_report_names_no_planning_record(example: Forecasted) -> None:
    assert PLANNING_RECORD.findall(shown_text(report_text(example))) == []


# --- Series by level, seasonal naive kept, under two years ------------------------------------


def test_a_grouping_column_shows_the_top_seven_levels_and_the_rest_as_other(
        noisy: Forecasted) -> None:
    shown = shown_text(report_text(noisy))
    for site in list(SITE_SHARES)[:7]:
        assert site in shown
    assert "Other (2 levels)" in shown
    assert len(steps_forecast.scores_of(noisy.inputs)) == 8


def test_the_report_says_when_seasonal_naive_was_kept(noisy: Forecasted) -> None:
    shown = shown_text(report_text(noisy))
    expected = steps_forecast.scores_of(noisy.inputs)
    assert any(score["kept"] == forecasting.SEASONAL_NAIVE for score in expected)
    for score in expected:
        assert score["choice_line"] in shown
        assert score["confirmation_line"] in shown


def test_under_two_years_the_report_says_the_seasonal_methods_were_left_out(
        noisy: Forecasted) -> None:
    shown = shown_text(report_text(noisy))
    assert "STL was left out" in shown
    assert all(forecasting.STL not in set(methods["method"])
               for _, methods in series_tables(noisy, steps_forecast.METHODS_PREFIX))


def test_the_noisy_report_passes_every_report_check(noisy: Forecasted) -> None:
    report_file = report_checks.report_path(noisy.run_folder)
    assert report_checks.problems_in_report(report_file, is_effects=False) == []
    assert report_contract_problems_in(report_text(noisy)) == []


# --- Principal findings, Headlines and each Topic's essential graph ---------------------------

# A Citation chip's preview, whose figure the page holds but doesn't show.
PREVIEW = re.compile(r"<template\b.*?</template>", re.DOTALL)


def shown_words(page_html: str) -> str:
    """The words the page `page_html` shows, its spaces made one."""
    return " ".join(report_checks.text_of(report_checks.tree_of(page_html)).split())


def test_every_principal_finding_is_a_number_claim(example: Forecasted) -> None:
    # Each finding goes through the one shared type: its number, its interval, how sure it is
    # and where its detail is, in report_claims' words; none is written by forecast itself.
    plan = report_forecast.forecast_report(example.inputs)
    assert plan.findings
    for finding in plan.findings:
        assert isinstance(finding, Finding), finding
        assert finding.text == report_claims.finding_text(finding)


@pytest.mark.parametrize("fixture", ["example", "noisy"])
def test_the_overview_leads_with_its_principal_findings(
        fixture: str, request: pytest.FixtureRequest) -> None:
    # Each series' forecast comes with its interval, so a forecast run always has a finding to
    # state: noisy's eight series give it more than the most an overview shows.
    run = request.getfixturevalue(fixture)
    overview = report_checks.report_path(run.run_folder).read_text(encoding="utf-8")
    assert report_checks.principal_findings_problems_in(overview) == []
    assert report_claims.NO_FINDINGS not in shown_words(overview)


@pytest.mark.parametrize("fixture", ["example", "noisy"])
def test_each_topic_draws_its_essential_graph(
        fixture: str, request: pytest.FixtureRequest) -> None:
    # All four forecast Topics drew no graph: each now draws one of its own, none saying it has
    # nothing to draw, but for one that says why it draws none (`Topic.no_graph`).
    run = request.getfixturevalue(fixture)
    report_file = report_checks.report_path(run.run_folder)
    assert topic_pages_without_a_figure(report_file, workflows.FORECAST) == []
    for item in workflows.FORECAST.topics:
        if not TOPICS[item.key].no_graph:
            assert "<figure" in PREVIEW.sub("", topic(run, item.key)), item.key


def test_each_series_forecast_opens_with_a_headline_its_graph_draws(
        example: Forecasted) -> None:
    plan = report_forecast.forecast_report(example.inputs)
    results = report_forecast.forecast_results(example.inputs, plan.links)
    assert results
    assert all(section.headline is not None for section in results), [
        section.key for section in results if section.headline is None]
    assert headlines_not_drawn_in(sections_of(workflows.FORECAST, example.inputs,
                                              plan.links)) == []


# --- The words and the confirmation graph (report-readability build 15) ----------------------


@pytest.mark.parametrize("fixture", ["example", "noisy"])
def test_the_overview_s_level_line_agrees_with_every_interval_it_states(
        fixture: str, request: pytest.FixtureRequest) -> None:
    # 10's reader, F1: "Every interval here is a 95% interval" above findings each with its
    # 80% interval.
    run = request.getfixturevalue(fixture)
    shown = shown_words(report_checks.report_path(run.run_folder).read_text(encoding="utf-8"))
    stated = set(re.findall(r"(\d+)% interval", shown))
    for level in re.findall(r"Every interval here is an? (\d+)% interval", shown):
        assert stated == {level}, stated


def test_a_weekly_graph_of_sums_is_never_called_a_mean(example: Forecasted) -> None:
    # 10's reader, F2: order_value is each week's sum, its graphs titled "Mean order_value by
    # week of order_date", their How we know "each point the mean of its week's rows".
    summed = next(measure["measure"] for measure in EXAMPLE_MEASURES
                  if measure["how"] == "sum")
    for key in ("temporal_structure", "model_selection"):
        shown = shown_words(topic(example, key)).lower()
        assert f"mean {summed}" not in shown, key


def test_the_ahead_line_states_the_interval_its_headline_does(example: Forecasted) -> None:
    # 10's reader, F14: the Headline's "20 (80% interval 14 to 26)" over "expected between
    # 14.13 and 25.87 (80%)", the same interval at two precisions.
    # The overview's findings are the first weeks ahead of the series, in forecast's order.
    plan = report_forecast.forecast_report(example.inputs)
    assert plan.findings
    for finding, score in zip(plan.findings, steps_forecast.scores_of(example.inputs),
                              strict=False):
        low, high = re.search(r"\d+% interval (\S+) to ([^\s)]+)", finding.text).groups()
        for end in (low, high):
            assert re.search(rf"(?<![\d.,]){re.escape(end)}(?![.,]?\d)",
                             str(score["ahead_line"])), (end, score["ahead_line"])


@pytest.mark.parametrize("fixture", ["example", "noisy"])
def test_the_confirmation_topic_draws_the_methods_scores_not_the_forecast_again(
        fixture: str, request: pytest.FixtureRequest) -> None:
    # 10's reader, F11: the Confirmation page drew the same forward forecast as Forecasts.
    run = request.getfixturevalue(fixture)
    checked = topic(run, "confirmation")
    assert "graph:forecast-checked" not in checked
    for score in steps_forecast.scores_of(run.inputs):
        assert str(score["kept"]) in shown_words(checked)
    graph_ids = re.compile(r'id="caption-(graph:[^"]+)"')
    forecasts = set(graph_ids.findall(topic(run, "forecast_results")))
    drawn = set(graph_ids.findall(checked))
    assert drawn and not drawn & forecasts, drawn
    # 0.6's ticket 30: three readers nearly took the graph's MAE for the Confirmation weeks'.
    assert "The graph below is of the Validation weeks" in shown_words(checked)


def test_the_index_lists_every_topic_filled_or_with_its_reason(example: Forecasted) -> None:
    """D11: forecast's small walk publishes an index listing every Topic, each linking its page
    or saying why this run didn't fill it and what would, naming the Workflow that fills a
    Topic forecast never does."""
    entry = report_checks.report_path(example.run_folder)
    assert published_index_problems(entry, "forecast") == []


def test_the_report_shows_how_this_run_ran(example: Forecasted) -> None:
    """D12: forecast's small walk publishes "How this run ran", its numbers the Run
    summary's."""
    assert how_this_run_ran_problems(example.run_folder, "forecast") == []


# --- 0.6's beginner reader, stops 10 and 11 ---------------------------------------------------


def test_the_overview_says_how_many_series_it_shows_and_where_the_rest_are(
        noisy: Forecasted, example: Forecasted) -> None:
    scores = steps_forecast.scores_of(noisy.inputs)
    left_out = scores[report_claims.MOST_FINDINGS:]
    assert len(left_out) == 3
    overview = shown_text(report_checks.report_path(noisy.run_folder).read_text(
        encoding="utf-8"))
    (said,) = re.findall(r"These are the first 5 of (\d+) series forecast\. (.*?)\.",
                         overview)
    assert said[0] == str(len(scores))
    for score in left_out:
        assert str(score["series"]) in said[1]
    assert said[1].endswith(f'in "{TOPICS["forecast_results"].name}"')
    if len(steps_forecast.scores_of(example.inputs)) <= report_claims.MOST_FINDINGS:
        assert report_forecast.forecast_report(example.inputs).findings_left_out == ""


def test_a_count_of_few_weeks_says_what_it_can_t_show(example: Forecasted) -> None:
    for finding, score in zip(report_forecast.forecast_report(example.inputs).findings,
                              steps_forecast.scores_of(example.inputs), strict=False):
        assert score["held_out_weeks"] < forecasting.FEW_WEEKS
        assert "can't show whether the interval holds its share" in finding.how_sure.reason
