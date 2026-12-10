"""The Graph menu, `eda_helper/graph_menu.py`: every kind of graph the Toolbox draws for a
Graph request, with the column types it takes or the run table it draws from, read from the
shared rule data's `graph_menu` section (`rules.json`) so the Dashboard offers the same kinds;
the fit check that refuses a kind that doesn't fit, naming the kinds that do; each kind drawn
by the chart functions, from the columns `clean_dataset.open_clean_dataset` gives or from a
Data packet table; an optional group of up to 8 levels, beyond that the 7 with the most rows
plus "Other"; the Pareto of a category's levels, by their rows or by a number column's sum;
the experiment's graphs (main effects, interaction, a Pareto of standardized effects and the
half-normal plot) of a number Target by one Factor, or two with the group as the second; and
the data of a Graph request's Artifact id rule, which the run and the Dashboard both compute
from. Every test makes its own synthetic data.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import build_guide
import scaling
from eda_helper import dashboard, graph_menu, suite_models
from eda_helper.artifacts import artifact_id_of, id_name_of
from eda_helper.charts_distributions import Chart, DrawnFor
from eda_helper.records import GRAPH_REQUEST, GraphRequest
from eda_helper.refusals import Refused
from eda_helper.rules import RULES
from test_charts_findings import effects_table

DRAWN_FOR = DrawnFor(run="run-explore-orders-2", datasets=["clean-orders-3"],
                     made_by=GRAPH_REQUEST, units={"minutes": "minutes"}, level=0.95)
# Every kind of the menu, as the person names it in a Graph request.
KINDS = ("histogram", "box", "bar", "weekly_line", "binned_scatter", "hexbin", "heatmap", "qq",
         "calibration", "effects", "pareto", "main_effects", "interaction", "effects_pareto",
         "half_normal")
# The experiment's kinds: a number Target by a Factor, the group naming a second Factor.
EXPERIMENT_KINDS = ("main_effects", "interaction", "effects_pareto", "half_normal")
ROOT = Path(__file__).resolve().parents[2]
# The kinds drawn from a Data packet table, by the start of the table's id.
TABLE_KINDS = {"calibration": "table:calibration", "effects": "table:node-effects"}
BOTH_PARTS = ["training", "validation"]
# The synthetic columns of each type, in the order a request takes them.
COLUMNS_OF_TYPE = {"number": ["minutes", "distance_km"], "category": ["site", "channel"],
                   "date": ["order_date"]}
# A Grouping column of 12 levels, each with fewer rows than the one before.
REGIONS = [f"region-{number:02d}" for number in range(12)]


# --- Synthetic columns and run tables ---------------------------------------------------------


def categorical(codes: np.ndarray, levels: list[str], name: str) -> pd.Series:
    """A category column as `open_clean_dataset` opens one: a pandas Categorical."""
    return pd.Series(pd.Categorical.from_codes(codes, levels), name=name)


def shuffled_codes(counts: list[int], seed: int) -> np.ndarray:
    codes = np.repeat(np.arange(len(counts)), counts)
    np.random.default_rng(seed).shuffle(codes)
    return codes


def menu_columns(rows: int, seed: int = 3) -> dict[str, pd.Series]:
    """`rows` orders as `open_clean_dataset` opens a Clean dataset's columns: two measures as
    float64 (`minutes`, every 50th missing, and `distance_km`), a date as datetime64 over 20
    weeks from Monday 6 January 2025 (`order_date`), and three categories (`site` of 5
    levels, `channel` of 3 and `region` of 12, each region with fewer rows than the one
    before)."""
    generator = np.random.default_rng(seed)
    minutes = generator.lognormal(3.0, 0.4, size=rows)
    minutes[::50] = np.nan
    distance = generator.gamma(4.0, 2.0, size=rows) + 0.2 * np.nan_to_num(minutes)
    days = np.datetime64("2025-01-06") + np.arange(rows) * 140 // rows
    weights = np.arange(12, 0, -1)
    region_counts = (rows * weights // weights.sum()).tolist()
    region_counts[0] += rows - sum(region_counts)
    return {
        "minutes": pd.Series(minutes, name="minutes"),
        "distance_km": pd.Series(distance, name="distance_km"),
        "order_date": pd.Series(days.astype("datetime64[ns]"), name="order_date"),
        "site": categorical(generator.integers(0, 5, size=rows),
                            ["north", "south", "east", "west", "harbour"], "site"),
        "channel": categorical(generator.integers(0, 3, size=rows), ["web", "phone", "shop"],
                               "channel"),
        "region": categorical(shuffled_codes(region_counts, seed), REGIONS, "region"),
    }


def calibration_table() -> pd.DataFrame:
    """A yes/no Target's calibration curve, as an explore run writes it to
    `table:calibration-<target>-<model>`."""
    generator = np.random.default_rng(5)
    chance = generator.uniform(0.02, 0.98, size=3_000)
    actual = (generator.uniform(size=3_000) < chance).astype(float)
    return suite_models.calibration_curve_of(actual, chance)


def node_effects_table() -> pd.DataFrame:
    """Each Node's effect on the Target under two Causal graphs, with its units, as an effects
    run writes it to `table:node-effects-<target>`."""
    return effects_table().assign(units="minutes")


# Each run table a kind draws from, by the start of its id: a table's full id, the table, and
# the columns a request draws as its y and x.
RUN_TABLES: dict[str, tuple[str, Callable[[], pd.DataFrame], str, str]] = {
    "table:calibration": ("table:calibration-late-ols", calibration_table, "actual_share",
                          "predicted_share"),
    "table:node-effects": ("table:node-effects-minutes", node_effects_table, "estimate",
                           "node"),
}


def defect_columns(rows: int = 2_000, levels: int = 25) -> dict[str, pd.Series]:
    """`rows` late orders as `open_clean_dataset` opens them: `cause`, a category of `levels`
    levels, each with fewer rows than the one before; `cost`, each order's cost, a float64 with
    every 40th missing; `minutes` and `order_date`, a measure and a date."""
    generator = np.random.default_rng(11)
    weights = np.arange(levels, 0, -1) ** 2
    counts = (rows * weights // weights.sum()).tolist()
    counts[0] += rows - sum(counts)
    cost = generator.gamma(2.0, 30.0, size=rows)
    cost[::40] = np.nan
    days = np.datetime64("2025-01-06") + np.arange(rows) * 70 // rows
    return {"cause": categorical(shuffled_codes(counts, 11),
                                 [f"cause-{number:02d}" for number in range(levels)], "cause"),
            "cost": pd.Series(cost, name="cost"),
            "minutes": pd.Series(generator.lognormal(3.0, 0.4, size=rows), name="minutes"),
            "order_date": pd.Series(days.astype("datetime64[ns]"), name="order_date"),
            "channel": categorical(generator.integers(0, 3, size=rows),
                                   ["web", "phone", "shop"], "channel")}


def trial_columns(replicates: int = 20) -> dict[str, pd.Series]:
    """A 2x2 factorial trial run `replicates` times in each cell, as `open_clean_dataset` opens
    it: `temperature` (low, high) and `speed` (slow, fast), each a Factor, a category;
    `yield`, the number Target, 4 higher at the high temperature and 3 lower at the fast speed,
    with noise of spread 1; and `line`, a category of 12 levels."""
    generator = np.random.default_rng(21)
    rows = 4 * replicates
    cell = np.arange(rows) % 4
    hot, fast = cell % 2, cell // 2
    noise = generator.normal(0.0, 1.0, size=rows)
    return {"temperature": categorical(hot, ["low", "high"], "temperature"),
            "speed": categorical(fast, ["slow", "fast"], "speed"),
            "yield": pd.Series(50.0 + 4.0 * hot - 3.0 * fast + noise, name="yield"),
            "line": categorical(np.arange(rows) % 12, REGIONS, "line")}


# The request each kind of 0.4 draws in the tests, where the menu's types alone don't pick its
# columns: its `y`, `x` and group, and the synthetic columns it draws from. The half-normal plot
# is of an unreplicated design, each cell run once.
NAMED_REQUESTS: dict[str, tuple[str, str | None, str | None,
                                Callable[[], dict[str, pd.Series]]]] = {
    "pareto": ("cause", "cost", None, defect_columns),
    "main_effects": ("yield", "temperature", "speed", trial_columns),
    "interaction": ("yield", "temperature", "speed", trial_columns),
    "effects_pareto": ("yield", "temperature", "speed", trial_columns),
    "half_normal": ("yield", "temperature", "speed", functools.partial(trial_columns, 1)),
}


def menu_kind(name: str) -> graph_menu.MenuKind:
    [kind] = [kind for kind in graph_menu.MENU if kind.name == name]
    return kind


def request_of(kind: str, y: str | None, x: str | None, *, group: str | None = None,
               table: str | None = None) -> GraphRequest:
    """A Graph request of `kind` drawing `y` by `x`, by `group`, both parts, from the columns
    or from `table`, with the id the request's rule gives it."""
    source = table.removeprefix("table:") if table else ""
    artifact_id = artifact_id_of(f"graph:{kind}", source, y or "", "by" if x else "", x or "",
                                 "by" if group else "", group or "")
    return GraphRequest(kind=kind, y=y, x=x, group=group, parts=BOTH_PARTS, table=table,
                        artifact_id=artifact_id)


