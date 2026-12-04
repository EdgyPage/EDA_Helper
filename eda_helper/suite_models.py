"""The models table: one row per model the suite can fit, each with its two functions, the
Target types it applies to and its tier (ADR 0001). Ticket 27 wrote the always-run rows;
ticket 35 adds the proposed, named and out rows in the same shape.

The always-run rows, fitted for every Target (v1-17 Q80, v1-09's shortlist):

- **the baseline**: the Training part's median for a number Target, each class's share
  otherwise (its most common class, as a chance);
- **the explanatory model** by Target type: OLS with HC3 standard errors (number), Logit
  (yes/no), Poisson (count) or, on the stated sample, the multinomial Logit (up to
  `MOST_CLASSES` classes) and the ordered Logit, which has no constant;
- **gradient boosting** (scikit-learn's HistGradientBoosting, on the Poisson loss for counts);
- **a shallow tree**, readable as rules, whose pairs of columns split on together are
  candidates for a combination Predictor (v1-17 Q85);
- for a number Target, **quantile regression** at the median and the 90th percentile.

statsmodels explains (coefficients, standard errors, intervals) and scikit-learn predicts. OLS,
Logit and Poisson stream through every Training row (`streamed_fits`); the others are fitted
on `streamed_fits.sample_for_fit`'s seeded sample of at most 200,000 Training rows, stated
with the fit.

The work runs in this order, and only the last step opens the Confirmation part:

1. `model_rows_of` reads one Target and its lists of Predictors (the full list and the
   pruned one, both fitted, never one picked by p-value): complete rows only, counted in each
   part, with a category's rare levels pooled into "Other" for the models alone.
2. `fitted_models_of` fits every row the Target's type takes, on each list. A fit that fails
   or that the library warns about gives a warning with a proposed alternative, never a
   silent switch to another model.
3. `validation_scores_of` scores each model on the Validation part with a Segment's error
   measures (`segments.error_measures_of`) and its skill against the baseline, each with an
   interval resampling whole Units; a model giving chances gets a calibration curve.
4. `confirmation_scores_of` scores the chosen models (best overall and best per Segment, from
   `segments.best_models_of`) once, together, on the Confirmation part.
"""

from __future__ import annotations

import math
import warnings
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import special, stats
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from statsmodels.discrete.discrete_model import MultinomialResults
from statsmodels.miscmodels.ordinal_model import OrderedModel, OrderedResults
from statsmodels.regression.quantile_regression import QuantReg, QuantRegResults

from .cache import exact_quantiles
from .clean_dataset import PART_COLUMN, PARTS
from .column_types import MANY_LEVELS
from .intervals import unit_resampled_interval
from .records import LineageEntry, Sample
from .refusals import Refused, refuse
from .segments import error_measures_of
from .streamed_fits import StreamedFit, glm_fit, ols_fit, sample_for_fit

# Every row here is run for every Target its type allows.
TIER = "always run"
# The step a Lineage entry of pooled levels names.
STEP = "models"
# The Target types the models read (ticket 03's type names): numbers, whole-number counts,
# yes/no, categories and ordered categories.
TARGET_TYPES = ("numeric", "integer", "boolean", "categorical", "ordinal")
NUMBER_TYPES = ("numeric", "integer")
CLASS_TYPES = ("categorical", "ordinal")
# Each part's code in the Split's part column, in the order of PARTS.
TRAINING, VALIDATION, CONFIRMATION = 0, 1, 2
# A category's level with fewer complete Training rows than this is pooled into one level for
# the models: its coefficient would be too loose to read, and a Logit could split on it alone.
RARE_LEVEL_ROWS = 100
# A category keeps at most this many levels, its largest; the Run plan warns past the same.
MOST_LEVELS = MANY_LEVELS
POOLED_LEVEL = "Other"
# The most classes a multinomial Logit is fitted for (v1-09: "up to about six").
MOST_CLASSES = 6
# The shallow tree: how deep it grows, and the fewest rows a leaf holds, at least
# TREE_LEAF_ROWS and TREE_LEAF_SHARE of the rows it is fitted on.
TREE_DEPTH = 3
TREE_LEAF_ROWS = 100
TREE_LEAF_SHARE = 0.01
# The most iterations a sampled statsmodels fit takes before the library warns it unsettled.
MOST_ITERATIONS = 500
# How many rows are predicted at once, so predicting any number of rows holds a few columns.
PREDICT_ROWS = 100_000
# The equal-count bins of a calibration curve.
CALIBRATION_BINS = 10
# The share a 95% interval covers, for a sampled fit's coefficients.
CONFIDENCE = 0.95
COEFFICIENT_COLUMNS = ("class", "term", "coefficient", "standard_error", "p_value",
                       "interval_low", "interval_high")
# The library warnings a fit reports to the person; others (a library's notice that an
# argument will change) are passed on as warnings to the developer.
DEVELOPER_WARNINGS = (DeprecationWarning, FutureWarning)


@dataclass(kw_only=True)
class ModelRows:
    """The rows every model of one Target reads, made once by `model_rows_of` so every model
    on every list of Predictors is fitted and scored on the same rows.

    `values` is each row's Target as a number: the measure itself, or its class's position
    in `classes` (for yes/no, "no" then "yes"), NaN where missing. `predictors` holds each
    Predictor of every list in `predictor_sets`, row for row: a measure as it is, a category
    as its codes into `levels`, after pooling. `part` is each row's part of the Split (0
    Training, 1 Validation, 2 Confirmation), or -1 for a row missing the Target, a Predictor
    or its Unit, which no model reads; `counts` says how many each part left out. `units` is
    each row's Unit as a code, or None when there is no Unit key (each row is then its own
    Unit). `pooled` lists each level pooled, and `sample` is the stated sample of the complete
    Training rows the sampled fits read. `confirmation_openings` counts the times
    `confirmation_scores_of` opened the Confirmation part, which the Report states and warns
    past one (v1-13)."""

    target: str
    target_type: str
    values: np.ndarray
    classes: list[str]
    predictor_sets: dict[str, list[str]]
    predictors: dict[str, np.ndarray]
    levels: dict[str, list[str]]
    part: np.ndarray
    units: np.ndarray | None
    counts: pd.DataFrame
    pooled: pd.DataFrame
    sample: Sample
    seed: int
    confirmation_openings: int = 0


