"""Collinearity among the Predictors (VIF, GVIF for categories, condition indices on scaled
columns) and the Target-blind VIF pruning Proposal.

The more Predictors overlap, the harder a model finds it to tell their effects apart, and
the less certain each one's estimated effect is than it would be alone. Collinearity widens
a model's intervals; it doesn't bias its estimates. Everything here reads the Predictors
alone and never a Target, so a pruning chosen from it doesn't lean on the Target, one of the
conditions for the tests made later on the kept Predictors to be valid. It reads the rows
it is given: explore's step decides which part of the Split.

- **VIF**, the variance inflation factor: how many times the overlap with the other
  Predictors multiplies the variance of a Predictor's estimated effect, read off the
  diagonal of the inverse of the Predictors' correlation matrix.
- **GVIF**, Fox and Monette's (1992) generalized VIF, for a category, which takes one 0/1
  column for each level but the first: the same whichever level is left out. Raised to
  1 / df (df its 0/1 columns) it is on a VIF's scale, and is what the thresholds read.
- **Condition indices**, Belsley, Kuh and Welsch's (1980), on columns each divided by the
  square root of its sum of squares, so a column's units don't matter (statsmodels'
  condition number reads unscaled columns, and is never the verdict here), with the share
  of each coefficient's variance on each index, which names the Predictors a
  near-dependency involves.
- **The pruning Proposal**: drop the Predictor with the highest VIF, measure again, and so
  on until every VIF is under 10, with those over 5 flagged; one Proposal per collinear
  group. The Decision may keep another member of the group. Predictors are never pooled
  into a principal component.

The Predictors are read a chunk of rows at a time, twice: once for their means and levels,
once for their cross-products, so memory holds one chunk and a table the size of the
Predictors' 0/1 and number columns squared. A row any Predictor lacks is left out of every
measure. Each measure's Statistics guide entry names its source.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .cache import SLICE_ROWS
from .records import Proposal
from .refusals import refuse
from .suite_transforms import is_number_dtype
from .text import number_text
from .wording import joined_as_list

# A VIF over 5 is flagged, and pruning drops Predictors until every VIF is under 10: both the
# rule of thumb THRESHOLD_SOURCE gives.
FLAG_VIF = 5
PRUNE_VIF = 10
THRESHOLD_SOURCE = ("the rule of thumb in James, Witten, Hastie and Tibshirani, An "
                    "Introduction to Statistical Learning, 2nd ed. (2021), section 3.3.3")
# The VIF table's flags, as its caption says them: the one statement of both thresholds
# beside the table.
VIF_FLAGS_SENTENCE = (f'The flag column comes from the VIF column: "over {FLAG_VIF}" is worth '
                      f'a look, and "{PRUNE_VIF} or more" is serious, where pruning starts.')
# A near-dependency is a condition index over 30 with two or more coefficients holding over
# half their variance on it (Belsley, Kuh and Welsch 1980).
NEAR_DEPENDENCY_INDEX = 30
NEAR_DEPENDENCY_SHARE = 0.5
# How many numbers a chunk of the design may hold at once: 16 MB of float64.
DESIGN_CELLS = 2_000_000
# The step the pruning Proposal comes from.
STEP = "collinearity_and_pruning"
VIF_TABLE_COLUMNS = ["predictor", "kind", "df", "GVIF", "GVIF^(1/(2 df))", "VIF", "flag", "n"]


@dataclass(frozen=True, kw_only=True)
class _Design:
    """The Predictors as a model's columns, summed over the rows every Predictor has.

    `names` are the columns: a number's own name, and `site=south` for each level of a
    category but its first. `terms` maps each Predictor to its columns' positions, and
    `kinds` to "number" or "category". `means` are the columns' means over `rows` rows, and
    `centred` the sums of the products of each two columns' distances from their means."""

    names: list[str]
    terms: dict[str, list[int]]
    kinds: dict[str, str]
    rows: int
    means: np.ndarray
    centred: np.ndarray


