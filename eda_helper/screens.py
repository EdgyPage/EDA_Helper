"""Four Predictor screens, each naming the Predictors worth a model's while for one Target.

A screen reads a Target's Training rows once, as the models read them
(`suite_models.ModelRows`, which `suite_models.model_rows_of` makes), and gives a `Screen`: the
Predictors it keeps, before and after VIF pruning, with the evidence for each Predictor judged.

- `grid` reads the one-Predictor tests the test grid already made, and makes none.
- `mutual_information` counts how much knowing a Predictor's bin tells about the Target's.
- `relief` (ReliefF) asks whether a Predictor differs more, between rows nearly alike, where
  the Target differs than where it doesn't.
- `stability` (stability selection) counts how often a lasso picks a Predictor on halves of
  the rows.

The first three keep a Predictor whose Benjamini-Hochberg adjusted p-value over the Target's
Predictors is at most `shuffle_test.ALPHA`; stability selection keeps what enough halves chose.

A Predictor is judged whole. A category is one Predictor, never its 0/1 columns, and its
missing values are a level of their own. A filled number is read as filled, and its missing
indicator isn't judged: it goes where its Predictor goes. Where the rows carry a Unit key,
every shuffle and every half moves whole Units.

Memory holds a few copies of the Predictors' columns at most: shuffles, distances and halves
are worked through a block at a time.
"""

from __future__ import annotations

import math
import warnings
from collections.abc import Iterator
from dataclasses import dataclass
from functools import partial

import numpy as np
import pandas as pd
from scipy.special import xlogy
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression, lasso_path

from .cache import exact_quantiles, stated_sample
from .collinearity import pruning_proposals
from .intervals import benjamini_hochberg_adjusted, unit_codes_of
from .shuffle_test import ALPHA, NullTable, p_value, shuffled_statistics
from .streamed_fits import design_chunks
from .suite_models import NUMBER_TYPES, TRAINING, ModelRows

# Mutual information: the equal-count bins a number is cut into (one with no more distinct
# values than this keeps its own values), and the shuffled copies of each null.
BINS = 10
MUTUAL_INFORMATION_COPIES = 1_999
# ReliefF: the Training rows whose neighbours are found, the neighbours of each, and the
# shuffled copies of the Target.
RELIEF_ROWS = 500
RELIEF_NEIGHBOURS = 10
RELIEF_COPIES = 999
# Stability selection: the most Training rows it reads, as elastic net's stated sample; the
# pairs of halves; the lasso penalties tried on each half, and the smallest of them as a share
# of the largest; the share of halves that must choose a Predictor; and the most Predictors of
# pure noise it may keep, on average.
STABILITY_ROWS = 50_000
HALF_PAIRS = 25
PENALTIES = 12
SMALLEST_PENALTY_SHARE = 0.01
CHOSEN_SHARE = 0.75
MOST_FALSE_KEEPS = 1
# The steps a fit may take, for the rare one that doesn't converge.
MOST_ITERATIONS = 1_000
# The most bytes of distances held at once.
_DISTANCE_BYTES = 16 * 2**20
# Scores equal but for the order their parts were added in are ties, which a shuffle test
# counts, so each score is rounded here, far below any difference that matters.
_SCORE_DECIMALS = 12


@dataclass(frozen=True, kw_only=True)
class Screen:
    """What one screen found.

    - `name`: the screen's function.
    - `kept`: the Predictors it keeps, in the full list's order, before VIF pruning.
    - `pruned`: those of `kept` left after VIF pruning.
    - `evidence`: one row for each Predictor judged, with its `predictor`, what the screen
      measured (`score`, `p-value`, `adjusted p-value` or `selection share`) and whether it
      was `kept`.
    - `unconverged_fits`: how many of stability selection's fits reached `MOST_ITERATIONS`
      without converging. Their choices are read as they stood.

    A number with filled values has a missing indicator, a 0/1 Predictor marking the filled
    rows. Both lists hold it beside its Predictor; the evidence doesn't."""

    name: str
    kept: tuple[str, ...]
    pruned: tuple[str, ...]
    evidence: pd.DataFrame
    unconverged_fits: int = 0


