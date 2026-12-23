"""The graphs of a designed experiment, on synthetic data: the main effects plot (the Target's
mean at each level of each Factor, with its interval), the interaction plot (one Factor's
levels across, a line for each level of another), a Pareto of standardized effects (largest
first, each effect kept in the Target's units with its interval), the half-normal plot of an
unreplicated 2-level design with Lenth's pseudo standard error (PSE), and the residuals' Q-Q
plot and residuals against fitted values. Each chart function of `charts_experiment` is drawn
here (`chart_functions_not_drawn`).

Every chart module's graphs, each module's drawn by its test file's `GRAPHS`, are held here to
the chart contract (`contract_problems_of`), to the palette as a figure and to a "y by x"
title: one test each, over the chart modules `tools/test_registry.py` lists."""

from __future__ import annotations

import dataclasses
import itertools
import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import charts_experiment, designs, page
from eda_helper.report_figures import add_figure
from eda_helper.charts_distributions import MOST_POINTS, Chart, DrawnFor
from eda_helper.refusals import Refused
import test_registry
from report_checks import links
from test_chart_contract import (
    chart_function_names_in,
    chart_functions_not_drawn,
    contract_problems_of,
)
from test_charts_distributions import bars_drawn_by_bar_row
from test_charts_place import GRAPHS as PLACE_GRAPHS
from test_charts_quality import GRAPHS as QUALITY_GRAPHS
from test_charts_time import GRAPHS as TIME_GRAPHS

DRAWN_FOR = DrawnFor(run="run-experiment-trials-1", datasets=["clean-trials-1"],
                     made_by="design_effects", units={"yield": "percent"}, level=0.95)
FACTORS = ["temperature", "pressure", "speed"]
CHART_FUNCTIONS = {"main_effects_chart", "interaction_chart", "effects_pareto_chart",
                   "half_normal_chart", "residuals_qq_chart", "residuals_fitted_chart"}


# --- Synthetic data ---------------------------------------------------------------------------


def factorial_rows(replicates: int = 1, seed: int = 1, *, interaction: bool = False
                   ) -> pd.DataFrame:
    """A 2^3 factorial of `replicates` runs per cell: temperature "hi" adds 8 points of yield
    and pressure "hi" 3, speed nothing; with `interaction`, temperature adds its 8 only where
    pressure is "hi"."""
    cells = list(itertools.product(["lo", "hi"], repeat=3))
    rows = pd.DataFrame(cells * replicates, columns=FACTORS)
    hot = (rows["temperature"] == "hi").to_numpy()
    high = (rows["pressure"] == "hi").to_numpy()
    lift = 8.0 * (hot & high) if interaction else 8.0 * hot
    noise = np.random.default_rng(seed).normal(0.0, 0.5, len(rows))
    rows["yield"] = 50.0 + lift + 3.0 * high + noise
    return rows


def design_and_effects(rows: pd.DataFrame
                       ) -> tuple[designs.Design, designs.DesignEffects]:
    design = designs.design_of(rows, FACTORS)
    return design, designs.effects_of(rows, design, "yield", level=DRAWN_FOR.level)


def ab_n_rows(rows: int = 600, seed: int = 4) -> pd.DataFrame:
    """An A/B/n test of a yes/no Target: arm C is late more often."""
    rng = np.random.default_rng(seed)
    arm = rng.choice(["A", "B", "C"], rows)
    late = rng.random(rows) < np.where(arm == "C", 0.45, 0.25)
    return pd.DataFrame({"arm": arm, "late": late})


def unreplicated() -> tuple[pd.DataFrame, designs.Design, designs.DesignEffects]:
    rows = factorial_rows()
    return (rows, *design_and_effects(rows))


def replicated() -> tuple[pd.DataFrame, designs.Design, designs.DesignEffects]:
    rows = factorial_rows(replicates=4, seed=2)
    return (rows, *design_and_effects(rows))


