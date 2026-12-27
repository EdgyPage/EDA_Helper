"""Experiment designs: reading the design an experiment ran, the effects its Factors have, and
the checks that say whether its groups can be trusted.

**Reading the design** (`design_of`). One Factor of two groups is an A/B design, of more an
A/B/n design. Several Factors of two levels each, every combination run, are a 2-level full
factorial; with any Factor of more levels, a general full factorial. Several 2-level Factors
with a balanced half, quarter or smaller share of the combinations run are a 2-level fractional
factorial: some of its terms then can't be told apart (they are aliased), found where a term's
column adds nothing to the model matrix's rank, and each aliased pair is named and read as one.
A block (such as the day a run was made) is fitted as one more term, so its spread is taken out
of the Factors' comparison. The designs this module doesn't read are in `OUT_DESIGNS`, each
with its reason.

**The effects** (`effects_of`). Each 2-level Factor is coded -1 for its first level and +1 for
its second, in sorted order, so an effect is the second level's mean less the first's, in the
Target's units (a Factor of levels "hi" and "lo" has the effect "lo" less "hi"); a Factor of
more levels is compared level by level against its first. A number Target is fitted by least
squares with every two-way interaction (a three-way one only when named), and its terms are
tested by a Type II ANOVA through statsmodels' `anova_lm` (each term tested after the terms
that don't contain it). A yes/no Target, or a number Target holding only 0 and 1, is fitted by
a Logit and each effect read in percentage points at the design's centre. Each effect has its
interval at the run's confidence level; an unreplicated 2-level design (each combination run
once) gets Lenth's pseudo standard error (PSE) and its margin as well. Where the unit of
randomization isn't the row (whole stores assigned, say), the effects' standard errors are
clustered by it, allowing for rows of one unit being alike (the ANOVA's tests are not), and
where rows didn't all get their assignment the effects are of being assigned (intent to treat).

**The checks**, each a warning: the groups' sizes against the planned shares (the sample
ratio, `sample_ratio_of`), the groups alike before treatment (balance, `balance_of`), and the
cells of the design with no rows. The fit's fitted values and residuals are kept for the
residual checks beside it.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.anova import anova_lm

from .intervals import interval_ends_of, normal_reach_of
from .refusals import refuse
from .split import standardized_mean_difference
from .text import number_text
from .wording import count_of, joined_as_list

# A sample ratio check's p-value below this flags a sample ratio mismatch (SRM): the groups'
# sizes are unlikely under the planned split.
SRM_P_VALUE = 0.001
# A standardized difference before treatment (the gap in means over the pooled standard
# deviation) above this flags the groups as not balanced.
BALANCE_LIMIT = 0.1
# The designs this module doesn't read, each with why.
OUT_DESIGNS = {
    "split-plot designs": "some Factors are set once for a whole group of runs and others "
                          "for each run, which needs two error terms; read as an ordinary "
                          "factorial its hard-to-change Factors look surer than they are",
    "repeated measures": "each unit is measured more than once over time, which needs a model "
                         "of how its measurements go together",
    "response surface designs": "they look for the best setting along curves, with centre and "
                                "axial runs this module doesn't fit",
    "mixture designs": "the Factors are shares of a whole that add to one, so they can't be "
                       "set one at a time",
    "Taguchi designs": "their signal-to-noise ratios and inner and outer arrays are a "
                       "different analysis from the effects read here",
    "sequential tests": "looking at the results as they come in and stopping early needs "
                        "boundaries planned for it, which an analysis at the end doesn't give",
    "making a design": "this module reads the design an experiment ran; choosing which runs "
                       "to make is done before the data exist",
}


@dataclass(frozen=True, kw_only=True)
class Design:
    """An experiment's design as read from its rows: its kind, its Factors and each one's
    levels in order, its aliased terms and the sentence naming each pair, whether any
    combination was run more than once, the rows in each cell (one row per combination of
    levels, a column per factor and `rows`), the cells with no rows named, its block, and its
    warnings."""

    kind: str
    factors: list[str]
    levels: dict[str, list[object]]
    aliases: list[tuple[str, str]]
    alias_lines: list[str]
    replicated: bool
    cells: pd.DataFrame
    empty_cells: list[str]
    block: str | None
    warnings: list[str]


@dataclass(frozen=True, kw_only=True)
class Lenth:
    """Lenth's pseudo standard error of an unreplicated 2-level design's effects, and the
    margin an effect must pass to stand out from the noise at the run's confidence level."""

    pse: float
    margin: float