def grid(rows: ModelRows, ranking: pd.DataFrame) -> Screen:
    """The Predictors the test grid's own tests keep: `ranking` is the Target's
    ranked tests, the grid's table `table:tests-ranked` as a DataFrame, whose adjusted p-values
    are read as they are. A Predictor the grid couldn't test has none and isn't kept."""
    names = _judged_predictors_of(rows)
    adjusted = ranking.set_index("predictor")["adjusted p-value"].reindex(names).to_numpy()
    evidence = pd.DataFrame({"predictor": names, "adjusted p-value": adjusted,
                             "kept": adjusted <= ALPHA})
    return _screen_of("grid", rows, evidence)


def mutual_information(rows: ModelRows) -> Screen:
    """The Predictors whose mutual information with the Target beats its shuffled copies': how
    much knowing a Predictor's bin tells about the Target's, in any shape, not only a straight
    line (0 is nothing). A number, the Target too, is read in `BINS` equal-count bins and a
    category by its levels.

    Predictors with the same bin sizes share one set of copies. Where whole Units move, the
    copies also depend on how the bins lie across the Units, so each Predictor has its own."""
    training = training_positions_of(rows)
    rng = np.random.default_rng(rows.seed)
    target = _bins_of(rows.values[training], rows.target_type not in NUMBER_TYPES, rng)
    units = _training_units_of(rows, training)
    nulls = NullTable(target, seed=rows.seed, name=f"mutual information with {rows.target}",
                      copies=MUTUAL_INFORMATION_COPIES, units=units)
    names = _judged_predictors_of(rows)
    scores = []
    p_values = []
    for name in names:
        bins = _bins_of(rows.predictors[name][training], name in rows.levels, rng)
        information = partial(_mutual_information_of, bins)
        # The Predictors that share a null: those with these bin sizes, or this one alone.
        shares_null = name
        if units is None:
            shares_null = tuple(np.sort(np.bincount(bins)))
        score = float(information(target[None])[0])
        scores.append(score)
        p_values.append(p_value(score, nulls.null(shares_null, information)))
    return _shuffled_screen_of("mutual_information", rows, names, scores, p_values)


def relief(rows: ModelRows) -> Screen:
    """The Predictors whose ReliefF score beats its shuffled copies': between rows nearly
    alike, does the Predictor differ more where the Target differs than where it doesn't? It
    can see a Predictor that matters only together with another.

    The nearest rows are found once, from the Predictors alone, and read again for every
    shuffled copy of the Target."""
    training = training_positions_of(rows)
    names = _judged_predictors_of(rows)
    is_category = np.array([name in rows.levels for name in names], dtype=bool)
    values = np.empty((len(names), len(training)))
    for position, name in enumerate(names):
        values[position] = rows.predictors[name][training]
        if not is_category[position]:
            values[position] /= _range_of(values[position])
    queries = stated_sample(len(training), RELIEF_ROWS, rows.seed).rows
    neighbours = _neighbours_of(values, is_category, queries)
    # How far each query row is from each of its neighbours in each Predictor.
    differences = np.column_stack([
        _differences_of(column[queries][:, None], column[neighbours], category).ravel()
        for column, category in zip(values, is_category, strict=True)])

    target_is_class = rows.target_type not in NUMBER_TYPES
    target = rows.values[training].astype(np.float64)
    if not target_is_class:
        target /= _range_of(target)

    def relief_scores(targets: np.ndarray) -> np.ndarray:
        apart = _differences_of(targets[:, queries][:, :, None], targets[:, neighbours],
                                target_is_class)
        return _relief_scores_of(apart.reshape(len(targets), -1), differences)

    scores = relief_scores(target[None])[0]
    copies = shuffled_statistics(relief_scores, target, seed=rows.seed,
                                 name=f"ReliefF of {rows.target}", copies=RELIEF_COPIES,
                                 units=_training_units_of(rows, training))
    p_values = [p_value(score, copies[:, position]) for position, score in enumerate(scores)]
    return _shuffled_screen_of("relief", rows, names, scores.tolist(), p_values)


