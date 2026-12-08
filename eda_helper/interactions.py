"""Screen Predictor pairs and fit their interaction features."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations

import numpy as np
import pandas as pd

from .cache import exact_quantiles, stated_sample
from .clean_dataset import PART_COLUMN
from .records import Sample
from .suite_models import FittedModel, ModelRows
from .suite_transforms import is_number_dtype, numbers_of
from .text import number_text

# The most Training rows screened for interactions.
SCREEN_ROWS = 200_000
# The most bins per Predictor in the pair screen.
SCREEN_BINS = 16
# The most individual category levels in the screen, before pooling the rest.
SCREEN_LEVELS = 15
# The most conditions in a RuleFit rule.
RULE_CONDITIONS = 2
# The number of strongest RuleFit rules that join the candidates.
STRONGEST_RULES = 10
# The default number of screened candidates made into features.
DEFAULT_INTERACTIONS = 10
# The wider candidate count the guided search may try as its allowance permits.
EXPANDED_INTERACTIONS = 25
# The most interactions a person can request.
MAX_INTERACTIONS = 50
# Making more than this many interaction features warns about memory.
INTERACTION_MEMORY_WARNING = 25
# The most individual levels getting a slope, before pooling the rest.
SLOPE_LEVELS = 9
# The most combinations kept separately for a pair of category Predictors.
COMBINED_LEVELS = 15

# Backfitting makes four passes over the binned Predictors.
_BACKFIT_PASSES = 4
# The Lasso penalty is a share of the first penalty at which all coefficients are zero.
_RULE_PENALTY_SHARE = 0.01
_RULE_SWEEPS = 100
_RULE_TOLERANCE = 0.001
# Keep reusable packed indicators within 16 MiB, even when the fit has many trees.
_RULE_INDICATOR_CACHE_BYTES = 16 * 2**20

_TABLE_COLUMNS = ["first", "second", "conditions", "fast_score", "sources", "weight", "rank"]


@dataclass(frozen=True, kw_only=True)
class RuleCondition:
    """One branch of an existing boosting tree, applied to the fitted model's input.

    A number goes left at or below the threshold. A category goes left if its prepared
    code is in `left_codes`. Missing and unfamiliar categories follow `missing_left`.
    `left` says whether this condition takes the left branch.
    """

    column: str
    left: bool
    missing_left: bool
    threshold: float | None = None
    left_codes: tuple[int, ...] = ()
    known_codes: tuple[int, ...] = ()


@dataclass(frozen=True, kw_only=True)
class InteractionCandidate:
    """A Predictor pair or one RuleFit rule, with the sources that offered it."""

    predictors: tuple[str, ...]
    sources: tuple[str, ...]
    fast_score: float | None
    weight: float = 0.0
    conditions: tuple[RuleCondition, ...] = ()


@dataclass(frozen=True, kw_only=True)
class InteractionScreen:
    """The Training sample, candidates kept for testing, and the screen's table.

    A rank orders eligible candidates by FAST score, then by tree or rule weight.
    Candidates with FAST scores come first. An empty rank means the row is ineligible.
    `kept` contains the highest-ranked candidates up to the caller's limit.
    """

    sample: Sample
    kept: tuple[InteractionCandidate, ...]
    table: pd.DataFrame
    warnings: tuple[str, ...] = ()


def screen_of(columns: Mapping[str, pd.Series], target: str, predictors: Sequence[str], *,
              main_effect_intervals: Mapping[str, Sequence[tuple[float, float]]],
              fits: Sequence[FittedModel] = (), seed: int, keep: int,
              model_rows: ModelRows | None = None,
              training_eligible: np.ndarray | None = None) -> InteractionScreen:
    """Screen Predictor pairs and rules on the same stated Training sample.

    If there is a Split column, only Training rows with a Target are eligible. Without a
    Split column, the caller supplies Training rows alone. `training_eligible` is a boolean
    mask in column row order, false for rows the Split leaves out of fitting and scoring.
    The screen still reads eligible rows with missing Predictor values. For rules using
    prepared inputs, pass the `model_rows` used by the fitted trees, aligned with `columns`.

    `main_effect_intervals` takes each Predictor's already measured main-effect intervals.
    For example, pass `{"items": [(1.0, 3.0)], "site": [(-2.0, 1.0)]}` if those are
    the intervals for items and site. The items interval makes the pair eligible.
    `keep=10` sends up to ten ranked candidates forward.
    """
    warnings = []
    values, is_binary = _target_values_of(columns[target])
    if values is None:
        warnings.append("The interaction screen needs a number or two-class Target.")
        return _screen_result(stated_sample(0, SCREEN_ROWS, seed), [], [], keep, warnings)
    training = np.isfinite(values)
    if PART_COLUMN in columns:
        training &= (columns[PART_COLUMN] == "training").to_numpy(dtype=bool, na_value=False)
    if training_eligible is not None:
        training &= training_eligible
    positions = np.flatnonzero(training)
    sample = stated_sample(len(positions), SCREEN_ROWS, seed)
    if sample.size == 0:
        warnings.append("The interaction screen has no Training rows with a Target.")
        return _screen_result(sample, [], [], keep, warnings)
    positions = positions[sample.rows]
    target_sample = values[positions]
    bins = {name: _bins_of(columns[name].iloc[positions]) for name in dict.fromkeys(predictors)}
    residuals = _residuals_of(target_sample, bins, is_binary)
    supported = _supported_predictors_of(main_effect_intervals)
    tree_pairs, paths = _tree_findings_of(fits, model_rows, warnings)
    screened, pairs = _screened_pairs_of(bins, residuals, supported, tree_pairs)
    scores = {pair.predictors: pair.fast_score for pair in screened}
    rules = _strongest_rules_of(paths, columns, model_rows, positions, target_sample,
                                scores, warnings)
    return _screen_result(sample, screened + rules, pairs + rules, keep, warnings, model_rows)


def _target_values_of(series: pd.Series) -> tuple[np.ndarray | None, bool]:
    if isinstance(series.dtype, pd.CategoricalDtype):
        if len(series.cat.categories) != 2:
            return None, False
        return numbers_of(series), True
    if is_number_dtype(series.dtype):
        return numbers_of(series), False
    if pd.api.types.is_bool_dtype(series.dtype):
        return numbers_of(series), True
    return None, False


def _bins_of(series: pd.Series) -> np.ndarray:
    if is_number_dtype(series.dtype):
        return _number_bins_of(numbers_of(series))
    return _category_bins_of(series)


def _number_bins_of(values: np.ndarray) -> np.ndarray:
    present = np.isfinite(values)
    bins = np.full(len(values), SCREEN_BINS - 1, dtype=np.uint8)
    if not present.any():
        return bins
    bin_count = SCREEN_BINS - int(not present.all())
    observed = values[present]
    probabilities = [cut / bin_count for cut in range(1, bin_count)]
    edges = np.unique(exact_quantiles(observed, probabilities))
    edges = edges[edges < observed.max()]
    bins[present] = np.searchsorted(edges, observed, side="left")
    return bins


def _category_bins_of(series: pd.Series) -> np.ndarray:
    codes, _ = pd.factorize(series, sort=isinstance(series.dtype, pd.CategoricalDtype))
    present = codes >= 0
    bins = np.full(len(codes), SCREEN_BINS - 1, dtype=np.uint8)
    counts = np.bincount(codes[present])
    available = SCREEN_BINS - int(not present.all())
    if len(counts) <= min(available, SCREEN_LEVELS):
        bins[present] = codes[present]
        return bins
    named_count = min(SCREEN_LEVELS, available - 1)
    named = np.sort(np.argsort(-counts, kind="stable")[:named_count])
    mapping = np.full(len(counts), named_count, dtype=np.uint8)
    mapping[named] = np.arange(named_count, dtype=np.uint8)
    bins[present] = mapping[codes[present]]
    return bins


def _residuals_of(target: np.ndarray, bins: dict[str, np.ndarray],
                  is_binary: bool) -> np.ndarray:
    """Backfit one mean per bin, holding the other Predictors' current means steady."""
    residuals = target - target.mean()
    effects = np.zeros((len(bins), SCREEN_BINS))
    counts = [np.bincount(codes, minlength=SCREEN_BINS).clip(min=1) for codes in bins.values()]
    for _ in range(_BACKFIT_PASSES):
        for index, codes in enumerate(bins.values()):
            residuals += effects[index, codes]
            sums = np.bincount(codes, weights=residuals, minlength=SCREEN_BINS)
            effects[index] = sums / counts[index]
            residuals -= effects[index, codes]
    if is_binary:
        chances = np.clip(target - residuals, 0, 1)
        residuals = target - chances
    return residuals