def large_fit(rows: int = 200_000, seed: int = 5) -> designs.DesignEffects:
    """A fit's record over `rows` rows, with normal residuals around fitted values."""
    rng = np.random.default_rng(seed)
    _, _, result = replicated()
    fitted = rng.normal(55.0, 4.0, rows)
    return dataclasses.replace(result, fitted=fitted, residuals=rng.normal(0.0, 1.0, rows))


# --- Every chart of the module, for the contract ----------------------------------------------


def _main_effects() -> Chart:
    rows, design, _ = replicated()
    return charts_experiment.main_effects_chart(rows, design, "yield", "graph:main-effects",
                                                drawn_for=DRAWN_FOR)


def _interaction() -> Chart:
    rows = factorial_rows(replicates=4, seed=3, interaction=True)
    design, _ = design_and_effects(rows)
    return charts_experiment.interaction_chart(rows, design, "yield", "temperature",
                                               "pressure", "graph:interaction",
                                               drawn_for=DRAWN_FOR)


def _pareto_unreplicated() -> Chart:
    return charts_experiment.effects_pareto_chart(
        charts_experiment.term_effects_of(unreplicated()[2]), "graph:effects-pareto",
        drawn_for=DRAWN_FOR)


def _pareto_replicated() -> Chart:
    return charts_experiment.effects_pareto_chart(
        charts_experiment.term_effects_of(replicated()[2]), "graph:effects-pareto",
        drawn_for=DRAWN_FOR)


def _pareto_yes_no() -> Chart:
    rows = ab_n_rows()
    result = designs.effects_of(rows, designs.design_of(rows, ["arm"]), "late")
    return charts_experiment.effects_pareto_chart(
        charts_experiment.term_effects_of(result), "graph:effects-pareto-late",
        drawn_for=DRAWN_FOR)


def _half_normal() -> Chart:
    return charts_experiment.half_normal_chart(
        charts_experiment.term_effects_of(unreplicated()[2]), "graph:half-normal",
        drawn_for=DRAWN_FOR)


def _residuals_qq() -> Chart:
    return charts_experiment.residuals_qq_chart(replicated()[2], "graph:residuals-qq",
                                                drawn_for=DRAWN_FOR)


def _residuals_fitted() -> Chart:
    return charts_experiment.residuals_fitted_chart(replicated()[2], "graph:residuals-fitted",
                                                    drawn_for=DRAWN_FOR)


GRAPHS: dict[str, Callable[[], Chart]] = {
    "the main effects plot": _main_effects,
    "the interaction plot": _interaction,
    "a Pareto of standardized effects, unreplicated": _pareto_unreplicated,
    "a Pareto of standardized effects, replicated": _pareto_replicated,
    "a Pareto of standardized effects, a yes/no Target": _pareto_yes_no,
    "the half-normal plot": _half_normal,
    "the residuals' Q-Q plot": _residuals_qq,
    "residuals against fitted values": _residuals_fitted,
}


def test_the_module_defines_each_graph_of_an_experiment() -> None:
    path = Path(charts_experiment.__file__)
    assert set(chart_function_names_in(path)) >= CHART_FUNCTIONS


@pytest.mark.parametrize("name", GRAPHS)
def test_each_experiment_graph_s_source_line_names_where_it_came_from(name: str) -> None:
    chart = GRAPHS[name]()
    for part in ("Source: run-experiment-trials-1; data: clean-trials-1", "; columns: ",
                 f"Artifact {chart.artifact.id}."):
        assert part in chart.source_line, part


def test_every_chart_function_of_the_module_is_drawn_for_the_contract() -> None:
    assert chart_functions_not_drawn(charts_experiment, list(GRAPHS.values())) == []


# --- Every chart module's graphs, for the contract --------------------------------------------

