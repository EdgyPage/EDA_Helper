"""Missing values: where they fall together, and how the Target differs where a Predictor is
missing. prepare and explore call it, and describe shows the same profile.

- `missing_patterns`: the most common patterns of columns missing together, each with its
  rows: "distance_km, late" on 120 rows says 120 rows miss those two columns and no other.
  Each column is read once, as one bit a row, so beside the columns it is given, memory holds
  an eighth of a byte a row for each column, never a copy of them.
- `missing_differences`: for each Predictor with 1% of its rows missing or more, the Target's
  difference between the rows where the Predictor is missing and the rows where it isn't: a
  mean difference for a number Target, a difference in rate, in points, for a yes/no Target.
  Its interval resamples whole Units at the run's level, and its p-value is read from the
  same resamples. Each Predictor is read one at a time, so memory holds one of them whatever
  their number.
- `missing_difference_sentence`: one finding as a sentence about the data, never as a cause:
  "Rows missing price are late 4.1 points more often (2.8 to 5.3) than rows that
  hold a value."

Little's test of whether values are missing completely at random isn't run: none of the
libraries the Toolbox may use has it, and at a million rows it rejects every time, so it would
say nothing a person could use. The Statistics guide's "Missingness and the Target" says so.

The fills a model reads, which leave the Clean dataset as measured:

- `fitted_fill`: a column's fill, worked out on the Training rows only: the mean, median or
  mode for a number, beside its indicator (`indicator_name`, "price_was_missing"), or missing
  as its own level (`MISSING_LEVEL`) for a category.
- `fill_lineage_sentence` and `filled_n_text`: how a filled Predictor's Lineage and a model's
  n say it: "n = 196,400 rows (8,210 with a filled value)", a filled value never counted as
  observed.
- `fill_costs_of` and `fill_proposal_of`: where complete rows would leave out more than 10%
  of the Training part, the median fill, with its indicator, of each number Predictor that
  costs rows, ranked by the rows each costs, as explore's Proposal `fill:<target>`.
- `fill_choices`, `fitted_search_fill` and `compare_fill_choices`: the Search's alternatives
  to dropping rows, fitted on Training and compared on paired Validation rows.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, replace
from functools import partial
from typing import TypeVar

import numpy as np
import pandas as pd

from . import intervals
from .cache import SLICE_ROWS, stated_sample
from .read import free_memory_bytes, rows_per_chunk
from .records import Proposal
from .refusals import refuse
from .suite_transforms import is_number_dtype, numbers_of
from .text import number_text, percent_text
from .wording import count_of, joined_as_list

# The most patterns of columns missing together a table keeps.
MOST_PATTERNS = 10
PATTERN_COLUMNS = ["columns missing", "rows"]
# A Predictor with at least this share of its rows missing has its missingness measured
# against the Target.
MEASURED_SHARE = 0.01
MEAN_DIFFERENCE = "mean difference"
RATE_DIFFERENCE = "difference in rate"
BITS_A_BYTE = 8
# The fill that reads a category's missing values as their own level, and that level's name.
MISSING_LEVEL_FILL = "missing_level"
MISSING_LEVEL = "(missing)"
# The end of the name of the column marking a filled column's missing rows.
INDICATOR_SUFFIX = "_was_missing"
# Past this share of the Training rows left out for a missing value, explore proposes fills.
MOST_DROPPED_SHARE = 0.10
FILL_COST_COLUMNS = ["predictor", "rows"]
# The step whose Proposal fills a Target's missing values, and whose models read the fills.
FILL_STEP = "models"
FILL_PROPOSAL_PREFIX = "fill:"
NUMBER_FILLS = ("mean", "median", "mode")
ITERATIVE_TRAINING_ROWS = 200_000
ValidationPredictions = TypeVar("ValidationPredictions", pd.Series, pd.DataFrame)


@dataclass(frozen=True, kw_only=True)
class MissingDifference:
    """The Target's difference between the rows where a Predictor is missing and the rows
    where it isn't: `measure` is `MEAN_DIFFERENCE`, in the Target's units, or
    `RATE_DIFFERENCE`, in points (percentage points); `interval` resamples whole Units at the
    run's level, `(nan, nan)` where it can't be made; `p_value` is two-sided, from the same
    resamples. `rows_missing` and `rows_present` count the rows holding the Target on each
    side."""

    predictor: str
    target: str
    measure: str
    estimate: float
    interval: tuple[float, float]
    p_value: float
    rows_missing: int
    rows_present: int


def missing_patterns(columns: Mapping[str, pd.Series]) -> pd.DataFrame:
    """The `MOST_PATTERNS` most common patterns of `columns` missing together, most rows
    first, as a table of each pattern's columns (joined by ", ", in the columns' order) and
    its rows. A row is in exactly one pattern, the set of columns it misses; a row missing
    none is in none. Ties keep the pattern whose first missing column comes earlier first.
    Each column is read once, into one bit a row."""
    names = list(columns)
    packed = None
    for position, name in enumerate(names):
        missing = columns[name].isna().to_numpy()
        if packed is None:
            packed = np.zeros((len(missing), -(-len(names) // BITS_A_BYTE)), dtype=np.uint8)
        bit = np.uint8(1 << (BITS_A_BYTE - 1 - position % BITS_A_BYTE))
        packed[missing, position // BITS_A_BYTE] |= bit
    if packed is None:
        return pd.DataFrame(columns=PATTERN_COLUMNS).astype({"rows": np.int64})
    patterns, counts = np.unique(packed[packed.any(axis=1)], axis=0, return_counts=True)
    # np.unique sorts the patterns' bits rising; reversed, a pattern missing an earlier column
    # comes first, and the stable sort by rows keeps that order among ties.
    patterns, counts = patterns[::-1], counts[::-1]
    order = np.argsort(-counts, kind="stable")[:MOST_PATTERNS]
    rows = []
    for index in order:
        missing = np.unpackbits(patterns[index])[:len(names)].astype(bool)
        rows.append((", ".join(name for name, is_missing in zip(names, missing, strict=True)
                               if is_missing), int(counts[index])))
    return pd.DataFrame(rows, columns=PATTERN_COLUMNS).astype({"rows": np.int64})


def unlisted_rows_sentence(patterns: pd.DataFrame, rows_missing: int) -> str:
    """How many of the `rows_missing` rows that miss a value sit in sets past those
    `missing_patterns` listed in `patterns`, as the sentence beside its table, such as "3 more
    rows miss values in rarer sets, past the 10 listed."; "" when every such row is
    listed."""
    unlisted = rows_missing - int(patterns["rows"].sum())
    if unlisted <= 0:
        return ""
    return (f"{number_text(unlisted)} more {'row misses' if unlisted == 1 else 'rows miss'} "
            f"values in rarer sets, past the {MOST_PATTERNS} listed.")


def missing_differences(columns: Mapping[str, pd.Series], target: str, predictors: list[str],
                        row_units: np.ndarray, *, yes_no: bool, seed: int,
                        level: float) -> list[MissingDifference]:
    """For each of `predictors`, in order, with at least `MEASURED_SHARE` of its rows missing,
    `target`'s difference between the rows where it is missing and the rows where it isn't,
    over the rows holding the Target: missing minus present, a mean difference, or, where
    `yes_no`, a difference in rate in points (the Target's codes 0 and 1, as a Clean dataset's
    yes/no column holds False and True). A Predictor missing on none of those rows, or on
    every one, is left out.

    `row_units` holds each row's Unit (the row number where there is no Unit key). The interval
    resamples whole Units at confidence `level`, seeded by `seed`
    (`intervals.unit_resampled_intervals_of`), every Predictor on the same resamples; with
    fewer than 2 Units it is `(nan, nan)`. The p-value is twice the share of resamples on the
    far side of 0, each count raised by 1 so it is never 0 (`_resampled_p_value`), so it falls
    below 1 minus `level` at about the point where the interval leaves 0 out. Each Predictor
    is read one at a time."""
    values = numbers_of(columns[target])
    known = ~np.isnan(values)
    if not known.any():
        return []
    values = values[known]
    row_units = np.asarray(row_units)[known]
    if yes_no:
        values = 100 * values
    unit_codes = intervals.unit_codes_of(row_units)
    unit_count = int(unit_codes.max()) + 1
    sums = np.bincount(unit_codes, weights=values, minlength=unit_count)
    counts = np.bincount(unit_codes, minlength=unit_count).astype(np.float64)
    differences = []
    for predictor in predictors:
        missing_on_any_row = columns[predictor].isna().to_numpy()
        if missing_on_any_row.sum() < MEASURED_SHARE * len(missing_on_any_row):
            continue
        missing = missing_on_any_row[known]
        rows_missing = int(missing.sum())
        if rows_missing in (0, len(missing)):
            continue
        sums_missing = np.bincount(unit_codes[missing], weights=values[missing],
                                   minlength=unit_count)
        counts_missing = np.bincount(unit_codes[missing], minlength=unit_count).astype(
            np.float64)
        estimate, interval, p_value = _difference_with_interval(
            _SidesByUnit(sums_missing=sums_missing, counts_missing=counts_missing,
                         sums_present=sums - sums_missing,
                         counts_present=counts - counts_missing),
            row_units, seed, level)
        differences.append(MissingDifference(
            predictor=predictor, target=target,
            measure=RATE_DIFFERENCE if yes_no else MEAN_DIFFERENCE, estimate=estimate,
            interval=interval, p_value=p_value, rows_missing=rows_missing,
            rows_present=len(missing) - rows_missing))
    return differences


def missing_difference_sentence(difference: MissingDifference, units: str = "") -> str:
    """One finding as a sentence about the data, its size as a positive number in the
    direction it goes and its interval turned with it, each end of one that reaches both ways
    saying its own way ("from 17.7 lower to 15.2 higher"): "Rows missing price are late 4.1
    points more often (2.8 to 5.3) than rows that hold a value." for a difference in rate; "Rows
    missing distance_km have a mean order_value 12.3 dollars higher (8.1 to 16.4) than rows
    that hold a value." for a mean difference, `units` the Target's units, if any. Each is
    followed by "It describes the data, not why price is missing.", with the Predictor's
    name."""
    size = difference.estimate
    low, high = difference.interval
    rate = difference.measure == RATE_DIFFERENCE
    up, down = ("more", "less") if rate else ("higher", "lower")
    between = f"({number_text(low)} to {number_text(high)})"
    if low < 0 < high:
        between = f"(from {number_text(-low)} {down} to {number_text(high)} {up})"
    elif size < 0:
        between = f"({number_text(-high)} to {number_text(-low)})"
    if not (math.isfinite(low) and math.isfinite(high)):
        between = "(no interval could be made)"
    direction = down if size < 0 else up
    opening = f"Rows missing {difference.predictor}"
    if rate:
        finding = (f"{opening} are {difference.target} {number_text(abs(size))} points "
                   f"{direction} often {between}")
    else:
        amount = f"{number_text(abs(size))} {units}".strip()
        finding = f"{opening} have a mean {difference.target} {amount} {direction} {between}"
    return (f"{finding} than rows that hold a value. It describes the data, not why "
            f"{difference.predictor} is missing.")


# --- Fills: a model's missing values given a value, worked out on the Training part only ------


@dataclass(frozen=True, kw_only=True)
class Fill:
    """How a model fills one column's missing values: `how` is "mean", "median" or "mode" for
    a number, worked out on the Training rows, `value` the number it gives; or
    "missing_level" for a category, whose `value` is `MISSING_LEVEL`; or "iterative", which
    works out each filled value separately and leaves `value` empty. `indicator` names the
    column that marks the filled rows, 1 where the value was missing (`indicator_name`), or
    None where no indicator is read beside the fill: a category's own level marks its rows
    already."""

    column: str
    how: str
    value: float | str | None
    indicator: str | None


def fitted_fill(series: pd.Series, how: str, training: np.ndarray) -> Fill:
    """`series` filled as `how` says ("mean", "median", "mode" or "missing_level"), worked
    out on its rows where `training` is true only, so no Validation or Confirmation value
    moves it; `series` itself is left as measured. Refused where the fill doesn't suit the
    column: a mean, median or mode named for a category, "missing_level" named for a number,
    or a number with no value on a Training row."""
    name = str(series.name)
    is_category = isinstance(series.dtype, pd.CategoricalDtype)
    if is_category != (how == MISSING_LEVEL_FILL):
        if is_category:
            refuse(f"The Run file fills {name!r} with its {how}, and {name!r} is a category, "
                   "while a mean, median or mode fills only a number. A category's missing "
                   f'values are read as their own level: write "{MISSING_LEVEL_FILL}" in '
                   "columns.fills, or leave it out.")
        refuse(f'The Run file fills {name!r} with "{MISSING_LEVEL_FILL}", and {name!r} is a '
               'number, which has no levels. Fill it with its "mean", "median" or "mode" in '
               "columns.fills.")
    if is_category:
        return Fill(column=name, how=how, value=MISSING_LEVEL, indicator=None)
    values = _training_numbers_of(series, training)
    values = values[~np.isnan(values)]
    if len(values) == 0:
        refuse(f"{name!r} has no value on any Training row, so no {how} can be worked out to "
               "fill it. Leave it out of columns.fills, or out of the Predictors.")
    return _number_fill(name, how, values)


def _training_numbers_of(series: pd.Series, training: np.ndarray) -> np.ndarray:
    """Read the selected Training positions or mask as numbers, missing values intact."""
    return numbers_of(series.iloc[training])


def _number_fill(name: str, how: str, values: np.ndarray) -> Fill:
    """A number's fixed fill from its observed Training values."""
    return Fill(column=name, how=how, value=_fill_value_of(values, how),
                indicator=indicator_name(name))


