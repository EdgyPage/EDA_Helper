"""Find and describe unusual rows on the Training part."""

from __future__ import annotations

import math
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from numbers import Integral

import numpy as np
import pandas as pd
from sklearn.covariance import MinCovDet
from sklearn.ensemble import IsolationForest

from .cache import stated_sample
from .records import Sample
from .refusals import refuse
from .segments import CONTRAST_COLUMNS, row_group_contrasts_of
from .suite_transforms import is_number_dtype, numbers_of

# The number of trees fitted by the isolation forest.
ISOLATION_TREES = 100
# The most Training rows sampled for each isolation tree.
ISOLATION_TREE_ROWS = 256
# The share of the most unusual Training rows flagged by default.
UNUSUAL_ROW_SHARE = 0.01
# The most Training rows used to fit the robust covariance.
ROBUST_COVARIANCE_ROWS = 200_000
# Scoring holds at most this many rows and this many bytes in the encoded matrix,
# except that even an exceptionally wide row is scored whole.
SCORE_CHUNK_ROWS = 4_096
SCORE_CHUNK_BYTES = 2**20
# Outside this numeric range, condition the sampled columns before computing a covariance.
COVARIANCE_SCALE_LIMIT = 2**20
COVARIANCE_MIN_SCALE = 2**-10


@dataclass(frozen=True, kw_only=True)
class UnusualRows:
    """`rows` gives zero-based positions in the input table, in table order.
    `description` compares those rows with the other scored Training rows.
    `fit_samples` counts and indexes only eligible Training rows, in their input
    order. One all-row forest sample applies to every tree. If no ranking is
    possible, `note` gives the reason and `scored_rows` is zero. `left_out_rows`
    counts Training rows with unusable values in at least one Predictor.
    `later_rows` gives the marks from applying the trained scorer to the
    `compared_rows` usable rows in the later parts."""

    rows: np.ndarray
    description: pd.DataFrame
    predictors: list[str]
    fit_samples: list[Sample]
    scored_rows: int
    left_out_rows: int
    note: str = ""
    later_rows: np.ndarray | None = None
    compared_rows: int = 0


def unusual_rows_of(table: pd.DataFrame, predictors: list[str], training: np.ndarray,
                    seed: int, *, method: str = "isolation_forest",
                    chunk_rows: int = SCORE_CHUNK_ROWS,
                    compare: np.ndarray | None = None) -> UnusualRows:
    """Flag the highest-scoring 1% of eligible Training rows, rounded up. Earlier table
    positions win ties. Pass a Boolean `training` mask with one value per table row.
    Only marked Training rows with usable values in every Predictor contribute to the
    fit, the Training cutoff and the description of unusual rows. Select `mahalanobis`
    to use number columns and a robust covariance. Supply categories as Clean dataset
    categories, with their saved level codes. `chunk_rows` sets an upper limit on
    rows scored together, reduced for wide data. A `compare` mask can apply the
    same trained scorer and cutoff to later rows. Later ties at the cutoff count
    when that score is higher than the lowest Training score."""
    if method not in ("isolation_forest", "mahalanobis"):
        refuse("Name isolation_forest or mahalanobis to find unusual rows.")
    if isinstance(chunk_rows, bool) or not isinstance(chunk_rows, Integral) or chunk_rows < 1:
        refuse("Choose a positive whole number of rows per scoring batch.")
    training, compare = _split_marks_of(len(table), training, compare)
    forest = method == "isolation_forest"
    columns = list(predictors)
    if not forest:
        columns = [name for name in predictors if is_number_dtype(table[name].dtype)]
    complete = _scoreable_rows(table, columns, training | compare, forest=forest)
    eligible = complete & training
    rows = np.flatnonzero(eligible)
    minimum = 2 if forest else len(columns) + 1
    left_out = int(training.sum()) - len(rows)
    if not columns or min(len(rows), ROBUST_COVARIANCE_ROWS) < minimum:
        note = _insufficiency_of(forest, columns)
        return _unranked(columns, [], left_out, note)
    values = _PredictorValues(table, columns, forest=forest)
    if forest:
        score, samples = _isolation_score_of(values, rows, seed)
    else:
        score, samples = _mahalanobis_score_of(values, rows, seed)
    if score is None:
        return _unranked(columns, samples, left_out,
                         "No ranking. The robust covariance could not separate the number "
                         "Predictors. Check for duplicate or constant number Predictors.")
    batch = values.scoring_rows(chunk_rows)
    scores = _chunk_scores_of(score, values, rows, batch)
    unusual, cutoff = _highest_scoring_rows(rows, scores)
    later = np.flatnonzero(complete & compare)
    compared = len(later)
    if len(later):
        scores_later = _chunk_scores_of(score, values, later, batch)
        flagged = scores_later > cutoff if cutoff == scores.min() else scores_later >= cutoff
        later = later[flagged]
    return UnusualRows(rows=unusual, description=row_group_contrasts_of(
        table, columns, unusual, eligible, strongest_first=True), predictors=columns,
        fit_samples=samples, scored_rows=len(rows), left_out_rows=left_out, later_rows=later,
        compared_rows=compared)


