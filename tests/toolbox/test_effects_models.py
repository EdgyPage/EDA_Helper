"""Each Node's effect on the final Target, `eda_helper/effects_models.py`, on synthetic data
drawn from known graphs with known effects planted.

The delivery data: each order (a Unit) starts at a region (its `distance` and `site`), is
picked (`pick hours`, and whether it was `rushed`), and is delivered (`delivery days`, and
whether it came `on time`, yes or no). Distance and site move both the pick and the delivery:
a confounder the adjustment set must hold fixed. `complaints` come after both the pick and the
delivery: a collider, which no right graph holds fixed. The staffing data: a Node with no
Unit key, `staff` on each day, shared by every Unit passing that day, with a shock per day.
"""

from __future__ import annotations

import dataclasses
import math
import re
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from scipy import special, stats

from eda_helper import effects_models, wording
from eda_helper.charts_distributions import DrawnFor
from eda_helper.charts_findings import effects_chart
from eda_helper.graph import AttachedDataset, CausalGraph, Node, adjustment_set
from eda_helper.intervals import benjamini_hochberg_adjusted
from eda_helper.refusals import Refused
from eda_helper.text import p_value_text
from eda_helper.units import REACHED_THE_END
from scaling import ROWS, check_time_scales

# The planted effects: delivery days per pick hour, and for a rushed pick.
# What the effects graph here is drawn for, which its Source line names.
DRAWN_FOR = DrawnFor(run="run-effects-orders-1", datasets=["clean-orders-3"], made_by="effects",
                     units={}, level=0.95)
PICK_SLOPE = 0.5
RUSHED_SHIFT = 0.8
# The planted Logit of being on time: constant, per pick hour, per unit of distance from 10.
ON_TIME_CONSTANT = 2.5
ON_TIME_PER_PICK_HOUR = -0.45
ON_TIME_PER_DISTANCE = -0.15
# The planted change in delivery days per staff member on the day a Unit passes.
PER_STAFF = -0.2
UNITS_A_DAY = 40


def _delivery_table(seed: int = 3, units: int = 4_000) -> pd.DataFrame:
    """The delivery data the module docstring describes, one row per order."""
    rng = np.random.default_rng(seed)
    distance = rng.normal(10.0, 3.0, units)
    south = rng.random(units) < 0.5
    pick_hours = 2.0 + 0.3 * distance + 0.5 * south + rng.normal(0.0, 1.0, units)
    rushed = rng.random(units) < special.expit(-1.0 + 0.3 * (distance - 10.0))
    delivery_days = (1.0 + PICK_SLOPE * pick_hours + RUSHED_SHIFT * rushed + 0.4 * distance
                     + 0.7 * south + rng.normal(0.0, 1.0, units))
    on_time = rng.random(units) < special.expit(_on_time_linear(pick_hours, distance))
    return pd.DataFrame({
        "distance": distance,
        "site": np.where(south, "south", "north"),
        "pick hours": pick_hours,
        "rushed": rushed,
        "complaints": delivery_days + pick_hours + rng.normal(0.0, 0.5, units),
        "delivery days": delivery_days,
        "on time": on_time})


def _on_time_linear(pick_hours: np.ndarray, distance: np.ndarray) -> np.ndarray:
    """The planted Logit's linear part for being on time."""
    return (ON_TIME_CONSTANT + ON_TIME_PER_PICK_HOUR * pick_hours
            + ON_TIME_PER_DISTANCE * (distance - 10.0))


def _node(name: str, columns: list[str], exposures: list[str] | None = None,
          unit_key: str | None = "order id") -> Node:
    """A measured Node with one dataset holding `columns`."""
    if exposures is None:
        exposures = []
    return Node(name=name, datasets=[AttachedDataset(dataset=f"clean-{name}-1", columns=columns,
                                                     unit_key=unit_key)],
                exposures=exposures)


def _region() -> Node:
    return _node("region", ["distance", "site"])


def _pick(exposures: list[str] | None = None) -> Node:
    if exposures is None:
        exposures = ["pick hours"]
    return _node("pick", ["pick hours", "rushed"], exposures)


def _delivery() -> Node:
    return _node("delivery", ["delivery days", "on time"])


def _true_graph(exposures: list[str] | None = None) -> CausalGraph:
    """The graph the data were drawn from: the region moves the pick and the delivery, the pick
    moves the delivery and the complaints, which come after it."""
    return CausalGraph(version="causal-graph-1",
                       nodes=[_region(), _pick(exposures), _node("complaint", ["complaints"]),
                              _delivery()],
                       edges=[("region", "pick"), ("region", "delivery"),
                              ("pick", "delivery"), ("pick", "complaint")])


def _collider_graph() -> CausalGraph:
    """A wrong graph that draws the complaints, a collider, as moving both pick and delivery,
    so its adjustment set holds them fixed."""
    return CausalGraph(version="causal-graph-2",
                       nodes=[_region(), _node("complaint", ["complaints"]), _pick(),
                              _delivery()],
                       edges=[("region", "pick"), ("region", "delivery"),
                              ("complaint", "pick"), ("complaint", "delivery"),
                              ("pick", "delivery")])


def _graph_without_the_region() -> CausalGraph:
    """An incomplete graph that leaves out the region, the confounder."""
    return CausalGraph(version="causal-graph-3", nodes=[_pick(), _delivery()],
                       edges=[("pick", "delivery")])


def _effects_of(table: pd.DataFrame, graphs: list[CausalGraph], targets: list[str], *,
                segments: dict[str, np.ndarray] | None = None,
                day_columns: dict[str, str] | None = None,
                dropped_out_share: float = 0.0,
                level: float = 0.95) -> list[effects_models.NodeEffect]:
    """Every effect under `graphs` at confidence `level`, with no Segment and no keyless Node
    unless given."""
    if segments is None:
        segments = {}
    if day_columns is None:
        day_columns = {}
    return effects_models.node_effects_of(table, graphs, targets=targets,
                                          day_columns=day_columns,
                                          dropped_out_share=dropped_out_share,
                                          segments=segments, level=level)


def _one(effects: list[effects_models.NodeEffect], **fields: str
         ) -> effects_models.NodeEffect:
    """The one effect whose fields match `fields`."""
    found = [effect for effect in effects
             if all(getattr(effect, name) == value for name, value in fields.items())]
    assert len(found) == 1, found
    return found[0]


def _quartiles_of(values: np.ndarray) -> tuple[float, float]:
    low, high = np.quantile(values, [0.25, 0.75])
    return float(low), float(high)


# --- A numeric Target: OLS -----------------------------------------------------------------

def test_a_measured_exposure_s_interval_covers_the_planted_effect_under_the_o_set() -> None:
    table = _delivery_table()
    effect = _one(_effects_of(table, [_true_graph()], ["delivery days"]))
    low, high = _quartiles_of(table["pick hours"].to_numpy())
    planted = PICK_SLOPE * (high - low)

    assert effect.model == "OLS"
    assert effect.adjustment == ["distance", "site"]
    assert effect.contrast_values == pytest.approx((low, high))
    assert effect.interval[0] < planted < effect.interval[1]
    assert effect.standard_error_kind == "HC3"
    assert effect.n == 4_000
    assert effect.why_not_estimated == ""


