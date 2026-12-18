"""Experiment designs, `eda_helper/designs.py`: reading the design (A/B and A/B/n, full
factorials, 2-level fractional factorials with their aliased terms named, randomized blocks as
a fixed term), the effects of the factors (OLS on factors coded -1/+1 with a Type II ANOVA for
a number response, a Logit in percentage points for a yes/no one, Lenth's PSE for an
unreplicated design), and the checks, each a warning: the sample ratio, balance, cell counts,
standard errors clustered by the unit of randomization, the residuals' inputs and intent to
treat.

Each design is synthetic with planted effects of known size, so each estimate is held to what
was planted within a few of its standard errors; the ANOVA table is held to statsmodels'
`anova_lm` on the same coded factors, and Lenth's PSE to a hand count.
"""

from __future__ import annotations

import ast
import inspect
import itertools
from collections.abc import Callable, Mapping
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm

import build_guide
import scaling
import test_registry
from eda_helper import designs, report_experiment, steps_experiment
from eda_helper.refusals import Refused

ROOT = Path(__file__).resolve().parents[2]
SEED = 15
SRM_TEXT = ("check how rows were assigned before reading any effect, since the groups' sizes "
            "differ from the plan more than chance allows")
# The four factors of the 2^(4-1) design and each one's low and high setting.
LEVELS = {"temperature": (150, 180), "pressure": (1, 2), "speed": (10, 20), "catalyst": (0, 1)}
# The planted effects, each high less low, in the response's units.
PLANTED = {"temperature": 4.0, "pressure": -3.0, "temperature x pressure": 2.0}


def columns_of(table: pd.DataFrame) -> dict[str, pd.Series]:
    return {name: table[name] for name in table.columns}


def coded(table: pd.DataFrame, factor: str) -> np.ndarray:
    low, high = LEVELS[factor]
    return np.where(table[factor] == high, 1.0, -1.0)


def fraction(replicates: int, rng: np.random.Generator, *, noise: float = 1.0) -> pd.DataFrame:
    """The 2^(4-1) design with catalyst = temperature x pressure x speed, each run
    `replicates` times, and a response with PLANTED's effects."""
    runs = np.array(list(itertools.product((-1, 1), repeat=3)) * replicates, dtype=float)
    signs = np.column_stack([runs, runs.prod(axis=1)])
    table = pd.DataFrame({factor: np.where(signs[:, i] > 0, high, low)
                          for i, (factor, (low, high)) in enumerate(LEVELS.items())})
    a, b = signs[:, 0], signs[:, 1]
    table["yield"] = 50 + 2.0 * a - 1.5 * b + 1.0 * a * b + rng.normal(0, noise, len(table))
    return table


def full(factors: list[str], replicates: int, rng: np.random.Generator) -> pd.DataFrame:
    """A 2-level full factorial in `factors`, each run `replicates` times, with temperature's
    and pressure's planted effects and their interaction."""
    runs = np.array(list(itertools.product((-1, 1), repeat=len(factors))) * replicates,
                    dtype=float)
    table = pd.DataFrame({factor: np.where(runs[:, i] > 0, LEVELS[factor][1], LEVELS[factor][0])
                          for i, factor in enumerate(factors)})
    a, b = runs[:, 0], runs[:, 1]
    table["yield"] = 50 + 2.0 * a - 1.5 * b + 1.0 * a * b + rng.normal(0, 1, len(table))
    return table


# --- Reading the design --------------------------------------------------------------------


def test_two_groups_read_as_an_a_b_test_and_more_as_a_b_n() -> None:
    two = pd.DataFrame({"variant": ["control", "treatment"] * 50, "y": np.arange(100.0)})
    three = pd.DataFrame({"variant": ["a", "b", "c"] * 40, "y": np.arange(120.0)})
    assert designs.design_of(columns_of(two), ["variant"]).kind == "A/B"
    assert designs.design_of(columns_of(three), ["variant"]).kind == "A/B/n"


def test_full_factorials_are_read_as_two_level_or_general() -> None:
    rng = np.random.default_rng(SEED)
    two_level = full(["temperature", "pressure", "speed"], 2, rng)
    general = pd.DataFrame(list(itertools.product(["x", "y", "z"], [1, 2])) * 3,
                           columns=["supplier", "shift"])
    general["y"] = rng.normal(0, 1, len(general))
    assert (designs.design_of(columns_of(two_level), ["temperature", "pressure", "speed"]).kind
            == "2-level full factorial")
    assert (designs.design_of(columns_of(general), ["supplier", "shift"]).kind
            == "general full factorial")