def request_and_data(name: str, columns: dict[str, pd.Series], *, group: str | None = None
                     ) -> tuple[GraphRequest, dict[str, pd.Series] | pd.DataFrame]:
    """A Graph request for the menu's kind `name`, and the data it draws: the synthetic
    columns of the types it takes, or the synthetic run table it draws from; a kind of
    `NAMED_REQUESTS` draws its own columns there, and its own group."""
    kind = menu_kind(name)
    if name in NAMED_REQUESTS:
        y, x, own_group, columns_of = NAMED_REQUESTS[name]
        named_columns = columns_of()
        named = [column for column in (y, x, own_group) if column is not None]
        return (request_of(name, y, x, group=own_group),
                {column: named_columns[column] for column in named})
    if kind.table is not None:
        table_id, table_of, y, x = RUN_TABLES[kind.table]
        return request_of(name, y, x, table=table_id), table_of()
    y = COLUMNS_OF_TYPE[kind.y][0]
    x = None
    if kind.x is not None:
        x = [column for column in COLUMNS_OF_TYPE[kind.x] if column != y][0]
    named = [column for column in (y, x, group) if column is not None]
    return request_of(name, y, x, group=group), {column: columns[column] for column in named}


def chart_of_kind(name: str, rows: int = 3_000, *, group: str | None = None) -> Chart:
    """The menu's kind `name`, drawn for a Graph request from synthetic data."""
    request, data = request_and_data(name, menu_columns(rows), group=group)
    return graph_menu.graph_chart(request, data, drawn_for=DRAWN_FOR, seed=7)