def vif_table(columns: dict[str, pd.Series], predictors: list[str]) -> pd.DataFrame:
    """Each Predictor's VIF: how many times its overlap with the other Predictors multiplies
    the variance of its estimated effect (the Statistics guide's "VIF" and "GVIF" entries).
    Read from `columns`, as `open_clean_dataset` gives them, taking only the columns
    `predictors` names.

    One row per Predictor: its kind ("number" or "category"); its df, the model columns it
    takes (1 for a number, a category's levels less one); its GVIF, which for a number is its
    VIF; the GVIF raised to 1 / (2 df), as Fox and Monette compare Predictors of different
    df; its VIF, the GVIF raised to 1 / df, which the thresholds read; its flag ("over 5",
    "10 or more" or ""); and the rows it was measured on. A Predictor that is an exact copy
    or sum of others has an endless VIF, inf."""
    design = _design_of(columns, predictors)
    correlations = _correlations_of(design)
    gvifs = _gvifs_of(design, correlations, predictors)
    rows = []
    for name in predictors:
        df = len(design.terms[name])
        vif = _vif_of_gvif(gvifs[name], df)
        rows.append([name, design.kinds[name], df, gvifs[name], gvifs[name] ** (1 / (2 * df)),
                     vif, _flag_of(vif), design.rows])
    return pd.DataFrame(rows, columns=VIF_TABLE_COLUMNS)


def condition_indices(columns: dict[str, pd.Series], predictors: list[str]) -> pd.DataFrame:
    """Belsley, Kuh and Welsch's condition indices of the Predictors `predictors` names, from
    `columns`: a check for combinations of Predictors that nearly cancel out, which names
    the Predictors each involves (the Statistics guide's "Condition indices" entry).

    Every model column, the intercept's too, is first divided by the square root of its sum
    of squares, so units don't matter. One row per index, smallest first, with the share of
    each coefficient's variance (the intercept's and each model column's) that lies on it,
    each coefficient's shares adding up to 1, and whether it is a near-dependency: an index
    over 30 with two or more coefficients, the intercept counted, holding over half their
    variance on it. An exact dependency shows as an index of about 10^8, the largest float64
    arithmetic tells apart from endless."""
    design = _design_of(columns, predictors)
    rows = design.rows
    size = len(design.names) + 1
    products = np.empty((size, size))
    products[0, 0] = rows
    products[0, 1:] = rows * design.means
    products[1:, 0] = rows * design.means
    products[1:, 1:] = design.centred + rows * np.outer(design.means, design.means)
    lengths = np.sqrt(np.diag(products))
    values, vectors = np.linalg.eigh(products / np.outer(lengths, lengths))
    values = np.maximum(values, values.max() * size * np.finfo(np.float64).eps)
    indices = np.sqrt(values.max() / values)
    shares = vectors ** 2 / values
    proportions = shares / shares.sum(axis=1, keepdims=True)
    order = np.argsort(indices)
    ordered_proportions = proportions[:, order]
    by_term = dict(zip(["intercept", *design.names], ordered_proportions, strict=True))
    table = pd.DataFrame({"condition index": indices[order], **by_term})
    shares_over_half = (ordered_proportions > NEAR_DEPENDENCY_SHARE).sum(axis=0)
    table["near-dependency"] = ((table["condition index"] > NEAR_DEPENDENCY_INDEX)
                                & (shares_over_half >= 2))
    return table


