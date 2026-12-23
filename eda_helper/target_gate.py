"""The Target gate, the check made on a Target before a search spends its budget on it: do the
Predictors help either of two simple models beat the baseline on Validation by more than they
do when the Training Target is shuffled?

The two models are a linear fit (least squares, one per class for a Target of classes, its
chances clipped to 0 to 1) and the mean Target of the nearest Training rows. Both read one
design, each column scaled to Training's spread. The baseline is Training's median, or its
share of each class. A number is scored by the median absolute error, and classes by the Brier
score summed over the classes. The statistic of the shuffle test (`shuffle_test.run`) is the
baseline's score less the better model's.

Each model is fitted once. A copy changes only the Training Target, so it reads the linear
fit's solved design and the table of nearest rows again and refits nothing. The copies are
scored a block at a time and the classes one at a time, so neither count grows the memory.

The check never reads the Confirmation part, and it says when it can't run.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import scipy.linalg
from sklearn import config_context
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from . import shuffle_test
from .records import ArtifactData
from .suite_models import KNN_NEIGHBOURS, KNN_WORKING_MEGABYTES, NUMBER_TYPES
from .text import number_text, p_value_text

# A Target's gate as a run records it, a `TargetGate`'s fields, by the Target's name.
TARGET_GATE = "profile:target-gate"
# The measure a Target of numbers is scored in. Classes are scored by the Brier score.
NUMBER_MEASURE = "median absolute error"
# The most bytes one block of copies' shuffled Targets or predictions holds.
_BLOCK_BYTES = 16 * 2**20
# The share of the design's largest variance below which a direction is a repeat of others.
_REPEATED_DIRECTION = 1e-10
# The share of the Target's range (1 for classes) below which two copies' scores differ by
# rounding alone.
_SCORE_ROUNDING = 1e-10


@dataclass(frozen=True, kw_only=True)
class TargetGate:
    """What the check found for one `target`: the `measure` its scores are in (lower is
    better), the Validation scores of the `baseline`, the `linear` fit and the nearest
    `neighbours`, how many of the `copies` (the shuffles) did `at_least_as_good` as the real
    rows, their `p`, and the `seed` they were drawn from. Where the check couldn't run,
    `why_not` says why and the scores, count and p are None. `unit` is what a number Target is
    measured in, where the Run file says."""

    target: str
    measure: str
    copies: int
    seed: int
    baseline: float | None = None
    linear: float | None = None
    neighbours: float | None = None
    at_least_as_good: int | None = None
    p: float | None = None
    why_not: str = ""
    unit: str = ""

    @property
    def ran(self) -> bool:
        """Whether the check could run."""
        return self.p is not None

    @property
    def refused(self) -> bool:
        """Whether the search should stop for this Target: the check ran and p is above
        alpha."""
        return self.p is not None and self.p > shuffle_test.ALPHA

    @property
    def sentences(self) -> str:
        """The decision and its evidence, as the Report and the Run summary say them."""
        if not self.ran:
            return (f"The Target gate could not check {self.target}. {self.why_not} "
                    "The search goes ahead without this check.")
        in_unit = f" in {self.unit}" if self.unit else ""
        brier_gloss = ("" if self.measure == NUMBER_MEASURE else
                       " The Brier score here is the squared miss of the predicted chances, "
                       "summed over the classes.")
        gain = self.baseline - min(self.linear, self.neighbours)
        evidence = (
            f"The {self.measure}{in_unit} on Validation (lower is better, 0 is perfect) was "
            f"{number_text(self.baseline)} for the baseline (which uses no Predictor), "
            f"{number_text(self.linear)} for the linear fit and "
            f"{number_text(self.neighbours)} for the nearest-neighbour fit (which reads "
            f"the {KNN_NEIGHBOURS} most similar Training rows).{brier_gloss} The gain is the "
            f"baseline's score less the better fit's, here {number_text(gain)}. To see what "
            f"gains chance alone can give, it was measured again on "
            f"{number_text(self.copies)} shuffles of the Training Target, from seed "
            f"{self.seed}. Of these, {number_text(self.at_least_as_good)} did at least as "
            f"well as the real rows ({p_value_text(self.p)}, which counts the real rows as "
            "one more shuffle).")
        threshold = number_text(shuffle_test.ALPHA, pastable=True)
        if self.refused:
            return (f"The search stopped for {self.target}. Two simple models did not show "
                    f"clear predictive evidence on these rows. {evidence} The search goes "
                    f"ahead only where p is at most {threshold}. The Target still gets its "
                    "plain fits and any model `suite.pin` names. This check can miss a weak "
                    "relation, one that neither model can use, or one that every Unit (such "
                    "as each customer) repeats, as where each is measured under the same "
                    "settings. To search anyway, set `rounds` to `off` in the "
                    "Run file's `suite`. That skips this check for every Target in the run.")
        return (f"The search goes ahead for {self.target}. At least one of two simple models "
                f"showed predictive evidence on these rows. {evidence} The search goes ahead "
                f"where p is at most {threshold}. About 1 Target in "
                f"{round(1 / shuffle_test.ALPHA)} with no relation to its Predictors also "
                "passes, by chance.")


def stopped_searches_text(artifacts: Sequence[ArtifactData]) -> str:
    """The decision and evidence of each gate among `artifacts` that stopped its Target's
    search, then where the check is explained, empty where none did."""
    gates = [TargetGate(**artifact.data) for artifact in artifacts
             if artifact.id.startswith(f"{TARGET_GATE}-")]
    stopped = [gate.sentences for gate in gates if gate.refused]
    if not stopped:
        return ""
    return " ".join([*stopped,
                     "The Statistics guide's Target gate entry explains this check."])


def target_gate_of(target: str, target_type: str, *, training_design: np.ndarray,
                   training_values: np.ndarray, validation_design: np.ndarray,
                   validation_values: np.ndarray, seed: int,
                   units: np.ndarray | None = None, unit: str = "") -> TargetGate:
    """The Target gate's result for `target`. `target_type` is "numeric" or "integer" for a
    Target of numbers, and "boolean", "categorical" or "ordinal" for one of classes.
    `training_design` and `validation_design` hold the Predictors as numbers, with no cell
    missing, on any scale and without an intercept column. `training_values` and
    `validation_values` hold the Target's numbers, or each row's class. The copies, which are
    shuffles of the Training Target, are drawn from `seed` and the Target's name, and move
    whole Units where `units` gives each Training row's. `unit` is what a number Target is
    measured in, for the sentences."""
    is_number = target_type in NUMBER_TYPES
    measure = NUMBER_MEASURE if is_number else "Brier score"
    unit = unit if is_number else ""
    why_not = _why_not(training_design, training_values, validation_design, units)
    if why_not:
        return TargetGate(target=target, measure=measure, copies=shuffle_test.DEFAULT_COPIES,
                          seed=seed, why_not=why_not, unit=unit)
    models = _models_of(training_design, validation_design)
    if is_number:
        training = np.asarray(training_values, dtype=float)
        truth = np.asarray(validation_values, dtype=float)
        baseline = float(np.median(np.abs(truth - np.median(training))))
        smallest_step = _SCORE_ROUNDING * float(np.ptp(training))

        def scores_of(copies: np.ndarray) -> np.ndarray:
            return _median_absolute_errors(models, copies, truth)
    else:
        classes, codes = np.unique(np.concatenate([training_values, validation_values]),
                                   return_inverse=True)
        training, truth = codes[:len(training_values)], codes[len(training_values):]
        shares = np.bincount(training, minlength=len(classes)) / len(training)
        # The Brier score of the same chances on every row: each row's own class misses by
        # 1 less its share, and every other class by its share.
        baseline = float(np.mean(1 - 2 * shares[truth]) + (shares ** 2).sum())
        smallest_step = _SCORE_ROUNDING

        def scores_of(copies: np.ndarray) -> np.ndarray:
            return _brier_scores(models, copies, truth, shares)

    def gains_of(copies: np.ndarray) -> np.ndarray:
        gains = baseline - _scores_in_blocks(scores_of, copies, len(truth)).min(axis=0)
        # Two orders can give one score by sums in another order. Rounded, they tie.
        return np.round(gains / smallest_step) * smallest_step

    linear, neighbours = scores_of(training[None])[:, 0]
    result = shuffle_test.run(gains_of, training, seed=seed, name=target, units=units)
    return TargetGate(
        target=target, measure=measure, copies=result.copies, seed=seed, baseline=baseline,
        linear=float(linear), neighbours=float(neighbours), p=result.p,
        at_least_as_good=result.at_least_as_good, unit=unit)


def _why_not(training_design: np.ndarray, training_values: np.ndarray,
             validation_design: np.ndarray, units: np.ndarray | None) -> str:
    """The sentence saying why the check can't run on these rows, empty where it can."""
    rows, columns = training_design.shape
    if columns == 0:
        return "There is no Predictor to read."
    if rows < KNN_NEIGHBOURS:
        return (f"The nearest-neighbour fit averages {KNN_NEIGHBOURS} Training rows, and there "
                f"are {number_text(rows)}.")
    if len(validation_design) == 0:
        return "There are no Validation rows to score on."
    if (training_values == training_values[0]).all():
        return "Every Training row has the same value, so a shuffle changes nothing."
    if units is not None and not shuffle_test.can_reach_alpha(units):
        return ("The check shuffles whole Units, and only Units with the same number of rows "
                "can be swapped. These Units allow fewer than "
                f"{round(1 / shuffle_test.ALPHA)} different shuffles, too few for p to reach "
                f"{number_text(shuffle_test.ALPHA, pastable=True)}.")
    return ""


