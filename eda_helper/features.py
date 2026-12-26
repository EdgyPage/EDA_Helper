"""Make date and number Predictors from the rote feature catalog, which also lists what a
free-text Predictor gets (made by `text_features`) and what a paired latitude and longitude
get (made by `locations`)."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import BSpline

from .cache import COORDINATE_LIMITS, exact_quantiles
from .collinearity import PRUNE_VIF
from .paths import HOLIDAYS_FOLDER
from .period_search import days_of, iso_years_and_weeks, weekday_of
from .read import free_memory_bytes, raw_chunks, rows_per_chunk
from .refusals import refuse
from .text_features import BagOfWords

# The parts of a date offered as Predictors. The hour needs a time.
DATE_PARTS = ("month", "quarter", "week of year", "weekend", "hour")
# A free-text column's own parts, each made from its row alone, and its two term readings.
# Free text's column type, as prepare gives it.
TEXT_TYPE = "free text"
TEXT_PARTS = ("characters", "words", "empty or missing")
BAG_OF_WORDS = "bag of words"
TFIDF = "TF-IDF"
# A latitude and a longitude, as prepare gives them, and the features a location (a pair of
# them) gets: a place is read only through these, never as a number.
PLACE_TYPES = tuple(COORDINATE_LIMITS)
DISTANCE_BETWEEN = "distance between locations"
NEAREST_SITE = "nearest site"
SITES_WITHIN = "sites within radius"
GRID_CELL = "grid cell"
LOCATION_CLUSTERS = "location clusters"
# The lower and upper Training quantiles used to clip a number Predictor.
CLIPPING_QUANTILES = (0.01, 0.99)

_DATES = ("date", "timestamp")
_NUMBERS = ("numeric", "integer")
_DATE_DIFFERENCE = "days between dates"
_HOLIDAYS = "holidays"
_MISSING = "missing indicator"
_CLIPPING = "clipping"
_BINS = "quantile bins"
_SPLINES = "splines"
_OUTLIER_SHARE = 0.01
_OUTLIER_IQRS = 3
_SPLINE_KNOT_COUNT = 4
_SPLINE_DEGREE = 3
# The rows of a bag of words' term columns made at once, for every reader of them.
TERM_BATCH_ROWS = 50_000


@dataclass(frozen=True, kw_only=True)
class FeatureEntry:
    """A feature, the column types it suits, when it runs and what keeps it free of leakage."""

    name: str
    column_types: tuple[str, ...]
    default: str
    leakage_rule: str
    guide_entry: str


FEATURE_CATALOG: tuple[FeatureEntry, ...] = (
    *(FeatureEntry(name=part, column_types=("timestamp",) if part == "hour" else _DATES,
                   default="on", guide_entry="date-parts",
                   leakage_rule="Use this row's date as known at prediction time.")
      for part in DATE_PARTS),
    FeatureEntry(name=_DATE_DIFFERENCE, column_types=_DATES, default="named",
                 guide_entry="days-between-dates",
                 leakage_rule="Both dates must be known at prediction time."),
    FeatureEntry(name=_HOLIDAYS, column_types=_DATES, default="named",
                 guide_entry="holiday-indicator",
                 leakage_rule="Save a calendar known at prediction time."),
    FeatureEntry(name=_MISSING, column_types=_NUMBERS, default="on",
                 guide_entry="missing-indicator",
                 leakage_rule="Decide whether to add the indicator using Training rows only."),
    FeatureEntry(name=_CLIPPING, column_types=_NUMBERS, default="proposed",
                 guide_entry="percentile-clipping",
                 leakage_rule="Fit and save both clipping bounds on Training rows only."),
    FeatureEntry(name=_BINS, column_types=_NUMBERS, default="proposed",
                 guide_entry="quantile-bins",
                 leakage_rule="Fit cut points and check Unit support on Training rows only."),
    FeatureEntry(name=_SPLINES, column_types=_NUMBERS, default="proposed",
                 guide_entry="number-splines",
                 leakage_rule="Fit knots on Training rows only. Compare models on Validation."),
    FeatureEntry(name="frequency encoding", column_types=("categorical", "ordinal", "boolean"),
                 default="on", guide_entry="frequency-encoding",
                 leakage_rule="Count each level's rows on Training only."),
    FeatureEntry(name="target encoding", column_types=("categorical", "ordinal", "boolean"),
                 default="proposed", guide_entry="target-encoding",
                 leakage_rule="Use eligible Training Targets from outside this row's Unit."),
    FeatureEntry(name="ordered codes", column_types=("ordinal",), default="on",
                 guide_entry="ordered-codes", leakage_rule="Use the decided category order."),
    FeatureEntry(name="threshold indicators", column_types=("ordinal",), default="proposed",
                 guide_entry="threshold-indicators",
                 leakage_rule="Choose the cutoff from Training levels in the decided order."),
    FeatureEntry(name="length", column_types=("identifier",), default="proposed",
                 guide_entry="identifier-length",
                 leakage_rule="Use only this row's text as known at prediction time."),
    FeatureEntry(name="prefix", column_types=("identifier",), default="proposed",
                 guide_entry="identifier-prefix",
                 leakage_rule="Use only this row's text as known at prediction time."),
    *(FeatureEntry(name=name, column_types=(TEXT_TYPE,), default="on",
                   guide_entry="bag-of-words",
                   leakage_rule="Use only this row's text as known at prediction time.")
      for name in TEXT_PARTS),
    FeatureEntry(name=BAG_OF_WORDS, column_types=(TEXT_TYPE,), default="proposed",
                 guide_entry="bag-of-words",
                 leakage_rule="Fit the terms on Training rows only, and use only text written "
                              "before the outcome."),
    FeatureEntry(name=TFIDF, column_types=(TEXT_TYPE,), default="named",
                 guide_entry="bag-of-words",
                 leakage_rule="Fit the weights and components on Training rows only, and use "
                              "only text written before the outcome."),
    FeatureEntry(name=DISTANCE_BETWEEN, column_types=PLACE_TYPES, default="on",
                 guide_entry="haversine-distance",
                 leakage_rule="Use only this row's two places as known at prediction time."),
    FeatureEntry(name=NEAREST_SITE, column_types=PLACE_TYPES, default="proposed",
                 guide_entry="nearest-site",
                 leakage_rule="Use only this row's place and the Study's sites file."),
    FeatureEntry(name=SITES_WITHIN, column_types=PLACE_TYPES, default="named",
                 guide_entry="nearest-site",
                 leakage_rule="Use only this row's place and the Study's sites file."),
    FeatureEntry(name=GRID_CELL, column_types=PLACE_TYPES, default="proposed",
                 guide_entry="grid-cell",
                 leakage_rule="Use only this row's place as known at prediction time."),
    FeatureEntry(name=LOCATION_CLUSTERS, column_types=PLACE_TYPES, default="named",
                 guide_entry="location-clusters",
                 leakage_rule="Fit the clusters on Training rows only."),
    FeatureEntry(name="group count", column_types=(), default="on",
                 guide_entry="group-aggregates",
                 leakage_rule="Count the Grouping column's rows on Training only."),
    FeatureEntry(name="group aggregates", column_types=(), default="proposed",
                 guide_entry="group-aggregates",
                 leakage_rule="Use observed Training values from the same group."),
    FeatureEntry(name="lags and rolling windows", column_types=(), default="named",
                 guide_entry="lags-and-rolling-windows",
                 leakage_rule="Use only eligible, strictly earlier rows of the same Unit "
                              "within a forward Split boundary."),
)


@dataclass(frozen=True, kw_only=True)
class FittedFeature:
    """The source columns and saved values needed to make a Predictor again."""

    name: str
    columns: tuple[str, ...]
    parameters: Mapping[str, tuple[float, ...] | tuple[str, ...]] = field(default_factory=dict)


def read_holidays(study_folder: Path, table_name: str) -> tuple[str, ...]:
    """Read the named CSV in the Study's holiday folder. Its `date` column holds YYYY-MM-DD."""
    path = _holiday_path(study_folder, table_name)
    calendar: set[str] = set()
    for _, chunk in raw_chunks([path]):
        if "date" not in chunk:
            refuse(f'Give "{table_name}" a column named date for its holiday dates.')
        dates = chunk["date"]
        parsed = pd.to_datetime(dates, format="%Y-%m-%d", errors="coerce")
        canonical = np.datetime_as_string(parsed.to_numpy(dtype="datetime64[D]"), unit="D")
        if (parsed.isna().any() or np.any(np.strings.str_len(canonical) != 10)
                or not dates.eq(canonical).all()):
            refuse(f'Write each holiday date in "{table_name}" as a valid date in YYYY-MM-DD '
                   "form, such as 2024-07-04.")
        calendar.update(dates.unique())
    return tuple(sorted(calendar))