def pruning_proposals(columns: dict[str, pd.Series], predictors: list[str], keep: list[str],
                      artifact_id: str) -> list[Proposal]:
    """One pruning Proposal per collinear group of the Predictors `predictors` names, from
    `columns`, never reading any other column, so never a Target (the Statistics guide's
    "Pruning Predictors by VIF" entry).

    The Predictor with the highest VIF of 10 or more is dropped, the VIFs measured again
    without it, and so on until every VIF is under 10; the first in `predictors` goes on a
    tie. A Predictor in `keep`, one a Decision keeps, is never dropped, so the next highest
    goes in its place. Two Predictors flagged over 5 are in one group when, alone together,
    they would have VIFs over 5, or when dropping one cuts the other's VIF to a fifth or
    less. Each Proposal's change names the Predictors to drop, in the order they go, and the
    group's members to keep. A group whose Predictors over 10 are all kept by a Decision
    still has its Proposal, dropping nothing, so the VIFs left over 10 are shown.
    `artifact_id` is the id of the VIF table's Artifact, such as `table:collinearity`."""
    for name in keep:
        if name not in predictors:
            refuse(f"{name} isn't one of the Predictors, so a Decision can't keep it. The "
                   f"Predictors are {', '.join(predictors)}.")
    design = _design_of(columns, predictors)
    correlations = _correlations_of(design)
    vifs_before = _vifs_of(design, correlations, predictors)
    dropped = _dropped_in_turn(design, correlations, predictors, keep)
    vifs_after = _vifs_of(design, correlations,
                          [name for name in predictors if name not in dropped])
    kept_over = [name for name in keep if vifs_after.get(name, 0.0) >= PRUNE_VIF]
    proposals = []
    for group in _groups_of(design, correlations, predictors, vifs_before, dropped + kept_over):
        proposals.append(_proposal_of(group, dropped, vifs_before, vifs_after, keep,
                                      artifact_id))
    return proposals


def _dropped_in_turn(design: _Design, correlations: np.ndarray, predictors: list[str],
                     keep: list[str]) -> list[str]:
    """The Predictors dropped, in order: each time the highest VIF of 10 or more among those
    not kept, the first in `predictors` on a tie."""
    remaining = list(predictors)
    dropped = []
    while True:
        vifs = _vifs_of(design, correlations, remaining)
        candidates = [name for name in remaining
                      if name not in keep and vifs[name] >= PRUNE_VIF]
        if not candidates:
            return dropped
        highest = max(candidates, key=vifs.get)
        dropped.append(highest)
        remaining.remove(highest)


def _groups_of(design: _Design, correlations: np.ndarray, predictors: list[str],
               vifs_before: dict[str, float], anchors: list[str]) -> list[list[str]]:
    """The collinear groups holding an anchor (a dropped Predictor, or a kept one left at 10
    or more), each in `predictors`' order, in the anchors' order. An anchor linked to no
    other Predictor is a group of one."""
    flagged = [name for name in predictors if vifs_before[name] > FLAG_VIF]
    # Each flagged Predictor's VIFs with it dropped from every Predictor.
    without = {}
    for name in flagged:
        without[name] = _vifs_of(design, correlations,
                                 [member for member in predictors if member != name])
    group_of = {name: {name} for name in flagged}
    for position, one in enumerate(flagged):
        for other in flagged[position + 1:]:
            if _are_linked(design, correlations, one, other, vifs_before, without):
                merged = group_of[one] | group_of[other]
                for name in merged:
                    group_of[name] = merged
    groups = []
    for name in anchors:
        members = [member for member in predictors if member in group_of.get(name, {name})]
        if members not in groups:
            groups.append(members)
    return groups


def _are_linked(design: _Design, correlations: np.ndarray, one: str, other: str,
                vifs_before: dict[str, float], without: dict[str, dict[str, float]]) -> bool:
    """Whether two Predictors alone together would have VIFs over 5, or dropping either
    from every Predictor cuts the other's VIF to a fifth or less (`vifs_before` the VIFs
    among every Predictor, `without` them with each flagged one dropped)."""
    alone = _vifs_of(design, correlations, [one, other])
    if max(alone.values()) > FLAG_VIF:
        return True
    for name, dropped in ((one, other), (other, one)):
        after = without[dropped][name]
        if math.isfinite(after) and after * FLAG_VIF <= vifs_before[name]:
            return True
    return False