def _fill_value_of(values: np.ndarray, how: str) -> float:
    """The mean, median or mode of `values`, which hold no NaN: the mode is the most common
    value, the smallest of those tied."""
    if how == "mean":
        return float(values.mean())
    if how == "median":
        return float(np.median(values))
    distinct, counts = np.unique(values, return_counts=True)
    return float(distinct[np.argmax(counts)])


def indicator_name(column: str) -> str:
    """The name of the column marking where `column` was missing: "price_was_missing"."""
    return f"{column}{INDICATOR_SUFFIX}"


def fill_lineage_sentence(fill: Fill, rows: int) -> str:
    """A fill as a filled Predictor's Lineage says it, `rows` the rows it filled: "filled
    with the Training median 12.4 where missing (34,100 rows); price_was_missing marks
    them"."""
    if fill.how == MISSING_LEVEL_FILL:
        given = f'filled with its own level, "{fill.value}", where missing'
    elif fill.how == "iterative":
        given = "filled by iterative imputation fitted on Training"
    else:
        given = f"filled with the Training {fill.how} {number_text(fill.value)} where missing"
    sentence = f"{given} ({count_of(rows, 'row')})"
    if fill.indicator is None:
        return sentence
    return f"{sentence}; {fill.indicator} marks them"


def filled_n_text(n: int, filled: int) -> str:
    """A model's n, saying how many of its rows hold a filled value, which is never counted
    as observed: "n = 196,400 rows (8,210 with a filled value)"; with none filled,
    "n = 196,400 rows"."""
    text = f"n = {count_of(n, 'row')}"
    if filled == 0:
        return text
    return f"{text} ({number_text(filled)} with a filled value)"