# --- The menu ---------------------------------------------------------------------------------


def test_the_menu_holds_every_kind_of_graph_a_request_may_ask_for() -> None:
    assert sorted(kind.name for kind in graph_menu.MENU) == sorted((*KINDS, "model_curve"))


def test_the_model_curve_is_offered_without_a_group_or_run_table() -> None:
    kind = menu_kind("model_curve")
    assert not kind.group
    assert kind.table is None
    assert (kind.y, kind.x) == ("number or yes/no", "number")
    assert kind.guide == "partial-dependence-and-ice"
    assert dashboard.GRAPH_SKETCHES[kind.name]


def test_the_menu_is_read_from_the_shared_rule_data_so_the_dashboard_offers_the_same() -> None:
    section = RULES["graph_menu"]

    assert [kind.name for kind in graph_menu.MENU] == [row["name"] for row in section["kinds"]]
    assert all(kind.title for kind in graph_menu.MENU)


@pytest.mark.parametrize(("name", "table"), TABLE_KINDS.items())
def test_the_calibration_and_effects_kinds_draw_from_their_run_tables(
        name: str, table: str) -> None:
    assert menu_kind(name).table == table


def test_every_other_kind_draws_from_columns_of_the_types_it_takes() -> None:
    for kind in graph_menu.MENU:
        if kind.name in TABLE_KINDS or kind.name == "model_curve":
            continue
        assert kind.table is None, kind.name
        assert any(kind.name in graph_menu.kinds_that_fit(y_type, x_type)
                   for y_type in COLUMNS_OF_TYPE for x_type in [None, *COLUMNS_OF_TYPE]
                   ), kind.name


@pytest.mark.parametrize(("y_type", "x_type", "fitting"), [
    ("number", None, {"histogram", "qq"}),
    ("number", "category", {"box", *EXPERIMENT_KINDS}),
    ("category", None, {"bar", "pareto"}),
    ("category", "number", {"pareto"}),
    ("number", "date", {"weekly_line"}),
    ("number", "number", {"binned_scatter", "hexbin"}),
    ("category", "category", {"heatmap"}),
    ("category", "date", set()),
    ("date", "date", set()),
])
def test_the_kinds_that_fit_two_column_types(y_type: str, x_type: str | None,
                                             fitting: set[str]) -> None:
    assert set(graph_menu.kinds_that_fit(y_type, x_type)) == fitting


def test_the_kinds_that_fit_come_in_the_menu_s_order() -> None:
    order = [kind.name for kind in graph_menu.MENU]
    fitting = graph_menu.kinds_that_fit("number", "number")

    assert fitting == sorted(fitting, key=order.index)


def test_each_column_kind_fits_the_types_the_menu_says_it_takes() -> None:
    for kind in graph_menu.MENU:
        if kind.table is None and kind.name not in ("model_curve", "pareto"):
            assert kind.name in graph_menu.kinds_that_fit(kind.y, kind.x), kind.name


