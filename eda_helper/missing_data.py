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
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from functools import partial

import numpy as np
import pandas as pd

from . import intervals
from .records import Proposal
from .refusals import refuse
from .suite_transforms import numbers_of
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
    direction it goes and its interval turned with it: "Rows missing price are late 4.1 points
    more often (2.8 to 5.3) than rows that hold a value." for a difference in rate; "Rows
    missing distance_km have a mean order_value 12.3 dollars higher (8.1 to 16.4) than rows
    that hold a value." for a mean difference, `units` the Target's units, if any. Each is
    followed by "It describes the data, not why price is missing.", with the Predictor's
    name."""
    size = difference.estimate
    low, high = difference.interval
    more, higher = "more", "higher"
    if size < 0:
        size, low, high = -size, -high, -low
        more, higher = "less", "lower"
    between = f"({number_text(low)} to {number_text(high)})"
    if not (math.isfinite(low) and math.isfinite(high)):
        between = "(no interval could be made)"
    opening = f"Rows missing {difference.predictor}"
    if difference.measure == RATE_DIFFERENCE:
        finding = (f"{opening} are {difference.target} {number_text(size)} points {more} "
                   f"often {between}")
    else:
        amount = f"{number_text(size)} {units}".strip()
        finding = f"{opening} have a mean {difference.target} {amount} {higher} {between}"
    return (f"{finding} than rows that hold a value. It describes the data, not why "
            f"{difference.predictor} is missing.")


# --- Fills: a model's missing values given a value, worked out on the Training part only ------


@dataclass(frozen=True, kw_only=True)
class Fill:
    """How a model fills one column's missing values: `how` is "mean", "median" or "mode" for
    a number, worked out on the Training rows, `value` the number it gives; or
    "missing_level" for a category, whose `value` is `MISSING_LEVEL`. `indicator` names the
    column that marks the filled rows, 1 where the value was missing (`indicator_name`), or
    None where no indicator is read beside the fill: a category's own level marks its rows
    already."""

    column: str
    how: str
    value: float | str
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
    values = numbers_of(series)[training]
    values = values[~np.isnan(values)]
    if len(values) == 0:
        refuse(f"{name!r} has no value on any Training row, so no {how} can be worked out to "
               "fill it. Leave it out of columns.fills, or out of the Predictors.")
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