@dataclass(frozen=True, kw_only=True)
class SearchFillResult:
    """Columns for a model, their missing indicators, and the rows with any filled value."""

    columns: dict[str, pd.Series]
    indicators: dict[str, np.ndarray]
    filled: np.ndarray


@dataclass(frozen=True, kw_only=True)
class SearchFill:
    """A Search option fitted on eligible Training rows. `training_rows` says how many
    rows it read, out of `training_population`. An iterative fit also states its seed and
    retains the fitted transform. Its numeric columns replay in the order of `fills`."""

    fills: list[Fill]
    training_rows: int
    training_population: int
    seed: int | None = None
    _transform: Callable[[np.ndarray], np.ndarray] | None = None

    def apply(self, columns: Mapping[str, pd.Series], *,
              batch_rows: int | None = None) -> SearchFillResult:
        """Replay the fit on new rows, keeping the measured columns and row labels intact.
        By default the iterative batch size follows the fitted width and free memory.
        `batch_rows` can set it explicitly."""
        names = list(columns)
        rows = len(columns[names[0]]) if names else 0
        result = SearchFillResult(columns=dict(columns), indicators={},
                                  filled=np.zeros(rows, dtype=bool))
        if self._transform is not None:
            if batch_rows is None:
                batch_rows = _iterative_batch_rows(len(self.fills))
            _apply_iterative(result, self.fills, self._transform, batch_rows)
            return result
        for fill in self.fills:
            series = columns[fill.column]
            missing = _mark_fill(result, fill)
            if missing.any():
                result.columns[fill.column] = _apply_fixed_fill(series, fill, missing)
        return result