@dataclass(frozen=True, kw_only=True)
class DesignEffects:
    """What a design's Factors do to one Target: `effects` indexed by term with each
    one's `effect` and interval (`lower`, `upper`) at the run's confidence level, in the
    Target's units or, for a yes/no Target, in percentage points; the Type II ANOVA table of a
    number Target, from the fit whose standard errors aren't clustered; Lenth's PSE of an
    unreplicated 2-level one; the column the effects' standard errors are clustered by; whether
    the effects are of being assigned (intent to treat); the fitted values and residuals; and
    the warnings."""

    target: str
    yes_no: bool
    effects: pd.DataFrame
    anova: pd.DataFrame | None
    lenth: Lenth | None
    clustered_by: str | None
    intent_to_treat: bool
    fitted: np.ndarray
    residuals: np.ndarray
    warnings: list[str]


@dataclass(frozen=True, kw_only=True)
class SampleRatio:
    """The groups' sizes against their planned shares: each group's rows, the chi-square
    test's p-value, and the warning when it falls below `SRM_P_VALUE`."""

    counts: pd.Series
    p_value: float
    warning: str | None


@dataclass(frozen=True, kw_only=True)
class Balance:
    """Each column's standardized mean difference between each group and the first, and a
    warning for each past `BALANCE_LIMIT`."""

    table: pd.DataFrame
    warnings: list[str]


# --- Reading the design --------------------------------------------------------------------

def design_of(columns: Mapping[str, pd.Series], factors: list[str], *,
              block: str | None = None) -> Design:
    """The design of the experiment whose Factors are `factors` (columns of `columns`, which can
    be a DataFrame), with `block` fitted as one more term when given. Pass the result to
    `effects_of`.

    >>> design = designs.design_of(rows, ["temperature", "pressure"])
    """
    named = list(factors)
    if block is not None:
        named.append(block)
    _check_present(columns, named)
    if not factors:
        refuse("No Factor was named, so there is no design to read. Name the column or "
               "columns that say which group or setting each row got.")
    if block in factors:
        refuse(f"{block} is named as both a Factor and the block. A block is a condition "
               "the runs were grouped by, not a setting being compared; name it once.")
    levels = {factor: _levels_of(columns[factor], factor) for factor in factors}
    if block is not None:
        _levels_of(columns[block], block)
    sizes = [len(levels[factor]) for factor in factors]
    codes = [_codes_of(columns[factor], levels[factor]) for factor in factors]
    usable = np.logical_and.reduce([code >= 0 for code in codes])
    combined = np.ravel_multi_index([code[usable] for code in codes], sizes)
    counts = np.bincount(combined, minlength=math.prod(sizes))
    kind = _kind_of(factors, sizes, counts)
    shown = counts > 0 if kind == "2-level fractional factorial" else np.ones(len(counts), bool)
    cells = _cells_table(factors, levels, counts, shown)
    empty_cells = [_cell_name(factors, row) for row in
                   cells.loc[cells["rows"] == 0, factors].to_dict("records")]
    aliases = []
    if all(size == 2 for size in sizes) and len(factors) > 1:
        aliases = _aliased_pairs(_coded_runs(factors, counts), _default_terms(factors))
    warnings = [f"the cell {name} holds no rows, so nothing is measured there and the "
                "estimates that need it rest on the cells around it" for name in empty_cells]
    return Design(kind=kind, factors=list(factors), levels=levels, aliases=aliases,
                  alias_lines=[_alias_line(first, second) for first, second in aliases],
                  replicated=bool((counts > 1).any()), cells=cells, empty_cells=empty_cells,
                  block=block, warnings=warnings)