def _fast_score_of(first: np.ndarray, second: np.ndarray, residuals: np.ndarray) -> float:
    """The best reduction in squared residuals from fitting four quadrant means."""
    cells = first * SCREEN_BINS + second
    shape = (SCREEN_BINS, SCREEN_BINS)
    counts = np.bincount(cells, minlength=SCREEN_BINS ** 2).reshape(shape)
    sums = np.bincount(cells, weights=residuals, minlength=SCREEN_BINS ** 2).reshape(shape)
    quadrant_counts = _quadrants_of(counts)
    top_left, top_right, bottom_left, _ = quadrant_counts
    size = len(residuals)
    top = top_left + top_right
    left = top_left + bottom_left
    valid = (top > 0) & (top < size) & (left > 0) & (left < size)
    if not valid.any():
        return 0.0
    quadrant_sums = _quadrants_of(sums)
    reductions = (quadrant_sums ** 2 / quadrant_counts.clip(min=1)).sum(axis=0)
    uncut = sums.sum() ** 2 / size
    return max(0.0, float(reductions[valid].max() - uncut))


def _quadrants_of(grid: np.ndarray) -> np.ndarray:
    """The four quadrant totals at each possible cut, from two cumulative sums."""
    prefix = grid.cumsum(axis=0).cumsum(axis=1)
    top_left = prefix[:-1, :-1]
    top_right = prefix[:-1, -1:] - top_left
    bottom_left = prefix[-1:, :-1] - top_left
    bottom_right = prefix[-1, -1] - top_left - top_right - bottom_left
    return np.stack((top_left, top_right, bottom_left, bottom_right))