@pytest.mark.parametrize(("table", "fitting"), [
    ("table:calibration-late-ols", ["calibration"]),
    ("table:node-effects-delivery_days", ["effects"]),
    ("table:confirmation-calibration-late", []),
    ("table:fits-minutes-minutes", []),
])
def test_the_kinds_drawn_from_a_run_table(table: str, fitting: list[str]) -> None:
    assert graph_menu.kinds_drawn_from(table) == fitting


@pytest.mark.parametrize(("series", "column_type"), [
    (pd.Series([1.5, np.nan, 3.0]), "number"),
    (pd.Series(np.array(["2025-01-06", "2025-01-07"], dtype="datetime64[ns]")), "date"),
    (categorical(np.array([0, 1, -1]), ["web", "phone"], "channel"), "category"),
    (categorical(np.array([0, 1]), [False, True], "late"), "category"),
])
def test_a_column_s_type_is_read_as_the_clean_dataset_opens_it(series: pd.Series,
                                                               column_type: str) -> None:
    assert graph_menu.column_type_of(series) == column_type


# --- Drawing each kind ------------------------------------------------------------------------


@pytest.mark.parametrize("name", KINDS)
def test_every_kind_draws_from_synthetic_columns_or_a_run_table(name: str) -> None:
    request, data = request_and_data(name, menu_columns(3_000))

    chart = graph_menu.graph_chart(request, data, drawn_for=DRAWN_FOR, seed=7)

    assert chart.artifact.id == request.artifact_id
    assert chart.artifact.kind == "graph"
    assert chart.artifact.svg.startswith("<svg")
    assert "drawn for your Graph request" in chart.source_line


def test_a_number_by_number_kind_never_draws_every_row_as_a_point() -> None:
    for name in graph_menu.kinds_that_fit("number", "number"):
        chart = chart_of_kind(name, rows=20_000)
        assert chart.artifact.svg.count("<circle") <= 2_500, name


# --- The fit check ----------------------------------------------------------------------------


def refusal_of(request: GraphRequest, data: dict[str, pd.Series] | pd.DataFrame) -> str:
    with pytest.raises(Refused) as refused:
        graph_menu.graph_chart(request, data, drawn_for=DRAWN_FOR, seed=7)
    return str(refused.value)


def test_a_kind_that_doesn_t_fit_its_columns_is_refused_naming_the_kinds_that_do() -> None:
    columns = menu_columns(500)

    message = refusal_of(request_of("histogram", "site", None), {"site": columns["site"]})

    assert "histogram" in message and "site" in message
    assert "bar" in message


def test_a_refusal_names_every_kind_that_fits() -> None:
    columns = menu_columns(500)
    data = {"minutes": columns["minutes"], "distance_km": columns["distance_km"]}

    message = refusal_of(request_of("box", "minutes", "distance_km"), data)

    assert "box" in message
    for name in graph_menu.kinds_that_fit("number", "number"):
        assert name in message, name


def test_a_table_kind_asked_of_columns_is_refused_naming_the_kinds_that_fit() -> None:
    columns = menu_columns(500)

    message = refusal_of(request_of("calibration", "minutes", None),
                         {"minutes": columns["minutes"]})

    assert "calibration" in message
    for name in graph_menu.kinds_that_fit("number", None):
        assert name in message, name


def test_a_column_kind_asked_of_a_run_table_is_refused_naming_the_kind_that_fits() -> None:
    message = refusal_of(request_of("histogram", "actual_share", None,
                                    table="table:calibration-late-ols"),
                         calibration_table())

    assert "histogram" in message and "calibration" in message


# --- Groups -----------------------------------------------------------------------------------


def group_kinds() -> list[str]:
    """The kinds whose group splits the graph by its levels, capped at 8; an experiment's
    group is its second Factor, drawn whole (see below)."""
    return [kind.name for kind in graph_menu.MENU
            if kind.group and kind.name not in EXPERIMENT_KINDS]


def test_the_weekly_line_takes_a_group() -> None:
    assert "weekly_line" in group_kinds()


def test_a_kind_drawn_from_a_run_table_takes_no_group() -> None:
    assert not any(menu_kind(name).group for name in TABLE_KINDS)


def test_the_menu_s_group_rule_is_8_levels_in_the_shared_rule_data() -> None:
    assert graph_menu.MOST_GROUP_LEVELS == 8
    assert RULES["graph_menu"]["most_group_levels"] == 8