def third_levels_run_together(design: Design) -> dict[str, object] | None:
    """The one level of each Factor that only one combination of `design` holds, where that
    combination holds such a level of every Factor and each has two others: a setting run on
    every Factor at once, as centre points are. None where the design has no such runs."""
    if len(design.factors) < 2 or any(len(found) != 3 for found in design.levels.values()):
        return None
    ran = design.cells[design.cells["rows"] > 0]
    for cell in ran.to_dict("records"):
        if all((ran[factor] == cell[factor]).sum() == 1 for factor in design.factors):
            return cell
    return None


def tells_factors_apart(design: Design) -> bool:
    """Whether the runs of `design` tell each Factor's levels from every other Factor's, with
    no interaction read. Where every Factor has two levels it is True, since `design_of` names
    each pair of terms it can't tell apart."""
    if all(len(found) == 2 for found in design.levels.values()):
        return True
    ran = design.cells[design.cells["rows"] > 0]
    terms = [np.ones(len(ran))]
    for factor, found in design.levels.items():
        terms += [(ran[factor] == level).to_numpy(dtype=float) for level in found[1:]]
    return int(np.linalg.matrix_rank(np.column_stack(terms))) == len(terms)


def _check_present(columns: Mapping[str, pd.Series], named: list[str]) -> None:
    missing = [name for name in named if name not in columns]
    if missing:
        refuse(f"There is no column named {joined_as_list(missing)}. Name the experiment's "
               "columns as the data holds them.")


def _levels_of(values: pd.Series, column: str) -> list[object]:
    """A Factor's levels in sorted order, refused when it has fewer than two."""
    levels = list(pd.Categorical(values.dropna()).categories)
    if len(levels) < 2:
        refuse(f"{column} holds {count_of(len(levels), 'value')}, so it doesn't split the rows "
               "into groups to compare. Name a column with two or more values.")
    return levels


def _codes_of(values: pd.Series, levels: list[object]) -> np.ndarray:
    """Each row's level as its place in `levels`, -1 where it has none."""
    return np.asarray(pd.Index(levels).get_indexer(values), dtype=np.int64)


def _kind_of(factors: list[str], sizes: list[int], counts: np.ndarray) -> str:
    if len(factors) == 1:
        return "A/B" if sizes[0] == 2 else "A/B/n"
    if any(size > 2 for size in sizes):
        return "general full factorial"
    runs = int((counts > 0).sum())
    coded = _coded_runs(factors, counts)
    mains = np.column_stack([coded[factor] for factor in factors])
    is_power_of_two = runs & (runs - 1) == 0
    is_orthogonal = np.allclose(mains.T @ mains, runs * np.eye(len(factors)))
    if runs < len(counts) and is_power_of_two and is_orthogonal:
        return "2-level fractional factorial"
    return "2-level full factorial"


def _coded_runs(factors: list[str], counts: np.ndarray) -> dict[str, np.ndarray]:
    """Each 2-level Factor's -1/+1 coding over the combinations run, one entry per run."""
    run = np.flatnonzero(counts > 0)
    places = np.unravel_index(run, [2] * len(factors))
    return {factor: 2.0 * place - 1 for factor, place in zip(factors, places, strict=True)}


def _cells_table(factors: list[str], levels: dict[str, list[object]], counts: np.ndarray,
                 shown: np.ndarray) -> pd.DataFrame:
    combinations = pd.MultiIndex.from_product([levels[factor] for factor in factors],
                                              names=factors)
    cells = combinations.to_frame(index=False)
    cells["rows"] = counts
    return cells[shown].reset_index(drop=True)


def _cell_name(factors: list[str], row: dict[str, object]) -> str:
    return ", ".join(f"{factor} {row[factor]}" for factor in factors)