def _supported_predictors_of(
    intervals: Mapping[str, Sequence[tuple[float, float]]],
) -> set[str]:
    supported = set()
    for name, effects in intervals.items():
        if any(low > 0 or high < 0 for low, high in effects):
            supported.add(name)
    return supported


def _screened_pairs_of(
    bins: dict[str, np.ndarray], residuals: np.ndarray, supported: set[str],
    tree_pairs: dict[tuple[str, str], dict[str, float]],
) -> tuple[list[InteractionCandidate], list[InteractionCandidate]]:
    screened = []
    candidates = []
    for pair in combinations(sorted(bins), 2):
        first, second = pair
        score = _fast_score_of(bins[first], bins[second], residuals)
        weights = tree_pairs.get(pair, {})
        sources = tuple(weights)
        has_main_effect = first in supported or second in supported
        if has_main_effect:
            sources = ("FAST", *sources)
        item = InteractionCandidate(predictors=pair, sources=sources, fast_score=score,
                                    weight=sum(weights.values()))
        screened.append(item)
        if has_main_effect:
            candidates.append(item)
    for pair in sorted(tree_pairs):
        if pair[0] in bins and pair[1] in bins:
            continue
        weights = tree_pairs[pair]
        item = InteractionCandidate(predictors=pair, sources=tuple(weights), fast_score=None,
                                    weight=sum(weights.values()))
        screened.append(item)
        if supported.intersection(pair):
            candidates.append(item)
    return screened, candidates


def _rank_sort_key(candidate: InteractionCandidate) -> tuple[bool, float, float]:
    score = candidate.fast_score
    return score is None, -(score if score is not None else 0.0), -candidate.weight


def _screen_result(sample: Sample, screened: list[InteractionCandidate],
                   candidates: list[InteractionCandidate], keep: int,
                   warnings: list[str], model_rows: ModelRows | None = None
                   ) -> InteractionScreen:
    ranked = sorted(candidates, key=_rank_sort_key)
    ranks = {id(candidate): rank for rank, candidate in enumerate(ranked, start=1)}
    levels_by_name = model_rows.levels if model_rows is not None else {}
    rows = []
    for candidate in screened:
        first = candidate.predictors[0]
        second = candidate.predictors[1] if len(candidate.predictors) > 1 else ""
        conditions = tuple(_condition_text(condition, levels_by_name)
                           for condition in candidate.conditions)
        rows.append((first, second, conditions, candidate.fast_score,
                     candidate.sources, candidate.weight, ranks.get(id(candidate))))
    table = pd.DataFrame(rows, columns=_TABLE_COLUMNS)
    return InteractionScreen(sample=sample, kept=tuple(ranked[:max(0, keep)]),
                             table=table, warnings=tuple(warnings))


