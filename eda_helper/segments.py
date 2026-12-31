"""Segments: naive Segments by Grouping column and time, supervised Segments on the
Validation part's errors, Segments of rows alike (found by clustering) as description only,
each Segment's error measures, and the best model per Segment.

Segment error measures read the Validation part's rows and each model's predictions for them.
The Confirmation part is scored once, elsewhere. The work runs in this order:

1. `large_misses_of` marks each row a model misses by more than its 90th-percentile miss.
2. The Segments: `naive_segments_of` (each Grouping column, and each by span of time),
   `scan_segments_of` and `tree_segments_of` (the supervised Segments, always built, where
   the large misses gather), and `cluster_segments_of` (Segments of rows alike in their
   Predictors, found by k-means clustering, as description only).
3. `segment_table_of` gives one model's measures in every Segment, by
   `error_measures_of` (the one function for a Segment's error measures), each with an
   interval resampling whole Units; `error_statistics_of` gives the same measures for a
   caller that measures more on the same resamples, as the models' overall scores do and
   `segment_tables_of` does, building every compared model's table on each Segment's one
   set of resamples. It ranks only Segments with at least 100 Validation rows and 5
   Units, never one found by clustering, adjusts their p-values by Benjamini-Hochberg, and
   marks the worst-looking one, which `winners_curse_sentence` cautions about. A Segment's
   measures count each row once; the models' overall scores (`suite_models`) weigh theirs by
   the Split's stratum weights, through the same measures (`error_statistics_of`).
4. `best_models_of` chooses the best model overall and in each ranked Segment from every
   model's table; a Segment that isn't ranked uses the overall best. `leaderboard_of` ranks
   every model by the same rule, marks each family's best and the models tied with the
   winner, and names the ones the Confirmation part checks.

The misses are summed up by medians and percentiles, never by a mean alone (Gneiting
2011). Memory holds a few copies of one column per row (about 100 bytes a row), and each
Segment's intervals measure their resamples a batch at a time, as weights, within
`intervals.WEIGHT_CELLS`, and their models a group at a time, within `MODEL_ROWS_AT_ONCE`.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import MiniBatchKMeans
from sklearn.tree import DecisionTreeRegressor

from . import segments_best_level, segments_detectable, segments_survival
from .artifacts import json_number_of
from .cache import (
    RowsByLevel, code_slices_of, exact_quantiles, read_column_entry, read_column_index,
    read_rows_by_level, rows_by_level_of, stated_sample, write_rows_by_level,
)
from .clean_dataset import open_clean_dataset
from .intervals import (benjamini_hochberg_adjusted, check_weights,
                        estimates_with_unit_intervals_of, resampled_quantiles_of, unit_codes_of,
                        weighted_quantiles_of)
from .records import Claim, LedgerEntry, Sample, StepResult
from .wording import count_of
from .refusals import refuse
from .suite_tests import ledger_id_of
from .suite_transforms import is_number_dtype, numbers_of
from .text import TINY_NUMBER, number_text, percent_text

SEGMENT_TEST_METHOD = "share of large misses (segments.segment_table_of)"
FIXED_SHARE = "The interval treats the observed overall share as fixed."
# A yes/no Target's column of the share of large misses less the share its chances expect.
LARGE_MISS_EXCESS = "large_miss_excess"

# The share of the overall misses a large miss lies beyond: the 90th percentile.
LARGE_MISS_QUANTILE = 0.9
# The floors a Segment must meet in the Validation part to be ranked, and to have a model of
# its own: below either, it uses the model chosen best overall.
FLOOR_ROWS = 100
FLOOR_UNITS = 5
# The most models times rows of a Segment measured in one pass over its resamples. Each model
# keeps its misses in order, about 32 bytes a row, until the pass ends: about 32 MB here.
MODEL_ROWS_AT_ONCE = 2**20
# The tree on the errors: how deep it grows, and the smallest share of the rows a leaf holds
# (SliceLine's n/100, Sagadeeva and Boehm 2021), never under FLOOR_ROWS.
TREE_DEPTH = 3
TREE_LEAF_SHARE = 0.01
# The scan: how many equal-count bins a number column is cut into, and how many of the
# Segments it finds it keeps, those with the largest score first.
SCAN_BINS = 5
SCAN_TOP = 10
# The Segments found by clustering the Predictors: how many, and the most rows of the stated
# sample they are found on before every row is placed in one.
CLUSTERS = 5
CLUSTER_SAMPLE_ROWS = 100_000
# The prefix of each best-models table's Artifact id (`best_models_of`'s table), for a Target
# and, for a Target of classes, one of its classes.
BEST_MODELS_PREFIX = "table:best-models"
# The modules that each add Report lines to every Segment beyond its error measures: the
# detectable difference, the best level and time to event.
READINGS = (segments_detectable, segments_best_level, segments_survival)
# Those of `READINGS` whose columns `segment_table_of` adds, read from its table alone. The
# best level's columns need the Target's `better` direction, so a caller adds them
# (`segments_best_level.columns_of`). No step does yet.
TABLE_READINGS = (segments_detectable, segments_survival)
CONTRAST_COLUMNS = ["column", "group median", "rest median", "description"]
WHOLE_GROUP_TEXT = "The group contains every row in the comparison."
# What the row of a Segment found by clustering says, in place of a rank.
CLUSTER_NOTE = ("A Segment of rows alike in their Predictors, found by clustering, describes "
                "Validation rows like these: it shows how the models miss for them, isn't "
                "ranked or used to find where they miss, and uses the model chosen best "
                "overall.")
# What a ranked Segment the tree or the scan found says beside its p-value in a table scored
# on the Validation part (`found_note_of` gives each part's).
FOUND_NOTE = ("Searching these same Validation rows for large misses can make the p-value "
              "look too small. The adjustment counts every group the scan scored. The "
              "groups the tree looked at and didn't keep aren't counted. Confirmation "
              "scores the Segment on rows the search never saw.")
# The share of the largest actual value below which two misses differ by rounding alone.
MISS_ROUNDING = 64 * np.finfo(np.float64).eps
# The level a missing value of a Grouping column or a scanned column is shown as.
MISSING_GROUP = "missing"
# A lower bound's sign read from the column's side, as a rule writes it: "3.5 < staff" is
# "staff > 3.5".
FLIPPED_SIGNS = {"<": ">", "≤": "≥"}


@dataclass(frozen=True, kw_only=True)
class SegmentCondition:
    """One condition of a tree's or scan's Segment, as data, so `rows_meeting` can find the
    Segment's rows again in other rows, such as the Confirmation part's. `column` is the
    column it tests. `levels` are the values it keeps, as text, as a Segment's name writes
    them ("missing" for a missing value): a category column's values, or a number column's
    missing value alone. Otherwise, for a number column, `levels` is None, and the condition
    keeps values from `low` to `high` (None where that end is open), each end kept where
    `low_included` or `high_included` says so, and a missing value where `missing` says
    so."""

    column: str
    levels: list[str] | None = None
    low: float | None = None
    high: float | None = None
    low_included: bool = False
    high_included: bool = False
    missing: bool = False


PeriodReader = Callable[[np.ndarray | None], pd.Series]


class _PeriodColumnRows:
    """Cache the sorted positions of one Period column during a traversal."""

    def __init__(self, readers: Mapping[str, PeriodReader]) -> None:
        self._readers = readers
        self._held: tuple[str, np.ndarray] | None = None

    def levels_of(self, name: str) -> tuple[np.ndarray, list[str]]:
        period = self._readers[name](None)
        return _with_missing_label(period.cat.codes.to_numpy(), list(period.cat.categories))

    def matches_level(self, name: str, code: int, positions: np.ndarray) -> bool:
        """Check only the given positions against a level in the saved column."""
        period = self._readers[name](positions)
        raw_code = -1 if code == len(period.cat.categories) else code
        return bool(np.all(period.cat.codes.to_numpy() == raw_code))

    def ordered(self, name: str) -> np.ndarray:
        if self._held is not None and self._held[0] == name:
            return self._held[1]
        self._held = None
        codes, _ = self.levels_of(name)
        order = np.argsort(codes, kind="stable")
        self._held = name, order
        return order


@dataclass(frozen=True, kw_only=True)
class _PeriodRows:
    """A Period level's slice of one column's sorted positions."""

    source: _PeriodColumnRows
    name: str
    code: int
    start: int
    stop: int

    def __len__(self) -> int:
        return self.stop - self.start

    def positions(self) -> np.ndarray:
        return self.source.ordered(self.name)[self.start:self.stop]

    def matches(self, positions: np.ndarray) -> bool:
        """Whether the sorted, distinct positions cover exactly this level's rows."""
        return (len(positions) == len(self) and positions[0] >= 0
                and bool(np.all(positions[1:] > positions[:-1]))
                and self.source.matches_level(self.name, self.code, positions))


@dataclass(frozen=True, kw_only=True)
class Segment:
    """A group of Validation rows analysed apart from the rest. `name` says which rows, in
    plain words, such as "site = harbour" or "site in {harbour} and staff > 7.5"; `kind` is
    "naive" (a Grouping column, or one by time), "tree" (a leaf of the tree on the errors),
    "scan" (one column's value, or two columns' values together), "unusual" (marked by the
    Training scorer), or "cluster" (rows alike in their Predictors, as description only);
    `columns` are the columns it
    is made from; and
    `rows` holds its membership and `positions` gives its ordered row positions. A tree's or
    scan's Segment also keeps its rule as data, in `conditions`, one per column it tests
    (none for a tree that never split): `rows_meeting` re-forms it on other rows from them.
    `searched` is how many groups of rows at the floors the scan that found it scored, and 0
    for a Segment no scan found."""

    name: str
    kind: str
    columns: list[str]
    rows: np.ndarray | _PeriodRows
    conditions: list[SegmentCondition] = field(default_factory=list)
    searched: int = 0

    @property
    def positions(self) -> np.ndarray:
        """The Segment's row positions in the part, in their original order."""
        if isinstance(self.rows, _PeriodRows):
            return self.rows.positions()
        return self.rows

    def has_positions(self, positions: np.ndarray) -> bool:
        """Whether the positions match, with no need to sort a Period column again."""
        if isinstance(self.rows, _PeriodRows):
            return self.rows.matches(positions)
        return np.array_equal(self.rows, positions)


UNUSUAL_SEGMENT = "unusual rows"


def unusual_segment_of(positions: np.ndarray) -> Segment | None:
    """Use the marks of a Training-fitted scorer as a Segment of this part."""
    if not len(positions):
        return None
    return Segment(name=UNUSUAL_SEGMENT, kind="unusual", columns=[], rows=positions)