def _default_terms(factors: list[str]) -> list[tuple[str, ...]]:
    """Each Factor and each pair of Factors."""
    return [(factor,) for factor in factors] + list(itertools.combinations(factors, 2))


def read_at_text(factor: str, levels: Mapping[str, Sequence[object]]) -> str:
    """Where `factor`'s own effect is read, as `_contrasts` sets the other Factors of `levels`:
    "with channel at phone" for each of more than two levels, held at its first level; empty
    where every other Factor has two, whose average the effect is."""
    held = [f"{other} at {found[0]}" for other, found in levels.items()
            if other != factor and len(found) > 2]
    return f"with {joined_as_list(held)}" if held else ""


def term_name(term: tuple[str, ...]) -> str:
    """A term's name, its Factors joined by " x ", as every table and line of `designs`
    names it: ("temperature", "pressure") is "temperature x pressure"."""
    return " x ".join(term)


def factors_of(term: str, factors: Sequence[str]) -> tuple[str, ...]:
    """The Factors of a `term` as `designs` names it, read back: a Factor's own name, an
    interaction's "temperature x pressure", or a level's row of a Factor of more levels,
    "dose: 10 less 0", which is its one Factor's. `factors` are the design's."""
    for factor in factors:
        if term.startswith(f"{factor}: "):
            return (factor,)
    return tuple(term.split(" x "))


def is_interaction(term: str, factors: Sequence[str]) -> bool:
    """Whether a `term` as `designs` names it is an interaction: one of more than one of the
    design's `factors`."""
    return len(factors_of(term, factors)) > 1


def aliased_terms(line: str) -> tuple[str, str]:
    """The two terms an alias `line` of `Design.alias_lines` names, read back as
    `Design.aliases` holds them: (kept, aliased)."""
    first, _, rest = line.partition(" is aliased with ")
    return first, rest.partition(": ")[0]


def _aliased_pairs(coded: dict[str, np.ndarray], terms: list[tuple[str, ...]]
                   ) -> list[tuple[str, str]]:
    """Each term whose column, over the combinations run, adds nothing to the rank of the
    model matrix of the terms before it, after the term (or the overall mean) its column
    repeats: (kept, aliased)."""
    run_count = len(next(iter(coded.values())))
    kept: list[tuple[str, np.ndarray]] = [("the overall mean", np.ones(run_count))]
    pairs = []
    for term in terms:
        column = np.prod([coded[factor] for factor in term], axis=0)
        before = np.column_stack([values for _, values in kept])
        with_it = np.column_stack([before, column])
        if np.linalg.matrix_rank(with_it) > np.linalg.matrix_rank(before):
            kept.append((term_name(term), column))
            continue
        repeated = [name for name, values in kept if abs(values @ column) == run_count]
        pairs.append((repeated[0] if repeated else "the terms before it", term_name(term)))
    return pairs


def _alias_line(first: str, second: str) -> str:
    return (f"{first} is aliased with {second}: the design ran no combination that tells "
            "them apart, so their effects are read as one")


# --- The effects ---------------------------------------------------------------------------