def _proposal_of(group: list[str], dropped: list[str], vifs_before: dict[str, float],
                 vifs_after: dict[str, float], keep: list[str], artifact_id: str) -> Proposal:
    """The pruning Proposal for one collinear group."""
    drops = [name for name in dropped if name in group]
    members_kept = [name for name in group if name not in drops]
    return Proposal(id=f"prune:{','.join(sorted(group))}", step=STEP, columns=group,
                    change={"drop": drops, "keep": members_kept},
                    evidence=_evidence_of(group, drops, members_kept, vifs_before,
                                          vifs_after, keep),
                    artifact_ids=[artifact_id])


def _evidence_of(group: list[str], drops: list[str], members_kept: list[str],
                 vifs_before: dict[str, float], vifs_after: dict[str, float],
                 keep: list[str]) -> str:
    """The pruning Proposal's evidence, in plain sentences."""
    before = ", ".join(f"{name} {_vif_text(vifs_before[name])}" for name in group)
    if len(group) == 1:
        text = (f"{group[0]} overlaps with the other Predictors: its VIF is {before}, the "
                "number of times that overlap multiplies the variance of its estimated "
                "effect.")
    else:
        text = (f"{joined_as_list(group)} overlap with each other. Their VIFs, the number of "
                "times that overlap multiplies the variance of each one's estimated effect, "
                f"are {before}.")
    decided = [name for name in group if name in keep]
    if drops:
        text += f" Proposed: drop {_drop_order(drops)}."
        if decided:
            text += (f" Your Decision keeps {joined_as_list(decided)}, so the next highest "
                     "goes in its place.")
    else:
        text += f" Your Decision keeps {joined_as_list(decided)}, so nothing is dropped."
    if members_kept:
        after = ", ".join(f"{name} {_vif_text(vifs_after[name])}" for name in members_kept)
        text += f" That leaves {after}."
    return text + (f" Dropping stops once every VIF is under {PRUNE_VIF}, other than those a "
                   f"Decision keeps: a VIF of {PRUNE_VIF} or more is taken as serious and one "
                   f"over {FLAG_VIF} is flagged, by {THRESHOLD_SOURCE}. Your Decision may keep "
                   "another member of the group: the next highest VIF is then dropped in its "
                   "place. Nothing is pooled into a principal component, and only the "
                   "Predictors were read, never a Target.")


def _drop_order(drops: list[str]) -> str:
    """The Predictors to drop, as the evidence says it: "a, the highest VIF" or "a, then b,
    the highest VIF each time, measured again after each drop"."""
    if len(drops) == 1:
        return f"{drops[0]}, the highest VIF"
    return (f"{', then '.join(drops)}, the highest VIF each time, measured again after "
            "each drop")


def _vif_text(vif: float) -> str:
    """A VIF as the evidence writes it: rounded to two decimal places, then written as every
    number a person reads (so 2.50 reads 2.5)."""
    if math.isinf(vif):
        return "endless (an exact copy or sum of others)"
    return number_text(round(vif, 2))


def _flag_of(vif: float) -> str:
    """A VIF's flag in the VIF table."""
    if vif >= PRUNE_VIF:
        return f"{PRUNE_VIF} or more"
    if vif > FLAG_VIF:
        return f"over {FLAG_VIF}"
    return ""


def _vif_of_gvif(gvif: float, df: int) -> float:
    """A GVIF on a VIF's scale: raised to 1 / df."""
    return gvif ** (1 / df)


def _vifs_of(design: _Design, correlations: np.ndarray, names: list[str]) -> dict[str, float]:
    """Each named Predictor's VIF, on a VIF's scale, among the named Predictors alone."""
    gvifs = _gvifs_of(design, correlations, names)
    return {name: _vif_of_gvif(gvifs[name], len(design.terms[name])) for name in names}