# Each chart module's graphs, by its name in test_registry.CHART_MODULES, drawn by its test
# file. A chart module joins the tests below by being registered there and its graphs named
# here; the other chart modules' graphs are held to the contract in test_chart_contract.py.
GRAPHS_OF: dict[str, dict[str, Callable[[], Chart]]] = {
    "charts_experiment": GRAPHS, "charts_place": PLACE_GRAPHS,
    "charts_quality": QUALITY_GRAPHS, "charts_time": TIME_GRAPHS,
}
# The chart modules whose graphs test_chart_contract.py holds to the contract instead.
CHART_MODULES_HELD_IN_TEST_CHART_CONTRACT = ("charts_distributions", "charts_findings",
                                             "charts_models", "charts_winner")
# A capability chart's title, "Capability of <column> against its spec limits", is no y by x.
TITLES_NOT_Y_BY_X = ("charts_quality",)


def graphs_of(modules: tuple[str, ...]) -> list[object]:
    """Each graph of each of `modules`, as a case of its module and its name."""
    return [pytest.param(module, name, id=f"{module}: {name}")
            for module in modules if module in GRAPHS_OF for name in GRAPHS_OF[module]]


def test_each_registered_chart_module_is_named_here_or_in_test_chart_contract() -> None:
    held = {*GRAPHS_OF, *CHART_MODULES_HELD_IN_TEST_CHART_CONTRACT}
    assert sorted(set(test_registry.CHART_MODULES) - held) == []


@pytest.mark.parametrize(("module", "name"), graphs_of(test_registry.CHART_MODULES))
def test_each_chart_module_s_graph_keeps_the_chart_contract(module: str, name: str) -> None:
    assert contract_problems_of(GRAPHS_OF[module][name]()) == []


@pytest.mark.parametrize(("module", "name"), graphs_of(test_registry.CHART_MODULES))
def test_each_chart_module_s_graph_keeps_the_palette_and_shows_as_a_figure(
        module: str, name: str) -> None:
    chart = GRAPHS_OF[module][name]()
    figure = add_figure(chart, links())
    document = page.page(f"{module} graphs", figure, "".join(chart.css), [])
    assert page.problems_in_page(document) == []


@pytest.mark.parametrize(("module", "name"), graphs_of(tuple(
    module for module in test_registry.CHART_MODULES if module not in TITLES_NOT_Y_BY_X)))
def test_each_chart_module_s_graph_s_title_is_y_by_x(module: str, name: str) -> None:
    title = GRAPHS_OF[module][name]().artifact.title
    assert " by " in title, title


# --- The main effects plot --------------------------------------------------------------------


def test_main_effects_draws_each_factor_s_level_means_with_their_intervals() -> None:
    rows, _, _ = replicated()
    chart = _main_effects()
    data = chart.artifact.data
    assert isinstance(data, pd.DataFrame)
    assert set(data["factor"]) == set(FACTORS)
    for factor in FACTORS:
        for level in ("lo", "hi"):
            row = data[(data["factor"] == factor) & (data["level"].astype(str) == level)]
            assert len(row) == 1
            mean = rows.loc[rows[factor] == level, "yield"].mean()
            assert row["mean"].iloc[0] == pytest.approx(mean)
            assert row["lower"].iloc[0] < mean < row["upper"].iloc[0]
    for name in (*FACTORS, "lo", "hi"):
        assert f">{name}<" in chart.artifact.svg, name


def test_main_effects_shows_the_target_in_its_units() -> None:
    chart = _main_effects()
    assert chart.y_title == "yield, in percent"
    assert chart.artifact.n == 32


def test_main_effects_shows_the_big_factor_s_gap_and_not_the_idle_one_s() -> None:
    data = _main_effects().artifact.data
    by_level = data.set_index(["factor", data["level"].astype(str)])["mean"]
    assert by_level["temperature", "hi"] - by_level["temperature", "lo"] == pytest.approx(
        8.0, abs=0.6)
    assert abs(by_level["speed", "hi"] - by_level["speed", "lo"]) < 0.6