def _condition_text(condition: RuleCondition, levels_by_name: Mapping[str, list[str]]) -> str:
    column = condition.column
    if condition.threshold is None:
        levels = levels_by_name[column]
        left_codes = set(condition.left_codes)
        codes = [code for code in condition.known_codes
                 if (code in left_codes) == condition.left]
        members = ", ".join(str(levels[code]) for code in codes)
        text = f"{column} is in {{{members}}}"
        if condition.left == condition.missing_left:
            text += f", or {column} is missing or unfamiliar to the tree"
        return text
    relation = "at most" if condition.left else "above"
    text = f"{column} is {relation} {number_text(condition.threshold, pastable=True)}"
    if condition.left == condition.missing_left:
        text += f", or {column} is missing in the fitted input"
    return text


def _tree_findings_of(
    fits: Sequence[FittedModel], model_rows: ModelRows | None, warnings: list[str],
) -> tuple[dict[tuple[str, str], dict[str, float]], list[tuple[RuleCondition, ...]]]:
    pairs: dict[tuple[str, str], dict[str, float]] = {}
    paths: dict[frozenset[RuleCondition], tuple[RuleCondition, ...]] = {}
    seen = set()
    for fit in fits:
        estimator = fit.estimator
        if id(estimator) in seen:
            continue
        seen.add(id(estimator))
        if fit.row == "shallow_tree":
            _add_shallow_pairs(pairs, fit)
        elif fit.row == "gradient_boosting":
            _add_boosted_findings(pairs, paths, fit, model_rows, warnings)
    return pairs, list(paths.values())


def _add_shallow_pairs(pairs: dict[tuple[str, str], dict[str, float]],
                       fit: FittedModel) -> None:
    nodes = fit.estimator.tree.tree_
    left, right = nodes.children_left, nodes.children_right
    weighted_impurity = nodes.impurity * nodes.weighted_n_node_samples
    gains = weighted_impurity - weighted_impurity[left] - weighted_impurity[right]
    for pair in fit.split_pairs:
        pairs.setdefault(pair, {}).setdefault("shallow tree", 0.0)
    _add_pairs_from_nodes(pairs, "shallow tree", fit.predictors, nodes.feature, left, right,
                          gains, direct_pairs=set(fit.split_pairs))


def _add_pairs_from_nodes(
    pairs: dict[tuple[str, str], dict[str, float]], source: str, names: Sequence[str],
    features: np.ndarray, left: np.ndarray, right: np.ndarray, gains: np.ndarray,
    *, direct_pairs: set[tuple[str, str]] | None = None,
) -> None:
    pending: list[tuple[int, tuple[str, ...]]] = [(0, ())]
    while pending:
        node, ancestors = pending.pop()
        if features[node] < 0:
            continue
        name = names[features[node]]
        gain = max(0.0, float(gains[node]))
        for ancestor in dict.fromkeys(ancestors):
            if ancestor == name:
                continue
            first, second = sorted((ancestor, name))
            pair = (first, second)
            if direct_pairs is None or pair in direct_pairs:
                weights = pairs.setdefault(pair, {})
                weights[source] = weights.get(source, 0.0) + gain
        next_ancestors = (name,) if direct_pairs is not None else (*ancestors, name)
        pending.append((left[node], next_ancestors))
        pending.append((right[node], next_ancestors))


def _add_boosted_findings(
    pairs: dict[tuple[str, str], dict[str, float]],
    paths: dict[frozenset[RuleCondition], tuple[RuleCondition, ...]],
    fit: FittedModel, model_rows: ModelRows | None, warnings: list[str],
) -> None:
    estimator = fit.estimator
    names, codebooks = _boosting_inputs_of(fit)
    use_categories = model_rows is not None
    if codebooks and not use_categories:
        warning = "Pass the fitted model rows to screen rules with category conditions."
        if warning not in warnings:
            warnings.append(warning)
    for iteration in estimator._predictors:
        for tree in iteration:
            nodes = tree.nodes
            features = np.where(nodes["is_leaf"], -1, nodes["feature_idx"])
            _add_pairs_from_nodes(pairs, "gradient boosting", names, features, nodes["left"],
                                  nodes["right"], nodes["gain"])
            _add_boosted_paths(paths, nodes, tree.raw_left_cat_bitsets, names,
                               codebooks if use_categories else {})