def stability(rows: ModelRows) -> Screen:
    """The Predictors a lasso keeps choosing on halves of the Training rows. Each of
    `HALF_PAIRS` random splits into two halves gives two fits at each of `PENALTIES` penalties
    (a lasso for a number, an L1 logistic regression for yes/no), and a Predictor's selection
    share is the largest share of halves that chose it at one penalty.

    Only penalties that choose few Predictors on average count. With m Predictors judged, few
    is at most sqrt((2 x `CHOSEN_SHARE` - 1) x `MOST_FALSE_KEEPS` x m), so 4 of 32. Under the
    method's assumptions that bounds the noise Predictors kept to `MOST_FALSE_KEEPS` on
    average. A Target of three or more classes is read one class against the rest, and a half
    chooses a Predictor when any class's fit does. More than `STABILITY_ROWS` Training
    rows are read as a stated sample."""
    training = training_positions_of(rows)
    positions = training[stated_sample(len(training), STABILITY_ROWS, rows.seed).rows]
    names = _judged_predictors_of(rows)
    design, predictor_of_column = _standardized_design_of(rows, names, positions)
    outcomes = _outcomes_of(rows, positions)
    largest = max(float(np.abs(design.T @ (outcome - outcome.mean())).max(initial=0.0))
                  for outcome in outcomes) / len(positions)
    shares = np.zeros(len(names))
    unconverged_fits = 0
    if largest > 0:
        penalties = largest * np.geomspace(1, SMALLEST_PENALTY_SHARE, PENALTIES)
        times_chosen = np.zeros((PENALTIES, len(names)))
        for half in _halves_of(rows, positions):
            half_design = design[half]
            chosen = np.zeros((PENALTIES, len(names)), dtype=bool)
            for outcome in outcomes:
                coefficients, unconverged = _lasso_fits_of(half_design, outcome[half],
                                                           penalties, rows)
                chosen |= (coefficients != 0) @ predictor_of_column
                unconverged_fits += unconverged
            times_chosen += chosen
        halves = 2 * HALF_PAIRS
        most_chosen = max(1, math.floor(math.sqrt(
            (2 * CHOSEN_SHARE - 1) * MOST_FALSE_KEEPS * len(names))))
        chooses_few = times_chosen.sum(axis=1) <= most_chosen * halves
        shares = times_chosen[chooses_few].max(axis=0, initial=0.0) / halves
    evidence = pd.DataFrame({"predictor": names, "selection share": shares,
                             "kept": shares >= CHOSEN_SHARE})
    return _screen_of("stability", rows, evidence, unconverged_fits)


# What every screen shares


def _judged_predictors_of(rows: ModelRows) -> list[str]:
    """The full list's Predictors, without the missing indicators."""
    indicators = {fill.indicator for fill in rows.fills}
    return [name for name in rows.predictor_sets["full"] if name not in indicators]


def training_positions_of(rows: ModelRows) -> np.ndarray:
    """The positions of the Training rows the models read."""
    return np.flatnonzero(rows.part == TRAINING)


def predictor_column_of(rows: ModelRows, name: str, positions: np.ndarray) -> pd.Series:
    """The Predictor `name` at `positions` as a named column, a category by its levels."""
    values = rows.predictors[name][positions]
    if name in rows.levels:
        values = pd.Categorical.from_codes(values, rows.levels[name])
    return pd.Series(values, name=name)


def _training_units_of(rows: ModelRows, training: np.ndarray) -> np.ndarray | None:
    """Each Training row's Unit, or None with no Unit key."""
    if rows.units is None:
        return None
    return rows.units[training]


def _shuffled_screen_of(name: str, rows: ModelRows, names: list[str], scores: list[float],
                        p_values: list[float]) -> Screen:
    """The screen of one shuffle test for each of `names`, judged as one family."""
    adjusted = np.array(benjamini_hochberg_adjusted(p_values))
    return _screen_of(name, rows, pd.DataFrame({
        "predictor": names, "score": scores, "p-value": p_values,
        "adjusted p-value": adjusted, "kept": adjusted <= ALPHA}))


def _screen_of(name: str, rows: ModelRows, evidence: pd.DataFrame,
               unconverged_fits: int = 0) -> Screen:
    """The screen `evidence` decides, its Predictors before and after VIF pruning."""
    kept = evidence.loc[evidence["kept"], "predictor"].to_list()
    dropped = _dropped_by_vif(rows, kept)
    return Screen(name=name, kept=_with_indicators(rows, kept),
                  pruned=_with_indicators(rows, [predictor for predictor in kept
                                                 if predictor not in dropped]),
                  evidence=evidence, unconverged_fits=unconverged_fits)


def _with_indicators(rows: ModelRows, predictors: list[str]) -> tuple[str, ...]:
    """`predictors` in the full list's order, each with its missing indicator."""
    indicated = {fill.indicator: fill.column for fill in rows.fills}
    return tuple(name for name in rows.predictor_sets["full"]
                 if indicated.get(name, name) in predictors)