# --- The interaction plot ---------------------------------------------------------------------


def test_interaction_draws_a_line_for_each_level_of_the_second_factor() -> None:
    chart = _interaction()
    assert sorted(chart.series) == ["hi", "lo"]
    assert sorted(chart.legend) == ["hi", "lo"]
    assert "temperature" in chart.x_title
    assert chart.y_title == "yield, in percent"


def test_interaction_s_means_show_one_factor_s_effect_depend_on_the_other() -> None:
    rows = factorial_rows(replicates=4, seed=3, interaction=True)
    data = _interaction().artifact.data
    assert len(data) == 4
    for (temperature, pressure), cell in rows.groupby(["temperature", "pressure"]):
        row = data[(data["temperature"].astype(str) == temperature)
                   & (data["pressure"].astype(str) == pressure)]
        assert row["mean"].iloc[0] == pytest.approx(cell["yield"].mean())
    means = data.set_index([data["temperature"].astype(str),
                            data["pressure"].astype(str)])["mean"]
    assert means["hi", "hi"] - means["lo", "hi"] == pytest.approx(8.0, abs=0.8)
    assert abs(means["hi", "lo"] - means["lo", "lo"]) < 0.8


def test_interaction_refuses_a_column_that_isn_t_a_factor() -> None:
    rows, design, _ = replicated()
    with pytest.raises(Refused, match="humidity"):
        charts_experiment.interaction_chart(rows, design, "yield", "temperature", "humidity",
                                            "graph:interaction", drawn_for=DRAWN_FOR)


def test_interaction_refuses_one_factor_named_twice() -> None:
    rows, design, _ = replicated()
    with pytest.raises(Refused, match="temperature"):
        charts_experiment.interaction_chart(rows, design, "yield", "temperature",
                                            "temperature", "graph:interaction",
                                            drawn_for=DRAWN_FOR)


# --- The Pareto of standardized effects -------------------------------------------------------


def test_pareto_puts_the_largest_standardized_effect_first() -> None:
    data = _pareto_replicated().artifact.data
    sizes = data["standardized"].abs().to_numpy()
    assert list(sizes) == sorted(sizes, reverse=True)
    assert data["term"].iloc[0] == "temperature"
    assert data["term"].iloc[1] == "pressure"