def _boosting_inputs_of(fit: FittedModel) -> tuple[list[str], dict[str, tuple[int, ...]]]:
    """Decode sklearn's fitted input order and category encoder.

    Histogram boosting places the ordinal-encoded categories first. Its tree bitsets use
    the encoder's output codes, which can omit some of the model input's prepared codes.
    """
    estimator = fit.estimator
    mask = estimator.is_categorical_
    if mask is None or not mask.any():
        return fit.predictors, {}
    categorical = [name for name, is_category in zip(fit.predictors, mask, strict=True)
                   if is_category]
    numeric = [name for name, is_category in zip(fit.predictors, mask, strict=True)
               if not is_category]
    encoder = estimator._preprocessor.named_transformers_["encoder"]
    codebooks = {}
    for name, codes in zip(categorical, encoder.categories_, strict=True):
        codebooks[name] = tuple(int(code) for code in codes)
    return categorical + numeric, codebooks


def _add_boosted_paths(
    paths: dict[frozenset[RuleCondition], tuple[RuleCondition, ...]],
    nodes: np.ndarray, bitsets: np.ndarray, names: list[str],
    codebooks: dict[str, tuple[int, ...]],
) -> None:
    pending: list[tuple[int, tuple[RuleCondition, ...]]] = [(0, ())]
    while pending:
        index, path = pending.pop()
        if path:
            paths.setdefault(frozenset(path), path)
        node = nodes[index]
        if node["is_leaf"] or len(path) == RULE_CONDITIONS:
            continue
        column = names[node["feature_idx"]]
        if node["is_categorical"] and column not in codebooks:
            continue
        left, right = _split_conditions_of(bitsets, node, column, codebooks)
        pending.append((node["right"], (*path, right)))
        pending.append((node["left"], (*path, left)))