def _dropped_by_vif(rows: ModelRows, predictors: list[str]) -> list[str]:
    """The Predictors VIF pruning drops from `predictors`, read on the Training rows. One that
    holds a single value there, such as a category whose levels were all pooled, overlaps with
    nothing and is left out of the reading."""
    training = training_positions_of(rows)
    columns = {}
    for name in predictors:
        values = rows.predictors[name][training]
        if (values == values[0]).all():
            continue
        columns[name] = predictor_column_of(rows, name, training)
    if len(columns) < 2:
        return []
    dropped = []
    for proposal in pruning_proposals(columns, list(columns), [], "table:collinearity"):
        dropped += proposal.change["drop"]
    return dropped


# Mutual information


def _bins_of(values: np.ndarray, is_category: bool, rng: np.random.Generator) -> np.ndarray:
    """Each value's bin, numbered from 0: a category's level, a number of at most `BINS`
    distinct values by its value, or else one of `BINS` equal-count bins. Equal values on a
    bin's edge are dealt to its two sides by `rng`, so the bins stay equal in size."""
    distinct, codes = np.unique(values, return_inverse=True)
    if is_category or len(distinct) <= BINS:
        return codes
    order = np.lexsort((rng.random(len(values)), values))
    bins = np.empty(len(values), dtype=np.int64)
    bins[order] = np.arange(len(values)) * BINS // len(values)
    return bins


def _mutual_information_of(bins: np.ndarray, targets: np.ndarray) -> np.ndarray:
    """The mutual information, in nats, of `bins` with each row of `targets`, one shuffled
    copy of the Target's bins each."""
    width = int(targets.max()) + 1
    height = int(bins.max()) + 1
    first_cell = bins * width
    counts = np.stack([np.bincount(first_cell + target, minlength=height * width)
                       for target in targets]).reshape(len(targets), height, width)
    together = xlogy(counts, counts).sum(axis=(1, 2))
    by_bin = counts.sum(axis=2)
    by_target = counts.sum(axis=1)
    apart = xlogy(by_bin, by_bin).sum(axis=1) + xlogy(by_target, by_target).sum(axis=1)
    size = len(bins)
    return np.round((together - apart) / size + math.log(size), _SCORE_DECIMALS)


# ReliefF


def _range_of(values: np.ndarray) -> float:
    """The spread a number's differences are measured against: from its 1st to its 99th
    percentile, so one extreme value doesn't shrink the rest; its whole range where those are
    equal; or 1 where it never varies."""
    low, high, lowest, highest = exact_quantiles(values, [0.01, 0.99, 0.0, 1.0])
    if high > low:
        return high - low
    if highest > lowest:
        return highest - lowest
    return 1.0


def _differences_of(first: np.ndarray, second: np.ndarray, is_class: bool) -> np.ndarray:
    """How far apart two values are, from 0 to 1: whether two classes differ, or the distance
    between two scaled numbers, at most 1."""
    if is_class:
        return (first != second).astype(np.float64)
    return np.minimum(np.abs(first - second), 1.0)