def test_a_group_of_12_levels_draws_the_top_7_plus_other() -> None:
    for kind in group_kinds():
        chart = chart_of_kind(kind, rows=6_000, group="region")
        assert chart.series[:7] == REGIONS[:7], kind
        assert len(chart.series) == 8, kind
        assert chart.series[7].lower().startswith("other"), kind
        assert len(chart.legend) == 8, kind


def columns_site_levels() -> list[str]:
    return list(menu_columns(10)["site"].cat.categories)


def test_a_group_of_up_to_8_levels_draws_every_level() -> None:
    for kind in group_kinds():
        chart = chart_of_kind(kind, rows=3_000, group="site")
        assert sorted(chart.series) == sorted(columns_site_levels()), kind


def test_a_group_that_is_not_a_category_is_refused() -> None:
    columns = menu_columns(500)
    data = {"minutes": columns["minutes"], "order_date": columns["order_date"],
            "distance_km": columns["distance_km"]}

    message = refusal_of(request_of("weekly_line", "minutes", "order_date",
                                    group="distance_km"), data)

    assert "distance_km" in message


# --- The Pareto -------------------------------------------------------------------------------


def pareto_request(x: str | None = "cost", *, group: str | None = None) -> GraphRequest:
    return request_of("pareto", "cause", x, group=group)


def drawn_columns(request: GraphRequest, columns: dict[str, pd.Series]) -> dict[str, pd.Series]:
    return {column: columns[column] for column in graph_menu.columns_of(request)}


def table_levels(chart: Chart) -> list[str]:
    """The levels down a Pareto's data table, in its order."""
    return re.findall(r'<td class="text">(.*?)</td>', chart.data_table)


def test_a_pareto_draws_a_category_s_levels_by_their_rows() -> None:
    request = pareto_request(None)

    chart = graph_menu.graph_chart(request, drawn_columns(request, defect_columns()),
                                   drawn_for=DRAWN_FOR, seed=7)

    assert chart.artifact.id == "graph:pareto-cause"
    assert "<th>rows</th>" in chart.data_table
    assert "sum of" not in chart.data_table
    assert "cumulative share" in chart.data_table


def test_a_pareto_by_a_number_column_draws_each_level_s_sum_of_it() -> None:
    request = pareto_request("cost")

    chart = graph_menu.graph_chart(request, drawn_columns(request, defect_columns()),
                                   drawn_for=DRAWN_FOR, seed=7)

    assert chart.artifact.id == "graph:pareto-cause-by-cost"
    assert "sum of cost" in chart.data_table
    assert "cost" in chart.source_line


def test_a_pareto_draws_its_largest_levels_first_and_the_rest_as_one_other_bar_last() -> None:
    request = pareto_request(None)

    chart = graph_menu.graph_chart(request, drawn_columns(request, defect_columns(levels=25)),
                                   drawn_for=DRAWN_FOR, seed=7)

    levels = table_levels(chart)
    assert len(levels) == 20
    assert levels[:3] == ["cause-00", "cause-01", "cause-02"]
    assert levels[-1].startswith("Other")


def test_the_pareto_s_guide_entry_is_the_pareto_chart() -> None:
    assert menu_kind("pareto").guide == "pareto-chart"
    assert graph_menu.guide_entry_of(pareto_request()) == "pareto-chart"


@pytest.mark.parametrize("name", ["pareto", *EXPERIMENT_KINDS])
def test_each_kind_of_0_4_names_a_statistics_guide_entry_that_exists(name: str) -> None:
    entry = menu_kind(name).guide
    assert entry, name
    text = (ROOT / "docs" / "guide" / f"{entry}.md").read_text(encoding="utf-8")
    assert build_guide.entry_of(entry, text).name == entry


def test_a_pareto_of_a_number_column_is_refused_naming_the_kinds_that_fit() -> None:
    message = refusal_of(request_of("pareto", "minutes", None),
                         {"minutes": defect_columns()["minutes"]})

    assert "pareto" in message and "minutes" in message
    assert "histogram" in message and "qq" in message


@pytest.mark.parametrize(("x", "fitting"), [("order_date", []), ("channel", ["heatmap"])])
def test_a_pareto_by_a_column_that_isn_t_a_number_is_refused(x: str,
                                                             fitting: list[str]) -> None:
    request = pareto_request(x)

    message = refusal_of(request, drawn_columns(request, defect_columns()))

    assert "pareto" in message and x in message
    for name in fitting:
        assert name in message


def test_a_pareto_takes_no_group() -> None:
    assert not menu_kind("pareto").group
    request = pareto_request(None, group="channel")

    message = refusal_of(request, drawn_columns(request, defect_columns()))

    assert "pareto" in message and "channel" in message