def effects_of(columns: Mapping[str, pd.Series], design: Design, target: str, *,
               three_way: Sequence[Sequence[str]] = (), randomized_by: str | None = None,
               compliance: str | None = None, level: float = 0.95) -> DesignEffects:
    """What `design`'s Factors do to `target`, each effect with its interval.

    `design` is `design_of`'s result over the same `columns`. Every two-way interaction is
    fitted, and each three-way one named in `three_way` as a list of three Factors. A `target`
    of yes/no, or of numbers holding only 0 and 1, is fitted by a Logit and read in percentage
    points. Where `randomized_by` names the unit that was assigned and it isn't the row, the
    standard errors are clustered by it. Where `compliance` (yes where a row got its
    assignment) says some rows didn't, each effect is of being assigned (intent to treat).
    Each interval is at confidence `level`. The result's `effects` is a table indexed by term,
    with `effect`, `lower`, `upper` and `subtracted`, the level a main effect subtracts, so its
    sign can be read ("" for an interaction, which subtracts no one level).

    >>> result = designs.effects_of(rows, design, "yield")
    """
    named = [target]
    for column in (design.block, randomized_by, compliance):
        if column is not None:
            named.append(column)
    _check_present(columns, named)
    terms = _default_terms(design.factors) + [_three_way_term(design, named_three)
                                              for named_three in three_way]
    rows = _model_rows(columns, design, target, randomized_by)
    fitted_terms = _fitted_terms(design, terms, rows)
    yes_no = _is_yes_no(rows["y"])
    groups = None
    if randomized_by is not None:
        groups = np.asarray(pd.factorize(columns[randomized_by].loc[rows.index])[0])
        if len(np.unique(groups)) == len(groups):
            groups = None
        elif len(np.unique(groups)) == 1:
            refuse(f"Every row has the same {randomized_by}, so the effects' standard errors "
                   "can't be clustered by it: clustering compares one unit of randomization "
                   "with another. Name the column whose values were assigned separately.")
    formula = _formula(design, fitted_terms)
    if yes_no:
        effects, anova, fitted = _logit_effects(formula, rows, design, fitted_terms, groups,
                                                level)
    else:
        effects, anova, fitted = _least_squares_effects(formula, rows, design, fitted_terms,
                                                        groups, level)
    lenth = None
    two_level = all(len(design.levels[factor]) == 2 for factor in design.factors)
    if two_level and not yes_no and not design.replicated:
        lenth = _lenth_of(effects["effect"].to_numpy(), level)
    warnings, intent_to_treat = _intent_to_treat(columns, compliance, rows.index)
    y = rows["y"].to_numpy(dtype=float)
    clustered_by = randomized_by if groups is not None else None
    return DesignEffects(target=target, yes_no=yes_no, effects=effects, anova=anova,
                         lenth=lenth, clustered_by=clustered_by,
                         intent_to_treat=intent_to_treat, fitted=fitted, residuals=y - fitted,
                         warnings=design.warnings + warnings)


def _three_way_term(design: Design, named: Sequence[str]) -> tuple[str, ...]:
    if len(named) != 3 or len(set(named)) != 3 or not set(named) <= set(design.factors):
        refuse(f"A three-way interaction names three different Factors of the design "
               f"({joined_as_list(design.factors)}); {joined_as_list(list(named))} doesn't.")
    return tuple(factor for factor in design.factors if factor in named)


def _model_rows(columns: Mapping[str, pd.Series], design: Design, target: str,
                randomized_by: str | None) -> pd.DataFrame:
    """The rows the model is fitted on: those with the Target, every Factor, the block and
    the unit of randomization. Column `y` is the Target, `f<i>` each Factor (a 2-level one
    coded -1/+1, one of more levels as its level's place) and `block` the block's place."""
    rows = pd.DataFrame({"y": columns[target]})
    if not (pd.api.types.is_numeric_dtype(rows["y"]) or pd.api.types.is_bool_dtype(rows["y"])):
        refuse(f"{target} isn't a number or yes/no column, so it can't be measured. "
               "Name a number column or a yes/no one.")
    usable = rows["y"].notna().to_numpy()
    for place, factor in enumerate(design.factors):
        codes = _codes_of(columns[factor], design.levels[factor])
        usable = usable & (codes >= 0)
        size = len(design.levels[factor])
        if size == 2:
            rows[f"f{place}"] = 2.0 * codes - 1
        else:
            rows[f"f{place}"] = _categories(codes, size)
    if design.block is not None:
        block_levels = _levels_of(columns[design.block], design.block)
        codes = _codes_of(columns[design.block], block_levels)
        usable = usable & (codes >= 0)
        rows["block"] = _categories(codes, len(block_levels))
    if randomized_by is not None:
        usable = usable & columns[randomized_by].notna().to_numpy()
    rows = rows[usable]
    if pd.api.types.is_bool_dtype(rows["y"]):
        rows["y"] = rows["y"].astype(float)
    return rows