def _apply_fixed_fill(series: pd.Series, fill: Fill, missing: np.ndarray) -> pd.Series:
    """Give the missing positions their fitted value, keeping category levels and row labels."""
    if fill.how == MISSING_LEVEL_FILL:
        if MISSING_LEVEL not in series.cat.categories:
            series = series.cat.add_categories([MISSING_LEVEL])
        return series.fillna(MISSING_LEVEL)
    values = numbers_of(series).copy()
    values[missing] = fill.value
    return pd.Series(values, index=series.index, name=series.name)


def _mark_fill(result: SearchFillResult, fill: Fill) -> np.ndarray:
    """Record a Predictor's originally missing rows and include them in the filled count."""
    missing = result.columns[fill.column].isna().to_numpy()
    result.filled[:] |= missing
    if fill.indicator is not None:
        result.indicators[fill.indicator] = missing.astype(np.float64)
    return missing


def fill_choices(columns: Mapping[str, pd.Series], predictors: list[str], training: np.ndarray,
                 *, allow_iterative: bool = False) -> list[str]:
    """Fill choices supported by the eligible Training rows, with dropping rows first.
    The caller sets `allow_iterative` when the Search allowance covers its stated cost."""
    numeric = 0
    misses_number = misses_category = False
    for name in predictors:
        series = columns[name]
        if is_number_dtype(series.dtype):
            missing = np.isnan(_training_numbers_of(series, training))
            if not missing.all():
                numeric += 1
                misses_number |= bool(missing.any())
        elif isinstance(series.dtype, pd.CategoricalDtype):
            misses_category |= bool(series.iloc[training].isna().any())
    choices = ["none"]
    if misses_number:
        choices.extend(NUMBER_FILLS)
    if misses_category:
        choices.append(MISSING_LEVEL_FILL)
    if allow_iterative and misses_number and numeric > 1:
        choices.append("iterative")
    return choices


