"""Whether an exposure's effect depends on a column at another Node,
`effects_models.effect_dependences_of` (0.6's ticket 28), on synthetic orders drawn from a known
graph with known dependences planted.

Each order comes from a supplier (its `grade`, A or B, and its `moisture`), is baked in an oven
(`temperature`, the exposure, and the `mode` it was baked in), is packed (`wrap`, which follows
temperature) and is inspected (`scrap`, a number, and `cracked`, yes or no). A `line`, whose
`speed` nothing drawn leads to or from, runs beside them. "Exposure" is the column whose effect
is estimated and "modifier" the column that effect may depend on.
"""

from __future__ import annotations

import re
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest
from scipy import special, stats
from statsmodels.stats.proportion import proportion_confint

from eda_helper import effects_models, wording
from eda_helper.graph import AttachedDataset, CausalGraph, Node
from eda_helper.intervals import benjamini_hochberg_adjusted
from scaling import ROWS, check_peak_flat, check_time_scales

ORDERS = 4_000
# How much steeper temperature's effect on scrap is for grade B than for grade A.
STEEPER_FOR_B = 1.0
COLUMNS = {"supplier": ["grade", "moisture"], "line": ["speed"],
           "oven": ["temperature", "mode"], "packing": ["wrap"],
           "inspection": ["scrap", "cracked"]}
EDGES = [("supplier", "oven"), ("supplier", "inspection"), ("oven", "packing"),
         ("oven", "inspection"), ("packing", "inspection")]
# The p-value no additive case may reach.
# A plain product of terms gives the curved ones far less.
CLEARLY_FOUND = 0.001
# The Studies with nothing planted that the false claims are counted over.
STUDIES = 120


def orders(seed: int = 28, rows: int = ORDERS) -> pd.DataFrame:
    """The orders the module docstring describes, one row each, with no dependence planted.
    Temperature follows moisture and not the grade: were it both, a dependence on the grade
    would leave moisture a real look-alike of it."""
    rng = np.random.default_rng(seed)
    grade_b = rng.random(rows) < 0.5
    moisture = rng.normal(0.0, 1.0, rows)
    temperature = 0.6 * moisture + rng.normal(0.0, 0.8, rows)
    wrap = 0.5 * temperature + rng.normal(0.0, 1.0, rows)
    scrap = 0.5 * temperature + 0.3 * moisture + 0.3 * wrap + rng.normal(0.0, 1.0, rows)
    return pd.DataFrame({
        "grade": np.where(grade_b, "B", "A"), "moisture": moisture,
        "speed": rng.normal(0.0, 1.0, rows), "temperature": temperature,
        "mode": rng.choice(["fan", "still"], rows), "wrap": wrap, "scrap": scrap,
        "cracked": rng.random(rows) < special.expit(0.4 * temperature)})


def orders_by_grade(seed: int = 28, rows: int = ORDERS) -> pd.DataFrame:
    """The orders, temperature's effect on scrap planted steeper for grade B."""
    table = orders(seed, rows)
    table["scrap"] += STEEPER_FOR_B * table["temperature"] * (table["grade"] == "B")
    return table


def drawn(exposures: dict[str, list[str]] | None = None, *,
          edges: list[tuple[str, str]] | None = None, before: list[str] | None = None,
          columns: dict[str, list[str]] | None = None, keyless: str = "") -> CausalGraph:
    """The orders' graph, temperature its one exposure unless `exposures` names each Node's.
    `before` are the oven's columns marked as recorded before its exposure, `columns` more
    Nodes' or other columns, and `keyless` a Node with no Unit key."""
    if exposures is None:
        exposures = {"oven": ["temperature"]}
    if columns is None:
        columns = COLUMNS
    nodes = [Node(name=name, exposures=exposures.get(name, []),
                  recorded_before_exposure=(before or []) if name == "oven" else [],
                  datasets=[AttachedDataset(dataset=f"clean-{name}-1", columns=held,
                                            unit_key=None if name == keyless else "order_id")])
             for name, held in columns.items()]
    return CausalGraph(version="causal-graph-1", nodes=nodes,
                       edges=EDGES if edges is None else edges)


def times_of(rows: int, hours: dict[str, float]) -> pd.DataFrame:
    """When each order was first at each Node `hours` names, that many hours after its start."""
    started = pd.Series(pd.date_range("2024-01-01", periods=rows, freq="h"))
    return pd.DataFrame({node: started + pd.Timedelta(hours=after)
                         for node, after in hours.items()})


