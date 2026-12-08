"""The Chart contract: every graph a Report shows carries a title, both axis titles (with the
Target's units where it draws a Target), a legend where it shows two series or more, and a
Source line, under the graph and in its SVG's `<desc>` (`charts_distributions.Chart`,
`report.add_figure`).

The tests build every fixed graph the four Workflows' Reports draw, each from the chart
function its Report calls, and every kind of the Graph menu, each as `graph_menu` draws it for
a Graph request, on synthetic data, and check each SVG with `contract_problems_of`;
`report_contract_problems_in` reads a whole Report the same way, and each Workflow's Report
test runs it on its example run. A planted chart with no Source line, no axis title, or two
series and no legend fails the check, and `report.add_figure` refuses the first and last.
"""

from __future__ import annotations

import dataclasses
import html
import re
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable

import numpy as np
import pytest

from eda_helper import charts_distributions as charts
from eda_helper import charts_findings, graph_menu, page, report
from eda_helper.associations import association_matrix
from eda_helper.cache import histogram_of
from eda_helper.records import GRAPH_REQUEST, SourceLine, source_line_text
from test_charts_distributions import association_columns, coded, skewed
from test_charts_findings import (
    FINDINGS,
    causal_graph,
    effects_table,
    i_mr,
    model_tables,
    periods_found,
    predictor_effects,
    repaired_calibration,
    segment_table,
    undirected_graph,
)
from test_charts_models import MODEL, MODEL_GRAPHS
from test_graph_menu import KINDS, a_request, chart_of_kind

DRAWN_FOR = charts.DrawnFor(run="run-explore-orders-2", datasets=["clean-orders-3"],
                            made_by="distributions", units={"minutes": "minutes"}, level=0.95)
# A diagram has an axis title across only. Nothing is measured up its side.
DIAGRAMS = ("causal-graph", "undirected-graph")
SVG_NAMESPACE = "{http://www.w3.org/2000/svg}"


# --- Reading a graph for the contract -------------------------------------------------------


def _tag_of(element: ElementTree.Element) -> str:
    return element.tag.removeprefix(SVG_NAMESPACE)


def svg_problems_of(svg: str, source_line: str, series: int | None) -> list[str]:
    """Where the graph `svg` breaks the contract: no `<title>` first, no `<desc>` after it
    equal to `source_line`, fewer than two axis titles (one for a diagram), or, where
    `series` is two or more, no legend."""
    tree = ElementTree.fromstring(svg)
    kinds = tree.get("class", "").split()
    problems = []
    children = list(tree)
    if not children or _tag_of(children[0]) != "title" or not (children[0].text or "").strip():
        problems.append("no <title> first")
    if len(children) < 2 or _tag_of(children[1]) != "desc":
        problems.append("no <desc> after its <title>")
    elif (children[1].text or "") != source_line or not source_line.startswith("Source: "):
        problems.append(f"its <desc> isn't its Source line: {children[1].text!r}")
    axis_titles = [element for element in tree.iter()
                   if "axis-title" in element.get("class", "").split()
                   and "".join(element.itertext()).strip()]
    wanted = 2
    if any(kind in DIAGRAMS for kind in kinds):
        wanted = 1
    if len(axis_titles) < wanted:
        problems.append(f"{len(axis_titles)} axis titles, not {wanted}")
    has_legend = any("legend" in element.get("class", "").split() for element in tree.iter())
    if series is not None and series >= 2 and not has_legend:
        problems.append(f"{series} series and no legend")
    return problems


def contract_problems_of(chart: charts.Chart) -> list[str]:
    """Where `chart` breaks the contract, read from its SVG and its record."""
    problems = svg_problems_of(chart.artifact.svg, chart.source_line, len(chart.series))
    if len(chart.series) >= 2 and not chart.legend:
        problems.append("two series or more and an empty legend")
    if not chart.x_title or (not chart.y_title and not _is_diagram(chart)):
        problems.append("an axis with no title")
    return problems


def _is_diagram(chart: charts.Chart) -> bool:
    kinds = ElementTree.fromstring(chart.artifact.svg).get("class", "").split()
    return any(kind in DIAGRAMS for kind in kinds)


FIGURE = re.compile(r'<figure class="figure">(<svg\b.*?</svg>)<figcaption.*?'
                    r'<span class="figure-source">(.*?)</span></figcaption>', re.DOTALL)