def _neighbours_of(values: np.ndarray, is_category: np.ndarray, queries: np.ndarray
                   ) -> np.ndarray:
    """The positions of each query row's `RELIEF_NEIGHBOURS` nearest other rows, nearness being
    the sum of every Predictor's difference; `values` holds one Predictor a row."""
    size = values.shape[1]
    count = min(RELIEF_NEIGHBOURS, size - 1)
    queries_at_once = max(1, _DISTANCE_BYTES // (8 * size))
    neighbours = []
    for start in range(0, len(queries), queries_at_once):
        block = queries[start:start + queries_at_once]
        distances = np.zeros((len(block), size))
        for column, category in zip(values, is_category, strict=True):
            distances += _differences_of(column[block][:, None], column, category)
        distances[np.arange(len(block)), block] = np.inf
        nearest = np.argpartition(distances, count - 1, axis=1)[:, :count]
        # A copy, so the block's full ordering, a number for every row, is let go.
        neighbours.append(nearest.copy())
    return np.concatenate(neighbours)


def _relief_scores_of(apart: np.ndarray, differences: np.ndarray) -> np.ndarray:
    """Each copy's ReliefF score of each Predictor: its mean difference over the pairs of
    neighbours whose Target differs, less that over the pairs whose Target doesn't. `apart`
    holds how far each pair's Target differs, a copy a row, and weighs the pair in the two
    means; `differences` holds each pair's difference in each Predictor. A mean over no pair
    is 0."""
    alike = 1.0 - apart
    means = []
    for weights in (apart, alike):
        totals = weights.sum(axis=1, keepdims=True)
        sums = weights @ differences
        means.append(np.divide(sums, totals, out=np.zeros_like(sums), where=totals > 0))
    return np.round(means[0] - means[1], _SCORE_DECIMALS)


# Stability selection


def _standardized_design_of(rows: ModelRows, names: list[str], positions: np.ndarray
                            ) -> tuple[np.ndarray, np.ndarray]:
    """The Predictors at `positions` as a fit's columns, each with mean 0 and standard
    deviation 1 (or 0 where it never varies), and which Predictor each column is of: true at
    the column's row and the Predictor's column."""
    predictors = {name: rows.predictors[name][positions] for name in names}
    levels = {name: rows.levels[name] for name in names if name in rows.levels}
    chunks = design_chunks(rows.values[positions], predictors, levels=levels)
    design = np.concatenate([chunk[:, 1:] for chunk in chunks])
    design -= design.mean(axis=0)
    deviations = design.std(axis=0)
    design /= np.where(deviations > 0, deviations, 1.0)
    # A category has a column for each level but its first.
    widths = [len(levels[name]) - 1 if name in levels else 1 for name in names]
    return design, np.repeat(np.eye(len(names), dtype=bool), widths, axis=0)


def _outcomes_of(rows: ModelRows, positions: np.ndarray) -> list[np.ndarray]:
    """What the fits predict at `positions`: a number Target itself; whether a yes/no Target
    is yes; or, for more classes, whether the Target is each of them."""
    values = rows.values[positions].astype(np.float64)
    if rows.target_type in NUMBER_TYPES:
        return [values]
    classes = range(len(rows.classes))
    if len(rows.classes) == 2:
        classes = [1]
    return [(values == number).astype(np.float64) for number in classes]


def _halves_of(rows: ModelRows, positions: np.ndarray) -> Iterator[np.ndarray]:
    """Which of `positions` each half holds: `HALF_PAIRS` times, a random half of the Units and
    then the rest, a row being its own Unit with no Unit key."""
    units = np.arange(len(positions))
    if rows.units is not None:
        units = unit_codes_of(rows.units[positions])
    unit_count = int(units.max()) + 1
    rng = np.random.default_rng(rows.seed)
    for _ in range(HALF_PAIRS):
        in_first = np.zeros(unit_count, dtype=bool)
        in_first[rng.permutation(unit_count)[:unit_count // 2]] = True
        yield in_first[units]
        yield ~in_first[units]


def _lasso_fits_of(design: np.ndarray, outcome: np.ndarray, penalties: np.ndarray,
                   rows: ModelRows) -> tuple[np.ndarray, int]:
    """Each column's coefficient in the lasso (or, for a class, the L1 logistic regression) at
    each penalty, a penalty a row, and how many of those fits didn't converge. A half whose
    outcome never varies gives every column 0."""
    if len(np.unique(outcome)) < 2:
        return np.zeros((len(penalties), design.shape[1])), 0
    with warnings.catch_warnings():
        # The fits that reach the limit are counted below.
        warnings.simplefilter("ignore", ConvergenceWarning)
        if rows.target_type in NUMBER_TYPES:
            _, by_column, _, iterations = lasso_path(
                design - design.mean(axis=0), outcome - outcome.mean(), alphas=penalties,
                max_iter=MOST_ITERATIONS, return_n_iter=True)
            coefficients = by_column.T
        else:
            coefficients = np.empty((len(penalties), design.shape[1]))
            iterations = []
            for position, penalty in enumerate(penalties):
                model = _l1_logistic(1 / (penalty * len(outcome)), rows.seed)
                model.fit(design, outcome)
                coefficients[position] = model.coef_[0]
                iterations.append(model.n_iter_[0])
    return coefficients, int((np.asarray(iterations) >= MOST_ITERATIONS).sum())


def _l1_logistic(c: float, seed: int) -> LogisticRegression:
    """A logistic regression with the lasso's penalty, which scikit-learn 1.8 and later name
    by `l1_ratio` and earlier versions by `penalty`."""
    lasso = {"l1_ratio": 1}
    if LogisticRegression().penalty == "l2":
        lasso = {"penalty": "l1"}
    return LogisticRegression(C=c, solver="liblinear", max_iter=MOST_ITERATIONS,
                              random_state=seed, **lasso)