def _holiday_path(study_folder: Path, table_name: str) -> Path:
    """Resolve the calendar only within the Study's holiday folder."""
    name = Path(table_name)
    if name.name != table_name or name.suffix.lower() != ".csv":
        refuse(f"Name a holiday CSV file in the Study's {HOLIDAYS_FOLDER} folder, "
               "using its file name alone.")
    message = (f'Put "{table_name}" in the Study\'s {HOLIDAYS_FOLDER} folder to use it as '
               "the holiday calendar.")
    try:
        study = study_folder.resolve()
        folder = (study / HOLIDAYS_FOLDER).resolve()
        if study not in folder.parents:
            refuse(message)
        path = (folder / name).resolve()
    except (OSError, RuntimeError):
        refuse(message)
    if path.parent != folder or path.suffix.lower() != ".csv" or not path.is_file():
        refuse(message)
    return path


def fit_features(
    columns: Mapping[str, np.ndarray],
    column_types: Mapping[str, str],
    training: np.ndarray,
    *,
    missing_share: float,
    selected: Mapping[str, Sequence[str]] | None = None,
    date_pairs: Sequence[tuple[str, str]] = (),
    holidays: tuple[str, ...] | None = None,
    quantile_bins: int | None = None,
    units: np.ndarray | pd.arrays.IntegerArray | None = None,
    minimum_bin_units: int = 1,
) -> Iterator[FittedFeature]:
    """Fit date parts, named date features, missing indicators and selected number features.

    Supply one Boolean Training mask for all columns. Set the missing indicator's
    threshold with `missing_share`. At `0.01`, a number column with observed values
    gets an indicator when more than 1% of its Training values are missing.

    Map column names to feature names, for example `selected={"price": ["quantile bins"]}`.
    Pass a candidate count in `quantile_bins` and set `minimum_bin_units` to the minimum
    number of distinct Training Units per bin. With order numbers in `units`, several
    rows of one order count as one Unit within a bin. Missing keys supply no support.
    When the dataset has no Unit key, each row is a Unit. Use `apply_feature` to replay
    the saved values on any rows.
    """
    training_unit_codes = None
    for column, values in columns.items():
        column_type = column_types[column]
        if column_type in _DATES:
            yield from _fit_date_features(column, column_type, holidays)
        if column_type in _NUMBERS:
            requested = () if selected is None else selected.get(column, ())
            if (training_unit_codes is None and units is not None and quantile_bins is not None
                    and _BINS in requested):
                training_unit_codes = pd.factorize(units[training])[0]
            yield from _fit_number_features(
                column, values, training, missing_share, requested,
                quantile_bins, training_unit_codes, minimum_bin_units,
            )
    for start, end in dict.fromkeys(date_pairs):
        for column in (start, end):
            if column not in columns or column_types.get(column) not in _DATES:
                refuse(f'"{column}" must be a date or timestamp column to count days '
                       "between the named dates.")
        yield FittedFeature(name=_DATE_DIFFERENCE, columns=(start, end))