def fitted_search_fill(columns: Mapping[str, pd.Series], predictors: list[str], choice: str,
                       training: np.ndarray, *, seed: int = 0) -> SearchFill:
    """Fit one offered choice using the eligible Training positions or mask. The caller
    selects iterative imputation only when authorized by the Search allowance."""
    if training.dtype == bool:
        training = np.flatnonzero(training)
    if choice == "iterative":
        return _fitted_iterative(columns, predictors, training, seed)
    fills = []
    for name in predictors:
        series = columns[name]
        if choice in NUMBER_FILLS and is_number_dtype(series.dtype):
            fill = _fitted_search_number(series, name, choice, training)
            if fill is not None:
                fills.append(fill)
        elif (choice == MISSING_LEVEL_FILL and isinstance(series.dtype, pd.CategoricalDtype)
              and series.iloc[training].isna().any()):
            fill = fitted_fill(series, choice, training)
            fills.append(replace(fill, column=name, indicator=indicator_name(name)))
    return SearchFill(fills=fills, training_rows=len(training),
                      training_population=len(training))


def _fitted_search_number(series: pd.Series, name: str, choice: str,
                          training: np.ndarray) -> Fill | None:
    """Keep a usable fixed value for replay, with an indicator only for Training missingness."""
    values = _training_numbers_of(series, training)
    observed = ~np.isnan(values)
    if not observed.any():
        return None
    if observed.all():
        return replace(_number_fill(name, choice, values), indicator=None)
    return _number_fill(name, choice, values[observed])