def test_the_estimate_is_the_slope_across_the_contrast_with_statsmodels_t_interval() -> None:
    table = _delivery_table()
    effect = _one(_effects_of(table, [_true_graph()], ["delivery days"]))
    design = sm.add_constant(np.column_stack([
        table["pick hours"], table["distance"], (table["site"] == "south").astype(float)]))
    fitted = sm.OLS(table["delivery days"].to_numpy(), design).fit(cov_type="HC3",
                                                                  use_t=True)
    low, high = effect.contrast_values
    spread = high - low
    interval = fitted.conf_int()[1]

    assert effect.estimate == pytest.approx(fitted.params[1] * spread, rel=1e-8)
    assert effect.interval == pytest.approx((interval[0] * spread, interval[1] * spread),
                                            rel=1e-6)
    assert effect.p_value == pytest.approx(fitted.pvalues[1], rel=1e-6)


def test_holding_a_collider_fixed_misses_the_planted_effect() -> None:
    table = _delivery_table()
    effect = _one(_effects_of(table, [_collider_graph()], ["delivery days"]))
    low, high = _quartiles_of(table["pick hours"].to_numpy())
    planted = PICK_SLOPE * (high - low)

    assert "complaints" in effect.adjustment
    assert not effect.interval[0] < planted < effect.interval[1]


def test_a_graph_that_leaves_out_the_confounder_misses_the_planted_effect() -> None:
    table = _delivery_table()
    effect = _one(_effects_of(table, [_graph_without_the_region()], ["delivery days"]))
    low, high = _quartiles_of(table["pick hours"].to_numpy())
    planted = PICK_SLOPE * (high - low)

    assert effect.adjustment == []
    assert effect.interval[0] > planted


def test_a_yes_no_exposure_is_yes_against_no_and_covers_its_planted_shift() -> None:
    table = _delivery_table()
    effect = _one(_effects_of(table, [_true_graph(["rushed"])], ["delivery days"]))

    assert effect.contrast == "yes rather than no"
    assert effect.contrast_values == (0.0, 1.0)
    assert effect.interval[0] < RUSHED_SHIFT < effect.interval[1]


def test_several_exposures_of_a_node_are_each_estimated_under_each_graph_side_by_side() -> None:
    table = _delivery_table()
    graphs = [_true_graph(["pick hours", "rushed"]), _graph_without_the_region()]
    effects = _effects_of(table, graphs, ["delivery days"])

    assert [(effect.graph, effect.exposure) for effect in effects] == [
        ("causal-graph-1", "pick hours"), ("causal-graph-1", "rushed"),
        ("causal-graph-3", "pick hours")]


def test_a_numeric_target_carries_its_robustness_value_from_the_plain_fit() -> None:
    table = _delivery_table()
    effect = _one(_effects_of(table, [_true_graph()], ["delivery days"]))
    design = sm.add_constant(np.column_stack([
        table["pick hours"], table["distance"], (table["site"] == "south").astype(float)]))
    plain = sm.OLS(table["delivery days"].to_numpy(), design).fit()

    assert effect.sensitivity_measure == "robustness value"
    assert effect.sensitivity == pytest.approx(
        effects_models.robustness_value_of(plain.tvalues[1], int(plain.df_resid)))
    assert effect.interval_sensitivity == pytest.approx(
        effects_models.interval_robustness_value_of(plain.tvalues[1], int(plain.df_resid),
                                                    level=0.95))


def test_a_category_held_fixed_enters_as_its_levels() -> None:
    table = _delivery_table()
    table["site"] = table["site"].astype("category")
    effect = _one(_effects_of(table, [_true_graph()], ["delivery days"]))
    same = _one(_effects_of(_delivery_table(), [_true_graph()], ["delivery days"]))

    assert effect.estimate == pytest.approx(same.estimate)


# --- The minimal set's cross-check ----------------------------------------------------------

def _graph_with_a_precision_node(seed: int,
                                 confounds: bool) -> tuple[pd.DataFrame, CausalGraph]:
    """The delivery data with a `weather` Node the graph draws as moving the delivery only, so
    the O-set holds it and the minimal set doesn't; where `confounds`, the data have it move
    the pick too, which the graph leaves out."""
    table = _delivery_table(seed)
    rng = np.random.default_rng(seed + 100)
    weather = rng.normal(0.0, 1.0, len(table))
    table["weather"] = weather
    table["delivery days"] += 1.5 * weather
    if confounds:
        table["pick hours"] += 1.5 * weather
    graph = CausalGraph(version="causal-graph-4",
                        nodes=[_region(), _node("weather", ["weather"]), _pick(), _delivery()],
                        edges=[("region", "pick"), ("region", "delivery"),
                               ("weather", "delivery"), ("pick", "delivery")])
    return table, graph


def test_the_minimal_set_is_estimated_beside_the_o_set_and_agrees_on_a_right_graph() -> None:
    table, graph = _graph_with_a_precision_node(3, confounds=False)
    effect = _one(_effects_of(table, [graph], ["delivery days"]))

    assert effect.adjustment == ["distance", "site", "weather"]
    assert effect.minimal_adjustment == ["distance", "site"]
    assert effect.interval[0] < effect.minimal_estimate < effect.interval[1]
    assert not any("smallest set" in sentence for sentence in effect.sentences)


def test_a_minimal_set_far_from_the_o_set_is_said() -> None:
    table, graph = _graph_with_a_precision_node(3, confounds=True)
    effect = _one(_effects_of(table, [graph], ["delivery days"]))

    assert any("smallest set" in sentence for sentence in effect.sentences)


# --- A yes/no Target: Logit -------------------------------------------------------------------

def _statsmodels_standardized(table: pd.DataFrame, contrast: tuple[float, float]
                              ) -> tuple[float, float, float, float]:
    """The standardized change in the share on time, its delta-method standard error, and the
    two standardized shares, from statsmodels' Logit with HC0 standard errors."""
    design = sm.add_constant(np.column_stack([
        table["pick hours"], table["distance"], (table["site"] == "south").astype(float)]))
    fitted = sm.Logit(table["on time"].astype(float).to_numpy(), design).fit(
        disp=0, cov_type="HC0")
    shares, gradients = [], []
    for value in contrast:
        moved = design.copy()
        moved[:, 1] = value
        chance = special.expit(moved @ fitted.params)
        shares.append(chance.mean())
        gradients.append((chance * (1 - chance)) @ moved / len(chance))
    gradient = gradients[1] - gradients[0]
    standard_error = math.sqrt(gradient @ fitted.cov_params() @ gradient)
    return shares[1] - shares[0], standard_error, shares[0], shares[1]


def test_a_yes_no_target_gives_the_standardized_change_in_its_share_as_statsmodels() -> None:
    table = _delivery_table()
    effect = _one(_effects_of(table, [_true_graph()], ["on time"]))
    difference, standard_error, low_share, high_share = _statsmodels_standardized(
        table, effect.contrast_values)
    reach = stats.norm.ppf(0.975) * standard_error

    assert effect.model == "Logit"
    assert effect.standard_error_kind == "HC0"
    assert effect.estimate == pytest.approx(100 * difference, rel=1e-6)
    assert effect.interval == pytest.approx((100 * (difference - reach),
                                             100 * (difference + reach)), rel=1e-5)
    assert effect.sensitivity_measure == "E-value"
    assert effect.sensitivity == pytest.approx(
        effects_models.e_value_of(high_share / low_share), rel=1e-6)


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_a_yes_no_target_s_interval_is_at_the_run_s_level_as_statsmodels(level: float) -> None:
    table = _delivery_table()
    effect = _one(_effects_of(table, [_true_graph()], ["on time"], level=level))
    difference, standard_error, _, _ = _statsmodels_standardized(table, effect.contrast_values)
    reach = stats.norm.ppf(1 - (1 - level) / 2) * standard_error

    assert effect.interval == pytest.approx((100 * (difference - reach),
                                             100 * (difference + reach)), rel=1e-5)
    assert f"{level:.0%} interval" in effect.claim