@dataclass(frozen=True, kw_only=True)
class _Models:
    """The two models' fixed parts, which no shuffle changes. The linear fit's are the scaled
    Training design (`training`) and, for each Validation row, its `weights` on the design's
    products with a Target; the neighbour fit's is `nearest`, each Validation row's nearest
    Training rows."""

    training: np.ndarray
    weights: np.ndarray
    nearest: np.ndarray

    def linear(self, targets: np.ndarray, mean: float) -> np.ndarray:
        """The linear fit's Validation predictions, one row for each of `targets`, which are
        shuffles of one Target and so share its `mean`."""
        return mean + ((targets - mean) @ self.training) @ self.weights

    def neighbours(self, targets: np.ndarray) -> np.ndarray:
        """The neighbour fit's Validation predictions, one row for each of `targets`: a sum
        over one near row at a time, so no copy holds every near row's Target."""
        total = np.zeros((len(targets), len(self.nearest)))
        for near in self.nearest.T:
            total += targets[:, near]
        return total / self.nearest.shape[1]


def _models_of(training_design: np.ndarray, validation_design: np.ndarray) -> _Models:
    """The two models' fixed parts: one solve and one search for the nearest rows."""
    scaler = StandardScaler().fit(training_design)
    training = scaler.transform(training_design)
    validation = scaler.transform(validation_design)
    # Solved through the columns' products, which stay small as the rows grow. A repeated or
    # constant column adds a direction with no variance, which is left out.
    solved = scipy.linalg.pinvh(training.T @ training, rtol=_REPEATED_DIRECTION)
    with config_context(working_memory=KNN_WORKING_MEGABYTES):
        nearest = NearestNeighbors(n_neighbors=KNN_NEIGHBOURS).fit(training).kneighbors(
            validation, return_distance=False)
    return _Models(training=training, weights=solved @ validation.T, nearest=nearest)


