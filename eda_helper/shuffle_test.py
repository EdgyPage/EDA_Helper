"""The shuffle test, the one place a Monte Carlo permutation test is made.

A shuffle test asks whether a statistic of the real rows beats what the same statistic gives
once the rows' link is broken. Its p is `(1 + the copies at least as good) / (copies + 1)`,
ties counted as at least as good, and it keeps the relation where `p <= alpha`. If there is
no relation and each allowed shuffle is as likely as the real order (exchangeability), the
chance that this test alone keeps a relation is at most `alpha` for any number of copies.
The smallest possible p is 1 / (copies + 1). If all scores tie, p is 1.

A statistic is a gain, larger is better. It is called with a stack of shuffled values, one
copy per row of its first axis, and returns one score for each, so a caller computes its fixed
work once (a fit's pseudo-inverse, a neighbour table) and re-reads it across the copies,
never refitting per copy. The values are a Target (one value per row) or a Predictor's block
(one row of columns per row, such as its one-hot columns or a collinear cluster), and every
column of a row moves with it.

The copies are drawn from the run's seed and the shuffled thing's name, one generator per
copy, so a run repeats exactly and a stack's size never changes a copy. Where the rows carry a
Unit key, a shuffle moves whole Units: every row of a Unit takes another Unit's values
together, in order, from a Unit with as many rows; a Unit no other Unit matches in size keeps
its own values. Asked `within_units`, a shuffle instead reorders the rows inside each Unit, and
every Unit keeps its own values.

`NullTable` keeps one null per shape: every Predictor whose statistic has the same null (equal
counts of equal-count bins, for mutual information) reads one set of shuffles. A screen of many
Predictors decides as one family with Benjamini-Hochberg (`kept_in_family`), and draws enough
copies (`copies_for_family`) for the floor to sit below alpha over the family's size.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Callable, Hashable
from dataclasses import dataclass

import numpy as np

from .intervals import benjamini_hochberg_adjusted, unit_codes_of
from .text import number_text, p_value_text, percent_text

# The copies a shuffle test draws by default: p's floor is then 1 / 100.
DEFAULT_COPIES = 99
# The p at or below which a shuffle test keeps the relation.
ALPHA = 0.05
# The most bytes one stack of copies holds, so a large Target is scored a few copies at a time.
_STACK_BYTES = 64 * 2**20

Statistic = Callable[[np.ndarray], np.ndarray]


@dataclass(frozen=True, kw_only=True)
class ShuffleTest:
    """One shuffle test's result: the shuffled thing's `name`, the `seed` and number of
    `copies` drawn, the real rows' `statistic`, how many copies did `at_least_as_good`, ties
    included, and the `alpha` its p is judged at."""

    name: str
    seed: int
    copies: int
    alpha: float
    statistic: float
    at_least_as_good: int

    @property
    def p(self) -> float:
        """One plus the copies at least as good as the real rows, over the copies plus one."""
        return (1 + self.at_least_as_good) / (self.copies + 1)

    @property
    def kept(self) -> bool:
        """Whether the relation is kept: p at most alpha."""
        return self.p <= self.alpha

    def sentence(self, what: str) -> str:
        """The Report's sentence on this test, `what` naming what was shuffled."""
        verdict = "kept" if self.kept else "not kept"
        threshold = number_text(self.alpha, pastable=True)
        if math.isfinite(self.alpha) and float(threshold) != self.alpha:
            threshold = f"about {threshold}"
        # A percentage with one decimal place could round the upper bound down to zero.
        bound = (percent_text(self.alpha, whole_bare=True) if self.alpha == round(self.alpha, 3)
                 else "the chosen threshold")
        return (f"A shuffle test shuffled {what} {number_text(self.copies)} times from seed "
                f"{self.seed}: {p_value_text(self.p)}, {verdict} at {threshold}. "
                "To calculate p, the test counts shuffled scores equal to the real score "
                "as well as higher scores. It keeps the relation if the unrounded p is at "
                "or below the threshold. "
                "If there is no relation and each allowed shuffle is as likely as the real "
                f"order, the chance that this test alone keeps a relation is at most {bound}.")


def p_value(real: float, copies: np.ndarray) -> float:
    """The shuffle test's p: one plus the `copies` at least as good as the `real` statistic,
    ties included, over the copies plus one."""
    return (1 + _at_least_as_good(real, copies)) / (len(copies) + 1)


def _at_least_as_good(real: float, copies: np.ndarray) -> int:
    return int((np.asarray(copies) >= real).sum())


def run(statistic: Statistic, values: np.ndarray, *, seed: int, name: str,
        copies: int = DEFAULT_COPIES, alpha: float = ALPHA,
        units: np.ndarray | None = None, within_units: bool = False) -> ShuffleTest:
    """The shuffle test of `statistic` on `values` (a Target, or a Predictor's block of
    columns), its copies drawn from `seed` and `name`. Where `units` are given it moves whole
    Units, or the rows inside each where `within_units`."""
    real = float(statistic(values[None])[0])
    shuffled = shuffled_statistics(statistic, values, seed=seed, name=name, copies=copies,
                                   units=units, within_units=within_units)
    return ShuffleTest(name=name, seed=seed, copies=copies, alpha=alpha, statistic=real,
                       at_least_as_good=_at_least_as_good(real, shuffled))