def dependences_of(table: pd.DataFrame, graph: CausalGraph, target: str = "scrap", *,
                   hours: dict[str, float] | None = None, times: pd.DataFrame | None = None,
                   day_columns: dict[str, str] | None = None, level: float = 0.95
                   ) -> list[effects_models.EffectDependence]:
    """Every pair of an exposure and a modifier on `target` under `graph`. No Node has a time
    unless `hours` or `times` gives one."""
    if times is None:
        times = times_of(len(table), hours or {})
    return effects_models.effect_dependences_of(
        table, [graph], targets=[target], day_columns=day_columns or {}, node_times=times,
        level=level)


def pair(found: list[effects_models.EffectDependence], exposure: str,
         modifier: str) -> effects_models.EffectDependence:
    """The one entry on `exposure` by `modifier`."""
    chosen = [each for each in found if (each.exposure, each.modifier) == (exposure, modifier)]
    assert len(chosen) == 1, [(each.exposure, each.modifier) for each in found]
    return chosen[0]


def pairs_tried(found: list[effects_models.EffectDependence]) -> set[tuple[str, str]]:
    """The (exposure, modifier) pairs that were tested."""
    return {(each.exposure, each.modifier) for each in found if not each.why_not_tested}


def refused_reason(found: list[effects_models.EffectDependence], exposure: str,
                   modifier: str) -> str:
    """Why the pair wasn't tested, after checking that nothing is estimated or claimed for it
    and that the reason names both columns."""
    refused = pair(found, exposure, modifier)
    assert refused.why_not_tested, f"{exposure} was tested by {modifier}"
    assert not refused.is_found
    assert refused.claim == ""
    assert np.isnan([refused.p_value, refused.adjusted_p_value, refused.difference]).all()
    for name in (exposure, modifier):
        assert re.search(rf"\b{name}\b", refused.why_not_tested), refused.why_not_tested
    return refused.why_not_tested


# --- What is found ---------------------------------------------------------------------------


def test_a_planted_dependence_is_found_with_the_difference_between_the_groups() -> None:
    table = orders_by_grade()
    found = dependences_of(table, drawn())
    by_grade = pair(found, "temperature", "grade")
    contrast = np.diff(np.quantile(table["temperature"], [0.25, 0.75]))[0]
    sign = 1 if by_grade.compared[0] == "grade = B" else -1

    assert by_grade.is_found
    low, high = by_grade.interval
    assert low < by_grade.difference < high
    assert low < sign * STEEPER_FOR_B * contrast < high
    assert not pair(found, "temperature", "moisture").is_found


def test_the_groups_effects_come_from_the_one_model_so_the_figures_add_up() -> None:
    by_grade = pair(dependences_of(orders_by_grade(), drawn()), "temperature", "grade")
    assert set(by_grade.group_effects) == {"grade = A", "grade = B"}
    first, second = by_grade.compared
    assert by_grade.difference == pytest.approx(
        by_grade.group_effects[first] - by_grade.group_effects[second])


def test_a_dependence_only_at_both_ends_of_a_number_is_found_by_its_thirds() -> None:
    # The change in effect goes up and comes down again, so a steady change sees none of it.
    table = orders()
    table["scrap"] += 0.4 * table["temperature"] * (table["moisture"] ** 2 - 1)
    by_moisture = pair(dependences_of(table, drawn()), "temperature", "moisture")
    assert by_moisture.is_found
    assert len(by_moisture.group_effects) == 3


def test_a_steady_dependence_on_a_number_is_found() -> None:
    table = orders()
    table["scrap"] += 0.3 * table["temperature"] * table["moisture"]
    assert pair(dependences_of(table, drawn()), "temperature", "moisture").is_found


def test_a_modifier_of_three_levels_is_tested_level_by_level() -> None:
    table = orders()
    table["grade"] = np.random.default_rng(3).choice(["A", "B", "C"], len(table))
    table["scrap"] += STEEPER_FOR_B * table["temperature"] * (table["grade"] == "C")
    by_grade = pair(dependences_of(table, drawn()), "temperature", "grade")
    assert by_grade.is_found
    assert set(by_grade.group_effects) == {"grade = A", "grade = B", "grade = C"}
    assert "grade = C" in by_grade.compared


