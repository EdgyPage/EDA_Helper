"""Make date and number Predictors from the rote feature catalog, which also lists what a
free-text Predictor gets (made by `text_features`) and what a paired latitude and longitude
get (made by `locations`); and the flags a search offers beside a number, with the search for
flags that count only together."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import chain, combinations, product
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
from .text import number_text
from .text_features import BagOfWords
from .wording import joined_as_list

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
# The kinds of flag a search offers: where a number is zero, where it is above its Training
# median, and the category of two or three flags that count only together.
ZERO_FLAG = "zero flag"
MEDIAN_FLAG = "median flag"
FLAGS_TOGETHER = "flags together"
FLAG_KINDS = (ZERO_FLAG, MEDIAN_FLAG, FLAGS_TOGETHER)
# Flags are looked for in threes among this many yes/no columns: the threes grow with its cube.
MOST_IN_THREES = 40
# The largest bound on the chance of a false find at which a set of flags is offered.
LARGEST_CHANCE = 0.03
# How many of the clearest sets have their numbers' cuts moved before one is chosen: at their
# medians, close columns can stand in for each other.
SETS_CUT_AGAIN = 20
# Numbers whose correlation is over this are read as near copies: their flags are one.
CLOSE_NUMBERS = 0.5
# The fewest Units, and the smallest share of the rows, a flag of a set has on each side.
FEWEST_UNITS_A_SIDE = 20
FEWEST_SHARE_A_SIDE = 0.04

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
# The rows, and the sets of flags, whose products are held at once, and the least a sum of
# squares is read as.
_ROW_BATCH, _SET_BATCH = 1024, 256
_TINY = 1e-24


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

# --- Flags beside a number, and flags that count together -------------------------------------


def number_flag_of(values: np.ndarray, above: float | None = None) -> np.ndarray:
    """What a flag of a number column is, for every reader: 1 where a value is over `above`, or
    where it is zero with no `above`, and 0 elsewhere. A value equal to `above` counts as not
    above it, and a missing one has no flag (NaN)."""
    says_so = values == 0 if above is None else values > above
    return np.where(np.isnan(values), np.nan, says_so)


def flag_read_of(values: np.ndarray, above: float | None = None) -> np.ndarray:
    """`number_flag_of` as a model reads it: 0 where the value is missing, which the mark of
    its fill tells apart."""
    return np.nan_to_num(number_flag_of(values, above))


def median_cut_of(values: np.ndarray) -> float | None:
    """Where a number column is cut for its median flag: the median of the `values` present, or
    None where none is."""
    present = values[np.isfinite(values)]
    if not len(present):
        return None
    return float(np.median(present))


def _side_codes_of(flag: np.ndarray) -> np.ndarray:
    """Each row's side of a `flag`: 0 for no, 1 for yes and 2 where it is missing."""
    return np.nan_to_num(flag, nan=2.0).astype(np.int8)


def flag_cells_of(columns: Sequence[str], values: Mapping[str, np.ndarray],
                  cuts: Mapping[str, float]) -> pd.Categorical:
    """Which side of every flag each row is on, as one category: a level for each way the
    `columns` can meet, whether or not a row holds it. A column in `cuts` is a number, "above"
    or "not above" its cut, where a value equal to the cut counts as not above. Any other is
    yes/no, 1 or 0. Missing is a side of its own."""
    codes, named = 0, []
    for column in columns:
        flag = values[column]
        sides = ("no", "yes", "missing")
        if column in cuts:
            flag = number_flag_of(flag, cuts[column])
            sides = ("not above", "above", "missing")
        codes = codes * len(sides) + _side_codes_of(flag)
        named.append([f"{column} {side}" for side in sides])
    return pd.Categorical.from_codes(codes, [", ".join(cell) for cell in product(*named)])


def flag_text_of(item: Mapping[str, object]) -> str:
    """What the flag, or the set of flags, that `item` made (`RoteFeature.saved`) says of a row,
    as sentences for the log and the Report. A cut is rounded here, and exact in the recipe."""
    (name,), sources = item["names"], list(item["sources"])
    if item["kind"] == ZERO_FLAG:
        return f"{name} is 1 where {sources[0]} is zero, and 0 elsewhere."
    if item["kind"] == MEDIAN_FLAG:
        cut = number_text(item["parameters"]["threshold"])
        return (f"{name} is 1 where {sources[0]} is above {cut}, its median on the Training "
                "rows, and 0 elsewhere. A value equal to the median counts as not above it. "
                "The Replay script has the median in full.")
    cuts = item["parameters"]["cuts"]
    text = (f"{name} is one category, with a level for each way {joined_as_list(sources)} "
            "meet, a missing value a side of its own.")
    if cuts:
        text += (f" Each number is cut in two: {joined_as_list(_cut_texts_of(cuts))}. A value "
                 "equal to the cut counts as not above it. The Replay script has each cut in "
                 "full.")
    return text