def report_contract_problems_in(text: str) -> list[str]:
    """Where any figure of the Report `text` breaks the contract: each graph's SVG read as
    `svg_problems_of` reads it, its `<desc>` held to the Source line under it. A Report shows
    no series count, so `contract_problems_of` holds the legend on each chart."""
    problems = []
    figures = text.count('<figure class="figure">')
    found = FIGURE.findall(text)
    if len(found) != figures:
        problems.append(f"{figures - len(found)} figures with no Source line under the graph")
    for svg, source in found:
        for problem in svg_problems_of(svg, html.unescape(source), None):
            title = re.search(r"<title>(.*?)</title>", svg)
            problems.append(f"{title.group(1) if title else svg[:60]}: {problem}")
    return problems


# --- Every fixed graph of the four Workflows' Reports ----------------------------------------


def _histogram() -> charts.Chart:
    values = skewed(2_000, seed=3)
    values[:40] = np.nan
    return charts.histogram_chart_of(histogram_of(values), len(values), "minutes",
                                     "graph:histogram-minutes", drawn_for=DRAWN_FOR)


def _date_histogram() -> charts.Chart:
    values = np.arange(400, dtype=float)
    return charts.histogram_chart_of(histogram_of(values), 410, "order_date",
                                     "graph:histogram-order_date", drawn_for=DRAWN_FOR,
                                     x_title="days since 2024-01-01")


def _levels() -> charts.Chart:
    levels = ["north", "south", "harbour"]
    return charts.level_counts_chart(coded(levels, [300, 200, 100], seed=2), levels, "site",
                                     "graph:levels-site", drawn_for=DRAWN_FOR)


def _levels_of_counts() -> charts.Chart:
    return charts.level_counts_chart_of_counts([300, 200, 100], ["north", "south", "harbour"],
                                               7, "site", "graph:levels-1",
                                               drawn_for=DRAWN_FOR)


def _associations() -> charts.Chart:
    matrix = association_matrix(association_columns(seed=29), seed=7, level=0.95)
    return charts.association_heatmap_chart(matrix, "graph:associations", drawn_for=DRAWN_FOR)


def _segment_gaps() -> charts.Chart:
    return charts_findings.segment_gaps_chart(segment_table(), ["median_error", "p90_error"],
                                              "minutes", "graph:segment-gaps",
                                              drawn_for=DRAWN_FOR)


def _model_errors() -> charts.Chart:
    return charts_findings.model_errors_chart(model_tables(), "baseline", "minutes",
                                              "graph:model-errors", drawn_for=DRAWN_FOR)


def _effects() -> charts.Chart:
    return charts_findings.effects_chart(effects_table(), "minutes", "minutes",
                                         "graph:effects-minutes", drawn_for=DRAWN_FOR)


def _effect_sizes() -> charts.Chart:
    names, effects = predictor_effects()
    return charts_findings.effect_sizes_chart(names, effects, "minutes",
                                              "graph:effect-sizes-minutes",
                                              drawn_for=DRAWN_FOR)


def _control() -> charts.Chart:
    return charts_findings.control_chart(i_mr(["western_electric_2"]), "minutes",
                                         "graph:control-chart-minutes", drawn_for=DRAWN_FOR)


def _timeline() -> charts.Chart:
    table, periods = periods_found()
    return charts_findings.period_timeline_chart(table, periods, "graph:period-timeline",
                                                 drawn_for=DRAWN_FOR)


def _distances() -> charts.Chart:
    table, periods = periods_found()
    return charts_findings.distance_heatmap_chart(table, periods, "graph:distances",
                                                  drawn_for=DRAWN_FOR)


def _causal_graph() -> charts.Chart:
    return charts_findings.causal_graph_chart(causal_graph(), FINDINGS,
                                              "graph:causal-graph-2", drawn_for=DRAWN_FOR)


def _undirected_graph() -> charts.Chart:
    return undirected_graph(drawn_for=DRAWN_FOR)


def _repaired_calibration() -> charts.Chart:
    return repaired_calibration(drawn_for=DRAWN_FOR)


FINDING_GRAPHS: dict[str, Callable[[], charts.Chart]] = {
    "explore and describe: the undirected graph": _undirected_graph,
    "explore: calibration before and after repair": _repaired_calibration,
}


# Each fixed graph a Workflow's Report draws, by the chart function its Report calls.
FIXED_GRAPHS: dict[str, Callable[[], charts.Chart]] = {
    "prepare and explore: a histogram": _histogram,
    "prepare: a date's histogram": _date_histogram,
    "explore: a category's levels": _levels,
    "prepare: a category's levels from counts": _levels_of_counts,
    "explore: the associations": _associations,
    "explore and periods: the Segments' gaps": _segment_gaps,
    "explore: each model's misses": _model_errors,
    "effects: each Node's effect": _effects,
    "explore: the effect sizes": _effect_sizes,
    "explore and periods: a control chart": _control,
    "periods: the timeline": _timeline,
    "periods: the distance heatmap": _distances,
    "effects: the Causal graph": _causal_graph,
    **MODEL_GRAPHS,
    **FINDING_GRAPHS,
}