def _gvifs_of(design: _Design, correlations: np.ndarray, names: list[str]) -> dict[str, float]:
    """Each named Predictor's GVIF among the named Predictors alone: det(R11) times the
    determinant of its block of R's inverse, which is Fox and Monette's
    det(R11) det(R22) / det(R), and for a number the inverse's diagonal, its VIF. A
    Predictor in an exact dependency (R's eigenvalues at or below numpy's rank tolerance)
    has an endless GVIF; any other's comes from R's pseudo-inverse, which leaves the
    dependency out."""
    positions = []
    for name in names:
        positions += design.terms[name]
    within = correlations[np.ix_(positions, positions)]
    values, vectors = np.linalg.eigh(within)
    tolerance = values.max() * len(positions) * np.finfo(np.float64).eps
    exact = vectors[:, values <= tolerance]
    inverse_values = np.zeros_like(values)
    inverse_values[values > tolerance] = 1 / values[values > tolerance]
    inverse = (vectors * inverse_values) @ vectors.T
    gvifs = {}
    start = 0
    for name in names:
        block = slice(start, start + len(design.terms[name]))
        start = block.stop
        if np.abs(exact[block]).max(initial=0.0) > math.sqrt(tolerance):
            gvifs[name] = math.inf
            continue
        gvifs[name] = float(np.linalg.det(within[block, block])
                            * np.linalg.det(inverse[block, block]))
    return gvifs


def _correlations_of(design: _Design) -> np.ndarray:
    """The design's correlation matrix, from its centred cross-products."""
    spreads = np.sqrt(np.diag(design.centred))
    return design.centred / np.outer(spreads, spreads)


