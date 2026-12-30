"""The steps of a Replay script of experiment, kept here as ordinary code to be read and
tested. `replay_script.write_script` copies those a script needs into its functions file, as it
copies those of `replay_functions`, with all they read in turn: the design, each model and each
test are made by the Toolbox's own functions, letter for letter. Nothing in the Toolbox calls
these functions to make a result.

A script hands these on from step to step: `columns`, each column by its name; `design`, the
design its Factors ran; `fits`, each Target's fit by its name; and `numbers`, each number worked
out, by what it is about and its name in the run log.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd

from .designs import (Design, _codes_of, balance_of, design_of, effects_of, sample_ratio_of,
                      term_name)
from .steps_experiment import (DECLARED, EXPLORATORY, _adjusted_by_family,
                               _assigned_groups_of, _comparison_of, _target_values, _term_tests)

# What the result calls the rows an experiment reads: all of them, with no Split.
EVERY_ROW = "every row"


def build_design(columns: dict[str, pd.Series], *, factors: list[str]
                 ) -> tuple[Design, dict[str, object], dict[str, dict[str, float]]]:
    """The design the `factors` ran, by the Toolbox's own `design_of`, and an empty place for
    each Target's fit and for the numbers worked out."""
    return design_of(columns, factors), {}, {}


def check_group_sizes(columns: dict[str, pd.Series], design: Design,
                      numbers: dict[str, dict[str, float]], *,
                      planned_shares: dict[str, float] | None) -> None:
    """Add the chi-square test's p-value of each group's rows against its planned share, or an
    equal one where none is planned."""
    ratio = sample_ratio_of(_assigned_groups_of(columns, design), planned_shares)
    numbers["group sizes"] = {"p_value": ratio.p_value}


def check_balance(columns: dict[str, pd.Series], numbers: dict[str, dict[str, float]], *,
                  factor: str, column: str) -> None:
    """Add how far apart the groups of `factor` are on `column`: each group's mean less the
    first group's, in standard deviations."""
    table = balance_of(columns, columns[factor], [column]).table
    for row in table.to_dict("records"):
        numbers[balance_name_of(column, factor, row["compared"])] = {
            "differences": row["standardized_mean_difference"]}


def fit_design(packet: Path, columns: dict[str, pd.Series], design: Design,
               fits: dict[str, object], numbers: dict[str, dict[str, float]], *, target: str,
               three_way: list[list[str]], randomized_by: str | None, confidence: float,
               anova_table: str) -> None:
    """Fit the design's one model of `target`, with each Factor, each pair of them and the
    interactions `three_way`, by the Toolbox's own `effects_of`, and add each effect. Print the
    ANOVA table, where there is one, beside the packet's file `anova_table`."""
    read = {**columns, target: _target_values(columns, target)}
    fit = effects_of(read, design, target, three_way=three_way, randomized_by=randomized_by,
                     level=confidence)
    fits[target] = fit
    for name, row in fit.effects[["effect", "lower", "upper"]].to_dict("index").items():
        numbers[effect_name_in(target, str(name))] = row
    if fit.lenth is not None:
        numbers[target] = {"lenth_pse": fit.lenth.pse, "lenth_margin": fit.lenth.margin}
    if fit.anova is not None:
        print_anova(fit.anova, target, packet / anova_table)


def print_anova(anova: pd.DataFrame, target: str, path: Path) -> None:
    """Print each sum of squares and F of the `anova` of `target` beside the one the run
    published in the file at `path`, where the packet holds it. They aren't compared, since the
    run log the script is made from holds neither."""
    published = {}
    if path.is_file():
        with path.open(encoding="utf-8", newline="") as opened:
            published = {row["term"]: row for row in csv.DictReader(opened)}
    else:
        print(f"The packet has no {path.name}, so the ANOVA table has nothing beside it.")
    print(f"\nThe ANOVA table of {target}, which isn't part of the verdict:")
    print(f"{'term':<34}{'number':<16}{'published':>16}{'made again':>16}")
    for term, row in anova.to_dict("index").items():
        for name, column in (("sum_sq", "sum_of_squares"), ("F", "F")):
            if np.isnan(row[name]):
                continue
            given = "-"
            if term in published:
                given = f"{float(published[term][column]):.8g}"
            print(f"{term:<34}{column:<16}{given:>16}{row[name]:>16.8g}")


def add_tests_of_terms(design: Design, fits: dict[str, object],
                       numbers: dict[str, dict[str, float]], *,
                       declared: dict[str, list[str]], confidence: float) -> None:
    """Add each term's one test, with its p-value adjusted: by Holm over the `declared` terms of
    every Target, and by Benjamini-Hochberg over each Target's other terms."""
    names, tests, p_values = [], [], []
    for target, fit in fits.items():
        for term, test in _term_tests(fit, design, confidence).items():
            is_declared = term_name(term) in declared.get(target, [])
            names.append(term_name_in(target, term_name(term)))
            tests.append((DECLARED if is_declared else EXPLORATORY, target))
            p_values.append(test.p_value)
    for name, p_value, adjusted in zip(names, p_values, _adjusted_by_family(tests, p_values),
                                       strict=True):
        numbers[name] = {"p_value": p_value, "adjusted_p_value": adjusted}


def compare_levels(columns: dict[str, pd.Series], design: Design, fits: dict[str, object],
                   numbers: dict[str, dict[str, float]], *, target: str, better: str | None,
                   confidence: float, spread_by: str | None = None) -> None:
    """Add, for each Factor, each level's mean of `target`, its difference from the best level,
    or from the one with the most rows where neither way is `better`, and its spread, across
    the periods of the column `spread_by` where one is named, by the Toolbox's own comparison
    with the best."""
    values = _target_values(columns, target).to_numpy(dtype=float)
    codes = np.column_stack([_codes_of(columns[factor], design.levels[factor])
                             for factor in design.factors])
    present = ~np.isnan(values) & (codes >= 0).all(axis=1)
    periods = None if spread_by is None else columns[spread_by].array[present]
    for place, factor in enumerate(design.factors):
        table = _comparison_of(values[present], codes[present], place, design, better=better,
                               level=confidence, yes_no=fits[target].yes_no,
                               periods=periods).table
        for row in table.to_dict("records"):
            numbers[level_name_of(target, factor, str(row["level"]))] = {
                name: float(row[name]) for name in LEVEL_NUMBERS}


# --- Beside what the run published ------------------------------------------------------------

# The numbers of each level the run log holds, by their names there.
LEVEL_NUMBERS = ("estimate", "difference", "low", "high", "spread", "spread_low", "spread_high",
                 "adjusted_spread")


def balance_name_of(column: str, factor: str, compared: str) -> str:
    """What the result calls the gap on `column` between two groups of `factor`."""
    return f"{column} by {factor}: {compared}"


def effect_name_in(target: str, effect: str) -> str:
    """What the result calls one `effect` on `target`, by its name in the effects table."""
    return f"{target}: {effect}"


def term_name_in(target: str, term: str) -> str:
    """What the result calls the test of `term` on `target`."""
    return f"{target}: test of {term}"


def level_name_of(target: str, factor: str, level: str) -> str:
    """What the result calls one `level` of `factor`, compared with another on `target`."""
    return f"{target}: level {level} of {factor}"


def numbers_by_part(numbers: dict[str, dict[str, float]]
                    ) -> dict[str, dict[str, dict[str, float]]]:
    """Each number, under the rows it was worked out on: every row."""
    return {EVERY_ROW: numbers}