def test_a_yes_no_target_s_interval_covers_the_planted_standardized_change() -> None:

    table = _delivery_table()
    effect = _one(_effects_of(table, [_true_graph()], ["on time"]))
    low, high = effect.contrast_values
    distance = table["distance"].to_numpy()
    planted = np.mean(special.expit(_on_time_linear(np.full(len(table), high), distance))
                      - special.expit(_on_time_linear(np.full(len(table), low), distance)))

    assert effect.interval[0] < 100 * planted < effect.interval[1]


# --- A Node with no Unit key: clustered by day ------------------------------------------------

def _staffing_table(days: int, seed: int = 5) -> pd.DataFrame:
    """One row per Unit, each passing on one of `days` days and taking that day's staff."""
    rng = np.random.default_rng(seed)
    staff = rng.normal(10.0, 2.0, days)
    shock = rng.normal(0.0, 0.5, days)
    day = np.repeat(np.arange(days), UNITS_A_DAY)
    first_day = np.datetime64("2025-01-06")
    return pd.DataFrame({
        "staff": staff[day],
        "staffing: day read for delivery": first_day + day.astype("timedelta64[D]"),
        "delivery days": 5.0 + PER_STAFF * staff[day] + shock[day]
        + rng.normal(0.0, 1.0, len(day))})


def _staffing_graph() -> CausalGraph:
    staffing = _node("staffing", ["staff"], ["staff"], unit_key=None)
    return CausalGraph(version="causal-graph-1", nodes=[staffing, _delivery()],
                       edges=[("staffing", "delivery")])


def _staffing_effect(days: int) -> effects_models.NodeEffect:
    return _one(_effects_of(_staffing_table(days), [_staffing_graph()], ["delivery days"],
                            day_columns={"staffing": "staffing: day read for delivery"}))


def test_an_effect_clustered_by_shared_rows_names_their_dataset() -> None:
    table = _staffing_table(20)
    read = "staffing: day read for delivery"
    # A dataset with no times: the place of the row each Unit read, in numbers.
    table[read] = pd.factorize(table[read])[0].astype(float)
    effect = _one(_effects_of(table, [_staffing_graph()], ["delivery days"],
                              day_columns={"staffing": read}))
    [dataset] = _staffing_graph().nodes[0].datasets
    assert (f"on 20 shared rows of {dataset.dataset}, standard errors clustered by shared row"
            in effect.claim)
    assert any(sentence.startswith(f"Only 20 shared rows of {dataset.dataset} stand behind")
               for sentence in effect.sentences)


def test_a_keyless_node_s_effect_is_clustered_by_day_with_t_on_days_less_one() -> None:
    table = _staffing_table(60)
    effect = _staffing_effect(60)
    design = sm.add_constant(table["staff"].to_numpy())
    days = table["staffing: day read for delivery"].to_numpy()
    fitted = sm.OLS(table["delivery days"].to_numpy(), design).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(days)[0]})
    low, high = effect.contrast_values
    reach = stats.t.ppf(0.975, 59) * fitted.bse[1] * (high - low)

    assert effect.standard_error_kind == "clustered"
    assert effect.days == 60
    assert effect.estimate == pytest.approx(fitted.params[1] * (high - low), rel=1e-8)
    assert effect.interval == pytest.approx((effect.estimate - reach, effect.estimate + reach),
                                            rel=1e-6)
    assert "Units passing on days with staff" in effect.claim
    assert "on 60 days" in effect.claim


def test_the_cluster_warning_fires_under_30_days_and_not_at_30() -> None:
    def warned(effect: effects_models.NodeEffect) -> bool:
        return any("days stand behind this estimate" in sentence
                   for sentence in effect.sentences)

    assert warned(_staffing_effect(20))
    assert not warned(_staffing_effect(30))


def test_a_keyless_node_without_its_day_column_is_refused() -> None:
    with pytest.raises(Refused, match="staffing"):
        _effects_of(_staffing_table(40), [_staffing_graph()], ["delivery days"])


# --- Segments and the multiplicity family -----------------------------------------------------

def test_each_named_segment_gets_its_effect_with_benjamini_hochberg_across_the_family() -> None:
    table = _delivery_table()
    segments = {"north": (table["site"] == "north").to_numpy(),
                "south": (table["site"] == "south").to_numpy()}
    graphs = [_true_graph(["pick hours", "rushed"]), _graph_without_the_region()]
    effects = _effects_of(table, graphs, ["delivery days"], segments=segments)

    assert [effect.segment for effect in effects[:3]] == [
        effects_models.EVERY_UNIT, "north", "south"]
    assert len(effects) == 9
    assert _one(effects, graph="causal-graph-1", exposure="pick hours", segment="north").n == (
        segments["north"].sum())
    assert [effect.adjusted_p_value for effect in effects] == pytest.approx(
        benjamini_hochberg_adjusted([effect.p_value for effect in effects]))


def test_each_target_is_its_own_family() -> None:
    table = _delivery_table()
    effects = _effects_of(table, [_true_graph()], ["delivery days", "on time"])

    for effect in effects:
        assert effect.adjusted_p_value == pytest.approx(effect.p_value)


def test_a_segment_whose_rows_don_t_line_up_with_the_table_is_refused() -> None:
    with pytest.raises(Refused, match="north"):
        _effects_of(_delivery_table(), [_true_graph()], ["delivery days"],
                    segments={"north": np.ones(10, dtype=bool)})


# --- What can't be estimated, and why -------------------------------------------------------

def _graph_with_an_unmeasured_confounder() -> CausalGraph:
    market = Node(name="market", can_be_measured=False)
    return CausalGraph(version="causal-graph-5", nodes=[market, _pick(), _delivery()],
                       edges=[("market", "pick"), ("market", "delivery"),
                              ("pick", "delivery")])


def test_an_effect_an_unmeasured_node_blocks_says_why_and_has_no_estimate() -> None:
    effect = _one(_effects_of(_delivery_table(), [_graph_with_an_unmeasured_confounder()],
                              ["delivery days"]))

    assert "market" in effect.why_not_estimated
    assert math.isnan(effect.estimate)
    assert effect.claim == ""


def test_an_exposure_whose_quartiles_are_equal_is_not_estimated() -> None:
    table = _delivery_table()
    table["pick hours"] = np.where(np.arange(len(table)) % 10 == 0, 3.0, 2.0)
    effect = _one(_effects_of(table, [_true_graph()], ["delivery days"]))

    assert "25th and 75th percentiles are both 2" in effect.why_not_estimated


def test_effects_not_estimated_count_in_no_family() -> None:
    effects = _effects_of(_delivery_table(),
                          [_true_graph(), _graph_with_an_unmeasured_confounder()],
                          ["delivery days"])

    assert math.isnan(effects[1].adjusted_p_value)
    assert effects[0].adjusted_p_value == pytest.approx(effects[0].p_value)


# --- A category exposure: each level against the best ---------------------------------------

# The planted shift in delivery days at each site; east, the lowest, is the best.
SITE_SHIFT = {"north": 1.0, "south": 1.5, "east": 0.0}
# Delivery days per unit of distance, which also steers orders to the east site.
SITE_DISTANCE_SLOPE = 0.6
# The planted share of orders on time at each site; east, the highest, is the best.
SITE_ON_TIME = {"north": 0.70, "south": 0.60, "east": 0.85}