def test_a_half_fraction_is_read_as_fractional_with_its_aliased_pairs_named() -> None:
    table = fraction(2, np.random.default_rng(SEED))
    design = designs.design_of(columns_of(table), list(LEVELS))
    assert design.kind == "2-level fractional factorial"
    assert {frozenset(pair) for pair in design.aliases} == {
        frozenset({"temperature x pressure", "speed x catalyst"}),
        frozenset({"temperature x speed", "pressure x catalyst"}),
        frozenset({"temperature x catalyst", "pressure x speed"})}
    assert len(design.alias_lines) == 3
    for line in design.alias_lines:
        assert line.endswith("read as one")
        assert " is aliased with " in line
    assert design.empty_cells == []


def test_a_full_factorial_has_no_aliased_terms() -> None:
    table = full(["temperature", "pressure", "speed"], 2, np.random.default_rng(SEED))
    design = designs.design_of(columns_of(table), ["temperature", "pressure", "speed"])
    assert design.aliases == []
    assert design.alias_lines == []


# --- Reading a term back (build ticket 17 of report-readability-build) ----------------------
# A term's Factors and an alias line's two terms are read in one place, `designs`, which names
# them; experiment's step and its Report call it instead of each splitting on " x ".


def test_each_effects_row_s_term_is_read_back_as_its_factors() -> None:
    rng = np.random.default_rng(SEED)
    two_level = full(["temperature", "pressure"], 2, rng)
    design = designs.design_of(columns_of(two_level), ["temperature", "pressure"])
    fit = designs.effects_of(columns_of(two_level), design, "yield")
    assert {term: designs.factors_of(term, design.factors) for term in fit.effects.index} == {
        "temperature": ("temperature",), "pressure": ("pressure",),
        "temperature x pressure": ("temperature", "pressure")}
    general = pd.DataFrame(list(itertools.product(["x", "y", "z"], [1, 2])) * 3,
                           columns=["supplier", "shift"])
    general["y"] = rng.normal(0, 1, len(general))
    design = designs.design_of(columns_of(general), ["supplier", "shift"])
    fit = designs.effects_of(columns_of(general), design, "y")
    # A Factor of more levels has a row per level, "supplier: y less x", each of its one Factor.
    levels = [term for term in fit.effects.index if str(term).startswith("supplier: ")]
    assert levels == ["supplier: y less x", "supplier: z less x"]
    for term in levels:
        assert designs.factors_of(term, design.factors) == ("supplier",)
    assert designs.factors_of("supplier x shift", design.factors) == ("supplier", "shift")


def test_an_interaction_is_a_term_of_more_than_one_factor() -> None:
    factors = ["supplier", "shift"]
    assert designs.is_interaction("supplier x shift", factors)
    assert not designs.is_interaction("supplier", factors)
    assert not designs.is_interaction("supplier: y less x", factors)


def test_each_alias_line_is_read_back_as_its_two_terms() -> None:
    design = designs.design_of(columns_of(fraction(2, np.random.default_rng(SEED))),
                               list(LEVELS))
    assert design.alias_lines
    for line, pair in zip(design.alias_lines, design.aliases, strict=True):
        assert designs.aliased_terms(line) == pair


def _term_syntax_read_in(module: object) -> list[str]:
    """Each place `module`'s code reads a term's or an alias line's words itself: a split or
    partition on " x " or " is aliased with ", or a test of " x " in a string."""
    found = []
    for node in ast.walk(ast.parse(inspect.getsource(module))):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"split", "partition", "rpartition"} and node.args
                and isinstance(node.args[0], ast.Constant)
                and node.args[0].value in {" x ", " is aliased with "}):
            found.append(f"line {node.lineno}: .{node.func.attr}({node.args[0].value!r})")
        elif (isinstance(node, ast.Compare) and isinstance(node.left, ast.Constant)
              and node.left.value == " x " and any(isinstance(op, ast.In) for op in node.ops)):
            found.append(f"line {node.lineno}: ' x ' in")
    return found


@pytest.mark.parametrize("module", [report_experiment, steps_experiment],
                         ids=["report_experiment", "steps_experiment"])
def test_experiment_reads_a_term_only_through_designs(module: object) -> None:
    assert _term_syntax_read_in(module) == []