def rows_meeting(table: pd.DataFrame, conditions: list[SegmentCondition]) -> np.ndarray:
    """The positions of the rows of `table` that meet every one of `conditions`, a tree's or
    scan's Segment's rule: how a Segment found on the Validation part is re-formed on other
    rows, such as the Confirmation part's. With no condition, every row."""
    meets = np.ones(len(table), dtype=bool)
    for condition in conditions:
        values = table[condition.column]
        if condition.levels is not None:
            codes, labels = _codes_and_labels_of(values.to_numpy())
            meets &= np.isin(np.array(labels, dtype=object)[codes], condition.levels)
            continue
        meets &= _in_range(values.to_numpy(dtype=float), condition)
    return np.flatnonzero(meets)


def _in_range(numbers: np.ndarray, condition: SegmentCondition) -> np.ndarray:
    """Whether each of `numbers` is in the range `condition` keeps."""
    within = ~np.isnan(numbers)
    if condition.low is not None and condition.low_included:
        within &= numbers >= condition.low
    if condition.low is not None and not condition.low_included:
        within &= numbers > condition.low
    if condition.high is not None and condition.high_included:
        within &= numbers <= condition.high
    if condition.high is not None and not condition.high_included:
        within &= numbers < condition.high
    if condition.missing:
        within |= np.isnan(numbers)
    return within


# The folder of a run that keeps its index of rows, with a folder for each Clean dataset.
ROW_INDEX_FOLDER = "row-index"


class RowIndex:
    """The rows of the Clean dataset in the folder `dataset`, by Segment: the rows
    `rows_meeting` finds, with each column searched once. The first condition on a column
    sorts its rows by level (`cache.RowsByLevel`), and every later one, nested or not, reads
    that. `kept` is the run's folder, where the sorted rows are kept for a later sitting, or
    None to hold them in memory alone."""

    def __init__(self, dataset: Path, kept: Path | None) -> None:
        self._dataset = dataset
        self._kept = None if kept is None else kept / ROW_INDEX_FOLDER / dataset.name
        self._columns: dict[str, RowsByLevel] = {}

    def rows_of(self, conditions: list[SegmentCondition], *, within: np.ndarray | None = None
                ) -> np.ndarray:
        """The positions of the rows that meet every one of `conditions`, in the Clean
        dataset's order: of every row, or of those at the positions `within`, in order, such as
        the rows of the branch above. With no condition, all of them."""
        if within is not None:
            for condition in conditions:
                column = self._column(condition.column)
                within = within[_levels_meeting(column, condition)[column.codes[within]]]
            return within
        if not conditions:
            return np.arange(read_column_index(self._dataset)["rows"])
        asked = []
        for condition in conditions:
            column = self._column(condition.column)
            asked.append((column, _levels_meeting(column, condition)))
        # The fewest rows first, so the others are read at those alone.
        asked.sort(key=lambda each: each[0].row_count_of(each[1]))
        column, chosen = asked[0]
        rows = column.positions_of(chosen)
        for column, chosen in asked[1:]:
            rows = rows[chosen[column.codes[rows]]]
        return rows

    def levels_of(self, name: str) -> tuple[np.ndarray, list[str]]:
        """The category column `name`: each row's level as a code, and the levels the codes
        stand for, as a condition's `levels` name them, MISSING_GROUP among them where a row
        has none."""
        column = self._column(name)
        levels = column.label_index.unique()
        if len(levels) == len(column.labels):
            return column.codes, column.labels
        # A value that reads as a missing one shares its level.
        return levels.get_indexer(column.labels)[column.codes], levels.tolist()

    def _column(self, name: str) -> RowsByLevel:
        """The rows of the column `name` by level: held, read back, or made and kept."""
        if name not in self._columns:
            self._columns[name] = self._read_or_make(name)
        return self._columns[name]

    def _read_or_make(self, name: str) -> RowsByLevel:
        """Read the rows of the column `name` from the run's folder, or sort them and keep
        them there."""
        if self._kept is None:
            return _rows_by_level_in(self._dataset, name)
        file = read_column_entry(self._dataset, name)["file"]
        from_file = read_rows_by_level(self._kept, file)
        if from_file is not None:
            return from_file
        in_memory = _rows_by_level_in(self._dataset, name)
        write_rows_by_level(self._kept, file, in_memory)
        # Read back, so the rows are mapped from the files and not held in memory. The files
        # of a dataset with no row can't be mapped.
        from_file = read_rows_by_level(self._kept, file)
        return in_memory if from_file is None else from_file


def _rows_by_level_in(dataset: Path, name: str) -> RowsByLevel:
    """The rows of the column `name` of `dataset` by level, labelled as `rows_meeting` labels
    them."""
    values = open_clean_dataset(dataset, [name])[name]
    if isinstance(values.dtype, pd.CategoricalDtype):
        codes, labels = _with_missing_label(values.cat.codes.to_numpy(),
                                            values.cat.categories.astype(str).tolist())
        return rows_by_level_of(codes, labels=labels)
    if not is_number_dtype(values.dtype):
        codes, labels = _codes_and_labels_of(values.to_numpy())
        return rows_by_level_of(codes, labels=labels)
    codes, numbers = pd.factorize(values.to_numpy(), sort=True)
    if (codes == -1).any():
        codes = np.where(codes == -1, len(numbers), codes)
        numbers = np.append(numbers, np.nan)
    return rows_by_level_of(codes, numbers=numbers)


def _levels_meeting(column: RowsByLevel, condition: SegmentCondition) -> np.ndarray:
    """Which of the levels of `column` the `condition` on it keeps."""
    if condition.levels is None:
        if column.numbers is None:
            raise ValueError(f"{condition.column} isn't a column of numbers, so it has no "
                             "range to keep.")
        return _in_range(column.numbers, condition)
    if column.numbers is not None:
        chosen = np.isnan(column.numbers) & (MISSING_GROUP in condition.levels)
        if condition.levels != [MISSING_GROUP]:
            chosen |= np.isin(column.numbers.astype(str), condition.levels)
        return chosen
    chosen = np.zeros(len(column.labels), dtype=bool)
    levels = column.label_index.get_indexer_for(condition.levels)
    chosen[levels[levels >= 0]] = True
    return chosen


def error_measures_of(actual: np.ndarray, predicted: np.ndarray, units: np.ndarray,
                      seed: int, *, level: float, overall_p90: float | None = None,
                      yes_no: bool = False, weights: np.ndarray | None = None
                      ) -> dict[str, tuple[float, float, float]]:
    """A Segment's error measures, each by name as its estimate and its interval at
    confidence `level` resampling whole Units (`intervals.unit_resampled_intervals_of`, seeded
    by `seed`, a batch of resamples measured at once): the one function for a Segment's error
    measures.
    `actual` and `predicted` are the Segment's Validation rows, and `units` each row's Unit.

    For a number Target: `median_error`, the median of how far each prediction misses;
    `p90_error`, the 90th percentile of those misses; `large_miss_share`, the share of rows
    missed by more than `overall_p90`, the 90th-percentile miss over every Validation row
    (the rows' own when not given); `bias`, the median of actual less predicted, above 0
    where the model predicts too low; and `skill`, 1 less the summed misses over the summed
    distances from the Segment's own median, so 0 says the model does no better here than
    that median would. For a yes/no Target (`yes_no`, `actual` 0 or 1 and `predicted` each
    row's chance of a yes): `auc`, the share of yes-and-no pairs the chances put in the
    right order; `calibration`, the share of yes less the mean chance; and
    `large_miss_share`. Every quantile is `cache.exact_quantiles`'s.

    `weights`, each row's weight above 0, such as the Split's stratum weights, weighs every
    measure: each quantile is `intervals.weighted_quantiles_of`'s, each share, sum and mean
    is weighted, and a yes-and-no pair counts as the two rows' weights multiplied, so a
    score over rows drawn in other shares than the real mix estimates the real mix's. Each
    resample keeps its rows' weights. Without them, every row counts once.

    Rows of one Unit give each estimate with no interval, `(estimate, nan, nan)`."""
    statistics = error_statistics_of(actual, predicted, units, overall_p90=overall_p90,
                                     yes_no=yes_no, weights=weights)
    return estimates_with_unit_intervals_of(statistics, units, seed, level)