@pytest.mark.parametrize("name", FIXED_GRAPHS)
def test_every_fixed_graph_keeps_the_chart_contract(name: str) -> None:
    assert contract_problems_of(FIXED_GRAPHS[name]()) == []


@pytest.mark.parametrize("name", FIXED_GRAPHS)
def test_every_fixed_graph_s_title_is_y_by_x(name: str) -> None:
    title = FIXED_GRAPHS[name]().artifact.title
    assert " by " in title, title


@pytest.mark.parametrize("name", FIXED_GRAPHS)
def test_every_fixed_graph_s_source_line_names_where_it_came_from(name: str) -> None:
    chart = FIXED_GRAPHS[name]()
    for part in ("Source: run-explore-orders-2; data: clean-orders-3", "; columns: ",
                 "drawn by the distributions step", f"Artifact {chart.artifact.id}."):
        assert part in chart.source_line, part


@pytest.mark.parametrize("name", [*MODEL_GRAPHS, *FINDING_GRAPHS])
def test_new_fixed_graphs_have_a_source_line_under_them_and_keep_the_palette(
        name: str) -> None:
    chart = FIXED_GRAPHS[name]()
    figure = report.add_figure(chart, links())
    assert report_contract_problems_in(figure) == []
    source_line = page.escaped_text(chart.source_line)
    assert f'<span class="figure-source">{source_line}</span>' in figure
    document = page.page("Fixed graphs", figure, "".join(chart.css), [])
    assert page.problems_in_page(document) == []


# --- Every kind of the Graph menu ------------------------------------------------------------


MENU_KINDS = (*KINDS, "model_curve")


def requested_chart(name: str) -> charts.Chart:
    """Draw a Graph request, giving the model curve its fitted prediction record."""
    if name != "model_curve":
        return chart_of_kind(name)
    request = graph_menu.request_of(a_request(kind=name, y="delivery", x=MODEL.predictor,
                                             model="ols", parts=["validation"]))
    curve = dataclasses.replace(MODEL, model="ols (full)")
    drawing = graph_menu.ModelCurveDrawing(curve=curve, rows_drawn=2_000,
                                          rows_left_out=0, yes_no=False)
    drawn_for = dataclasses.replace(DRAWN_FOR, made_by=GRAPH_REQUEST,
                                    units={"delivery": "days"})
    return graph_menu.graph_chart(request, drawing, drawn_for=drawn_for, seed=0)


@pytest.mark.parametrize("name", MENU_KINDS)
def test_every_kind_of_the_graph_menu_keeps_the_chart_contract(name: str) -> None:
    assert contract_problems_of(requested_chart(name)) == []


def test_every_kind_the_graph_menu_holds_is_held_to_the_chart_contract() -> None:
    assert sorted(kind.name for kind in graph_menu.MENU) == sorted(MENU_KINDS)


@pytest.mark.parametrize("name", MENU_KINDS)
def test_every_kind_of_the_graph_menu_s_title_is_y_by_x(name: str) -> None:
    title = requested_chart(name).artifact.title
    assert " by " in title, title


@pytest.mark.parametrize("name", MENU_KINDS)
def test_every_kind_of_the_graph_menu_s_source_line_names_the_graph_request(name: str) -> None:
    chart = requested_chart(name)
    for part in ("Source: run-explore-orders-2; data: clean-orders-3", "; columns: ",
                 "drawn for your Graph request", f"Artifact {chart.artifact.id}."):
        assert part in chart.source_line, part


def test_a_grouped_kind_of_the_graph_menu_keeps_the_chart_contract_with_its_legend() -> None:
    chart = chart_of_kind("weekly_line", group="site")

    assert len(chart.series) >= 2
    assert contract_problems_of(chart) == []


def test_the_causal_graph_s_source_line_names_the_graph_with_the_data() -> None:
    chart = FIXED_GRAPHS["effects: the Causal graph"]()
    assert "data: clean-orders-3, causal-graph-2; " in chart.source_line
    assert "drawn from 0 rows; none left out" in chart.source_line


def test_the_undirected_diagram_names_its_columns_and_training_sample() -> None:
    chart = _undirected_graph()
    tree = ElementTree.fromstring(chart.artifact.svg)
    titles = [element for element in tree.iter()
              if "axis-title" in element.get("class", "").split()]
    assert len(titles) == 1
    assert chart.y_title == ""
    assert "columns: speed, queue, distance, load" in chart.source_line
    assert ("drawn from 200,000 rows; 50,000 left out (outside the rows used for the fit)"
            in chart.source_line)