def _fit_date_features(column: str, column_type: str,
                       holidays: tuple[str, ...] | None) -> Iterator[FittedFeature]:
    """The date parts for this type and the holiday indicator when a calendar was named."""
    for entry in FEATURE_CATALOG:
        if column_type in entry.column_types and entry.default == "on":
            yield FittedFeature(name=entry.name, columns=(column,))
    if holidays is not None:
        yield FittedFeature(name=_HOLIDAYS, columns=(column,), parameters={"dates": holidays})


def _fit_number_features(
    column: str, values: np.ndarray, training: np.ndarray, missing_share: float,
    requested: Sequence[str], bin_count: int | None, training_unit_codes: np.ndarray | None,
    minimum_bin_units: int,
) -> Iterator[FittedFeature]:
    """Fit one numeric column and hold only its bounds, cut points or knots."""
    training_values = values[training]
    present = np.isfinite(training_values)
    if not present.any():
        return
    if np.count_nonzero(~present) > missing_share * len(present):
        yield FittedFeature(name=_MISSING, columns=(column,))
    if not requested:
        return
    observed = training_values[present]
    if _CLIPPING in requested:
        bounds = tuple(exact_quantiles(observed, list(CLIPPING_QUANTILES)))
        yield FittedFeature(name=_CLIPPING, columns=(column,), parameters={"bounds": bounds})
    if _BINS in requested and bin_count is not None:
        codes = None if training_unit_codes is None else training_unit_codes[present]
        edges = _bin_edges(observed, bin_count, codes, minimum_bin_units)
        if edges is not None:
            yield FittedFeature(name=_BINS, columns=(column,), parameters={"edges": edges})
    if _SPLINES in requested:
        knots = exact_quantiles(observed, np.linspace(0, 1, _SPLINE_KNOT_COUNT).tolist())
        if np.all(np.diff(knots) > 0):
            yield FittedFeature(name=_SPLINES, columns=(column,),
                                parameters={"knots": tuple(knots)})


