"""Measure model importance, prediction curves, and gains from more Training rows."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from . import suite_models
from .cache import exact_quantiles, nested_sample_positions, stated_sample
from .data_quality import duplicate_groups
from .fit_numbers import LEARNING_CURVE
from .intervals import (estimates_with_unit_intervals_of, resampled_quantiles_of,
                        resamples_of, unit_codes_of)
from .records import LearningCurve, ModelCurve, Sample
from .refusals import refuse
from .segments import ranking_measures_of, resampled_auc_of
from .split import TRAINING, VALIDATION
from .streamed_fits import CHUNK_VALUES
from .suite_models import NUMBER_TYPES, FittedModel, ModelRows
from .text import number_text
from .wording import joined_as_list

# The most Validation rows used to measure permutation importance.
IMPORTANCE_ROWS = 20_000
# The number of times each Predictor or collinear cluster is permuted.
IMPORTANCE_REPEATS = 5
# The most whole-Unit resamples used for each permutation importance interval.
IMPORTANCE_RESAMPLES = 500
# The number of values of a Predictor evaluated in a model curve.
MODEL_CURVE_POINTS = 20
# The Predictor quantiles that bound the values evaluated in a model curve.
MODEL_CURVE_QUANTILES = (0.05, 0.95)
# The most rows on which each point of the model curve is evaluated.
MODEL_CURVE_ROWS = 2_000
# The most individual prediction curves drawn behind the average.
INDIVIDUAL_PREDICTION_LINES = 50
# The number of top Predictors given model curves by default.
MODEL_CURVE_PREDICTORS = 5
# The Training sample sizes used to fit the points on a learning curve.
LEARNING_CURVE_ROWS = (12_500, 25_000, 50_000, 100_000, 200_000)

_IMPORTANCE_COLUMNS = ("predictors", "importance", "interval_low", "interval_high")
_SCORE_NAMES = {"median_error": "median miss", "auc": "AUC", "log_loss": "log loss"}


@dataclass(frozen=True, kw_only=True)
class Importances:
    """Each score drop and interval, the Validation sample and the number of Unit
    resamples per interval."""

    table: pd.DataFrame
    sample: Sample
    measure: str
    resamples: int
    sentences: list[str]


@dataclass(frozen=True, kw_only=True)
class LearningCurveRead:
    """The curve and the change between its last two measured points on the same Units."""

    curve: LearningCurve
    measure: str
    last_step_gain: float | None
    last_step_interval: tuple[float, float] | None
    sentence: str
    warnings: list[str]
    validation_rows: int
    training_population: int
    planned_training_rows: list[int]
    seed: int


@dataclass(frozen=True, kw_only=True)
class _LearningModel:
    """The library row, name and Predictor list used for each refit."""

    row: suite_models.ModelRow
    name: str
    predictor_set: str


@dataclass(frozen=True, kw_only=True)
class _Validation:
    """The main score, actual values, Unit codes and weights on the rows being scored."""

    measure: str
    actual: np.ndarray
    units: np.ndarray
    weights: np.ndarray | None
    level: float

    def score_for(self, predicted: np.ndarray, target_type: str
                  ) -> Callable[[np.ndarray], np.ndarray]:
        """The main score on a batch of Unit resamples, including any Split weights."""
        if self.measure == "auc":
            return resampled_auc_of(self.actual, predicted, self.units, weights=self.weights)
        losses = suite_models.row_losses_of(self.actual, predicted, target_type)
        if self.measure == "median_error":
            quantiles_of = resampled_quantiles_of(losses, self.units, [0.5],
                                                  row_weights=self.weights)

            def medians(counts: np.ndarray) -> np.ndarray:
                return quantiles_of(counts)[0]

            return medians
        unit_rows = np.bincount(self.units, weights=self.weights)
        weighted_losses = losses if self.weights is None else losses * self.weights
        unit_losses = np.bincount(self.units, weights=weighted_losses)

        def means(counts: np.ndarray) -> np.ndarray:
            return (counts @ unit_losses) / (counts @ unit_rows)

        return means

    def estimate_of(self, statistic: Callable[[np.ndarray], np.ndarray], seed: int, *,
                    resamples: int | None = None
                    ) -> tuple[float, float, float]:
        """The score or paired difference and its interval at the run's level."""
        def scored_batch(counts: np.ndarray) -> dict[str, np.ndarray]:
            return {"score": statistic(counts)}

        return estimates_with_unit_intervals_of(
            scored_batch, self.units, seed, self.level, resamples=resamples)["score"]