def _cut_texts_of(cuts: Mapping[str, float]) -> list[str]:
    return [f"{name} above {number_text(cut)}" for name, cut in cuts.items()]


@dataclass(frozen=True, kw_only=True)
class FlagsTogether:
    """Two or three `columns` whose flags say more together than any of them alone. `cuts` holds
    the cut of each number among them, `looks` how many sums were weighed to find them, and
    `chance` a bound on how likely one as clear is where nothing is there."""

    columns: tuple[str, ...]
    cuts: dict[str, float]
    looks: int
    chance: float


def flags_together_of(missed: np.ndarray, numbers: Mapping[str, np.ndarray],
                      yes_no: Mapping[str, np.ndarray], units: np.ndarray | None = None
                      ) -> FlagsTogether | None:
    """The two or three flags that what a model `missed` on each row follows only together, or
    None. The flags are the `yes_no` columns (1, 0 or missing) and each of the `numbers` above
    its median: every two are weighed, and every three of the first MOST_IN_THREES yes/no ones.

    A set's flags are multiplied, each less its mean, and the misses that follow the product are
    summed, for the level and for the slope along each number. A sum over its spread by Unit
    (`units`, each row its own without them) is its t. Where nothing is there, and the misses
    are as likely up as down, a t is this far from 0 with a chance of 2 exp(-t²/2) at most, so
    all that were looked at have `looks` times that. The clearest is taken where that is
    LARGEST_CHANCE or less and its t is over that of each of its flags alone. The clearest sets
    then have their numbers' cuts moved to where they say most, and the best of those is given.
    No draws are needed."""
    rows = _FlagRows.of(missed, numbers, yes_no, units)
    if len(rows.names) < 2:
        return None
    is_number = np.array([name in numbers for name in rows.names])
    few = np.flatnonzero(~is_number)[:MOST_IN_THREES]
    kinds = [np.arange(len(rows.names))[:, None],
             np.array(list(combinations(range(len(rows.names)), 2)))]
    if len(few) >= 3:
        kinds.append(np.array(list(combinations(few, 3))))
    sums, correlations = rows.clearness_of(kinds)
    weighed = [_weighed_among(sets, is_number, rows, correlations) for sets in kinds]
    looks = int(sum(asked.sum() for asked in weighed))
    alone, *joined = [np.where(asked, found, 0.0)
                      for asked, found in zip(weighed, sums, strict=True)]
    sets = list(map(tuple, chain.from_iterable(kind.tolist() for kind in kinds[1:])))
    clearness = np.concatenate(joined)
    slopes, tops = clearness.argmax(axis=1), clearness.max(axis=1)
    clearest = np.argsort(-tops, kind="stable")[:SETS_CUT_AGAIN]
    top = float(tops[clearest[0]])
    chance = 2 * looks * float(np.exp(-top ** 2 / 2))
    if chance > LARGEST_CHANCE or top <= alone[list(sets[clearest[0]])].max():
        return None
    recut = [rows.recut_set_of(sets[at], int(slopes[at])) for at in clearest
             if tops[at] > top / 2]
    best = max(recut, key=lambda found: found.clearness)
    return FlagsTogether(columns=best.columns, cuts=best.cuts, looks=looks, chance=chance)


def _weighed_among(sets: np.ndarray, is_number: np.ndarray, rows: _FlagRows,
                   correlations: np.ndarray) -> np.ndarray:
    """Which slopes (the level first) each of the `sets` of flags is weighed for. Not the level
    for numbers alone, which a joined column says better; not the slope along a number that the
    set cuts, or along one close to it by the numbers' `correlations`, which is a bend; and
    nothing for two numbers close to each other, whose flags are one."""
    is_close = np.zeros((len(rows.names), 1 + len(rows.numbers)), dtype=bool)
    slope_of = {name: 1 + at for at, name in enumerate(rows.numbers)}
    for flag in np.flatnonzero(is_number):
        slope = slope_of[rows.names[flag]]
        is_close[flag] = correlations[slope] > CLOSE_NUMBERS
        is_close[flag, [0, slope]] = False, True
    asked = ~is_close[sets].any(axis=1)
    asked[:, 0] = ~is_number[sets].all(axis=1)
    for first, second in combinations(range(sets.shape[1]), 2):
        ones, others = sets[:, first], sets[:, second]
        slopes = np.array([slope_of.get(name, 0) for name in rows.names])[others]
        asked[is_close[ones, slopes]] = False
    return asked