def test_a_pareto_by_a_number_column_has_no_problem_before_any_step() -> None:
    types = {"cause": "categorical", "cost": "numeric", "late": "boolean"}

    assert graph_menu.request_problems(a_request(kind="pareto", y="cause", x="cost"),
                                       "graphs item 1", types) == []
    assert graph_menu.request_problems(a_request(kind="pareto", y="late", x=None),
                                       "graphs item 1", types) == []
    problems = graph_menu.request_problems(a_request(kind="pareto", y="cost", x=None),
                                           "graphs item 1", types)
    assert len(problems) == 1
    assert "histogram" in problems[0]


# --- The experiment's graphs ------------------------------------------------------------------


def trial_request(kind: str, *, x: str = "temperature", group: str | None = "speed",
                  y: str = "yield") -> GraphRequest:
    return request_of(kind, y, x, group=group)


def experiment_chart(kind: str, columns: dict[str, pd.Series], **named: object) -> Chart:
    request = trial_request(kind, **named)
    return graph_menu.graph_chart(request, drawn_columns(request, columns),
                                  drawn_for=DRAWN_FOR, seed=7)


@pytest.mark.parametrize("name", EXPERIMENT_KINDS)
def test_each_experiment_kind_takes_a_number_target_by_a_factor_and_a_second_as_its_group(
        name: str) -> None:
    kind = menu_kind(name)
    assert (kind.y, kind.x) == ("number", "category")
    assert kind.group
    assert kind.table is None


@pytest.mark.parametrize("name", [name for name in EXPERIMENT_KINDS if name != "interaction"])
def test_an_experiment_kind_draws_one_factor_where_the_request_names_no_group(
        name: str) -> None:
    columns = trial_columns()
    if name == "half_normal":  # one Factor run once at each level: its first 2 rows
        columns = {column: values.iloc[:2] for column, values in trial_columns(1).items()}

    chart = experiment_chart(name, columns, group=None)

    assert chart.artifact.id == f"graph:{name}-yield-by-temperature"
    assert "drawn for your Graph request" in chart.source_line


def test_the_main_effects_plot_draws_a_panel_for_each_factor_the_request_names() -> None:
    chart = experiment_chart("main_effects", trial_columns())

    assert chart.artifact.id == "graph:main_effects-yield-by-temperature-by-speed"
    assert "<td>temperature</td>" in chart.data_table
    assert "<td>speed</td>" in chart.data_table


def test_the_interaction_plot_draws_a_line_for_each_level_of_the_group() -> None:
    chart = experiment_chart("interaction", trial_columns())

    assert sorted(chart.series) == ["fast", "slow"]
    assert "temperature" in chart.artifact.title and "speed" in chart.artifact.title


def test_an_interaction_plot_without_a_group_is_refused_asking_for_the_second_factor() -> None:
    request = trial_request("interaction", group=None)

    message = refusal_of(request, drawn_columns(request, trial_columns()))

    assert "interaction" in message and "group" in message
    problems = graph_menu.request_problems(
        a_request(kind="interaction", y="yield", x="temperature"), "graphs item 3",
        {"yield": "numeric", "temperature": "categorical"})
    assert len(problems) == 1
    assert problems[0].startswith("graphs item 3")
    assert "group" in problems[0]


def test_an_interaction_plot_by_two_factors_has_no_problem_before_any_step() -> None:
    types = {"yield": "numeric", "temperature": "categorical", "speed": "categorical"}

    assert graph_menu.request_problems(
        a_request(kind="interaction", y="yield", x="temperature", group="speed"),
        "graphs item 1", types) == []


def test_an_experiment_s_second_factor_is_drawn_whole_not_capped_to_8_levels() -> None:
    with pytest.raises(Refused, match="line"):
        experiment_chart("interaction", trial_columns(), group="line")
    chart = experiment_chart("main_effects", trial_columns(), group="line")
    for level in REGIONS:
        assert f">{level}</td>" in chart.data_table, level
    assert "Other" not in chart.data_table


def test_the_effects_pareto_draws_each_term_of_the_two_factors() -> None:
    chart = experiment_chart("effects_pareto", trial_columns())

    for term in ("temperature", "speed", "temperature x speed"):
        assert term in chart.data_table, term


def test_a_half_normal_plot_of_a_replicated_design_is_refused() -> None:
    with pytest.raises(Refused, match="replicated"):
        experiment_chart("half_normal", trial_columns(20))


def test_the_half_normal_plot_draws_an_unreplicated_design_s_effects() -> None:
    chart = experiment_chart("half_normal", trial_columns(1))

    assert chart.artifact.id == "graph:half_normal-yield-by-temperature-by-speed"
    assert chart.artifact.svg.startswith("<svg")