def _sites_table(seed: int = 11, units: int = 4_000) -> pd.DataFrame:
    """Orders whose site is steered by distance, a confounder: far orders mostly go east, so
    east's raw delivery days are the longest though its own shift is the smallest. `on time`
    is drawn from each site's planted share alone."""
    rng = np.random.default_rng(seed)
    distance = rng.normal(10.0, 3.0, units)
    steer = distance + rng.normal(0.0, 2.0, units)
    site = np.where(steer > 11.5, "east", np.where(steer < 8.5, "north", "south"))
    shift = np.array([SITE_SHIFT[name] for name in site])
    on_time_share = np.array([SITE_ON_TIME[name] for name in site])
    return pd.DataFrame({
        "distance": distance,
        "site": site,
        "delivery days": (2.0 + SITE_DISTANCE_SLOPE * distance + shift
                          + rng.normal(0.0, 1.0, units)),
        "on time": rng.random(units) < on_time_share})


def _sites_graph(with_the_market: bool = True) -> CausalGraph:
    """Distance (the market) steers the site and moves the delivery; the site moves the
    delivery. Without the market, the graph leaves out the confounder."""
    market = [_node("market", ["distance"])] if with_the_market else []
    edges = [("market", "choice"), ("market", "delivery")] if with_the_market else []
    return CausalGraph(version="causal-graph-7",
                       nodes=[*market, _node("choice", ["site"], ["site"]), _delivery()],
                       edges=[*edges, ("choice", "delivery")])


def _site_effect(target: str, better: dict[str, str] | None = None,
                 graph: CausalGraph | None = None) -> effects_models.NodeEffect:
    """The site's effect on `target` under `graph` (the sites graph by default), every Unit,
    with the direction that is better for each Target `better` names."""
    if graph is None:
        graph = _sites_graph()
    effects = effects_models.node_effects_of(
        _sites_table(), [graph], targets=[target], day_columns={}, dropped_out_share=0.0,
        segments={}, level=0.95, better_of=better)
    return _one(effects, exposure="site", segment=effects_models.EVERY_UNIT)


def test_a_category_exposure_is_estimated_in_place_of_the_old_refusal() -> None:
    effect = _site_effect("delivery days", {"delivery days": "lower"})

    assert effect.why_not_estimated == ""
    assert effect.comparison is not None
    assert set(effect.comparison.table["level"]) == set(SITE_SHIFT)


def test_the_planted_best_level_is_read_after_the_adjustment_set() -> None:
    comparison = _site_effect("delivery days", {"delivery days": "lower"}).comparison
    table = comparison.table.set_index("level")

    assert comparison.best == "east"
    assert not table.loc["north", "tied_for_best"]
    assert not table.loc["south", "tied_for_best"]
    for level in ("north", "south"):
        planted = SITE_SHIFT[level] - SITE_SHIFT["east"]
        assert table.loc[level, "low"] < planted < table.loc[level, "high"], level


def test_a_graph_that_leaves_out_the_confounder_misses_the_planted_best_level() -> None:
    comparison = _site_effect("delivery days", {"delivery days": "lower"},
                              _sites_graph(with_the_market=False)).comparison

    assert comparison.best != "east"


def test_a_yes_no_target_s_best_level_is_its_highest_share_when_higher_is_better() -> None:
    comparison = _site_effect("on time", {"on time": "higher"}).comparison

    assert comparison.best == "east"
    assert comparison.spread_note != ""


def test_the_claim_names_the_best_level_inside_the_drawn_graph_conditional() -> None:
    effect = _site_effect("delivery days", {"delivery days": "lower"})
    text = " ".join([effect.claim, *effect.sentences])

    assert effect.claim.startswith(f"{wording.GRAPH_CONDITIONAL}, ")
    assert "site east, the best site" in text
    for level in ("north", "south"):
        assert f"site {level}" in text
    for sentence in [effect.claim, *effect.sentences]:
        assert wording.banned_phrases_in(sentence, is_effects=True,
                                         inside_conditional=False) == [], sentence


