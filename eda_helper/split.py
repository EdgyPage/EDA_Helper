"""The Split: one three-part Split per Clean dataset (the Training, Validation and
Confirmation parts), never at plain random, never reading a Target, seeded and versioned
in its name, with its match checks and the sentence on what the Confirmation score means.

`split_of` makes a Split from a Clean dataset's columns and the Run file's `split` section;
`extended_split` extends a forward Split by a new year. Each reads only the columns it is
told to: the date, the Unit key, the strata, the person's partition column, and the check
columns, which never hold a Target. One Split serves every Target of every later run, so
nothing here may be tuned to one of them.

**The shapes.** Method "auto" picks one from the data:

- with three or more whole years (`min_cycles_forward`), "forward_cycles": the earliest
  whole years are the Training part, the next the Validation part and the latest the
  Confirmation part, nearest the shares by whole years, with the 7 days before each cut
  left out;
- with fewer, the usual two, "blocked_season": whole weeks held out within each month of the
  year, at the shares, so every part sees every month; a week is never cut, and the 2 days
  on each side of a held-out week are left out of the Training part, at a cost in Training
  rows the Split states (about 23% at 60/20/20);
- with no date, "units_within_segments": whole Units shuffled within each stratum and cut at
  the shares by rows; with no Unit key either, "stratified_random", the same with each row a
  Unit.

The Run file may also name "column", the person's own partition of one column's values.

**Units.** A Unit sits in one part. In the time shapes a Unit is placed whole by its first
date, unless its rows span at least half the data's dates: such a long-lived Unit, such as a
location, is seen in every part, and the Confirmation score answers "known Units, later
time", unless `hold_out_units` keeps it out of all but one part. A Unit placed
by its first date may have rows dated in another part's weeks: the Split counts those rows.
Given each row's group of exact duplicate rows, a row whose Unit key is missing (or every row,
where the dataset has no Unit key) is a Unit with its copies, so a copy never sits in another
part than the row it repeats; a row with a Unit key is in one part with its copies already,
as they share it.

**Strata.** The Run file's `strata`, or the Grouping columns, crossed in the order given;
with `cluster_strata`, k groups found from the named Predictors are one more. A stratum with
fewer Units than `min_stratum_blocks` is merged into its last column's "other", then the
column before's, and each merge is listed. In the blocked shape the weeks are stratified by
month of the year instead, merged the same way, and the Segments are checked.

**Floors, weights, redraws.** The Validation and Confirmation parts each get at least 100
rows and 5 Units of each stratum where the stratum holds three times that; one that doesn't
keeps its share and is marked too small to judge. Each row carries its stratum's weight, so
an overall score weighted by it estimates the real mix. A shape drawn at random is drawn
again only under the rule the Run file wrote beforehand (`rebalance`): until every floor is
met, every standardized mean difference is at most 0.1 and every stratum's share is within
0.01 of the whole's, at most 20 draws, then the best draw by that rule, flagged; the count
is kept.

**What a Split holds.** Each row's part, whether it is left out (a buffer row, or under
`hold_out_units` a row whose Unit sits in another part), its weight; the coverage table
(rows and Units per part and stratum), the merges, the match checks (standardized mean
difference and the KS statistic per check column, the largest share gap per category, and
one energy distance per held-out part: a single number for how far apart the two parts'
number columns lie, taken together, 0 when they are alike), and one plain sentence on what
the Confirmation score means. In a forward Split a difference between the parts is drift, a
finding; in the others it is a failed match.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from scipy.stats import ks_2samp
from sklearn.cluster import MiniBatchKMeans

from .cache import stated_sample
from .intervals import unit_codes_of
from .records import Sample
from .refusals import refuse
from .run_file import PARTS
from .text import number_text, percent_text
from .wording import count_of

# Each part's code in `Split.part`, in the order of PARTS.
TRAINING, VALIDATION, CONFIRMATION = 0, 1, 2
HELD_OUT = (VALIDATION, CONFIRMATION)
# The days left out beside a held-out block when the Run file's `buffer_days` is null.
BLOCKED_BUFFER_DAYS = 2
FORWARD_BUFFER_DAYS = 7
# A Unit whose rows span at least this share of the data's dates is long-lived.
LONG_LIVED_SHARE = 0.5
# A stratum holds its floors when it has this many times the floor's rows and Units, so the
# Training part keeps at least as much as each held-out part.
FLOOR_HOLDING = 3
# The rows of each part the energy distance compares, and how many it measures at once.
ENERGY_SAMPLE_ROWS = 5000
ENERGY_CHUNK_ROWS = 1000
# The rows the groups of `cluster_strata` are found from, and how many are labelled at once.
GROUP_SAMPLE_ROWS = 20000
GROUP_LABEL_ROWS = 100_000
OTHER = "other"
MISSING = "missing"
# The one stratum when there is nothing to stratify on.
ALL_ROWS = "all rows"
# A name with its version at the end, such as split-orders-1.
VERSIONED_NAME = re.compile(r".+-[1-9][0-9]*")
# The blocks the blocked shape holds out, by the word a sentence uses for several.
BLOCK_WORDS = {"day": "days", "week": "weeks", "month": "months"}
# What each shape does, as a sentence says it beside the shape's name; the blocked shape's
# words name its blocks.
METHOD_WORDS = {
    "forward_cycles": "the earliest whole years for the Training part, the next for the "
                      "Validation part and the latest for the Confirmation part",
    "units_within_segments": "whole Units shuffled within each stratum",
    "stratified_random": "rows drawn at random within each stratum",
    "column": "your own partition of one column's values",
}
EPOCH_DAY = np.datetime64("1970-01-01", "D")


@dataclass(frozen=True, kw_only=True)
class Split:
    """One Split of a Clean dataset, never changed: a new draw or an extension is a new
    version, with the next name.

    `method` is the shape used, never "auto". `part` gives each row's part ("training",
    "validation" or "confirmation"), row for row with the Clean dataset; `left_out` is True
    for a row no model is fitted or scored on, though it keeps its part: a buffer row
    (`buffer_rows` of them, `buffer_share_of_training` of the Training part's rows), or
    under `hold_out_units` a row whose Unit sits in another part (`rows_of_units_held_out`).
    `rows_dated_in_another_part` counts the rows placed with their Unit's first date whose
    own date lies in another part's time.
    `weights` is each row's stratum weight, 0 for a row left out. `seed` and `draws` say how
    it was drawn; `rule_met` says whether the last draw met the redraw rule, None when
    nothing was drawn at random or the Run file set no rule. `cut_dates` holds a forward
    Split's "validation_from", "confirmation_from" and "last_day"; `held_out_blocks` counts
    the blocked shape's held-out weeks (or days, or months) in the Confirmation part.
    `samples` are the seeded samples it drew, each stated. `sentence` says, in plain words,
    what the Confirmation score means. `rule_failures` says, in words with its value, each
    check of the redraw rule the draw kept fails; it is empty unless `rule_met` is False.
    """

    name: str
    method: str
    part: pd.Series
    left_out: np.ndarray
    weights: np.ndarray
    seed: int
    draws: int
    rule_met: bool | None
    coverage: pd.DataFrame
    merges: pd.DataFrame
    checks: pd.DataFrame
    energy_distances: dict[str, float | None]
    buffer_rows: int
    buffer_share_of_training: float
    rows_of_units_held_out: int
    units_in_more_than_one_part: int
    rows_dated_in_another_part: int
    cut_dates: dict[str, str]
    held_out_blocks: int
    samples: list[Sample]
    sentence: str
    rule_failures: list[str]
    units: np.ndarray


@dataclass(frozen=True, kw_only=True)
class _Rows:
    """What a Split reads of each row, Target-blind: its Unit (a code from 0, every row its
    own Unit with no Unit key), its placement day and its own day (days since 1970-01-01,
    None with no date), whether each Unit is long-lived, its stratum, and the numbers and
    categories the match checks compare."""

    count: int
    units: np.ndarray
    unit_count: int
    days: np.ndarray | None
    own_days: np.ndarray | None
    long_lived: np.ndarray
    strata: np.ndarray
    stratum_names: list[str]
    merges: pd.DataFrame
    numbers: dict[str, np.ndarray]
    categories: dict[str, np.ndarray]
    samples: list[Sample]


@dataclass(frozen=True, kw_only=True)
class _Drawn:
    """One draw of the parts: each row's part code, whether it is a buffer row, whether it is
    left out because its Unit sits in another part, how many rows are dated in another
    part's time than their own, and what the shape cut on."""

    part: np.ndarray
    buffer: np.ndarray
    unit_held_out: np.ndarray
    cut_dates: dict[str, str]
    held_out_blocks: int
    rows_dated_in_another_part: int = 0


@dataclass(frozen=True, kw_only=True)
class _Strata:
    """Strata after the merges: each row's stratum code, each stratum's name, and the merges
    listed as stratum, merged_into, rows and units."""

    codes: np.ndarray
    names: list[str]
    merges: pd.DataFrame


@dataclass(frozen=True, kw_only=True)
class _Blocks:
    """The blocked shape's never-cut blocks: each row's block, each block's month-of-year
    stratum, and each calendar day's block (-1 for a day in no block) from `first_day`."""

    of_rows: np.ndarray
    strata: np.ndarray
    stratum_count: int
    of_days: np.ndarray
    first_day: int
    merges: pd.DataFrame


# --- Making a Split -----------------------------------------------------------------------

def split_of(columns: Mapping[str, pd.Series], options: dict[str, object], *,
             grouping_columns: list[str], check_columns: list[str], name: str,
             duplicate_groups: np.ndarray | None = None) -> Split:
    """The Split of the Clean dataset whose columns are `columns`, by name, as
    `open_clean_dataset` gives them, made as `options` (the Run file's `split` section,
    already checked) says.

    Only the columns named are read: the date and the Unit key, the strata (the Run file's
    `strata`, or `grouping_columns` when it names none), the found groups' Predictors, the
    partition column, and `check_columns`, the Target-blind columns the match checks
    compare, which must never hold a Target. `name` carries the Split's version at its end,
    such as `split-orders-1`. `duplicate_groups`, where given, is each row's group of exact
    duplicate rows, as a whole number shared by a row and its copies: each group is kept in
    one part."""
    _check_versioned_name(name)
    seed = _seed_of(options)
    rows = _rows_of(columns, options, grouping_columns, check_columns, seed, duplicate_groups)
    method = _method_of(options, rows)
    if method == "forward_cycles":
        drawn = _forward_drawn(rows, options, _forward_cuts(rows.days, options), seed)
        return _split_from_draw(name, method, rows, drawn, options, seed, draws=1,
                                rule_met=None)
    if method == "column":
        drawn = _column_drawn(columns, rows, options)
        return _split_from_draw(name, method, rows, drawn, options, seed, draws=1,
                                rule_met=None)
    blocks = None
    if method == "blocked_season":
        blocks = _blocks_of(rows, options)
    drawn, draws, rule_met = _drawn_by_rule(rows, method, blocks, options, seed)
    return _split_from_draw(name, method, rows, drawn, options, seed, draws=draws,
                            rule_met=rule_met)


def extended_split(split: Split, columns: Mapping[str, pd.Series], options: dict[str, object],
                   *, grouping_columns: list[str], check_columns: list[str],
                   name: str) -> Split:
    """`split`, a forward Split, extended over a new year of its Clean dataset:
    the Training part keeps its years, the old Confirmation part joins the Validation part,
    and the latest whole year, which the old Split never held, becomes the Confirmation
    part; any days between the old last day and that year join the Validation part, and the
    old cut's buffer rows, no longer beside a cut, are kept in it. `columns`, `options`,
    `grouping_columns` and `check_columns` are as `split_of` takes them, for the Clean
    dataset that holds the new year; `name` is the next version. Any other shape is drawn
    again as a new version, by `split_of`."""
    if split.method != "forward_cycles":
        refuse(f'{split.name} was made by "{split.method}", which a new year doesn\'t '
               "extend: only a forward Split does. Make a new version of the Split with "
               "split_of instead.")
    if name == split.name:
        refuse(f"The extended Split needs a new name: {name} is the Split it extends. Give "
               "it the next version, such as the same name ending in the next number.")
    _check_versioned_name(name)
    rows = _rows_of(columns, options, grouping_columns, check_columns, split.seed)
    if rows.days is None:
        refuse("Extending a forward Split needs its date_column; the Run file names none.")
    old_last_day = _day_number(split.cut_dates["last_day"])
    confirmation_from = _year_boundaries(rows.days)[1]
    if confirmation_from <= old_last_day:
        refuse(f"The data runs to {_day_text(int(rows.days.max()))}, so it holds no whole "
               f"new year after {split.cut_dates['last_day']}, the last day {split.name} "
               "held. A forward Split extends only by a whole new year: keep the old Split "
               "until then.")
    cuts = (_day_number(split.cut_dates["validation_from"]), confirmation_from)
    drawn = _forward_drawn(rows, options, cuts, split.seed)
    return _split_from_draw(name, split.method, rows, drawn, options, split.seed, draws=1,
                            rule_met=None)


def week_split(week_count: int, horizon: int) -> np.ndarray:
    """A forecast's own Split of its weekly series: each week's part, oldest first, as
    `TRAINING`, `VALIDATION` or `CONFIRMATION` (0, 1 or 2). The last `horizon` weeks are the
    Confirmation part, the `horizon` before them the Validation part, the rest Training. A
    forecast cuts its own and ignores the Clean dataset's."""
    if week_count - 2 * horizon < 1:
        refuse(f"A forecast {horizon} weeks ahead needs more than {2 * horizon} weeks: "
               f"{horizon} to validate on, {horizon} to confirm on and some to fit on; the "
               f"series has {week_count}.")
    parts = np.full(week_count, TRAINING, dtype=np.int8)
    parts[week_count - 2 * horizon:week_count - horizon] = VALIDATION
    parts[week_count - horizon:] = CONFIRMATION
    return parts


def _check_versioned_name(name: str) -> None:
    """Refuse a Split's name without its version at the end."""
    if not VERSIONED_NAME.fullmatch(name):
        refuse(f'"{name}" has no version at its end. Name a Split with its version, such '
               'as "split-orders-1": a Split is never changed, so a new one is the next '
               "version.")


def _seed_of(options: dict[str, object]) -> int:
    """The Run file's seed, or one the Toolbox picks, which the Split records."""
    if options["seed"] is not None:
        return int(options["seed"])
    return int(np.random.SeedSequence().entropy % 2**32)


def _method_of(options: dict[str, object], rows: _Rows) -> str:
    """The shape the Split takes: the Run file's method, or the one "auto" picks; refused
    where it would cut by time with no date, forward with under three whole years, or at
    plain random."""
    method = options["method"]
    if rows.days is None and method in ("forward_cycles", "blocked_season"):
        refuse(f'The Split\'s method "{method}" cuts by time, so it needs a date column: name '
               "it as date_column in the Run file's split section.")
    if method == "auto":
        method = _auto_method(options, rows)
    if method == "forward_cycles" and _whole_years(rows.days) < 3:
        refuse(f"The data holds fewer than three whole years ({_whole_years(rows.days)}), "
               "and a Split forward in time needs three or more. Set method to "
               f'{method_text("blocked_season", options["block"])}, or "auto".')
    if method == "stratified_random" and rows.stratum_names == [ALL_ROWS]:
        refuse("With no date, no Unit key and no Grouping column, the Split would draw rows "
               "at plain random, which it never does. Name a Grouping column, the Run "
               "file's split strata, its unit_key or its date_column.")
    return method


def method_text(method: str, block: str) -> str:
    """A shape's name with what it does beside it, as a sentence shows it, such as
    "blocked_season (whole weeks held out throughout the year, so every part sees every
    month)"; `block` is the Run file's `block`, which the blocked shape holds out."""
    if method == "blocked_season":
        return (f"{method} (whole {BLOCK_WORDS[block]} held out throughout the year, so every "
                "part sees every month)")
    return f"{method} ({METHOD_WORDS[method]})"


def _auto_method(options: dict[str, object], rows: _Rows) -> str:
    """The shape "auto" picks: forward with enough whole years, whole weeks held out with
    fewer, whole Units with no date, rows within strata with no Unit key either."""
    if rows.days is not None:
        if _whole_years(rows.days) >= options["min_cycles_forward"]:
            return "forward_cycles"
        return "blocked_season"
    if options["unit_key"] is not None:
        return "units_within_segments"
    return "stratified_random"


# --- Reading the rows, Target-blind -------------------------------------------------------

def _rows_of(columns: Mapping[str, pd.Series], options: dict[str, object],
             grouping_columns: list[str], check_columns: list[str], seed: int,
             duplicate_groups: np.ndarray | None = None) -> _Rows:
    """What the Split reads of each row: only the columns it is told to, and each row's
    group of exact duplicates, where given."""
    strata_columns = grouping_columns
    if options["strata"] is not None:
        strata_columns = options["strata"]
    named = _columns_named(options, strata_columns, check_columns)
    _check_present(columns, named)
    if not named:
        refuse("The Split names no column at all, so it can't tell how many rows there "
               "are. Name a Grouping column, a check column, or the Split's date_column.")
    count = len(columns[named[0]])
    units = unit_codes_for(columns, options["unit_key"], count, duplicate_groups)
    own_days = None
    if options["date_column"] is not None:
        own_days = _days_of(columns[options["date_column"]], options["date_column"])
    days, long_lived = _placed(own_days, units)
    samples = []
    code_columns = [_codes_and_levels(columns[column]) for column in strata_columns]
    if options["cluster_strata"] is not None:
        groups, sample = _found_groups(columns, options["cluster_strata"], count, seed)
        code_columns.append(groups)
        samples.append(sample)
    strata = _merged_strata(code_columns, units, units, options["min_stratum_blocks"])
    numbers, categories = _numbers_and_categories_of(columns, check_columns)
    return _Rows(count=count, units=units, unit_count=int(units.max()) + 1, days=days,
                 own_days=own_days,
                 long_lived=long_lived, strata=strata.codes, stratum_names=strata.names,
                 merges=strata.merges, numbers=numbers, categories=categories,
                 samples=samples)


def _columns_named(options: dict[str, object], strata_columns: list[str],
                   check_columns: list[str]) -> list[str]:
    """Every column the Split reads, each once, in the order it reads them."""
    named = [options["date_column"], options["unit_key"], options["partition_column"]]
    named += strata_columns + check_columns
    if options["cluster_strata"] is not None:
        named += options["cluster_strata"]["predictors"]
    return list(dict.fromkeys(column for column in named if column is not None))


def _check_present(columns: Mapping[str, pd.Series], named: list[str]) -> None:
    """Refuse a column the Split needs that the Clean dataset doesn't hold."""
    missing = [column for column in named if column not in columns]
    if missing:
        refuse(f"The Split needs {', '.join(missing)}, which the Clean dataset doesn't "
               "hold. Check the names in the Run file's split section and Grouping columns.")


def unit_codes_for(columns: Mapping[str, pd.Series], unit_key: str | None, count: int,
                   duplicate_groups: np.ndarray | None = None) -> np.ndarray:
    """The Split's Unit codes, including kept copies when a Unit key is missing."""
    return unit_codes_of(_unit_keys_of(columns, unit_key, count, duplicate_groups))


def _unit_keys_of(columns: Mapping[str, pd.Series], unit_key: str | None, count: int,
                  duplicate_groups: np.ndarray | None) -> np.ndarray:
    """Each row's Unit key as a whole number, for `intervals.unit_codes_of` to make the Unit
    codes from: the Unit key's own order (its categories' order, or the order its values
    first appear in), a row with no Unit key value its own Unit after them; every row its
    own Unit with no Unit key. Given `duplicate_groups`, a row that would be its own Unit is
    one with its copies instead."""
    # Each row's key where it has no Unit key: its own, or its group of duplicates'.
    keys_alone = np.arange(count, dtype=np.int64)
    if duplicate_groups is not None:
        keys_alone = np.asarray(duplicate_groups, dtype=np.int64)
    if unit_key is None:
        return keys_alone
    values = columns[unit_key]
    if isinstance(values.dtype, pd.CategoricalDtype):
        keys = values.cat.codes.to_numpy().astype(np.int64)
    else:
        keys = pd.factorize(values)[0].astype(np.int64)
    missing = keys < 0
    keys[missing] = keys.max() + 1 + unit_codes_of(keys_alone[missing])
    return keys


def _days_of(dates: pd.Series, column: str) -> np.ndarray:
    """Each row's day, as days since 1970-01-01; refused if a row has none."""
    if not pd.api.types.is_datetime64_any_dtype(dates.dtype):
        refuse(f"{column} isn't a date column, so the Split can't cut by it. Name a date "
               "column as the Split's date_column.")
    values = dates.to_numpy().astype("datetime64[D]")
    missing = int(np.isnat(values).sum())
    if missing:
        rows_word = "row has" if missing == 1 else "rows have"
        refuse(f"{number_text(missing)} {rows_word} no {column}, so the Split can't place "
               "them in time. "
               "Drop or fill them in prepare first, or cut by another date column.")
    return (values - EPOCH_DAY).astype(np.int64)


def _placed(days: np.ndarray | None, units: np.ndarray) -> tuple[np.ndarray | None,
                                                                  np.ndarray]:
    """Each row's placement day and whether each Unit is long-lived: a Unit is placed whole by
    its first date, unless its rows span at least LONG_LIVED_SHARE of the data's dates."""
    unit_count = int(units.max()) + 1
    if days is None:
        return None, np.zeros(unit_count, dtype=bool)
    first = np.full(unit_count, np.iinfo(np.int64).max)
    last = np.full(unit_count, np.iinfo(np.int64).min)
    np.minimum.at(first, units, days)
    np.maximum.at(last, units, days)
    data_span = int(days.max() - days.min())
    long_lived = (last - first) >= LONG_LIVED_SHARE * data_span
    if data_span == 0:
        long_lived[:] = False
    return np.where(long_lived[units], days, first[units]), long_lived


def _codes_and_levels(values: pd.Series) -> tuple[np.ndarray, list[str]]:
    """A category column's codes and level names, a missing value as its own level
    "missing"."""
    if isinstance(values.dtype, pd.CategoricalDtype):
        codes = values.cat.codes.to_numpy().astype(np.int64)
        levels = [str(level) for level in values.cat.categories]
    else:
        codes, uniques = pd.factorize(values)
        codes = codes.astype(np.int64)
        levels = [_value_text(value) for value in uniques]
    if (codes < 0).any():
        codes[codes < 0] = len(levels)
        levels.append(MISSING)
    return codes, levels


def _value_text(value: object) -> str:
    """A value as the Run file writes it: a whole float without its ".0"."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _found_groups(columns: Mapping[str, pd.Series], cluster_strata: dict[str, object],
                  count: int, seed: int) -> tuple[tuple[np.ndarray, list[str]], Sample]:
    """The k groups `cluster_strata` asks for, found from its Predictors by k-means on a
    stated sample of rows, each row labelled by its nearest group; and the sample."""
    predictors = cluster_strata["predictors"]
    matrix = np.empty((count, len(predictors)))
    for position, column in enumerate(predictors):
        matrix[:, position] = _standardized(_numbers_of(columns[column], column))
    sample = stated_sample(count, GROUP_SAMPLE_ROWS, seed)
    model = MiniBatchKMeans(n_clusters=cluster_strata["k"], random_state=seed, n_init=3,
                            batch_size=1024).fit(matrix[sample.rows])
    labels = np.empty(count, dtype=np.int64)
    for start in range(0, count, GROUP_LABEL_ROWS):
        labels[start:start + GROUP_LABEL_ROWS] = model.predict(
            matrix[start:start + GROUP_LABEL_ROWS])
    levels = [f"found group {number + 1}" for number in range(cluster_strata["k"])]
    return (labels, levels), sample


def _numbers_of(values: pd.Series, column: str) -> np.ndarray:
    """A number column as float64; a date as days since 1970-01-01; refused otherwise."""
    if pd.api.types.is_datetime64_any_dtype(values.dtype):
        days = values.to_numpy().astype("datetime64[D]")
        numbers = (days - EPOCH_DAY).astype(np.float64)
        numbers[np.isnat(days)] = np.nan
        return numbers
    if pd.api.types.is_numeric_dtype(values.dtype):
        return values.to_numpy(dtype=np.float64, na_value=np.nan)
    refuse(f"{column} isn't a number column, so the Split can't find groups from it. Name "
           "only number columns in the Run file's split cluster_strata predictors.")


def _standardized(numbers: np.ndarray) -> np.ndarray:
    """`numbers` less their mean, over their spread, a missing value at 0 (the mean)."""
    spread = np.nanstd(numbers)
    if not spread > 0:
        spread = 1.0
    standardized = (numbers - np.nanmean(numbers)) / spread
    standardized[np.isnan(standardized)] = 0.0
    return standardized


def _numbers_and_categories_of(columns: Mapping[str, pd.Series],
                  check_columns: list[str]) -> tuple[dict[str, np.ndarray],
                                                     dict[str, np.ndarray]]:
    """The check columns read once: the numbers (dates as days) and the category codes."""
    numbers = {}
    categories = {}
    for column in check_columns:
        values = columns[column]
        is_number = (pd.api.types.is_numeric_dtype(values.dtype)
                     or pd.api.types.is_datetime64_any_dtype(values.dtype))
        if is_number and not pd.api.types.is_bool_dtype(values.dtype):
            numbers[column] = _numbers_of(values, column)
        else:
            categories[column] = _codes_and_levels(values)[0]
    return numbers, categories


# --- Strata and their merges --------------------------------------------------------------

def _merged_strata(code_columns: list[tuple[np.ndarray, list[str]]], counted: np.ndarray,
                   units: np.ndarray, least: int) -> _Strata:
    """The strata of `code_columns` crossed, in order, each column each row's code with its
    levels; a stratum with fewer distinct `counted` (the Units, or the blocks) than `least`
    merged into its last column's "other", then the column before's, and so on. Each merge
    is listed with its rows and its distinct `units`."""
    if not code_columns:
        return _Strata(codes=np.zeros(len(counted), dtype=np.int64), names=[ALL_ROWS],
                       merges=_merges_table([], [], [], []))
    levels = [column_levels + [OTHER] for _, column_levels in code_columns]
    crossed = np.zeros(len(counted), dtype=np.int64)
    for (codes, _), column_levels in zip(code_columns, levels, strict=True):
        crossed = crossed * len(column_levels) + codes
    combinations, of_rows = np.unique(crossed, return_inverse=True)
    original = _decoded(combinations, [len(column_levels) for column_levels in levels])
    merged = original.copy()
    for position in reversed(range(len(levels))):
        groups = np.unique(merged, axis=0, return_inverse=True)[1].ravel()
        sizes = _distinct_counts(groups[of_rows], counted, int(groups.max()) + 1)
        is_small = (sizes[groups] < least) & (merged[:, position] < len(levels[position]) - 1)
        merged[is_small, position] = len(levels[position]) - 1
    final, groups = np.unique(merged, axis=0, return_inverse=True)
    groups = groups.ravel()
    names = [_stratum_name(row, levels) for row in final]
    return _Strata(codes=groups[of_rows], names=names,
                   merges=_merges_listed(original, merged, of_rows, units, levels))


def _decoded(combinations: np.ndarray, sizes: list[int]) -> np.ndarray:
    """Each crossed code taken apart into one code per column, a row per combination."""
    decoded = np.empty((len(combinations), len(sizes)), dtype=np.int64)
    remainder = combinations.copy()
    for position in reversed(range(len(sizes))):
        decoded[:, position] = remainder % sizes[position]
        remainder //= sizes[position]
    return decoded


def _distinct_counts(groups: np.ndarray, members: np.ndarray,
                     group_count: int) -> np.ndarray:
    """How many distinct `members` (Units, blocks or parts, one per row) each group of rows
    holds, by group code."""
    if len(groups) == 0:
        return np.zeros(group_count, dtype=np.int64)
    member_count = int(members.max()) + 1
    pairs = np.unique(groups * member_count + members)
    return np.bincount(pairs // member_count, minlength=group_count)


def _stratum_name(codes: np.ndarray, levels: list[list[str]]) -> str:
    """A stratum's name, its columns' levels joined by " | ", such as "north | web"."""
    return " | ".join(levels[position][code] for position, code in enumerate(codes))


def _merges_listed(original: np.ndarray, merged: np.ndarray, of_rows: np.ndarray,
                   units: np.ndarray, levels: list[list[str]]) -> pd.DataFrame:
    """The merges table: each stratum merged, what it merged into, its rows and Units."""
    rows = np.bincount(of_rows, minlength=len(original))
    unit_counts = _distinct_counts(of_rows, units, len(original))
    changed = np.flatnonzero((original != merged).any(axis=1))
    return _merges_table([_stratum_name(original[index], levels) for index in changed],
                         [_stratum_name(merged[index], levels) for index in changed],
                         [int(rows[index]) for index in changed],
                         [int(unit_counts[index]) for index in changed])


def _merges_table(strata: list[str], merged_into: list[str], rows: list[int],
                  units: list[int]) -> pd.DataFrame:
    return pd.DataFrame({"stratum": strata, "merged_into": merged_into, "rows": rows,
                         "units": units})


# --- Forward by whole years ---------------------------------------------------------------

def _whole_years(days: np.ndarray) -> int:
    """How many whole years the data holds, counted back from its last day."""
    return len(_year_boundaries(days)) - 1


def _year_boundaries(days: np.ndarray) -> list[int]:
    """The first day of each whole year counted back from the data's last day, latest
    first, after the day after the last: so boundary k starts the k-th year back."""
    day_after_last = pd.Timestamp(_day_text(int(days.max()) + 1))
    first_day = int(days.min())
    boundaries = [int(days.max()) + 1]
    while True:
        year_start = day_after_last - pd.DateOffset(years=len(boundaries))
        boundary = _day_number(str(year_start.date()))
        if boundary < first_day:
            return boundaries
        boundaries.append(boundary)


def _forward_cuts(days: np.ndarray, options: dict[str, object]) -> tuple[int, int]:
    """Where a forward Split cuts: the first days of the Validation and Confirmation parts,
    nearest the shares by whole years, each part at least one year."""
    boundaries = _year_boundaries(days)
    years = len(boundaries) - 1
    shares = options["shares"]
    _, validation, confirmation = _part_counts(years, math.floor(years * shares[1] + 0.5),
                                               math.floor(years * shares[2] + 0.5))
    return boundaries[validation + confirmation], boundaries[confirmation]


def _forward_drawn(rows: _Rows, options: dict[str, object], cuts: tuple[int, int],
                   seed: int) -> _Drawn:
    """The forward shape's parts, cut at `cuts`, with the buffer days before each cut left
    out; under `hold_out_units`, its long-lived Units drawn by `seed`."""
    validation_from, confirmation_from = cuts
    part = np.full(rows.count, TRAINING, dtype=np.int8)
    part[rows.days >= validation_from] = VALIDATION
    part[rows.days >= confirmation_from] = CONFIRMATION
    buffer_days = _buffer_days(options, FORWARD_BUFFER_DAYS)
    buffer = np.zeros(rows.count, dtype=bool)
    for cut in cuts:
        buffer |= (rows.days >= cut - buffer_days) & (rows.days < cut)
    cut_dates = {"validation_from": _day_text(validation_from),
                 "confirmation_from": _day_text(confirmation_from),
                 "last_day": _day_text(int(rows.days.max()))}
    own_part = np.full(rows.count, TRAINING, dtype=np.int8)
    own_part[rows.own_days >= validation_from] = VALIDATION
    own_part[rows.own_days >= confirmation_from] = CONFIRMATION
    drawn = _Drawn(part=part, buffer=buffer, unit_held_out=np.zeros(rows.count, dtype=bool),
                   cut_dates=cut_dates, held_out_blocks=0,
                   rows_dated_in_another_part=int((own_part != part).sum()))
    if options["hold_out_units"]:
        return _hold_out_long_lived_units(drawn, rows, options,
                                          np.random.default_rng([seed, 0]))
    return drawn


def _buffer_days(options: dict[str, object], usual: int) -> int:
    """The Run file's buffer days, or the usual for the shape when it sets none."""
    if options["buffer_days"] is None:
        return usual
    return int(options["buffer_days"])


def _day_text(day: int) -> str:
    """A day number written as 2024-01-31."""
    return str(EPOCH_DAY + np.timedelta64(day, "D"))


def _day_number(text: str) -> int:
    """A date written as 2024-01-31, as days since 1970-01-01."""
    return int((np.datetime64(text, "D") - EPOCH_DAY).astype(np.int64))


# --- Whole weeks within each month --------------------------------------------------------

def _blocks_of(rows: _Rows, options: dict[str, object]) -> _Blocks:
    """The blocked shape's blocks: `held_out_run` calendar weeks (or days, or months) in a
    row, never cut; each stratified by the month of the year of its middle day, a month
    with too few blocks merged into "other"."""
    block, run = options["block"], options["held_out_run"]
    run_of_rows = _calendar_blocks(rows.days, block) // run
    present, of_rows = np.unique(run_of_rows, return_inverse=True)
    of_rows = of_rows.ravel()
    month_names = [pd.Timestamp(2000, month, 1).strftime("%B") for month in range(1, 13)]
    months = _months_of_year(present, block, run)
    strata = _merged_strata([(months[of_rows], month_names)], of_rows, rows.units,
                            options["min_stratum_blocks"])
    block_strata = np.zeros(len(present), dtype=np.int64)
    block_strata[of_rows] = strata.codes
    first_day = int(rows.days.min()) - 31 * run
    all_days = np.arange(first_day, int(rows.own_days.max()) + 31 * run + 1)
    of_days = np.searchsorted(present, _calendar_blocks(all_days, block) // run)
    of_days[of_days >= len(present)] = 0
    is_present = present[of_days] == _calendar_blocks(all_days, block) // run
    of_days[~is_present] = -1
    return _Blocks(of_rows=of_rows, strata=block_strata, stratum_count=len(strata.names),
                   of_days=of_days, first_day=first_day, merges=strata.merges)


def _calendar_blocks(days: np.ndarray, block: str) -> np.ndarray:
    """Each day's calendar block, numbered from 1970: its day, its week (Monday to Sunday),
    or its month."""
    if block == "day":
        return days
    if block == "week":
        return (days + 3) // 7
    return (EPOCH_DAY + days).astype("datetime64[M]").astype(np.int64)


def _months_of_year(runs: np.ndarray, block: str, run: int) -> np.ndarray:
    """The month of the year, 0 for January, of the middle day of each run of `run` calendar
    blocks, the runs numbered as `_calendar_blocks(...) // run` numbers them."""
    if block == "month":
        return (runs * run + (run - 1) // 2) % 12
    if block == "week":
        middle = runs * run * 7 - 3 + (7 * run - 1) // 2
    else:
        middle = runs * run + (run - 1) // 2
    return (EPOCH_DAY + middle).astype("datetime64[M]").astype(np.int64) % 12


def _blocked_drawn(rows: _Rows, blocks: _Blocks, options: dict[str, object],
                   rng: np.random.Generator) -> _Drawn:
    """One draw of the blocked shape: within each month of the year, its blocks shuffled and
    cut at the shares; the Training days within the buffer of a held-out block left out."""
    block_part = np.full(len(blocks.strata), TRAINING, dtype=np.int8)
    for stratum in range(blocks.stratum_count):
        members = rng.permutation(np.flatnonzero(blocks.strata == stratum))
        wanted = [math.floor(len(members) * share + rng.random())
                  for share in options["shares"][1:]]
        _, validation, confirmation = _part_counts(len(members), *wanted)
        block_part[members[:validation]] = VALIDATION
        block_part[members[validation:validation + confirmation]] = CONFIRMATION
    part = block_part[blocks.of_rows]
    day_part = np.full(len(blocks.of_days), TRAINING, dtype=np.int8)
    in_a_block = blocks.of_days >= 0
    day_part[in_a_block] = block_part[blocks.of_days[in_a_block]]
    buffer_days = _buffer_days(options, BLOCKED_BUFFER_DAYS)
    held_out = (day_part != TRAINING).astype(np.int64)
    near = np.convolve(held_out, np.ones(2 * buffer_days + 1, dtype=np.int64), "same") > 0
    buffer_of_days = near & (day_part == TRAINING)
    own_part = day_part[rows.own_days - blocks.first_day]
    drawn = _Drawn(part=part, buffer=buffer_of_days[rows.days - blocks.first_day],
                   unit_held_out=np.zeros(rows.count, dtype=bool), cut_dates={},
                   held_out_blocks=_calendar_blocks_in(rows, part, options["block"]),
                   rows_dated_in_another_part=int((own_part != part).sum()))
    if options["hold_out_units"]:
        return _hold_out_long_lived_units(drawn, rows, options, rng)
    return drawn


def _calendar_blocks_in(rows: _Rows, part: np.ndarray, block: str) -> int:
    """How many calendar weeks (or days, or months) the Confirmation part's rows are placed
    in, however many are held out together."""
    return len(np.unique(_calendar_blocks(rows.days[part == CONFIRMATION], block)))


def _part_counts(count: int, validation: int, confirmation: int) -> tuple[int, int, int]:
    """How many of `count` blocks (or years) go to the Training, Validation and Confirmation
    parts, from the counts wanted for the two held-out parts: each part at least one where
    there are three or more, the held-out parts made smaller, the larger first, until the
    Training part has one. The blocked shape rounds each month's wanted counts up or down
    at random, in proportion, so the parts keep their shares over the year."""
    if count < 3:
        return count, 0, 0
    validation = max(1, validation)
    confirmation = max(1, confirmation)
    while count - validation - confirmation < 1:
        if validation >= confirmation:
            validation -= 1
        else:
            confirmation -= 1
    return count - validation - confirmation, validation, confirmation


def _hold_out_long_lived_units(drawn: _Drawn, rows: _Rows, options: dict[str, object],
                               rng: np.random.Generator) -> _Drawn:
    """Under `hold_out_units`, each long-lived Unit given one part, within its stratum, and
    its rows in any other part's time left out: so no Unit is in the Training part and a
    held-out part both. A Unit placed whole by its first date is in one part already."""
    if not rows.long_lived.any():
        return drawn
    unit_part = _units_drawn(rows, options, rng, rows.long_lived)
    is_long_lived = rows.long_lived[rows.units]
    return replace(drawn,
                   unit_held_out=is_long_lived & (unit_part[rows.units] != drawn.part))


# --- Whole Units within each stratum ------------------------------------------------------

def _units_drawn(rows: _Rows, options: dict[str, object], rng: np.random.Generator,
                 chosen: np.ndarray | None = None) -> np.ndarray:
    """One draw of each Unit's part: the Units (only the `chosen` ones, if given) shuffled
    within their strata, each stratum cut at the shares by rows, with its floors where it
    holds them. A Unit whose rows lie in several strata goes with its most frequent."""
    unit_rows = np.bincount(rows.units, minlength=rows.unit_count)
    unit_strata = _most_frequent_strata(rows)
    order = np.lexsort((rng.random(rows.unit_count), unit_strata))
    if chosen is not None:
        order = order[chosen[order]]
    ordered_strata = unit_strata[order]
    bounds = np.searchsorted(ordered_strata, np.arange(len(rows.stratum_names) + 1))
    unit_part = np.full(rows.unit_count, TRAINING, dtype=np.int8)
    for stratum in range(len(rows.stratum_names)):
        members = order[bounds[stratum]:bounds[stratum + 1]]
        unit_part[members] = _stratum_parts(unit_rows[members], options)
    return unit_part


def _most_frequent_strata(rows: _Rows) -> np.ndarray:
    """Each Unit's stratum: the one most of its rows are in."""
    stratum_count = len(rows.stratum_names)
    pairs, counts = np.unique(rows.units * stratum_count + rows.strata, return_counts=True)
    pair_units = pairs // stratum_count
    order = np.lexsort((-counts, pair_units))
    is_first = np.r_[True, pair_units[order][1:] != pair_units[order][:-1]]
    unit_strata = np.zeros(rows.unit_count, dtype=np.int64)
    unit_strata[pair_units[order][is_first]] = (pairs % stratum_count)[order][is_first]
    return unit_strata


def _stratum_parts(unit_rows: np.ndarray, options: dict[str, object]) -> np.ndarray:
    """The parts of one stratum's Units, in their shuffled order: the Validation part first,
    then the Confirmation part, each nearest its share of the rows and at least its floors
    where the stratum holds them; the Training part the rest."""
    parts = np.full(len(unit_rows), TRAINING, dtype=np.int8)
    if len(unit_rows) < 3:
        return parts
    total = int(unit_rows.sum())
    floor_rows, floor_units = 0, 1
    if _holds_floors(total, len(unit_rows), options["floors"]):
        floor_rows, floor_units = options["floors"]["rows"], options["floors"]["units"]
    start = 0
    for part, share in ((VALIDATION, options["shares"][1]),
                        (CONFIRMATION, options["shares"][2])):
        rest = unit_rows[start:]
        count = _units_to_take(rest, share * total, floor_rows, floor_units)
        # Leave a Unit for each part still to fill: after the Validation part, the
        # Confirmation and Training parts; after the Confirmation part, the Training part.
        if part == VALIDATION:
            parts_still_to_fill = 2
        else:
            parts_still_to_fill = 1
        count = min(count, len(rest) - parts_still_to_fill)
        parts[start:start + count] = part
        start += count
    return parts


def _holds_floors(rows: int, units: int, floors: dict[str, int] | None) -> bool:
    """Whether a stratum of `rows` rows and `units` Units holds its floors in both held-out
    parts, with as much again for the Training part."""
    if floors is None:
        return False
    return rows >= FLOOR_HOLDING * floors["rows"] and units >= FLOOR_HOLDING * floors["units"]


def _is_below_floors(rows: int, units: int, floors: dict[str, int]) -> bool:
    """Whether a held-out part's `rows` rows and `units` Units of a stratum fall below its
    floors."""
    return rows < floors["rows"] or units < floors["units"]


def _units_to_take(unit_rows: np.ndarray, share_rows: float, floor_rows: int,
                   floor_units: int) -> int:
    """How many of the Units, in order, make a part: those whose rows' midpoint falls within
    its share, then more until it holds `floor_rows` rows and `floor_units` Units."""
    reached = np.cumsum(unit_rows)
    count = int(np.searchsorted(reached - unit_rows / 2, share_rows))
    if floor_rows > 0:
        count = max(count, int(np.searchsorted(reached, floor_rows)) + 1)
    return max(count, floor_units)


def _units_shape_drawn(rows: _Rows, options: dict[str, object],
                       rng: np.random.Generator) -> _Drawn:
    """One draw of the Unit shapes: each Unit's part, given to its rows."""
    unit_part = _units_drawn(rows, options, rng)
    no_rows = np.zeros(rows.count, dtype=bool)
    return _Drawn(part=unit_part[rows.units], buffer=no_rows, unit_held_out=no_rows.copy(),
                  cut_dates={}, held_out_blocks=0)


# --- The person's own column --------------------------------------------------------------

def _column_drawn(columns: Mapping[str, pd.Series], rows: _Rows,
                  options: dict[str, object]) -> _Drawn:
    """The parts `partition_map` gives each value of `partition_column`; refused if a value,
    or a missing value, goes to no part. Under `hold_out_units`, a Unit with rows in a
    held-out part has its Training rows left out."""
    column = options["partition_column"]
    codes, levels = _codes_and_levels(columns[column])
    level_part = np.full(len(levels), -1, dtype=np.int8)
    for code, part_name in enumerate(PARTS):
        for value in options["partition_map"][part_name]:
            if value in levels:
                level_part[levels.index(value)] = code
    unsent = [levels[code] for code in np.unique(codes) if level_part[code] < 0]
    if unsent:
        refuse(f"The partition_map sends {number_text(len(unsent))} value(s) of {column} to "
               "no part, "
               f"such as {', '.join(unsent[:5])}. Add each to the training, validation or "
               "confirmation list.")
    part = level_part[codes]
    unit_held_out = np.zeros(rows.count, dtype=bool)
    if options["hold_out_units"]:
        has_held_out = np.zeros(rows.unit_count, dtype=bool)
        has_held_out[rows.units[part != TRAINING]] = True
        unit_held_out = has_held_out[rows.units] & (part == TRAINING)
    return _Drawn(part=part, buffer=np.zeros(rows.count, dtype=bool),
                  unit_held_out=unit_held_out, cut_dates={}, held_out_blocks=0)


# --- Drawing under the rule written beforehand --------------------------------------------

def _drawn_by_rule(rows: _Rows, method: str, blocks: _Blocks | None,
                   options: dict[str, object], seed: int) -> tuple[_Drawn, int, bool | None]:
    """The draw kept, how many were drawn, and whether it met the redraw rule: draws are made
    until one meets the rule, up to its most; if none does, the one that fails the fewest of
    its checks, then the one with the smallest standardized mean difference. With no rule,
    one draw."""
    rule = options["rebalance"]
    most_draws = 1
    if rule is not None:
        most_draws = rule["max_draws"]
    best = None
    best_shortfall = None
    for draw in range(most_draws):
        rng = np.random.default_rng([seed, draw])
        if method == "blocked_season":
            drawn = _blocked_drawn(rows, blocks, options, rng)
        else:
            drawn = _units_shape_drawn(rows, options, rng)
        if rule is None:
            return drawn, 1, None
        shortfall = _rule_shortfall(rows, drawn, options)
        if shortfall[0] == 0:
            return drawn, draw + 1, True
        if best_shortfall is None or shortfall < best_shortfall:
            best, best_shortfall = drawn, shortfall
    return best, most_draws, False


def _rule_shortfall(rows: _Rows, drawn: _Drawn, options: dict[str, object]
                    ) -> tuple[int, float]:
    """How far a draw falls short of the redraw rule: how many of its checks fail, and the
    largest standardized mean difference."""
    failures = _rule_failures(rows, drawn, options)
    kept = ~(drawn.buffer | drawn.unit_held_out)
    largest = 0.0
    for numbers in rows.numbers.values():
        for part in HELD_OUT:
            difference = standardized_mean_difference(numbers, drawn.part, TRAINING, part,
                                                      kept=kept)
            largest = max(largest, abs(difference))
    return len(failures), largest


def _rule_failures(rows: _Rows, drawn: _Drawn, options: dict[str, object]) -> list[str]:
    """Each check of the redraw rule a draw fails, in words with its value: each floor of
    each stratum that holds them, each stratum's share in each held-out part, and each
    standardized mean difference."""
    rule = options["rebalance"]
    kept = ~(drawn.buffer | drawn.unit_held_out)
    rows_in, units_in = _cells_of(rows, drawn.part, kept)
    failures = []
    if rule["floors_met"]:
        failures += _floors_failures(rows, rows_in, units_in, options["floors"])
    shares = rows_in / np.maximum(rows_in.sum(axis=1, keepdims=True), 1)
    whole = rows_in.sum(axis=0) / rows_in.sum()
    for part in HELD_OUT:
        for stratum, name in enumerate(rows.stratum_names):
            gap = abs(shares[part, stratum] - whole[stratum])
            if gap > rule["max_share_gap"]:
                failures.append(
                    f"the stratum {name} is "
                    f"{percent_text(shares[part, stratum])} of the "
                    f"{PARTS[part].capitalize()} part against "
                    f"{percent_text(whole[stratum])} of all rows, a share gap "
                    f"of {number_text(gap)}, above the rule's limit "
                    f"({number_text(rule['max_share_gap'])})")
    for column, numbers in rows.numbers.items():
        for part in HELD_OUT:
            difference = abs(standardized_mean_difference(numbers, drawn.part, TRAINING, part,
                                                          kept=kept))
            if difference > rule["max_abs_smd"]:
                failures.append(
                    f"the standardized mean difference of {column} between the Training "
                    f"and {PARTS[part].capitalize()} parts is {number_text(difference)}, "
                    f"above the rule's limit ({number_text(rule['max_abs_smd'])})")
    return failures


def _cells_of(rows: _Rows, part: np.ndarray, kept: np.ndarray) -> tuple[np.ndarray,
                                                                          np.ndarray]:
    """The kept rows and distinct Units of each part (by row) and stratum (by column)."""
    stratum_count = len(rows.stratum_names)
    cells = part[kept].astype(np.int64) * stratum_count + rows.strata[kept]
    cell_count = len(PARTS) * stratum_count
    rows_in = np.bincount(cells, minlength=cell_count).reshape(len(PARTS), stratum_count)
    units_in = _distinct_counts(cells, rows.units[kept], cell_count)
    return rows_in, units_in.reshape(len(PARTS), stratum_count)


def _floors_failures(rows: _Rows, rows_in: np.ndarray, units_in: np.ndarray,
                     floors: dict[str, int] | None) -> list[str]:
    """Each held-out part of a stratum that holds the floors yet falls below them, in
    words with its rows and Units."""
    if floors is None:
        return []
    failures = []
    for stratum, name in enumerate(rows.stratum_names):
        if not _holds_floors(int(rows_in[:, stratum].sum()), int(units_in[:, stratum].sum()),
                             floors):
            continue
        for part in HELD_OUT:
            part_rows, part_units = int(rows_in[part, stratum]), int(units_in[part, stratum])
            if _is_below_floors(part_rows, part_units, floors):
                failures.append(
                    f"the {PARTS[part].capitalize()} part holds {count_of(part_rows, 'row')} "
                    f"and {count_of(part_units, 'Unit')} of the stratum {name}, below the "
                    f"floors of {count_of(floors['rows'], 'row')} and "
                    f"{count_of(floors['units'], 'Unit')}")
    return failures


def standardized_mean_difference(numbers: np.ndarray, codes: np.ndarray, first: int,
                                 second: int, *, kept: np.ndarray | None = None) -> float:
    """The mean of the rows coded `first` less the mean of those coded `second`, over their
    pooled spread (Austin 2009), on the kept rows (all rows by default) with a value. `codes`
    are whole numbers from 0, one per row, such as each row's part or group."""
    usable = ~np.isnan(numbers)
    if kept is not None:
        usable &= kept
    if not usable.any():
        return 0.0
    centred = numbers[usable] - numbers[usable].mean()
    used_codes = codes[usable]
    size = max(first, second) + 1
    counts = np.bincount(used_codes, minlength=size)
    sums = np.bincount(used_codes, weights=centred, minlength=size)
    squares = np.bincount(used_codes, weights=centred**2, minlength=size)
    if counts[first] < 2 or counts[second] < 2:
        return 0.0
    means = sums / np.maximum(counts, 1)
    variances = (squares - counts * means**2) / np.maximum(counts - 1, 1)
    pooled = math.sqrt((variances[first] + variances[second]) / 2)
    if pooled == 0:
        return 0.0
    return float((means[first] - means[second]) / pooled)


# --- The record ---------------------------------------------------------------------------

def _split_from_draw(name: str, method: str, rows: _Rows, drawn: _Drawn,
                     options: dict[str, object], seed: int, *, draws: int,
                     rule_met: bool | None) -> Split:
    """The Split, from the draw kept: its parts, weights, tables, checks and sentence."""
    left_out = drawn.buffer | drawn.unit_held_out
    kept = ~left_out
    rows_in, units_in = _cells_of(rows, drawn.part, kept)
    training_rows = int(((drawn.part == TRAINING) & ~drawn.unit_held_out).sum())
    energy_distances, samples = _energy_distances(rows, drawn.part, kept, seed)
    return Split(
        name=name, method=method,
        part=pd.Series(pd.Categorical.from_codes(drawn.part, categories=list(PARTS))),
        units=rows.units,
        left_out=left_out, weights=_weights_of(rows, drawn.part, kept, rows_in),
        seed=seed, draws=draws, rule_met=rule_met,
        coverage=_coverage_of(rows, rows_in, units_in, options["floors"]),
        merges=rows.merges, checks=_checks_of(rows, drawn.part, kept),
        energy_distances=energy_distances, buffer_rows=int(drawn.buffer.sum()),
        buffer_share_of_training=float(drawn.buffer.sum() / max(training_rows, 1)),
        rows_of_units_held_out=int(drawn.unit_held_out.sum()),
        units_in_more_than_one_part=_units_in_several_parts(rows, drawn.part, kept),
        rows_dated_in_another_part=drawn.rows_dated_in_another_part,
        cut_dates=drawn.cut_dates, held_out_blocks=drawn.held_out_blocks,
        samples=rows.samples + samples,
        sentence=_confirmation_sentence(method, options, drawn),
        rule_failures=_rule_failures_of_kept_draw(rows, drawn, options, rule_met))


def _rule_failures_of_kept_draw(rows: _Rows, drawn: _Drawn, options: dict[str, object],
                   rule_met: bool | None) -> list[str]:
    """Each check of the redraw rule the draw kept fails, in words; none unless it failed."""
    if rule_met is not False:
        return []
    return _rule_failures(rows, drawn, options)


def _weights_of(rows: _Rows, part: np.ndarray, kept: np.ndarray,
                rows_in: np.ndarray) -> np.ndarray:
    """Each kept row's stratum weight, its stratum's share of all kept rows over its share of
    the row's part, so a weighted score estimates the real mix (Cochran 1977); 0 for a row
    left out."""
    whole = rows_in.sum(axis=0) / rows_in.sum()
    within = rows_in / np.maximum(rows_in.sum(axis=1, keepdims=True), 1)
    table = np.divide(whole, within, out=np.zeros_like(within), where=within > 0)
    weights = table[part, rows.strata].astype(np.float32)
    weights[~kept] = 0
    return weights


def _coverage_of(rows: _Rows, rows_in: np.ndarray, units_in: np.ndarray,
                 floors: dict[str, int] | None) -> pd.DataFrame:
    """The coverage table: the kept rows and Units of each part and stratum, the stratum's
    share of the part, and whether a held-out part holds too few to judge the stratum on."""
    records = []
    for part, part_name in enumerate(PARTS):
        part_rows = max(int(rows_in[part].sum()), 1)
        for stratum, stratum_name in enumerate(rows.stratum_names):
            too_small = (part != TRAINING and floors is not None
                         and _is_below_floors(int(rows_in[part, stratum]),
                                              int(units_in[part, stratum]), floors))
            records.append({"part": part_name, "stratum": stratum_name,
                            "rows": int(rows_in[part, stratum]),
                            "units": int(units_in[part, stratum]),
                            "share_of_part": float(rows_in[part, stratum] / part_rows),
                            "too_small_to_judge": bool(too_small)})
    return pd.DataFrame(records)


def _units_in_several_parts(rows: _Rows, part: np.ndarray, kept: np.ndarray) -> int:
    """How many Units have kept rows in more than one part."""
    parts_of_units = _distinct_counts(rows.units[kept], part[kept].astype(np.int64),
                                      rows.unit_count)
    return int((parts_of_units > 1).sum())


def _checks_of(rows: _Rows, part: np.ndarray, kept: np.ndarray) -> pd.DataFrame:
    """The match checks, Target-blind and as sizes: per number column, the standardized mean
    difference and the two-sample KS statistic; per category column, the largest gap
    between the parts' shares of a level; each the Training part against each held-out
    part."""
    records = []
    for other in HELD_OUT:
        compared = f"training and {PARTS[other]}"
        for column, numbers in rows.numbers.items():
            records.append({"column": column, "compared": compared,
                            "standardized_mean_difference":
                                standardized_mean_difference(numbers, part, TRAINING, other,
                                                             kept=kept),
                            "ks_statistic": _ks_statistic(numbers, part, kept, other),
                            "largest_share_gap": np.nan})
        for column, codes in rows.categories.items():
            records.append({"column": column, "compared": compared,
                            "standardized_mean_difference": np.nan, "ks_statistic": np.nan,
                            "largest_share_gap": _largest_share_gap(codes, part, kept, other)})
    return pd.DataFrame(records, columns=["column", "compared", "standardized_mean_difference",
                                          "ks_statistic", "largest_share_gap"])


def _ks_statistic(numbers: np.ndarray, part: np.ndarray, kept: np.ndarray,
                  other: int) -> float:
    """The two-sample KS statistic between the Training part's values and the `other`
    part's, on the kept rows with a value; NaN where either part has none."""
    usable = kept & ~np.isnan(numbers)
    training = numbers[usable & (part == TRAINING)]
    held_out = numbers[usable & (part == other)]
    if len(training) == 0 or len(held_out) == 0:
        return float("nan")
    return float(ks_2samp(training, held_out).statistic)


def _largest_share_gap(codes: np.ndarray, part: np.ndarray, kept: np.ndarray,
                       other: int) -> float:
    """The largest gap, as a share, between the Training part's and the `other` part's
    shares of any level of a category column."""
    level_count = int(codes.max()) + 1
    training = np.bincount(codes[kept & (part == TRAINING)], minlength=level_count)
    held_out = np.bincount(codes[kept & (part == other)], minlength=level_count)
    if training.sum() == 0 or held_out.sum() == 0:
        return float("nan")
    return float(np.abs(training / training.sum() - held_out / held_out.sum()).max())


def _energy_distances(rows: _Rows, part: np.ndarray, kept: np.ndarray,
                      seed: int) -> tuple[dict[str, float | None], list[Sample]]:
    """One energy distance (Szekely and Rizzo 2013) between the Training part and each
    held-out part, over every number check column standardized, on a stated sample of each
    part; None with no number check column. And the samples drawn. An energy distance is one
    number for how far apart two sets of rows lie over all those columns at once: 0 when
    they are spread alike, larger the more they differ."""
    if not rows.numbers:
        return {PARTS[other]: None for other in HELD_OUT}, []
    matrix = np.column_stack([_standardized(numbers) for numbers in rows.numbers.values()])
    complete = kept & ~np.isnan(np.column_stack(list(rows.numbers.values()))).any(axis=1)
    samples = []
    picked = []
    for code in range(len(PARTS)):
        members = np.flatnonzero(complete & (part == code))
        sample = stated_sample(len(members), ENERGY_SAMPLE_ROWS, seed + code)
        picked.append(matrix[members[sample.rows]])
        samples.append(sample)
    distances = {PARTS[other]: _energy_distance(picked[TRAINING], picked[other])
                 for other in HELD_OUT}
    return distances, samples[1:]


def _energy_distance(first: np.ndarray, second: np.ndarray) -> float | None:
    """The energy distance between two samples: twice the mean distance between them, less
    the mean distance within each."""
    if len(first) == 0 or len(second) == 0:
        return None
    between = _mean_distance(first, second)
    return float(2 * between - _mean_distance(first, first) - _mean_distance(second, second))


def _mean_distance(first: np.ndarray, second: np.ndarray) -> float:
    """The mean Euclidean distance between every row of `first` and every row of `second`,
    measured ENERGY_CHUNK_ROWS rows of `first` at a time."""
    total = 0.0
    for start in range(0, len(first), ENERGY_CHUNK_ROWS):
        total += cdist(first[start:start + ENERGY_CHUNK_ROWS], second).sum()
    return total / (len(first) * len(second))


# --- What the Confirmation score means ----------------------------------------------------

def _confirmation_sentence(method: str, options: dict[str, object], drawn: _Drawn) -> str:
    """One plain sentence on what the score on the Confirmation part means, for the shape
    used; under `hold_out_units`, with a last clause on new Units."""
    unseen = "which no model was fitted on or judged by"
    if method == "forward_cycles":
        first_day = drawn.cut_dates["confirmation_from"]
        last_day = drawn.cut_dates["last_day"]
        sentence = (f"The score on the Confirmation part is measured on {first_day} to "
                    f"{last_day}, the latest data, {unseen}: it estimates how a model will do "
                    "over the next year, if that year is like these")
    elif method == "blocked_season":
        blocks = f"{number_text(drawn.held_out_blocks)} {BLOCK_WORDS[options['block']]}"
        sentence = (f"The score on the Confirmation part is measured on {blocks} held out "
                    "from inside the same years the models were fitted on, so it likely "
                    "flatters them: expect a forecast of a new year to score worse")
    elif method == "units_within_segments":
        sentence = (f"The score on the Confirmation part is measured on Units {unseen}, from "
                    "the same span of time: it estimates how a model does on new Units, not in "
                    "a later year")
    elif method == "stratified_random":
        sentence = ("The score on the Confirmation part is measured on rows drawn at random "
                    f"within each Segment, {unseen}: it estimates how a model does on more "
                    "rows like these, and likely flatters it, since rows recorded close "
                    "together are often alike")
    else:
        values = " or ".join(options["partition_map"]["confirmation"])
        sentence = (f"The score on the Confirmation part is measured on the rows whose "
                    f"{options['partition_column']} is {values}, {unseen}: it estimates how a "
                    "model does on rows like those")
    if options["hold_out_units"] and method in ("forward_cycles", "blocked_season", "column"):
        sentence += ("; its Units were kept out of the Training part, so it is also a score "
                     "for new Units")
    return f"{sentence}."