@pytest.mark.parametrize("name", EXPERIMENT_KINDS)
def test_an_experiment_kind_of_a_category_target_is_refused_naming_the_kinds_that_fit(
        name: str) -> None:
    assert menu_kind(name).y == "number"
    columns = trial_columns()

    message = refusal_of(trial_request(name, y="line", group=None),
                         {"line": columns["line"], "temperature": columns["temperature"]})

    assert name in message and "heatmap" in message


@pytest.mark.parametrize("name", EXPERIMENT_KINDS)
def test_an_experiment_kind_s_second_factor_must_be_a_category(name: str) -> None:
    columns = trial_columns()
    data = {"yield": columns["yield"], "temperature": columns["temperature"],
            "minutes": columns["yield"].rename("minutes")}

    message = refusal_of(trial_request(name, group="minutes"), data)

    assert "minutes" in message


# --- The Graph request id rule's data ---------------------------------------------------------


def id_by_the_rule(request: dict[str, object]) -> str:
    """The Artifact id of the Graph request `request`, a Run file's `graphs` item, made from
    the shared rule data's `graph_menu.request_id` alone, as the Dashboard makes it: its
    `prefix` and the kind, then each slot of its `order` after the kind that the request
    fills, each with the word `word_before` gives it; the table's id without its
    `table_prefix`, and the one part drawn where only one is."""
    rule = RULES["graph_menu"]["request_id"]
    table = request["table"]
    parts = request["parts"]
    values = {**request, "model": request.get("model"),
              "table": table.removeprefix(rule["table_prefix"]) if table else None,
              "part": parts[0] if len(parts) == 1 else None}
    first, *rest = rule["order"]
    pieces: list[str] = []
    for slot in rest:
        if values[slot]:
            pieces += [rule["word_before"].get(slot, ""), str(values[slot])]
    return artifact_id_of(rule["prefix"] + id_name_of(str(values[first])), *pieces)


def a_request(**changes: object) -> dict[str, object]:
    return {"kind": "box", "y": "delivery_days", "x": "site", "group": None,
            "parts": BOTH_PARTS, "table": None, **changes}


# --- Checked before any step runs -------------------------------------------------------------

# The run's columns by their type in the column index, as `go()` reads them before a step runs.
COLUMN_TYPES = {"delivery_days": "numeric", "site": "categorical", "channel": "categorical",
                "shipped": "date", "late": "boolean"}


def test_a_request_that_fits_the_data_s_columns_has_no_problem_before_any_step() -> None:
    assert graph_menu.request_problems(a_request(), "graphs item 1", COLUMN_TYPES) == []
    assert graph_menu.request_problems(a_request(kind="weekly_line", x="shipped",
                                                 group="channel"),
                                       "graphs item 1", COLUMN_TYPES) == []


def test_a_request_naming_a_column_the_data_lacks_is_a_problem_naming_the_columns_it_has(
        ) -> None:
    problems = graph_menu.request_problems(a_request(y="delivery_minutes"), "graphs item 2",
                                           COLUMN_TYPES)
    assert len(problems) == 1
    assert "delivery_minutes" in problems[0]
    assert "delivery_days" in problems[0]


def test_a_kind_that_doesn_t_fit_its_columns_is_a_problem_naming_the_kinds_that_do() -> None:
    problems = graph_menu.request_problems(a_request(kind="histogram", y="site", x=None),
                                           "graphs item 1", COLUMN_TYPES)
    assert len(problems) == 1
    assert "bar" in problems[0]


def test_a_yes_no_column_is_read_as_a_category_before_any_step() -> None:
    assert graph_menu.request_problems(a_request(kind="bar", y="late", x=None),
                                       "graphs item 1", COLUMN_TYPES) == []


def test_a_group_that_isn_t_a_category_is_a_problem_before_any_step() -> None:
    problems = graph_menu.request_problems(a_request(group="delivery_days"), "graphs item 1",
                                           COLUMN_TYPES)
    assert len(problems) == 1
    assert "delivery_days" in problems[0]


def test_a_kind_off_the_menu_is_a_problem_before_any_step() -> None:
    problems = graph_menu.request_problems(a_request(kind="pie"), "graphs item 1",
                                           COLUMN_TYPES)
    assert len(problems) == 1
    assert "pie" in problems[0]