def _split_marks_of(rows: int, training: np.ndarray, compare: np.ndarray | None,
                    ) -> tuple[np.ndarray, np.ndarray]:
    """Read aligned, non-overlapping Boolean marks for Training and later rows."""
    training = np.asarray(training)
    if training.dtype != np.dtype(bool) or training.shape != (rows,):
        refuse("Give one Training mark (True or False) for each row.")
    if compare is None:
        return training, np.zeros_like(training)
    compare = np.asarray(compare)
    if (compare.dtype != np.dtype(bool) or compare.shape != training.shape
            or np.any(compare & training)):
        refuse("Mark later rows separately from Training rows, with one mark per row.")
    return training, compare


def _insufficiency_of(forest: bool, columns: list[str]) -> str:
    if not columns:
        return ("No ranking. Finding unusual rows needs a Predictor." if forest else
                "No ranking. Mahalanobis distance needs a number Predictor.")
    if forest:
        return "No ranking. Finding unusual rows needs at least two complete Training rows."
    return ("No ranking. The robust covariance needs more complete Training rows in its "
            "fit sample than number Predictors.")


def _unranked(columns: list[str], samples: list[Sample], left_out: int,
              note: str) -> UnusualRows:
    return UnusualRows(rows=np.empty(0, dtype=np.intp),
                       description=pd.DataFrame(columns=CONTRAST_COLUMNS),
                       predictors=columns, fit_samples=samples, scored_rows=0,
                       left_out_rows=left_out, note=note)


def _scoreable_rows(table: pd.DataFrame, columns: list[str], selected: np.ndarray,
                    *, forest: bool) -> np.ndarray:
    """Keep complete marked rows, with numeric values inside the scorer's range."""
    eligible = selected.copy()
    for name in columns:
        column = table[name]
        if is_number_dtype(column.dtype):
            values = numbers_of(column)
            if forest:
                limit = np.finfo(np.float32).max
                eligible &= values >= -limit
                eligible &= values <= limit
            else:
                eligible &= np.isfinite(values)
        elif isinstance(column.dtype, pd.CategoricalDtype) or pd.api.types.is_bool_dtype(
                column.dtype):
            eligible &= column.notna().to_numpy()
        else:
            refuse(f"{name} has type {column.dtype}. Give number or yes/no Predictors "
                   "and use pandas category dtype for other levels.")
    return eligible