def _categories(codes: np.ndarray, size: int) -> pd.Categorical:
    """Each row's place among `size` levels as a category (a missing one's place is 0; the
    model's rows leave it out)."""
    return pd.Categorical.from_codes(np.maximum(codes, 0), categories=range(size))


def _is_yes_no(target: pd.Series) -> bool:
    return bool(target.isin([0, 1]).all())


def _fitted_terms(design: Design, terms: list[tuple[str, ...]], rows: pd.DataFrame
                  ) -> list[tuple[str, ...]]:
    """`terms` less the second of each aliased pair, of which only the first is fitted."""
    if not all(len(design.levels[factor]) == 2 for factor in design.factors):
        return terms
    places = {factor: f"f{place}" for place, factor in enumerate(design.factors)}
    runs = rows[list(places.values())].drop_duplicates()
    coded = {factor: runs[name].to_numpy() for factor, name in places.items()}
    dropped = {aliased for _, aliased in _aliased_pairs(coded, terms)}
    return [term for term in terms if term_name(term) not in dropped]


def _formula(design: Design, terms: list[tuple[str, ...]]) -> str:
    """The model's formula on `_model_rows`' columns, a Factor of more than two levels as a
    category."""
    names = {}
    for place, factor in enumerate(design.factors):
        names[factor] = f"f{place}" if len(design.levels[factor]) == 2 else f"C(f{place})"
    parts = [_joined_term(names, term) for term in terms]
    if design.block is not None:
        parts.append("C(block)")
    return "y ~ " + " + ".join(parts)


def _joined_term(names: dict[str, str], term: tuple[str, ...]) -> str:
    return ":".join(names[factor] for factor in term)


def _contrasts(design: Design, terms: list[tuple[str, ...]], names: list[str]
               ) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Each effect as the model's linear predictor at a high and at a low setting, by its
    name: a 2-level term +1 against -1 at the centre of the others, and a level of a Factor of
    more levels against the Factor's first level. An interaction with a Factor of more levels
    is read in the ANOVA only."""
    place = {factor: f"f{i}" for i, factor in enumerate(design.factors)}
    contrasts = {}
    for term in terms:
        many = [factor for factor in term if len(design.levels[factor]) > 2]
        if not many:
            column = names.index(_joined_term(place, term))
            contrasts[term_name(term)] = (_setting(names, {column: 1.0}),
                                           _setting(names, {column: -1.0}))
        elif len(term) == 1:
            levels = design.levels[term[0]]
            for code, level in enumerate(levels[1:], start=1):
                column = names.index(f"C({place[term[0]]})[T.{code}]")
                contrasts[f"{term[0]}: {level} less {levels[0]}"] = (
                    _setting(names, {column: 1.0}), _setting(names, {}))
    return contrasts


def _setting(names: list[str], values: dict[int, float]) -> np.ndarray:
    """A row of the model matrix: the intercept, `values`' columns, and 0 elsewhere."""
    setting = np.zeros(len(names))
    setting[names.index("Intercept")] = 1.0
    for column, value in values.items():
        setting[column] = value
    return setting