@dataclass(kw_only=True)
class FittedModel:
    """One model fitted on the Training part. `name` is its row's name and its list of
    Predictors, such as "ols (full)". `sample` is the stated sample it was fitted on, or None
    when it streamed through every complete Training row; `rows_used` counts the rows it read.
    `coefficients` is an explanatory model's table (one row per class and term, with its
    standard error, p-value and 95% interval); `tree` is the shallow tree's table of nodes,
    and `split_pairs` the pairs of columns it splits on one below the other. `estimator` is
    what its row's predict function reads."""

    name: str
    row: str
    predictor_set: str
    predictors: list[str]
    sample: Sample | None
    rows_used: int
    estimator: (StreamedFit | np.ndarray | MultinomialResults | OrderedResults
                | QuantRegResults | HistGradientBoostingRegressor
                | HistGradientBoostingClassifier | _ShallowTree)
    coefficients: pd.DataFrame | None = None
    tree: pd.DataFrame | None = None
    split_pairs: list[tuple[str, str]] = field(default_factory=list)


@dataclass(kw_only=True)
class ModelFits:
    """What `fitted_models_of` gives: each model fitted, and a warning for each that failed or
    that its library warned about, each with a proposed alternative."""

    fits: list[FittedModel]
    warnings: list[str]


@dataclass(kw_only=True)
class ModelScores:
    """Models scored on one part of the Split (`part`, "validation" or "confirmation"):
    `table` has one row per model (per model and class, for a Target of several classes), each
    measure with its 95% interval as `<measure>`, `<measure>_low` and `<measure>_high`;
    `predictions` holds each model's predictions for the rows at `positions`, for the
    Segments' tables; `calibration` each chance model's calibration curve."""

    part: str
    table: pd.DataFrame
    positions: np.ndarray
    predictions: dict[str, np.ndarray]
    calibration: dict[str, pd.DataFrame]


@dataclass(frozen=True, kw_only=True)
class ModelRow:
    """One row of the models table: the model's `name`, as the Run file and a Report name it;
    `title`, the words a sentence uses; its `fit` function, which takes the rows and the name
    of a list of Predictors and returns the fitted model; its `predict` function, which takes
    the fitted model, the rows and the row positions to predict, and returns a value or a
    chance of yes for each row, or each class's chance as a row of columns; the
    `target_types` it applies to; its `tier`; its Statistics guide entry's file name in
    docs/guide/, without `.md`; and `alternative`, what its warning proposes instead when it
    fails or its library warns."""

    name: str
    title: str
    fit: Callable[[ModelRows, str], FittedModel]
    predict: Callable[[FittedModel, ModelRows, np.ndarray], np.ndarray]
    target_types: tuple[str, ...]
    tier: str
    guide_entry: str
    alternative: str


# --- The rows a model reads -------------------------------------------------------------------


def model_rows_of(columns: Mapping[str, pd.Series], target: str, target_type: str,
                  predictor_sets: dict[str, list[str]], *, unit_key: str | None = None,
                  seed: int) -> ModelRows:
    """The rows the models of `target` read, from a Clean dataset's `columns` as
    `clean_dataset.open_clean_dataset` gives them, its part column among them.

    `target_type` is the Target's type ("numeric", "integer", "boolean", "categorical" or
    "ordinal"); `predictor_sets` names each list of Predictors, such as
    `{"full": [...], "pruned": [...]}`; `unit_key` is the Unit key's column, whose Units the
    scores' intervals resample. Only complete rows are read: a row missing the Target, any
    Predictor of any list, or its Unit is left out of every model, and counted. A category's
    levels with fewer than `RARE_LEVEL_ROWS` complete Training rows, or beyond its
    `MOST_LEVELS` largest, are pooled into one level, "Other", for the models alone."""
    _check_model_request(columns, target, target_type, predictor_sets, unit_key)
    names = _every_predictor_of(predictor_sets)
    values, classes = _target_numbers_of(columns[target], target_type)
    complete = ~np.isnan(values)
    for name in names:
        complete &= ~_missing_rows_of(columns[name])
    units = None
    if unit_key is not None:
        units = _codes_of(columns[unit_key])
        complete &= units >= 0
    part_codes = np.asarray(columns[PART_COLUMN].array.codes)
    part = np.where(complete, part_codes, -1).astype(np.int8)
    training = part == TRAINING
    _check_training_rows(int(training.sum()), target)
    predictors, levels, pooled = _pooled_predictors_of(columns, names, training)
    return ModelRows(target=target, target_type=target_type, values=values, classes=classes,
                     predictor_sets=predictor_sets, predictors=predictors, levels=levels,
                     part=part, units=units, counts=_counts_of(part_codes, complete),
                     pooled=pooled, sample=sample_for_fit(int(training.sum()), seed),
                     seed=seed)


def _check_model_request(columns: Mapping[str, pd.Series], target: str, target_type: str,
                         predictor_sets: dict[str, list[str]], unit_key: str | None) -> None:
    """Refuse a Target type the models don't read, a column that isn't there, an empty list
    of Predictors, or the Target offered as its own Predictor."""
    _check_target_type(target_type)
    named = [target, PART_COLUMN, *_every_predictor_of(predictor_sets)]
    if unit_key is not None:
        named.append(unit_key)
    for name in named:
        if name not in columns:
            refuse(f"The models read the column {name!r}, which the Clean dataset doesn't "
                   "have. Check the Run file's Target, Predictors and Unit key.")
    for set_name, predictors in predictor_sets.items():
        if not predictors:
            refuse(f"The list of Predictors {set_name!r} is empty, and each list needs at "
                   "least one Predictor.")
        if target in predictors:
            refuse(f"The list of Predictors {set_name!r} holds the Target itself, "
                   f"{target!r}, which can't explain itself. Take it out of the list.")


def _check_target_type(target_type: str) -> None:
    """Refuse a Target type no model reads, such as a date."""
    if target_type not in TARGET_TYPES:
        refuse(f"The models read a Target typed as one of {', '.join(TARGET_TYPES)} (a "
               f"decimal or whole number, yes/no, a category or an ordered category), and "
               f"this Target's type is {target_type!r}. A date isn't modelled as a Target: use "
               "the columns prepare makes from it, such as its day of the week.")


def _check_training_rows(training_rows: int, target: str) -> None:
    """Refuse when no complete row is left in the Training part."""
    if training_rows == 0:
        refuse(f"No row of the Training part has {target!r} and every Predictor present, so "
               "no model can be fitted. Offer Predictors with fewer missing values.")


def _every_predictor_of(predictor_sets: dict[str, list[str]]) -> list[str]:
    """Every Predictor named in any list, once each, in the order first named."""
    names = []
    for predictors in predictor_sets.values():
        for name in predictors:
            if name not in names:
                names.append(name)
    return names