class _PredictorValues:
    """Encode selected row positions, reusing the Clean dataset's saved category codes."""

    def __init__(self, table: pd.DataFrame, columns: list[str], *, forest: bool) -> None:
        self._columns = [table[name] for name in columns]
        self._dtype = np.dtype(np.float32 if forest else np.float64)

    def scoring_rows(self, requested: int) -> int:
        row_bytes = self._dtype.itemsize * len(self._columns)
        return min(requested, max(1, SCORE_CHUNK_BYTES // row_bytes))

    def at(self, rows: np.ndarray) -> np.ndarray:
        """The numeric matrix for one fit sample or scoring batch."""
        values = np.empty((len(rows), len(self._columns)), dtype=self._dtype)
        for index, column in enumerate(self._columns):
            values[:, index] = numbers_of(column.iloc[rows])
        return values


def _isolation_score_of(values: _PredictorValues, rows: np.ndarray,
                        seed: int) -> tuple[Callable[[np.ndarray], np.ndarray], list[Sample]]:
    if len(rows) <= ISOLATION_TREE_ROWS:
        sample = stated_sample(len(rows), ISOLATION_TREE_ROWS, seed)
        forest = _fit_isolation_forest(values.at(rows), ISOLATION_TREES, seed)
        return _isolation_scorer([forest]), [sample]
    trees = []
    samples = []
    for draw in range(ISOLATION_TREES):
        stream = np.random.SeedSequence([seed, draw])
        # Use two words for the row draw. sklearn's random_state takes one 32-bit word.
        first, second, tree = stream.generate_state(3)
        sample_seed = (int(first) << 32) | int(second)
        sample = stated_sample(len(rows), ISOLATION_TREE_ROWS, sample_seed)
        samples.append(sample)
        trees.append(_fit_isolation_forest(values.at(rows[sample.rows]), 1, int(tree)))
    return _isolation_scorer(trees), samples


def _fit_isolation_forest(values: np.ndarray, trees: int, seed: int) -> IsolationForest:
    return IsolationForest(n_estimators=trees, max_samples=len(values), random_state=seed
                           ).fit(values)


def _isolation_scorer(forests: list[IsolationForest]) -> Callable[[np.ndarray], np.ndarray]:
    """Score by the forest's mean adjusted path length, using the public sklearn score."""
    def score(chunk: np.ndarray) -> np.ndarray:
        if len(forests) == 1:
            return -forests[0].score_samples(chunk)
        # The positive score is 2 to the power of negative mean adjusted path length
        # divided by the same sample-size constant. Average in log space so each tree
        # adds its path length, then take the power once for the whole forest.
        log_scores = np.zeros(len(chunk))
        for forest in forests:
            log_scores += np.log2(-forest.score_samples(chunk))
        return np.exp2(log_scores / len(forests))
    return score


def _mahalanobis_score_of(values: _PredictorValues, rows: np.ndarray,
                         seed: int
                         ) -> tuple[Callable[[np.ndarray], np.ndarray] | None, list[Sample]]:
    sample = stated_sample(len(rows), ROBUST_COVARIANCE_ROWS, seed)
    sampled = values.at(rows[sample.rows])
    scaling = _covariance_scaling(sampled)
    if scaling is not None and not np.all(scaling[1] > 0):
        return None, [sample]

    def scale_values(chunk: np.ndarray) -> None:
        if scaling is not None:
            center, scale = scaling
            chunk -= center
            chunk /= scale

    try:
        scale_values(sampled)
        with warnings.catch_warnings():
            warnings.filterwarnings("error", "The covariance matrix associated to your "
                                    "dataset is not full rank", category=UserWarning)
            model = MinCovDet(random_state=seed).fit(sampled)
        if np.linalg.matrix_rank(model.covariance_) != sampled.shape[1]:
            return None, [sample]
    except (ValueError, np.linalg.LinAlgError, UserWarning):
        return None, [sample]

    def score(chunk: np.ndarray) -> np.ndarray:
        scale_values(chunk)
        return model.mahalanobis(chunk)

    return score, [sample]


def _covariance_scaling(sampled: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
    """Fit a fixed centering and scale from the sample when the number ranges need it."""
    lower = sampled.min(axis=0)
    upper = sampled.max(axis=0)
    center = lower / 2 + upper / 2
    scale = np.maximum(upper - center, center - lower)
    scale[upper == lower] = 0
    limit = COVARIANCE_SCALE_LIMIT
    largest_value = max(float(abs(lower).max()), float(abs(upper).max()))
    if largest_value <= limit and scale.min() >= max(COVARIANCE_MIN_SCALE, scale.max() / limit):
        return None
    return center, scale


def _chunk_scores_of(score: Callable[[np.ndarray], np.ndarray], values: _PredictorValues,
                     rows: np.ndarray,
                     chunk_rows: int) -> np.ndarray:
    scores = np.empty(len(rows))
    for start in range(0, len(rows), chunk_rows):
        stop = start + chunk_rows
        scores[start:stop] = score(values.at(rows[start:stop]))
    return scores


def _highest_scoring_rows(rows: np.ndarray, scores: np.ndarray) -> tuple[np.ndarray, float]:
    """Take the top share in linear work, breaking ties by original row position."""
    count = math.ceil(len(rows) * UNUSUAL_ROW_SHARE)
    boundary = len(rows) - count
    cutoff = np.partition(scores, boundary)[boundary]
    higher = scores > cutoff
    remaining = count - int(higher.sum())
    tied = np.flatnonzero(scores == cutoff)[:remaining]
    higher[tied] = True
    return rows[higher], float(cutoff)