def _scores_in_blocks(scores_of: Callable[[np.ndarray], np.ndarray], copies: np.ndarray,
                      validation_rows: int) -> np.ndarray:
    """`scores_of` every one of `copies`, as many at a time as `_BLOCK_BYTES` holds."""
    bytes_each = np.dtype(float).itemsize * max(copies.shape[1], validation_rows)
    per_block = max(1, _BLOCK_BYTES // bytes_each)
    return np.concatenate([scores_of(copies[first:first + per_block])
                           for first in range(0, len(copies), per_block)], axis=1)


def _median_absolute_errors(models: _Models, copies: np.ndarray, truth: np.ndarray
                            ) -> np.ndarray:
    """The linear fit's row and the neighbour fit's row of median absolute errors, one column
    for each of `copies`."""
    mean = float(copies[0].mean())
    return np.stack([np.median(np.abs(truth - predicted), axis=1)
                     for predicted in (models.linear(copies, mean), models.neighbours(copies))])


def _brier_scores(models: _Models, copies: np.ndarray, truth: np.ndarray, shares: np.ndarray
                  ) -> np.ndarray:
    """The linear fit's row and the neighbour fit's row of Brier scores, one column for each of
    `copies` (class codes), summed over the classes, whose Training `shares` are given."""
    scores = np.zeros((2, len(copies)))
    for code, share in enumerate(shares):
        is_class = (copies == code).astype(float)
        came = truth == code
        for model, chances in enumerate((models.linear(is_class, share).clip(0, 1),
                                         models.neighbours(is_class))):
            scores[model] += ((came - chances) ** 2).mean(axis=1)
    return scores
