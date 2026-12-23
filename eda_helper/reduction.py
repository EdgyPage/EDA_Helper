"""Fit and replay model Predictor reductions, and the space k-nearest neighbours reads, using
the supplied Training rows."""

import math
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.model_selection import GroupKFold

from .cache import stated_sample
from .intervals import unit_codes_of
from .refusals import refuse
from .rules import RULES
from .suite_transforms import is_number_dtype, numbers_of

# A variance inflation factor above this makes cluster means eligible.
CLUSTER_VIF = 10
# The share of variance retained by principal component and mixed-data reductions.
RETAINED_VARIANCE_SHARE = 0.90
# The term count above which a generalized linear model also tries reduction.
GLM_REDUCTION_TERMS = 100
# A design of at most this many columns is left as is for k-nearest neighbours.
NEIGHBOUR_COLUMNS_AS_IS = 15
# What kNN's own comparison changed, as its Model card and the Run summary say it.
NEIGHBOUR_LISTS_CHANGE = (
    "The search compares k-nearest neighbours' Predictor lists by that model's own Validation "
    "scores. Where its design has more than "
    f"{NEIGHBOUR_COLUMNS_AS_IS} columns, one more list, called reduced, gives it a few "
    "principal components in place of every column. Version 0.5 added this "
    "comparison, so k-nearest neighbours' scores and place on the leaderboard can differ from "
    "version 0.4's.")
# The most Training rows the neighbour distances are measured on.
NEIGHBOUR_SAMPLE_ROWS = 5_000
# The rows of that sample whose nearest and farthest distances give the contrast.
CONTRAST_ROWS = 200

_WORKING_BYTES = 8 * 2**20
_FIT_WORKSPACE_BYTES = 256 * 2**20
# Leave room for dense solver work arrays and the named loadings table.
_BYTES_PER_MATRIX_CELL = 128
_ROTATION_MODELS = frozenset(("knn", "naive_bayes", "linear_svm", "lda", "qda"))
_GENERALIZED_LINEAR_MODELS = frozenset(
    row["name"] for row in RULES["models"]["rows"] if row["family"] == "generalized linear"
)
# Distances this close, as a share of the larger, differ only by rounding.
_ROUNDING_SHARE = 1e-9
_LOADINGS_COLUMNS = ["component", "predictor", "level", "loading"]


def reduction_choices(
    model: str, target_type: str, *, max_vif: float, terms: int, mixed: bool = False,
    class_count: int = 0,
) -> list[str]:
    """Propose reductions from Training VIF, term count, Predictor kinds and Target type."""
    choices = []
    high_vif = max_vif > CLUSTER_VIF
    if high_vif:
        choices.append("cluster_means")
    glm_needs_rotation = model in _GENERALIZED_LINEAR_MODELS and (
        high_vif or terms > GLM_REDUCTION_TERMS
    )
    if model in _ROTATION_MODELS or glm_needs_rotation:
        choices.append("famd" if mixed else "pca")
    if target_type == "numeric":
        choices.append("pls")
    if target_type in ("categorical", "ordinal") and class_count >= 3:
        choices.append("lda")
    return choices


@dataclass(frozen=True, kw_only=True)
class _NumberScale:
    """An affine standardization split into two steps to keep large values finite."""

    midpoint: float
    half_range: float
    mean: float
    deviation: float

    def standardize(self, values: np.ndarray) -> np.ndarray:
        """Center and scale new values using the Training parameters."""
        centered = _range_units_of(values, self.midpoint, self.half_range)
        with np.errstate(over="ignore"):
            centered -= self.mean
            centered /= self.deviation
        centered[~np.isfinite(centered)] = np.nan
        return centered


@dataclass(frozen=True, kw_only=True)
class _Levels:
    """A category's levels and what centers and scales each level's 0/1 design column.

    The first level has no column where `first_dropped`: it is the row with every other at 0.
    `shares` and `deviations` hold one value for each design column.
    """

    labels: pd.Index
    shares: np.ndarray
    deviations: np.ndarray
    first_dropped: bool = False


@dataclass(frozen=True, kw_only=True)
class _Predictor:
    """A named Predictor and the parameters that turn it into design columns."""

    name: str
    scale: _NumberScale | _Levels

    @property
    def width(self) -> int:
        """Number of design columns used by this Predictor."""
        if isinstance(self.scale, _Levels):
            return len(self.scale.shares)
        return 1


@dataclass(frozen=True, kw_only=True)
class _Cluster:
    """A mean score and the standardized Predictors that contribute to it."""

    name: str
    members: tuple[_Predictor, ...]


@dataclass(frozen=True, kw_only=True)
class ReductionFit:
    """A Training representation that scores later rows without refitting."""

    method: str
    components: tuple[str, ...]
    loadings: pd.DataFrame
    _working_bytes: int
    _predictors: tuple[_Predictor, ...] = ()
    _weights: np.ndarray | None = None
    _clusters: tuple[_Cluster, ...] = ()
    _unchanged: tuple[str, ...] = ()

    def transform(self, columns: Mapping[str, pd.Series], rows: np.ndarray) -> pd.DataFrame:
        """Return score rows in the requested order, with missing scores for unusable values."""
        if self.method == "cluster_means":
            return _cluster_scores_of(self, columns, rows)
        blocks = _Blocks(
            columns=columns, rows=rows, predictors=self._predictors,
            working_bytes=self._working_bytes,
        )
        return pd.DataFrame(_scores_of(blocks, self._weights), columns=self.components)


@dataclass(frozen=True, kw_only=True)
class ReductionFold:
    """The positions held out of a Training fold and the fit that can score them."""

    held_out: np.ndarray
    fit: ReductionFit


@dataclass(frozen=True, kw_only=True)
class NeighbourSpace:
    """What k-nearest neighbours reads, fitted on Training rows, and the measures behind it.

    `intrinsic_dimension` is how many directions the rows really spread in, and `contrast` how
    much farther a row's farthest row is than its nearest, as a multiple of the nearest: near 0,
    every row is about as far as any other. `reduced_contrast` is the contrast on the
    `kept_components`. Both are None where the `design_columns` are read as they are. A measure
    the rows can't give, as where they are all alike, is None.
    """

    intrinsic_dimension: float | None
    contrast: float | None
    reduced_contrast: float | None
    design_columns: int
    kept_components: int | None
    _working_bytes: int
    _predictors: tuple[_Predictor, ...]
    _weights: np.ndarray | None

    def transform(self, columns: Mapping[str, pd.Series], rows: np.ndarray) -> pd.DataFrame:
        """Return what k-nearest neighbours reads of `rows`, in their order, with a row of
        missing scores where a value is unusable."""
        blocks = _Blocks(
            columns=columns, rows=rows, predictors=self._predictors,
            working_bytes=self._working_bytes,
        )
        if self.kept_components is None:
            names = _design_names_of(self._predictors)
        else:
            names = [f"pca_{number}" for number in range(1, self.kept_components + 1)]
        return pd.DataFrame(_scores_of(blocks, self._weights), columns=names)


def exceeds_neighbour_memory(design_columns: int) -> bool:
    """Whether a design is too wide for `fit_neighbour_space` to reduce in its memory limit."""
    return design_columns > NEIGHBOUR_COLUMNS_AS_IS and _exceeds_fit_workspace(design_columns)


def fit_neighbour_space(
    columns: Mapping[str, pd.Series], training: np.ndarray, *, seed: int, reduce: bool = True,
    working_bytes: int = _WORKING_BYTES,
) -> NeighbourSpace:
    """Learn the space k-nearest neighbours reads from exactly the supplied Training positions.

    The design has a column for each number and one for each level of a pandas category but its
    first, each scaled to the same spread. With at most `NEIGHBOUR_COLUMNS_AS_IS` columns, or
    without `reduce`, it is left as is. A wider one is replaced by its principal components,
    scaled the same way: as many as the rows' intrinsic dimension rounded up, or as hold
    `RETAINED_VARIANCE_SHARE` of the variance if that is fewer. The distances are measured on a
    sample of the Training rows drawn with `seed`. No measure refuses the space; a design too
    wide to reduce within the fit memory limit (`exceeds_neighbour_memory`) is refused.
    """
    _check_training(columns, training, working_bytes)
    predictors = tuple(
        _predictor_of(name, values, training, "neighbours", working_bytes)
        for name, values in columns.items()
    )
    blocks = _Blocks(
        columns=columns, rows=training, predictors=predictors, working_bytes=working_bytes,
    )
    width = blocks.width
    if reduce and exceeds_neighbour_memory(width):
        refuse(
            "The space k-nearest neighbours reads exceeds the fit memory limit: it has "
            f"{width:,} columns, one for each number Predictor and one for each category "
            "level but the first. Use fewer Predictors or category levels, or leave k-nearest "
            "neighbours out."
        )
    sampled = training[stated_sample(len(training), NEIGHBOUR_SAMPLE_ROWS, seed).rows]
    # A repeated row is at distance 0 from its copies and says nothing of the space around it.
    points = np.unique(_design_block(columns, sampled, predictors), axis=0)
    dimension = contrast = reduced_contrast = kept = weights = None
    if len(points) > 1:
        dimension = _intrinsic_dimension_of(points, working_bytes)
        contrast = _contrast_of(points, seed, working_bytes)
        if reduce and width > NEIGHBOUR_COLUMNS_AS_IS:
            weights = _neighbour_weights_of(blocks, dimension)
            kept = weights.shape[1]
            reduced_contrast = _contrast_of(points @ weights, seed, working_bytes)
    return NeighbourSpace(
        intrinsic_dimension=dimension, contrast=contrast, reduced_contrast=reduced_contrast,
        design_columns=width, kept_components=kept, _working_bytes=working_bytes,
        _predictors=predictors, _weights=weights,
    )


def fit_reduction(
    columns: Mapping[str, pd.Series], training: np.ndarray, *, method: str,
    groups: list[list[str]] | None = None, target: np.ndarray | pd.Series | None = None,
    components: int = 1, working_bytes: int = _WORKING_BYTES,
) -> ReductionFit:
    """Learn a reduction from exactly the supplied Training positions.

    Pass the Training collinearity groups for cluster means. A group becomes a
    mean when it has at least two Predictors and all are numeric. A group that
    contains a category or has one member keeps its original columns. If no
    group qualifies, replay returns the original Predictors without components.
    PCA takes number Predictors. FAMD and the supervised methods can also use
    pandas categories. Use `astype("category")` for a column of category labels.
    Supply the full Target column for PLS or LDA and use Unit folds when scoring
    Training rows. PLS takes up to the requested number of components. LDA uses
    the directions that separate three or more classes.
    """
    _check_training(columns, training, working_bytes)
    if method == "cluster_means":
        return _fit_clusters(columns, training, groups, working_bytes)
    if method not in ("pca", "famd", "pls", "lda"):
        refuse(f"Use cluster_means, pca, famd, pls or lda for a reduction. Found {method!r}.")
    if method in ("pls", "lda") and target is None:
        refuse("Supply the Target column to fit a PLS or LDA projection.")
    predictors = tuple(
        _predictor_of(name, values, training, method, working_bytes)
        for name, values in columns.items()
    )
    blocks = _Blocks(
        columns=columns, rows=training, predictors=predictors, working_bytes=working_bytes,
    )
    _check_fit_workspace(blocks.width)
    if method == "pls":
        assert target is not None
        weights = _pls_weights_of(blocks, target, components)
    elif method == "lda":
        assert target is not None
        weights = _lda_weights_of(blocks, target)
    else:
        weights = _rotation_weights_of(blocks)
    names = tuple(f"{method}_{number}" for number in range(1, weights.shape[1] + 1))
    return ReductionFit(
        method=method, components=names, loadings=_loadings_of(predictors, names, weights),
        _working_bytes=working_bytes, _predictors=predictors, _weights=weights,
    )


def reduction_folds_of(
    columns: Mapping[str, pd.Series], target: np.ndarray | pd.Series, training: np.ndarray, *,
    method: str, units: np.ndarray, folds: int, components: int = 1,
    working_bytes: int = _WORKING_BYTES,
) -> Iterator[ReductionFold]:
    """Fit a supervised reduction per Unit fold using only its fitting positions.

    Each Training row is held out once. Fold assignments use Training Units
    alone, so changing any Target value leaves the assignments fixed.
    Pass the Split's Unit codes in Clean dataset row order. Rows with a missing
    Unit key and rows linked as exact duplicates follow the Split's grouping.
    """
    if method not in ("pls", "lda"):
        refuse("Use PLS or LDA for a supervised reduction with Unit folds.")
    if folds < 2 or folds > len(training):
        refuse("Choose at least two folds with at least one Training Unit per fold.")
    groups = unit_codes_of(units[training])
    if groups.max() + 1 < folds:
        refuse("Choose no more folds than there are Training Units.")
    for fitting, held_out in GroupKFold(n_splits=folds).split(training, groups=groups):
        fit = fit_reduction(
            columns, training[fitting], method=method, target=target,
            components=components, working_bytes=working_bytes,
        )
        yield ReductionFold(held_out=training[held_out], fit=fit)


def _check_training(
    columns: Mapping[str, pd.Series], training: np.ndarray, working_bytes: int,
) -> None:
    if len(training) < 2 or not columns:
        refuse("A reduction needs at least two Training rows and a Predictor.")
    if working_bytes <= 0:
        refuse("Give the reduction a positive working byte budget.")


def _batch_rows_of(working_bytes: int, width: int) -> int:
    # Leave room for the design, scores or class centering, and positional selections.
    return max(1, working_bytes // (8 * (2 * width + 8)))


def _row_batches(rows: np.ndarray, batch_rows: int) -> Iterator[np.ndarray]:
    for start in range(0, len(rows), batch_rows):
        yield rows[start:start + batch_rows]


def _values_at(values: np.ndarray | pd.Series, rows: np.ndarray) -> np.ndarray:
    if isinstance(values, pd.Series):
        if isinstance(values.dtype, np.dtype):
            return values.to_numpy(copy=False)[rows]
        return values.array.take(rows).to_numpy(dtype=object)
    return values[rows]


def _numbers_at(values: np.ndarray | pd.Series, rows: np.ndarray) -> np.ndarray:
    if isinstance(values, pd.Series) and values.dtype != np.dtype(np.float64):
        return numbers_of(values.iloc[rows])
    return _values_at(values, rows).astype(np.float64, copy=False)


def _range_units_of(values: np.ndarray, midpoint: float, half_range: float) -> np.ndarray:
    with np.errstate(over="ignore", invalid="ignore"):
        centered = values - midpoint
        overflow = np.isinf(centered)
        centered /= half_range
        if overflow.any():
            too_far = overflow & np.isfinite(values)
            centered[too_far] = values[too_far] / half_range - midpoint / half_range
    return centered


def _number_scale_of(
    values: np.ndarray | pd.Series, rows: np.ndarray, batch_rows: int, name: str,
) -> _NumberScale:
    lowest = np.inf
    highest = -np.inf
    for batch in _row_batches(rows, batch_rows):
        part = _numbers_at(values, batch)
        if not np.isfinite(part).all():
            refuse(f"{name} has a missing or infinite Training value. Supply complete rows.")
        lowest = min(lowest, float(part.min()))
        highest = max(highest, float(part.max()))
    if lowest == highest:
        return _NumberScale(midpoint=lowest, half_range=1.0, mean=0.0, deviation=1.0)
    midpoint = lowest / 2 + highest / 2
    half_range = max(highest - midpoint, midpoint - lowest)

    # Pool the batch means and squared deviations in bounded units. The correction
    # accounts for the distance from each batch mean to the pooled mean.
    count = 0
    mean = 0.0
    squared = 0.0
    for batch in _row_batches(rows, batch_rows):
        part = _range_units_of(_numbers_at(values, batch), midpoint, half_range)
        batch_mean = float(part.mean())
        part -= batch_mean
        added = len(part)
        difference = batch_mean - mean
        squared += float(np.einsum("i,i->", part, part)) + difference**2 * count * added / (
            count + added
        )
        count += added
        mean += difference * added / count
    deviation = float(np.sqrt(squared / count))
    return _NumberScale(
        midpoint=midpoint, half_range=half_range, mean=mean, deviation=deviation,
    )


def _training_levels_of(
    values: np.ndarray | pd.Series, rows: np.ndarray, batch_rows: int, name: str,
) -> _Levels:
    if isinstance(values, pd.Series) and isinstance(values.dtype, pd.CategoricalDtype):
        levels = _categorical_levels_of(values, rows, batch_rows, name)
        _check_class_values(pd.Series(levels.labels, dtype=object), name)
        return levels
    counts: Counter[object] = Counter()
    for batch in _row_batches(rows, batch_rows):
        part = pd.Series(_values_at(values, batch), dtype=object)
        _check_class_values(part, name)
        counts.update(part.value_counts(sort=False).to_dict())
    labels = pd.Index(counts.keys(), dtype=object, tupleize_cols=False)
    shares = np.asarray(list(counts.values()), dtype=float) / len(rows)
    return _Levels(labels=labels, shares=shares, deviations=np.sqrt(shares))


def _categorical_levels_of(
    values: pd.Series, rows: np.ndarray, batch_rows: int, name: str,
) -> _Levels:
    counts = _category_counts_of(values, rows, batch_rows, name)
    seen = counts > 0
    shares = counts[seen] / len(rows)
    labels = values.cat.categories[seen].astype(object)
    return _Levels(labels=labels, shares=shares, deviations=np.sqrt(shares))


def _neighbour_levels_of(
    values: pd.Series, rows: np.ndarray, batch_rows: int, name: str,
) -> _Levels:
    """Every level of a category, each but the first scaled as a 0/1 measure is."""
    counts = _category_counts_of(values, rows, batch_rows, name)
    shares = counts[1:] / len(rows)
    deviations = np.sqrt(shares * (1 - shares))
    # A level no Training row has, or every one has, is a constant: only centered.
    deviations[deviations == 0] = 1.0
    return _Levels(
        labels=values.cat.categories.astype(object), shares=shares, deviations=deviations,
        first_dropped=True,
    )


def _category_counts_of(
    values: pd.Series, rows: np.ndarray, batch_rows: int, name: str,
) -> np.ndarray:
    """How many of `rows` have each of the column's categories, in category order."""
    codes = values.cat.codes.to_numpy(copy=False)
    counts = np.zeros(len(values.cat.categories), dtype=np.int64)
    for batch in _row_batches(rows, batch_rows):
        part = codes[batch]
        if (part < 0).any():
            refuse(f"{name} has a missing Training value. Supply complete rows.")
        np.add.at(counts, part, 1)
    return counts


def _check_class_values(values: pd.Series, name: str) -> None:
    if values.isna().any() or values.isin([np.inf, -np.inf]).any():
        refuse(f"{name} has a missing or infinite Training value. Supply complete rows.")


def _level_codes_of(
    levels: _Levels, values: np.ndarray | pd.Series, rows: np.ndarray,
) -> np.ndarray:
    labels = pd.Index(_values_at(values, rows), dtype=object, tupleize_cols=False)
    return levels.labels.get_indexer(labels)


def _predictor_of(
    name: str, values: pd.Series, rows: np.ndarray, method: str, working_bytes: int,
) -> _Predictor:
    batch_rows = _batch_rows_of(working_bytes, 1)
    if is_number_dtype(values.dtype):
        return _Predictor(name=name, scale=_number_scale_of(values, rows, batch_rows, name))
    if method == "neighbours" and isinstance(values.dtype, pd.CategoricalDtype):
        return _Predictor(name=name, scale=_neighbour_levels_of(values, rows, batch_rows, name))
    if method != "pca" and isinstance(values.dtype, pd.CategoricalDtype):
        return _Predictor(name=name, scale=_training_levels_of(values, rows, batch_rows, name))
    if method == "pca":
        refuse(f"{name} is not a number Predictor. Try FAMD for mixed Predictors.")
    refuse(f"{name} needs to be a number or a pandas category to fit a reduction.")


@dataclass(frozen=True, kw_only=True)
class _Blocks:
    """A repeatable pass over the design of some rows without keeping the row matrix."""

    columns: Mapping[str, pd.Series]
    rows: np.ndarray
    predictors: tuple[_Predictor, ...]
    working_bytes: int

    @property
    def width(self) -> int:
        """How many columns each design block has."""
        return sum(predictor.width for predictor in self.predictors)

    def batches(self) -> Iterator[tuple[np.ndarray, np.ndarray]]:
        """Yield positions and standardized blocks in the same order."""
        batch_rows = _batch_rows_of(self.working_bytes, self.width)
        for positions in _row_batches(self.rows, batch_rows):
            yield positions, _design_block(self.columns, positions, self.predictors)


def _design_block(
    columns: Mapping[str, pd.Series], rows: np.ndarray, predictors: tuple[_Predictor, ...],
) -> np.ndarray:
    width = sum(predictor.width for predictor in predictors)
    block = np.empty((len(rows), width), order="F")
    start = 0
    for predictor in predictors:
        values = columns[predictor.name]
        end = start + predictor.width
        scale = predictor.scale
        if isinstance(scale, _NumberScale):
            block[:, start] = scale.standardize(_numbers_at(values, rows))
        else:
            codes = _level_codes_of(scale, values, rows)
            indicators = block[:, start:end]
            indicators.fill(0)
            # A dropped first level leaves its rows at 0 in every column of the category.
            places = codes - int(scale.first_dropped)
            marked = places >= 0
            indicators[np.flatnonzero(marked), places[marked]] = 1
            indicators -= scale.shares
            indicators /= scale.deviations
            indicators[codes < 0] = np.nan
        start = end
    return block


def _scores_of(blocks: _Blocks, weights: np.ndarray | None) -> np.ndarray:
    """The design's scores on `weights`, or the design itself without any, a row at missing
    where a value is unusable."""
    width = blocks.width if weights is None else weights.shape[1]
    scores = np.empty((len(blocks.rows), width))
    start = 0
    for positions, block in blocks.batches():
        projected = block
        if weights is not None:
            with np.errstate(over="ignore", invalid="ignore"):
                projected = block @ weights
        projected[~np.isfinite(projected).all(axis=1)] = np.nan
        scores[start:start + len(positions)] = projected
        start += len(positions)
    return scores


def _design_names_of(predictors: tuple[_Predictor, ...]) -> list[str]:
    names = []
    for predictor in predictors:
        if isinstance(predictor.scale, _Levels):
            names += [f"{predictor.name}={level}" for level in predictor.scale.labels[1:]]
        else:
            names.append(predictor.name)
    return names


def _neighbour_distances_of(
    points: np.ndarray, queries: np.ndarray, working_bytes: int,
) -> np.ndarray:
    """Each query's distances to its nearest, second-nearest and farthest of `points`, as three
    columns. A point at the query's own place, itself among them, is no neighbour."""
    nearest_and_farthest = np.empty((len(queries), 3))
    # Each query's distances to every point, and which of them are at its own place.
    batch_rows = max(1, working_bytes // (16 * len(points)))
    for start in range(0, len(queries), batch_rows):
        distances = cdist(queries[start:start + batch_rows], points)
        farthest = distances.max(axis=1)
        distances[distances <= _ROUNDING_SHARE * farthest[:, None]] = np.inf
        distances.partition(1, axis=1)
        nearest_and_farthest[start:start + batch_rows, :2] = distances[:, :2]
        nearest_and_farthest[start:start + batch_rows, 2] = farthest
    return nearest_and_farthest


def _intrinsic_dimension_of(points: np.ndarray, working_bytes: int) -> float | None:
    """TwoNN's intrinsic dimension of distinct points (Facco et al. 2017) by maximum
    likelihood: the number of points over the sum of log(second-nearest / nearest distance).
    None where no point has one neighbour nearer than the next."""
    nearest, second, _ = _neighbour_distances_of(points, points, working_bytes).T
    # A tie, as on a grid, has no ratio to read.
    usable = np.isfinite(second) & (second > nearest * (1 + _ROUNDING_SHARE))
    if not usable.any():
        return None
    return float(usable.sum() / np.log(second[usable] / nearest[usable]).sum())


def _contrast_of(points: np.ndarray, seed: int, working_bytes: int) -> float | None:
    """The median over a sample of points of (farthest - nearest) / nearest distance, or None
    where every point is at one place."""
    queries = points[stated_sample(len(points), CONTRAST_ROWS, seed).rows]
    nearest, _, farthest = _neighbour_distances_of(points, queries, working_bytes).T
    if not farthest.all():
        return None
    return float(np.median((farthest - nearest) / nearest))


def _neighbour_weights_of(blocks: _Blocks, dimension: float | None) -> np.ndarray:
    """The weights that turn the design into its leading components, each scaled to a Training
    spread of 1: `dimension` rounded up, or those holding the retained variance if fewer."""
    weights = _rotation_weights_of(blocks)
    if dimension is not None:
        weights = weights[:, :math.ceil(dimension)]
    # The design's columns are centered, so a score's mean square is its variance.
    squared = np.zeros(weights.shape[1])
    for _, block in blocks.batches():
        squared += np.square(block @ weights).sum(axis=0)
    # A contiguous array is saved and read back in the same layout, so it scores the same.
    return np.ascontiguousarray(weights / np.sqrt(squared / len(blocks.rows)))


def _exceeds_fit_workspace(width: int, classes: int = 0) -> bool:
    return width * (width + classes) * _BYTES_PER_MATRIX_CELL > _FIT_WORKSPACE_BYTES


def _check_fit_workspace(width: int, classes: int = 0) -> None:
    if _exceeds_fit_workspace(width, classes):
        refuse(
            "This reduction exceeds the fit memory limit. Each Predictor category level "
            "adds a term, and LDA also needs space for each Target class. Use fewer "
            "Predictors or Predictor category levels, or leave the reduction out."
        )


def _rotation_weights_of(blocks: _Blocks) -> np.ndarray:
    cross_products = np.zeros((blocks.width, blocks.width))
    for _, block in blocks.batches():
        cross_products += block.T @ block
    # The standardized design's right singular vectors are the covariance axes.
    # Its squared singular values are proportional to the values from this SVD.
    axes, variance, _ = np.linalg.svd(cross_products, hermitian=True)
    if variance[0] == 0:
        refuse("The Training Predictors do not vary. Leave this reduction out.")
    total = variance.sum()
    # Products and sums round differently when rows are divided into different batches.
    tolerance = 4 * np.finfo(float).eps * (len(blocks.rows) + blocks.width)
    cutoff = (RETAINED_VARIANCE_SHARE - tolerance) * total
    reached = np.searchsorted(variance.cumsum(), cutoff)
    return _signed_weights_of(axes[:, :reached + 1])


def _signed_weights_of(weights: np.ndarray) -> np.ndarray:
    # Orient each axis so its largest absolute coefficient has a positive sign.
    columns = np.arange(weights.shape[1])
    largest = np.abs(weights).argmax(axis=0)
    return weights * np.sign(weights[largest, columns])


def _pls_weights_of(
    blocks: _Blocks, target: np.ndarray | pd.Series, components: int,
) -> np.ndarray:
    if not is_number_dtype(target.dtype):
        refuse("PLS needs a number Target. Use LDA's projection for class Targets.")
    if not 1 <= components <= blocks.width:
        refuse(f"Choose between one and {blocks.width} PLS components.")
    scale = _number_scale_of(
        target, blocks.rows, _batch_rows_of(blocks.working_bytes, 1), "The PLS Target",
    )
    covariance = np.zeros((blocks.width, blocks.width))
    target_covariance = np.zeros(blocks.width)
    for rows, block in blocks.batches():
        covariance += block.T @ block
        target_covariance += block.T @ scale.standardize(_numbers_at(target, rows))
    covariance /= len(blocks.rows)
    target_covariance /= len(blocks.rows)
    return _pls_directions_of(covariance, target_covariance, components)


def _pls_directions_of(
    covariance: np.ndarray, target_covariance: np.ndarray, components: int,
) -> np.ndarray:
    # Deflate the predictor and Target cross-products by each fitted score.
    # Track those same subtractions on the original design's coefficient axes.
    remaining = np.eye(len(covariance))
    weights = []
    tolerance = np.finfo(float).eps * len(covariance)
    for _ in range(components):
        length = np.linalg.norm(target_covariance)
        if length <= tolerance:
            break
        axis = target_covariance / length
        covariance_with_score = covariance @ axis
        variance = axis @ covariance_with_score
        if variance <= tolerance:
            break
        loading = covariance_with_score / variance
        weight = remaining @ axis
        weights.append(weight)
        remaining -= np.outer(weight, loading)
        covariance -= np.outer(covariance_with_score, loading)
        target_covariance -= length * loading
    if not weights:
        refuse("The Training Predictors share no usable variation with the PLS Target.")
    return _signed_weights_of(np.column_stack(weights))


def _lda_weights_of(blocks: _Blocks, target: np.ndarray | pd.Series) -> np.ndarray:
    classes = _training_levels_of(
        target, blocks.rows, _batch_rows_of(blocks.working_bytes, 1), "The LDA Target",
    )
    count = len(classes.labels)
    if count < 3:
        refuse("LDA's projection needs at least three classes among the fitting rows.")
    _check_fit_workspace(blocks.width, count)
    centers = np.zeros((count, blocks.width))
    for rows, block in blocks.batches():
        codes = _level_codes_of(classes, target, rows)
        np.add.at(centers, codes, block)
    centers /= (classes.shares * len(blocks.rows))[:, None]
    within = np.zeros((blocks.width, blocks.width))
    for rows, block in blocks.batches():
        codes = _level_codes_of(classes, target, rows)
        block -= centers[codes]
        within += block.T @ block
    within /= len(blocks.rows)
    centered = centers - classes.shares @ centers
    between = centered * np.sqrt(classes.shares)[:, None]
    return _lda_directions_of(within, between)


def _lda_directions_of(within: np.ndarray, between: np.ndarray) -> np.ndarray:
    # Between-class variance divided by total variance orders the same directions
    # as Fisher's between/within ratio, including perfect separation where within is zero.
    total = within + between.T @ between
    variance, axes = np.linalg.eigh(total)
    tolerance = np.finfo(float).eps * max(between.shape)
    varying = variance > variance[-1] * tolerance
    if not varying.any():
        refuse("The Training Predictors do not vary. Leave this reduction out.")
    whitened = axes[:, varying] / np.sqrt(variance[varying])
    _, spread, directions = np.linalg.svd(between @ whitened, full_matrices=False)
    useful = min(np.count_nonzero(spread > tolerance), len(between) - 1)
    if useful == 0:
        refuse("The Training Predictor means do not differ between LDA classes.")
    return _signed_weights_of(whitened @ directions[:useful].T)


def _loadings_of(
    predictors: tuple[_Predictor, ...], components: tuple[str, ...], weights: np.ndarray,
) -> pd.DataFrame:
    terms = []
    for predictor in predictors:
        if isinstance(predictor.scale, _Levels):
            terms.extend((predictor.name, level) for level in predictor.scale.labels)
        else:
            terms.append((predictor.name, None))
    names, levels = zip(*terms, strict=True)
    return pd.DataFrame({
        "component": np.repeat(np.asarray(components, dtype=object), len(terms)),
        "predictor": names * len(components),
        "level": pd.Series(levels * len(components), dtype=object),
        "loading": weights.T.ravel(),
    })


def _fit_clusters(
    columns: Mapping[str, pd.Series], training: np.ndarray, groups: list[list[str]] | None,
    working_bytes: int,
) -> ReductionFit:
    if groups is None:
        refuse("Supply the collinear Predictor groups to fit cluster means.")
    clusters = []
    entries = []
    used = set()
    averaged = set()
    names = set(columns)
    for group in groups:
        if not group or len(set(group)) != len(group) or used.intersection(group):
            refuse("Give each Predictor in the collinearity groups once and fill every group.")
        for name in group:
            if name not in columns:
                refuse(f"{name} is missing from the Predictors supplied for cluster means.")
        used.update(group)
        if len(group) == 1 or not all(is_number_dtype(columns[name].dtype) for name in group):
            continue
        members = tuple(
            _predictor_of(name, columns[name], training, "pca", working_bytes) for name in group
        )
        component = f"mean({', '.join(group)})"
        while component in names:
            component += "_"
        names.add(component)
        averaged.update(group)
        clusters.append(_Cluster(name=component, members=members))
        entries.extend((component, name, None, 1 / len(group)) for name in group)
    unchanged = tuple(name for name in columns if name not in averaged)
    components = tuple(cluster.name for cluster in clusters)
    return ReductionFit(
        method="cluster_means", components=components,
        loadings=pd.DataFrame(entries, columns=_LOADINGS_COLUMNS), _working_bytes=working_bytes,
        _clusters=tuple(clusters), _unchanged=unchanged,
    )


def _cluster_scores_of(
    fit: ReductionFit, columns: Mapping[str, pd.Series], rows: np.ndarray,
) -> pd.DataFrame:
    scores = {name: columns[name].iloc[rows].reset_index(drop=True) for name in fit._unchanged}
    batch_rows = _batch_rows_of(fit._working_bytes, 1)
    for cluster in fit._clusters:
        mean = np.empty(len(rows))
        for start in range(0, len(rows), batch_rows):
            part = rows[start:start + batch_rows]
            total = np.zeros(len(part))
            for member in cluster.members:
                assert isinstance(member.scale, _NumberScale)
                standardized = member.scale.standardize(_numbers_at(columns[member.name], part))
                total += standardized / len(cluster.members)
            mean[start:start + len(part)] = total
        scores[cluster.name] = mean
    return pd.DataFrame(scores)