@dataclass(frozen=True, kw_only=True)
class _RecutSet:
    """A set of flags once the `cuts` of its numbers are moved, and its t there, `clearness`."""

    columns: tuple[str, ...]
    cuts: dict[str, float]
    clearness: float


@dataclass(frozen=True, kw_only=True)
class _FlagRows:
    """The rows `flags_together_of` reads. `names` are the flags with enough rows on each side,
    `sides` each one's side by row (0, 1, or 2 where missing) and `scaled` what each side counts
    as, less the flag's mean and over its spread, 0 where missing. `cuts` are the numbers'
    medians, `spans` each number's mean and spread, `codes` each row's Unit, `order` the
    rows Unit by Unit, `unit_sizes` the rows in the Unit of each of those, and `fewest`
    the fewest rows a flag has on a side."""

    missed: np.ndarray
    numbers: Mapping[str, np.ndarray]
    names: list[str]
    sides: np.ndarray
    scaled: np.ndarray
    cuts: dict[str, float]
    spans: dict[str, tuple[float, float]]
    codes: np.ndarray
    order: np.ndarray
    unit_sizes: np.ndarray
    fewest: float

    @classmethod
    def of(cls, missed: np.ndarray, numbers: Mapping[str, np.ndarray],
           yes_no: Mapping[str, np.ndarray], units: np.ndarray | None) -> _FlagRows:
        """The rows of these columns, as `flags_together_of` is given them."""
        count = len(missed)
        codes = np.arange(count)
        if units is not None:
            codes = np.unique(units, return_inverse=True)[1]
        order = np.argsort(codes, kind="stable")
        sizes = np.bincount(codes)
        fewest = max(FEWEST_UNITS_A_SIDE * count / max(len(sizes), 1),
                     FEWEST_SHARE_A_SIDE * count)
        cuts, spans, names, sides, scaled = {}, {}, [], [], []
        for name, values in chain(yes_no.items(), numbers.items()):
            flag = values
            if name in numbers:
                cut = median_cut_of(values)
                if cut is None:
                    spans[name] = 0.0, 0.0
                    continue
                cuts[name] = cut
                present = values[np.isfinite(values)]
                spans[name] = float(present.mean()), float(present.std())
                flag = number_flag_of(values, cuts[name])
            yes, no = int((flag == 1).sum()), int((flag == 0).sum())
            if min(yes, no) >= max(fewest, 1):
                names.append(name)
                sides.append(_side_codes_of(flag))
                scaled.append(_scaled_sides_of(yes / (yes + no)))
        return cls(missed=missed, numbers=numbers, names=names, cuts=cuts, spans=spans,
                   sides=np.array(sides), scaled=np.array(scaled), codes=codes, order=order,
                   unit_sizes=sizes[codes[order]], fewest=fewest)

    def slopes_at(self, rows: np.ndarray) -> np.ndarray:
        """The level's 1 and each number's slope, at `rows`."""
        return np.column_stack([np.ones(len(rows)), *(
            self._slope_of(name, values[rows]) for name, values in self.numbers.items())])

    def _slope_of(self, name: str, values: np.ndarray) -> np.ndarray:
        """The number `name`'s `values`, less its mean and over its spread, 0 where missing."""
        mean, spread = self.spans[name]
        if spread == 0:
            return np.zeros(len(values))
        return np.nan_to_num((values - mean) / spread, nan=0.0, posinf=0.0, neginf=0.0)

    def clearness_of(self, kinds: list[np.ndarray]) -> tuple[list[np.ndarray], np.ndarray]:
        """The size of t of each set of flags in each of `kinds`, a row each, for each slope, a
        column each; and the size of the slopes' correlations. Whole Units are read a batch at
        a time, so memory doesn't grow with the rows. It grows by two numbers for each set and
        slope; the work, by the rows times the sets times the slopes."""
        width = 1 + len(self.numbers)
        totals = [np.zeros((len(sets), width)) for sets in kinds]
        squares = [np.zeros((len(sets), width)) for sets in kinds]
        crossed = np.zeros((width, width))
        for rows, rows_a_unit in self._batches():
            slopes = self.slopes_at(rows)
            crossed += slopes.T @ slopes
            follows = slopes * self.missed[rows, None]
            flags = np.array([scaled[sides[rows]] for scaled, sides
                              in zip(self.scaled, self.sides, strict=True)])
            for sets, total, square in zip(kinds, totals, squares, strict=True):
                for at in range(0, len(sets), _SET_BATCH):
                    batch = slice(at, at + _SET_BATCH)
                    multiplied = flags[sets[batch, 0]]
                    for flag in sets[batch, 1:].T:
                        multiplied *= flags[flag]
                    total[batch] += multiplied @ follows
                    if rows_a_unit == 1:
                        square[batch] += multiplied ** 2 @ follows ** 2
                        continue
                    # Each Unit's own sums: Units, by sets, by slopes.
                    by_unit = (multiplied.reshape(len(multiplied), -1, rows_a_unit)
                               .swapaxes(0, 1)
                               @ follows.reshape(-1, rows_a_unit, width))
                    square[batch] += np.einsum("usj,usj->sj", by_unit, by_unit)
        sizes = np.sqrt(np.maximum(np.diag(crossed), _TINY))
        clearness = [np.abs(total) / np.sqrt(np.maximum(square, _TINY))
                     for total, square in zip(totals, squares, strict=True)]
        return clearness, np.abs(crossed / np.outer(sizes, sizes))

    def _batches(self) -> Iterator[tuple[np.ndarray, int]]:
        """The rows, some whole Units of one size at a time, Unit by Unit, with that size."""
        for size in np.unique(self.unit_sizes):
            of_size = self.order[self.unit_sizes == size]
            step = max(_ROW_BATCH // size, 1) * size
            for at in range(0, len(of_size), step):
                yield of_size[at:at + step], int(size)

    def recut_set_of(self, flags: tuple[int, ...], slope: int) -> _RecutSet:
        """The set `flags` with each number among them cut where the misses along the `slope`
        differ most, its other flags as they are, twice over."""
        follows = self.missed
        if slope:
            along = list(self.numbers)[slope - 1]
            follows = follows * self._slope_of(along, self.numbers[along])
        scaled = {flag: self.scaled[flag][self.sides[flag]] for flag in flags}
        cuts = {self.names[flag]: self.cuts[self.names[flag]] for flag in flags
                if self.names[flag] in self.cuts}
        for flag in [flag for flag in flags if self.names[flag] in cuts] * 2:
            name = self.names[flag]
            others = [scaled[other] for other in flags if other != flag]
            misses = follows * np.prod(others, axis=0)
            cuts[name] = _clearest_cut_of(self.numbers[name], misses, self.fewest, cuts[name])
            side = number_flag_of(self.numbers[name], cuts[name])
            share = float(np.nanmean(side))
            scaled[flag] = _scaled_sides_of(share)[_side_codes_of(side)]
        by_unit = np.bincount(self.codes, follows * np.prod(list(scaled.values()), axis=0))
        clearness = float(abs(by_unit.sum()) / np.sqrt(max((by_unit ** 2).sum(), _TINY)))
        return _RecutSet(columns=tuple(self.names[flag] for flag in flags), cuts=cuts,
                         clearness=clearness)


def _scaled_sides_of(share: float) -> np.ndarray:
    """What a flag that says yes for `share` of its rows counts as where it says no, says yes
    and is missing: less its mean, over its spread."""
    return np.array([-share, 1 - share, 0.0]) / np.sqrt(share * (1 - share))


def _clearest_cut_of(values: np.ndarray, misses: np.ndarray, fewest: float, cut: float
                     ) -> float:
    """The value of a number column over which the rows' `misses` differ most from the rest's,
    for its spread, with at least `fewest` rows on each side; `cut` where there is
    none."""
    order = np.argsort(values, kind="stable")[:int(np.isfinite(values).sum())]
    ordered = values[order]
    ends = np.flatnonzero(np.diff(ordered) > 0)
    ends = ends[(ends + 1 >= fewest) & (len(ordered) - ends - 1 >= fewest)]
    squares = np.cumsum(misses[order] ** 2)
    if not len(ends) or squares[-1] <= 0:
        return cut
    totals, shares = np.cumsum(misses[order]), squares[ends] / squares[-1]
    spreads = np.sqrt(np.maximum(shares * (1 - shares), _TINY))
    differs = np.abs(totals[ends] - shares * totals[-1]) / spreads
    return float(ordered[ends[differs.argmax()]])