def test_before_and_after_calibration_counts_the_same_validation_rows_once() -> None:
    chart = _repaired_calibration()
    assert chart.x_title == "chance of a yes"
    assert chart.y_title == "share of yes"
    assert "columns: actual_share, predicted_share" in chart.source_line
    assert "drawn from 40 rows; none left out" in chart.source_line


def test_a_histogram_s_source_line_counts_the_rows_drawn_and_left_out() -> None:
    expected = source_line_text(SourceLine(
        run="run-explore-orders-2", datasets=["clean-orders-3"], columns=["minutes"],
        rows_drawn=1_960, rows_noun="rows", rows_left_out=40,
        left_out_because="missing minutes", made_by="distributions",
        artifact_id="graph:histogram-minutes"))
    assert _histogram().source_line == expected


def test_a_target_s_axis_title_says_its_units() -> None:
    tree = ElementTree.fromstring(_histogram().artifact.svg)
    titles = ["".join(element.itertext()) for element in tree.iter()
              if "axis-title" in element.get("class", "").split()]
    assert "minutes, in minutes" in titles and "rows" in titles
    assert _histogram().x_title == "minutes, in minutes"


def test_a_graph_drawn_for_a_graph_request_says_so() -> None:
    chart = charts.level_counts_chart_of_counts(
        [3, 2], ["a", "b"], 0, "site", "graph:bar-site",
        drawn_for=dataclasses.replace(DRAWN_FOR, made_by=GRAPH_REQUEST))
    assert "drawn for your Graph request" in chart.source_line


def test_the_distance_heatmap_s_two_kinds_of_boundary_have_a_legend() -> None:
    chart = _distances()
    assert len(chart.series) == 2 and len(chart.legend) == 2
    assert 'class="legend"' in chart.artifact.svg


# --- Planted charts the contract refuses ------------------------------------------------------


def _without_desc(chart: charts.Chart) -> charts.Chart:
    svg = re.sub(r"<desc>.*?</desc>", "", chart.artifact.svg, count=1, flags=re.DOTALL)
    return dataclasses.replace(chart, source_line="",
                               artifact=dataclasses.replace(chart.artifact, svg=svg))


def _without_an_axis_title(chart: charts.Chart) -> charts.Chart:
    svg = re.sub(r'<text class="axis-title"[^>]*>[^<]*</text>', "", chart.artifact.svg,
                 count=1)
    return dataclasses.replace(chart, artifact=dataclasses.replace(chart.artifact, svg=svg))


def _two_series_no_legend(chart: charts.Chart) -> charts.Chart:
    return dataclasses.replace(chart, series=["north", "south"], legend=[])


def test_a_planted_chart_with_no_source_line_fails_the_check() -> None:
    problems = contract_problems_of(_without_desc(_levels()))
    assert any("<desc>" in problem for problem in problems)


def test_a_planted_chart_with_no_axis_title_fails_the_check() -> None:
    problems = contract_problems_of(_without_an_axis_title(_histogram()))
    assert any("axis titles" in problem for problem in problems)


def test_a_planted_chart_with_two_series_and_no_legend_fails_the_check() -> None:
    problems = contract_problems_of(_two_series_no_legend(_histogram()))
    assert any("no legend" in problem for problem in problems)


def links() -> report.ReportLinks:
    return report.ReportLinks(artifacts={}, predictors=[], step_titles={}, guide_titles={},
                              run="run-explore-orders-2", datasets=["clean-orders-3"],
                              units={}, made_by={}, level=0.95)


def test_add_figure_refuses_a_chart_with_no_source_line() -> None:
    with pytest.raises(ValueError, match="Source line"):
        report.add_figure(_without_desc(_levels()), links())


def test_add_figure_refuses_two_series_and_no_legend() -> None:
    with pytest.raises(ValueError, match="legend"):
        report.add_figure(_two_series_no_legend(_histogram()), links())


def test_add_figure_shows_the_source_line_under_the_graph() -> None:
    chart = _levels()
    figure = report.add_figure(chart, links())
    assert report_contract_problems_in(figure) == []
    source = page.escaped_text(chart.source_line)
    assert f'<span class="figure-source">{source}</span>' in figure
    # On its own line under the caption, by the Report's CSS.
    assert ".figure-source{display:block}" in report.REPORT_CSS


def test_a_report_with_a_figure_missing_its_source_line_fails_the_check() -> None:
    figure = report.add_figure(_levels(), links())
    planted = re.sub(r'<span class="figure-source">.*?</span>', "", figure)
    assert report_contract_problems_in(planted) != []


def test_a_figure_whose_desc_differs_from_the_line_under_it_fails_the_check() -> None:
    figure = report.add_figure(_levels(), links())
    planted = figure.replace("<desc>Source: ", "<desc>Source: another run; ", 1)
    assert report_contract_problems_in(planted) != []