def _design_of(columns: dict[str, pd.Series], predictors: list[str]) -> _Design:
    """The Predictors as a model's columns, over the rows every one of them has, read a chunk
    at a time: a first pass for the rows, each number's mean and each category's levels, a
    second for the centred cross-products. Refused for a Predictor that isn't in `columns`,
    isn't a number or a category, or holds one value."""
    for name in predictors:
        if name not in columns:
            refuse(f"{name} isn't a column of the Clean dataset, so it can't be a Predictor.")
    kinds = {name: _kind_of(columns[name]) for name in predictors}
    first_pass = _first_pass(columns, predictors, kinds)
    names, terms, means, levels = _columns_of(columns, predictors, kinds, first_pass)
    centred = np.zeros((len(names), len(names)))
    chunk_rows = max(1, DESIGN_CELLS // len(names))
    for start in range(0, first_pass.length, chunk_rows):
        block = _complete_rows(columns, predictors, kinds, levels, start, start + chunk_rows)
        block -= means
        centred += block.T @ block
    return _Design(names=names, terms=terms, kinds=kinds, rows=first_pass.rows, means=means,
                   centred=centred)


@dataclass(frozen=True, kw_only=True)
class _FirstPass:
    """What the first pass counts over the rows every Predictor has: `length`, the rows in
    all; `rows`, those every Predictor has; each number's sum, smallest and largest; and
    each category's count per level."""

    length: int
    rows: int
    sums: dict[str, float]
    lowest: dict[str, float]
    highest: dict[str, float]
    level_counts: dict[str, np.ndarray]


def _first_pass(columns: dict[str, pd.Series], predictors: list[str],
                kinds: dict[str, str]) -> _FirstPass:
    """The first pass over the Predictors, a chunk of rows at a time."""
    length = len(columns[predictors[0]])
    rows = 0
    sums = dict.fromkeys(predictors, 0.0)
    lowest = dict.fromkeys(predictors, math.inf)
    highest = dict.fromkeys(predictors, -math.inf)
    level_counts = {name: np.zeros(len(columns[name].cat.categories), np.int64)
                    for name in predictors if kinds[name] == "category"}
    for start in range(0, length, SLICE_ROWS):
        values = _chunk_values(columns, predictors, kinds, start, start + SLICE_ROWS)
        present = _rows_every_one_has(values, kinds)
        rows += int(present.sum())
        for name in predictors:
            present_values = values[name][present]
            if kinds[name] == "category":
                level_counts[name] += np.bincount(present_values,
                                                  minlength=len(level_counts[name]))
            elif present_values.size > 0:
                sums[name] += float(present_values.sum())
                lowest[name] = min(lowest[name], float(present_values.min()))
                highest[name] = max(highest[name], float(present_values.max()))
    return _FirstPass(length=length, rows=rows, sums=sums, lowest=lowest, highest=highest,
                      level_counts=level_counts)


def _columns_of(columns: dict[str, pd.Series], predictors: list[str], kinds: dict[str, str],
                counted: _FirstPass
                ) -> tuple[list[str], dict[str, list[int]], np.ndarray, dict[str, list[int]]]:
    """The design's column names, each Predictor's positions among them, the columns'
    means, and each category's levels that take a 0/1 column (every level present but the
    first). Refused for a Predictor that holds one value, or for too few rows."""
    names = []
    terms = {}
    means = []
    levels = {}
    for name in predictors:
        if kinds[name] == "category":
            present = np.flatnonzero(counted.level_counts[name])
            has_one_value = len(present) < 2
            levels[name] = [int(code) for code in present[1:]]
        else:
            has_one_value = counted.lowest[name] == counted.highest[name]
        if has_one_value:
            refuse(f"{name} holds one value in the rows every Predictor has, so it can't "
                   "overlap with the others or explain a Target. Leave it out of the "
                   "Predictors.")
        if kinds[name] == "category":
            terms[name] = list(range(len(names), len(names) + len(levels[name])))
            categories = columns[name].cat.categories
            names += [f"{name}={categories[code]}" for code in levels[name]]
            means += [counted.level_counts[name][code] / counted.rows for code in levels[name]]
        else:
            terms[name] = [len(names)]
            names.append(name)
            means.append(counted.sums[name] / counted.rows)
    if counted.rows <= len(names) + 1:
        refuse(f"Only {number_text(counted.rows)} rows have every Predictor, too few to "
               f"measure how {number_text(len(names))} columns overlap. Leave out the "
               "Predictors most often missing.")
    return names, terms, np.array(means), levels


def _complete_rows(columns: dict[str, pd.Series], predictors: list[str], kinds: dict[str, str],
                   levels: dict[str, list[int]], start: int, stop: int) -> np.ndarray:
    """The design's rows from `start` to `stop` that every Predictor has: each number's
    values, and a 0/1 column for each category level that takes one."""
    values = _chunk_values(columns, predictors, kinds, start, stop)
    present = _rows_every_one_has(values, kinds)
    parts = []
    for name in predictors:
        present_values = values[name][present]
        if kinds[name] == "category":
            parts += [(present_values == code).astype(np.float64) for code in levels[name]]
        else:
            parts.append(present_values)
    return np.column_stack(parts)


def _chunk_values(columns: dict[str, pd.Series], predictors: list[str], kinds: dict[str, str],
                  start: int, stop: int) -> dict[str, np.ndarray]:
    """Each Predictor's values from `start` to `stop`: a number's as floats, NaN when
    missing; a category's as its codes, -1 when missing."""
    values = {}
    for name in predictors:
        part = columns[name].iloc[start:stop]
        if kinds[name] == "category":
            values[name] = part.cat.codes.to_numpy()
        else:
            values[name] = part.to_numpy(dtype=np.float64)
    return values


def _rows_every_one_has(values: dict[str, np.ndarray], kinds: dict[str, str]) -> np.ndarray:
    """Which rows of a chunk every Predictor has a value in."""
    present = np.ones(len(next(iter(values.values()))), dtype=bool)
    for name, part in values.items():
        if kinds[name] == "category":
            present &= part >= 0
        else:
            present &= ~np.isnan(part)
    return present


def _kind_of(series: pd.Series) -> str:
    """A Predictor's kind as collinearity reads it: "number" or "category" (yes/no and ordered
    categories included, each level but the first a 0/1 column). Refused for anything
    else."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        return "category"
    if is_number_dtype(series.dtype):
        return "number"
    refuse(f"{series.name} is neither a number nor a category (it is {series.dtype}), so its "
           "overlap with the other Predictors can't be measured. Use the columns prepare "
           "makes from it instead, such as a date's day of the week.")