def _main_measure_of(rows: ModelRows) -> str:
    """Read the leading ranking measure, using log loss over a whole Target of classes."""
    if rows.target_type in NUMBER_TYPES or rows.target_type == "boolean":
        return ranking_measures_of(rows.target_type == "boolean")[0]
    return "log_loss"


def _validation_of(rows: ModelRows, positions: np.ndarray) -> _Validation:
    """Keep the actual values, Units and weights aligned on the original rows."""
    units = positions if rows.units is None else rows.units[positions]
    weights = None if rows.weights is None else rows.weights[positions]
    return _Validation(measure=_main_measure_of(rows), actual=rows.values[positions],
                       units=unit_codes_of(units), weights=weights, level=rows.level)


def _improvement_of(validation: _Validation, better: np.ndarray, worse: np.ndarray
                    ) -> np.ndarray:
    """A positive difference means the first score is better."""
    if validation.measure == "auc":
        return better - worse
    return worse - better


@dataclass(frozen=True, kw_only=True)
class _PredictionColumns(Mapping[str, np.ndarray]):
    """Read each Predictor only for one prediction batch, with selected values replaced."""

    columns: Mapping[str, np.ndarray]
    positions: np.ndarray
    changed: frozenset[str]
    values_from: np.ndarray
    fixed: float | None

    def __getitem__(self, name: str) -> np.ndarray:
        if name not in self.changed:
            return self.columns[name][self.positions]
        if self.fixed is not None:
            return np.full(len(self.positions), self.fixed)
        return self.columns[name][self.values_from]

    def __iter__(self) -> Iterator[str]:
        return iter(self.columns)

    def __len__(self) -> int:
        return len(self.columns)