def _bin_edges(values: np.ndarray, count: int, unit_codes: np.ndarray | None,
               minimum_units: int) -> tuple[float, ...] | None:
    """Return all edges if they are distinct and each bin has enough Training Units."""
    if count < 2 or minimum_units < 1 or count * minimum_units > len(values):
        return None
    edges = exact_quantiles(values, np.linspace(0, 1, count + 1).tolist())
    if np.any(np.diff(edges) <= 0):
        return None
    bins = _bin_numbers(values, np.asarray(edges[1:-1]))
    if unit_codes is not None:
        keyed = unit_codes >= 0
        pairs = np.column_stack((bins[keyed], unit_codes[keyed]))
        bins = np.unique(pairs, axis=0)[:, 0]
    if np.any(np.bincount(bins, minlength=count) < minimum_units):
        return None
    return tuple(edges)


def _bin_numbers(values: np.ndarray, cut_points: np.ndarray) -> np.ndarray:
    """The bin indices, with a value on a cut point going into the higher bin."""
    return np.searchsorted(cut_points, values, side="right")


def proposed_number_features(
    values: np.ndarray,
    training: np.ndarray,
    *,
    linear_model: bool = False,
    linearity_gain: float | None = None,
    linearity_interval: tuple[float, float] | None = None,
) -> Iterator[str]:
    """Suggest numeric features using Training values and supplied Validation evidence.

    For a spline proposal, score two versions of the explanatory model on the same
    Validation rows. One uses the original number as a straight-line term. The other
    uses the four-knot spline. Pass the improvement as `linearity_gain` and its interval
    as `linearity_interval`. The improvement and both interval ends must be above zero.
    """
    observed = values[training]
    observed = observed[np.isfinite(observed)]
    if observed.size and _has_outlier_share(observed):
        yield _CLIPPING
    if linear_model:
        yield _BINS
    if (linearity_gain is not None and linearity_gain > 0 and linearity_interval is not None
            and 0 < linearity_interval[0] <= linearity_interval[1]):
        yield _SPLINES


def _has_outlier_share(values: np.ndarray) -> bool:
    """Whether more than 1% of observed Training values are beyond the outer IQR fences."""
    lower, upper = exact_quantiles(values, [0.25, 0.75])
    reach = _OUTLIER_IQRS * (upper - lower)
    outside = (values < lower - reach) | (values > upper + reach)
    return bool(np.count_nonzero(outside) > _OUTLIER_SHARE * len(values))


def apply_feature(feature: FittedFeature, columns: Mapping[str, np.ndarray], *,
                  spline_batch_rows: int | None = None) -> np.ndarray:
    """Make the fitted Predictor on these rows, using its saved parameters.

    A spline returns a two-dimensional array with six cubic B-spline columns.
    The six weights sum to one for each observed value, so use five columns with a
    model intercept. Every other feature returns one value per row. A missing source
    value stays missing except in the missing indicator.
    Spline replay sizes its batches from available memory unless given `spline_batch_rows`.
    """
    column = feature.columns[0]
    values = columns[column]
    if feature.name == _DATE_DIFFERENCE:
        end = columns[feature.columns[1]]
        days = end.astype("datetime64[D]") - values.astype("datetime64[D]")
        return np.where(np.isnat(days), np.nan, days.astype(float))
    if feature.name == _HOLIDAYS:
        holidays = np.asarray(feature.parameters["dates"], dtype="datetime64[D]")
        marked = np.isin(values.astype("datetime64[D]"), holidays)
        return np.where(np.isnat(values), np.nan, marked)
    if feature.name in DATE_PARTS:
        return _date_part(feature.name, column, values)
    if feature.name == _MISSING:
        return (~np.isfinite(values)).astype(float)
    if feature.name == _CLIPPING:
        lower, upper = feature.parameters["bounds"]
        result = np.clip(values, lower, upper)
    elif feature.name == _BINS:
        edges = np.asarray(feature.parameters["edges"], dtype=float)
        result = _bin_numbers(values, edges[1:-1])
    elif feature.name == _SPLINES:
        knots = np.asarray(feature.parameters["knots"], dtype=float)
        if spline_batch_rows is None:
            spline_batch_rows = _spline_batch_rows_of(len(knots))
        return _spline_basis(values, knots, spline_batch_rows)
    else:
        raise ValueError(f"Unknown fitted feature {feature.name!r}.")
    return np.where(np.isfinite(values), result, np.nan)