def test_a_run_table_request_is_checked_by_its_table_s_name_alone() -> None:
    calibration = a_request(kind="calibration", y="actual_share", x="predicted_share",
                            table="table:calibration-late-ols")
    assert graph_menu.request_problems(calibration, "graphs item 1", COLUMN_TYPES) == []
    problems = graph_menu.request_problems({**calibration, "kind": "effects"},
                                           "graphs item 1", COLUMN_TYPES)
    assert len(problems) == 1
    assert "calibration" in problems[0]


def test_with_no_clean_dataset_yet_only_the_kind_is_checked() -> None:
    assert graph_menu.request_problems(a_request(y="not_yet_made"), "graphs item 1",
                                       None) == []
    assert len(graph_menu.request_problems(a_request(kind="pie"), "graphs item 1",
                                           None)) == 1


@pytest.mark.parametrize(("request_", "artifact_id"), [
    (a_request(), "graph:box-delivery_days-by-site"),
    (a_request(group="channel", parts=["training"]),
     "graph:box-delivery_days-by-site-by-channel-training"),
    (a_request(kind="histogram", x=None, parts=["validation"]),
     "graph:histogram-delivery_days-validation"),
    (a_request(kind="calibration", y="actual_share", x="predicted_share",
               table="table:calibration-late-ols"),
     "graph:calibration-calibration-late-ols-actual_share-by-predicted_share"),
    (a_request(kind="effects", y="estimate", x="node", table="table:node-effects-minutes"),
     "graph:effects-node-effects-minutes-estimate-by-node"),
])
def test_the_id_rule_s_data_gives_each_request_its_id(request_: dict[str, object],
                                                      artifact_id: str) -> None:
    assert id_by_the_rule(request_) == artifact_id


# --- A Run file's request read as a Graph request ---------------------------------------------


@pytest.mark.parametrize("request_", [
    a_request(),
    a_request(group="channel", parts=["training"]),
    a_request(kind="histogram", x=None, parts=["validation"]),
    a_request(kind="calibration", y="actual_share", x="predicted_share",
              table="table:calibration-late-ols"),
    a_request(y="order value (£)", x="site name"),
])
def test_a_request_is_read_with_the_id_the_rule_s_data_gives_it(
        request_: dict[str, object]) -> None:
    read = graph_menu.request_of(request_)
    assert read == GraphRequest(kind=str(request_["kind"]), y=request_["y"], x=request_["x"],
                                group=request_["group"], parts=list(request_["parts"]),
                                table=request_["table"], artifact_id=id_by_the_rule(request_))


def test_a_request_s_id_is_made_from_what_it_asks_never_its_place_in_the_list() -> None:
    box = a_request()
    histogram = a_request(kind="histogram", x=None)
    first = [graph_menu.request_of(item).artifact_id for item in [box, histogram]]
    moved = [graph_menu.request_of(item).artifact_id for item in [histogram, box]]
    assert first == moved[::-1]


def test_a_request_s_parts_in_either_order_give_one_id() -> None:
    assert (graph_menu.request_of(a_request(parts=["validation", "training"])).artifact_id
            == graph_menu.request_of(a_request()).artifact_id
            == "graph:box-delivery_days-by-site")


@pytest.mark.parametrize("parts", [["confirmation"], ["training", "confirmation"]])
def test_a_request_naming_the_confirmation_part_is_refused(parts: list[str]) -> None:
    with pytest.raises(Refused, match="Confirmation part"):
        graph_menu.request_of(a_request(parts=parts))


# --- At size ----------------------------------------------------------------------------------


# The columns each kind of 0.4 drawn at size reads, at about `rows` rows; the half-normal plot
# is left out, its unreplicated design holding one row per cell at any size.
COLUMNS_AT: dict[str, Callable[[int], dict[str, pd.Series]]] = {
    "pareto": lambda rows: defect_columns(rows),
    **{name: lambda rows: trial_columns(rows // 4)
       for name in EXPERIMENT_KINDS if name != "half_normal"},
}


def drawing_job_at(name: str) -> Callable[[int], Callable[[], object]]:
    def job_at(rows: int) -> Callable[[], object]:
        request, data = request_and_data(name, menu_columns(rows))
        if name in COLUMNS_AT:
            y, x, group, _ = NAMED_REQUESTS[name]
            columns = COLUMNS_AT[name](rows)
            data = {column: columns[column] for column in (y, x, group) if column}
        return functools.partial(graph_menu.graph_chart, request, data, drawn_for=DRAWN_FOR,
                                 seed=7)

    return job_at


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize("name", [name for name in KINDS
                                  if name not in TABLE_KINDS and name != "half_normal"])
def test_each_kind_takes_at_most_two_and_a_half_times_as_long_at_twice_the_rows(
        name: str) -> None:
    scaling.check_time_scales(drawing_job_at(name), scaling.ROWS)