def test_a_design_with_each_combination_once_is_unreplicated() -> None:
    once = full(["temperature", "pressure", "speed"], 1, np.random.default_rng(SEED))
    twice = full(["temperature", "pressure", "speed"], 2, np.random.default_rng(SEED))
    factors = ["temperature", "pressure", "speed"]
    assert designs.design_of(columns_of(once), factors).replicated is False
    assert designs.design_of(columns_of(twice), factors).replicated is True


def test_cell_counts_name_an_empty_cell_in_a_warning() -> None:
    table = full(["temperature", "pressure", "speed"], 3, np.random.default_rng(SEED))
    missing = (table["temperature"] == 180) & (table["pressure"] == 2) & (table["speed"] == 10)
    table = table[~missing].reset_index(drop=True)
    design = designs.design_of(columns_of(table), ["temperature", "pressure", "speed"])
    assert design.cells["rows"].sum() == len(table)
    assert (design.cells["rows"] == 0).sum() == 1
    assert len(design.empty_cells) == 1
    empty = design.empty_cells[0]
    for factor, value in (("temperature", "180"), ("pressure", "2"), ("speed", "10")):
        assert factor in empty and value in empty
    assert any(empty in warning for warning in design.warnings)


def test_a_block_is_read_as_a_fixed_term() -> None:
    rng = np.random.default_rng(SEED)
    table = full(["temperature", "pressure"], 24, rng)
    table["day"] = np.repeat(np.arange(6), len(table) // 6).astype(str)
    table["yield"] += table["day"].astype(int).map(dict(enumerate(rng.normal(0, 5, 6))))
    design = designs.design_of(columns_of(table), ["temperature", "pressure"], block="day")
    assert design.block == "day"
    fit = designs.effects_of(columns_of(table), design, "yield")
    assert "day" in fit.anova.index
    row = fit.effects.loc["temperature"]
    assert abs(row["effect"] - 4.0) < 0.75
    # The day-to-day spread, five times the noise, is taken out by the block term.
    assert row["upper"] - row["lower"] < 1.5


def test_each_main_effect_s_row_names_the_level_it_subtracts() -> None:
    # An effect is the second level's mean less the first's, in sorted order: "hi" sorts
    # before "lo", so temperature's effect is lo less hi, and its row names "hi" as the level
    # subtracted, since the sign can't be read without it (the user's answer of 2026-12-09,
    # Q38).
    rng = np.random.default_rng(SEED)
    table = full(["temperature", "pressure"], 4, rng)
    table["temperature"] = np.where(table["temperature"] == LEVELS["temperature"][1], "hi",
                                    "lo")
    design = designs.design_of(columns_of(table), ["temperature", "pressure"])
    fit = designs.effects_of(columns_of(table), design, "yield")
    temperature = fit.effects.loc["temperature"]
    assert temperature["subtracted"] == "hi"
    assert abs(temperature["effect"] + 4.0) < 0.75
    assert fit.effects.loc["pressure", "subtracted"] == "1"


def test_the_designs_left_out_are_named_with_their_reasons() -> None:
    names = " ".join(designs.OUT_DESIGNS).lower()
    for name in ("split-plot", "repeated measures", "response surface", "mixture", "taguchi",
                 "sequential", "making a design"):
        assert name in names
    assert all(reason.strip() for reason in designs.OUT_DESIGNS.values())


def test_an_unknown_factor_or_response_is_refused() -> None:
    table = full(["temperature", "pressure"], 2, np.random.default_rng(SEED))
    with pytest.raises(Refused):
        designs.design_of(columns_of(table), ["temperature", "humidity"])
    design = designs.design_of(columns_of(table), ["temperature", "pressure"])
    with pytest.raises(Refused):
        designs.effects_of(columns_of(table), design, "strength")


# --- A number response ---------------------------------------------------------------------


def test_the_planted_effects_of_a_half_fraction_are_found_in_the_response_s_units() -> None:
    table = fraction(8, np.random.default_rng(SEED))
    design = designs.design_of(columns_of(table), list(LEVELS))
    fit = designs.effects_of(columns_of(table), design, "yield")
    # Of each aliased pair only one term is fitted, read as one.
    kept = {"temperature x pressure", "speed x catalyst"} & set(fit.effects.index)
    assert len(kept) == 1
    effects = fit.effects.rename(index={kept.pop(): "temperature x pressure"})
    # 64 runs with noise 1: each effect's standard error is 2 / sqrt(64) = 0.25.
    for term, planted in PLANTED.items():
        row = effects.loc[term]
        assert abs(row["effect"] - planted) < 1.0
        assert row["lower"] < row["effect"] < row["upper"]
        assert 0.6 < row["upper"] - row["lower"] < 1.6
    for term in ("speed", "catalyst"):
        assert abs(effects.loc[term, "effect"]) < 1.0


def test_the_anova_is_type_ii_on_the_coded_factors() -> None:
    factors = ["temperature", "pressure", "speed"]
    table = full(factors, 4, np.random.default_rng(SEED))
    fit = designs.effects_of(columns_of(table), designs.design_of(columns_of(table), factors),
                             "yield")
    reference_data = pd.DataFrame({factor: coded(table, factor) for factor in factors})
    reference_data["y"] = table["yield"]
    reference = anova_lm(smf.ols("y ~ (temperature + pressure + speed) ** 2",
                                 reference_data).fit(), typ=2)
    for term in reference.index.drop("Residual"):
        ours = fit.anova.loc[term.replace(":", " x ")]
        assert ours["sum_sq"] == pytest.approx(reference.loc[term, "sum_sq"], rel=1e-6)
        assert ours["F"] == pytest.approx(reference.loc[term, "F"], rel=1e-6)


def test_two_way_interactions_by_default_and_three_way_only_when_named() -> None:
    factors = ["temperature", "pressure", "speed"]
    table = full(factors, 2, np.random.default_rng(SEED))
    design = designs.design_of(columns_of(table), factors)
    three = "temperature x pressure x speed"
    plain = designs.effects_of(columns_of(table), design, "yield")
    assert "temperature x speed" in plain.effects.index
    assert three not in plain.effects.index
    named = designs.effects_of(columns_of(table), design, "yield", three_way=[factors])
    assert three in named.effects.index


def test_the_residuals_and_fitted_values_add_to_the_response() -> None:
    table = fraction(4, np.random.default_rng(SEED))
    fit = designs.effects_of(columns_of(table), designs.design_of(columns_of(table),
                                                                  list(LEVELS)), "yield")
    assert len(fit.residuals) == len(fit.fitted) == len(table)
    np.testing.assert_allclose(np.asarray(fit.fitted) + np.asarray(fit.residuals),
                               table["yield"].to_numpy())


def test_lenth_s_pse_matches_a_hand_count() -> None:
    contrasts = np.array([1.0, -2.0, 3.0, -0.5, 0.4, 20.0, 0.1, -0.3])
    # s0 = 1.5 x median |c| = 1.125; the |c| under 2.5 s0 have median 0.45; PSE = 1.5 x 0.45.
    assert designs.lenth_pse(contrasts) == pytest.approx(0.675)


def test_an_unreplicated_design_gets_lenth_s_pse_and_its_planted_effects_pass_the_margin(
        ) -> None:
    factors = list(LEVELS)
    rng = np.random.default_rng(SEED)
    table = full(factors, 1, rng)
    table["yield"] += 3.0 * coded(table, "temperature") + 3.0 * coded(table, "speed")
    fit = designs.effects_of(columns_of(table), designs.design_of(columns_of(table), factors),
                             "yield")
    assert fit.lenth is not None
    assert fit.lenth.pse > 0
    # Planted: temperature 10 and speed 6, against noise 1.
    for term in ("temperature", "speed"):
        assert abs(fit.effects.loc[term, "effect"]) > fit.lenth.margin


def test_a_replicated_design_needs_no_lenth_s_pse() -> None:
    table = fraction(4, np.random.default_rng(SEED))
    fit = designs.effects_of(columns_of(table), designs.design_of(columns_of(table),
                                                                  list(LEVELS)), "yield")
    assert fit.lenth is None


# --- A yes/no response ---------------------------------------------------------------------


def test_a_yes_no_response_is_read_in_percentage_points() -> None:
    rng = np.random.default_rng(SEED)
    rows = 20_000
    variant = np.repeat(["control", "treatment"], rows)
    converted = np.concatenate([rng.random(rows) < 0.10, rng.random(rows) < 0.13])
    table = pd.DataFrame({"variant": variant, "converted": converted})
    fit = designs.effects_of(columns_of(table), designs.design_of(columns_of(table),
                                                                  ["variant"]), "converted")
    row = fit.effects.loc["variant"]
    # Treatment less control: 3 points, with a standard error near 0.32 points.
    assert abs(row["effect"] - 3.0) < 1.0
    assert row["lower"] < row["effect"] < row["upper"]
    assert 0.8 < row["upper"] - row["lower"] < 1.8


# --- The unit of randomization and intent to treat -----------------------------------------


def stores_table(rng: np.random.Generator, stores: int = 200, per_store: int = 50
                 ) -> pd.DataFrame:
    """Whole stores assigned at random, each with its own level (spread 2) and each order's
    noise (spread 1), and a treatment effect of 1."""
    store = np.repeat(np.arange(stores), per_store)
    treated = rng.integers(0, 2, stores)[store]
    level = rng.normal(0, 2, stores)[store]
    return pd.DataFrame({"store": store.astype(str),
                         "variant": np.where(treated == 1, "treatment", "control"),
                         "sales": 10 + treated + level + rng.normal(0, 1, len(store))})


def test_standard_errors_are_clustered_by_the_unit_of_randomization() -> None:
    table = stores_table(np.random.default_rng(SEED))
    design = designs.design_of(columns_of(table), ["variant"])
    plain = designs.effects_of(columns_of(table), design, "sales")
    clustered = designs.effects_of(columns_of(table), design, "sales", randomized_by="store")
    assert plain.clustered_by is None
    assert clustered.clustered_by == "store"
    assert clustered.effects.loc["variant", "effect"] == pytest.approx(
        plain.effects.loc["variant", "effect"])
    reference_data = pd.DataFrame({"x": np.where(table["variant"] == "treatment", 1.0, -1.0),
                                   "y": table["sales"]})
    model = smf.ols("y ~ x", reference_data)
    ratio = (model.fit(cov_type="cluster", cov_kwds={"groups": table["store"].astype(int)})
             .bse["x"] / model.fit().bse["x"])
    width = {name: fit.effects.loc["variant", "upper"] - fit.effects.loc["variant", "lower"]
             for name, fit in (("plain", plain), ("clustered", clustered))}
    assert ratio > 2
    assert width["clustered"] / width["plain"] == pytest.approx(ratio, rel=0.1)


def compliance_table(rng: np.random.Generator, rows: int = 20_000) -> pd.DataFrame:
    """Half the rows assigned treatment, 30% of them not getting it; getting it adds 5."""
    assigned = np.repeat([0, 1], rows // 2)
    got = np.where(assigned == 1, rng.random(rows) >= 0.3, True)
    return pd.DataFrame({"variant": np.where(assigned == 1, "treatment", "control"),
                         "got_assignment": got,
                         "y": 10 + 5.0 * (assigned * got) + rng.normal(0, 1, rows)})


def test_rows_that_did_not_get_their_assignment_give_the_intent_to_treat_effect() -> None:
    table = compliance_table(np.random.default_rng(SEED))
    design = designs.design_of(columns_of(table), ["variant"])
    fit = designs.effects_of(columns_of(table), design, "y", compliance="got_assignment")
    assert fit.intent_to_treat is True
    # The effect of being assigned: 5 x 0.7.
    assert abs(fit.effects.loc["variant", "effect"] - 3.5) < 0.2


def test_full_compliance_or_none_named_is_not_intent_to_treat() -> None:
    table = compliance_table(np.random.default_rng(SEED))
    table["got_assignment"] = True
    design = designs.design_of(columns_of(table), ["variant"])
    assert designs.effects_of(columns_of(table), design, "y",
                              compliance="got_assignment").intent_to_treat is False
    assert designs.effects_of(columns_of(table), design, "y").intent_to_treat is False


# --- The sample ratio ----------------------------------------------------------------------


def groups(counts: Mapping[str, int]) -> pd.Series:
    return pd.Series(np.repeat(list(counts), list(counts.values())))


def test_a_planted_assignment_skew_trips_the_sample_ratio_warning() -> None:
    check = designs.sample_ratio_of(groups({"control": 50_800, "treatment": 49_200}))
    assert check.p_value < designs.SRM_P_VALUE
    assert check.warning is not None and SRM_TEXT in check.warning


def test_the_sample_ratio_warning_is_worded_without_its_p_value() -> None:
    # The warning travels with every experiment finding, where no test statistic is stated:
    # its words carry none, so the Report shows them as they are (report-readability 15).
    check = designs.sample_ratio_of(groups({"control": 50_800, "treatment": 49_200}))
    assert check.warning is not None and SRM_TEXT in check.warning
    assert "p <" not in check.warning and "p =" not in check.warning
    assert "(p" not in check.warning


def test_sizes_on_the_plan_raise_no_sample_ratio_warning() -> None:
    check = designs.sample_ratio_of(groups({"control": 50_000, "treatment": 50_000}))
    assert check.p_value == pytest.approx(1.0)
    assert check.warning is None


def test_the_planned_shares_replace_the_equal_default() -> None:
    counts = groups({"control": 70_000, "treatment": 30_000})
    assert designs.sample_ratio_of(counts).warning is not None
    planned = designs.sample_ratio_of(counts, {"control": 0.7, "treatment": 0.3})
    assert planned.warning is None


# --- Balance -------------------------------------------------------------------------------


def balance_table(rng: np.random.Generator, rows: int = 20_000, columns: int = 2,
                  arms: int = 2) -> pd.DataFrame:
    """`arms` groups; each column before assignment alike across them except `spend`, whose
    last group sits 0.3 of a spread higher."""
    arm = rng.integers(0, arms, rows)
    table = pd.DataFrame({"variant": arm.astype(str)})
    for i in range(columns):
        table[f"before_{i}"] = rng.normal(0, 1, rows)
    table["spend"] = rng.normal(0, 1, rows) + 0.3 * (arm == arms - 1)
    return table


def test_a_column_out_of_balance_past_a_tenth_is_warned_of() -> None:
    table = balance_table(np.random.default_rng(SEED))
    balance = designs.balance_of(columns_of(table), table["variant"],
                                 ["before_0", "before_1", "spend"])
    assert any("spend" in warning for warning in balance.warnings)
    assert not any("before_" in warning for warning in balance.warnings)


def test_balance_reads_more_than_two_groups() -> None:
    table = balance_table(np.random.default_rng(SEED), arms=4)
    balance = designs.balance_of(columns_of(table), table["variant"], ["before_0", "spend"])
    assert any("spend" in warning for warning in balance.warnings)
    assert not any("before_0" in warning for warning in balance.warnings)


# --- Every method's guide entry ---------------------------------------------------------------

# Every method with a Statistics guide entry, a design's, a survival model's, a text feature's
# or a forecast's, is held here, one test over the entries `tools/test_registry.py` lists.


@pytest.mark.parametrize("name", test_registry.GUIDE_ENTRIES)
def test_each_method_has_a_guide_entry(name: str) -> None:
    text = (ROOT / "docs" / "guide" / f"{name}.md").read_text(encoding="utf-8")
    assert build_guide.entry_of(name, text).name == name


# --- Scaling -------------------------------------------------------------------------------


def fraction_job(rows: int) -> Callable[[], object]:
    """The design read, its effects fitted with errors clustered by store, the sample ratio
    and balance checked, on a 2^(4-1) design of `rows` rows made before the job is
    measured."""
    rng = np.random.default_rng(SEED)
    table = fraction(rows // 8, rng)
    table["store"] = (np.arange(len(table)) // 50).astype(str)
    table["before"] = rng.normal(0, 1, len(table))
    columns = columns_of(table)
    cells = table[list(LEVELS)].astype(str).agg(" ".join, axis=1)

    def job() -> object:
        design = designs.design_of(columns, list(LEVELS))
        return (designs.effects_of(columns, design, "yield", randomized_by="store"),
                designs.sample_ratio_of(cells), designs.balance_of(columns, cells, ["before"]))
    return job


def balance_job(count: int) -> Callable[[], object]:
    """Balance of `count` columns before assignment across four groups of 100,000 rows."""
    table = balance_table(np.random.default_rng(SEED), rows=100_000, columns=count, arms=4)
    columns = columns_of(table)
    named = [f"before_{i}" for i in range(count)]
    return lambda: designs.balance_of(columns, table["variant"], named)


@pytest.mark.slow
@pytest.mark.scaling
def test_reading_fitting_and_checking_a_design_scales_along_rows() -> None:
    scaling.check_time_scales(fraction_job, scaling.ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_balance_scales_along_its_column_count_and_its_peak_stays_flat() -> None:
    scaling.check_time_scales(balance_job, (4, 8))
    scaling.check_peak_flat(balance_job, (4, 8))