def test_pareto_draws_each_term_s_bar_with_the_one_bar_row_helper(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # Build ticket 17 of report-readability-build: one helper draws every chart's bar row.
    for draw in (_pareto_replicated, _pareto_unreplicated):
        bars, by_bar_row = bars_drawn_by_bar_row(monkeypatch, charts_experiment, draw)
        assert len(bars) == int(np.isfinite(draw().artifact.data["standardized"]).sum())
        assert all(bar in by_bar_row for bar in bars)


def test_pareto_keeps_each_effect_in_the_target_s_units_with_its_interval() -> None:
    _, _, result = replicated()
    data = _pareto_replicated().artifact.data.set_index("term")
    assert set(data.index) == set(result.effects.index)
    for column in ("effect", "lower", "upper"):
        assert data[column].to_numpy() == pytest.approx(
            result.effects.loc[data.index, column].to_numpy())


def test_an_unreplicated_pareto_standardizes_by_lenth_s_pse_and_says_so() -> None:
    _, _, result = unreplicated()
    assert result.lenth is not None
    chart = _pareto_unreplicated()
    data = chart.artifact.data.set_index("term")
    expected = result.effects.loc[data.index, "effect"].to_numpy() / result.lenth.pse
    assert data["standardized"].abs().to_numpy() == pytest.approx(np.abs(expected))
    assert "Lenth" in chart.method


def test_pareto_marks_the_line_an_effect_must_pass() -> None:
    chart = _pareto_unreplicated()
    _, _, result = unreplicated()
    assert result.lenth is not None
    line = result.lenth.margin / result.lenth.pse
    data = chart.artifact.data.set_index("term")
    assert abs(data.loc["temperature", "standardized"]) > line
    assert abs(data.loc["speed", "standardized"]) < line
    assert f"{line:.2f}" in chart.method or f"{line:.1f}" in chart.method


# --- The half-normal plot ---------------------------------------------------------------------


def test_half_normal_draws_each_effect_s_size_against_its_half_normal_quantile() -> None:
    _, _, result = unreplicated()
    data = _half_normal().artifact.data
    assert set(data["term"]) == set(result.effects.index)
    sizes = data["size"].to_numpy()
    assert list(sizes) == sorted(sizes)
    assert np.all(np.diff(data["quantile"].to_numpy()) > 0)
    assert data["quantile"].iloc[0] > 0
    assert data["term"].iloc[-1] == "temperature"
    assert sizes[-1] == pytest.approx(abs(result.effects.loc["temperature", "effect"]))


def test_half_normal_names_the_effects_past_lenth_s_margin_and_states_the_pse() -> None:
    chart = _half_normal()
    assert ">temperature<" in chart.artifact.svg
    assert ">speed<" not in chart.artifact.svg
    assert "Lenth" in chart.method and "PSE" in chart.method


def test_half_normal_refuses_a_replicated_design() -> None:
    with pytest.raises(Refused, match="unreplicated"):
        charts_experiment.half_normal_chart(
            charts_experiment.term_effects_of(replicated()[2]), "graph:half-normal",
            drawn_for=DRAWN_FOR)


# --- The user's answers of 2026-12-09 (Q22, Q23) ----------------------------------------------


@pytest.mark.parametrize("draw", [_pareto_unreplicated, _half_normal])
def test_lenth_s_line_carries_a_multiple_comparison_note(draw: Callable[[], Chart]) -> None:
    # Every effect is held to Lenth's margin at once, so one may pass by chance; the graph
    # says so beside the line to pass.
    chart = draw()
    said = f"{chart.artifact.caption} {chart.method}"
    assert "by chance" in said, said


@pytest.mark.parametrize("draw", [_pareto_unreplicated, _half_normal])
def test_a_percent_target_s_effect_is_in_percentage_points(draw: Callable[[], Chart]) -> None:
    # yield is in percent: an effect, a difference of two percents, is in percentage points.
    chart = draw()
    said = f"{chart.artifact.caption} {chart.method}"
    assert "percentage points" in said, said
    assert not re.search(r"\d percent\b", said), said


# --- The residuals ----------------------------------------------------------------------------


def test_residuals_qq_draws_normal_residuals_along_its_line() -> None:
    chart = _residuals_qq()
    data = chart.artifact.data
    assert np.corrcoef(data["theoretical"], data["residual"])[0, 1] > 0.95
    assert list(data["residual"]) == sorted(data["residual"])
    assert "residual" in chart.y_title and "percent" in chart.y_title


def test_residuals_against_fitted_draw_every_row_of_a_small_fit() -> None:
    _, _, result = replicated()
    chart = _residuals_fitted()
    data = chart.artifact.data
    assert len(data) == len(result.residuals)
    assert sorted(data["residual"]) == pytest.approx(sorted(result.residuals))
    assert "fitted" in chart.x_title
    assert "residual" in chart.y_title


@pytest.mark.parametrize("name", ["residuals_qq_chart", "residuals_fitted_chart"])
def test_a_large_fit_s_residual_graphs_draw_a_sample_and_say_so(name: str) -> None:
    draw: Callable[..., Chart] = getattr(charts_experiment, name)
    chart = draw(large_fit(), "graph:residuals", drawn_for=DRAWN_FOR)
    assert chart.artifact.svg.count("<circle") <= MOST_POINTS
    assert chart.artifact.n == 200_000
    assert "200,000" in chart.source_line
    assert contract_problems_of(chart) == []