def shuffled_statistics(statistic: Statistic, values: np.ndarray, *, seed: int, name: str,
                        copies: int = DEFAULT_COPIES, units: np.ndarray | None = None,
                        within_units: bool = False) -> np.ndarray:
    """The `statistic` of each of `copies` shuffles of `values`, drawn from `seed` and `name`,
    moving whole `units` where given, or the rows inside each where `within_units`: the null
    the real statistic is read against."""
    draw = _order_drawer(len(values), units, within_units)
    name_seed = _name_seed(name)
    per_stack = max(1, _STACK_BYTES // max(1, values.nbytes))
    scores = []
    for first in range(0, copies, per_stack):
        orders = np.stack([draw(np.random.default_rng([seed, name_seed, copy]))
                           for copy in range(first, min(first + per_stack, copies))])
        scores.append(np.asarray(statistic(values[orders]), dtype=float))
    return np.concatenate(scores) if scores else np.empty(0)


class NullTable:
    """One null per shape for a Target's shuffles: each statistic whose null depends only on
    its shape (as mutual information with equal-count bins depends only on the bin counts)
    reads the null drawn for the first statistic of its shape."""

    def __init__(self, target: np.ndarray, *, seed: int, name: str,
                 copies: int = DEFAULT_COPIES, units: np.ndarray | None = None,
                 within_units: bool = False) -> None:
        self._target = target
        self._seed = seed
        self._name = name
        self._copies = copies
        self._units = units
        self._within_units = within_units
        self._nulls: dict[Hashable, np.ndarray] = {}

    def null(self, shape: Hashable, statistic: Statistic) -> np.ndarray:
        """The null of `shape`, drawn with `statistic` the first time the shape is asked for."""
        if shape not in self._nulls:
            self._nulls[shape] = shuffled_statistics(statistic, self._target, seed=self._seed,
                                                     name=self._name, copies=self._copies,
                                                     units=self._units,
                                                     within_units=self._within_units)
        return self._nulls[shape]


def copies_for_family(size: int, alpha: float = ALPHA) -> int:
    """The copies a screen of `size` tests draws, so that p's floor, 1 / (copies + 1), sits at
    or below alpha / size: at least `DEFAULT_COPIES`."""
    return max(DEFAULT_COPIES, math.ceil(round(size / alpha, 6)) - 1)


def can_reach_alpha(units: np.ndarray, alpha: float = ALPHA, *,
                    within_units: bool = False) -> bool:
    """Whether shuffles of whole `units`, or of the rows inside each where `within_units`,
    have enough different orders for p to be expected to reach `alpha`. A Unit swaps only with
    Units of as many rows, and about one copy in as many as there are orders is the real order
    again."""
    fewest = round(1 / alpha)
    sizes = np.bincount(unit_codes_of(np.asarray(units)))
    # The sizes of the groups whose members change places: the rows of each Unit, or the Units
    # of each size. `fewest` groups of two, or one group of `fewest`, have more orders than
    # `fewest`, so counting more changes nothing and would multiply into very large numbers.
    groups = np.sort(sizes)[-fewest:] if within_units else np.bincount(sizes)
    counted = np.minimum(groups, fewest).tolist()
    return math.prod(math.factorial(count) for count in counted) >= fewest


def kept_in_family(p_values: list[float], alpha: float = ALPHA) -> list[bool]:
    """Whether each of one family's shuffle tests is kept, its Benjamini-Hochberg adjusted
    p-value at most `alpha`, in the order given."""
    return [adjusted <= alpha for adjusted in benjamini_hochberg_adjusted(p_values)]


def _name_seed(name: str) -> int:
    """A whole number from `name` that is the same in every run, for its copies' generators."""
    return int.from_bytes(hashlib.sha256(name.encode("utf-8")).digest()[:8], "big")


def _order_drawer(rows: int, units: np.ndarray | None, within_units: bool
                  ) -> Callable[[np.random.Generator], np.ndarray]:
    """A function drawing one shuffle's row order from a generator: row `i` of a copy takes
    the values of row `order[i]`. Where `units` are given, each Unit takes the rows of
    another Unit with as many rows, in their order; a Unit no other Unit matches in size
    keeps its own. Where `within_units`, each Unit takes its own rows in another order."""
    if units is None:

        def shuffle(rng: np.random.Generator) -> np.ndarray:
            return rng.permutation(rows)
        return shuffle
    codes = unit_codes_of(np.asarray(units))
    grouped = np.argsort(codes, kind="stable")
    if within_units:

        def shuffle_inside(rng: np.random.Generator) -> np.ndarray:
            order = np.empty(rows, dtype=np.intp)
            # Sorted by Unit, then by a random number, each Unit's rows come in a random order.
            order[grouped] = np.lexsort((rng.random(rows), codes))
            return order
        return shuffle_inside
    sizes = np.bincount(codes)
    starts = np.cumsum(sizes) - sizes
    unit_of_grouped = codes[grouped]
    offset = np.arange(rows) - starts[unit_of_grouped]
    alike = [np.flatnonzero(sizes == size) for size in np.unique(sizes)]

    def draw(rng: np.random.Generator) -> np.ndarray:
        taken = np.empty(len(sizes), dtype=np.intp)
        for same_size in alike:
            taken[same_size] = rng.permutation(same_size)
        # Grouped row r is row `offset[r]` of its Unit; in the copy it takes the same row of
        # the Unit drawn in its Unit's place.
        source_start = starts[taken[unit_of_grouped]]
        order = np.empty(rows, dtype=np.intp)
        order[grouped] = grouped[source_start + offset]
        return order
    return draw