def curved(shape: str, seed: int, rows: int = ORDERS) -> pd.DataFrame:
    """The orders with one column's own effect on scrap bent and nothing depending on anything:
    the exposure's, which moisture goes with, or moisture's, which the exposure goes with."""
    table = orders(seed, rows)
    bends = {"straight": 0.0,
             "exposure's square": table["temperature"] ** 2,
             "exposure's step": 1.5 * (table["temperature"] > 0.5),
             "modifier's square": table["moisture"] ** 2,
             "modifier's step": 1.5 * (table["moisture"] > 0.5)}
    table["scrap"] += bends[shape]
    return table


SHAPES = ["straight", "exposure's square", "exposure's step", "modifier's square",
          "modifier's step"]


@pytest.mark.parametrize("shape", SHAPES)
def test_a_bent_effect_that_depends_on_nothing_is_not_taken_for_a_dependence(
        shape: str) -> None:
    found = dependences_of(curved(shape, seed=1), drawn())
    assert pairs_tried(found) == {("temperature", "grade"), ("temperature", "moisture"),
                             ("wrap", "temperature")}
    for each in found:
        assert each.why_not_tested or each.p_value > CLEARLY_FOUND, (shape, each.modifier)


@pytest.mark.slow
def test_false_claims_are_as_rare_as_the_level_says_over_many_studies() -> None:
    """The share of Studies, none with a dependence planted, in which any is claimed: the
    correction holds it to 5%, so the count's interval must reach down to that."""
    claimed = 0
    for study in range(STUDIES):
        shape = SHAPES[study % len(SHAPES)]
        found = dependences_of(curved(shape, seed=1_000 + study, rows=2_000), drawn())
        assert pairs_tried(found)
        claimed += any(each.is_found for each in found)
    low, high = proportion_confint(claimed, STUDIES, alpha=0.05, method="wilson")
    print(f"False claims: {claimed} of {STUDIES} Studies, {claimed / STUDIES:.3f} "
          f"(95% interval {low:.3f} to {high:.3f})")
    assert low <= 0.05


# The Studies each modifier's detectable difference is planted in, and those it is read from.
PLANTED_STUDIES = 400
PILOT_STUDIES = 20


def _planted(seed: int, modifier: str, slope: float) -> pd.DataFrame:
    """Orders whose temperature changes scrap by `slope` more for grade B than for A, or for the
    top third of moisture than for the bottom one: in equal steps from third to third and flat
    within each, the pattern a test of the thirds and the steady change finds least often."""
    table = orders(seed=seed, rows=2_000)
    if modifier == "grade":
        share = (table["grade"] == "B").to_numpy(dtype=float)
    else:
        share = np.searchsorted(stats.norm.ppf([1 / 3, 2 / 3]), table["moisture"]) / 2
    table["scrap"] += slope * share * table["temperature"]
    return table


@pytest.mark.slow
@pytest.mark.parametrize("modifier", ["grade", "moisture"])
def test_the_detectable_difference_is_found_80_percent_of_the_time(modifier: str) -> None:
    pilots = [pair(dependences_of(_planted(5_000 + study, modifier, 0.3), drawn()),
                   "temperature", modifier) for study in range(PILOT_STUDIES)]
    slope = float(np.mean([each.detectable / np.ptp(each.contrast_values) for each in pilots]))
    found = sum(pair(dependences_of(_planted(6_000 + study, modifier, slope), drawn()),
                     "temperature", modifier).is_found for study in range(PLANTED_STUDIES))
    low, high = proportion_confint(found, PLANTED_STUDIES, alpha=0.05, method="wilson")
    print(f"Detectable by {modifier}: {slope:.3f} a unit, found in {found} of "
          f"{PLANTED_STUDIES} Studies, {found / PLANTED_STUDIES:.3f} "
          f"(95% interval {low:.3f} to {high:.3f})")
    assert low <= 0.80 <= high


# --- Which columns may be a modifier ---------------------------------------------------------


def test_a_column_the_exposure_may_change_is_refused_and_the_two_swapped() -> None:
    found = dependences_of(orders(), drawn())
    refused_reason(found, "temperature", "wrap")
    # Asked the other way round: does the later column's effect depend on the earlier one?
    assert ("wrap", "temperature") in pairs_tried(found)


def test_a_pair_both_of_whose_columns_are_exposures_is_tried_once() -> None:
    found = dependences_of(orders(), drawn({"oven": ["temperature"], "packing": ["wrap"]}))
    assert pair(found, "wrap", "temperature").why_not_tested == ""
    refused_reason(found, "temperature", "wrap")