def _least_squares_effects(formula: str, rows: pd.DataFrame, design: Design,
                           terms: list[tuple[str, ...]], groups: np.ndarray | None,
                           level: float
                           ) -> tuple[pd.DataFrame, pd.DataFrame | None, np.ndarray]:
    """A number Target's effects, its Type II ANOVA table, and its fitted values."""
    model = smf.ols(formula, rows)
    plain = model.fit()
    fitted = np.asarray(plain.fittedvalues)
    names = list(plain.params.index)
    anova = None
    covariance = None
    if plain.df_resid > 0:
        anova = anova_lm(plain, typ=2)
        anova.index = [_anova_name(term, design) for term in anova.index]
        fit = plain if groups is None else model.fit(cov_type="cluster",
                                                     cov_kwds={"groups": groups})
        covariance = np.asarray(fit.cov_params())
        fit.remove_data()
    params = np.asarray(plain.params)
    plain.remove_data()
    if groups is None:
        degrees = max(plain.df_resid, 1)
    else:
        degrees = len(np.unique(groups)) - 1
    t_value = stats.t.ppf(interval_ends_of(level)[1], degrees)
    records = {}
    for name, (high, low) in _contrasts(design, terms, names).items():
        difference = high - low
        effect = float(difference @ params)
        margin = np.nan
        if covariance is not None:
            margin = t_value * math.sqrt(difference @ covariance @ difference)
        records[name] = {"effect": effect, "lower": effect - margin, "upper": effect + margin}
    return _effects_table(records, design), anova, fitted


def _logit_effects(formula: str, rows: pd.DataFrame, design: Design,
                   terms: list[tuple[str, ...]], groups: np.ndarray | None, level: float
                   ) -> tuple[pd.DataFrame, None, np.ndarray]:
    """A yes/no Target's effects in percentage points, each the chance at its high
    setting less at its low one, with its interval by the delta method; and the fitted
    chances."""
    options = {} if groups is None else {"cov_type": "cluster", "cov_kwds": {"groups": groups}}
    fit = smf.logit(formula, rows).fit(disp=0, **options)
    fitted = np.asarray(fit.predict())
    names = list(fit.params.index)
    params = np.asarray(fit.params)
    covariance = np.asarray(fit.cov_params())
    fit.remove_data()
    z_value = normal_reach_of(level)
    records = {}
    for name, (high, low) in _contrasts(design, terms, names).items():
        chance_high, chance_low = _chance(high @ params), _chance(low @ params)
        gradient = (chance_high * (1 - chance_high) * high
                    - chance_low * (1 - chance_low) * low)
        effect = 100 * (chance_high - chance_low)
        margin = 100 * z_value * math.sqrt(gradient @ covariance @ gradient)
        records[name] = {"effect": effect, "lower": effect - margin, "upper": effect + margin}
    return _effects_table(records, design), None, fitted


def _chance(log_odds: float) -> float:
    return float(1 / (1 + math.exp(-log_odds)))


def _effects_table(records: dict[str, dict[str, float]], design: Design) -> pd.DataFrame:
    """The effects by term, each with the level it subtracts: a main effect's Factor's first
    level, and "" for an interaction."""
    table = pd.DataFrame.from_dict(records, orient="index",
                                   columns=["effect", "lower", "upper"])
    table["subtracted"] = [_subtracted_level(term, design) for term in table.index]
    table.index.name = "term"
    return table


def _subtracted_level(term: str, design: Design) -> str:
    """The level a main effect's term subtracts, its Factor's first, or "" for an
    interaction."""
    for factor in design.factors:
        if term == factor or term.startswith(f"{factor}: "):
            return str(design.levels[factor][0])
    return ""


def _anova_name(term: str, design: Design) -> str:
    """An ANOVA row's name in the design's words: "f0:f1" as "temperature x pressure"."""
    if term == "C(block)":
        return str(design.block)
    if term == "Residual":
        return term
    places = [part.removeprefix("C(").removesuffix(")") for part in term.split(":")]
    return term_name(tuple(design.factors[int(place.removeprefix("f"))] for place in places))


def lenth_pse(contrasts: np.ndarray) -> float:
    """Lenth's pseudo standard error of an unreplicated design's effects: 1.5 times the
    median absolute effect, taken again over the effects under 2.5 times that first guess,
    so the few large effects don't count as noise.

    >>> pse = designs.lenth_pse(result.effects["effect"].to_numpy())
    """
    sizes = np.abs(np.asarray(contrasts, dtype=float))
    first_guess = 1.5 * np.median(sizes)
    return float(1.5 * np.median(sizes[sizes < 2.5 * first_guess]))