def _target_numbers_of(series: pd.Series, target_type: str) -> tuple[np.ndarray, list[str]]:
    """Each row's Target as a number, NaN where missing, and its classes: a measure as it is,
    with no classes; a coded Target as each row's class position, refused when its column
    isn't coded as its type says."""
    is_coded = isinstance(series.dtype, pd.CategoricalDtype)
    if target_type in NUMBER_TYPES and not is_coded:
        return np.asarray(series.to_numpy(), dtype=np.float64), []
    categories = []
    if is_coded:
        categories = list(series.dtype.categories)
    if target_type == "boolean" and categories == [False, True]:
        return _class_numbers_of(series), ["no", "yes"]
    if target_type in CLASS_TYPES and is_coded and categories != [False, True]:
        return _class_numbers_of(series), [str(level) for level in categories]
    kinds = {"numeric": "a number", "integer": "a whole number", "boolean": "a yes/no column",
             "categorical": "a category", "ordinal": "an ordered category"}
    refuse(f"The Target {series.name!r} was named as {kinds[target_type]}, but its column "
           f"isn't {kinds[target_type]} (it is stored as {series.dtype}). Check the Target's "
           "type in the Clean dataset.")


def _class_numbers_of(series: pd.Series) -> np.ndarray:
    """A coded column's codes as numbers, NaN where missing."""
    codes = np.asarray(series.array.codes)
    return np.where(codes >= 0, codes, np.nan)


def _missing_rows_of(series: pd.Series) -> np.ndarray:
    """Which rows of a Predictor are missing: NaN in a measure, -1 in a category's codes.
    Refused for a date or text, which no model reads as it is."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        return np.asarray(series.array.codes) < 0
    if pd.api.types.is_float_dtype(series.dtype):
        return np.isnan(series.to_numpy())
    refuse(f"The Predictor {series.name!r} is stored as {series.dtype}, which no model reads. "
           "A date is read through the columns prepare makes from it, such as its day of the "
           "week or its days since the first date.")


def _codes_of(series: pd.Series) -> np.ndarray:
    """A Unit key's values as codes, -1 where missing."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        return np.asarray(series.array.codes)
    return pd.factorize(series)[0]


def _counts_of(part_codes: np.ndarray, complete: np.ndarray) -> pd.DataFrame:
    """Each part's rows, its complete rows, and the rows left out for a missing value."""
    rows = np.bincount(part_codes, minlength=len(PARTS))
    kept = np.bincount(part_codes[complete], minlength=len(PARTS))
    return pd.DataFrame({"part": PARTS, "rows": rows, "complete": kept,
                         "left_out": rows - kept})


def _pooled_predictors_of(columns: Mapping[str, pd.Series], names: list[str],
                          training: np.ndarray) -> tuple[dict[str, np.ndarray],
                                                         dict[str, list[str]], pd.DataFrame]:
    """Each Predictor's values as the models read them, each category's levels after
    pooling, and a table of each level pooled with its complete Training rows."""
    predictors = {}
    levels = {}
    pooled = []
    for name in names:
        series = columns[name]
        if not isinstance(series.dtype, pd.CategoricalDtype):
            predictors[name] = series.to_numpy()
            continue
        codes = np.asarray(series.array.codes)
        level_names = [str(level) for level in series.dtype.categories]
        counts = np.bincount(codes[training & (codes >= 0)], minlength=len(level_names))
        kept = _kept_codes_of(counts)
        levels[name] = [level_names[code] for code in kept]
        if len(kept) == len(level_names):
            predictors[name] = codes
            continue
        levels[name].append(_pooled_level_name(levels[name]))
        predictors[name] = _codes_after_pooling(codes, kept, len(level_names))
        pooled += [{"predictor": name, "level": level_names[code],
                    "training_rows": int(counts[code])}
                   for code in range(len(level_names)) if code not in set(kept)]
    return predictors, levels, pd.DataFrame(pooled,
                                            columns=["predictor", "level", "training_rows"])


def _kept_codes_of(counts: np.ndarray) -> list[int]:
    """The codes of the levels a category keeps, in code order: those with at least
    RARE_LEVEL_ROWS complete Training rows, and among them its MOST_LEVELS largest."""
    largest_first = np.argsort(-counts, kind="stable")[:MOST_LEVELS]
    return sorted(int(code) for code in largest_first if counts[code] >= RARE_LEVEL_ROWS)


def _pooled_level_name(kept_levels: list[str]) -> str:
    """The name of the pooled level: "Other", or "Other (pooled)" beside a kept "Other"."""
    if POOLED_LEVEL in kept_levels:
        return f"{POOLED_LEVEL} (pooled)"
    return POOLED_LEVEL


def _codes_after_pooling(codes: np.ndarray, kept: list[int], level_count: int) -> np.ndarray:
    """Each row's code among the kept levels, the pooled level last, -1 still missing."""
    mapping = np.full(level_count, len(kept), dtype=np.int16)
    mapping[kept] = np.arange(len(kept), dtype=np.int16)
    return np.where(codes >= 0, mapping[np.maximum(codes, 0)], -1).astype(np.int16)


def pooling_lineage_of(rows: ModelRows, artifact_id: str) -> list[LineageEntry]:
    """A Lineage entry for each Predictor whose rare levels were pooled for the models, citing
    `artifact_id`, the Artifact of `rows.pooled`. Pooling is a rule of the always-run models
    (v1-09, v1-17), not a Proposal, so no Decision accepts it; the Clean dataset keeps every
    level."""
    entries = []
    for name, group in rows.pooled.groupby("predictor", sort=False):
        listed = _listed([str(level) for level in group["level"]])
        reason = (f"For the models only, {len(group)} of {name}'s levels ({listed}) were "
                  f"pooled into one level, {rows.levels[name][-1]!r}: each had fewer than "
                  f"{RARE_LEVEL_ROWS} complete Training rows or lay beyond its {MOST_LEVELS} "
                  "largest. The Clean dataset keeps every level.")
        entries.append(LineageEntry(column=str(name), step=STEP, reason=reason,
                                    raw_columns=[str(name)], artifact_id=artifact_id))
    return entries


def complete_rows_sentence(rows: ModelRows) -> str:
    """What the models read, in a sentence a Report shows beside them: the complete rows of
    the Training and Validation parts, out of each part's rows."""
    counts = rows.counts.set_index("part")
    part_counts = [f"{counts.at[part, 'complete']:,} of {counts.at[part, 'rows']:,} {part} rows"
                   for part in ("training", "validation")]
    return (f"The models read only rows with {rows.target}, every Predictor of every list and "
            f"the Unit key present, so each list's models read the same rows: "
            f"{part_counts[0]} and {part_counts[1]}. The rest were left out, not filled in.")


def _listed(names: list[str]) -> str:
    """Up to five names as a sentence lists them, then how many more."""
    if len(names) > 5:
        return f"{', '.join(names[:5])} and {len(names) - 5} more"
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])} and {names[-1]}"


# --- Fitting ----------------------------------------------------------------------------------