def test_no_column_at_the_target_s_node_is_ever_tested() -> None:
    found = dependences_of(orders(), drawn({"oven": ["temperature"], "packing": ["wrap"]}))
    assert pairs_tried(found)
    for exposure, modifier in pairs_tried(found):
        assert not {exposure, modifier} & {"scrap", "cracked"}


def test_a_column_of_the_exposure_s_own_node_must_be_marked_as_recorded_before_it() -> None:
    refused_reason(dependences_of(orders(), drawn()), "temperature", "mode")
    marked = dependences_of(orders(), drawn(before=["mode"]))
    assert ("temperature", "mode") in pairs_tried(marked)


def test_a_node_no_arrow_orders_is_a_modifier_only_where_its_time_comes_first() -> None:
    before = dependences_of(orders(), drawn(), hours={"line": 1, "oven": 2})
    assert ("temperature", "speed") in pairs_tried(before)
    # With no time, or the same time, nothing says which came first.
    for hours in ({"oven": 2}, {"line": 2, "oven": 2}):
        unordered = dependences_of(orders(), drawn(), hours=hours)
        refused_reason(unordered, "temperature", "speed")
        assert ("speed", "temperature") not in pairs_tried(unordered)
    after = dependences_of(orders(), drawn(), hours={"line": 3, "oven": 2})
    refused_reason(after, "temperature", "speed")
    assert ("speed", "temperature") in pairs_tried(after)