def _lenth_of(effects: np.ndarray, level: float) -> Lenth:
    """Lenth's PSE of `effects` and its margin at confidence `level`, on a t distribution with
    a third as many degrees of freedom as effects."""
    pse = lenth_pse(effects)
    reach = float(stats.t.ppf(interval_ends_of(level)[1], len(effects) / 3))
    return Lenth(pse=pse, margin=reach * pse)


def _intent_to_treat(columns: Mapping[str, pd.Series], compliance: str | None,
                     index: pd.Index) -> tuple[list[str], bool]:
    if compliance is None:
        return [], False
    got = columns[compliance].loc[index].fillna(True).astype(bool).to_numpy()
    missed = int((~got).sum())
    if missed == 0:
        return [], False
    return [f"{count_of(missed, 'row')} didn't get their assignment ({compliance}), so each "
            "effect is of being assigned (intent to treat), not of getting the treatment"], True


# --- The sample ratio ----------------------------------------------------------------------

def sample_ratio_of(groups: pd.Series, planned_shares: Mapping[str, float] | None = None
                    ) -> SampleRatio:
    """Whether the groups' sizes match `planned_shares` (equal shares by default), by a
    chi-square test; a p-value below `SRM_P_VALUE` is a sample ratio mismatch.

    >>> check = designs.sample_ratio_of(rows["variant"], {"control": 0.5, "new page": 0.5})
    """
    counts = groups.value_counts().sort_index()
    if planned_shares is None:
        shares = np.full(len(counts), 1 / len(counts))
    else:
        unplanned = [str(group) for group in counts.index if group not in planned_shares]
        if unplanned:
            refuse(f"The planned shares give no share for {joined_as_list(unplanned)}. Give "
                   "each group's planned share.")
        shares = np.array([planned_shares[group] for group in counts.index], dtype=float)
        shares = shares / shares.sum()
    observed = counts.to_numpy(dtype=float)
    p_value = float(stats.chisquare(observed, shares * observed.sum()).pvalue)
    warning = None
    if p_value < SRM_P_VALUE:
        warning = ("Sample ratio mismatch: check how rows were assigned before reading any "
                   "effect, since the groups' sizes differ from the plan more than chance "
                   "allows")
    return SampleRatio(counts=counts, p_value=p_value, warning=warning)


# --- Balance -------------------------------------------------------------------------------

def balance_of(columns: Mapping[str, pd.Series], groups: pd.Series,
               balance_columns: list[str]) -> Balance:
    """Each of `balance_columns`, measured before treatment, compared between each group and
    the first in sorted order by its standardized mean difference; past `BALANCE_LIMIT` is a
    warning.

    >>> check = designs.balance_of(rows, rows["variant"], ["spend_before"])
    """
    _check_present(columns, balance_columns)
    codes, levels = pd.factorize(groups, sort=True)
    codes = np.asarray(codes)
    kept = codes >= 0
    records = []
    warnings = []
    for column in balance_columns:
        if not pd.api.types.is_numeric_dtype(columns[column]):
            refuse(f"{column} isn't a number column, so its balance can't be measured. Name "
                   "number columns measured before treatment.")
        numbers = columns[column].to_numpy(dtype=float)
        for code in range(1, len(levels)):
            difference = standardized_mean_difference(numbers, codes, code, 0, kept=kept)
            records.append({"column": column, "compared": f"{levels[code]} and {levels[0]}",
                            "standardized_mean_difference": difference})
            if abs(difference) > BALANCE_LIMIT:
                warnings.append(
                    f"{column} differs between {levels[code]} and {levels[0]} before "
                    f"treatment by {number_text(difference)} standard deviations, past "
                    f"{number_text(BALANCE_LIMIT)}: the groups weren't alike to begin with")
    return Balance(table=pd.DataFrame(records, columns=["column", "compared",
                                                        "standardized_mean_difference"]),
                   warnings=warnings)