def _date_part(part: str, column: str, values: np.ndarray) -> np.ndarray:
    """A calendar part of each date, with a missing value where the date is missing."""
    missing = np.isnat(values)
    if part in ("month", "quarter"):
        month = values.astype("datetime64[M]").astype(np.int64) % 12
        result = month + 1 if part == "month" else month // 3 + 1
    elif part == "hour":
        result = values.astype("datetime64[h]").astype(np.int64) % 24
    else:
        days = np.where(missing, 0, days_of(pd.Series(values), column))
        if part == "weekend":
            result = weekday_of(days) >= 5
        else:
            _, result = iso_years_and_weeks(days)
    return np.where(missing, np.nan, result)


def _spline_batch_rows_of(knot_count: int) -> int:
    """How many rows of spline terms fit in the memory free now."""
    # Budget the mask, bounded value, sparse weights and indices, row pointer,
    # dense terms, and destination index. Count even sparse indices as 8 bytes.
    terms = knot_count + _SPLINE_DEGREE - 1
    bytes_per_row = 1 + 8 * (3 + 2 * (_SPLINE_DEGREE + 1) + terms)
    return rows_per_chunk(bytes_per_row, free_memory_bytes())


def _spline_basis(values: np.ndarray, knots: np.ndarray, batch_rows: int) -> np.ndarray:
    """The cubic B-spline terms, held at their end values outside the Training range, made
    `batch_rows` rows at a time."""
    degree = _SPLINE_DEGREE
    # Repeat both boundary knots to define the basis on the whole Training range.
    basis_knots = np.pad(knots, degree, mode="edge")
    terms = len(basis_knots) - degree - 1
    result = np.full((len(values), terms), np.nan)
    if batch_rows < 1:
        raise ValueError("A spline replay batch needs at least one row.")
    for start in range(0, len(values), batch_rows):
        stop = start + batch_rows
        batch = values[start:stop]
        present = np.isfinite(batch)
        if present.any():
            bounded = np.clip(batch[present], knots[0], knots[-1])
            output = result[start:stop]
            # The clipped inputs are already inside the knots.
            output[present] = BSpline.design_matrix(
                bounded, basis_knots, degree, extrapolate=True,
            ).toarray()
    return result


def term_batches_of(bag: BagOfWords, text: pd.Series, rows: np.ndarray,
                    batch_rows: int = TERM_BATCH_ROWS
                    ) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """The positions `rows` of `text`, `batch_rows` at a time, each batch with its bag's 0 or
    1 term columns, so memory stays flat as rows grow."""
    for start in range(0, len(rows), batch_rows):
        batch = rows[start:start + batch_rows]
        yield batch, bag.transform(text.iloc[batch]).to_numpy(np.float64)


def term_cross_products_of(bag: BagOfWords, text: pd.Series, rows: np.ndarray,
                           values: np.ndarray | None = None,
                           batch_rows: int = TERM_BATCH_ROWS) -> np.ndarray:
    """The cross products D'D (each pair of columns' sum of products), for D the design on
    the positions `rows` of `text`: a column of ones, then the bag's 0 or 1 term columns,
    then the column or columns `values` (a row for each row of `text`) where given, made
    `batch_rows` rows at a time (`term_batches_of`)."""
    width = len(bag.terms) + 1
    if values is not None:
        width += 1 if values.ndim == 1 else values.shape[1]
    crossed = np.zeros((width, width))
    for batch, terms in term_batches_of(bag, text, rows, batch_rows):
        columns = [np.ones(len(batch)), terms]
        if values is not None:
            columns.append(values[batch])
        design = np.column_stack(columns)
        crossed += design.T @ design
    return crossed


def distinct_columns_of(crossed: np.ndarray, kept: list[int],
                        candidates: Iterable[int]) -> list[int]:
    """`kept` and, in order, each of the `candidates` that the columns kept before it leave at
    least a tenth of its spread unexplained (a variance inflation factor under
    `collinearity.PRUNE_VIF`), read from a design's cross products `crossed`
    (`term_cross_products_of`), whose column 0 is the ones. A model can't tell apart columns
    that nearly always move together, such as the terms "refund" and "issued", and a logit's
    fit can fail on them."""
    kept = list(kept)
    for index in candidates:
        spread = crossed[index, index] - crossed[0, index] ** 2 / crossed[0, 0]
        known = crossed[np.ix_(kept, kept)]
        weights = np.linalg.lstsq(known, crossed[kept, index], rcond=None)[0]
        unexplained = crossed[index, index] - crossed[index, kept] @ weights
        if spread > 0 and unexplained >= spread / PRUNE_VIF:
            kept.append(index)
    return kept