def fitted_models_of(rows: ModelRows) -> ModelFits:
    """Every always-run model the Target's type takes, fitted on each list of Predictors in
    turn. A fit that is refused gives no model and a warning; a fit its library warns about is
    kept with a warning. Each warning proposes what to do instead."""
    fits = []
    fit_warnings = []
    for set_name in rows.predictor_sets:
        for row in rows_for(rows.target_type):
            fit, warnings_of_fit = _fit_with_warnings(row, rows, set_name)
            if fit is not None:
                fits.append(fit)
            fit_warnings += warnings_of_fit
    return ModelFits(fits=fits, warnings=fit_warnings)


def _fit_with_warnings(row: ModelRow, rows: ModelRows,
                       set_name: str) -> tuple[FittedModel | None, list[str]]:
    """One row's fit, or None, with the warnings for the person it gave."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            fit = row.fit(rows, set_name)
        except (Refused, np.linalg.LinAlgError) as failure:
            return None, [_failed_fit_sentence(row, set_name, str(failure))]
    library_warnings = []
    for caught_warning in caught:
        if issubclass(caught_warning.category, DEVELOPER_WARNINGS):
            warnings.warn(caught_warning.message, caught_warning.category, stacklevel=2)
            continue
        sentence = library_warning_sentence(row.name, set_name,
                                            caught_warning.category.__name__)
        if sentence not in library_warnings:
            library_warnings.append(sentence)
    return fit, library_warnings


def _failed_fit_sentence(row: ModelRow, set_name: str, reason: str) -> str:
    """The warning for a model that wasn't fitted, with its proposed alternative."""
    return (f"{row.title} on the {set_name} Predictors wasn't fitted: {reason} Proposed "
            f"instead: {row.alternative}")


def library_warning_sentence(row_name: str, set_name: str, warning_name: str) -> str:
    """The warning for a model its library warned about while fitting, such as a fit that
    stopped before it settled, with its proposed alternative."""
    row = model_row(row_name)
    return (f"{row.title} on the {set_name} Predictors was fitted, but its library warned "
            f"({warning_name}) while fitting it, often that the fit stopped before it "
            f"settled, so read its coefficients and scores with care. Proposed instead: "
            f"{row.alternative}")


def model_name_of(row: str, set_name: str) -> str:
    """A fitted model's name: its row's and its list of Predictors', such as "ols (full)"."""
    return f"{row} ({set_name})"


def _training_target_of(rows: ModelRows) -> np.ndarray:
    """The Target with every row outside the complete Training rows missing, so a streamed
    fit reads the Training part alone, every column left where it is."""
    return np.where(rows.part == TRAINING, rows.values, np.nan)


def _sample_positions_of(rows: ModelRows) -> np.ndarray:
    """The row positions of the stated sample of complete Training rows."""
    return np.flatnonzero(rows.part == TRAINING)[rows.sample.rows]


def _levels_in(rows: ModelRows, predictors: list[str]) -> dict[str, list[str]]:
    """The levels of each category among `predictors`."""
    return {name: rows.levels[name] for name in predictors if name in rows.levels}


def _streamed_model(row: str, rows: ModelRows, set_name: str, fit: StreamedFit) -> FittedModel:
    """A streamed fit as a fitted model, its coefficients table from the fit."""
    table = pd.DataFrame({"class": "", "term": fit.terms, "coefficient": fit.coefficients,
                          "standard_error": fit.standard_errors, "p_value": fit.p_values,
                          "interval_low": fit.interval_low,
                          "interval_high": fit.interval_high})
    return FittedModel(name=model_name_of(row, set_name), row=row, predictor_set=set_name,
                       predictors=rows.predictor_sets[set_name], sample=None,
                       rows_used=fit.rows_used, estimator=fit, coefficients=table)


def _sampled_model(row: str, rows: ModelRows, set_name: str,
                   estimator: (MultinomialResults | OrderedResults | QuantRegResults
                               | HistGradientBoostingRegressor
                               | HistGradientBoostingClassifier | _ShallowTree),
                   coefficients: pd.DataFrame | None = None) -> FittedModel:
    """A model fitted on the stated sample of Training rows."""
    return FittedModel(name=model_name_of(row, set_name), row=row, predictor_set=set_name,
                       predictors=rows.predictor_sets[set_name], sample=rows.sample,
                       rows_used=rows.sample.size, estimator=estimator,
                       coefficients=coefficients)


def fit_baseline(rows: ModelRows, set_name: str) -> FittedModel:
    """The baseline every model is measured against: the Training part's median for a number
    Target, which the misses' measures favour, else each class's share of the Training rows,
    a chance that ranks no row above another. It reads no Predictor."""
    training = rows.values[rows.part == TRAINING]
    if rows.target_type in NUMBER_TYPES:
        estimate = np.array(exact_quantiles(training, [0.5]))
    else:
        estimate = np.bincount(training.astype(int), minlength=len(rows.classes)) / len(
            training)
    return FittedModel(name=model_name_of("baseline", set_name), row="baseline",
                       predictor_set=set_name,
                       predictors=[], sample=None, rows_used=len(training), estimator=estimate)