def _fitted_iterative(columns: Mapping[str, pd.Series], predictors: list[str],
                      training: np.ndarray, seed: int) -> SearchFill:
    """Fit the iterative method on a seeded, capped sample of eligible Training positions.
    Ignore numeric columns with no observed values in the sample so replay keeps its width."""
    sample = stated_sample(len(training), ITERATIVE_TRAINING_ROWS, seed)
    rows = training[sample.rows]
    names = []
    for name in predictors:
        series = columns[name]
        if (is_number_dtype(series.dtype)
                and not np.isnan(_training_numbers_of(series, rows)).all()):
            names.append(name)
    if len(names) < 2:
        return SearchFill(fills=[], training_rows=0, training_population=sample.population,
                          seed=seed)
    # The floor release still requires the opt-in. Load it only for this chosen fit.
    from sklearn.experimental import enable_iterative_imputer  # noqa: F401
    from sklearn.impute import IterativeImputer

    imputer = IterativeImputer(max_iter=10, random_state=seed)
    imputer.fit(_iterative_matrix(columns, names, rows))
    fills = [Fill(column=name, how="iterative", value=None, indicator=indicator_name(name))
             for name in names]
    return SearchFill(fills=fills, training_rows=sample.size,
                      training_population=sample.population, seed=seed,
                      _transform=partial(_transform_iterative, imputer.transform,
                                         imputer.initial_imputer_.statistics_))