def test_a_node_drawn_first_whose_time_comes_later_is_refused_with_the_units_counted() -> None:
    # Half the orders reach the supplier's Node after the oven, against the arrow.
    times = times_of(ORDERS, {"supplier": 1, "oven": 2})
    times.loc[:ORDERS // 2 - 1, "supplier"] += pd.Timedelta(days=2)
    found = dependences_of(orders(), drawn(), times=times)
    for modifier in ("grade", "moisture"):
        assert "2,000" in refused_reason(found, "temperature", modifier)


def test_a_node_drawn_later_whose_time_comes_first_is_not_used() -> None:
    found = dependences_of(orders(), drawn(), hours={"packing": 1, "oven": 2})
    refused_reason(found, "temperature", "wrap")


def test_a_column_that_opens_a_route_nothing_measured_can_close_is_refused() -> None:
    # The buyer and the season aren't measured. Both lead to the line, one of them to the oven
    # and the other to the inspection, so holding speed fixed ties temperature to scrap.
    graph = drawn(edges=[*EDGES, ("buyer", "line"), ("buyer", "oven"), ("season", "line"),
                         ("season", "inspection")])
    hidden = [Node(name=name, can_be_measured=False) for name in ("buyer", "season")]
    graph = CausalGraph(version=graph.version, nodes=[*hidden, *graph.nodes],
                        edges=graph.edges)
    found = dependences_of(orders(), graph, hours={"line": 1, "oven": 2})
    refused_reason(found, "temperature", "speed")
    assert ("temperature", "grade") in pairs_tried(found)


def test_a_category_exposure_s_pairs_are_tested_or_say_why_not() -> None:
    found = dependences_of(orders(), drawn({"oven": ["mode"]}))
    for modifier in ("grade", "moisture"):
        each = pair(found, "mode", modifier)
        assert each.why_not_tested or 0 <= each.p_value <= 1


# --- Counting every pair ---------------------------------------------------------------------


def test_every_pair_tried_counts_in_its_target_s_own_family() -> None:
    table = orders_by_grade()
    graphs = [drawn(), CausalGraph(version="causal-graph-2", nodes=drawn().nodes,
                                   edges=[*EDGES, ("line", "oven")])]
    found = effects_models.effect_dependences_of(
        table, graphs, targets=["scrap", "cracked"], day_columns={},
        node_times=times_of(ORDERS, {}), level=0.95)
    for target in ("scrap", "cracked"):
        family = [each for each in found if each.target == target and not each.why_not_tested]
        # The second graph draws the line before the oven, so it tries speed too.
        assert {each.graph for each in family if each.modifier == "speed"} == {"causal-graph-2"}
        assert len(family) == 7
        assert [each.adjusted_p_value for each in family] == pytest.approx(
            benjamini_hochberg_adjusted([each.p_value for each in family]))
        assert [each.is_found for each in family] == [each.adjusted_p_value <= 0.05
                                                      for each in family]


def test_a_find_is_judged_at_the_run_s_level() -> None:
    table = orders_by_grade()
    at_95 = pair(dependences_of(table, drawn()), "temperature", "grade")
    at_99 = pair(dependences_of(table, drawn(), level=0.99), "temperature", "grade")
    assert at_99.interval[0] < at_95.interval[0] < at_95.interval[1] < at_99.interval[1]
    for each in dependences_of(table, drawn(), level=0.99):
        assert each.is_found == (each.adjusted_p_value <= 0.01)


def test_what_could_be_detected_is_given_and_shrinks_with_more_rows() -> None:
    few = pair(dependences_of(orders(rows=1_000), drawn()), "temperature", "grade")
    many = pair(dependences_of(orders(rows=16_000), drawn()), "temperature", "grade")
    assert 0 < many.detectable < few.detectable / 2
    # The difference a test finds 80% of the time is wider than its interval's half-width.
    assert few.detectable > (few.interval[1] - few.interval[0]) / 2


def test_modifiers_that_go_together_are_listed_as_one_find() -> None:
    table = orders_by_grade()
    # A certificate that nearly always goes with the grade, and a real modifier of its own.
    rng = np.random.default_rng(5)
    same = rng.random(ORDERS) < 0.97
    table["certificate"] = np.where((table["grade"] == "B") == same, "gold", "plain")
    table["scrap"] += 0.5 * table["temperature"] * table["moisture"]
    columns = {**COLUMNS, "supplier": ["grade", "moisture", "certificate"]}
    found = dependences_of(table, drawn(columns=columns))
    claimed = [each for each in found if each.is_found and each.exposure == "temperature"]
    assert {each.modifier for each in claimed} == {"grade", "certificate", "moisture"}
    leads = {each.modifier: each for each in claimed if each.listed_with == ""}
    # The grade, which the dependence was planted on, is the stronger of the two.
    assert set(leads) == {"grade", "moisture"}
    assert pair(found, "temperature", "certificate").listed_with == "grade"
    assert "certificate" in leads["grade"].claim
    assert "certificate" not in leads["moisture"].claim


def test_a_find_made_again_still_names_the_modifiers_listed_with_it() -> None:
    table = orders_by_grade()
    same = np.random.default_rng(5).random(ORDERS) < 0.97
    table["certificate"] = np.where((table["grade"] == "B") == same, "gold", "plain")
    graph = drawn(columns={**COLUMNS, "supplier": ["grade", "moisture", "certificate"]})
    finds = effects_models.dependences_found_in(
        effects_models.dependences_table_of(dependences_of(table, graph)))
    again = effects_models.dependences_again_of(table, [graph], finds, day_columns={},
                                                level=0.95)
    lead = pair(again, "temperature", "grade")
    assert lead.listed_with == ""
    assert "Listed with grade as one find" in lead.claim
    assert "certificate" in lead.claim
    assert pair(again, "temperature", "certificate").listed_with == "grade"


# --- Other Targets and shared days -----------------------------------------------------------


def test_a_yes_no_target_s_difference_is_in_percentage_points() -> None:
    table = orders(rows=8_000)
    is_b = table["grade"] == "B"
    table["cracked"] = (np.random.default_rng(6).random(len(table))
                        < special.expit(1.5 * table["temperature"] * is_b))
    by_grade = pair(dependences_of(table, drawn(), "cracked"), "temperature", "grade")
    assert by_grade.is_found
    assert by_grade.units == effects_models.YES_NO_UNITS
    # Moving temperature across its middle half changes grade B's share by tens of points.
    assert 10 < abs(by_grade.difference) < 100


def test_a_modifier_shared_by_a_day_s_units_has_its_errors_clustered_by_day() -> None:
    days = 100
    table = orders()
    day = np.arange(ORDERS) % days
    table["staff"] = np.random.default_rng(7).normal(0.0, 1.0, days)[day]
    first = pd.Timestamp("2024-01-01")
    table["staffing: day read for oven"] = first + pd.to_timedelta(day, "D")
    graph = drawn(columns={"staffing": ["staff"], **COLUMNS}, keyless="staffing",
                  edges=[*EDGES, ("staffing", "oven")])
    found = dependences_of(table, graph,
                           day_columns={"staffing": "staffing: day read for oven"})
    by_staff = pair(found, "temperature", "staff")
    assert by_staff.standard_error_kind == "clustered"
    assert by_staff.days == days


# --- What is said ----------------------------------------------------------------------------


def test_a_find_s_claim_says_the_effect_differs_not_that_the_modifier_changes_it() -> None:
    claim = pair(dependences_of(orders_by_grade(), drawn()), "temperature", "grade").claim
    assert claim.startswith("If the drawn graph is right and complete, ")
    for name in ("temperature", "grade", "scrap", "95% interval"):
        assert name in claim
    assert re.search(r"doesn't say that changing (the )?grade", claim), claim
    assert wording.banned_phrases_in(claim, is_effects=True, inside_conditional=False) == []


def _made_again(slope_there: float) -> tuple[effects_models.EffectDependence, ...]:
    """The find of temperature by grade, and the same made again on other orders whose grade B
    has `slope_there` of the first ones' extra change."""
    graph = drawn()
    (find,) = [each for each in dependences_of(orders_by_grade(), graph)
               if (each.exposure, each.modifier) == ("temperature", "grade")]
    first, there = orders_by_grade(seed=29), orders(seed=29)
    there["scrap"] += slope_there * (first["scrap"] - there["scrap"])
    (again,) = effects_models.dependences_again_of(there, [graph], [find], day_columns={},
                                                   level=0.95)
    return find, again


def test_a_find_that_shrinks_on_other_rows_is_said_not_to_be_consistent() -> None:
    _, held = _made_again(1.0)
    assert "It is consistent with the earlier estimate on the Confirmation part" in held.claim
    _, shrunk = _made_again(0.0)
    assert ("It is not consistent with the earlier estimate on the Confirmation part"
            in shrunk.claim)
    assert "That interval holds 0" in shrunk.claim


def test_a_find_s_claim_states_no_difference_its_figures_do_not_show() -> None:
    for each in _made_again(0.0):
        assert "This says that the change differs" not in each.claim


def test_a_find_s_claim_gives_its_result_before_how_the_exposure_moves() -> None:
    find, again = _made_again(1.0)
    for each in (find, again):
        first_sentence = each.claim.partition("held fixed.")[0]
        assert "adjustment set" not in each.claim
        assert "earlier estimate" not in first_sentence
        assert first_sentence.index("a difference of") < first_sentence.index("percentile")


def test_a_find_s_claim_leaves_the_question_about_the_graph_to_its_own_table() -> None:
    graph = drawn(edges=[edge for edge in EDGES if edge != ("supplier", "inspection")])
    claim = pair(dependences_of(orders_by_grade(), graph), "temperature", "grade").claim
    assert claim != ""
    assert "?" not in claim


def test_units_are_counted_by_which_node_they_reached_first() -> None:
    day = pd.Timestamp("2024-01-01")
    times = pd.DataFrame({
        "oven": [day, day + pd.Timedelta(days=2), day, pd.NaT],
        "packing": [day + pd.Timedelta(days=1), day, day, day]})
    # One before, one after, one at the same time, and one with no time at the oven.
    assert effects_models.units_by_order(times, "oven", "packing") == (1, 1, 3)
    assert effects_models.units_by_order(times, "oven", "buyer") is None


def test_a_pair_with_nothing_found_claims_nothing() -> None:
    each = pair(dependences_of(orders(), drawn()), "temperature", "grade")
    assert not each.is_found
    assert each.claim == ""


# --- What it costs ---------------------------------------------------------------------------


def _pairs_job(modifiers: int, rows: int = 20_000) -> Callable[[], object]:
    """`modifiers` modifiers of temperature tried on `rows` orders, the table made beforehand.
    The suppliers' columns lead to the oven alone, so no model holds more than the one it
    tries."""
    table = orders(rows=rows)
    drawn_columns = np.random.default_rng(8).normal(0.0, 1.0, (rows, modifiers))
    names = [f"reading {number}" for number in range(modifiers)]
    table = pd.concat([table[["temperature", "scrap"]],
                       pd.DataFrame(drawn_columns, columns=names)], axis=1)
    graph = drawn(columns={"supplier": names, "oven": ["temperature"], "inspection": ["scrap"]},
                  edges=[("supplier", "oven"), ("oven", "inspection")])
    times = times_of(rows, {})
    return lambda: dependences_of(table, graph, times=times)


@pytest.mark.slow
@pytest.mark.scaling
def test_time_scales_as_the_pairs_tried_double() -> None:
    check_time_scales(_pairs_job, (20, 40))


@pytest.mark.slow
@pytest.mark.scaling
def test_time_scales_as_the_rows_double() -> None:
    check_time_scales(lambda rows: _pairs_job(2, rows), ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_memory_peak_stays_flat_as_the_pairs_tried_double() -> None:
    check_peak_flat(_pairs_job, (20, 40))