def _batch_size_of(fit: FittedModel, rows: ModelRows) -> int:
    """Bound both dummy-coded designs and models reading one column per Predictor."""
    terms = len(suite_models._terms_of(rows, fit.predictors))
    width = max(terms, len(fit.predictors))
    return max(1, CHUNK_VALUES // (width + len(rows.classes)))


def _predictions_with(fit: FittedModel, rows: ModelRows, positions: np.ndarray, *,
                      changed: frozenset[str] = frozenset(),
                      values_from: np.ndarray | None = None,
                      fixed: float | None = None) -> np.ndarray:
    """Predict a sample, using one shared set of donor rows for every changed Predictor."""
    batch_size = _batch_size_of(fit, rows)
    if values_from is None:
        values_from = positions
    batches = []
    for first in range(0, len(positions), batch_size):
        batch = slice(first, first + batch_size)
        batch_positions = positions[batch]
        prediction_rows = rows
        if changed:
            columns = _PredictionColumns(columns=rows.predictors, positions=batch_positions,
                                         changed=changed, values_from=values_from[batch],
                                         fixed=fixed)
            prediction_rows = _rows_with_columns(rows, columns)
            batch_positions = np.arange(len(batch_positions))
        batches.append(suite_models.predictions_of(fit, prediction_rows, batch_positions))
    return np.concatenate(batches)


def _rows_with_columns(rows: ModelRows, columns: _PredictionColumns) -> ModelRows:
    """Give the prediction batch's columns and row vectors the same local positions."""
    positions = columns.positions
    units = None if rows.units is None else rows.units[positions]
    weights = None if rows.weights is None else rows.weights[positions]
    return replace(rows, predictors=columns, values=rows.values[positions],
                   part=rows.part[positions], units=units, weights=weights,
                   filled=rows.filled[positions])


def permutation_importances_of(fit: FittedModel, rows: ModelRows, *,
                               clusters: Sequence[Sequence[str]] = (),
                               resamples: int = IMPORTANCE_RESAMPLES) -> Importances:
    """Measure the drop in the model's main score over five shuffles.

    Read at most 20,000 complete Validation rows. Each Predictor moves as a whole column.
    Predictors in a collinear cluster share one shuffle, keeping their combinations together.
    The interval compares the original score and all shuffled scores on matched Units,
    over at most `resamples` draws of them; 0 gives each drop without an interval.
    """
    validation = np.flatnonzero(rows.part == VALIDATION)
    sample = stated_sample(len(validation), IMPORTANCE_ROWS, rows.seed)
    positions = validation[sample.rows]
    measure = _main_measure_of(rows)
    if not len(positions):
        return Importances(table=pd.DataFrame(columns=_IMPORTANCE_COLUMNS), sample=sample,
                           measure=measure, resamples=0,
                           sentences=["Permutation importance needs complete Validation rows."])
    scores = _validation_of(rows, positions)
    baseline = _predictions_with(fit, rows, positions)
    original = scores.score_for(baseline, rows.target_type)
    rng = np.random.default_rng(rows.seed)
    predictors = [(name,) for name in fit.predictors]
    predictors.extend(_clusters_in(fit.predictors, clusters))
    resamples = min(resamples, resamples_of(rows.level))
    if not predictors or scores.units.max() == 0:
        resamples = 0
    independent = suite_models.model_row(fit.row).predicts_independently(fit, rows)
    reusable_baseline = baseline if independent else None
    results = {}
    for group in predictors:
        shuffled = []
        changed = frozenset(group)
        for predictions in _shuffled_predictions(fit, rows, positions, changed,
                                                  reusable_baseline, rng):
            shuffled.append(scores.score_for(predictions, rows.target_type))
        results[group] = _importance_of(scores, original, shuffled, _next_seed(rng), resamples)
    table = pd.DataFrame([(list(group), *estimate) for group, estimate in results.items()],
                         columns=_IMPORTANCE_COLUMNS)
    return Importances(table=table, sample=sample, measure=measure, resamples=resamples,
                       sentences=_importance_sentences_of(results))


def _shuffled_predictions(fit: FittedModel, rows: ModelRows, positions: np.ndarray,
                          changed: frozenset[str], baseline: np.ndarray | None,
                          rng: np.random.Generator) -> Iterator[np.ndarray]:
    """For each shuffle, yield one prediction per row in the original sample order."""
    draws = (rng.permutation(positions) for _ in range(IMPORTANCE_REPEATS))
    if baseline is None:
        for donors in draws:
            yield _predictions_with(fit, rows, positions, changed=changed, values_from=donors)
        return

    # Put the baseline first. Each sample row starts with its own prediction slot.
    # Refine these by one donor column at a time so a wide cluster needs no wide copy.
    donors = np.concatenate([positions, *draws])
    slots = np.tile(positions, IMPORTANCE_REPEATS + 1)
    for name in changed:
        values = rows.predictors[name][donors]
        slots = duplicate_groups({"row": pd.Series(slots), "value": pd.Series(values)})

    # Slots are numbered in order of first appearance, starting with the baseline.
    # Only the first occurrence of each new slot needs a prediction.
    size = len(positions)
    first = ~pd.Index(slots).duplicated()
    first[:size] = False
    predictions = baseline
    if first.any():
        recipients = positions[np.flatnonzero(first) % size]
        additions = _predictions_with(fit, rows, recipients, changed=changed,
                                      values_from=donors[first])
        predictions = np.concatenate([baseline, additions])
    for indices in slots[size:].reshape(IMPORTANCE_REPEATS, size):
        yield predictions[indices]


def _clusters_in(predictors: list[str], clusters: Sequence[Sequence[str]]
                 ) -> list[tuple[str, ...]]:
    """Keep each distinct collinear group of at least two Predictors used by this model."""
    groups = {}
    for cluster in clusters:
        names = set(cluster)
        group = tuple(name for name in predictors if name in names)
        if len(group) > 1:
            groups[group] = None
    return list(groups)


def _importance_of(validation: _Validation, original: Callable[[np.ndarray], np.ndarray],
                   shuffled: list[Callable[[np.ndarray], np.ndarray]],
                   seed: int, resamples: int) -> tuple[float, float, float]:
    """Average the score drops, comparing each shuffle with its own matched baseline."""
    def score_drop(counts: np.ndarray) -> np.ndarray:
        shuffled_mean = np.mean([score(counts) for score in shuffled], axis=0)
        return _improvement_of(validation, original(counts), shuffled_mean)

    return validation.estimate_of(score_drop, seed, resamples=resamples)


def _importance_sentences_of(results: dict[tuple[str, ...], tuple[float, float, float]]
                             ) -> list[str]:
    """Name positive drops whose interval excludes zero and show hidden joint importance."""
    sentences = []
    for names, (_, low, _) in results.items():
        if not low > 0:
            continue
        label = joined_as_list(list(names))
        sentence = f"The model leans on {label}."
        alone_unclear = all(results[(name,)][1] <= 0 <= results[(name,)][2] < low
                            for name in names)
        if len(names) > 1 and alone_unclear:
            sentence += " Shuffled together they matter; alone each looks small."
        sentences.append(sentence)
    return sentences


def model_curve_of(fit: FittedModel, rows: ModelRows, predictor: str) -> ModelCurve:
    """Vary a number Predictor and average predictions on the same sampled Validation rows.

    The 20 values span the Predictor's 5th to 95th percentile in complete Validation rows.
    The average and up to 50 individual lines describe the fitted model's predictions.
    """
    if predictor not in fit.predictors:
        refuse(f"{fit.name} does not use {predictor!r}. Choose a number Predictor it uses.")
    if predictor in rows.levels:
        refuse(f"{predictor!r} is a category Predictor. Choose a number Predictor.")
    if rows.target_type not in NUMBER_TYPES and rows.target_type != "boolean":
        refuse("A model curve needs a number or yes/no Target.")
    validation = np.flatnonzero(rows.part == VALIDATION)
    if not len(validation):
        refuse("A model curve needs complete Validation rows for its predictions.")
    low, high = exact_quantiles(rows.predictors[predictor][validation],
                                list(MODEL_CURVE_QUANTILES))
    values = np.linspace(low, high, MODEL_CURVE_POINTS)
    positions = validation[stated_sample(len(validation), MODEL_CURVE_ROWS, rows.seed).rows]
    lines = stated_sample(len(positions), INDIVIDUAL_PREDICTION_LINES, rows.seed).rows
    averages = []
    individuals = []
    for value in values:
        predicted = _predictions_with(fit, rows, positions, changed=frozenset([predictor]),
                                      fixed=float(value))
        averages.append(float(np.mean(predicted)))
        individuals.append(predicted[lines])
    return ModelCurve(model=fit.name, predictor=predictor, values=values.tolist(),
                      average_predictions=averages,
                      individual_predictions=np.column_stack(individuals).tolist())


def learning_curve_of(fit: FittedModel | str, rows: ModelRows, *, unit: str | None = None
                      ) -> LearningCurveRead:
    """Refit on increasing Training samples and score each point on the same Validation rows.

    Pass a library model name to fit its full Predictor list at just the curve's sizes.
    Give the unit of a number Target to include it in the median-miss reading.
    """
    if isinstance(fit, str):
        model = _LearningModel(row=suite_models.model_row(fit),
                               name=suite_models.model_name_of(fit, "full"),
                               predictor_set="full")
    else:
        model = _LearningModel(row=suite_models.model_row(fit.row), name=fit.name,
                               predictor_set=fit.predictor_set)
    training = np.flatnonzero(rows.part == TRAINING)
    validation = np.flatnonzero(rows.part == VALIDATION)
    planned, cap_warnings = _training_sizes_of(fit, len(training))
    evidence = {"training_population": len(training), "validation_rows": len(validation),
                "planned_training_rows": planned, "seed": rows.seed}
    unavailable = ""
    if not planned:
        smallest = number_text(LEARNING_CURVE_ROWS[0])
        unavailable = f"A learning curve needs at least {smallest} complete Training rows."
    if not len(validation):
        unavailable = "A learning curve needs complete Validation rows."
    if unavailable:
        curve = LearningCurve(model=model.name, training_rows=[], validation_scores=[],
                              validation_intervals=[])
        return LearningCurveRead(
            curve=curve, measure=_main_measure_of(rows), last_step_gain=None,
            last_step_interval=None, warnings=cap_warnings, sentence=unavailable, **evidence)
    scores = _validation_of(rows, validation)
    rng = np.random.default_rng(rows.seed)
    largest = planned[-1] if planned else 0
    nested = training[nested_sample_positions(len(training), largest, rows.seed, rng)]
    sizes, points, score_pair, warnings = _learning_points_of(
        model, rows, nested, planned, validation, scores, rng)
    curve = LearningCurve(model=model.name, training_rows=sizes,
                          validation_scores=[point[0] for point in points],
                          validation_intervals=[point[1:] for point in points])
    gain, low, high = _last_gain_of(scores, score_pair, _next_seed(rng))
    sentence = _learning_sentence_of(sizes, scores.measure, gain, low, high, unit)
    return LearningCurveRead(curve=curve, measure=scores.measure, last_step_gain=gain,
                             last_step_interval=None if gain is None else (low, high),
                             sentence=sentence, warnings=cap_warnings + warnings, **evidence)


def _training_sizes_of(fit: FittedModel | str, population: int) -> tuple[list[int], list[str]]:
    """Use the original fit's documented cap when it describes this Training population."""
    sample = None if isinstance(fit, str) else fit.sample
    if (sample is not None and sample.population == population
            and 0 < sample.size == fit.rows_used < population
            and sample.size < LEARNING_CURVE_ROWS[-1]):
        sizes = list(dict.fromkeys(min(size, sample.size) for size in LEARNING_CURVE_ROWS))
        return sizes, [f"{fit.name} uses at most {number_text(sample.size)} Training rows. "
                       "Its learning curve stops at that limit."]
    return [size for size in LEARNING_CURVE_ROWS if size <= population], []


def _learning_points_of(model: _LearningModel, rows: ModelRows, training: np.ndarray,
                        planned: list[int], validation: np.ndarray,
                        scores: _Validation, rng: np.random.Generator
                        ) -> tuple[list[int], list[tuple[float, float, float]],
                                   list[Callable[[np.ndarray], np.ndarray]], list[str]]:
    """Keep the point estimates and only the last two score functions for the paired gain."""
    sizes = []
    points = []
    score_pair = []
    warnings = []
    for size in planned:
        refit, found_warnings = _refit_learning_point(model.row, rows, model.predictor_set,
                                                      training[:size])
        warnings.extend(found_warnings)
        if refit is None:
            continue
        used = refit.rows_used
        if not sizes or used > sizes[-1]:
            predicted = _predictions_with(refit, rows, validation)
            score = scores.score_for(predicted, rows.target_type)
            points.append(scores.estimate_of(score, _next_seed(rng)))
            sizes.append(used)
            score_pair = [*score_pair[-1:], score]
        del refit
        if used < size:
            warnings.append(f"{model.name} fitted on {number_text(used)} of the "
                            f"{number_text(size)} Training rows offered. "
                            "Its curve stops there.")
            break
    return sizes, points, score_pair, warnings


def _refit_learning_point(row: suite_models.ModelRow, rows: ModelRows, predictor_set: str,
                          selection: np.ndarray) -> tuple[FittedModel | None, list[str]]:
    """Give an expected library fit failure the Training size and keep the curve going."""
    size = number_text(len(selection))
    subset = _training_subset(rows, selection)
    try:
        fit, warnings = suite_models.fit_with_warnings(row, subset, predictor_set,
                                                       purpose=LEARNING_CURVE)
    except (ValueError, FloatingPointError, OverflowError) as failure:
        return None, [f"{row.title} couldn't be fitted on {size} Training rows ({failure})."]
    return fit, [f"At {size} Training rows, {warning}" for warning in warnings]


def _training_subset(rows: ModelRows, selection: np.ndarray) -> ModelRows:
    """Make only the selected Training rows available to the fitter; share all columns."""
    part = np.where(rows.part == TRAINING, -1, rows.part)
    part[selection] = TRAINING
    size = len(selection)
    sample = stated_sample(size, rows.sample.size, rows.seed)
    quantile_sample = stated_sample(size, rows.quantile_sample.size, rows.seed)
    return replace(rows, part=part, sample=sample, quantile_sample=quantile_sample)


def _last_gain_of(scores: _Validation, pair: list[Callable[[np.ndarray], np.ndarray]],
                  seed: int) -> tuple[float | None, float, float]:
    """Compare the last two scores draw by draw on the same Validation Units."""
    if len(pair) < 2:
        return None, math.nan, math.nan
    earlier, later = pair

    def paired_gain(counts: np.ndarray) -> np.ndarray:
        return _improvement_of(scores, later(counts), earlier(counts))

    return scores.estimate_of(paired_gain, seed)


def _learning_sentence_of(sizes: list[int], measure: str, gain: float | None,
                          low: float, high: float, unit: str | None) -> str:
    """Read the last measured difference and what its interval supports."""
    if gain is None:
        return ("A learning curve tries preset Training sizes. At least two sizes must "
                "produce Validation scores before the Toolbox can compare them.")
    if not (math.isfinite(low) and math.isfinite(high)):
        return "The last gain has no Validation interval to judge whether more rows helped."
    earlier, later = sizes[-2:]
    change = "Doubling" if later == 2 * earlier else "Increasing Training"
    change += f" from {number_text(earlier)} to {number_text(later)} rows"
    units = f" {unit}" if measure == "median_error" and unit else ""
    name = _SCORE_NAMES[measure]
    if low <= 0 <= high:
        return (f"No measurable gain from more rows. From {number_text(earlier)} to "
                f"{number_text(later)} Training rows, the Validation {name} gain interval "
                f"was {number_text(low)} to {number_text(high)}{units} and included zero.")
    if high < 0:
        return (f"{change} worsened the {name} by {number_text(-gain)}{units} "
                f"({number_text(-high)} to {number_text(-low)}).")
    return (f"{change} improved the {name} by {number_text(gain)}{units} "
            f"({number_text(low)} to {number_text(high)}). More data may still help.")


def _next_seed(rng: np.random.Generator) -> int:
    """Give each reported interval its own seeded Unit draws."""
    return int(rng.integers(np.iinfo(np.int64).max))