def _transform_iterative(transform: Callable[[np.ndarray], np.ndarray],
                         means: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    """Use Training means where a row has no measured numeric Predictor. scikit-learn
    would otherwise treat it differently depending on whether its batch has a measured row."""
    filled = transform(matrix)
    filled[np.isnan(matrix).all(axis=1)] = means
    return filled


def _iterative_matrix(columns: Mapping[str, pd.Series], names: list[str],
                      rows: np.ndarray | slice) -> np.ndarray:
    """The numeric columns in fit order for the Training sample or a batch."""
    size = len(rows) if isinstance(rows, np.ndarray) else len(columns[names[0]].iloc[rows])
    matrix = np.empty((size, len(names)), order="F")
    for offset, name in enumerate(names):
        matrix[:, offset] = numbers_of(columns[name].iloc[rows])
    return matrix


def _iterative_batch_rows(width: int) -> int:
    """Budget replay scratch for the matrix, transformed values, regression inputs and masks."""
    bytes_per_row = width * (6 * np.dtype(np.float64).itemsize + 4)
    return min(SLICE_ROWS, rows_per_chunk(bytes_per_row, free_memory_bytes()))


def _apply_iterative(result: SearchFillResult, fills: list[Fill],
                     transform: Callable[[np.ndarray], np.ndarray], batch_rows: int) -> None:
    """Predict missing numeric cells in batches and copy just the columns that need a fill."""
    if batch_rows < 1:
        raise ValueError("An iterative replay batch needs at least one row.")
    names = [fill.column for fill in fills]
    values = {}
    for fill in fills:
        missing = _mark_fill(result, fill)
        if missing.any():
            values[fill.column] = numbers_of(result.columns[fill.column]).copy()
    for start in range(0, len(result.filled), batch_rows):
        rows = slice(start, start + batch_rows)
        if result.filled[rows].any():
            matrix = _iterative_matrix(result.columns, names, rows)
            transformed = transform(matrix)
            for offset, name in enumerate(names):
                if name in values:
                    missing = np.isnan(matrix[:, offset])
                    part = values[name][rows]
                    part[missing] = transformed[missing, offset]
    for name, filled in values.items():
        original = result.columns[name]
        result.columns[name] = pd.Series(filled, index=original.index, name=original.name)


@dataclass(frozen=True, kw_only=True)
class FillComparison:
    """The two losses on shared Validation rows and the option's additional coverage."""

    choice: str
    paired_rows: int
    extra_rows: int
    dropping_loss: float
    fill_loss: float
    kept: bool


def compare_fill_choices(
        choices: list[str], predict: Callable[[str], ValidationPredictions],
        loss: Callable[[ValidationPredictions], float]) -> list[FillComparison]:
    """Compare each fill to dropping rows on the same real Validation rows with an
    observed Target. The caller's predictions contain just those eligible rows, indexed by
    unique row positions. Use a Series for single-number predictions or a DataFrame for
    class probabilities, with one column per class. A row with any missing prediction is
    unscored. The caller's loss gives smaller values to better predictions. Additional
    coverage is reported separately, and ties or unavailable losses keep the plain fit."""
    dropping = predict("none").dropna()
    comparisons = []
    for choice in choices:
        if choice == "none":
            continue
        predicted = predict(choice).dropna()
        shared = dropping.index.intersection(predicted.index, sort=False)
        dropping_loss = fill_loss = math.nan
        if len(shared):
            dropping_loss = loss(dropping.loc[shared])
            fill_loss = loss(predicted.loc[shared])
        kept = math.isfinite(dropping_loss) and math.isfinite(fill_loss)
        comparisons.append(FillComparison(
            choice=choice, paired_rows=len(shared), extra_rows=len(predicted) - len(shared),
            dropping_loss=dropping_loss, fill_loss=fill_loss,
            kept=kept and fill_loss < dropping_loss))
    return comparisons


def fill_costs_of(columns: Mapping[str, pd.Series], predictors: list[str],
                  training: np.ndarray) -> pd.DataFrame:
    """The rows each number Predictor of `predictors` costs the models, most first: the rows
    where `training` is true (the Training rows a model would read if no Predictor were
    missing) that miss it.
    A category costs none, as its missing values are read as their own level; a Predictor
    missing on no such row is left out. Each Predictor is read one at a time."""
    costs = [(name, int((training & missing).sum()))
             for name, missing in _number_missing_rows_of(columns, predictors)]
    table = pd.DataFrame(costs, columns=FILL_COST_COLUMNS).astype({"rows": np.int64})
    table = table[table["rows"] > 0].sort_values("rows", ascending=False, kind="stable")
    return table.reset_index(drop=True)


def fill_proposal_of(columns: Mapping[str, pd.Series], target: str, predictors: list[str],
                     training: np.ndarray, artifact_id: str) -> Proposal | None:
    """The Proposal `fill:<target>`, where reading only complete rows would leave out more
    than `MOST_DROPPED_SHARE` of the Training rows `training` marks (those holding the Target
    the models would read): the median fill, beside its indicator, of each number Predictor
    of `predictors` missing on any of them, ranked by the rows each costs (`fill_costs_of`,
    the table `artifact_id` cites). None where the complete rows keep enough."""
    dropped = np.zeros(len(training), dtype=bool)
    for _, missing in _number_missing_rows_of(columns, predictors):
        dropped |= missing
    dropped_rows = int((dropped & training).sum())
    training_rows = int(training.sum())
    if dropped_rows <= MOST_DROPPED_SHARE * training_rows:
        return None
    costs = fill_costs_of(columns, predictors, training)
    names = [str(name) for name in costs["predictor"]]
    each = joined_as_list([f"{name} {count_of(int(rows), 'row')}"
                           for name, rows in zip(names, costs["rows"], strict=True)])
    indicators = joined_as_list([indicator_name(name) for name in names])
    evidence = (f"Reading only complete rows would leave out "
                f"{count_of(dropped_rows, 'row')} of the "
                f"{number_text(training_rows)} Training rows a model of {target} would read "
                "if no Predictor were missing "
                f"({percent_text(dropped_rows / training_rows)}), more than "
                f"{percent_text(MOST_DROPPED_SHARE)}. Most first, the rows each "
                f"Predictor is missing on (a row can miss more than one): {each}. Filling "
                "each with its Training median, which a long tail doesn't pull as it pulls "
                f"the mean, beside a column marking the filled rows ({indicators}), keeps "
                "those rows for the models alone; the Clean dataset keeps its missing values. "
                "To fill with the mean or the mode instead, answer with each column's fill, "
                f'such as {{"{names[0]}": "mean"}}.')
    return Proposal(id=f"{FILL_PROPOSAL_PREFIX}{target}", step=FILL_STEP, columns=names,
                    change={"fills": dict.fromkeys(names, "median")}, evidence=evidence,
                    artifact_ids=[artifact_id])


def _number_missing_rows_of(columns: Mapping[str, pd.Series],
                            predictors: list[str]) -> Iterator[tuple[str, np.ndarray]]:
    """Each number Predictor of `predictors` with the rows missing it, one at a time, so
    memory holds one Predictor's missing rows whatever their number; a category is skipped,
    as its missing values are read as their own level."""
    for name in predictors:
        if not isinstance(columns[name].dtype, pd.CategoricalDtype):
            yield name, np.isnan(numbers_of(columns[name]))


@dataclass(frozen=True, kw_only=True)
class _SidesByUnit:
    """Each Unit's Target sum and rows, on the rows missing a Predictor and on the rows
    holding it, one entry per Unit as `intervals.unit_codes_of` numbers them."""

    sums_missing: np.ndarray
    counts_missing: np.ndarray
    sums_present: np.ndarray
    counts_present: np.ndarray

    def difference(self) -> float:
        """The difference of means, missing minus present, over every row."""
        return float(self.sums_missing.sum() / self.counts_missing.sum()
                     - self.sums_present.sum() / self.counts_present.sum())

    def resampled_differences(self, unit_counts: np.ndarray) -> np.ndarray:
        """The difference of means on each resample of a batch, each row of `unit_counts`
        the times a resample drew each Unit; NaN where a resample drew no row of a side."""
        drawn = unit_counts.astype(np.float64)
        with np.errstate(divide="ignore", invalid="ignore"):
            return (drawn @ self.sums_missing / (drawn @ self.counts_missing)
                    - drawn @ self.sums_present / (drawn @ self.counts_present))


def _difference_with_interval(sides: _SidesByUnit, row_units: np.ndarray, seed: int,
                              level: float) -> tuple[float, tuple[float, float], float]:
    """The difference of means, missing minus present, from each Unit's sums and rows on
    each side, with its interval resampling whole Units and its p-value from the same
    resamples."""
    estimate = sides.difference()
    if len(sides.sums_missing) < 2:
        return estimate, (math.nan, math.nan), math.nan
    replicates: list[np.ndarray] = []
    interval = intervals.unit_resampled_intervals_of(
        partial(_kept_differences, sides, replicates), row_units, seed, level)
    return estimate, interval["difference"], _resampled_p_value(np.concatenate(replicates))


def _kept_differences(sides: _SidesByUnit, replicates: list[np.ndarray],
                      unit_counts: np.ndarray) -> dict[str, np.ndarray]:
    """`intervals.unit_resampled_intervals_of`'s statistic: each resample's difference of
    means, appended to `replicates` as well, so the p-value is read from the same resamples
    as the interval. The p-value counts them, so the order the batches come in doesn't
    matter."""
    batch = sides.resampled_differences(unit_counts)
    replicates.append(batch)
    return {"difference": batch}


def _resampled_p_value(replicates: np.ndarray) -> float:
    """The two-sided p-value of a difference of 0 from its resamples: twice the smaller share
    of them at or below 0 and at or above 0, each count raised by 1 (Davison and Hinkley
    1997, section 4.4), at most 1; NaN where any resample has no value."""
    if not np.isfinite(replicates).all():
        return math.nan
    far_side = min(int((replicates <= 0).sum()), int((replicates >= 0).sum()))
    return min(1.0, 2 * (far_side + 1) / (len(replicates) + 1))