def _split_conditions_of(bitsets: np.ndarray, node: np.void, column: str,
                         codebooks: dict[str, tuple[int, ...]]
                         ) -> tuple[RuleCondition, RuleCondition]:
    missing_left = bool(node["missing_go_to_left"])
    if not node["is_categorical"]:
        threshold = float(node["num_threshold"])
        return (RuleCondition(column=column, left=True, missing_left=missing_left,
                              threshold=threshold),
                RuleCondition(column=column, left=False, missing_left=missing_left,
                              threshold=threshold))
    known_codes = codebooks[column]
    bits = bitsets[node["bitset_idx"]]
    left_codes = tuple(code for index, code in enumerate(known_codes)
                       if int(bits[index // 32]) & (1 << (index % 32)))
    return (RuleCondition(column=column, left=True, missing_left=missing_left,
                          left_codes=left_codes, known_codes=known_codes),
            RuleCondition(column=column, left=False, missing_left=missing_left,
                          left_codes=left_codes, known_codes=known_codes))


def rule_indicator_of(conditions: Sequence[RuleCondition],
                      predictors: Mapping[str, np.ndarray]) -> np.ndarray:
    """Whether each row follows a fitted rule, using the fit's prepared Predictor columns."""
    indicator = np.ones(len(predictors[conditions[0].column]), dtype=bool)
    for condition in conditions:
        values = predictors[condition.column]
        if condition.threshold is None:
            left = np.isin(values, condition.left_codes)
            missing = (values < 0) | ~np.isin(values, condition.known_codes)
        else:
            values = values.astype(np.float64, copy=False)
            left = values <= condition.threshold
            missing = np.isnan(values)
        left[missing] = condition.missing_left
        indicator &= left if condition.left else ~left
    return indicator


@dataclass(frozen=True, kw_only=True)
class _RuleFitInput:
    """A rule's Lasso statistics and its packed indicator if it fits in the cache."""

    conditions: tuple[RuleCondition, ...]
    bits: np.ndarray | None
    share: float
    variance: float
    covariance: float


def _strongest_rules_of(
    paths: Sequence[tuple[RuleCondition, ...]], columns: Mapping[str, pd.Series],
    model_rows: ModelRows | None, positions: np.ndarray, target: np.ndarray,
    scores: Mapping[tuple[str, ...], float | None], warnings: list[str],
) -> list[InteractionCandidate]:
    if not paths:
        return []
    names = set()
    for path in paths:
        names.update(condition.column for condition in path)
    if model_rows is None:
        predictors = {name: numbers_of(columns[name].iloc[positions])
                      for name in names if name in columns}
    else:
        predictors = _sampled_rule_predictors_of(model_rows, names, positions)
    centered = target - target.mean()
    rules = _rule_fit_inputs_of(paths, predictors, centered, _RULE_INDICATOR_CACHE_BYTES)
    if not rules:
        return []
    coefficients, converged = _rule_coefficients_of(rules, predictors, centered)
    if not converged:
        warnings.append("The rule fit reached its iteration limit. Rule ranks may change.")
    candidates = []
    for rule, coefficient in zip(rules, coefficients, strict=True):
        if coefficient == 0:
            continue
        names = tuple(sorted({condition.column for condition in rule.conditions}))
        strength = abs(float(coefficient)) * np.sqrt(rule.variance)
        candidates.append(InteractionCandidate(predictors=names, sources=("RuleFit",),
                                               fast_score=scores.get(names), weight=strength,
                                               conditions=rule.conditions))
    return sorted(candidates, key=lambda candidate: -candidate.weight)[:STRONGEST_RULES]


def _sampled_rule_predictors_of(rows: ModelRows, names: set[str],
                                positions: np.ndarray) -> dict[str, np.ndarray]:
    """The fitted predictors on the screen's sample, with numeric values at fit precision."""
    predictors = {}
    for name in names.intersection(rows.predictors):
        values = rows.predictors[name][positions]
        if name not in rows.levels:
            values = values.astype(np.float64, copy=False)
        predictors[name] = values
    return predictors


def _rule_fit_inputs_of(
    paths: Sequence[tuple[RuleCondition, ...]], predictors: Mapping[str, np.ndarray],
    centered: np.ndarray, cache_bytes: int,
) -> list[_RuleFitInput]:
    """Read each rule once and cache only as many indicators as the byte budget fits."""
    packed_bytes = (len(centered) + 7) // 8
    cached = 0
    rules = []
    for path in paths:
        if any(condition.column not in predictors for condition in path):
            continue
        indicator = rule_indicator_of(path, predictors)
        share = float(indicator.mean())
        if 0 < share < 1:
            covariance = float(np.sum(centered, where=indicator) / len(centered))
            bits = None
            if cached + packed_bytes <= cache_bytes:
                bits = np.packbits(indicator)
                cached += bits.nbytes
            rules.append(_RuleFitInput(conditions=path, bits=bits, share=share,
                                       variance=share * (1 - share), covariance=covariance))
    return rules


def _rule_coefficients_of(rules: list[_RuleFitInput], predictors: Mapping[str, np.ndarray],
                          centered: np.ndarray,
                           ) -> tuple[np.ndarray, bool]:
    """Fit squared loss plus an L1 penalty by updating one rule coefficient at a time."""
    penalty = _RULE_PENALTY_SHARE * max(abs(rule.covariance) for rule in rules)
    coefficients = np.zeros(len(rules))
    if penalty == 0:
        return coefficients, True
    residuals = centered.copy()
    size = len(centered)
    for _ in range(_RULE_SWEEPS):
        largest_change = 0.0
        residual_sum = residuals.sum()
        for index, rule in enumerate(rules):
            if rule.bits is None:
                indicator = rule_indicator_of(rule.conditions, predictors)
            else:
                indicator = np.unpackbits(rule.bits, count=size).view(bool)
            covariance = (np.sum(residuals, where=indicator) - rule.share * residual_sum) / size
            partial_covariance = covariance + coefficients[index] * rule.variance
            active = max(abs(partial_covariance) - penalty, 0.0)
            coefficient = np.copysign(active / rule.variance, partial_covariance)
            change = coefficient - coefficients[index]
            if change:
                residuals += change * rule.share
                np.subtract(residuals, change, out=residuals, where=indicator)
                coefficients[index] = coefficient
                largest_change = max(largest_change, abs(change))
        if largest_change <= _RULE_TOLERANCE * np.abs(coefficients).max():
            return coefficients, True
    return coefficients, False