def error_statistics_of(actual: np.ndarray, predicted: np.ndarray, units: np.ndarray, *,
                        overall_p90: float | None = None, yes_no: bool = False,
                        weights: np.ndarray | None = None
                        ) -> Callable[[np.ndarray], dict[str, np.ndarray]]:
    """A Segment's error measures (`error_measures_of` says which) as one function of a batch
    of Unit resamples' counts (`intervals.unit_resampled_intervals_of`), giving each
    measure on every resample at once: what `error_measures_of` measures, for a caller that
    measures more on the same resamples, as the models' scores do. Refuses rows it can't
    measure, as `error_measures_of` does."""
    # The one model measured, under a name that only keys it here.
    statistics = _error_statistics_by_model_of(
        actual, {"model": predicted}, units, overall_p90s={"model": overall_p90},
        yes_no=yes_no, weights=weights)

    def measures_of(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        return statistics(unit_counts)["model"]

    return measures_of


def _error_statistics_by_model_of(actual: np.ndarray, predictions: Mapping[str, np.ndarray],
                                  units: np.ndarray, *,
                                  overall_p90s: Mapping[str, float | None], yes_no: bool,
                                  weights: np.ndarray | None
                                  ) -> Callable[[np.ndarray], dict[str, dict[str, np.ndarray]]]:
    """`error_statistics_of`'s measures of the same rows for each model of `predictions`, by
    model, as one function of a batch of Unit resamples' counts: what every model shares, the
    rows' Units and the actual values in order, is worked out once for them all. Each model's
    large misses are those above its own in `overall_p90s`, or its rows' own where that is
    None."""
    cut_offs = {}
    for model, predicted in predictions.items():
        _check_rows(actual, predicted, units, yes_no, weights)
        cut_off = overall_p90s[model]
        if cut_off is None:
            cut_off = p90_miss_of(actual - predicted, weights)
        cut_offs[model] = cut_off
    resampled_measures_of = (_resampled_yes_no_measures_of if yes_no
                             else _resampled_number_measures_of)
    return resampled_measures_of(actual, predictions, unit_codes_of(units), cut_offs, weights)


def _weighted(values: np.ndarray, weights: np.ndarray | None) -> np.ndarray:
    """`values` times each row's weight, or `values` as they are with no weights."""
    if weights is None:
        return values
    return values * weights


def _resampled_number_measures_of(actual: np.ndarray, predictions: Mapping[str, np.ndarray],
                                  unit_codes: np.ndarray, overall_p90s: Mapping[str, float],
                                  weights: np.ndarray | None
                                  ) -> Callable[[np.ndarray], dict[str, dict[str, np.ndarray]]]:
    """A number Target's error measures for each model on every resample of a batch at once,
    from the resamples' Unit counts (`intervals.unit_resampled_intervals_of`), each the same
    as the measure's own statistic on the resample's rows, weighted by `weights` where given.
    A sum over a resample's rows is the sum over its Units of each Unit's own sum times the
    times it was drawn. A miss that rounding alone could make counts as 0, so two models that
    both predict every row tie."""
    unit_rows = np.bincount(unit_codes, weights=weights)
    rounding = MISS_ROUNDING * max(float(actual.max()), -float(actual.min()))
    actual_quantiles_of = resampled_quantiles_of(actual, unit_codes, [0.5], row_weights=weights)

    def model_measures_of(predicted: np.ndarray, overall_p90: float
                          ) -> Callable[[np.ndarray, np.ndarray], dict[str, np.ndarray]]:
        """One model's measures of a batch, given also each resample's summed distance of the
        actual values from their median."""
        misses = actual - predicted
        misses[np.abs(misses) <= rounding] = 0.0
        sizes = np.abs(misses)
        unit_large_misses = np.bincount(unit_codes,
                                        weights=_weighted(sizes > overall_p90, weights))
        unit_misses = np.bincount(unit_codes, weights=_weighted(sizes, weights))
        size_quantiles_of = resampled_quantiles_of(
            sizes, unit_codes, [0.5, LARGE_MISS_QUANTILE], row_weights=weights)
        miss_quantiles_of = resampled_quantiles_of(misses, unit_codes, [0.5],
                                                   row_weights=weights)

        def measures_of(unit_counts: np.ndarray, spread: np.ndarray) -> dict[str, np.ndarray]:
            median_error, p90_error = size_quantiles_of(unit_counts)
            with np.errstate(invalid="ignore", divide="ignore"):
                skill = 1 - unit_counts @ unit_misses / spread
            return {"median_error": median_error, "p90_error": p90_error,
                    "large_miss_share": (unit_counts @ unit_large_misses
                                         / (unit_counts @ unit_rows)),
                    "bias": miss_quantiles_of(unit_counts)[0],
                    "skill": np.where(spread == 0, math.nan, skill)}

        return measures_of

    statistics_by_model = {model: model_measures_of(predicted, overall_p90s[model])
                           for model, predicted in predictions.items()}

    def measures_by_model_of(unit_counts: np.ndarray) -> dict[str, dict[str, np.ndarray]]:
        median_actual = actual_quantiles_of(unit_counts)[0]
        row_weights = _weighted(np.take(unit_counts, unit_codes, axis=1), weights)
        spread = (np.abs(actual - median_actual[:, np.newaxis]) * row_weights).sum(axis=1)
        return {model: measures_of(unit_counts, spread)
                for model, measures_of in statistics_by_model.items()}

    return measures_by_model_of


def _resampled_yes_no_measures_of(actual: np.ndarray, predictions: Mapping[str, np.ndarray],
                                  unit_codes: np.ndarray, overall_p90s: Mapping[str, float],
                                  weights: np.ndarray | None
                                  ) -> Callable[[np.ndarray], dict[str, dict[str, np.ndarray]]]:
    """A yes/no Target's error measures for each model on every resample of a batch at once,
    from the resamples' Unit counts, each the same as the measure's own statistic on the
    resample's rows, weighted by `weights` where given: the AUC as `resampled_auc_of` gives
    it."""
    unit_rows = np.bincount(unit_codes, weights=weights)
    unit_yes = np.bincount(unit_codes, weights=_weighted(actual, weights))

    def model_measures_of(predicted: np.ndarray, overall_p90: float
                          ) -> Callable[[np.ndarray], dict[str, np.ndarray]]:
        is_large_miss = np.abs(actual - predicted) > overall_p90
        unit_large_misses = np.bincount(unit_codes, weights=_weighted(is_large_miss, weights))
        unit_chances = np.bincount(unit_codes, weights=_weighted(predicted, weights))
        aucs_of = _resampled_aucs_of(actual, predicted, unit_codes, weights)

        def measures_of(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
            rows = unit_counts @ unit_rows
            return {"auc": aucs_of(unit_counts),
                    "calibration": (unit_counts @ unit_yes / rows
                                    - unit_counts @ unit_chances / rows),
                    "large_miss_share": unit_counts @ unit_large_misses / rows}

        return measures_of

    statistics_by_model = {model: model_measures_of(predicted, overall_p90s[model])
                           for model, predicted in predictions.items()}

    def measures_by_model_of(unit_counts: np.ndarray) -> dict[str, dict[str, np.ndarray]]:
        return {model: measures_of(unit_counts)
                for model, measures_of in statistics_by_model.items()}

    return measures_by_model_of


def resampled_auc_of(actual: np.ndarray, predicted: np.ndarray, units: np.ndarray,
                     weights: np.ndarray | None = None
                     ) -> Callable[[np.ndarray], np.ndarray]:
    """A yes/no Target's AUC alone as one function of a batch of Unit resamples' counts
    (`intervals.unit_resampled_intervals_of`), giving each resample's AUC at once, the same
    as `error_statistics_of`'s, for a caller that reads no other yes/no measure, as the
    permutation importance does. Refuses rows it can't measure, as `error_measures_of`
    does."""
    _check_rows(actual, predicted, units, True, weights)
    return _resampled_aucs_of(actual, predicted, unit_codes_of(units), weights)


def _resampled_aucs_of(actual: np.ndarray, predicted: np.ndarray, unit_codes: np.ndarray,
                       weights: np.ndarray | None) -> Callable[[np.ndarray], np.ndarray]:
    """Each resample's AUC from its Unit counts: for each yes, the no rows with a lower
    chance and half those with the same chance, the pairs the Mann-Whitney U counts, each
    pair counting as its two rows' weights multiplied; no AUC where a resample has no yes
    or no row. Unweighted, every count is a whole number and every tied pair a half, so
    the pairs are counted twice over in whole numbers and halved once: the same float any
    order of summing gives, quicker. Weighted, the same sums run in floats, where doubling
    and halving are exact too, so they give the bytes summing the halves would."""
    order = np.argsort(predicted, kind="stable")
    sorted_codes = unit_codes[order]
    # Where each run of equal chances starts among the rows sorted by chance.
    run_starts = np.flatnonzero(np.concatenate([[True], np.diff(predicted[order]) != 0]))
    any_tie = len(run_starts) < len(predicted)
    is_yes = actual[order].astype(np.int32)
    sorted_weights = None if weights is None else weights[order]

    def aucs_of(unit_counts: np.ndarray) -> np.ndarray:
        sorted_counts = np.take(unit_counts, sorted_codes, axis=1)
        if sorted_weights is None:
            rows = sorted_counts.astype(np.int64, copy=False)
        else:
            rows = (sorted_counts * sorted_weights).astype(np.float64, copy=False)
        if any_tie:
            rows_by_chance = np.add.reduceat(rows, run_starts, axis=1)
            yes_by_chance = np.add.reduceat(rows * is_yes, run_starts, axis=1)
        else:
            rows_by_chance = rows
            yes_by_chance = rows * is_yes
        no_by_chance = rows_by_chance - yes_by_chance
        no_below = np.cumsum(no_by_chance, axis=1) - no_by_chance
        pairs_in_order = (yes_by_chance * (2 * no_below + no_by_chance)).sum(axis=1) / 2
        pairs = yes_by_chance.sum(axis=1) * no_by_chance.sum(axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            auc = pairs_in_order / pairs
        return np.where(pairs == 0, math.nan, auc)

    return aucs_of


def _check_rows(actual: np.ndarray, predicted: np.ndarray, units: np.ndarray,
                yes_no: bool, weights: np.ndarray | None) -> None:
    """Refuse rows `error_measures_of` can't measure: no rows, lengths that differ, a
    missing value, for a yes/no Target an actual value other than 0 or 1 or a chance
    outside 0 to 1, or a weight that isn't a number above 0."""
    if not len(actual) == len(predicted) == len(units):
        refuse(f"A Segment's error measures need one predicted value and one Unit for each "
               f"actual value, and these rows hold {number_text(len(actual))} actual, "
               f"{number_text(len(predicted))} predicted and {number_text(len(units))} "
               "Units.")
    if len(actual) == 0:
        refuse("A Segment's error measures need at least one Validation row, and this "
               "Segment has none.")
    for side, values in (("an actual", actual), ("a predicted", predicted)):
        missing = int(np.count_nonzero(~np.isfinite(values)))
        if missing:
            refuse(f"Error measures need an actual and a predicted value on every row. Here "
                   f"{side} value is missing on {number_text(missing)} of "
                   f"{count_of(len(values), 'row')}.")
    if yes_no and not np.isin(actual, [0, 1]).all():
        refuse("A yes/no Target's actual values must be 0 (no) or 1 (yes), and some here "
               "aren't.")
    if yes_no and not ((predicted >= 0) & (predicted <= 1)).all():
        refuse("A yes/no Target's predictions must be each row's chance of a yes, from 0 to "
               "1, and some here aren't.")
    if weights is not None:
        check_weights(weights, len(actual))
        if not (weights > 0).all():
            refuse("Weighted error measures need each row's weight above 0, and some here are "
                   "0. A row of weight 0 counts for nothing: leave it out of the rows "
                   "measured.")


def p90_miss_of(misses: np.ndarray, weights: np.ndarray | None = None) -> float:
    """The 90th percentile of how far each miss (actual less predicted) lies from 0: a
    90th-percentile miss, weighted by each row's weight in `weights` where given
    (`intervals.weighted_quantiles_of`). The one function for it."""
    if weights is not None:
        return weighted_quantiles_of(np.abs(misses), weights, [LARGE_MISS_QUANTILE])[0]
    return exact_quantiles(np.abs(misses), [LARGE_MISS_QUANTILE])[0]


def naive_segments_of(table: pd.DataFrame, grouping_columns: list[str],
                      time_column: str | None, *,
                      period_columns: Mapping[str, PeriodReader] | None = None
                      ) -> list[Segment]:
    """The naive Segments of the Validation rows in `table`: one for each value of each
    Grouping column, such as "site = harbour", and, with a `time_column`, one for each value
    by each span of time, such as "site = harbour and order_date in 2025-03". A date column's
    span is its calendar month; any other column's values are its spans, such as a Period
    column's Periods. Each `period_columns` reader supplies the column's values on the part
    when given None, or only the positions it is given. Each level forms a separate Segment.
    A missing value is its own value, "missing". Every group is a Segment,
    however small: `segment_table_of` shows each with its rows, Units and periods, and ranks
    only those meeting the floors."""
    found = []
    time_codes, time_names = None, []
    if time_column is not None:
        time_codes, time_labels = _codes_and_labels_of(table[time_column].to_numpy())
        time_names = [_time_name(time_column, table[time_column], label)
                      for label in time_labels]
    for column in grouping_columns:
        codes, labels = _codes_and_labels_of(table[column].to_numpy())
        names = [f"{column} = {label}" for label in labels]
        found += _segments_by_codes(codes, names, [column], "naive")
        if time_codes is not None:
            crossed_names = []
            for name in names:
                crossed_names += [f"{name} and {time_name}" for time_name in time_names]
            crossed_codes = codes * len(time_names) + time_codes
            found += _segments_by_codes(crossed_codes, crossed_names, [column, time_column],
                                        "naive")
    if period_columns:
        found += _period_segments_of(period_columns)
    return found


def _period_segments_of(readers: Mapping[str, PeriodReader]) -> list[Segment]:
    """Count each Period level and keep the slice that will score it when needed."""
    source = _PeriodColumnRows(readers)
    found = []
    for name in readers:
        codes, labels = source.levels_of(name)
        counts, starts = code_slices_of(codes, len(labels))
        del codes
        for code in np.flatnonzero(counts):
            rows = _PeriodRows(source=source, name=name, code=int(code),
                               start=int(starts[code]),
                               stop=int(starts[code] + counts[code]))
            found.append(Segment(name=f"{name} = {labels[code]}", kind="naive",
                                 columns=[name], rows=rows))
    return found


def _time_name(column: str, values: pd.Series, label: str) -> str:
    """How a Segment's name gives one span of `column`: "order_date in 2025-03" for a date's
    month, "period = P2" for any other value, "order_date = missing" for a missing one."""
    if pd.api.types.is_datetime64_any_dtype(values) and label != MISSING_GROUP:
        return f"{column} in {label}"
    return f"{column} = {label}"


def _codes_and_labels_of(values: np.ndarray) -> tuple[np.ndarray, list[str]]:
    """Each row's code among the sorted values of `values` and each code's label: a date's
    calendar month, such as "2025-03", or the value as text. A missing value has the last
    code, labelled "missing"."""
    if np.issubdtype(values.dtype, np.datetime64):
        months = values.astype("datetime64[M]")
        is_missing = np.isnat(months)
        months_found = np.unique(months[~is_missing])
        codes = np.searchsorted(months_found, months)
        codes[is_missing] = -1
        labels = [str(month) for month in months_found]
    else:
        codes, values_found = pd.factorize(values, sort=True)
        labels = [str(value) for value in values_found]
    return _with_missing_label(codes, labels)


def _with_missing_label(codes: np.ndarray, labels: list[str]) -> tuple[np.ndarray, list[str]]:
    """Give a missing value the code after the present levels, where one occurs."""
    missing = codes == -1
    if missing.any():
        codes = np.where(missing, len(labels), codes)
        labels.append(MISSING_GROUP)
    return codes, labels


def _segments_by_codes(codes: np.ndarray, names: list[str], columns: list[str],
                       kind: str) -> list[Segment]:
    """One Segment per observed code, with a slice of the shared sorted row positions."""
    order = np.argsort(codes, kind="stable")
    counts, starts = code_slices_of(codes, len(names))
    return [Segment(name=names[code], kind=kind, columns=list(columns),
                    rows=order[starts[code]:starts[code] + counts[code]])
            for code in np.flatnonzero(counts)]


def segment_table_of(segments: list[Segment], actual: np.ndarray, predicted: np.ndarray,
                     units: np.ndarray, periods: np.ndarray | None, *, yes_no: bool,
                     seed: int, level: float, smallest_difference: float | None = None,
                     part: str = "Validation") -> pd.DataFrame:
    """One row per Segment, after one for every row ("overall"), for one model: its rows, Units
    and periods (the spans of `periods` it covers, a date's calendar months), each of
    `error_measures_of`'s measures with its interval at confidence `level` resampling whole
    Units, and whether it is ranked. The rows are the `part` part's, "Validation" or, for found
    Segments re-formed there, "Confirmation", which the notes name.

    Every measure here is unweighted, the overall row's too, even where the Split weighs its
    strata: a Segment is read against the overall row, its gap and its p-value comparing the
    two, so both count each row once and compare like with like; and in a Segment within one
    stratum every row has the same weight, so weighing would change nothing. The models'
    overall scores (`suite_models.validation_scores_of`) are the weighted ones.

    A Segment is ranked only with at least `FLOOR_ROWS` Validation rows and `FLOOR_UNITS`
    Units, and never one found by clustering, which describes rows alike and doesn't find
    where models miss; `note` says why one isn't, and for one the tree or the scan found,
    that the search can make its p-value look too small. A Segment named as an earlier one
    is (the scan's "site = harbour" is the naive one's) is left out, so names are unique.

    `gap` is how much worse the model does here than overall: the 90th-percentile error less
    the overall one, or for a yes/no Target the overall AUC less this one. `p_value` is
    one-sided, for a share of large misses above the overall share, with a standard error
    that treats each Unit's rows as moving together. For a yes/no Target it tests
    `LARGE_MISS_EXCESS`, that share less the one the chances themselves expect. Across the
    ranked Segments with one, and on the Validation part every other group the scan scored,
    it is adjusted by Benjamini-Hochberg (`bh_adjusted_p_value`). The gap orders the Segments,
    and the p-value asks whether the big misses gather here more than chance would put them.
    `groups_counted` is how many groups that adjustment counts, this one among them.
    `worst_looking` marks the ranked Segment with the largest gap, which
    `winners_curse_sentence` cautions about. The overall row comes first, then the ranked
    Segments by `gap`, largest first, then those under the floors, then those found by
    clustering. Each of `TABLE_READINGS` then adds its columns, read from the finished
    table at `level` against the Objective's `smallest_difference` for the Target (None where
    it states none)."""
    # The one model compared, under a name that only keys it here.
    return segment_tables_of(segments, actual, {"model": predicted}, units, periods,
                             yes_no=yes_no, seed=seed, level=level,
                             smallest_difference=smallest_difference, part=part)["model"]


def segment_tables_of(segments: list[Segment], actual: np.ndarray,
                      predictions: Mapping[str, np.ndarray], units: np.ndarray,
                      periods: np.ndarray | None, *, yes_no: bool, seed: int, level: float,
                      smallest_difference: float | None = None,
                      part: str = "Validation") -> dict[str, pd.DataFrame]:
    """Each model's Segment table (`segment_table_of`) of the same `segments` and rows, by
    model in the order of `predictions`, each model's predictions by name: every table the
    same as that model's built alone."""
    tables = measured_segment_tables_of(segments, actual, predictions, units, periods,
                                        yes_no=yes_no, seed=seed, level=level, part=part)
    for model, table in tables.items():
        added = [reading.columns_of(table, level=level, smallest_difference=smallest_difference)
                 for reading in TABLE_READINGS]
        tables[model] = pd.concat([table, *added], axis=1)
    return tables


def measured_segment_tables_of(segments: list[Segment], actual: np.ndarray,
                               predictions: Mapping[str, np.ndarray], units: np.ndarray,
                               periods: np.ndarray | None, *, yes_no: bool, seed: int,
                               level: float, part: str = "Validation"
                               ) -> dict[str, pd.DataFrame]:
    """`segment_tables_of` without the columns `TABLE_READINGS` add. Built Segment by Segment,
    each Segment's Unit resamples are drawn once and every model's measures read from each batch
    before the next, so the draws cost the same whatever the models compared."""
    overall_p90s = {model: p90_miss_of(actual - predicted)
                    for model, predicted in predictions.items()}
    period_codes = None
    if periods is not None:
        period_codes = _codes_and_labels_of(periods)[0]
    segments = _first_of_each_name(segments)
    everything = Segment(name="overall", kind="overall", columns=[],
                         rows=np.arange(len(actual)))
    rows: dict[str, list[dict[str, object]]] = {model: [] for model in predictions}
    for segment in [everything, *segments]:
        for model, row in _table_rows(segment, actual, predictions, units, period_codes,
                                      overall_p90s, yes_no, seed, level, part).items():
            rows[model].append(row)
    return {model: _segment_table_from_rows(model_rows, segments, actual, predictions[model],
                                            units, yes_no, part)
            for model, model_rows in rows.items()}


def _segment_table_from_rows(rows: list[dict[str, object]], segments: list[Segment],
                             actual: np.ndarray, predicted: np.ndarray, units: np.ndarray,
                             yes_no: bool, part: str) -> pd.DataFrame:
    """One model's Segment table from its `rows`, the overall one then `segments`' in order:
    with its gaps and ranks, in `segment_table_of`'s order."""
    table = pd.DataFrame(rows)
    table["periods"] = table["periods"].astype("Int64")
    _add_gaps_and_ranks(table, units, actual, predicted, segments, yes_no, part)
    # The overall row (0), the ranked Segments (1), those under the floors (2), those found by
    # clustering (3): no unranked row sits among the ranked ones.
    table["order"] = 1 + (~table["ranked"]).astype(int) + (table["kind"] == "cluster")
    table.loc[0, "order"] = 0
    table = table.sort_values(["order", "gap"], ascending=[True, False], na_position="last",
                              kind="stable")
    return table.drop(columns="order").reset_index(drop=True)


def reading_lines_of(table: pd.DataFrame) -> list[str]:
    """The lines each of `READINGS` adds to the Report's Segments section, read from the
    Segment table `table` (`segment_table_of`), in turn."""
    lines: list[str] = []
    for reading in READINGS:
        lines += reading.report_lines_of(table)
    return lines


def interaction_misses_of(segments: list[Segment], actual: np.ndarray, plain: np.ndarray,
                          augmented: np.ndarray, units: np.ndarray, *, seed: int,
                          level: float) -> pd.DataFrame:
    """Compare the median misses with and without interactions on each Segment's same rows."""
    before = np.abs(actual - plain)
    after = np.abs(actual - augmented)
    overall_before, = exact_quantiles(before, [0.5])
    overall_after, = exact_quantiles(after, [0.5])
    overall = Segment(name="overall", kind="overall", columns=[], rows=np.arange(len(actual)))
    rows = []
    for segment in [overall, *_first_of_each_name(segments)]:
        positions = segment.positions
        if not len(positions):
            continue
        local_before = before[positions]
        local_after = after[positions]
        stats = _paired_median_misses(local_before, local_after, units[positions], seed, level)
        median_before, median_after, (gain, low, high) = stats
        excess_before = median_before - overall_before
        excess_after = median_after - overall_after
        lead = (segment.name != "overall" and excess_before > 0 and low > 0
                and excess_after <= excess_before / 2)
        rows.append({"segment": segment.name,
                     "median_error_without_interactions": median_before,
                     "median_error_with_interactions": median_after,
                     "interaction_gain": gain, "interaction_gain_low": low,
                     "interaction_gain_high": high, "interaction_lead": lead})
    return pd.DataFrame(rows)


def _paired_median_misses(before: np.ndarray, after: np.ndarray, units: np.ndarray,
                          seed: int, level: float
                          ) -> tuple[float, float, tuple[float, float, float]]:
    """Use the same Unit draws for both medians and for their difference."""
    codes = unit_codes_of(units)
    before_quantiles_of = resampled_quantiles_of(before, codes, [0.5])
    after_quantiles_of = resampled_quantiles_of(after, codes, [0.5])

    def difference(counts: np.ndarray) -> dict[str, np.ndarray]:
        (plain,) = before_quantiles_of(counts)
        (augmented,) = after_quantiles_of(counts)
        return {"gain": plain - augmented}

    (median_before,) = exact_quantiles(before, [0.5])
    (median_after,) = exact_quantiles(after, [0.5])
    paired = estimates_with_unit_intervals_of(difference, units, seed, level)["gain"]
    return median_before, median_after, paired


def _first_of_each_name(segments: list[Segment]) -> list[Segment]:
    """`segments` without a Segment whose name an earlier one has: the scan's "site =
    harbour" is the naive Segment of the same name, with the same rows."""
    names_seen = set()
    kept = []
    for segment in segments:
        if segment.name not in names_seen:
            names_seen.add(segment.name)
            kept.append(segment)
    return kept


def _table_rows(segment: Segment, actual: np.ndarray,
                predictions: Mapping[str, np.ndarray], units: np.ndarray,
                period_codes: np.ndarray | None, overall_p90s: Mapping[str, float],
                yes_no: bool, seed: int, level: float, part: str
                ) -> dict[str, dict[str, object]]:
    """One Segment's row of each model's Segment table, before its gap and ranks, each
    interval at confidence `level`, every model measured on the same Unit resamples. The
    models are measured a group at a time, at most `MODEL_ROWS_AT_ONCE` models times rows
    (always at least one model), each group on the same seeded resamples drawn again, so
    memory doesn't grow with the models."""
    positions = segment.positions
    units_here = units[positions]
    unit_count = len(np.unique(units_here))
    periods = None
    if period_codes is not None:
        periods = len(np.unique(period_codes[positions]))
    described = {"segment": segment.name, "kind": segment.kind,
                 "columns": ", ".join(segment.columns), "rows": len(segment.rows),
                 "units": unit_count, "periods": periods,
                 "ranked": _is_rankable(segment, unit_count),
                 "note": _note_of(segment, unit_count, part)}
    rows = {model: dict(described) for model in predictions}
    actual_here = actual[positions]
    models_at_once = max(1, MODEL_ROWS_AT_ONCE // len(positions))
    for models in itertools.batched(predictions, models_at_once):
        measures = _error_measures_by_model_of(
            actual_here, {model: predictions[model][positions] for model in models},
            units_here, seed, level=level, overall_p90s=overall_p90s, yes_no=yes_no)
        for (model, name), (estimate, low, high) in measures.items():
            rows[model][name] = estimate
            rows[model][f"{name}_low"] = low
            rows[model][f"{name}_high"] = high
    return rows


def _error_measures_by_model_of(actual: np.ndarray, predictions: Mapping[str, np.ndarray],
                                units: np.ndarray, seed: int, *, level: float,
                                overall_p90s: Mapping[str, float], yes_no: bool
                                ) -> dict[tuple[str, str], tuple[float, float, float]]:
    """`error_measures_of`'s measures of a Segment's rows for each model of `predictions`, by
    model and measure, each model's the same as its own call's: every model's statistics are
    read from each batch of the one seeded set of Unit resamples, drawn once. A yes/no Target
    also gets `LARGE_MISS_EXCESS`, the share of large misses less the share its
    chances expect."""
    statistics = _error_statistics_by_model_of(actual, predictions, units,
                                               overall_p90s=overall_p90s, yes_no=yes_no,
                                               weights=None)
    unit_codes = unit_codes_of(units)
    unit_rows = np.bincount(unit_codes)
    excess_by_unit = {}
    if yes_no:
        excess_by_unit = {
            model: np.bincount(unit_codes, weights=_large_miss_excess_of(
                actual, predicted, overall_p90s[model]))
            for model, predicted in predictions.items()}

    def statistics_of_every_model(unit_counts: np.ndarray
                                  ) -> dict[tuple[str, str], np.ndarray]:
        by_model_and_measure: dict[tuple[str, str], np.ndarray] = {}
        for model, measured in statistics(unit_counts).items():
            by_model_and_measure.update({(model, name): values
                                         for name, values in measured.items()})
            if yes_no:
                by_model_and_measure[model, LARGE_MISS_EXCESS] = (
                    unit_counts @ excess_by_unit[model] / (unit_counts @ unit_rows))
        return by_model_and_measure

    return estimates_with_unit_intervals_of(statistics_of_every_model, units, seed, level)


def _is_rankable(segment: Segment, unit_count: int) -> bool:
    """Whether `segment` is ranked: not the overall row nor one found by clustering, and at
    the floors."""
    if segment.kind in ("overall", "cluster"):
        return False
    return _at_floors(len(segment.rows), unit_count)


def _note_of(segment: Segment, unit_count: int, part: str) -> str:
    """Why a Segment isn't ranked, or what a found one's p-value means, in a plain sentence
    naming the `part` part its rows are from; empty for the overall row and a ranked naive
    Segment."""
    if segment.kind == "cluster":
        return CLUSTER_NOTE
    if segment.kind == "overall":
        return ""
    if not _is_rankable(segment, unit_count):
        return under_floors_sentence(len(segment.rows), unit_count, part=part)
    if segment.kind in ("tree", "scan"):
        return found_note_of(part)
    return ""


def found_note_of(part: str) -> str:
    """What a ranked Segment the tree or the scan found says beside its p-value, in a table
    scored on the `part` part. The Validation note warns that the search can make its
    p-value look too small. The Confirmation note identifies the rows held back from
    the search."""
    if part == "Validation":
        return FOUND_NOTE
    return (f"Found by searching the Validation rows for large misses, and scored here on the "
            f"{part} part, which that search never saw, so its p-value here is not shrunk by "
            "the search.")


def under_floors_sentence(rows: int, units: int, *, part: str = "Validation") -> str:
    """Why a Segment under the floors isn't ranked: its rows of the `part` part and its Units,
    each floor it falls under, and that it uses the model chosen best overall."""
    return (f"{floors_missed_text(rows, units, part=part)}, so it uses the model chosen best "
            "overall.")


def floors_missed_text(rows: int, units: int, *, part: str = "Validation") -> str:
    """How a Segment under the floors falls short of them, as the start of a sentence."""
    under = []
    if rows < FLOOR_ROWS:
        under.append(f"{FLOOR_ROWS} rows")
    if units < FLOOR_UNITS:
        under.append(f"{FLOOR_UNITS} Units")
    floors = f"the floor of {under[0]}"
    if len(under) == 2:
        floors = f"the floors of {under[0]} and {under[1]}"
    return (f"Not ranked: {number_text(rows)} {part} rows from "
            f"{count_of(units, 'Unit')}, under {floors}")


def _add_gaps_and_ranks(table: pd.DataFrame, units: np.ndarray, actual: np.ndarray,
                        predicted: np.ndarray, segments: list[Segment], yes_no: bool,
                        part: str) -> None:
    """Add each row's `gap`, `p_value`, `bh_adjusted_p_value`, `groups_counted` and
    `worst_looking` to the unsorted `table`, whose first row is the overall one and whose
    others are `segments` in order."""
    if yes_no:
        table["gap"] = table["auc"].iloc[0] - table["auc"]
    else:
        table["gap"] = table["p90_error"] - table["p90_error"].iloc[0]
    if yes_no:
        tested_misses = _large_miss_excess_of(actual, predicted,
                                              p90_miss_of(actual - predicted))
    else:
        tested_misses = large_misses_of(actual, predicted)
    share_to_beat = _share_to_beat(float(tested_misses.mean()), yes_no)
    table["p_value"] = math.nan
    for position, segment in enumerate(segments, start=1):
        if table.at[position, "ranked"]:
            positions = segment.positions
            table.at[position, "p_value"] = _large_miss_p_value(
                tested_misses[positions], units[positions], share_to_beat)
    ranked = table["ranked"].to_numpy()
    tested = ranked & table["p_value"].notna().to_numpy()
    table["bh_adjusted_p_value"] = math.nan
    # A group the scan looked at and didn't keep counts as one more test that found nothing.
    tested_p_values = table.loc[tested, "p_value"].tolist()
    p_values = tested_p_values + [1.0] * _unkept_group_count(segments, part)
    table.loc[tested, "bh_adjusted_p_value"] = benjamini_hochberg_adjusted(
        p_values)[:len(tested_p_values)]
    table["groups_counted"] = pd.Series(pd.NA, index=table.index, dtype="Int64")
    table.loc[tested, "groups_counted"] = len(p_values)
    table["worst_looking"] = False
    ranked_gaps = table.loc[ranked, "gap"].dropna()
    if not ranked_gaps.empty:
        table.at[ranked_gaps.idxmax(), "worst_looking"] = True


def _unkept_group_count(segments: list[Segment], part: str) -> int:
    """How many groups the scan looked at on the Validation part beyond those it kept: 0 on
    another part, which it never searched."""
    if part != "Validation":
        return 0
    scanned = [segment.searched for segment in segments if segment.kind == "scan"]
    return max(scanned, default=0) - len(scanned)


def _large_miss_excess_of(actual: np.ndarray, predicted: np.ndarray,
                          cut_off: float) -> np.ndarray:
    """Whether each row of a yes/no Target is missed by more than `cut_off`, 1 or 0, less how
    likely that was were its `predicted` chance of a yes the true one: a yes misses by 1 less
    the chance, and a no by the chance. A chance near a half is missed by more than one near 0
    or 1 however right it is, so the misses alone don't say that a chance is wrong."""
    expected = (predicted * (1 - predicted > cut_off)
                + (1 - predicted) * (predicted > cut_off))
    return _missed_by_more_than(cut_off, actual, predicted) - expected


def _share_to_beat(overall: float, yes_no: bool) -> float:
    """What a Segment's share of large misses is tested against: the `overall` share, or for a
    yes/no Target the overall `LARGE_MISS_EXCESS` where it is above 0. Below 0 the chances
    expect more large misses than there are, and a Segment with just what they expect isn't
    worse."""
    return max(overall, 0.0) if yes_no else overall


def _large_miss_p_value(tested_misses: np.ndarray, units: np.ndarray,
                        share_to_beat: float) -> float:
    """The one-sided p-value for a Segment's share of large misses above `share_to_beat`, from
    each of its rows' `tested_misses`: whether it is a large miss, or for a yes/no Target that
    less how likely the row's own chance makes one. It comes from a z statistic whose standard
    error treats each Unit's rows as moving together (the cluster-robust variance of a share,
    Cameron and Miller 2015). Where every Unit's share is the same there is no spread to test
    against: 1 at or below the overall share, else NaN."""
    unit_codes = unit_codes_of(units)
    misses_by_unit = np.bincount(unit_codes, weights=tested_misses)
    rows_by_unit = np.bincount(unit_codes)
    share = float(tested_misses.mean())
    unit_count = len(rows_by_unit)
    variance = (unit_count / (unit_count - 1)
                * np.sum((misses_by_unit - share * rows_by_unit) ** 2)
                / len(tested_misses) ** 2)
    if variance == 0 and share <= share_to_beat:
        return 1.0
    if variance == 0:
        # Every Unit misses alike, above the overall share: no spread for the test to read.
        return math.nan
    return float(stats.norm.sf((share - share_to_beat) / math.sqrt(variance)))


def segment_tests_of(table: pd.DataFrame, table_id: str, target: str, model: str,
                     part: str) -> StepResult:
    """Record one model's tests of large misses, with a claim for each tested found Segment."""
    result = StepResult()
    ranked = table.loc[table["ranked"]]
    yes_no = LARGE_MISS_EXCESS in table
    measure = LARGE_MISS_EXCESS if yes_no else "large_miss_share"
    share_to_beat = _share_to_beat(
        table.loc[table["kind"] == "overall", measure].iloc[0], yes_no)
    beyond_chances = ", less the share its own chances expect" if yes_no else ""
    for row in ranked.to_dict("records"):
        segment = row["segment"]
        ledger_note = f"{segment}. {FIXED_SHARE}"
        n = int(row["rows"])
        estimate = 100 * (row[measure] - share_to_beat)
        interval = (100 * (row[f"{measure}_low"] - share_to_beat),
                    100 * (row[f"{measure}_high"] - share_to_beat))
        p_value = json_number_of(row["p_value"])
        found = p_value is not None and row["kind"] in ("tree", "scan")
        result.ledger_entries.append(LedgerEntry(
            method=SEGMENT_TEST_METHOD, family="exploratory",
            shown=found, target=target, n=n, estimate=estimate, interval=interval,
            p_value=p_value,
            adjusted_p_value=json_number_of(row["bh_adjusted_p_value"]),
            artifact_id=table_id, note=ledger_note))
        if found:
            result.claims.append(Claim(
                text=f"On the {part} part, {model}'s share of large misses in {segment}"
                     f"{beyond_chances}, compared with its overall share. {FIXED_SHARE} "
                     f"{row['note']}",
                n=n, primary=False, citations=[table_id], target=target, estimate=estimate,
                interval=interval, effect_in_units=estimate, units="percentage points",
                guide_entries=["segment-error-measures", "benjamini-hochberg"],
                ledger_id=ledger_id_of(table_id, ledger_note)))
    return result


def winners_curse_sentence(table: pd.DataFrame) -> str:
    """The caution beside the worst-looking ranked Segment of a Segment table (Efron 2011):
    the worst of many is partly worst by chance. Empty with fewer than 2 ranked Segments."""
    worst = table.loc[table["worst_looking"], "segment"]
    ranked = int(table["ranked"].sum())
    if worst.empty or ranked < 2:
        return ""
    return (f"{worst.iloc[0]} looks the worst of {number_text(ranked)} ranked Segments, and "
            "the worst of many is partly worst by chance (the winner's curse): expect its gap "
            "to look smaller on new data. With "
            f"at least {FLOOR_ROWS} rows and {FLOOR_UNITS} Units of it on the Confirmation "
            "part, its gap scored there, which no search saw, is the fairer size.")


def large_misses_of(actual: np.ndarray, predicted: np.ndarray) -> np.ndarray:
    """Whether each Validation row is a large miss: missed by more than the 90th percentile of
    every row's miss. The scan and the tree look for where large misses gather."""
    return _missed_by_more_than(p90_miss_of(actual - predicted), actual, predicted)


def _missed_by_more_than(cut_off: float, actual: np.ndarray,
                         predicted: np.ndarray) -> np.ndarray:
    """Whether each row is missed by more than `cut_off`."""
    return np.abs(actual - predicted) > cut_off


def scan_segments_of(table: pd.DataFrame, columns: list[str], is_large_miss: np.ndarray,
                     units: np.ndarray) -> list[Segment]:
    """The supervised Segments the scan finds: every value of each of `columns`, and every
    pair of values of two of them, scored on the Validation rows in `table` (Atzmueller 2015;
    Chung et al. 2019). A number column is cut into `SCAN_BINS` bins of about equal rows; a
    missing value is its own value. A group is kept only at the floors (`FLOOR_ROWS`
    Validation rows and `FLOOR_UNITS` Units) with a share of large misses above the overall
    one; a pair only when its share is above each of its two values' own. The `SCAN_TOP`
    groups with the largest score, the square root of their rows times how far their share
    lies above the overall one, are returned, the largest first."""
    unit_codes = unit_codes_of(units)
    coded = {column: _scan_codes_and_names(column, table[column]) for column in columns}
    overall_share = float(is_large_miss.mean())
    candidates = []
    searched = 0
    shares_of = {}
    for column in columns:
        codes, names, _ = coded[column]
        cells = _cells_of(codes, len(names), is_large_miss, unit_codes)
        shares_of[column] = cells["share"].to_numpy()
        searched += int(_at_floors(cells["rows"], cells["units"]).sum())
        candidates += _candidates_of(cells, [column], overall_share)
    for first, second in itertools.combinations(columns, 2):
        # A pair of values as one code, first * (the second's count) + second, counted only
        # for the pairs present, so two columns of many values never make a cell for every
        # pair; divmod by the second's count gives the two values back.
        second_count = len(coded[second][1])
        pair_codes = coded[first][0].astype(np.int64) * second_count + coded[second][0]
        pairs_present, codes = np.unique(pair_codes, return_inverse=True)
        cells = _cells_of(codes, len(pairs_present), is_large_miss, unit_codes)
        cells.index = pairs_present
        searched += int(_at_floors(cells["rows"], cells["units"]).sum())
        first_values, second_values = np.divmod(pairs_present, second_count)
        above_both = ((cells["share"].to_numpy() > shares_of[first][first_values])
                      & (cells["share"].to_numpy() > shares_of[second][second_values]))
        candidates += _candidates_of(cells[above_both], [first, second], overall_share)
    candidates.sort(key=lambda candidate: candidate[0], reverse=True)
    return [replace(_scan_segment_of(coded, scan_columns, cell), searched=searched)
            for _, scan_columns, cell in candidates[:SCAN_TOP]]


def _scan_codes_and_names(column: str, values: pd.Series
                          ) -> tuple[np.ndarray, list[str], list[SegmentCondition]]:
    """Each row's code for the scan, and each code's name and condition: a number column's
    bin, such as "4 ≤ staff < 7", or any other column's value, such as "site = harbour";
    missing values last, as "staff = missing"."""
    if not is_number_dtype(values.dtype):
        codes, labels = _codes_and_labels_of(values.to_numpy())
        return (codes, [f"{column} = {label}" for label in labels],
                [SegmentCondition(column=column, levels=[label]) for label in labels])
    numbers = values.to_numpy(dtype=float)
    edges = np.unique(exact_quantiles(numbers, np.linspace(0, 1, SCAN_BINS + 1).tolist()))
    codes = np.searchsorted(edges[1:-1], numbers, side="right")
    names = [f"{number_text(low)} ≤ {column} < {number_text(high)}"
             for low, high in zip(edges[:-2], edges[1:-1], strict=True)]
    names.append(f"{number_text(edges[-2])} ≤ {column} ≤ {number_text(edges[-1])}")
    # As the codes do, the first bin keeps every value below its top edge and the last every
    # value from its bottom edge up, so values beyond the edges found here fall in a bin.
    inner_edges = edges[1:-1].tolist()
    lows = [None, *inner_edges]
    highs = [*inner_edges, None]
    conditions = [SegmentCondition(column=column, low=low, high=high, low_included=True)
                  for low, high in zip(lows, highs, strict=True)]
    is_missing = np.isnan(numbers)
    if is_missing.any():
        codes[is_missing] = len(names)
        names.append(f"{column} = {MISSING_GROUP}")
        conditions.append(SegmentCondition(column=column, levels=[MISSING_GROUP]))
    return codes, names, conditions


def _cells_of(codes: np.ndarray, cell_count: int, is_large_miss: np.ndarray,
              unit_codes: np.ndarray) -> pd.DataFrame:
    """For each code from 0 to `cell_count` - 1: its rows, its Units and its share of large
    misses (NaN with no rows)."""
    rows = np.bincount(codes, minlength=cell_count)
    misses = np.bincount(codes, weights=is_large_miss, minlength=cell_count)
    unit_count = int(unit_codes.max()) + 1
    pairs = np.unique(codes.astype(np.int64) * unit_count + unit_codes)
    units = np.bincount(pairs // unit_count, minlength=cell_count)
    with np.errstate(invalid="ignore", divide="ignore"):
        share = misses / rows
    return pd.DataFrame({"rows": rows, "units": units, "share": share})


def _at_floors(rows: int | pd.Series, units: int | pd.Series) -> bool | pd.Series:
    """Whether a group holds enough rows and Units to be scored, or each of several groups."""
    return (rows >= FLOOR_ROWS) & (units >= FLOOR_UNITS)


def _candidates_of(cells: pd.DataFrame, columns: list[str],
                   overall_share: float) -> list[tuple[float, list[str], int]]:
    """Each cell at the floors with a share of large misses above `overall_share`, as its
    score, its columns and its code."""
    kept = cells[_at_floors(cells["rows"], cells["units"])
                 & (cells["share"] > overall_share)]
    scores = np.sqrt(kept["rows"]) * (kept["share"] - overall_share)
    return [(float(score), columns, int(cell)) for cell, score in scores.items()]


def _scan_segment_of(coded: dict[str, tuple[np.ndarray, list[str], list[SegmentCondition]]],
                     columns: list[str], cell: int) -> Segment:
    """The scan's Segment for `cell`, the code of one value of `columns`, or of a pair."""
    if len(columns) == 1:
        codes, names, conditions = coded[columns[0]]
        return Segment(name=names[cell], kind="scan", columns=list(columns),
                       rows=np.flatnonzero(codes == cell), conditions=[conditions[cell]])
    first_codes, first_names, first_conditions = coded[columns[0]]
    second_codes, second_names, second_conditions = coded[columns[1]]
    first, second = divmod(cell, len(second_names))
    return Segment(name=f"{first_names[first]} and {second_names[second]}", kind="scan",
                   columns=list(columns),
                   rows=np.flatnonzero((first_codes == first) & (second_codes == second)),
                   conditions=[first_conditions[first], second_conditions[second]])


def tree_segments_of(table: pd.DataFrame, columns: list[str], is_large_miss: np.ndarray,
                     seed: int) -> list[Segment]:
    """The supervised Segments a shallow tree on the Validation rows' errors finds: one per
    leaf of a regression tree, at most `TREE_DEPTH` deep, grown on `columns` of `table` to
    predict whether each row is a large miss, each leaf holding at least `TREE_LEAF_SHARE` of
    the rows and never under `FLOOR_ROWS` (Nushi et al. 2018; Chung et al. 2019). Each
    Segment's name is its leaf's rule, such as "site in {harbour} and staff > 7.5". A
    category column's values are put in order of their share of large misses, so one split
    can gather any values that share it (Breiman et al. 1984); a missing value is its own
    value, and a number column's missing values go where the tree sends them, which the rule
    says ("or missing"). The leaves cover every row once."""
    design, levels_by_rank = _tree_design_of(table, columns, is_large_miss)
    smallest_leaf = max(FLOOR_ROWS, math.ceil(TREE_LEAF_SHARE * len(table)))
    tree = DecisionTreeRegressor(max_depth=TREE_DEPTH, min_samples_leaf=smallest_leaf,
                                 random_state=seed)
    tree.fit(design, is_large_miss.astype(float))
    leaf_of_row = tree.apply(design)
    has_missing = {column: bool(table[column].isna().any()) for column in columns}
    rules = _leaf_rules_of(tree, columns, levels_by_rank, has_missing)
    return [Segment(name=rule, kind="tree", columns=list(columns),
                    rows=np.flatnonzero(leaf_of_row == leaf), conditions=conditions)
            for leaf, (rule, conditions) in rules.items()]


def _tree_design_of(table: pd.DataFrame, columns: list[str],
                    is_large_miss: np.ndarray) -> tuple[np.ndarray, dict[str, list[str]]]:
    """The tree's inputs, one float32 column per column of `columns`, and each category
    column's values in the order the tree sees them: a number column as it is, missing
    values kept; a category column as each value's rank by its share of large misses."""
    design = np.empty((len(table), len(columns)), dtype=np.float32)
    levels_by_rank = {}
    for position, column in enumerate(columns):
        values = table[column]
        if not is_number_dtype(values.dtype):
            codes, labels = _codes_and_labels_of(values.to_numpy())
            misses = np.bincount(codes, weights=is_large_miss, minlength=len(labels))
            shares = misses / np.bincount(codes, minlength=len(labels))
            order = np.argsort(shares, kind="stable")
            rank_of_code = np.empty(len(labels), dtype=np.float32)
            rank_of_code[order] = np.arange(len(labels))
            design[:, position] = rank_of_code[codes]
            levels_by_rank[column] = [labels[code] for code in order]
        else:
            design[:, position] = values.to_numpy(dtype=np.float32)
    return design, levels_by_rank


def _leaf_rules_of(tree: DecisionTreeRegressor, columns: list[str],
                   levels_by_rank: dict[str, list[str]],
                   has_missing: dict[str, bool]
                   ) -> dict[int, tuple[str, list[SegmentCondition]]]:
    """Each leaf of `tree`, by its node number, with its rule: in words, the conditions on
    the way to it, joined by "and", a category column's conditions merged into the values it
    keeps and a number column's into its tightest range, such as "staff > 8.5" for "staff >
    5.5" then "staff > 8.5", or "5.5 < staff ≤ 8.5" (a tree that never split has one leaf,
    "every row"); and as data, one `SegmentCondition` per column, the same range.

    The walk starts at the root, node 0, with a list of nodes still to visit, each carrying
    the conditions on the way to it: each number column's range, and for each category
    column the values still kept. A split passes its condition on to each of its children."""
    nodes = tree.tree_
    rules = {}
    waiting = [(0, {}, {})]
    while waiting:
        node, kept_levels, ranges = waiting.pop()
        if nodes.children_left[node] == -1:
            category_conditions = [f"{column} in {{{', '.join(levels)}}}"
                                   for column, levels in kept_levels.items()]
            number_conditions = [_range_text(condition) for condition in ranges.values()]
            rule = " and ".join(category_conditions + number_conditions)
            if not rule:
                rule = "every row"
            as_data = [SegmentCondition(column=column, levels=levels)
                       for column, levels in kept_levels.items()]
            rules[node] = (rule, as_data + list(ranges.values()))
            continue
        column = columns[nodes.feature[node]]
        threshold = float(nodes.threshold[node])
        for child, goes_left in ((nodes.children_left[node], True),
                                 (nodes.children_right[node], False)):
            if column in levels_by_rank:
                # The values this side keeps, of those an earlier split on the column kept.
                levels = _levels_on_side(levels_by_rank[column], threshold, goes_left)
                kept_before = kept_levels.get(column, levels)
                kept_here = dict(kept_levels)
                kept_here[column] = [level for level in kept_before if level in levels]
                waiting.append((child, kept_here, ranges))
            else:
                missing_here = has_missing[column] and (
                    bool(nodes.missing_go_to_left[node]) == goes_left)
                ranges_here = dict(ranges)
                ranges_here[column] = _narrowed_range(ranges.get(column), column, threshold,
                                                      goes_left, missing_here)
                waiting.append((child, kept_levels, ranges_here))
    return rules


def _narrowed_range(before: SegmentCondition | None, column: str, threshold: float,
                    goes_left: bool, missing_here: bool) -> SegmentCondition:
    """A number column's range after one more split of the tree: `before`, or every value
    where no earlier split tested the column, narrowed to the split's side of `threshold`
    (at most the threshold on the left, above it on the right), keeping a missing value only
    where every split on the way sends it this way."""
    if before is None:
        before = SegmentCondition(column=column, missing=True)
    missing = before.missing and missing_here
    if goes_left and (before.high is None or threshold < before.high):
        return replace(before, missing=missing, high=threshold, high_included=True)
    if not goes_left and (before.low is None or threshold > before.low):
        return replace(before, missing=missing, low=threshold, low_included=False)
    return replace(before, missing=missing)


def _levels_on_side(levels_by_rank: list[str], threshold: float, goes_left: bool) -> list[str]:
    """The category values whose rank falls on the left of `threshold`, or on its right."""
    if goes_left:
        return [level for rank, level in enumerate(levels_by_rank) if rank <= threshold]
    return [level for rank, level in enumerate(levels_by_rank) if rank > threshold]


def _range_text(condition: SegmentCondition) -> str:
    """A number column's range as a rule writes it, such as "staff ≤ 7.5", "staff > 7.5" or
    "3.5 < staff ≤ 7.5", and "(staff > 7.5 or missing)" where it keeps a missing value."""
    column = condition.column
    low_sign = "≤" if condition.low_included else "<"
    high_sign = "≤" if condition.high_included else "<"
    if condition.low is None:
        text = f"{column} {high_sign} {number_text(condition.high)}"
    elif condition.high is None:
        text = f"{column} {FLIPPED_SIGNS[low_sign]} {number_text(condition.low)}"
    else:
        text = (f"{number_text(condition.low)} {low_sign} {column} {high_sign} "
                f"{number_text(condition.high)}")
    if condition.missing:
        return f"({text} or missing)"
    return text


def cluster_segments_of(table: pd.DataFrame, predictors: list[str],
                        seed: int) -> tuple[list[Segment], Sample]:
    """`CLUSTERS` Segments of the Validation rows in `table`, each a k-means cluster of rows
    alike in their number `predictors`, as description only: "rows like these" (Gao, Bien
    and Witten 2022 show why a cluster's Predictors can't be tested against the others').
    `segment_table_of` gives each its measures and never ranks one. Each name gives the
    cluster's number and its Predictors' medians, such as "group 2 of rows alike (staff
    about 9, distance about 80)".

    Each Predictor is centred on its median and scaled by its interquartile range, so a
    skewed one's tail doesn't decide the clusters. k-means (scikit-learn's MiniBatchKMeans,
    seeded by `seed`) finds them on a stated sample of at most `CLUSTER_SAMPLE_ROWS` rows,
    returned with them for the Report, then places every row. A row missing any of
    `predictors` is left out of every one, so the sample's population is the complete
    rows. Refused for a Predictor that isn't a number."""
    for column in predictors:
        values = table[column]
        if not is_number_dtype(values.dtype):
            refuse(f"Segments of rows alike are found by clustering number Predictors, and "
                   f"{column} isn't one. Leave it out of the Predictors clustered; a category "
                   "column makes naive Segments when the Run file names it a Grouping "
                   "column.")
    numbers = table[predictors].to_numpy(dtype=np.float32)
    complete = np.flatnonzero(~np.isnan(numbers).any(axis=1))
    numbers = numbers[complete]
    sample = stated_sample(len(complete), CLUSTER_SAMPLE_ROWS, seed)
    if len(complete) < CLUSTERS:
        return [], sample
    scaled = _robustly_scaled(numbers)
    finder = MiniBatchKMeans(n_clusters=CLUSTERS, random_state=seed, n_init=3,
                             batch_size=4096)
    finder.fit(scaled[sample.rows])
    cluster_of_row = finder.predict(scaled)
    found = []
    for cluster in np.unique(cluster_of_row):
        here = cluster_of_row == cluster
        medians = [exact_quantiles(numbers[here, position], [0.5])[0]
                   for position in range(len(predictors))]
        described = ", ".join(f"{column} about {number_text(median)}"
                              for column, median in zip(predictors, medians, strict=True))
        found.append(Segment(name=f"group {cluster + 1} of rows alike ({described})",
                             kind="cluster", columns=list(predictors), rows=complete[here]))
    return found, sample



def _robustly_scaled(numbers: np.ndarray) -> np.ndarray:
    """Each column of `numbers` less its median, over its interquartile range (or 1 where
    that is 0)."""
    scaled = np.empty_like(numbers)
    for position in range(numbers.shape[1]):
        lower, median, upper = exact_quantiles(numbers[:, position], [0.25, 0.5, 0.75])
        spread = upper - lower
        if spread == 0:
            spread = 1.0
        scaled[:, position] = (numbers[:, position] - median) / spread
    return scaled


def row_group_contrasts_of(table: pd.DataFrame, columns: list[str], rows: np.ndarray,
                           included: np.ndarray,
                           *, strongest_first: bool = False) -> pd.DataFrame:
    """Describe rows against the rest of `included`, with positions in the original table.
    A number column compares shares above or below a cut and keeps both medians. A category
    compares the share of one level. Each column shows the biggest share gap among its
    candidate cuts or levels. Work on one column at a time."""
    rest = included.copy()
    rest[rows] = False
    if not len(rows):
        return pd.DataFrame(columns=CONTRAST_COLUMNS)
    rest_size = int(rest.sum())
    evidence = []
    for name in columns:
        column = table[name]
        if is_number_dtype(column.dtype):
            values = numbers_of(column)
            evidence.append(_number_contrast(name, values[rows], values[rest]))
        else:
            evidence.append(_level_contrast(name, column, rows, rest, rest_size))
    if strongest_first:
        evidence.sort(key=lambda item: item[0], reverse=True)
    return pd.DataFrame([record for _, record in evidence], columns=CONTRAST_COLUMNS)


def _number_contrast(name: str, group: np.ndarray,
                     rest: np.ndarray) -> tuple[float, dict[str, object]]:
    group_median = exact_quantiles(group, [0.5])[0]
    lower, rest_median, upper = exact_quantiles(rest, [0.25, 0.5, 0.75])
    if not len(rest):
        return 0.0, {"column": name, "group median": group_median, "rest median": rest_median,
                     "description": WHOLE_GROUP_TEXT}
    midpoint = group_median / 2 + rest_median / 2
    cuts = [midpoint, group_median, lower, rest_median, upper]
    contrasts = [_shares_above(group, rest, cut) for cut in cuts]
    strongest = int(np.argmax([abs(first - second) for first, second in contrasts]))
    first, second = contrasts[strongest]
    gap = abs(first - second)
    direction = "above"
    if first < second:
        first, second = 1 - first, 1 - second
        direction = "at or below"
    cut = cuts[strongest]
    cut_text = number_text(cut, pastable=0 < abs(cut) < TINY_NUMBER)
    text = _shares_sentence(f"{name} {direction} about {cut_text}", first, second)
    return gap, {"column": name, "group median": group_median, "rest median": rest_median,
                 "description": text}


def _shares_above(group: np.ndarray, rest: np.ndarray, cut: float) -> tuple[float, float]:
    return np.count_nonzero(group > cut) / len(group), np.count_nonzero(rest > cut) / len(rest)


def _level_contrast(name: str, column: pd.Series, rows: np.ndarray, rest: np.ndarray,
                    rest_size: int) -> tuple[float, dict[str, object]]:
    if not rest_size:
        return 0.0, {"column": name, "group median": np.nan, "rest median": np.nan,
                     "description": WHOLE_GROUP_TEXT}
    if isinstance(column.dtype, pd.CategoricalDtype):
        levels = column.cat.categories
        codes = column.cat.codes.to_numpy()
    else:
        levels = pd.Index([False, True])
        codes = column.to_numpy(dtype=np.int8, na_value=-1)
    group_counts = np.bincount(codes[rows], minlength=len(levels))
    rest_counts = np.bincount(codes[rest], minlength=len(levels))
    gaps = group_counts / len(rows) - rest_counts / rest_size
    strongest = int(np.argmax(np.abs(gaps)))
    if gaps[strongest] == 0:
        strongest = int(group_counts.argmax())
    level = levels[strongest]
    text = _shares_sentence(f"{name} is {level}", group_counts[strongest] / len(rows),
                            rest_counts[strongest] / rest_size)
    return abs(float(gaps[strongest])), {
        "column": name, "group median": np.nan, "rest median": np.nan, "description": text}


def _shares_sentence(condition: str, group_share: float, rest_share: float) -> str:
    return (f"{condition} in {percent_text(group_share)} of the group, against "
            f"{percent_text(rest_share)} of the other rows.")


def best_models_of(tables: dict[str, pd.DataFrame], *, yes_no: bool) -> pd.DataFrame:
    """The best model overall and for each ranked Segment, chosen on the Validation part from
    `tables`, each model's `segment_table_of` over the same Segments. For a number
    Target, the smallest median error, then the smallest 90th-percentile error; for a yes/no
    Target, the largest AUC, then the calibration nearest 0; a tie goes to the model named
    first. A Segment that isn't ranked uses the overall best model, and its `note` says why.
    One row per Segment, in the tables' order."""
    by_segment = {model: table.set_index("segment") for model, table in tables.items()}
    first = next(iter(by_segment.values()))
    overall_best = _best_model_in("overall", by_segment, yes_no)
    rows = []
    for segment in first.index:
        ranked = bool(first.at[segment, "ranked"])
        if ranked or segment == "overall":
            best, note = _best_model_in(segment, by_segment, yes_no), ""
        else:
            best, note = overall_best, first.at[segment, "note"]
        rows.append({"segment": segment, "ranked": ranked, "best_model": best, "note": note})
    return pd.DataFrame(rows)


def leaderboard_slots_of(run_file: dict[str, object]) -> int:
    """How many of a leaderboard's slots the Run file's `suite.leaderboard` names: the slots
    the Report shows, and how far down a family's best is Checked on Confirmation."""
    return int(run_file["suite"]["leaderboard"])


def leaderboard_of(scores: pd.DataFrame, *, size: int, yes_no: bool) -> pd.DataFrame:
    """Every candidate of `scores`, one view's Validation scores with a `model` and a `family`
    column, best first by `best_models_of`'s rule (a tie goes to the candidate first in
    `scores`), each at its `slot` from 1. Added to `scores`' columns: `tied_with_winner`,
    where its interval of the leading measure (the median error, or the AUC for a yes/no
    Target) overlaps the winner's (never the winner's own row); `family_best`, the best of each
    family, wherever it ranks; and `checked_on_confirmation`, the winner and the best of each
    other family in the top `size` slots, the ones the Confirmation part scores. Where
    `scores` has a `plain_fit` column, marking the plain fit's models among the search's
    candidates, the best plain fit is checked too, wherever it ranks, so the search's gain
    over it is measured on the Confirmation part."""
    keys = [_ranking_key_of(row, yes_no) for row in scores.to_dict("records")]
    order = sorted(range(len(scores)), key=lambda position: keys[position])
    board = scores.iloc[order].reset_index(drop=True)
    board.insert(0, "slot", np.arange(1, len(board) + 1))
    leading = ranking_measures_of(yes_no)[0]
    low, high = board[f"{leading}_low"], board[f"{leading}_high"]
    tied = (low <= high.iloc[0]) & (high >= low.iloc[0])
    board["tied_with_winner"] = tied & (board["slot"] > 1)
    board["family_best"] = ~board["family"].duplicated()
    board["checked_on_confirmation"] = board["family_best"] & (board["slot"] <= size)
    if "plain_fit" in board:
        plain = board.index[board["plain_fit"].astype(bool)]
        if len(plain):
            board.loc[plain[0], "checked_on_confirmation"] = True
    return board


def ranked_rows_of(board: pd.DataFrame) -> pd.DataFrame:
    """The Leaderboard's ranked models in order, leaving out refused fits without a slot."""
    return board[board["slot"].notna()]


def shown_rows_of(board: pd.DataFrame, *, size: int) -> pd.DataFrame:
    """The Leaderboard's ranked models in the top `size` slots, those a Report shows."""
    ranked = ranked_rows_of(board)
    return ranked[ranked["slot"] <= size]


def _best_model_in(segment: str, by_segment: dict[str, pd.DataFrame], yes_no: bool) -> str:
    """The model whose measures in `segment` come first by `best_models_of`'s order."""
    return min(by_segment, key=lambda model: _ranking_key_of(by_segment[model].loc[segment],
                                                             yes_no))


def ranking_measures_of(yes_no: bool) -> tuple[str, str]:
    """The measures a model is ranked by when choosing the best: the leading one, then the one
    that breaks its ties. For a number Target, the median and 90th-percentile errors; for a
    yes/no Target (or a class against the rest), the AUC and the calibration."""
    if yes_no:
        return ("auc", "calibration")
    return ("median_error", "p90_error")


def ranking_rule_of(yes_no: bool) -> str:
    """How `ranking_measures_of`'s measures rank the models, in words."""
    if yes_no:
        return ("the largest AUC, then the calibration nearest 0 (the share of yes less the "
                "mean chance)")
    return "the smallest median error, then the smallest 90th-percentile error"


def ranking_values_of(leading: float | np.ndarray, breaker: float | np.ndarray, *,
                      yes_no: bool) -> tuple[float | np.ndarray, float | np.ndarray]:
    """Convert scalar or batched score measures into smaller-is-better ranking values."""
    if yes_no:
        # An undefined AUC ranks last, with calibration still breaking ties.
        return -np.fmax(leading, -np.inf), abs(breaker)
    return leading, breaker


def _ranking_key_of(row: pd.Series | dict[str, object],
                    yes_no: bool) -> tuple[float, float]:
    """How one model's row of a Segment table, or of a leaderboard's candidates, sorts when
    choosing the best by `ranking_rule_of`: the smaller, the better."""
    leading, breaker = ranking_measures_of(yes_no)
    return ranking_values_of(row[leading], row[breaker], yes_no=yes_no)