def predict_baseline(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """The baseline's prediction for every row: the median, the chance of yes, or each
    class's chance."""
    estimate = fit.estimator
    if rows.target_type in NUMBER_TYPES:
        return np.full(len(positions), estimate[0])
    if rows.target_type == "boolean":
        return np.full(len(positions), estimate[1])
    return np.tile(estimate, (len(positions), 1))


def fit_ols(rows: ModelRows, set_name: str) -> FittedModel:
    """OLS of a number Target, streamed through every complete Training row, with HC3
    standard errors, which allow the spread to change from row to row."""
    predictors = rows.predictor_sets[set_name]
    fit = ols_fit(_training_target_of(rows), _columns_in(rows, predictors),
                  standard_errors="HC3", levels=_levels_in(rows, predictors))
    return _streamed_model("ols", rows, set_name, fit)


def fit_logit(rows: ModelRows, set_name: str) -> FittedModel:
    """Logit of a yes/no Target, streamed through every complete Training row, with HC0
    standard errors."""
    return _glm_model("logit", "Logit", rows, set_name)


def fit_poisson(rows: ModelRows, set_name: str) -> FittedModel:
    """Poisson regression of a count Target, streamed through every complete Training row,
    with HC0 standard errors, which stay right when the counts spread more than Poisson's."""
    return _glm_model("poisson", "Poisson", rows, set_name)


def _glm_model(row: str, family: str, rows: ModelRows, set_name: str) -> FittedModel:
    """A streamed GLM of `family` on one list of Predictors."""
    predictors = rows.predictor_sets[set_name]
    fit = glm_fit(family, _training_target_of(rows), _columns_in(rows, predictors),
                  standard_errors="HC0", levels=_levels_in(rows, predictors))
    return _streamed_model(row, rows, set_name, fit)


def predict_ols(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """OLS's predicted value."""
    return _design_of(rows, fit.predictors, positions) @ fit.estimator.coefficients


def predict_logit(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """Logit's chance of yes, through the inverse of the log-odds."""
    return special.expit(_design_of(rows, fit.predictors, positions)
                         @ fit.estimator.coefficients)


def predict_poisson(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """Poisson regression's expected count, through the inverse of the log."""
    return np.exp(_design_of(rows, fit.predictors, positions) @ fit.estimator.coefficients)


def fit_multinomial_logit(rows: ModelRows, set_name: str) -> FittedModel:
    """The multinomial Logit of a Target of up to MOST_CLASSES classes, on the stated sample:
    each class's coefficients against the first class's."""
    if len(rows.classes) > MOST_CLASSES:
        refuse(f"The Target has {len(rows.classes)} classes, more than the {MOST_CLASSES} a "
               "multinomial Logit is fitted for, where its coefficients grow too many to "
               "read.")
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    target = _class_codes_of(rows, positions)
    results = sm.MNLogit(target, _design_of(rows, predictors, positions)).fit(
        disp=False, maxiter=MOST_ITERATIONS)
    terms = _terms_of(rows, predictors)
    reach = stats.norm.ppf(0.5 + CONFIDENCE / 2) * results.bse.T.ravel()
    params = results.params.T.ravel()
    table = pd.DataFrame({"class": np.repeat(rows.classes[1:], len(terms)),
                          "term": terms * (len(rows.classes) - 1), "coefficient": params,
                          "standard_error": results.bse.T.ravel(),
                          "p_value": results.pvalues.T.ravel(),
                          "interval_low": params - reach, "interval_high": params + reach})
    return _sampled_model("multinomial_logit", rows, set_name, results, table)


def predict_multinomial_logit(fit: FittedModel, rows: ModelRows,
                              positions: np.ndarray) -> np.ndarray:
    """Each class's chance from the multinomial Logit."""
    return fit.estimator.predict(_design_of(rows, fit.predictors, positions))


def fit_ordered_logit(rows: ModelRows, set_name: str) -> FittedModel:
    """The ordered Logit of an ordered Target, on the stated sample, with no constant: its
    cut points between levels take the constant's place."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    target = _class_codes_of(rows, positions)
    design = _design_of(rows, predictors, positions, constant=False)
    results = OrderedModel(target, design, distr="logit").fit(
        method="bfgs", disp=False, maxiter=MOST_ITERATIONS)
    terms = _terms_of(rows, predictors)[1:]
    return _sampled_model("ordered_logit", rows, set_name, results,
                          _statsmodels_table(results, terms))


def predict_ordered_logit(fit: FittedModel, rows: ModelRows,
                          positions: np.ndarray) -> np.ndarray:
    """Each level's chance from the ordered Logit."""
    design = _design_of(rows, fit.predictors, positions, constant=False)
    return fit.estimator.model.predict(fit.estimator.params, exog=design)


def fit_quantile_median(rows: ModelRows, set_name: str) -> FittedModel:
    """Quantile regression at the median, on the stated sample."""
    return _quantile_model("quantile_median", 0.5, rows, set_name)


def fit_quantile_p90(rows: ModelRows, set_name: str) -> FittedModel:
    """Quantile regression at the 90th percentile, on the stated sample."""
    return _quantile_model("quantile_p90", 0.9, rows, set_name)


def _quantile_model(row: str, quantile: float, rows: ModelRows, set_name: str) -> FittedModel:
    """Quantile regression of a number Target at `quantile`, on the stated sample."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    results = QuantReg(rows.values[positions], _design_of(rows, predictors, positions)).fit(
        q=quantile)
    return _sampled_model(row, rows, set_name, results,
                          _statsmodels_table(results, _terms_of(rows, predictors)))


def predict_quantile(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """A quantile regression's predicted median or 90th percentile."""
    return _design_of(rows, fit.predictors, positions) @ fit.estimator.params


def _statsmodels_table(results: OrderedResults | QuantRegResults,
                       terms: list[str]) -> pd.DataFrame:
    """A sampled statsmodels fit's coefficients table, the first `len(terms)` parameters."""
    count = len(terms)
    interval = np.asarray(results.conf_int(alpha=1 - CONFIDENCE))[:count]
    return pd.DataFrame({"class": "", "term": terms,
                         "coefficient": np.asarray(results.params)[:count],
                         "standard_error": np.asarray(results.bse)[:count],
                         "p_value": np.asarray(results.pvalues)[:count],
                         "interval_low": interval[:, 0], "interval_high": interval[:, 1]})


def _class_codes_of(rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """The sample's Target classes as codes, refused when a class has no row in the sample,
    since the model would then give it no chance at all."""
    target = rows.values[positions].astype(int)
    missing = [rows.classes[code] for code in range(len(rows.classes))
               if code not in set(np.unique(target).tolist())]
    if missing:
        refuse(f"The Target's class {missing[0]!r} has no row among the Training rows "
               "sampled, so the model can't give it a chance.")
    return target


def fit_gradient_boosting(rows: ModelRows, set_name: str) -> FittedModel:
    """Gradient boosting (scikit-learn's HistGradientBoosting) on the stated sample: on the
    absolute error for a number Target, so it predicts the middle the misses are measured
    from; on the Poisson loss for a count; a classifier otherwise. Categories are read as
    categories."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    categories = [name in rows.levels for name in predictors]
    if not any(categories):
        categories = None
    if rows.target_type == "numeric":
        model = HistGradientBoostingRegressor(loss="absolute_error",
                                              categorical_features=categories,
                                              random_state=rows.seed)
    elif rows.target_type == "integer":
        model = HistGradientBoostingRegressor(loss="poisson", categorical_features=categories,
                                              random_state=rows.seed)
    else:
        model = HistGradientBoostingClassifier(categorical_features=categories,
                                               random_state=rows.seed)
    model.fit(_matrix_of(rows, predictors, positions, {}), rows.values[positions])
    return _sampled_model("gradient_boosting", rows, set_name, model)


def predict_gradient_boosting(fit: FittedModel, rows: ModelRows,
                              positions: np.ndarray) -> np.ndarray:
    """Gradient boosting's value, or its chances."""
    return _predicted_by(fit.estimator, rows, _matrix_of(rows, fit.predictors, positions, {}))


@dataclass(kw_only=True)
class _ShallowTree:
    """The shallow tree and, for each category, each level's rank, the order its levels are
    split in."""

    tree: DecisionTreeRegressor | DecisionTreeClassifier
    ranks: dict[str, np.ndarray]


def fit_shallow_tree(rows: ModelRows, set_name: str) -> FittedModel:
    """A tree of at most TREE_DEPTH levels on the stated sample, each leaf holding at least
    TREE_LEAF_ROWS rows and TREE_LEAF_SHARE of them, so it reads as a few rules. A category's
    levels are put in order of the Target's mean among them (Breiman's order, which finds the
    best split of a category in one pass), so a split sends a set of levels one way. The pairs
    of columns it splits on, one below the other, are combination candidates."""
    predictors = rows.predictor_sets[set_name]
    positions = _sample_positions_of(rows)
    target = rows.values[positions]
    ranks = {name: _level_ranks_of(rows.predictors[name][positions], target,
                                   len(rows.levels[name]), rows.target_type)
             for name in predictors if name in rows.levels}
    leaf_rows = max(TREE_LEAF_ROWS, math.ceil(TREE_LEAF_SHARE * len(positions)))
    if rows.target_type in NUMBER_TYPES:
        tree = DecisionTreeRegressor(max_depth=TREE_DEPTH, min_samples_leaf=leaf_rows,
                                     random_state=rows.seed)
    else:
        tree = DecisionTreeClassifier(max_depth=TREE_DEPTH, min_samples_leaf=leaf_rows,
                                      random_state=rows.seed)
    tree.fit(_matrix_of(rows, predictors, positions, ranks), target)
    fit = _sampled_model("shallow_tree", rows, set_name, _ShallowTree(tree=tree, ranks=ranks))
    fit.tree = _tree_table_of(tree, predictors, rows, ranks)
    fit.split_pairs = _split_pairs_of(tree, predictors)
    return fit


def predict_shallow_tree(fit: FittedModel, rows: ModelRows,
                         positions: np.ndarray) -> np.ndarray:
    """The shallow tree's value, or its chances."""
    matrix = _matrix_of(rows, fit.predictors, positions, fit.estimator.ranks)
    return _predicted_by(fit.estimator.tree, rows, matrix)


def _level_ranks_of(codes: np.ndarray, target: np.ndarray, level_count: int,
                    target_type: str) -> np.ndarray:
    """Each level's rank by the Target's mean among its rows (for a Target of several
    unordered classes, by the share of its most common class), a level with no row last."""
    if target_type == "categorical":
        common = np.bincount(target.astype(int)).argmax()
        target = (target == common).astype(float)
    sums = np.bincount(codes, weights=target, minlength=level_count)
    counts = np.bincount(codes, minlength=level_count)
    means = np.full(level_count, np.inf)
    np.divide(sums, counts, out=means, where=counts > 0)
    return np.argsort(np.argsort(means, kind="stable"), kind="stable").astype(float)


def _tree_table_of(tree: DecisionTreeRegressor | DecisionTreeClassifier, predictors: list[str],
                   rows: ModelRows, ranks: dict[str, np.ndarray]) -> pd.DataFrame:
    """One row per node of the tree, in its own order: its depth, the rule that sends rows to
    its left child ("" for a leaf), its rows and what it predicts."""
    nodes = tree.tree_
    depths = np.zeros(nodes.node_count, dtype=int)
    table = []
    for node in range(nodes.node_count):
        rule = ""
        if nodes.children_left[node] >= 0:
            for child in (nodes.children_left[node], nodes.children_right[node]):
                depths[child] = depths[node] + 1
            rule = _rule_of(predictors[nodes.feature[node]], nodes.threshold[node], rows, ranks)
        table.append({"node": node, "depth": int(depths[node]), "split": rule,
                      "rows": int(nodes.n_node_samples[node]),
                      "prediction": _node_prediction_of(nodes.value[node][0], rows)})
    return pd.DataFrame(table)


def _rule_of(name: str, threshold: float, rows: ModelRows,
             ranks: dict[str, np.ndarray]) -> str:
    """The rule that sends a node's rows left: "staff ≤ 8.5", or "site in {harbour, quay}"."""
    if name not in ranks:
        return f"{name} ≤ {threshold:.4g}"
    left = [level for level, rank in zip(rows.levels[name], ranks[name], strict=True)
            if rank <= threshold]
    return f"{name} in {{{', '.join(left)}}}"


def _node_prediction_of(value: np.ndarray, rows: ModelRows) -> str:
    """What a node predicts: its value, or its most likely class and that class's share."""
    if rows.target_type in NUMBER_TYPES:
        return f"{value[0]:.4g}"
    shares = value / value.sum()
    likeliest = int(np.argmax(shares))
    return f"{rows.classes[likeliest]} ({shares[likeliest]:.0%})"


def _split_pairs_of(tree: DecisionTreeRegressor | DecisionTreeClassifier,
                    predictors: list[str]) -> list[tuple[str, str]]:
    """Each pair of different columns the tree splits on with one split directly below the
    other, in name order, once each: candidates for a combination Predictor (v1-17 Q85)."""
    nodes = tree.tree_
    pairs = set()
    for node in range(nodes.node_count):
        if nodes.children_left[node] < 0:
            continue
        for child in (nodes.children_left[node], nodes.children_right[node]):
            if nodes.children_left[child] >= 0:
                pair = sorted({predictors[nodes.feature[node]],
                               predictors[nodes.feature[child]]})
                pairs.add(tuple(pair))
    return sorted(pair for pair in pairs if len(pair) == 2)


def _predicted_by(estimator: (HistGradientBoostingRegressor | HistGradientBoostingClassifier
                              | DecisionTreeRegressor | DecisionTreeClassifier),
                  rows: ModelRows, matrix: np.ndarray) -> np.ndarray:
    """A scikit-learn model's prediction: the value for a number Target; else each class's
    chance, a class missing from what it was fitted on given none, and for yes/no the chance
    of yes alone."""
    if rows.target_type in NUMBER_TYPES:
        return estimator.predict(matrix)
    chances = np.zeros((len(matrix), len(rows.classes)))
    chances[:, estimator.classes_.astype(int)] = estimator.predict_proba(matrix)
    if rows.target_type == "boolean":
        return chances[:, 1]
    return chances


def _columns_in(rows: ModelRows, predictors: list[str]) -> dict[str, np.ndarray]:
    """The Predictors' columns, every row, as a streamed fit reads them."""
    return {name: rows.predictors[name] for name in predictors}


def _terms_of(rows: ModelRows, predictors: list[str]) -> list[str]:
    """A design's terms: the constant, then each Predictor, a category as one term for each
    of its levels but the first, named "<column>=<level>", as `streamed_fits` names them."""
    terms = ["constant"]
    for name in predictors:
        if name in rows.levels:
            terms += [f"{name}={level}" for level in rows.levels[name][1:]]
        else:
            terms.append(name)
    return terms


def _design_of(rows: ModelRows, predictors: list[str], positions: np.ndarray,
               constant: bool = True) -> np.ndarray:
    """The design at `positions`, its columns in `_terms_of`'s order, the constant left out
    when `constant` is False."""
    columns = []
    if constant:
        columns.append(np.ones(len(positions)))
    for name in predictors:
        values = rows.predictors[name][positions]
        if name in rows.levels:
            columns += [(values == code).astype(np.float64)
                        for code in range(1, len(rows.levels[name]))]
        else:
            columns.append(np.asarray(values, dtype=np.float64))
    return np.column_stack(columns)


def _matrix_of(rows: ModelRows, predictors: list[str], positions: np.ndarray,
               ranks: dict[str, np.ndarray]) -> np.ndarray:
    """The Predictors at `positions` as scikit-learn reads them: one column each, a measure as
    it is, a category as its code, or as its level's rank where `ranks` gives one."""
    columns = []
    for name in predictors:
        values = rows.predictors[name][positions]
        if name in ranks:
            values = ranks[name][values]
        columns.append(np.asarray(values, dtype=np.float64))
    return np.column_stack(columns)


def predictions_of(fit: FittedModel, rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """A fitted model's predictions for the rows at `positions`, PREDICT_ROWS at a time: a
    value or a chance of yes for each row, or a row of each class's chance."""
    row = model_row(fit.row)
    parts = [row.predict(fit, rows, positions[start:start + PREDICT_ROWS])
             for start in range(0, len(positions), PREDICT_ROWS)]
    return np.concatenate(parts)


# --- Scores -----------------------------------------------------------------------------------


def validation_scores_of(fits: list[FittedModel], rows: ModelRows, seed: int) -> ModelScores:
    """Each model scored on the complete rows of the Validation part, which models are
    judged on, the baseline among them: a Segment's error measures over every Validation row
    (`segments.error_measures_of`) and the skill against the baseline, each with a 95%
    interval resampling whole Units, seeded by `seed`."""
    return _scores_of(fits, rows, VALIDATION, seed)


def confirmation_scores_of(fits: list[FittedModel], chosen: list[str], rows: ModelRows,
                           seed: int) -> ModelScores:
    """The `chosen` models, by name (the best overall and the best in each Segment, from
    `segments.best_models_of`), scored together, once, on the complete rows of the
    Confirmation part, with the baseline for their skill. The one function that reads the
    Confirmation part: a model is never praised on the data it was chosen on (v1-13). Each
    call counts one opening in `rows.confirmation_openings`."""
    by_name = {fit.name: fit for fit in fits}
    for name in chosen:
        if name not in by_name:
            refuse(f"The model {name!r} wasn't fitted, so it can't be confirmed. Confirm one "
                   f"of the models fitted: {', '.join(by_name)}.")
    scored = [_baseline_in(fits)]
    for name in chosen:
        if by_name[name] not in scored:
            scored.append(by_name[name])
    rows.confirmation_openings += 1
    return _scores_of(scored, rows, CONFIRMATION, seed)


def _baseline_in(fits: list[FittedModel]) -> FittedModel:
    """The baseline among `fits`, refused when there is none to measure skill against."""
    for fit in fits:
        if fit.row == "baseline":
            return fit
    refuse("The models scored hold no baseline, and every model's skill is measured against "
           "it. Score them with the baseline fitted beside them.")


def _scores_of(fits: list[FittedModel], rows: ModelRows, part: int, seed: int) -> ModelScores:
    """`fits` scored on the complete rows of one part of the Split."""
    positions = np.flatnonzero(rows.part == part)
    if len(positions) == 0:
        refuse(f"The {PARTS[part]} part has no complete row to score the models on.")
    actual = rows.values[positions]
    units = positions
    if rows.units is not None:
        units = rows.units[positions]
    baseline = predictions_of(_baseline_in(fits), rows, positions)
    table = []
    predictions = {}
    calibration = {}
    for fit in fits:
        predicted = predictions_of(fit, rows, positions)
        predictions[fit.name] = predicted
        for class_name, actual_here, predicted_here, baseline_here in _scored_columns_of(
                rows, actual, predicted, baseline):
            measured = _measures_of(fit, rows, actual_here, predicted_here, baseline_here,
                                    units, seed)
            table.append({"model": fit.name, "row": fit.row, "predictor_set": fit.predictor_set,
                          "class": class_name, "rows": len(positions),
                          "units": len(np.unique(units))} | measured)
            if rows.target_type not in NUMBER_TYPES:
                calibration[_curve_name(fit.name, class_name)] = calibration_curve_of(
                    actual_here, predicted_here)
    return ModelScores(part=PARTS[part], table=pd.DataFrame(table), positions=positions,
                       predictions=predictions, calibration=calibration)


def _scored_columns_of(rows: ModelRows, actual: np.ndarray, predicted: np.ndarray,
                       baseline: np.ndarray) -> list[tuple[str, np.ndarray, np.ndarray,
                                                           np.ndarray]]:
    """What is scored, as (class, actual, predicted, baseline): the whole Target once, or
    for a Target of several classes each class against the rest, as a yes/no Target."""
    if rows.target_type not in CLASS_TYPES:
        return [("", actual, predicted, baseline)]
    return [(name, (actual == code).astype(np.float64), predicted[:, code], baseline[:, code])
            for code, name in enumerate(rows.classes)]


def _curve_name(model: str, class_name: str) -> str:
    """A calibration curve's name: the model's, and the class's when there are several."""
    if class_name == "":
        return model
    return f"{model}: {class_name}"


def _measures_of(fit: FittedModel, rows: ModelRows, actual: np.ndarray, predicted: np.ndarray,
                 baseline: np.ndarray, units: np.ndarray, seed: int) -> dict[str, float]:
    """One model's measures, each with its interval: the Segment measures, the skill against
    the baseline, and for a quantile regression the share of rows at or below it."""
    is_number = rows.target_type in NUMBER_TYPES
    measures = error_measures_of(actual, predicted, units, seed, yes_no=not is_number)
    measures["skill_against_baseline"] = skill_against_baseline_of(
        actual, predicted, baseline, units, seed, chances=not is_number)
    if is_number:
        measures["share_at_or_below"] = (math.nan, math.nan, math.nan)
    if fit.row in ("quantile_median", "quantile_p90"):
        measures["share_at_or_below"] = _with_interval(
            np.column_stack([actual, predicted]), units, seed, _share_at_or_below)
    flat = {}
    for name, (estimate, low, high) in measures.items():
        flat |= {name: estimate, f"{name}_low": low, f"{name}_high": high}
    return flat


def skill_against_baseline_of(actual: np.ndarray, predicted: np.ndarray, baseline: np.ndarray,
                              units: np.ndarray, seed: int, *,
                              chances: bool) -> tuple[float, float, float]:
    """How much of the baseline's miss a model takes away, with its 95% interval resampling
    whole Units: 1 less the model's summed misses over the baseline's on the same rows. For a
    number Target a miss is its distance from the actual value; for chances (`chances`) it is
    the squared distance, the Brier score, so this is the Brier skill score. 0 is no better
    than the baseline, 1 is no miss at all, below 0 worse than the baseline."""
    statistic = _absolute_skill_of
    if chances:
        statistic = _brier_skill_of
    return _with_interval(np.column_stack([actual, predicted, baseline]), units, seed,
                          statistic)


def _with_interval(values: np.ndarray, units: np.ndarray, seed: int,
                   statistic: Callable[[np.ndarray], float]) -> tuple[float, float, float]:
    """A statistic's estimate and its interval resampling whole Units; with one Unit, the
    estimate alone."""
    estimate = statistic(values)
    if len(np.unique(units)) < 2:
        return estimate, math.nan, math.nan
    low, high = unit_resampled_interval(values, units, statistic, seed)
    return estimate, low, high


def _absolute_skill_of(values: np.ndarray) -> float:
    """1 less the summed absolute misses of [actual, model, baseline]'s model over its
    baseline's; NaN where the baseline misses nothing."""
    baseline_misses = np.abs(values[:, 0] - values[:, 2]).sum()
    if baseline_misses == 0:
        return math.nan
    return float(1 - np.abs(values[:, 0] - values[:, 1]).sum() / baseline_misses)


def _brier_skill_of(values: np.ndarray) -> float:
    """1 less the model's summed squared misses of chance over the baseline's; NaN where the
    baseline misses nothing."""
    baseline_misses = np.square(values[:, 0] - values[:, 2]).sum()
    if baseline_misses == 0:
        return math.nan
    return float(1 - np.square(values[:, 0] - values[:, 1]).sum() / baseline_misses)


def _share_at_or_below(values: np.ndarray) -> float:
    """The share of [actual, predicted] rows whose actual value is at or below the
    prediction: near 0.9 for a good 90th-percentile model."""
    return float(np.mean(values[:, 0] <= values[:, 1]))


def calibration_curve_of(actual: np.ndarray, chance: np.ndarray) -> pd.DataFrame:
    """A calibration curve: the rows cut into CALIBRATION_BINS bins of equal rows by their
    predicted chance of yes, and in each its rows, its lowest and highest chance, the mean
    chance (`predicted_share`) and the share that were yes (`actual_share`). A model whose
    chances can be read as they stand has the two shares close in every bin."""
    order = np.argsort(chance, kind="stable")
    table = []
    for number, in_bin in enumerate(np.array_split(order, CALIBRATION_BINS), start=1):
        if len(in_bin) == 0:
            continue
        table.append({"bin": number, "rows": len(in_bin),
                      "chance_low": float(chance[in_bin].min()),
                      "chance_high": float(chance[in_bin].max()),
                      "predicted_share": float(chance[in_bin].mean()),
                      "actual_share": float(actual[in_bin].mean())})
    return pd.DataFrame(table, columns=["bin", "rows", "chance_low", "chance_high",
                                        "predicted_share", "actual_share"])


# --- The table --------------------------------------------------------------------------------


def model_row(name: str) -> ModelRow:
    """The models table's row named `name`."""
    for row in MODELS:
        if row.name == name:
            return row
    refuse(f"There is no model named {name!r}. The models are "
           f"{', '.join(row.name for row in MODELS)}.")


def rows_for(target_type: str) -> list[ModelRow]:
    """The rows a Target of `target_type` takes, in the table's order."""
    _check_target_type(target_type)
    return [row for row in MODELS if target_type in row.target_types]


MODELS = (
    ModelRow(name="baseline", title="The baseline", fit=fit_baseline,
             predict=predict_baseline, target_types=TARGET_TYPES, tier=TIER,
             guide_entry="baseline-model",
             alternative=("check that the Training part holds rows with the Target and "
                          "every Predictor present.")),
    ModelRow(name="ols", title="OLS", fit=fit_ols, predict=predict_ols,
             target_types=("numeric",), tier=TIER, guide_entry="ols-hc3",
             alternative=("if a Predictor repeats others, read the pruned list's OLS, which "
                          "leaves such Predictors out; if one row fixes a coefficient, merge "
                          "that row's level into another; gradient boosting and the shallow "
                          "tree still predict the Target meanwhile.")),
    ModelRow(name="logit", title="Logit", fit=fit_logit, predict=predict_logit,
             target_types=("boolean",), tier=TIER, guide_entry="logit",
             alternative=("merge the level, or leave out the Predictor, that sorts yes from no "
                          "on its own; gradient boosting and the shallow tree still give each "
                          "row's chance of yes meanwhile.")),
    ModelRow(name="multinomial_logit", title="The multinomial Logit",
             fit=fit_multinomial_logit, predict=predict_multinomial_logit,
             target_types=("categorical",), tier=TIER, guide_entry="multinomial-logit",
             alternative=(f"if the Target has more than {MOST_CLASSES} classes, merge them "
                          f"into at most {MOST_CLASSES}; if a class had no row in the sample, "
                          "merge it into a neighbouring class; gradient boosting and the "
                          "shallow tree still give each class's chance meanwhile.")),
    ModelRow(name="ordered_logit", title="The ordered Logit", fit=fit_ordered_logit,
             predict=predict_ordered_logit, target_types=("ordinal",), tier=TIER,
             guide_entry="ordered-logit",
             alternative=("merge neighbouring levels of the Target that hold few rows; "
                          "gradient boosting and the shallow tree still give each level's "
                          "chance meanwhile.")),
    ModelRow(name="poisson", title="Poisson regression", fit=fit_poisson,
             predict=predict_poisson, target_types=("integer",), tier=TIER,
             guide_entry="poisson-regression",
             alternative=("if the Target holds negative or fractional values, set its type "
                          "to numeric so OLS is fitted instead; gradient boosting and the "
                          "shallow tree still predict it meanwhile.")),
    ModelRow(name="gradient_boosting", title="Gradient boosting", fit=fit_gradient_boosting,
             predict=predict_gradient_boosting, target_types=TARGET_TYPES, tier=TIER,
             guide_entry="gradient-boosting",
             alternative="read the explanatory model and the shallow tree, which still run."),
    ModelRow(name="shallow_tree", title="The shallow tree", fit=fit_shallow_tree,
             predict=predict_shallow_tree, target_types=TARGET_TYPES, tier=TIER,
             guide_entry="shallow-tree",
             alternative=("read the explanatory model and gradient boosting, which still run; "
                          "the tree's combination candidates are missing from this run.")),
    ModelRow(name="quantile_median", title="Quantile regression at the median",
             fit=fit_quantile_median, predict=predict_quantile, target_types=NUMBER_TYPES,
             tier=TIER, guide_entry="quantile-regression",
             alternative=("read OLS and gradient boosting, which still predict the Target's "
                          "middle.")),
    ModelRow(name="quantile_p90", title="Quantile regression at the 90th percentile",
             fit=fit_quantile_p90, predict=predict_quantile, target_types=NUMBER_TYPES,
             tier=TIER, guide_entry="quantile-regression",
             alternative=("read the 90th-percentile error of the other models' misses, which "
                          "the Validation scores still give.")),
)
