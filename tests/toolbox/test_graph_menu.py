"""The Graph menu, `eda_helper/graph_menu.py`: every kind of graph the Toolbox draws for a
Graph request, with the column types it takes or the run table it draws from, read from the
shared rule data's `graph_menu` section (`rules.json`) so the Dashboard offers the same kinds;
the fit check that refuses a kind that doesn't fit, naming the kinds that do; each kind drawn
by the chart functions, from the columns `clean_dataset.open_clean_dataset` gives or from a
Data packet table; an optional group of up to 8 levels, beyond that the 7 with the most rows
plus "Other"; and the data of a Graph request's Artifact id rule, which the run and the
Dashboard both compute from. Every test makes its own synthetic data.
"""

from __future__ import annotations

import functools
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest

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
         "calibration", "effects")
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
    columns of the types it takes, or the synthetic run table it draws from."""
    kind = menu_kind(name)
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
        assert kind.y in COLUMNS_OF_TYPE, kind.name
        assert kind.x is None or kind.x in COLUMNS_OF_TYPE, kind.name


@pytest.mark.parametrize(("y_type", "x_type", "fitting"), [
    ("number", None, {"histogram", "qq"}),
    ("number", "category", {"box"}),
    ("category", None, {"bar"}),
    ("number", "date", {"weekly_line"}),
    ("number", "number", {"binned_scatter", "hexbin"}),
    ("category", "category", {"heatmap"}),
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
        if kind.table is None and kind.name != "model_curve":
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
    return [kind.name for kind in graph_menu.MENU if kind.group]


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


def drawing_job_at(name: str) -> Callable[[int], Callable[[], object]]:
    def job_at(rows: int) -> Callable[[], object]:
        request, data = request_and_data(name, menu_columns(rows))
        return functools.partial(graph_menu.graph_chart, request, data, drawn_for=DRAWN_FOR,
                                 seed=7)

    return job_at


@pytest.mark.scaling
@pytest.mark.slow
@pytest.mark.parametrize("name", [name for name in KINDS if name not in TABLE_KINDS])
def test_each_kind_takes_at_most_two_and_a_half_times_as_long_at_twice_the_rows(
        name: str) -> None:
    scaling.check_time_scales(drawing_job_at(name), scaling.ROWS)