def test_where_levels_tie_for_best_the_claim_says_tied_for_best(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # North's own shift planted the same as east's: the data can't separate the two, so the
    # claim says "tied for best", never "the best site" flatly (the user's answer of
    # 2026-12-09, Q24).
    monkeypatch.setitem(SITE_SHIFT, "north", SITE_SHIFT["east"])
    effect = _site_effect("delivery days", {"delivery days": "lower"})
    tied = set(effect.comparison.table.loc[effect.comparison.table["tied_for_best"], "level"])
    assert tied == {"east", "north"}, effect.comparison.table
    text = " ".join([effect.claim, *effect.sentences])

    assert "tied for best" in text, text
    assert "the best site" not in text, text


def test_a_level_is_higher_or_lower_only_where_its_interval_leaves_out_0(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(SITE_SHIFT, "north", SITE_SHIFT["east"])
    effect = _site_effect("delivery days", {"delivery days": "lower"})
    text = " ".join([effect.claim, *effect.sentences])
    levels = effect.comparison.table.set_index("level")
    others = [level for level in levels.index if level != effect.comparison.reference]
    assert {bool(levels.at[level, "low"] <= 0 <= levels.at[level, "high"])
            for level in others} == {True, False}
    for level in others:
        is_unclear = levels.at[level, "low"] <= 0 <= levels.at[level, "high"]
        assert (f"site {level} isn't clearly higher or lower" in text) == is_unclear
        assert (f"site {level} would be" in text) != is_unclear


def test_with_no_direction_named_the_most_rows_level_is_the_reference_none_the_best() -> None:
    effect = _site_effect("delivery days")
    most_rows = _sites_table()["site"].value_counts().idxmax()

    assert effect.why_not_estimated == ""
    assert effect.comparison.best is None
    assert effect.comparison.reference == most_rows
    assert effect.comparison.warnings
    assert "the best site" not in " ".join([effect.claim, *effect.sentences])


def _site_effect_again(table: pd.DataFrame, earlier: tuple[str, str], target: str,
                       better: dict[str, str] | None = None) -> effects_models.NodeEffect:
    """The site's effect on `target` on the new rows of `table`, comparing the two sites an
    `earlier` estimate did."""
    key = ("causal-graph-7", "choice", "site", target)
    return _one(effects_models.node_effects_of(
        table, [_sites_graph()], targets=[target], day_columns={}, dropped_out_share=0.0,
        segments={}, level=0.95, better_of=better, earlier_contrasts={key: earlier}))


@pytest.mark.parametrize(("target", "better", "planted"), [
    ("delivery days", {"delivery days": "lower"}, SITE_SHIFT["north"] - SITE_SHIFT["south"]),
    ("delivery days", None, SITE_SHIFT["north"] - SITE_SHIFT["south"]),
    ("on time", {"on time": "higher"}, 100 * (SITE_ON_TIME["north"] - SITE_ON_TIME["south"]))])
def test_an_estimate_made_again_compares_the_two_levels_the_earlier_one_did(
        target: str, better: dict[str, str] | None, planted: float) -> None:
    # On these rows south is neither the best site nor the one north is furthest from.
    again = _site_effect_again(_sites_table(seed=5), ("north", "south"), target, better)
    text = " ".join([again.claim, *again.sentences])

    assert again.levels_compared == ("north", "south")
    assert again.contrast == "site north rather than site south"
    assert again.interval[0] < planted < again.interval[1]
    assert again.comparison.best is None
    assert "site south, the site the earlier estimate compared with" in again.claim
    assert "the best site" not in text and "tied for best" not in text
    assert "with the most rows" not in text


def test_an_estimate_names_the_two_levels_it_compared() -> None:
    effect = _site_effect("delivery days", {"delivery days": "lower"})
    assert effect.levels_compared == ("south", "east")
    assert effect.contrast == "site south rather than site east"
    number = _one(_effects_of(_delivery_table(), [_true_graph()], ["delivery days"]))
    assert number.levels_compared is None


@pytest.mark.parametrize("missing", ["north", "south"])
def test_an_estimate_made_again_without_one_of_its_levels_says_so(missing: str) -> None:
    table = _sites_table(seed=5)
    table = table[table["site"] != missing].reset_index(drop=True)
    again = _site_effect_again(table, ("north", "south"), "delivery days")

    assert math.isnan(again.estimate)
    assert again.why_not_estimated == (
        f"The earlier estimate compared site north with site south, and no Unit here that the "
        f"model can use has site {missing}, so the two can't be compared again.")


def test_an_estimate_made_again_keeps_its_two_levels_apart_from_other() -> None:
    # Twelve sites, the two compared before being those with the fewest rows here.
    rng = np.random.default_rng(3)
    names = [f"s{place:02d}" for place in range(12)]
    site = np.repeat(names, [300] * 10 + [60, 50])
    table = pd.DataFrame({"distance": rng.normal(10.0, 3.0, len(site)), "site": site,
                          "delivery days": rng.normal(5.0, 1.0, len(site))
                          + 2.0 * (site == "s11")})
    again = _site_effect_again(table, ("s11", "s10"), "delivery days")

    assert again.levels_compared == ("s11", "s10")
    assert again.interval[0] < 2.0 < again.interval[1]
    shown = again.comparison.table["level"].tolist()
    assert len(shown) == 8 and {"s10", "s11", "Other"} <= set(shown)


def _site_comparison_job(units: int) -> Callable[[], object]:
    """The site's comparison with the best on `units` orders, its table made beforehand."""
    table = _sites_table(units=units)
    graph = _sites_graph()
    return lambda: effects_models.node_effects_of(
        table, [graph], targets=["delivery days"], day_columns={}, dropped_out_share=0.0,
        segments={}, level=0.95, better_of={"delivery days": "lower"})


@pytest.mark.slow
@pytest.mark.scaling
def test_a_category_exposure_s_comparison_time_scales_as_rows_double() -> None:
    check_time_scales(_site_comparison_job, ROWS)


# --- The sensitivity measures ----------------------------------------------------------------

def test_the_e_value_holds_vanderweele_and_ding_s_worked_example() -> None:
    assert effects_models.e_value_of(3.9) == pytest.approx(7.26, abs=0.005)
    assert effects_models.interval_e_value_of((1.8, 8.7)) == pytest.approx(3.0)


def test_a_risk_ratio_below_one_is_inverted_first() -> None:
    assert effects_models.e_value_of(0.8) == pytest.approx(effects_models.e_value_of(1.25))
    assert effects_models.interval_e_value_of((0.5, 0.8)) == pytest.approx(
        effects_models.e_value_of(1.25))


def test_an_interval_that_holds_one_has_an_e_value_of_one() -> None:
    assert effects_models.interval_e_value_of((0.9, 1.4)) == 1.0


def test_a_risk_ratio_of_zero_or_less_is_refused() -> None:
    with pytest.raises(Refused, match="risk ratio"):
        effects_models.e_value_of(0.0)


def test_the_robustness_value_holds_cinelli_and_hazlett_s_darfur_example() -> None:
    # sensemakr's vignette: "directlyharmed", t = 4.18445 on 783 degrees of freedom.
    assert effects_models.robustness_value_of(4.18445, 783) == pytest.approx(0.139, abs=5e-4)
    assert effects_models.interval_robustness_value_of(4.18445, 783,
                                                       level=0.95) == pytest.approx(
        0.076, abs=5e-4)


def test_the_robustness_value_is_zero_for_a_zero_t_and_its_interval_s_for_a_small_one() -> None:
    assert effects_models.robustness_value_of(0.0, 100) == 0.0
    assert effects_models.interval_robustness_value_of(1.5, 100, level=0.95) == 0.0


def test_a_huge_t_takes_the_extreme_robustness_value_for_its_interval() -> None:
    t_statistic, residual_df = 60.0, 50
    f = t_statistic / math.sqrt(residual_df)
    critical = stats.t.ppf(0.975, residual_df - 1) / math.sqrt(residual_df - 1)

    assert effects_models.interval_robustness_value_of(t_statistic, residual_df,
                                                       level=0.95) == (
        pytest.approx((f**2 - critical**2) / (1 + f**2)))


# --- The words a user reads -----------------------------------------------------------------

def _every_kind_of_effect() -> list[effects_models.NodeEffect]:
    """An effect of each kind: measured and yes/no exposures, numeric and yes/no Targets, per
    Segment, keyless with too few days, not estimable, and a category exposure."""
    table = _delivery_table()
    segments = {"north": (table["site"] == "north").to_numpy()}
    category_graph = CausalGraph(
        version="causal-graph-6",
        nodes=[_node("region", ["distance", "site"], ["site"]), _pick(), _delivery()],
        edges=[("region", "pick"), ("region", "delivery"), ("pick", "delivery")])
    graphs = [_true_graph(["pick hours", "rushed"]), _graph_with_an_unmeasured_confounder(),
              category_graph]
    effects = _effects_of(table, graphs, ["delivery days", "on time"], segments=segments,
                          dropped_out_share=0.125)
    return effects + [_staffing_effect(20)]


def test_every_claim_opens_inside_the_drawn_graph_conditional() -> None:
    for effect in _every_kind_of_effect():
        if effect.why_not_estimated == "":
            assert effect.claim.startswith(f"{wording.GRAPH_CONDITIONAL}, ")


def test_every_sentence_passes_the_banned_wording_check_as_effects() -> None:
    for effect in _every_kind_of_effect():
        for text in [effect.claim, *effect.sentences, effect.why_not_estimated]:
            assert wording.banned_phrases_in(text, is_effects=True,
                                             inside_conditional=False) == [], text


def test_the_claim_says_the_change_in_business_units_its_interval_and_n() -> None:
    table = _delivery_table()
    effect = _one(_effects_of(table, [_true_graph()], ["delivery days"]))
    on_time = _one(_effects_of(table, [_true_graph()], ["on time"]))

    assert "moving pick hours from" in effect.claim
    assert "(its 25th to 75th percentile)" in effect.claim
    assert "with distance and site held fixed" in effect.claim
    assert "changes delivery days by" in effect.claim
    assert "95% interval" in effect.claim
    assert "n = 4,000 Units" in effect.claim
    assert "percentage points" in on_time.claim


def test_the_share_of_units_that_dropped_out_is_said_but_not_for_reaching_the_end() -> None:
    table = _delivery_table()
    table[REACHED_THE_END] = table["on time"]
    effects = _effects_of(table, [_true_graph()], ["delivery days", REACHED_THE_END],
                          dropped_out_share=0.25)

    def says_dropped_out(effect: effects_models.NodeEffect) -> bool:
        return any(sentence.startswith("25.0% of the run's Units")
                   for sentence in effect.sentences)

    assert says_dropped_out(effects[0])
    assert not says_dropped_out(effects[1])


@pytest.mark.parametrize("has_unmatched_units", [False, True])
def test_units_missing_from_the_end_are_said_to_be_unmatched_only_where_some_are(
        has_unmatched_units: bool) -> None:
    effects = effects_models.node_effects_of(
        _delivery_table(), [_true_graph()], targets=["delivery days"], day_columns={},
        dropped_out_share=0.25, segments={}, level=0.95,
        has_unmatched_units=has_unmatched_units)
    [sentence] = [sentence for sentence in effects[0].sentences
                  if sentence.startswith("25.0% of the run's Units")]
    assert ("weren't matched" in sentence) == has_unmatched_units
    assert "hadn't reached" in sentence


def test_the_formulas_are_checked_so_no_sensitivity_sentence_says_otherwise() -> None:
    effect = _one(_effects_of(_delivery_table(), [_true_graph()], ["delivery days"]))

    assert effects_models.SENSITIVITY_FORMULAS_CHECKED
    assert any("(its robustness value)" in sentence for sentence in effect.sentences)
    assert not any("not yet checked" in sentence for sentence in effect.sentences)


def test_a_segment_s_claim_names_it() -> None:
    table = _delivery_table()
    effects = _effects_of(table, [_true_graph()], ["delivery days"],
                          segments={"north": (table["site"] == "north").to_numpy()})

    assert "among Units in the Segment north" in _one(effects, segment="north").claim


# --- The table the findings graph draws -------------------------------------------------------

def test_the_effects_table_has_a_row_per_effect_and_the_findings_graph_draws_it() -> None:
    effects = _effects_of(_delivery_table(),
                          [_true_graph(), _graph_with_an_unmeasured_confounder()],
                          ["delivery days"])
    table = effects_models.effects_table_of(effects)
    chart = effects_chart(table[table["segment"] == effects_models.EVERY_UNIT],
                          "delivery days", "days", "graph:effects", drawn_for=DRAWN_FOR)

    assert list(table["graph"]) == ["causal-graph-1", "causal-graph-5"]
    assert table["note"].iloc[1] == effects[1].why_not_estimated
    assert table["estimate"].iloc[0] == effects[0].estimate
    assert (table["low"].iloc[0], table["high"].iloc[0]) == effects[0].interval
    assert chart.artifact.svg.count('class="dot"') == 1


# --- Added after review ---------------------------------------------------------------------

def test_each_segment_s_estimate_uses_the_every_unit_contrast() -> None:
    table = _delivery_table()
    effects = _effects_of(table, [_true_graph()], ["delivery days"],
                          segments={"north": (table["site"] == "north").to_numpy()})

    assert _one(effects, segment="north").contrast_values == (
        _one(effects, segment=effects_models.EVERY_UNIT).contrast_values)


def test_a_keyless_node_held_fixed_clusters_the_model_by_day() -> None:
    table = _staffing_table(60)
    rng = np.random.default_rng(9)
    table["rushed"] = rng.random(len(table)) < special.expit(table["staff"] - 10.0)
    table["delivery days"] += 0.8 * table["rushed"]
    staffing = _node("staffing", ["staff"], unit_key=None)
    graph = CausalGraph(version="causal-graph-1",
                        nodes=[staffing, _node("pick", ["rushed"], ["rushed"]), _delivery()],
                        edges=[("staffing", "pick"), ("staffing", "delivery"),
                               ("pick", "delivery")])
    effect = _one(_effects_of(table, [graph], ["delivery days"],
                              day_columns={"staffing": "staffing: day read for delivery"}))

    assert effect.adjustment == ["staff"]
    assert effect.standard_error_kind == "clustered"
    assert effect.days == 60
    # rushed's own Node has a Unit key, so its claim speaks of Units, not of days.
    assert "moving rushed from no to yes, with staff held fixed, changes" in effect.claim
    assert "passing on days" not in effect.claim


def test_a_yes_no_target_s_ratio_of_shares_and_its_interval_are_given() -> None:
    table = _delivery_table()
    effect = _one(_effects_of(table, [_true_graph()], ["on time"]))
    _, _, low_share, high_share = _statsmodels_standardized(table, effect.contrast_values)

    assert effect.risk_ratio == pytest.approx(high_share / low_share, rel=1e-6)
    assert effect.risk_ratio_interval[0] < effect.risk_ratio < effect.risk_ratio_interval[1]
    assert effect.interval_sensitivity == pytest.approx(
        effects_models.interval_e_value_of(effect.risk_ratio_interval))
    assert any(sentence.startswith("At the high end of the contrast, the share where on time")
               for sentence in effect.sentences)


def test_the_first_sentence_gives_the_p_value_and_its_adjusted_value() -> None:
    effects = _effects_of(_delivery_table(), [_true_graph(["pick hours", "rushed"])],
                          ["delivery days"])

    assert effects[1].sentences[0].startswith(p_value_text(effects[1].p_value))
    assert "across the run's 2 estimates on delivery days (Benjamini-Hochberg)" in (
        effects[1].sentences[0])


def test_the_claim_rounds_the_change_to_two_figures_of_its_interval_s_width() -> None:
    effect = _one(_effects_of(_delivery_table(), [_true_graph()], ["delivery days"]))

    assert "changes delivery days by 0.96 (95% interval 0.90 to 1.02; n = 4,000 Units)" in (
        effect.claim)


def test_a_keyless_claim_says_nothing_is_held_fixed_where_nothing_is() -> None:
    assert "with nothing held fixed" in _staffing_effect(60).claim


@pytest.mark.parametrize(("estimate", "interval", "shown"), [
    (5.801, (0.02192, 11.58), "5.80 percentage points (95% interval 0.02 to 11.58"),
    (-5.475, (-10.82, -0.1317), "−5.5 percentage points (95% interval −10.8 to −0.1"),
])
def test_a_compact_effect_interval_preserves_a_nonzero_bound(
        estimate: float, interval: tuple[float, float], shown: str) -> None:
    rendered = effects_models.estimate_text(estimate, interval, n=500, level=0.95,
                                             units="percentage points")
    assert rendered.startswith(shown)


def test_a_target_s_only_estimate_says_adjusting_leaves_its_p_value_as_it_is() -> None:
    effect = _one(_effects_of(_delivery_table(), [_true_graph()], ["delivery days"]))

    assert "It is the run's only estimate on delivery days" in effect.sentences[0]
    assert effect.adjusted_p_value == pytest.approx(effect.p_value)


def test_the_e_value_sentence_closes_its_held_fixed_clause_with_a_comma() -> None:
    effect = _one(_effects_of(_delivery_table(), [_true_graph()], ["on time"]))

    assert "something not measured, beyond distance and site, would have to make on time" in (
        " ".join(effect.sentences))


# --- Added by the cleanup after build 43 ------------------------------------------------------

def test_an_earlier_contrast_is_moved_across_on_new_rows_and_the_claim_says_so() -> None:
    table = _delivery_table()
    earlier = _one(_effects_of(table, [_true_graph()], ["delivery days"]))
    new_rows = _delivery_table(seed=11, units=1_000)
    key = ("causal-graph-1", "pick", "pick hours", "delivery days")
    again = effects_models.node_effects_of(
        new_rows, [_true_graph()], targets=["delivery days"], day_columns={},
        dropped_out_share=0.0, segments={"north": (new_rows["site"] == "north").to_numpy()},
        earlier_contrasts={key: earlier.contrast_values}, level=0.95)
    found_here = _one(_effects_of(new_rows, [_true_graph()], ["delivery days"]))

    assert [effect.contrast_values for effect in again] == [earlier.contrast_values] * 2
    assert found_here.contrast_values != earlier.contrast_values
    assert "(its 25th to 75th percentile in the earlier estimate)" in again[0].claim
    assert again[0].contrast.endswith("its 25th to 75th percentile in the earlier estimate")


def test_an_earlier_contrast_for_another_target_is_not_used() -> None:
    table = _delivery_table()
    key = ("causal-graph-1", "pick", "pick hours", "on time")
    effect = _one(effects_models.node_effects_of(
        table, [_true_graph()], targets=["delivery days"], day_columns={},
        dropped_out_share=0.0, segments={}, earlier_contrasts={key: (0.0, 100.0)}, level=0.95))

    quartiles = _quartiles_of(table["pick hours"].to_numpy())
    assert effect.contrast_values == pytest.approx(quartiles)
    assert "in the earlier estimate" not in effect.claim


def test_an_estimate_under_a_graph_with_no_path_is_worded_as_a_check_of_the_graph() -> None:
    graph = CausalGraph(version="causal-graph-7",
                        nodes=[_region(), _pick(), _node("complaint", ["complaints"]),
                               _delivery()],
                        edges=[("region", "pick"), ("region", "delivery"),
                               ("pick", "complaint")])
    effect = _one(_effects_of(_delivery_table(), [graph], ["delivery days"]))

    assert effect.claim.startswith(f"{wording.GRAPH_CONDITIONAL}, moving pick hours from ")
    assert ('leaves delivery days as it is, since causal-graph-7 draws no path from "pick" '
            in effect.claim)
    assert "as a check of that graph, with distance and site held fixed, delivery days " in (
        effect.claim)
    assert effect.claim.endswith("where it should stay near 0.")
    assert wording.banned_phrases_in(effect.claim, is_effects=True,
                                     inside_conditional=False) == []


CI_WORD = re.compile(r"\bCI\b")


def test_every_interval_effects_writes_is_called_an_interval_never_a_ci() -> None:
    # 15's reader, stop 10 (build ticket 17 of report-readability-build): one number was
    # given as "95% CI" in one place and "95% interval" in the next; a Report has one name.
    far_table, far_graph = _graph_with_a_precision_node(3, confounds=True)
    written = [
        effects_models.estimate_text(1.0, (0.5, 1.5), n=500, level=0.95),
        effects_models.difference_text(0.03, (-0.07, 0.13), level=0.90),
        *_one(_effects_of(_delivery_table(), [_true_graph()], ["on time"])).sentences,
        *_one(_effects_of(far_table, [far_graph], ["delivery days"])).sentences]
    assert written[0] == "1.0 (95% interval 0.5 to 1.5; n = 500 Units)"
    assert written[1] == "0.03 (90% interval −0.07 to 0.13)"
    assert any("smallest set" in sentence for sentence in written)
    assert any(sentence.startswith("At the high end of the contrast") for sentence in written)
    for sentence in written:
        assert not CI_WORD.search(sentence), sentence


def test_an_estimate_rounds_to_its_interval_and_never_shows_minus_zero() -> None:
    assert effects_models.estimate_text(-0.04, (-1.0, 0.9), n=500, level=0.95) == (
        "0.0 (95% interval −1.0 to 0.9; n = 500 Units)")
    assert effects_models.estimate_text(
        -3.14159, (-4.2, -2.1), n=1_200, units="percentage points", days=40, level=0.95) == (
        "−3.1 percentage points (95% interval −4.2 to −2.1; n = 1,200 Units on 40 days, "
        "standard errors clustered by day)")


def test_the_robustness_sentence_says_what_something_unmeasured_would_have_to_explain() -> None:
    effect = _one(_effects_of(_delivery_table(), [_true_graph()], ["delivery days"]))

    assert any(sentence.startswith(
        "To bring this estimate to zero, something not measured, beyond distance and site, "
        f"would have to explain at least {effect.sensitivity:.1%} of "
        "what the model leaves "
        "unexplained in pick hours, and as much in delivery days (its robustness value).")
        for sentence in effect.sentences)


def test_held_within_a_segment_leaves_out_a_column_with_one_value_there() -> None:
    table = _delivery_table()
    table.loc[table.index[:5], "distance"] = np.nan
    adjustment = adjustment_set(_true_graph(), "pick", "pick hours")
    north = table[table["site"] == "north"]

    held = effects_models._held_within(adjustment, north, "north")
    every_unit = effects_models._held_within(adjustment, north, effects_models.EVERY_UNIT)

    assert adjustment.columns == ["distance", "site"]
    assert held.columns == ["distance"]
    assert held.minimal_columns == ["distance"]
    assert every_unit is adjustment


# --- Added by fix wave 3 (0.2 ticket 19's Q11 and Q12) ----------------------------------------

def test_an_estimate_under_a_graph_with_no_path_is_marked_as_a_check_in_its_table() -> None:
    no_path = CausalGraph(version="causal-graph-7",
                          nodes=[_region(), _pick(), _node("complaint", ["complaints"]),
                                 _delivery()],
                          edges=[("region", "pick"), ("region", "delivery"),
                                 ("pick", "complaint")])
    effects = _effects_of(_delivery_table(), [_true_graph(), no_path], ["delivery days"])
    table = effects_models.effects_table_of(effects)

    assert [effect.reaches_target for effect in effects] == [True, False]
    assert list(table["reaches_target"]) == [True, False]


def test_a_difference_from_an_earlier_estimate_combines_both_intervals() -> None:
    # Each standard error is its interval's half-width over 1.96 (0.1 / 1.96 earlier, 0.2 /
    # 1.96 here), the two taken as independent: the difference's half-width is 1.96 times
    # sqrt(se² + se²), here sqrt(0.1² + 0.2²).
    half_width = math.sqrt(0.1**2 + 0.2**2)
    difference, interval = effects_models.difference_from_earlier_of(
        1.15, (0.95, 1.35), None, earlier_estimate=1.0, earlier_interval=(0.9, 1.1),
        earlier_days=None, level=0.95)
    assert difference == pytest.approx(0.15)
    assert interval == pytest.approx((0.15 - half_width, 0.15 + half_width))
    # Outside the earlier interval, yet the two differ by less than chance gives at these
    # sizes: the difference's interval holds 0.
    assert interval[0] < 0.0 < interval[1]
    _, apart = effects_models.difference_from_earlier_of(
        1.3, (1.1, 1.5), None, earlier_estimate=1.0, earlier_interval=(0.9, 1.1),
        earlier_days=None, level=0.95)
    assert apart[0] > 0.0


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_a_difference_reads_and_makes_its_intervals_at_the_run_s_level(level: float) -> None:
    # Both intervals at `level` with a standard error of 1, so the difference's is sqrt(2).
    reach = stats.norm.ppf(1 - (1 - level) / 2)
    _, interval = effects_models.difference_from_earlier_of(
        0.0, (-reach, reach), None, earlier_estimate=0.0, earlier_interval=(-reach, reach),
        earlier_days=None, level=level)
    assert interval == pytest.approx((-reach * math.sqrt(2), reach * math.sqrt(2)))


@pytest.mark.parametrize("level", [0.90, 0.99])
def test_an_estimate_in_words_names_the_run_s_level(level: float) -> None:
    assert f"({level:.0%} interval −1.0 to 0.9; n = 500 Units)" in (
        effects_models.estimate_text(-0.04, (-1.0, 0.9), n=500, level=level))


def test_a_difference_reads_a_clustered_interval_on_the_t_of_its_days_less_one() -> None:
    reach = stats.t.ppf(0.975, 19)
    _, interval = effects_models.difference_from_earlier_of(
        0.0, (-reach, reach), 20, earlier_estimate=0.0,
        earlier_interval=(-1.96, 1.96), earlier_days=None, level=0.95)
    # Both standard errors are 1, so the difference's is sqrt(2).
    assert interval == pytest.approx((-1.96 * math.sqrt(2), 1.96 * math.sqrt(2)), rel=1e-3)


# --- An exposure made from a Node's events --------------------------------------------------

# The planted change in delivery days per visit, for having been, and per hour there.
PER_VISIT = 0.5
HAVING_BEEN = 1.2
PER_HOUR_THERE = 0.3


def _events_table(share_reworked: float = 0.3, seed: int = 17, units: int = 4_000
                  ) -> pd.DataFrame:
    """One row per Unit, with a column made from the events of each of three Nodes. Most Units
    have one visit to Inspection, so its 25th and 75th percentiles are both 1."""
    rng = np.random.default_rng(seed)
    visits = rng.choice([0, 1, 2, 3], units, p=[0.1, 0.7, 0.1, 0.1])
    reworked = rng.random(units) < share_reworked
    hours = rng.uniform(1.0, 9.0, units)
    days = (4.0 + PER_VISIT * visits + HAVING_BEEN * reworked + PER_HOUR_THERE * hours
            + rng.normal(0.0, 1.0, units))
    return pd.DataFrame({"Inspection: count": visits, "Rework: happened": reworked,
                         "Picking: duration in hours": hours, "delivery days": days,
                         "on time": days < 6.5})


def _events_effects(share_reworked: float = 0.3, target: str = "delivery days"
                    ) -> list[effects_models.NodeEffect]:
    """The effect of each Node's column made from its events, each Node drawn into the last."""
    made = {"Inspection": "Inspection: count", "Rework": "Rework: happened",
            "Picking": "Picking: duration in hours"}
    nodes = [_node(name, [column], [column]) for name, column in made.items()]
    drawn = CausalGraph(version="causal-graph-1", nodes=[*nodes, _delivery()],
                        edges=[(name, "delivery") for name in made])
    return _effects_of(_events_table(share_reworked), [drawn], [target])


@pytest.mark.parametrize(("node", "planted"), [
    ("Inspection", PER_VISIT), ("Rework", HAVING_BEEN), ("Picking", PER_HOUR_THERE)])
def test_an_exposure_made_from_events_is_estimated_per_event_or_hour(
        node: str, planted: float) -> None:
    effect = _one(_events_effects(), node=node)

    low, high = effect.contrast_values
    assert high - low == pytest.approx(1.0)
    assert effect.interval[0] < planted < effect.interval[1]
    assert effect.interval[0] > 0


@pytest.mark.parametrize("target", ["delivery days", "on time"])
@pytest.mark.parametrize(("node", "words"), [
    ("Inspection", "each further visit to Inspection"), ("Rework", "having been to Rework"),
    ("Picking", "each further hour from first start to last end at Picking")])
def test_a_claim_names_an_exposure_made_from_events_in_plain_words(
        node: str, words: str, target: str) -> None:
    effect = _one(_events_effects(target=target), node=node)

    assert words in effect.claim
    # Neither the exposure nor what is held fixed is given by its column's name.
    for text in [effect.claim, *effect.sentences]:
        for made in (": count", ": happened", ": duration in hours"):
            assert made not in text
    assert wording.banned_phrases_in(effect.claim, is_effects=True,
                                     inside_conditional=True) == []


@pytest.mark.parametrize("share", [0.005, 0.995])
def test_happened_the_same_for_nearly_every_unit_is_warned_about(share: float) -> None:
    assert "nearly every Unit" in " ".join(
        _one(_events_effects(share), node="Rework").sentences)


@pytest.mark.parametrize("target", ["delivery days", "on time"])
@pytest.mark.parametrize("share", [0.0, 1.0])
def test_happened_the_same_for_every_unit_is_refused_in_plain_words(
        share: float, target: str) -> None:
    # Whether it is the exposure (Rework's) or held fixed (the others').
    for effect in _events_effects(share, target):
        assert "whether the Unit had been to Rework" in effect.why_not_estimated
        assert "Rework: happened" not in effect.why_not_estimated


@pytest.mark.parametrize(("column", "words"), [
    ("Inspection: count", "the number of visits to Inspection"),
    ("Picking: duration in hours", "the hours at Picking")])
def test_an_amount_the_same_for_every_unit_is_refused_in_plain_words(
        column: str, words: str) -> None:
    node = column.partition(":")[0]
    drawn = CausalGraph(version="causal-graph-1", nodes=[_node(node, [column], [column]),
                                                         _delivery()],
                        edges=[(node, "delivery")])
    table = _events_table().assign(**{column: 2})

    refusal = _one(_effects_of(table, [drawn], ["delivery days"]), node=node).why_not_estimated

    assert f"the same value for {words}" in refusal


def test_an_estimate_holding_a_duration_fixed_says_how_many_units_were_never_there() -> None:
    table = _events_table()
    # 400 Units were never at Picking. Another 100 lack the Target, which is a different loss.
    table.loc[:399, "Picking: duration in hours"] = np.nan
    table.loc[400:499, "delivery days"] = np.nan
    made = {"Inspection": "Inspection: count", "Rework": "Rework: happened",
            "Picking": "Picking: duration in hours"}
    drawn = CausalGraph(version="causal-graph-1",
                        nodes=[*[_node(name, [column], [column])
                                 for name, column in made.items()], _delivery()],
                        edges=[(name, "delivery") for name in made])

    effects = _effects_of(table, [drawn], ["delivery days"])

    for node in made:
        effect = _one(effects, node=node)
        assert effect.rows_left_out == 500
        said = [text for text in effect.sentences if "never at Picking" in text]
        assert len(said) == 1, (node, effect.sentences)
        assert "400" in said[0], node


def test_an_estimate_says_how_many_units_an_untimed_event_leaves_out() -> None:
    table = _events_table().astype({"Inspection: count": "float64",
                                    "Rework: happened": "object"})
    # 400 Units have a visit to Inspection with no time, and 90 one to Rework, 30 of them both.
    table.loc[:399, "Inspection: count"] = np.nan
    table.loc[370:459, "Rework: happened"] = None
    table["Rework: happened"] = table["Rework: happened"].astype("boolean")
    made = {"Inspection": "Inspection: count", "Rework": "Rework: happened"}
    drawn = CausalGraph(version="causal-graph-1",
                        nodes=[*[_node(name, [column], [column])
                                 for name, column in made.items()], _delivery()],
                        edges=[(name, "delivery") for name in made])

    effects = _effects_of(table, [drawn], ["delivery days"])

    for node in made:
        effect = _one(effects, node=node)
        assert effect.rows_left_out == 460
        assert "together they leave out 460 Units" in " ".join(effect.sentences)
        for visited, missing in [("Inspection", "400"), ("Rework", "90")]:
            said = [text for text in effect.sentences
                    if f"{missing} Units" in text and visited in text]
            assert len(said) == 1, (node, effect.sentences)
            # They were there, or may have been.
            assert "never at" not in said[0]


def test_a_duration_every_unit_has_leaves_no_unit_to_mention() -> None:
    for effect in _events_effects():
        assert "never at" not in " ".join(effect.sentences)


def test_happened_with_units_enough_on_both_sides_has_no_such_warning() -> None:
    for effect in _events_effects():
        assert effect.sentences
        assert "nearly every Unit" not in " ".join(effect.sentences)


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(effects_models).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == effects_models.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []
