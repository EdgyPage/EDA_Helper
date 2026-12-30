"""Measure drift across years and compare Training with Validation and Confirmation."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd
from scipy import sparse

from . import suite_models, understanding
from .cache import exact_quantiles, stated_sample
from .clean_dataset import PART_COLUMN, PARTS
from .records import Sample
from .refusals import Refused
from .run_file import LATER_KEYS
from .segments import error_statistics_of
from .split import CONFIRMATION, TRAINING, VALIDATION
from .suite_transforms import is_number_dtype, numbers_of

# The number of bins made from the Training quantiles for a number Predictor.
DRIFT_BINS = 10
# The population stability index bounds for the moderate and large readings.
STABILITY_INDEX_BOUNDS = (0.10, 0.25)
# The most rows used to fit the model that distinguishes the two parts.
ADVERSARIAL_ROWS = 200_000
# An area under the curve above this prompts a list of distinguishing Predictors.
ADVERSARIAL_AUC = 0.70
# The most Predictors named when the model distinguishes the two parts.
ADVERSARIAL_PREDICTORS = 5

# The share of each sampled label reserved to compare the model's predictions.
ADVERSARIAL_SCORE_SHARE = 0.20
_DEFAULT_CONFIDENCE = LATER_KEYS["section_keys"]["objective"]["confidence"]
_OTHER_PARTS = (VALIDATION, CONFIRMATION)
_PSI_COLUMNS = ("reference", "comparison", "predictor", "psi", "reading", "reason")
_ADVERSARIAL_COLUMNS = ("reference", "comparison", "auc", "predictors",
                        "fit_rows", "score_rows", "reason")
_NO_GROUP_ROWS = "The comparison needs rows in both groups."


@dataclass(frozen=True, kw_only=True)
class Stability:
    """Predictor distributions compared with the reference, with the parts actually read."""

    table: pd.DataFrame
    parts_read: tuple[str, ...] = ()
    sentences: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class AdversarialValidation:
    """Held-out AUC and separate pair and importance samples for each comparison.

    Both sample dictionaries use `validation` and `confirmation` as comparison keys.
    Pair sample positions index the eligible rows from Training and the comparison part
    together. Importance sample positions index that pair's held-out score rows.
    """

    table: pd.DataFrame
    parts_read: tuple[str, ...]
    samples: dict[str, Sample]
    importance_samples: dict[str, Sample]


def psi_between_parts(columns: Mapping[str, pd.Series], predictors: Sequence[str],
                      part: np.ndarray) -> Stability:
    """Compare Validation and Confirmation Predictor distributions with Training's.

    The caller marks excluded rows outside the three Split part codes.
    """
    names = _predictor_names(predictors)
    selected = (part >= TRAINING) & (part <= CONFIRMATION)
    if selected.all():
        selected = None
    groups = part if selected is None else part[selected]
    totals = np.bincount(groups, minlength=len(PARTS))
    table = _stability_table(columns, names, selected, groups, PARTS, totals)
    present = tuple(name for name, count in zip(PARTS, totals) if count)
    parts_read = present if names and totals[TRAINING] and len(present) > 1 else ()
    return Stability(table=table, parts_read=parts_read)


def psi_between_years(columns: Mapping[str, pd.Series], predictors: Sequence[str],
                      dates: pd.Series) -> Stability:
    """Compare each later calendar year with the earliest year in the supplied dates."""
    codes, years = pd.factorize(dates.dt.year, sort=True)
    # A missing date makes every year a float, which would print as 2024.0.
    years = years.astype(np.int64)
    selected = codes >= 0
    if selected.all():
        selected = None
    groups = codes if selected is None else codes[selected]
    totals = np.bincount(groups, minlength=len(years))
    table = _stability_table(columns, _predictor_names(predictors), selected, groups,
                             years.tolist(), totals)
    return Stability(table=table, sentences=("To look for possible shift boundaries within "
                                             "a year, use the periods Workflow.",))


def _predictor_names(predictors: Sequence[str]) -> list[str]:
    """Keep each offered Predictor once, leaving Split labels out of the Predictor data."""
    return [name for name in dict.fromkeys(predictors) if name != PART_COLUMN]


def _stability_table(columns: Mapping[str, pd.Series], predictors: list[str],
                     selected: np.ndarray | None, groups: np.ndarray,
                     labels: Sequence[str | int], totals: np.ndarray) -> pd.DataFrame:
    """Count one Predictor at a time, with the first group as the reference."""
    if len(labels) < 2 or not predictors:
        return pd.DataFrame(columns=_PSI_COLUMNS)
    if totals[0] == 0 or not np.any(totals[1:]):
        return _unavailable_stability_of(predictors, labels)
    reference = groups == 0
    findings = []
    for name in predictors:
        series = columns[name]
        if selected is not None:
            series = series.iloc[selected]
        codes, bin_count = _stability_bins_of(series, reference)
        counts = _stability_counts(groups, codes, len(labels), bin_count)
        first_bins, first_counts = _occupied_bins(counts, 0)
        for index, comparison in enumerate(labels[1:], start=1):
            other_bins, other_counts = _occupied_bins(counts, index)
            psi, reading, reason = _stability_of(first_bins, first_counts,
                                                 other_bins, other_counts)
            findings.append((labels[0], comparison, name, psi, reading, reason))
    return pd.DataFrame(findings, columns=_PSI_COLUMNS)


def _unavailable_stability_of(predictors: list[str],
                              labels: Sequence[str | int]) -> pd.DataFrame:
    findings = []
    for name in predictors:
        for comparison in labels[1:]:
            findings.append((labels[0], comparison, name, None, "unavailable", _NO_GROUP_ROWS))
    return pd.DataFrame(findings, columns=_PSI_COLUMNS)


def _stability_bins_of(series: pd.Series, reference: np.ndarray) -> tuple[np.ndarray, int]:
    """Use reference deciles for numbers and observed levels for categories."""
    if not is_number_dtype(series.dtype):
        levels, observed = pd.factorize(series, sort=False)
        levels += 1
        return levels, len(observed) + 1
    values = numbers_of(series)
    finite = np.isfinite(values)
    reference_values = values[reference & finite]
    if not len(reference_values):
        return finite.astype(np.intp), 2
    probabilities = [cut / DRIFT_BINS for cut in range(DRIFT_BINS + 1)]
    quantiles = exact_quantiles(reference_values, probabilities)
    if quantiles[0] == quantiles[-1]:
        # A constant reference supplies one level. Distinguish it from new finite values.
        codes = np.where(values == quantiles[0], 1, 2)
        codes[~finite] = 0
        return codes, 3
    cuts = np.unique(quantiles[1:-1])
    codes = np.searchsorted(cuts, values, side="left")
    codes += 1
    codes[~finite] = 0
    return codes, len(cuts) + 2


def _stability_counts(groups: np.ndarray, codes: np.ndarray, group_count: int,
                      bin_count: int) -> sparse.csr_matrix:
    """Keep only occupied group and bin pairs, even for a wide category or many years."""
    combined = groups.astype(np.intp, copy=True)
    combined *= bin_count
    combined += codes
    hits = pd.Series(combined, copy=False).value_counts(sort=False)
    rows, columns = np.divmod(hits.index.to_numpy(), bin_count)
    return sparse.csr_matrix((hits.to_numpy(), (rows, columns)),
                             shape=(group_count, bin_count))


def _occupied_bins(counts: sparse.csr_matrix, group: int) -> tuple[np.ndarray, np.ndarray]:
    positions = slice(counts.indptr[group], counts.indptr[group + 1])
    return counts.indices[positions], counts.data[positions]


def _stability_of(first_bins: np.ndarray, first_counts: np.ndarray,
                  other_bins: np.ndarray, other_counts: np.ndarray
                  ) -> tuple[float | None, str, str]:
    if not len(first_bins) or not len(other_bins):
        return None, "unavailable", _NO_GROUP_ROWS
    if not np.array_equal(first_bins, other_bins):
        return None, "large", "The index is unbounded because a bin occurs in only one group."
    first = first_counts / first_counts.sum()
    other = other_counts / other_counts.sum()
    psi = float(np.dot(other - first, np.log(other / first)))
    moderate, large = STABILITY_INDEX_BOUNDS
    reading = "stable"
    if psi > large:
        reading = "large"
    elif psi >= moderate:
        reading = "moderate"
    return psi, reading, ""


@dataclass(frozen=True, kw_only=True)
class _ComparedPart:
    """One part comparison, including which Predictor rows entered its fit and score."""

    fit_rows: int = 0
    score_rows: int = 0
    auc: float | None = None
    predictors: list[str] = field(default_factory=list)
    reason: str = ""
    read_predictors: bool = False
    importance_sample: Sample | None = None


def adversarial_validation_of(columns: Mapping[str, pd.Series], predictors: Sequence[str],
                              part: np.ndarray, *, seed: int,
                              level: float = _DEFAULT_CONFIDENCE) -> AdversarialValidation:
    """Distinguish each other part from Training on its own sample of Predictor rows.

    The model learns the row's part label on four fifths of the capped sample. The AUC
    and any importance use the remaining rows and only the synthetic part labels.
    The caller marks excluded rows outside the three Split part codes.
    """
    names = _predictor_names(predictors)
    training = part == TRAINING
    have_training = bool(training.any())
    used_parts = set()
    samples = {}
    importance_samples = {}
    findings = []
    for comparison in _OTHER_PARTS:
        other = part == comparison
        label = PARTS[comparison]
        if names and have_training and other.any():
            eligible = np.flatnonzero(training | other)
            sample = stated_sample(len(eligible), ADVERSARIAL_ROWS, seed)
            samples[label] = sample
            positions = eligible[sample.rows]
            measured = _adversarial_pair_of(columns, names, positions, other[positions],
                                            seed, level)
            if measured.read_predictors:
                used_parts.update((TRAINING, comparison))
            if measured.importance_sample is not None:
                importance_samples[label] = measured.importance_sample
        else:
            measured = _ComparedPart(reason="The comparison needs Predictors and rows "
                                             "in both parts.")
        findings.append((PARTS[TRAINING], label, measured.auc, measured.predictors,
                         measured.fit_rows, measured.score_rows, measured.reason))
    table = pd.DataFrame(findings, columns=_ADVERSARIAL_COLUMNS)
    return AdversarialValidation(table=table,
                                 parts_read=tuple(PARTS[code] for code in sorted(used_parts)),
                                 samples=samples, importance_samples=importance_samples)


def _adversarial_pair_of(columns: Mapping[str, pd.Series], names: list[str],
                         positions: np.ndarray, classes: np.ndarray, seed: int,
                         level: float) -> _ComparedPart:
    """Fit the Model library's classifier and score its separate label holdout."""
    counts = np.bincount(classes, minlength=2)
    if counts.min() < 2:
        return _ComparedPart(reason="The sample needs at least two rows from each part.")
    fit_or_score = _label_holdout_of(classes, seed)
    model_columns = {name: _sampled_predictor_of(columns[name], positions) for name in names}
    label_name = "_source_part"
    suffix = 0
    while label_name in model_columns:
        suffix += 1
        label_name = f"_source_part_{suffix}"
    model_columns[PART_COLUMN] = pd.Series(pd.Categorical.from_codes(fit_or_score, PARTS))
    model_columns[label_name] = pd.Series(pd.Categorical(classes, categories=[False, True]),
                                          name=label_name)
    try:
        rows = suite_models.model_rows_of(model_columns, label_name, "boolean", {"full": names},
                                          seed=seed, level=level)
        del model_columns
        fit_positions = np.flatnonzero(rows.part == TRAINING)
        score_positions = np.flatnonzero(rows.part == VALIDATION)
        if not _both_labels(rows.values[fit_positions]) or not _both_labels(
            rows.values[score_positions]
        ):
            return _ComparedPart(reason="The diagnostic fit and score sets each need complete "
                                        "Predictor rows from both parts.", read_predictors=True)
    except Refused as problem:
        return _ComparedPart(reason=str(problem), read_predictors=True)
    try:
        fit = suite_models.model_row("gradient_boosting").fit(rows, "full")
    except (Refused, ValueError, FloatingPointError, OverflowError) as problem:
        reason = f"Gradient boosting could not fit this comparison ({problem})."
        return _ComparedPart(reason=reason, read_predictors=True)
    predicted = suite_models.predictions_of(fit, rows, score_positions)
    units = np.arange(len(score_positions))
    measures = error_statistics_of(rows.values[score_positions], predicted, units, yes_no=True)
    auc = float(measures(np.ones((1, len(units)), dtype=np.int8))["auc"][0])
    result = _ComparedPart(fit_rows=fit.rows_used, score_rows=len(score_positions), auc=auc,
                           read_predictors=True)
    if auc <= ADVERSARIAL_AUC:
        return result
    ranked, sample, reason = _adversarial_importance_of(fit, rows, score_positions)
    return replace(result, predictors=ranked, importance_sample=sample, reason=reason)


def _adversarial_importance_of(fit: suite_models.FittedModel, rows: suite_models.ModelRows,
                               score_positions: np.ndarray) -> tuple[list[str], Sample, str]:
    """Keep both part labels in the bounded comparison before scoring importance."""
    sample = _importance_sample_of(rows.values[score_positions], rows.seed)
    sampled_rows = rows
    if sample.size < sample.population:
        part = rows.part.copy()
        part[score_positions] = -1
        part[score_positions[sample.rows]] = VALIDATION
        sampled_rows = replace(rows, part=part)
    try:
        # Only the drops are ranked, so none needs its interval.
        importance = understanding.permutation_importances_of(fit, sampled_rows, resamples=0)
    except Refused as problem:
        return [], sample, str(problem)
    drops = importance.table["importance"].to_numpy(dtype=np.float64, na_value=np.nan)
    measured = importance.table.loc[np.isfinite(drops)]
    leading = measured.nlargest(ADVERSARIAL_PREDICTORS, "importance")
    ranked = [group[0] for group in leading["predictors"]]
    if not ranked:
        return [], sample, "The held-out rows did not give any finite Predictor importance."
    return ranked, sample, ""


def _importance_sample_of(labels: np.ndarray, seed: int) -> Sample:
    """Use proportional quotas with at least one row from each diagnostic label."""
    population = len(labels)
    limit = understanding.IMPORTANCE_ROWS
    if population <= limit:
        return stated_sample(population, limit, seed)
    first_rows = np.flatnonzero(labels == 0)
    other_rows = np.flatnonzero(labels == 1)
    first_quota = round(limit * len(first_rows) / population)
    first_quota = max(1, limit - len(other_rows), first_quota)
    first_quota = min(first_quota, len(first_rows), limit - 1)
    rng = np.random.default_rng(seed)
    first = _sample_label_rows(first_rows, first_quota, rng)
    other = _sample_label_rows(other_rows, limit - first_quota, rng)
    return Sample(rows=np.sort(np.concatenate((first, other))), population=population,
                  size=limit, method="stratified by Split part, without replacement", seed=seed)


def _sample_label_rows(rows: np.ndarray, size: int,
                       rng: np.random.Generator) -> np.ndarray:
    seed = int(rng.integers(0, 2**32))
    return rows[stated_sample(len(rows), size, seed).rows]


def _label_holdout_of(classes: np.ndarray, seed: int) -> np.ndarray:
    """Keep both labels represented on both sides of the diagnostic fit."""
    assignment = np.full(len(classes), TRAINING, dtype=np.int8)
    rng = np.random.default_rng(seed)
    for label in (False, True):
        rows = np.flatnonzero(classes == label)
        count = max(1, int(len(rows) * ADVERSARIAL_SCORE_SHARE))
        assignment[_sample_label_rows(rows, count, rng)] = VALIDATION
    return assignment


def _sampled_predictor_of(series: pd.Series, positions: np.ndarray) -> pd.Series:
    sampled = series.take(positions)
    sampled.index = pd.RangeIndex(len(sampled))
    if is_number_dtype(sampled.dtype):
        values = numbers_of(sampled)
        finite = np.isfinite(values)
        if not finite.all():
            values = np.where(finite, values, np.nan)
        return pd.Series(values, name=series.name, copy=False)
    if isinstance(sampled.dtype, pd.CategoricalDtype):
        return sampled.cat.remove_unused_categories()
    return sampled.astype("category")


def _both_labels(labels: np.ndarray) -> bool:
    return bool((labels == 0).any() and (labels == 1).any())
