"""Fit Training-only variants and assess their calibration on real Validation rows."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd
from scipy import sparse, special
from sklearn import config_context
from sklearn.model_selection import GroupKFold
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import OneHotEncoder

from .cache import stated_sample
from .intervals import unit_codes_of, unit_resampled_intervals_of
from .refusals import refuse
from .streamed_fits import SAMPLE_ROWS
from .suite_models import calibration_curve_of


# A smallest class under this share counts as rare.
RARE_CLASS_SHARE = 0.20
# The class balance methods that add rows to the Training rows.
OVERSAMPLING = ("random_oversampling", "smote", "smote_nc")
_SMOTE_MODELS = ("shallow_tree", "naive_bayes", "knn", "linear_svm")
_WORKING_BYTES = 16 * 1024 * 1024


@dataclass(frozen=True, kw_only=True)
class TrainingSelection:
    """Training positions kept for fitting, and real Training positions omitted by request."""

    positions: np.ndarray
    omissions: dict[str, np.ndarray]


@dataclass(frozen=True, kw_only=True)
class Oversampling:
    """The target row count for an enlarged class divided by the largest class's row count.

    For SMOTE, also supply the neighbour count and, for SMOTE-NC, the category vote tie rule.
    """

    ratio: float
    neighbours: int | None = None
    category_ties: Literal["lowest", "random"] | None = None


@dataclass(frozen=True, kw_only=True)
class PriorShift:
    """Chance correction using class shares before and after adding class weights."""

    classes: np.ndarray
    log_ratio: np.ndarray

    def predict(self, chance: np.ndarray) -> np.ndarray:
        """Apply the prior shift to yes chances or columns in class order."""
        if chance.ndim == 1:
            return special.expit(special.logit(chance) + self.log_ratio[1] - self.log_ratio[0])
        # Scaling all the multipliers by the same factor cancels in normalization.
        corrected = chance * np.exp(self.log_ratio - self.log_ratio.max())
        return corrected / corrected.sum(axis=1, keepdims=True)


@dataclass(frozen=True, kw_only=True)
class TrainingFit:
    """Rows and weights for one fit, with each added row marked for exclusion from every n."""

    predictors: np.ndarray
    target: np.ndarray
    weights: np.ndarray | None
    real_positions: np.ndarray
    synthetic: np.ndarray
    repair: PriorShift | None = None
    warning: str = ""

    @property
    def real_count(self) -> int:
        """How many real Training rows this fit uses."""
        return len(self.real_positions)


@dataclass(frozen=True, kw_only=True)
class SigmoidRepair:
    """A sigmoid fit to real Training scores, with a warning when the repair is skipped.

    The row count is the number of real Training rows submitted to the sigmoid fit,
    or zero if the fold fits did not reach that step.
    """

    classes: np.ndarray
    row_count: int
    intercept: np.ndarray | None = None
    slope: np.ndarray | None = None
    warning: str = ""

    def predict(self, chance: np.ndarray) -> np.ndarray:
        """Apply the fitted Training sigmoid, or return the original chances if skipped."""
        if self.intercept is None or self.slope is None:
            return chance
        corrected = special.expit(self.intercept + self.slope * _log_odds_of(chance))
        if corrected.ndim == 1 or corrected.shape[1] == 1:
            return corrected
        return corrected / corrected.sum(axis=1, keepdims=True)


@dataclass(frozen=True, kw_only=True)
class ValidationCalibration:
    """Both curves, a count of their real Validation rows, and the check of repaired chances."""

    before: pd.DataFrame
    after: pd.DataFrame
    row_count: int
    intercept: float
    slope: float
    intercept_interval: tuple[float, float]
    slope_interval: tuple[float, float]
    passed: bool
    warning: str


def class_balance_choices(target: np.ndarray, target_type: str, model: str, *,
                          added: Sequence[str] = (),
                          affordable: Sequence[str] = ()) -> list[str]:
    """Class balance variants eligible for this Training Target and model."""
    choices = ["none"]
    if target_type not in ("boolean", "categorical"):
        return choices
    _, counts = np.unique(target, return_counts=True)
    if len(counts) < 2:
        return choices
    rare = counts < RARE_CLASS_SHARE * len(target)
    rare_rows = int(counts[rare].sum())
    if rare_rows:
        choices.append("balanced")
    if len(target) > SAMPLE_ROWS and 0 < rare_rows <= SAMPLE_ROWS - (~rare).sum():
        choices.append("rare_class_sample")
    for method in OVERSAMPLING:
        named_random = method == "random_oversampling" and method in added
        weak_candidate = model in _SMOTE_MODELS and (method in added or method in affordable)
        if named_random or weak_candidate:
            choices.append(method)
    return choices


def training_selection_of(training: np.ndarray, *, added: Sequence[str] = (),
                          unusual: np.ndarray | None = None,
                          years: np.ndarray | None = None) -> TrainingSelection:
    """Apply named omissions to Training only, counting a row under each reason that fits."""
    keep = np.ones(len(training), dtype=bool)
    omissions = {}
    for request in dict.fromkeys(added):
        if request == "without_unusual_rows" and unusual is not None:
            omit = unusual[training]
        elif request.startswith("without_years:") and years is not None:
            named_years = request.removeprefix("without_years:").split(",")
            named_year_numbers = [int(year) for year in named_years]
            omit = np.isin(years[training], named_year_numbers)
        else:
            continue
        omissions[request] = training[omit]
        keep &= ~omit
    return TrainingSelection(positions=training[keep], omissions=omissions)


def training_fit_of(predictors: np.ndarray, target: np.ndarray, *, seed: int,
                    method: str = "none", categorical: Sequence[int] = (),
                    fit_weights: str | None = None,
                    stratum_weights: np.ndarray | None = None,
                    oversampling: Oversampling | None = None,
                    working_bytes: int = _WORKING_BYTES) -> TrainingFit:
    """Prepare one Training fit. Position numbers refer to the supplied real Training rows.

    With a warning, the fit is skipped and contains no fitting rows. The caller applies a
    balanced fit's prior shift or uses Training folds to learn a repair for a resampled fit.
    """
    weights = _stratum_fit_weights_of(fit_weights, stratum_weights, len(target))
    if method == "none":
        return _real_fit_of(predictors, target, weights)
    if method == "rare_class_sample":
        return _rare_class_fit_of(predictors, target, weights, seed)
    classes, codes, counts = np.unique(target, return_inverse=True, return_counts=True)
    if len(classes) < 2:
        warning = "Class balance needs at least two Training classes."
        return _skipped_fit(predictors, target, warning)
    if method == "balanced":
        return _balanced_fit_of(predictors, target, weights, classes, codes, counts)
    if method in OVERSAMPLING:
        return _oversampled_fit_of(
            predictors, target, weights, classes, codes, counts, method, categorical,
            oversampling, np.random.default_rng(seed), working_bytes,
        )
    refuse(f"Unknown class balance method: {method}")


def _stratum_fit_weights_of(fit_weights: str | None, stratum_weights: np.ndarray | None,
                            row_count: int) -> np.ndarray | None:
    if fit_weights is None:
        return None
    if fit_weights != "stratum":
        refuse(f"Unknown Training fit weights: {fit_weights}")
    if stratum_weights is None or stratum_weights.shape != (row_count,):
        refuse("Stratum weighting needs one weight per Training row.")
    if not np.isfinite(stratum_weights).all() or np.any(stratum_weights <= 0):
        refuse("The stratum weight of each Training row must be positive and finite.")
    return stratum_weights


def _real_fit_of(predictors: np.ndarray, target: np.ndarray, weights: np.ndarray | None,
                 positions: np.ndarray | None = None,
                 repair: PriorShift | None = None) -> TrainingFit:
    if positions is None:
        positions = np.arange(len(target))
    return TrainingFit(predictors=predictors, target=target, weights=weights,
                       real_positions=positions, synthetic=np.zeros(len(target), dtype=bool),
                       repair=repair)


def _skipped_fit(predictors: np.ndarray, target: np.ndarray, warning: str) -> TrainingFit:
    return TrainingFit(predictors=predictors[:0], target=target[:0], weights=None,
                       real_positions=np.empty(0, dtype=int), synthetic=np.empty(0, dtype=bool),
                       warning=warning)


def _balanced_fit_of(predictors: np.ndarray, target: np.ndarray, weights: np.ndarray | None,
                     classes: np.ndarray, codes: np.ndarray, counts: np.ndarray) -> TrainingFit:
    masses = counts if weights is None else np.bincount(codes, weights=weights)
    prior = masses / masses.sum()
    class_weights = masses.sum() / (len(masses) * masses)
    balanced = class_weights[codes]
    if weights is not None:
        balanced *= weights
    repair = PriorShift(classes=classes, log_ratio=np.log(prior * len(prior)))
    return _real_fit_of(predictors, target, balanced, repair=repair)


def _rare_class_fit_of(
    predictors: np.ndarray, target: np.ndarray, weights: np.ndarray | None, seed: int,
    *, rows: np.ndarray | None = None, cap: int | None = None,
) -> TrainingFit:
    if cap is None:
        cap = SAMPLE_ROWS
    if len(target) <= cap:
        if rows is not None:
            predictors = predictors[rows]
        return _real_fit_of(predictors, target, weights)
    positions, sampled_weights, warning = _rare_class_rows_of(target, cap, seed)
    if warning:
        return _skipped_fit(predictors, target, warning)
    if weights is not None:
        sampled_weights *= weights[positions]
    predictor_rows = positions if rows is None else rows[positions]
    return _real_fit_of(
        predictors[predictor_rows], target[positions], sampled_weights, positions,
    )


def _rare_class_rows_of(target: np.ndarray, cap: int,
                        seed: int) -> tuple[np.ndarray, np.ndarray, str]:
    # Hash the class labels without sorting a row-length copy and permutation.
    codes, _ = pd.factorize(target, use_na_sentinel=False, size_hint=2)
    counts = np.bincount(codes)
    rare = counts < RARE_CLASS_SHARE * len(target)
    other_classes = np.flatnonzero(~rare)
    rare_positions = np.flatnonzero(rare[codes])
    other_places = cap - len(rare_positions)
    if not len(rare_positions) or not len(other_classes) or other_places < len(other_classes):
        warning = "The capped Training sample needs room for every rare row and every class."
        return np.empty(0, dtype=int), np.empty(0), warning
    # Reserve one row per class, then allocate the remaining places by class size.
    available = np.cumsum(counts[other_classes] - 1)
    boundaries = available * (other_places - len(other_classes)) // available[-1]
    places = 1 + np.diff(boundaries, prepend=0)
    groups = [rare_positions]
    class_weights = np.ones(len(counts))
    for code, size in zip(other_classes, places, strict=True):
        candidates = np.flatnonzero(codes == code)
        sample = stated_sample(len(candidates), size, seed + int(code))
        groups.append(candidates[sample.rows])
        class_weights[code] = len(candidates) / size
    positions = np.sort(np.concatenate(groups))
    return positions, class_weights[codes[positions]], ""


def balanced_row_count_of(target_codes: np.ndarray, method: str) -> int:
    """How many rows a fit on the Training rows with `target_codes` reads after the search's
    class balance `method`. Oversampling brings each present class up to the largest
    (ratio 1), counted here without making the added Predictor values. Any other method
    adds none."""
    if method not in OVERSAMPLING:
        return len(target_codes)
    counts = np.bincount(target_codes.astype(int, copy=False))
    counts = counts[counts > 0]
    return len(target_codes) + int(_extra_by_class(counts, 1.0).sum())


def _extra_by_class(counts: np.ndarray, ratio: float) -> np.ndarray:
    """How many rows each class needs to reach `ratio` times the largest class."""
    return np.maximum(np.ceil(counts.max() * ratio).astype(int) - counts, 0)


def _oversampled_fit_of(
    predictors: np.ndarray, target: np.ndarray, weights: np.ndarray | None,
    classes: np.ndarray, codes: np.ndarray, counts: np.ndarray, method: str,
    categorical: Sequence[int], policy: Oversampling | None, rng: np.random.Generator,
    working_bytes: int,
) -> TrainingFit:
    if policy is None or not 0 < policy.ratio <= 1:
        warning = ("Oversampling needs a ratio above zero and at most one. Divide the target "
                   "size for an enlarged class by the largest class's row count.")
        return _skipped_fit(predictors, target, warning)
    extra_by_class = _extra_by_class(counts, policy.ratio)
    if not extra_by_class.any():
        return _real_fit_of(predictors, target, weights)
    if method == "random_oversampling":
        return _increased_fit_of(predictors, target, weights, classes, codes, extra_by_class,
                                 (), None, policy, rng, working_bytes)
    warning = _smote_warning_of(
        method, len(categorical), predictors.shape[1], counts[extra_by_class > 0], policy,
    )
    if warning:
        return _skipped_fit(predictors, target, warning)
    return _increased_fit_of(predictors, target, weights, classes, codes, extra_by_class,
                             categorical, policy.neighbours, policy, rng, working_bytes)


def _smote_warning_of(method: str, categories: int, columns: int,
                      minority_counts: np.ndarray, policy: Oversampling) -> str:
    if policy.neighbours is None or policy.neighbours < 1:
        return "SMOTE needs a positive neighbour count."
    if np.any(minority_counts <= policy.neighbours):
        return "A Training class has too few rows for the requested SMOTE neighbours."
    if method == "smote" and categories:
        return "SMOTE needs numeric Predictors. Use SMOTE-NC with mixed Predictors."
    if method == "smote_nc":
        if categories in (0, columns):
            return "SMOTE-NC needs both numeric and categorical Predictors."
        if policy.category_ties not in ("lowest", "random"):
            return "SMOTE-NC needs a tie rule for category votes."
    return ""


def _increased_fit_of(
    predictors: np.ndarray, target: np.ndarray, weights: np.ndarray | None,
    classes: np.ndarray, codes: np.ndarray, extra_by_class: np.ndarray,
    categorical: Sequence[int], neighbours: int | None, policy: Oversampling,
    rng: np.random.Generator, working_bytes: int,
) -> TrainingFit:
    real_rows = len(target)
    fit_rows = real_rows + int(extra_by_class.sum())
    dtype = predictors.dtype if neighbours is None else np.result_type(predictors, float)
    fit_predictors = np.empty((fit_rows, predictors.shape[1]), dtype=dtype)
    fit_target = np.empty(fit_rows, dtype=target.dtype)
    fit_weights = None
    if weights is not None:
        fit_weights = np.empty(fit_rows, dtype=float)
        fit_weights[:real_rows] = weights
    fit_predictors[:real_rows] = predictors
    fit_target[:real_rows] = target
    numeric = np.setdiff1d(np.arange(predictors.shape[1]), categorical)
    spread = None
    if neighbours is not None:
        spread = np.array([np.std(predictors[:, column], dtype=float) for column in numeric])
        spread[spread == 0] = 1
    first = real_rows
    for code in np.flatnonzero(extra_by_class):
        source = np.flatnonzero(codes == code)
        extra = extra_by_class[code]
        additional = slice(first, first + extra)
        fit_target[additional] = classes[code]
        inserted_weights = None if fit_weights is None else fit_weights[additional]
        inserted = fit_predictors[additional]
        base = rng.integers(len(source), size=extra)
        if spread is None or neighbours is None:
            _copy_sampled_rows(inserted, inserted_weights, predictors, weights,
                               source[base], working_bytes)
        else:
            minority = predictors[source]
            minority_weights = None if weights is None else weights[source]
            _write_smote_rows(inserted, inserted_weights, minority, minority_weights, base,
                              numeric, categorical, spread, neighbours, policy, rng,
                              working_bytes)
        first += extra
    synthetic = np.arange(fit_rows) >= real_rows
    return TrainingFit(predictors=fit_predictors, target=fit_target, weights=fit_weights,
                       real_positions=np.arange(real_rows), synthetic=synthetic)


def _copy_sampled_rows(
    inserted: np.ndarray, inserted_weights: np.ndarray | None, predictors: np.ndarray,
    weights: np.ndarray | None, source: np.ndarray, working_bytes: int,
) -> None:
    batch_rows = _batch_rows_of(working_bytes, predictors.shape[1] * predictors.itemsize + 8)
    for start in range(0, len(source), batch_rows):
        rows = slice(start, start + batch_rows)
        inserted[rows] = predictors[source[rows]]
        if inserted_weights is not None:
            inserted_weights[rows] = weights[source[rows]]


def _neighbour_design_of(
    minority: np.ndarray, numeric: np.ndarray, categorical: Sequence[int], spread: np.ndarray,
) -> np.ndarray | sparse.csr_matrix:
    scaled = np.empty((len(minority), len(numeric)))
    for index, column in enumerate(numeric):
        scaled[:, index] = minority[:, column] / spread[index]
    design = scaled
    if len(categorical):
        encoded = OneHotEncoder().fit_transform(minority[:, categorical])
        mismatch = np.median([np.std(scaled[:, index]) for index in range(len(numeric))])
        design = sparse.hstack((scaled, encoded * (mismatch / np.sqrt(2))), format="csr")
    return design


def _neighbour_batches(
    design: np.ndarray | sparse.csr_matrix, bases: np.ndarray, neighbours: int,
    row_bytes: int, working_bytes: int,
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    # The brute-force query can form distances, reduction indices, and a query design.
    # The same bound also covers the category vote arrays used on each result batch.
    bytes_per_query = row_bytes + 24 * design.shape[0] + 64 * (neighbours + 1)
    batch_rows = _batch_rows_of(working_bytes, bytes_per_query)
    with config_context(working_memory=64, enable_cython_pairwise_dist=False):
        metric = "euclidean" if sparse.issparse(design) else "sqeuclidean"
        search = NearestNeighbors(
            n_neighbors=neighbours + 1, algorithm="brute", metric=metric,
        ).fit(design)
        for start in range(0, len(bases), batch_rows):
            rows = bases[start:start + batch_rows]
            closest = search.kneighbors(design[rows], return_distance=False)
            keep = closest != rows[:, None]
            # With duplicate designs a query's own row may be absent from a tied set.
            keep[keep.all(axis=1), 0] = False
            yield rows, closest[keep].reshape(len(rows), neighbours)


def _write_smote_rows(
    inserted: np.ndarray, inserted_weights: np.ndarray | None,
    minority: np.ndarray, minority_weights: np.ndarray | None, base: np.ndarray,
    numeric: np.ndarray, categorical: Sequence[int], spread: np.ndarray, neighbours: int,
    policy: Oversampling, rng: np.random.Generator, working_bytes: int,
) -> None:
    design = _neighbour_design_of(minority, numeric, categorical, spread)
    partner_number = rng.integers(neighbours, size=len(base))
    blend = rng.random(len(base))
    # Independent streams per category keep tied votes stable across query batch sizes.
    vote_seeds = rng.integers(2**63 - 1, size=len(categorical))
    vote_rngs = [np.random.default_rng(seed) for seed in vote_seeds]
    order = np.argsort(base, kind="stable")
    counts = np.bincount(base, minlength=len(minority))
    bases = np.flatnonzero(counts)
    ends = np.cumsum(counts[bases])
    batch_rows = _batch_rows_of(working_bytes, 32 * minority.shape[1] + 64)
    for query, nearby in _neighbour_batches(design, bases, neighbours,
                                            16 * minority.shape[1], working_bytes):
        first, last = np.searchsorted(bases, [query[0], query[-1]])
        first_output = ends[first - 1] if first else 0
        stop = ends[last]
        votes = [
            _category_vote_of(minority[nearby, column], policy.category_ties, vote_rng)
            for column, vote_rng in zip(categorical, vote_rngs, strict=True)
        ]
        for start in range(first_output, stop, batch_rows):
            destinations = order[start:min(start + batch_rows, stop)]
            source = base[destinations]
            fraction = blend[destinations]
            query_rows = np.searchsorted(query, source)
            partner = nearby[query_rows, partner_number[destinations]]
            originals = minority[source].astype(float, copy=False)
            fitted = originals + fraction[:, None] * (minority[partner] - originals)
            for column, voted in zip(categorical, votes, strict=True):
                fitted[:, column] = voted[query_rows]
            inserted[destinations] = fitted
            if inserted_weights is not None:
                source_weights = minority_weights[source]
                inserted_weights[destinations] = source_weights + fraction * (
                    minority_weights[partner] - source_weights
                )


def _category_vote_of(votes: np.ndarray, ties: str | None,
                      rng: np.random.Generator) -> np.ndarray:
    sorted_votes = np.sort(votes, axis=1)
    column = np.arange(sorted_votes.shape[1])
    changes = sorted_votes[:, 1:] != sorted_votes[:, :-1]
    starts = np.pad(changes, ((0, 0), (1, 0)), constant_values=True)
    ends = np.pad(changes, ((0, 0), (0, 1)), constant_values=True)
    last_column = sorted_votes.shape[1] - 1
    group_ends = np.minimum.accumulate(np.where(ends, column, last_column)[:, ::-1], axis=1)
    sizes = np.where(starts, group_ends[:, ::-1] - column + 1, 0)
    if ties == "random":
        modes = sizes == sizes.max(axis=1, keepdims=True)
        preferred = np.where(modes, rng.random(sizes.shape), -1)
        choice = preferred.argmax(axis=1)
    else:
        choice = sizes.argmax(axis=1)
    return sorted_votes[np.arange(len(votes)), choice]


def out_of_fold_repair_of(
    predictors: np.ndarray, target: np.ndarray, units: np.ndarray,
    fit_model: Callable[[TrainingFit], Callable[[np.ndarray], np.ndarray]], *, method: str,
    seed: int, folds: int, categorical: Sequence[int] = (),
    fit_weights: str | None = None, stratum_weights: np.ndarray | None = None,
    oversampling: Oversampling | None = None,
    rare_fold_cap: Literal["absolute", "proportional"] = "proportional",
    working_bytes: int = _WORKING_BYTES,
) -> SigmoidRepair:
    """Learn a sigmoid from real Training rows scored after keeping their whole Unit out.

    Fit the supplied rows once per fold and return a callback that scores real holdout
    Predictor batches. Keep generated rows out of any holdout the model sets aside.
    Return a yes chance per row or one chance column per class in sorted class order.
    By default, divide the rare-class sample cap by the number of real Training rows.
    Multiply that fraction by the number of fitting rows in each fold and round down.
    An absolute cap applies the full cap to each fold.
    Skip the repair with a warning if a fold cannot keep every rare row and every class.
    """
    if method not in (*OVERSAMPLING, "rare_class_sample"):
        refuse("Fit a Training sigmoid only for a resampling method.")
    classes, codes = np.unique(target, return_inverse=True)
    groups = unit_codes_of(units)
    if len(classes) < 2 or folds < 2 or len(np.unique(groups)) < folds:
        warning = ("A Training sigmoid needs at least two classes, at least two folds, "
                   "and at least one Unit per fold.")
        return SigmoidRepair(classes=classes, row_count=0, warning=warning)
    weights = _stratum_fit_weights_of(fit_weights, stratum_weights, len(target))
    batch_rows = _batch_rows_of(
        working_bytes, predictors.shape[1] * predictors.itemsize + len(classes) * 8,
    )
    fold_chances = None
    for fold_number, (training, held_out) in enumerate(
        GroupKFold(n_splits=folds).split(target, groups=groups)
    ):
        if len(np.unique(codes[training])) < len(classes):
            warning = "The sigmoid was skipped because a fold's fitting rows lack a class."
            return SigmoidRepair(classes=classes, row_count=0, warning=warning)
        training_weights = None if weights is None else weights[training]
        fold_target = target[training]
        fold_seed = seed + fold_number
        if method == "rare_class_sample":
            cap = SAMPLE_ROWS
            if rare_fold_cap == "proportional":
                cap = SAMPLE_ROWS * len(training) // len(target)
            fit = _rare_class_fit_of(
                predictors, fold_target, training_weights, fold_seed, rows=training, cap=cap,
            )
        else:
            fit = training_fit_of(
                predictors[training], fold_target, method=method, categorical=categorical,
                fit_weights=fit_weights, stratum_weights=training_weights,
                oversampling=oversampling, seed=fold_seed, working_bytes=working_bytes,
            )
        if fit.warning:
            warning = f"The sigmoid was skipped for a Training fold. {fit.warning}"
            return SigmoidRepair(classes=classes, row_count=0, warning=warning)
        predict = fit_model(fit)
        del fit
        for start in range(0, len(held_out), batch_rows):
            rows = held_out[start:start + batch_rows]
            fold_chances = _store_chances(
                predict(predictors[rows]), rows, fold_chances, len(target), len(classes),
            )
        del predict
    return _sigmoid_repair_of(classes, codes, fold_chances, weights)


def _batch_rows_of(working_bytes: int, bytes_per_row: int) -> int:
    return max(1, working_bytes // max(1, bytes_per_row))


def _store_chances(
    chance: np.ndarray, rows: np.ndarray, fold_chances: np.ndarray | None,
    row_count: int, class_count: int,
) -> np.ndarray:
    chance = np.asarray(chance)
    if chance.shape != (len(rows), class_count) and not (
        class_count == 2 and chance.shape == (len(rows),)
    ):
        refuse("Each Training holdout needs one chance per row and class.")
    if fold_chances is None:
        fold_chances = np.empty((row_count, *chance.shape[1:]))
    if chance.ndim != fold_chances.ndim:
        refuse("Training holdout batches must report chances in the same shape.")
    fold_chances[rows] = chance
    return fold_chances


def _log_odds_of(chance: np.ndarray) -> np.ndarray:
    epsilon = np.finfo(float).eps
    return special.logit(np.clip(chance, epsilon, 1 - epsilon))


def _sigmoid_repair_of(classes: np.ndarray, codes: np.ndarray, chances: np.ndarray,
                       weights: np.ndarray | None) -> SigmoidRepair:
    if not _valid_chances(chances):
        warning = "The sigmoid needs held-out Training chances between zero and one."
        return SigmoidRepair(classes=classes, row_count=len(codes), warning=warning)
    row_weights = np.ones((1, len(codes))) if weights is None else weights[None, :]
    class_codes = [1] if chances.ndim == 1 else range(len(classes))
    logits = _log_odds_of(chances)
    coefficients = []
    for code in class_codes:
        score = logits if logits.ndim == 1 else logits[:, code]
        fit = _calibration_coefficients_of(codes == code, score, row_weights)
        coefficients.append([fit["intercept"][0], fit["slope"][0]])
    intercept, slope = np.asarray(coefficients).T
    if not np.isfinite(intercept).all() or not np.isfinite(slope).all():
        warning = "The held-out Training scores could not support a sigmoid for every class."
        return SigmoidRepair(classes=classes, row_count=len(codes), warning=warning)
    return SigmoidRepair(
        classes=classes, row_count=len(codes), intercept=intercept, slope=slope,
    )


def _valid_chances(chances: np.ndarray) -> bool:
    return bool(np.isfinite(chances).all() and np.all((chances >= 0) & (chances <= 1)))


def validation_calibration_of(
    actual: np.ndarray, before: np.ndarray, after: np.ndarray, units: np.ndarray, *,
    seed: int, level: float, weights: np.ndarray | None = None,
) -> ValidationCalibration:
    """Return real Validation evidence for yes versus no or one class versus the rest.

    The intervals assess the repaired chances using whole Units. A pass needs the
    intercept interval to include 0 (zero offset) and the slope interval to include
    1 (unchanged spread) on the log-odds scale. Both curves are returned with any warning.
    """
    if not _valid_chances(before) or not _valid_chances(after):
        refuse("Validation chances must be numbers between zero and one.")
    if not np.isin(actual, [0, 1]).all():
        refuse("Validation calibration needs a yes/no outcome for the class checked.")
    before_curve = calibration_curve_of(actual, before, weights)
    after_curve = calibration_curve_of(actual, after, weights)
    positive = actual.astype(bool)
    score = _log_odds_of(after)
    unit_codes = unit_codes_of(units)
    point_weights = np.ones((1, len(actual))) if weights is None else weights[None, :]
    point = _calibration_coefficients_of(positive, score, point_weights)
    intercept, slope = float(point["intercept"][0]), float(point["slope"][0])
    unavailable = (float("nan"), float("nan"))
    too_few_units = len(np.unique(unit_codes)) < 2
    if too_few_units or not np.isfinite([intercept, slope]).all():
        warning = ("Calibration intervals need at least two Validation Units."
                   if too_few_units else
                   "The calibration intercept and slope could not be estimated on Validation.")
        return ValidationCalibration(
            before=before_curve, after=after_curve, row_count=len(actual),
            intercept=intercept, slope=slope, intercept_interval=unavailable,
            slope_interval=unavailable, passed=False, warning=warning,
        )

    def statistics(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        row_weights = unit_counts[:, unit_codes].astype(float)
        if weights is not None:
            row_weights *= weights
        return _calibration_coefficients_of(positive, score, row_weights)

    intervals = unit_resampled_intervals_of(statistics, units, seed, level)
    intercept_interval = intervals["intercept"]
    slope_interval = intervals["slope"]
    passed = (intercept_interval[0] <= 0 <= intercept_interval[1]
              and slope_interval[0] <= 1 <= slope_interval[1])
    warning = ""
    if not np.isfinite([*intercept_interval, *slope_interval]).all():
        warning = "A Validation Unit resample could not estimate the calibration parameters."
    elif not passed:
        warning = "The Validation intervals miss the calibration intercept of 0 or slope of 1."
    return ValidationCalibration(
        before=before_curve, after=after_curve, row_count=len(actual), intercept=intercept,
        slope=slope, intercept_interval=intercept_interval, slope_interval=slope_interval,
        passed=passed, warning=warning,
    )


def _calibration_coefficients_of(positive: np.ndarray, score: np.ndarray,
                                 weights: np.ndarray) -> dict[str, np.ndarray]:
    """Fit one intercept and slope per weight vector using logistic regression."""
    intercept = np.full(len(weights), np.nan)
    slope = np.full(len(weights), np.nan)
    if not len(score) or np.ptp(score) == 0:
        return {"intercept": intercept, "slope": slope}
    has_weight = weights > 0
    scores = np.broadcast_to(score, weights.shape)
    lows = [np.min(scores, where=has_weight & rows, axis=1, initial=np.inf)
            for rows in (positive, ~positive)]
    highs = [np.max(scores, where=has_weight & rows, axis=1, initial=-np.inf)
             for rows in (positive, ~positive)]
    # With one or both classes missing, or separated by a threshold, no finite fit exists.
    overlap = (lows[0] < highs[1]) & (lows[1] < highs[0])
    if overlap.any():
        centre, spread = score.mean(), score.std()
        scaled = (score - centre) / spread
        rows = weights if overlap.all() else weights[overlap]
        fitted_intercept, fitted_slope = _logistic_solution_of(positive, scaled, rows)
        slope[overlap] = fitted_slope / spread
        intercept[overlap] = fitted_intercept - slope[overlap] * centre
    return {"intercept": intercept, "slope": slope}


def _logistic_solution_of(positive: np.ndarray, score: np.ndarray,
                          weights: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Newton updates of the two-coefficient log likelihood in each resample."""
    score_squared = score ** 2
    intercept = np.zeros(len(weights))
    slope = np.zeros(len(weights))
    converged = np.zeros(len(weights), dtype=bool)
    for _ in range(60):
        chance = special.expit(intercept[:, None] + slope[:, None] * score)
        residual = weights * (positive - chance)
        information = weights * chance * (1 - chance)
        count = information.sum(axis=1)
        cross = np.einsum("ij,j->i", information, score)
        spread = np.einsum("ij,j->i", information, score_squared)
        determinant = count * spread - cross ** 2
        step_allowed = (determinant > 0) & ~converged
        gap = residual.sum(axis=1)
        trend = np.einsum("ij,j->i", residual, score)
        step_intercept = np.divide(
            spread * gap - cross * trend, determinant,
            out=np.zeros_like(gap), where=step_allowed,
        )
        step_slope = np.divide(
            count * trend - cross * gap, determinant,
            out=np.zeros_like(gap), where=step_allowed,
        )
        intercept += step_intercept
        slope += step_slope
        step_size = np.maximum(np.abs(step_intercept), np.abs(step_slope))
        converged |= step_allowed & (step_size < 1e-8)
        if converged.all():
            break
    return np.where(converged, intercept, np.nan), np.where(converged, slope, np.nan)
