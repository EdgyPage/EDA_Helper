"""Links between datasets: which rows of another dataset belong to a Target row and were known
before its outcome, and what shows that a link can be trusted.

A link is one or more key columns two datasets share, under the same names in both, matched
exactly as written. The Run file names it, and the default is the Unit key.

- `home_of` finds the Clean dataset that gives a Target its rows, and the Predictors it lacks;
  `linked_reads_of` says which other dataset each of those is read from, by which link, known
  at which of its columns and before which cutoff, and which datasets are left out.
- `cutoffs_of` gives each Target row's cutoff: its outcome time, or an earlier time the Run
  file names; `cutoff_bounds_of` gives the earliest it may be too, where a date has no hour.
- `matches_of` gives, for each Target row, the other dataset's rows with its key that were
  known strictly before its cutoff. A row is known at the column the link names, else the end
  time or the time given for its dataset. A dataset with no times is left out unless the Run
  file says its values are fixed. `last_rows_of` gives the last of them alone, and why a Target
  row reads none.
- `summaries_of` sums up the rows `matches_of` gives, beside the last of them: their mean,
  lowest and highest, how many there are and the time since the last. Each is a Predictor list
  of its own (`SUMMARY_LISTS`). A dataset with at most one row to read a Target row has none.
- Where a row and the cutoff share a day and one of them has only a date, with no hour, their
  order isn't known: the row is read, by explore and by effects alike, and the run warns.
  `rests_on_a_date` says which of the rows read these are. A row that a date or an hour shows
  to be later is never read.
- `evidence_of` shows how many Target rows match, how many rows each key has, and whether the
  times run the right way, beside what shuffled keys give. It marks a key that does no better
  than shuffled keys, keys that look written two ways, keys that look reused and a dataset
  that looks like two processes.

A mark says what was seen. Nothing here repairs, respells or splits anything: that belongs in a
Cleaning script.
"""

from __future__ import annotations

from collections.abc import Container, Iterator, Mapping
from dataclasses import dataclass, replace
from itertools import chain
from typing import NoReturn

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_datetime64_any_dtype, is_numeric_dtype

from .cache import DATE_TYPES, holds_only_dates
from .graph import DURATION, CausalGraph, comes_before, event_columns_of
from .refusals import refuse
from .shuffle_test import ALPHA, p_value
from .text import duration_text, number_text, percent_text
from .units import (
    SECONDS, SPELLING_SET_ASIDE, KeyedRows, KeysWrittenTwoWays, LastRows,
    SecondSpelling, _codes_shared_by, _column_key_of, _used_levels_of, codes_present, ends_of,
    keyed_rows_of,
    keys_written_two_ways_of, merged_keys_texts, offsets_of, only_dates_text,
    second_spellings_of, seconds_known_of, spelling_codes_of, start_and_end_of)
from .wording import count_of, joined_as_list

# The kinds of mark.
WRITTEN_TWO_WAYS = "keys written two ways"
REUSED = "keys reused"
TWO_PROCESSES = "two processes"
NO_BETTER_THAN_SHUFFLED = "no better than shuffled keys"

# What the share of matches known before the cutoff says of a key, beside shuffled keys'.
ABOVE_SHUFFLED = "above shuffled keys"
LIKE_SHUFFLED = "like shuffled keys"
BELOW_SHUFFLED = "below shuffled keys"
KINDS_DIFFER = "kinds of row differ"
CANNOT_TELL = "can't tell"

# How the marks name the dataset that holds the Target.
TARGET_DATASET = "the Target's dataset"

SECONDS_AN_HOUR = 3600

# The summaries of the rows a Target row reads, each by the name of the Predictor list that
# adds it to the last values: those of a number column, and those of the rows themselves.
NUMBER_SUMMARIES = ("mean", "lowest", "highest")
COUNT_SUMMARY = "count"
TIME_SUMMARY = "time_since_last"
SUMMARY_LISTS = (*NUMBER_SUMMARIES, COUNT_SUMMARY, TIME_SUMMARY)
# The types of a column that has a mean, a lowest and a highest.
SUMMARIZED_TYPES = ("numeric", "integer")

# The gaps between one key's rows show what is usual only when there are this many.
LEAST_GAPS = 30
# A gap is far beyond the usual when it is this many times the median gap, and an empty
# stretch this many times wide parts it from the ordinary ones.
FAR_FROM_MEDIAN = 20
FAR_FROM_NEXT = 5

# A column tells kinds of row apart when it has from two to this many levels, and a level says
# something only from this many rows.
MOST_KINDS = 20
LEAST_ROWS_OF_A_KIND = 30
# A column is filled for some kinds alone when it is empty in nearly every row of one, and
# filled in at least half of another's.
NEARLY_NEVER_FILLED = 0.01
OFTEN_FILLED = 0.5
# Two kinds run differently in time when their shares in time order differ by this much more
# than shuffled keys make them differ.
ORDER_APART = 0.5

# How many times the keys are shuffled: the fewest whose shuffle test can reach p at `ALPHA`,
# 1 / (copies + 1), since each reads every Target row again.
SHUFFLES = round(1 / ALPHA) - 1
# Where a key does no better than shuffled ones, that says something only if a right key could
# have done better by at least this share.
LEAST_ROOM = 0.25


@dataclass(frozen=True, kw_only=True)
class Link:
    """How the Clean dataset `dataset` is linked to the Target's.

    - `keys`: the key columns, by the name both datasets give them;
    - `known_at`: the column that says when each row was known, None where the Run file names
      none (`linked_reads_of` says which is read then);
    - `fixed`: whether the person said its values never change, so it is read with no times, or
      with no outcome time to read them before.
    """

    dataset: str
    keys: list[str]
    known_at: str | None
    fixed: bool


@dataclass(frozen=True, kw_only=True)
class LinkableDataset:
    """A Clean dataset as its links are read: its `name`; its `columns`, mapped and never read
    whole, and their `types`; the Run file that `prepare` kept in it; and its `unit_key`, None
    where it has none."""

    name: str
    columns: dict[str, pd.Series]
    types: dict[str, str]
    prepare: dict[str, object]
    unit_key: str | None


@dataclass(frozen=True, kw_only=True)
class ColumnsWanted:
    """The `columns` to read from one linked `dataset`. `date_read` is a date of it that already
    says when a row was known, beside the one read by default, as a Causal graph's Node attaches
    it; None for none."""

    dataset: LinkableDataset
    columns: list[str]
    date_read: str | None = None


@dataclass(frozen=True, kw_only=True)
class Home:
    """The Clean dataset that gives a Target its rows, by its name, `dataset`, and the
    Predictors offered for the Target that it lacks."""

    dataset: str
    lacking: list[str]


@dataclass(frozen=True, kw_only=True)
class LinkedRead:
    """A linked dataset to be read onto a Target's rows.

    - `link`, `columns`: how it is linked, and the Predictors offered that are read from it;
    - `known_at`: the column that says when its rows were known, None where its values are fixed
      and it has no times, or there is no outcome time to read them before;
    - `known_at_text`: that column and why it is the one, in words, "" with none;
    - `later_dates`: a warning for each other date column of it that is later on some rows,
      where the Run file names no column.
    """

    link: Link
    columns: list[str]
    known_at: str | None
    known_at_text: str
    later_dates: list[str]


@dataclass(frozen=True, kw_only=True)
class DatasetLeftOut:
    """A `dataset` that isn't read, since it has no times and nothing says that its values are
    fixed: the Predictors offered from it, `columns`, and `why`, in words with what to do."""

    dataset: str
    columns: list[str]
    why: str

    @property
    def warning(self) -> str:
        """That the run goes on without the Predictors, and why."""
        return f"The run goes on without {joined_as_list(self.columns)}. {self.why}"


@dataclass(frozen=True, kw_only=True)
class LinkedReads:
    """How the Predictors that a Target's dataset lacks are read onto its rows.

    - `reads`, `left_out`: the datasets that are read, and those that aren't;
    - `outcome`: the column read as each row's outcome time, None for none, and `cutoff_column`,
      the one the Run file names as an earlier cutoff;
    - `cutoff_text`: what each row's cutoff is, in words.
    """

    reads: list[LinkedRead]
    left_out: list[DatasetLeftOut]
    outcome: str | None
    cutoff_column: str | None
    cutoff_text: str

    @property
    def columns_left_out(self) -> list[str]:
        """The Predictors that the run goes on without."""
        return list(chain.from_iterable(each.columns for each in self.left_out))


@dataclass(frozen=True, kw_only=True)
class Matches:
    """The rows of a linked dataset read for each Target row, in the Target rows' order.

    - `rows`: the linked dataset's row positions, by key and then by when they were known;
    - `starts`, `counts`: Target row i reads `rows[starts[i]:starts[i] + counts[i]]`;
    - `left_out`: why the dataset isn't read at all, "" where it is.
    """

    rows: np.ndarray
    starts: np.ndarray
    counts: np.ndarray
    left_out: str

    @property
    def last_rows(self) -> np.ndarray:
        """The row last known before each Target row's cutoff, -1 where it reads none."""
        last = np.full(len(self.starts), -1, dtype=np.int64)
        has_rows = self.counts > 0
        last[has_rows] = self.rows[self.starts[has_rows] + self.counts[has_rows] - 1]
        return last


@dataclass(frozen=True, kw_only=True)
class Summary:
    """One summary of the rows each Target row reads: the Predictor list that adds it, `kind`
    (one of SUMMARY_LISTS); the `column` it is of, None where it is of the rows themselves; its
    `values`, missing where there is nothing to sum up; and its `unit`, "hours" or "days" for a
    time, else ""."""

    kind: str
    column: str | None
    values: np.ndarray
    unit: str = ""


@dataclass(frozen=True, kw_only=True)
class LinkMark:
    """Something about a link that looks wrong: its `kind`, and `text`, what was seen."""

    kind: str
    text: str


@dataclass(frozen=True, kw_only=True)
class LinkEvidence:
    """What one link shows.

    - `target_rows`, `rows_matched`, `rows_known_before`: the Target rows, those whose key the
      linked dataset has, and those with at least one row to read: one known before their
      cutoff, or any with their key where values are fixed;
    - `rows_without_key`, `rows_without_cutoff`: the Target rows missing a key, and those whose
      key the linked dataset has but whose cutoff is missing: neither can read a row;
    - `rows_without_known_time`: the Target rows with a cutoff whose matching rows all have no
      time, so none of them can be read;
    - `rows_per_key_median`, `rows_per_key_most`: how many rows each of its keys has;
    - `in_order_share`: of the pairs of a Target row and a row with its key that both have a
      time, the share known before the cutoff, and `shuffled_in_order_share`, the average of the
      same over `SHUFFLES` shuffles of the keys; None where there is no such pair;
    - `order_sign`: what the first share says of the key beside the shuffles', such as
      `ABOVE_SHUFFLED`; None where there is no share;
    - `marks`: what looks wrong;
    - `text`: the evidence in words.
    """

    target_rows: int
    rows_matched: int
    rows_known_before: int
    rows_without_key: int
    rows_without_cutoff: int
    rows_without_known_time: int
    rows_per_key_median: float
    rows_per_key_most: int
    in_order_share: float | None
    shuffled_in_order_share: float | None
    order_sign: str | None
    marks: list[LinkMark]
    text: str


@dataclass(frozen=True, kw_only=True)
class _KeyCodes:
    """Each row's key as a whole number from 0 to `count` - 1, one numbering for the Target's
    dataset (`targets`) and the linked one (`linked`), -1 where the key is missing."""

    targets: np.ndarray
    linked: np.ndarray
    count: int


@dataclass(frozen=True, kw_only=True)
class _KeyColumn:
    """One key column of a link: its `codes` in both datasets, and `keys`, each code's key."""

    column: str
    codes: _KeyCodes
    keys: np.ndarray


@dataclass(frozen=True, kw_only=True)
class _Kinds:
    """A column of the linked dataset that may tell kinds of row apart: each row's level as a
    code (-1 for none), and the `levels` the codes stand for."""

    column: str
    codes: np.ndarray
    levels: list[str]

    def totals_of(self, amounts: np.ndarray, rows: np.ndarray | None = None) -> np.ndarray:
        """The sum of `amounts` over each level's rows: every row, or those at `rows`."""
        codes = self.codes if rows is None else self.codes[rows]
        # The place before the first takes the rows with no level.
        return np.bincount(codes + 1, weights=amounts, minlength=len(self.levels) + 1)[1:]

    def level_text(self, level: int) -> str:
        return f'"{self.levels[level]}"'


@dataclass(frozen=True, kw_only=True)
class _RowOrder:
    """How often each row with a key and a time was known before a cutoff.

    - `rows`: the rows' positions in the linked dataset;
    - `pairs`: how many Target rows with a cutoff have each one's key;
    - `reads`, `shuffled_reads`: how many of those read it, as linked and with keys shuffled
      once;
    - `shuffled_totals`: all the rows' reads together, for each shuffle of the keys;
    - `most_in_order`: the largest share of the matching Target rows that some pairing of keys
      and cutoffs gives every row of their key in time.
    """

    rows: np.ndarray
    pairs: np.ndarray
    reads: np.ndarray
    shuffled_reads: np.ndarray
    shuffled_totals: np.ndarray
    most_in_order: float

    def shares(self) -> tuple[float, np.ndarray] | None:
        """The share of all pairs known before the cutoff, as linked and for each shuffle of
        the keys; None where there is no pair."""
        pairs = self.pairs.sum()
        if pairs == 0:
            return None
        return float(self.reads.sum() / pairs), self.shuffled_totals / pairs


def link_of(run_file: dict[str, object], dataset: str) -> Link:
    """The link of the Clean dataset `dataset`, as `run_file` names it, else the Unit key."""
    named = link_named_for(run_file, dataset)
    keys = named["keys"]
    if keys is None:
        unit_key = run_file["split"]["unit_key"]
        if unit_key is None:
            refuse(f"Nothing links {dataset} to the Target's dataset. In the Run file's "
                   "links.datasets, name the key columns the two share. If one Unit key "
                   "links every dataset, you can name it once instead, in split.unit_key.")
        keys = [unit_key]
    return Link(dataset=dataset, keys=list(keys), known_at=named["known_at"],
                fixed=named["fixed"])


def link_named_for(run_file: dict[str, object], dataset: str) -> dict[str, object]:
    """What `run_file` names for the link of `dataset`, or that it names nothing."""
    for entry in run_file["links"]["datasets"]:
        if entry["dataset"] == dataset:
            return entry
    return {"keys": None, "known_at": None, "fixed": False}


def cutoffs_of(targets: pd.DataFrame, outcome_time_column: str, cutoff_column: str | None
               ) -> np.ndarray:
    """Each row of `targets`' cutoff: its outcome time or, where `cutoff_column` is named, the
    earlier of the two, a date with no hour at the end of its day. It is NaT, and the row reads
    nothing, where either time is missing."""
    return cutoff_bounds_of(targets, outcome_time_column, cutoff_column)[1]


def cutoff_bounds_of(targets: pd.DataFrame, outcome_time_column: str,
                     cutoff_column: str | None) -> tuple[np.ndarray, np.ndarray]:
    """The earliest and the latest that each row of `targets`' cutoff may be: they differ only
    where a date has no hour. Rows are read before the latest (`cutoffs_of`)."""
    earliest = targets[outcome_time_column].to_numpy(dtype=SECONDS)
    latest = seconds_known_of(targets[outcome_time_column])
    if cutoff_column is None:
        return earliest, latest
    # A missing time on either side stays missing.
    return (np.minimum(earliest, targets[cutoff_column].to_numpy(dtype=SECONDS)),
            np.minimum(latest, seconds_known_of(targets[cutoff_column])))


def rests_on_a_date(rows: np.ndarray, known_at: pd.Series, earliest_cutoffs: np.ndarray
                    ) -> np.ndarray:
    """Whether each Target row reads a row (`rows`, -1 for none, of a dataset known at
    `known_at`) that only a date with no hour places on the day of its cutoff, so that nothing
    shows it came before it. `earliest_cutoffs` is the first `cutoff_bounds_of` gives."""
    reads = rows >= 0
    rests = np.zeros(len(rows), dtype=bool)
    rests[reads] = seconds_known_of(known_at)[rows[reads]] >= earliest_cutoffs[reads]
    return rests


def matches_of(link: Link, targets: pd.DataFrame, linked: pd.DataFrame, cutoffs: np.ndarray, *,
               time_column: str | None = None, end_column: str | None = None) -> Matches:
    """The rows of `linked`, the dataset `link` names, read for each row of `targets`: those
    with its keys, known strictly before its cutoff in `cutoffs`. `time_column` and
    `end_column` are when each row happened and ended, None where the dataset has none."""
    known = _known_times_of(link, linked, time_column, end_column)
    if known is None and not link.fixed:
        nothing = np.zeros(len(targets), dtype=np.int64)
        return Matches(rows=nothing[:0], starts=nothing, counts=nothing,
                       left_out=_left_out_text(link.dataset))
    codes = _codes_of(link, targets, linked)
    keyed = keyed_rows_of(codes.linked, codes.count, known)
    return _matches_among(keyed, codes.targets, cutoffs)


def rows_at(column: pd.Series, rows: np.ndarray | None) -> pd.Series:
    """`column` at the positions `rows`, missing where one is -1; all of it, not copied, where
    `rows` is None."""
    if rows is None:
        return column
    values = column.array
    if not isinstance(column.dtype, pd.CategoricalDtype):
        values = column.to_numpy()
    return pd.Series(pd.api.extensions.take(values, rows, allow_fill=True), name=column.name)


def has_summaries(matches: Matches, training: np.ndarray) -> bool:
    """Whether any Target row that `training` marks reads more than one row: with one at most,
    a summary says nothing the last value doesn't."""
    return bool((matches.counts[training] > 1).any())


def summary_lists_of(types: list[str], *, is_timed: bool) -> list[str]:
    """The SUMMARY_LISTS that a dataset with several rows to read gives, from the `types` of
    the columns read from it: the number summaries only where one is a number, the time since
    the last row only where its rows have times."""
    lists = [COUNT_SUMMARY]
    if any(kind in SUMMARIZED_TYPES for kind in types):
        lists = [*NUMBER_SUMMARIES, *lists]
    return [*lists, TIME_SUMMARY] if is_timed else lists


def summaries_of(matches: Matches, numbers: dict[str, np.ndarray], known_at: pd.Series | None,
                 cutoffs: np.ndarray, *, in_days: bool) -> list[Summary]:
    """Every summary of the rows `matches` gives each Target row: of each column of the linked
    dataset in `numbers`, of its present values; how many rows there are, 0 where it reads
    none; and, where they have times (`known_at`), how long before its cutoff in `cutoffs` the
    last was known, in hours, or in whole days where `in_days`, as when a date has no hour."""
    reads = matches.counts > 0
    # A Target row reads its key's rows from the first, so a running summary over each key's
    # rows holds every Target row's. The work grows with the rows, not with the rows read.
    firsts = np.unique(matches.starts[reads])
    key_of_row = np.searchsorted(firsts, np.arange(len(matches.rows)), side="right")
    ends = matches.starts[reads] + matches.counts[reads] - 1

    def at_ends(running: np.ndarray) -> np.ndarray:
        values = np.full(len(reads), np.nan)
        values[reads] = running[ends]
        return values
    summaries = []
    for column, held in numbers.items():
        values = pd.Series(held[matches.rows])
        present = values.notna()
        # An array of its own: pandas 3 gives one that can't be written to.
        count = present.astype(np.float64).groupby(key_of_row).cumsum().to_numpy(copy=True)
        count[count == 0] = np.nan
        total = values.fillna(0.0).groupby(key_of_row).cumsum().to_numpy()
        lowest = values.fillna(np.inf).groupby(key_of_row).cummin().to_numpy()
        highest = values.fillna(-np.inf).groupby(key_of_row).cummax().to_numpy()
        has_none = np.isnan(count)
        for kind, running in zip(NUMBER_SUMMARIES, (total / count, lowest, highest),
                                 strict=True):
            summaries.append(Summary(kind=kind, column=column, values=at_ends(
                np.where(has_none, np.nan, running))))
    summaries.append(Summary(kind=COUNT_SUMMARY, column=None,
                             values=matches.counts.astype(np.float64)))
    if known_at is not None:
        since = np.full(len(reads), np.nan)
        last = known_at.to_numpy(dtype=SECONDS)[matches.last_rows[reads]]
        if in_days:
            days = cutoffs[reads].astype("datetime64[D]") - last.astype("datetime64[D]")
            since[reads] = days.astype(np.int64)
        else:
            since[reads] = (cutoffs[reads] - last).astype(np.int64) / SECONDS_AN_HOUR
        summaries.append(Summary(kind=TIME_SUMMARY, column=None, values=since,
                                 unit="days" if in_days else "hours"))
    return summaries


def last_rows_of(link: Link, targets: pd.DataFrame, linked: pd.DataFrame, cutoffs: np.ndarray
                 ) -> LastRows:
    """The row of `linked` last known before each row of `targets`' cutoff, as `matches_of`
    reads them, and which of the rows that read none have their keys there all the same."""
    known = _known_times_of(link, linked, None, None)
    codes = _codes_of(link, targets, linked)
    keyed = keyed_rows_of(codes.linked, codes.count, known)
    rows = _matches_among(keyed, codes.targets, cutoffs).last_rows
    # The extra place at -1 takes the rows with no key.
    has_timed_row = np.append(keyed.sizes > 0, False)[codes.targets]
    has_row = np.append(codes_present(codes.linked, codes.count), False)[codes.targets]
    reads_none = rows < 0
    return LastRows(rows=rows, has_only_later_rows=reads_none & has_timed_row,
                    has_only_untimed_rows=reads_none & has_row & ~has_timed_row)


def evidence_of(link: Link, targets: pd.DataFrame, linked: pd.DataFrame, cutoffs: np.ndarray, *,
                seed: int, time_column: str | None = None, end_column: str | None = None
                ) -> LinkEvidence:
    """What `link` shows, given what `matches_of` takes. `seed` shuffles the keys."""
    codes = None
    marks = []
    for key_column in _key_columns_of(link, targets, linked):
        marks += _written_two_ways_marks(link, key_column)
        codes = _paired_codes_of(codes, key_column.codes)
    del key_column
    rows_per_key = np.bincount(codes.linked[codes.linked >= 0], minlength=codes.count)
    rows_matched, rows_without_cutoff = _matched_counts(rows_per_key, codes.targets, cutoffs)
    rows_without_key = int(np.count_nonzero(codes.targets < 0))
    rows_per_key = rows_per_key[rows_per_key > 0]

    known = _known_times_of(link, linked, time_column, end_column)
    rows_known_before = rows_without_known_time = 0
    order = None
    if known is not None or link.fixed:
        keyed = keyed_rows_of(codes.linked, codes.count, known)
        matches = _matches_among(keyed, codes.targets, cutoffs)
        rows_known_before = int((matches.counts > 0).sum())
        if known is not None:
            rows_without_known_time = (rows_matched - rows_without_cutoff
                                       - _count_with_a_known_row(keyed, codes.targets, cutoffs))
            reads = _reads_by_row(matches)
            del matches
            order = _row_order_of(keyed, reads, codes.targets, cutoffs, seed)
            marks += _reused_marks(link, linked, keyed)
    filled_signs, order_signs = _signs_of_two_processes(
        linked, {*link.keys, link.known_at, time_column, end_column}, order)
    marks += _two_processes_marks(link, filled_signs + order_signs)
    in_order_share = shuffled_share = order_sign = None
    shares = None if order is None else order.shares()
    if shares is not None:
        in_order_share, shuffled_share = shares[0], float(shares[1].mean())
        order_sign = _order_sign_of(*shares, order.most_in_order,
                                    kinds_differ=bool(order_signs))
        marks += _no_better_marks(link, in_order_share, shuffled_share, order_sign)

    evidence = LinkEvidence(
        target_rows=len(targets), rows_matched=rows_matched,
        rows_known_before=rows_known_before, rows_without_key=rows_without_key,
        rows_without_cutoff=rows_without_cutoff,
        rows_without_known_time=rows_without_known_time,
        rows_per_key_median=float(np.median(rows_per_key)) if len(rows_per_key) else 0.0,
        rows_per_key_most=int(rows_per_key.max(initial=0)),
        in_order_share=in_order_share, shuffled_in_order_share=shuffled_share,
        order_sign=order_sign, marks=marks, text="")
    return replace(evidence, text=_evidence_text(link, evidence, has_times=known is not None))


# --- Which dataset each Predictor is read from ------------------------------------------------


def home_of(types_by_dataset: dict[str, dict[str, str]], target_columns: list[str],
            predictors: list[str]) -> Home | None:
    """The first dataset of `types_by_dataset`, each one's column types by its name, that holds
    `target_columns` and every one of `predictors`, or, where none does, the first that holds
    `target_columns`; None where none holds those."""
    first = None
    for dataset, types in types_by_dataset.items():
        if not all(name in types for name in target_columns):
            continue
        home = Home(dataset=dataset, lacking=[name for name in predictors if name not in types])
        if not home.lacking:
            return home
        if first is None:
            first = home
    return first


def lacking_by_home(homes: list[Home]) -> dict[str, list[str]]:
    """Every Predictor that some Target read from a dataset lacks there, each once, by that
    dataset's name; a dataset that lacks none has no entry."""
    lacking: dict[str, dict[str, None]] = {}
    for home in homes:
        if home.lacking:
            lacking.setdefault(home.dataset, {}).update(dict.fromkeys(home.lacking))
    return {dataset: list(names) for dataset, names in lacking.items()}


def linked_reads_of(run_file: dict[str, object], home: LinkableDataset,
                    datasets: list[LinkableDataset], offered: list[str],
                    graphs: list[CausalGraph]) -> LinkedReads:
    """How each of the Predictors `offered` that `home` lacks is read onto its rows from the one
    of `datasets` that holds it, as `run_file` says; refused where it can't be. A dataset with
    no times that isn't said to be fixed is left out; one with times is refused where there is
    no outcome time to read them before, unless it is said to be fixed. `graphs` are the Causal
    graphs the run reads, which may name a dataset's end time."""
    return reads_of_datasets(run_file, home, _datasets_holding(offered, home, datasets), graphs)


def reads_of_datasets(run_file: dict[str, object], home: LinkableDataset,
                      wanted: list[ColumnsWanted], graphs: list[CausalGraph]) -> LinkedReads:
    """`linked_reads_of`, where which dataset each column is read from is already known, as a
    Causal graph's Nodes say it in `wanted`."""
    if run_file["split"]["unit_key"] is None:
        run_file = run_file | {"split": {"unit_key": home.unit_key}}
    cutoff_column = run_file["links"]["cutoff_column"]
    outcome, cutoff_text = _outcome_time_of(run_file, home, cutoff_column)
    reads = []
    left_out = []
    for each in wanted:
        dataset = each.dataset
        named = link_named_for(run_file, dataset.name)
        known_at, known_at_text = _known_at_of(named["known_at"], dataset, graphs)
        if known_at is None and not named["fixed"]:
            left_out.append(DatasetLeftOut(dataset=dataset.name, columns=each.columns,
                                           why=_left_out_text(dataset.name)))
            continue
        link = link_of(run_file, dataset.name)
        if known_at is not None and outcome is None:
            if not link.fixed:
                refuse(f"The rows of {dataset.name} have times, and nothing says when each "
                       f"outcome in {home.name} was recorded, so no row can be shown to come "
                       f"before it. Name the column of {home.name} that holds the outcome's "
                       "time in the Run file's effects.outcome_time_column. Or, if the values "
                       f"of {dataset.name} never change, set fixed to true for it in the Run "
                       "file's links.datasets.")
            # Values that never change are the same whenever they were known.
            link, known_at, known_at_text = replace(link, known_at=None), None, ""
        later_dates = []
        if named["known_at"] is None and known_at is not None:
            later_dates = _later_dates_texts(dataset, known_at, each.date_read)
        reads.append(LinkedRead(link=link, columns=each.columns, known_at=known_at,
                                known_at_text=known_at_text, later_dates=later_dates))
    return LinkedReads(reads=reads, left_out=left_out, outcome=outcome,
                       cutoff_column=cutoff_column, cutoff_text=cutoff_text)


def is_timed_by_day(home: LinkableDataset, dataset: LinkableDataset, reads: LinkedReads,
                    read: LinkedRead) -> bool:
    """Whether the time from a row of `dataset` to a cutoff of `home` is known only in whole
    days, since the rows, the outcome or the cutoff's own column hold dates with no hour."""
    times = [dataset.columns[read.known_at]]
    times += [home.columns[name] for name in (reads.outcome, reads.cutoff_column)
              if name is not None]
    return any_holds_only_dates(times)


def any_holds_only_dates(times: list[pd.Series]) -> bool:
    """Whether any of the columns `times` holds dates with no hour, so that the time between
    two of them is known only in whole days."""
    return any(holds_only_dates(column.to_numpy(dtype=SECONDS)) for column in times)


def on_a_date_text(home: LinkableDataset, dataset: LinkableDataset, reads: LinkedReads,
                   read: LinkedRead, rows: int, training_rows: int) -> str:
    """The warning that `rows` of the `training_rows` Training rows of `home` read a row of
    `dataset` that only a date places on the day of their cutoff (`rests_on_a_date`): what it
    could do to the scores, and how to be surer."""
    dated, times_for = [], []
    if holds_only_dates(dataset.columns[read.known_at].to_numpy(dtype=SECONDS)):
        dated.append(f"{dataset.name}'s {read.known_at}")
        times_for.append(f"as known_at for {dataset.name} in the Run file's links.datasets")
    for column, name in ((reads.outcome, "effects.outcome_time_column"),
                         (reads.cutoff_column, "links.cutoff_column")):
        if column is not None and holds_only_dates(
                home.columns[column].to_numpy(dtype=SECONDS)):
            dated.append(f"{home.name}'s {column}")
            times_for.append(f"as the Run file's {name}")
    earlier_day = ""
    if any(home.types.get(key) in DATE_TYPES for key in read.link.keys):
        earlier_day = (" Or, where an earlier day's value is what mattered, link it by that "
                       "day in the Run file's links.datasets, in a column that both datasets "
                       "have.")
    limit = "outcome" if reads.cutoff_column is None else "cutoff"
    return (f"{only_dates_text(dated)}: {number_text(rows)} of the "
            f"{number_text(training_rows)} Training rows read a row of {dataset.name} from the "
            f"day of their {limit}, and the date alone doesn't show that it was known before "
            f"it. If it was written after the outcome, the scores can look better here than "
            f"they would on new rows. To be surer, attach times of day: name a column that "
            f"holds them {joined_as_list(times_for)}.{earlier_day}")


def no_predictor_left_text(target: str, left_out: list[DatasetLeftOut]) -> str:
    """Why a Target whose every Predictor is in a dataset `left_out` can't be read."""
    return f"{target} is left with no Predictor. {' '.join(each.why for each in left_out)}"


def _datasets_holding(offered: list[str], home: LinkableDataset,
                      datasets: list[LinkableDataset]
                      ) -> list[ColumnsWanted]:
    """Each of `datasets`, `home` aside, that holds some of the columns `offered`, with those;
    refused where none or several hold one of them."""
    found: dict[str, ColumnsWanted] = {}
    for name in offered:
        holding = [dataset for dataset in datasets
                   if dataset is not home and name in dataset.types]
        if not holding:
            refuse(f"No Clean dataset named in the Run file holds the Predictor {name}. Check "
                   "its name against the Clean datasets' columns, or name the Clean dataset "
                   "that holds it in inputs.clean_datasets.")
        if len(holding) > 1:
            names = joined_as_list([dataset.name for dataset in holding])
            refuse(f"The Predictor {name} is a column of {names}, so which one to read isn't "
                   "clear. Keep the one you mean in inputs.clean_datasets, or give the columns "
                   "different names in a Cleaning script.")
        wanted = found.setdefault(holding[0].name,
                                  ColumnsWanted(dataset=holding[0], columns=[]))
        wanted.columns.append(name)
    return list(found.values())


def _outcome_time_of(run_file: dict[str, object], home: LinkableDataset,
                     cutoff_column: str | None) -> tuple[str | None, str]:
    """The column of `home` read as each row's outcome time: the one the Run file names, else
    the date prepare split on, else None. With it, what each row's cutoff is, in words."""
    named = run_file["effects"]["outcome_time_column"]
    for key, column in (("effects.outcome_time_column", named),
                        ("links.cutoff_column", cutoff_column)):
        if column is not None and home.types.get(column) not in DATE_TYPES:
            refuse(f"The Run file's {key} names {column}, which isn't a date or a timestamp "
                   f"column of {home.name}, the dataset that holds the Target. Name one of "
                   "its date columns, or null.")
    outcome, text = named, f"the row's outcome time, `{named}`"
    if outcome is None:
        outcome = home.prepare["split"]["date_column"]
        text = (f"the row's outcome time, `{outcome}` (the date that prepare split the data "
                "on, used because effects.outcome_time_column names none)")
        if home.types.get(outcome) not in DATE_TYPES:
            outcome, text = None, ""
    if outcome is None and cutoff_column is not None:
        refuse(f"The Run file's links.cutoff_column gives an earlier time than the outcome's, "
               f"and {home.name} has no outcome time. Name it in "
               "effects.outcome_time_column.")
    if cutoff_column is not None:
        text += f", or its `{cutoff_column}` where that is earlier"
    return outcome, text


def _known_at_of(named: str | None, dataset: LinkableDataset, graphs: list[CausalGraph]
                 ) -> tuple[str | None, str]:
    """The column of `dataset` that says when its rows were known, and why it is the one, in
    words: the one `named` in the Run file, else the end time that one of `graphs` names, else
    the date that prepare split it on, else its first date column; None and "" with none."""
    if named is not None:
        if named not in dataset.types:
            _refuse_no_known_at(dataset.name, named)
        if dataset.types[named] not in DATE_TYPES:
            refuse(f"The Run file's links.datasets says that the rows of {dataset.name} were "
                   f"known at {named}, which is a {dataset.types[named]} column. Name a date "
                   "or a timestamp column.")
        return named, f"`{named}`, which the Run file names"
    for graph in graphs:
        end_column = _end_column_in(graph, dataset)
        if end_column is not None:
            return end_column, f"`{end_column}`, the end time that {graph.version} names"
    column = date_column_of(dataset.prepare, dataset.types)
    if column is None:
        return None, ""
    if column == dataset.prepare["split"]["date_column"]:
        return column, f"`{column}`, the date that prepare split it on"
    return column, f"`{column}`, its first date column"


def typical_lead_of(known_at: pd.Series, rows: np.ndarray, cutoffs: np.ndarray
                    ) -> float | None:
    """How long before its cutoff a Target row's value was typically known: the median hours
    from the time in `known_at` of the linked row each one reads (`rows`, -1 for none) to its
    cutoff in `cutoffs`. None where no row reads one."""
    reads = rows >= 0
    if not reads.any():
        return None
    leads = (cutoffs[reads] - seconds_known_of(known_at)[rows[reads]]).astype(np.int64)
    # A row dated its cutoff's own day, with no hour, is read too: it counts as no lead.
    return float(np.median(np.maximum(leads, 0))) / SECONDS_AN_HOUR


def node_orders_of(home: str, links: list[dict[str, object]], graphs: list[CausalGraph]
                   ) -> list[dict[str, object]]:
    """The orders in which the datasets linked to `home`, the Target's own, can be added with it
    as Nodes, for what each adds. Each holds its `datasets` and the `graph` that sets it: one
    for each of `graphs`, of the datasets it has a Node for, then time's, of them all, whose
    `graph` is None. `links` are the records of the links, each with its `known_at` and
    `typical_lead_hours`.

    In a graph's order a dataset stands where the last of its Nodes does, and two that the
    graph doesn't order keep time's order. Time's order puts those whose values never change
    first, then those known the longest before the cutoff, and `home` last."""
    leads = {}
    for link in links:
        lead = link["typical_lead_hours"]
        if link["known_at"] is None:
            lead = np.inf
        elif lead is None:
            # No row reads a value, so nothing says when: just before the Target's own.
            lead = -np.inf
        leads[link["dataset"]] = lead
    in_time = [*sorted(leads, key=lambda name: -leads[name]), home]
    orders = []
    for graph in graphs:
        places = {name: _last_node_in(graph, name) for name in in_time}
        placed = [name for name in in_time if places[name] is not None]
        orders.append({"datasets": _in_graph_order(graph, placed, places),
                       "graph": graph.version})
    return [*orders, {"datasets": in_time, "graph": None}]


def node_order_of(orders: list[dict[str, object]], read: set[str]
                  ) -> tuple[list[str], str | None]:
    """The order in which the datasets a model reads, `read`, are added as Nodes, and the
    Causal graph that sets it, None where time does: the first of `orders` (`node_orders_of`)
    that holds every one of them. Time's comes last and holds them all."""
    order = next(order for order in orders if read.issubset(order["datasets"]))
    return [name for name in order["datasets"] if name in read], order["graph"]


def _last_node_in(graph: CausalGraph, dataset: str) -> str | None:
    """The last of the Nodes of `graph` that `dataset` measures; None where it measures none."""
    last = None
    for node in graph.nodes:
        measured = [attached.dataset for attached in node.datasets]
        if dataset in measured and (last is None or comes_before(graph, last, node.name)):
            last = node.name
    return last


def _in_graph_order(graph: CausalGraph, datasets: list[str], places: dict[str, str | None]
                    ) -> list[str]:
    """`datasets` in the order of `graph`, where `places` gives each one's Node; those it
    doesn't order keep the order they are given in."""
    left = list(datasets)
    ordered = []
    while left:
        first = left[0]
        # One pass ends at a dataset that nothing left comes before, since each move goes back
        # along the graph's arrows.
        for name in left:
            if comes_before(graph, places[name], places[first]):
                first = name
        ordered.append(first)
        left.remove(first)
    return ordered


def _end_column_in(graph: CausalGraph, dataset: LinkableDataset) -> str | None:
    """The end time `graph` names for `dataset`: the later of the two dates of a Node that has
    the hours between them; None where it names none."""
    for node in graph.nodes:
        duration = event_columns_of(node.name)[DURATION]
        for attached in node.datasets:
            if attached.dataset != dataset.name or duration not in attached.columns:
                continue
            dates = [column for column in attached.columns
                     if dataset.types.get(column) in DATE_TYPES]
            if len(dates) == 2:
                events = pd.DataFrame({column: dataset.columns[column] for column in dates},
                                      copy=False)
                return start_and_end_of(events, dates)[1]
    return None


def date_column_of(prepare_run_file: dict[str, object], types: dict[str, str]) -> str | None:
    """The date a Clean dataset's Split cut on, or else its first date column, or None, given
    the Run file prepare kept in it and its columns' `types`."""
    date_column = prepare_run_file["split"]["date_column"]
    if date_column in types:
        return date_column
    dates = [name for name, column_type in types.items() if column_type in DATE_TYPES]
    if dates:
        return dates[0]
    return None


def _later_dates_texts(dataset: LinkableDataset, known_at: str, date_read: str | None
                       ) -> list[str]:
    """A warning for each other date column of `dataset` that is later than `known_at`, the one
    read by default, on some rows, but for `date_read`, which is read too. A date with no hour
    in `known_at` is the end of its day."""
    known = seconds_known_of(dataset.columns[known_at])
    texts = []
    for column, column_type in dataset.types.items():
        if column_type not in DATE_TYPES or column in (known_at, date_read):
            continue
        later = int((dataset.columns[column].to_numpy(dtype=SECONDS) > known).sum())
        if later:
            texts.append(
                f"In {dataset.name}, `{column}` is later than its `{known_at}` on "
                f"{number_text(later)} of {count_of(len(known), 'row')}. The run reads a row "
                f"as known at `{known_at}`, since the Run file names no column, so a value "
                f"recorded at `{column}` could be read before it was known. Name the column "
                f"that says when the values were known, as known_at for {dataset.name} in the "
                f"Run file's links.datasets.")
    return texts


# --- Keys and times ---------------------------------------------------------------------------


def _known_times_of(link: Link, linked: pd.DataFrame, time_column: str | None,
                    end_column: str | None) -> np.ndarray | None:
    """The earliest each row of `linked` may have been known, a date with no hour at the start
    of its day and NaT for no time; None where the dataset has no times."""
    column = link.known_at
    if column is None:
        column = end_column
    if column is None:
        column = time_column
    if column is None:
        return None
    if column not in linked:
        _refuse_no_known_at(link.dataset, column)
    return linked[column].to_numpy(dtype=SECONDS)


def _refuse_no_known_at(dataset: str, column: str) -> NoReturn:
    refuse(f'{dataset} has no column "{column}" to say when its rows were known. Name one of '
           "its columns as known_at in the Run file's links.datasets.")


def check_key_held(dataset: str, column: str, holder: str, columns: Container[str]) -> None:
    """Refuse the key `column` that links `dataset` where it isn't among the `columns` of
    `holder`, one of the two datasets it links."""
    if column not in columns:
        refuse(f'{dataset} is linked by "{column}", and {holder} has no such column. Name key '
               "columns both datasets have, in the Run file's links.datasets.")


def _key_columns_of(link: Link, targets: pd.DataFrame, linked: pd.DataFrame
                    ) -> Iterator[_KeyColumn]:
    """Each key column of `link`, numbered alike in both datasets, one at a time."""
    _check_keys_held(link, targets, linked)
    for column in link.keys:
        codes, keys = _key_codes_of(targets[column], linked[column])
        yield _KeyColumn(column=column, codes=codes, keys=keys)


def _codes_of(link: Link, targets: pd.DataFrame, linked: pd.DataFrame) -> _KeyCodes:
    """Each row's keys in both datasets as one code, over all of `link`'s key columns."""
    _check_keys_held(link, targets, linked)
    return link_codes_of(targets, linked, link.keys)


def _check_keys_held(link: Link, targets: pd.DataFrame, linked: pd.DataFrame) -> None:
    """Refuse a key column of `link` that either dataset lacks."""
    for column in link.keys:
        for name, table in ((TARGET_DATASET, targets), (link.dataset, linked)):
            check_key_held(link.dataset, column, name, table)


def link_codes_of(targets: Mapping[str, pd.Series], linked: Mapping[str, pd.Series],
                  keys: list[str]) -> _KeyCodes:
    """The columns `keys` of each row of `targets`, and of each of `linked`, together as one
    code, the same in both where every key is the same."""
    codes = None
    for key in keys:
        # Only which rows share a key is read, never which key has which number.
        key_codes, _ = _key_codes_of(targets[key], linked[key], in_level_order=True)
        codes = _paired_codes_of(codes, key_codes)
    return codes


def _key_codes_of(targets: pd.Series, linked: pd.Series, *, in_level_order: bool = False
                  ) -> tuple[_KeyCodes, np.ndarray]:
    """The codes of one key column, as each dataset holds it, in one numbering, and each code's
    key, numbered as they first appear or `in_level_order` (`_used_levels_of`)."""
    (target_codes, linked_codes), keys = _codes_shared_by([
        _used_levels_of(*_column_key_of(column), in_level_order=in_level_order)
        for column in (targets, linked)])
    return _KeyCodes(targets=target_codes, linked=linked_codes, count=len(keys)), keys


def _paired_codes_of(joint: _KeyCodes | None, further: _KeyCodes) -> _KeyCodes:
    """One code for each different pair of a code of `joint` and one of `further`, -1 where
    either is missing; `further` itself where `joint` is None, at a link's first key."""
    if joint is None:
        return further
    pairs = np.concatenate([
        first.astype(np.int64) * further.count + second
        for first, second in ((joint.targets, further.targets),
                              (joint.linked, further.linked))])
    is_missing = np.concatenate([(joint.targets < 0) | (further.targets < 0),
                                 (joint.linked < 0) | (further.linked < 0)])
    # Numbered again each time, so many key columns can't outgrow a whole number.
    numbers, different = pd.factorize(pairs)
    numbers[is_missing] = -1
    return _KeyCodes(targets=numbers[:len(joint.targets)],
                     linked=numbers[len(joint.targets):], count=len(different))


def _has_key_and_cutoff(target_codes: np.ndarray, cutoffs: np.ndarray) -> np.ndarray:
    """Whether each Target row has what it needs to read anything."""
    return (target_codes >= 0) & ~np.isnat(cutoffs)


def _matched_counts(rows_per_key: np.ndarray, target_codes: np.ndarray, cutoffs: np.ndarray
                    ) -> tuple[int, int]:
    """How many Target rows have a key that the linked dataset has, given how many rows it has
    for each key, and how many of those have no cutoff."""
    has_key = target_codes >= 0
    has_match = np.zeros(len(target_codes), dtype=bool)
    has_match[has_key] = rows_per_key[target_codes[has_key]] > 0
    return int(has_match.sum()), int((has_match & np.isnat(cutoffs)).sum())


def _count_with_a_known_row(keyed: KeyedRows, target_codes: np.ndarray, cutoffs: np.ndarray
                            ) -> int:
    """How many Target rows with a cutoff have their key in a row of `keyed`, each of which has
    a time, whether before the cutoff or after it."""
    keys = target_codes[_has_key_and_cutoff(target_codes, cutoffs)]
    return int(np.count_nonzero(keyed.sizes[keys]))


def _matches_among(keyed: KeyedRows, target_codes: np.ndarray, cutoffs: np.ndarray
                   ) -> Matches:
    """The rows of `keyed` with each Target row's key, known strictly before its cutoff."""
    can_read = _has_key_and_cutoff(target_codes, cutoffs)
    keys = target_codes[can_read].astype(np.int64)
    starts = np.zeros(len(target_codes), dtype=np.int64)
    counts = np.zeros(len(target_codes), dtype=np.int64)
    starts[can_read] = keyed.firsts[keys]
    if keyed.places is None:
        counts[can_read] = keyed.sizes[keys]
    else:
        ends = ends_of(keyed, keys, offsets_of(keyed, cutoffs[can_read]))
        counts[can_read] = ends - starts[can_read]
    return Matches(rows=keyed.rows, starts=starts, counts=counts, left_out="")


# --- What the times show ----------------------------------------------------------------------


def _row_order_of(keyed: KeyedRows, reads: np.ndarray, target_codes: np.ndarray,
                  cutoffs: np.ndarray, seed: int) -> _RowOrder:
    """How often each row of `keyed` was known in time, given its `reads` as linked. The
    cutoffs are shuffled among the Target rows that match, which pairs times as shuffled keys
    would and leaves each key's rows where they are."""
    pairs = _pairs_by_row(keyed, target_codes, cutoffs)
    matched = np.flatnonzero(_has_key_and_cutoff(target_codes, cutoffs))
    matched = matched[keyed.sizes[target_codes[matched]] > 0]
    keys = target_codes[matched].astype(np.int64)
    offsets = offsets_of(keyed, cutoffs[matched])
    del matched
    starts = keyed.firsts[keys]
    rng = np.random.default_rng(seed)
    totals = np.zeros(SHUFFLES, dtype=np.int64)
    for shuffle in range(SHUFFLES):
        counts = ends_of(keyed, keys, rng.permutation(offsets)) - starts
        totals[shuffle] = counts.sum()
        if shuffle == 0:
            shuffled_reads = _reads_by_row(
                Matches(rows=keyed.rows, starts=starts, counts=counts, left_out=""))
    del counts
    return _RowOrder(rows=keyed.rows, pairs=pairs, reads=reads, shuffled_reads=shuffled_reads,
                     shuffled_totals=totals, most_in_order=_most_in_order(keyed, keys, offsets))


def _most_in_order(keyed: KeyedRows, keys: np.ndarray, offsets: np.ndarray) -> float:
    """The largest share of Target rows, with `keys` and cutoffs at `offsets`, that some
    pairing of the two gives every row of their key before their cutoff; 0 with no rows."""
    if len(keys) == 0:
        return 0.0
    lasts = np.sort(keyed.places[keyed.firsts[keys] + keyed.sizes[keys] - 1]
                    - keys * keyed.span)
    # The keys whose rows end earliest take the earliest cutoffs that come after them. Every
    # key is served once enough of the first cutoffs, too early for any, are passed over.
    too_early = np.searchsorted(np.sort(offsets), lasts, side="right") - np.arange(len(lasts))
    return 1.0 - max(0, int(too_early.max())) / len(lasts)


def _order_sign_of(share: float, shuffled_shares: np.ndarray, most_in_order: float, *,
                   kinds_differ: bool) -> str:
    """What the `share` of pairs known before the cutoff says of a key beside the shares its
    shuffles give, by the shuffle test's p. `kinds_differ` is whether some kinds of row run
    another way in time than others, which no chance match does."""
    if p_value(share, shuffled_shares) <= ALPHA:
        return ABOVE_SHUFFLED
    if kinds_differ:
        return KINDS_DIFFER
    if most_in_order - shuffled_shares.mean() < LEAST_ROOM:
        return CANNOT_TELL
    if p_value(-share, -shuffled_shares) <= ALPHA:
        return BELOW_SHUFFLED
    return LIKE_SHUFFLED


def _pairs_by_row(keyed: KeyedRows, target_codes: np.ndarray, cutoffs: np.ndarray
                  ) -> np.ndarray:
    """How many Target rows with a cutoff have the key of each row of `keyed`."""
    has_both = _has_key_and_cutoff(target_codes, cutoffs)
    targets_per_key = np.bincount(target_codes[has_both], minlength=len(keyed.sizes))
    return np.repeat(targets_per_key, keyed.sizes)


def _reads_by_row(matches: Matches) -> np.ndarray:
    """How many Target rows read each of `matches.rows`: a running count of the reads that
    have started less those that have ended, so no pair is ever listed."""
    places = len(matches.rows) + 1
    changes = (np.bincount(matches.starts, minlength=places)
               - np.bincount(matches.starts + matches.counts, minlength=places))
    return np.cumsum(changes)[:-1]


# --- What looks wrong -------------------------------------------------------------------------


def _written_two_ways_marks(link: Link, key_column: _KeyColumn) -> list[LinkMark]:
    """A mark where the keys of `key_column` match more often with their spelling set aside,
    and one for each dataset that writes a key they share in a second way too."""
    codes = key_column.codes
    present = {TARGET_DATASET: codes_present(codes.targets, codes.count),
               link.dataset: codes_present(codes.linked, codes.count)}
    in_both = present[TARGET_DATASET] & present[link.dataset]
    if in_both.all():
        return []
    spellings = spelling_codes_of(key_column.keys)
    texts = [_written_two_ways_text(key_column.column, pair)
             for pair in keys_written_two_ways_of(present, key_column.keys, spellings)]
    texts += [_second_spelling_text(link, key_column.column, second)
              for second in second_spellings_of(present, key_column.keys, spellings)]
    return [LinkMark(kind=WRITTEN_TWO_WAYS, text=text) for text in texts]


def _reused_marks(link: Link, linked: pd.DataFrame, keyed: KeyedRows) -> list[LinkMark]:
    """A mark where some keys come back after a gap far beyond the usual one between a key's
    rows. A dataset whose keys nearly all have one row has no usual gap, so it isn't marked."""
    keys = keyed.places // keyed.span
    is_same_key = keys[1:] == keys[:-1]
    gaps = np.diff(keyed.places)[is_same_key]
    ordered = np.sort(gaps[gaps > 0])
    if len(ordered) < LEAST_GAPS:
        return []
    usual = float(np.median(ordered))
    is_far = ((ordered[1:] >= FAR_FROM_MEDIAN * usual)
              & (ordered[1:] >= FAR_FROM_NEXT * ordered[:-1]))
    if not is_far.any():
        return []
    least_far = ordered[1:][is_far.argmax()]
    reused = np.flatnonzero(is_same_key)[gaps >= least_far]
    count = len(np.unique(keys[reused]))
    example = linked[link.keys].iloc[keyed.rows[reused[0]]]
    example_text = joined_as_list([f'`{column}` "{key}"' for column, key in example.items()])
    text = (f"{count_of(count, 'key')} of {link.dataset} may be used again for something else, "
            f"such as {example_text}: at least {time_text(least_far)} pass between two of its "
            f"rows, where the usual gap is {time_text(usual)}. If they name different things, "
            f"give each its own key in a Cleaning script.")
    return [LinkMark(kind=REUSED, text=text)]


def _kinds_among(linked: pd.DataFrame, skipped: set[str | None]) -> Iterator[_Kinds]:
    """Each column of `linked`, but those `skipped`, that may tell kinds of row apart, one at a
    time: text, categories or true and false, with a few different values. A number is never
    read as one."""
    for column in linked.columns:
        values = linked[column]
        is_number = is_numeric_dtype(values.dtype) and not is_bool_dtype(values.dtype)
        if column in skipped or is_number or is_datetime64_any_dtype(values.dtype):
            continue
        codes, levels = pd.factorize(values)
        if 2 <= len(levels) <= MOST_KINDS:
            yield _Kinds(column=column, codes=codes.astype(np.int8),
                         levels=[str(level) for level in levels])


def _signs_of_two_processes(linked: pd.DataFrame, skipped: set[str | None],
                            order: _RowOrder | None) -> tuple[list[str], list[str]]:
    """A sentence for each sign in `linked` that a column tells two processes apart: columns
    filled for some of its kinds of row alone and then, where `order` is known, kinds that run
    differently in time. One column's kinds are read and let go before the next's."""
    gapped = [column for column in linked.columns if linked[column].hasnans]
    filled_signs = []
    order_signs = []
    for kinds in _kinds_among(linked, skipped):
        filled_signs += _filled_by_kind_texts(linked, gapped, kinds)
        if order is not None:
            order_signs += _order_by_kind_texts(kinds, order)
    return filled_signs, order_signs


def _filled_by_kind_texts(linked: pd.DataFrame, gapped: list[str], kinds: _Kinds) -> list[str]:
    """A sentence for each column of `gapped`, those with missing values, that is filled for
    some of `kinds` and not others."""
    rows = kinds.totals_of(np.ones(len(linked)))
    enough = np.flatnonzero(rows >= LEAST_ROWS_OF_A_KIND)
    if len(enough) < 2:
        return []
    texts = []
    for column in gapped:
        if column == kinds.column:
            continue
        shares = kinds.totals_of(linked[column].notna().to_numpy())[enough] / rows[enough]
        if shares.min() <= NEARLY_NEVER_FILLED and shares.max() >= OFTEN_FILLED:
            fullest = kinds.level_text(enough[shares.argmax()])
            emptiest = kinds.level_text(enough[shares.argmin()])
            texts.append(
                f"`{column}` is filled in {_share_text(shares.max())} of the rows where "
                f"`{kinds.column}` is {fullest} and {_share_text(shares.min())} of those "
                f"where it is {emptiest}")
    return texts


def _order_by_kind_texts(kinds: _Kinds, order: _RowOrder) -> list[str]:
    """A sentence where one of `kinds` was known before the cutoff far more often than
    another, and shuffled keys don't show the same."""
    pairs = kinds.totals_of(order.pairs, order.rows)
    enough = np.flatnonzero(pairs >= LEAST_ROWS_OF_A_KIND)
    if len(enough) < 2:
        return []
    shares = kinds.totals_of(order.reads, order.rows)[enough] / pairs[enough]
    shuffled = kinds.totals_of(order.shuffled_reads, order.rows)[enough] / pairs[enough]
    most, least = shares.argmax(), shares.argmin()
    # Kinds from different dates, such as quarters, differ as much with keys shuffled.
    apart = (shares[most] - shares[least]) - (shuffled[most] - shuffled[least])
    if apart < ORDER_APART:
        return []
    return [f"{_share_text(shares[most])} of the matches where `{kinds.column}` is "
            f"{kinds.level_text(enough[most])} were known before the cutoff, and "
            f"{_share_text(shares[least])} of those where it is "
            f"{kinds.level_text(enough[least])}"]


def _two_processes_marks(link: Link, signs: list[str]) -> list[LinkMark]:
    """One mark for the dataset, holding every sign that it holds two kinds of row."""
    if not signs:
        return []
    text = (f"{link.dataset} may hold rows of two processes: {'; '.join(signs)}. If they are "
            f"two processes, write each to a dataset of its own in a Cleaning script.")
    return [LinkMark(kind=TWO_PROCESSES, text=text)]


def _no_better_marks(link: Link, share: float, shuffled_share: float, order_sign: str
                     ) -> list[LinkMark]:
    """A mark where the key does no better than shuffled ones though a right key could."""
    if order_sign not in (LIKE_SHUFFLED, BELOW_SHUFFLED):
        return []
    keys = _keys_text(link)
    seen = (f"Linked by {keys}, the matching rows of {link.dataset} were known before the "
            f"cutoff in {_share_text(share)} of the pairs, and in "
            f"{_share_text(shuffled_share)} with the keys shuffled, the mean of {SHUFFLES} "
            f"shuffles. {_ORDER_SIGN_TEXTS[order_sign]}")
    if order_sign == LIKE_SHUFFLED:
        text = (f"{seen} Check {keys} at its source: does it name the same thing in both "
                f"datasets? If not, put the right key in with a Cleaning script.")
    else:
        text = (f"{seen} Check {keys} at its source, "
                f"and that the column read as when each row was known is the right one. If "
                f"either is wrong, put it right in a Cleaning script.")
    return [LinkMark(kind=NO_BETTER_THAN_SHUFFLED, text=text)]


# --- The words --------------------------------------------------------------------------------


def _left_out_text(dataset: str) -> str:
    return (f"{dataset} has no times, so its values could have changed after the outcome, "
            f"and it is left out. If its values never change, such as a product's weight, set "
            f"fixed to true for it in the Run file's links.datasets.")


def _written_two_ways_text(column: str, pair: KeysWrittenTwoWays) -> str:
    """What was seen of the keys of `column` that `pair` writes two ways."""
    merged = merged_keys_texts(pair)
    caution = ""
    if merged:
        caution = (f" But {' and '.join(merged)} would then no longer be told apart, a sign "
                   f"that these spellings can be different things.")
    return (f"Keys of `{column}` may be written two ways, such as {pair.first.example} in "
            f"{pair.first.node} and {pair.second.example} in {pair.second.node}. "
            f"Ignoring {SPELLING_SET_ASIDE}, the two datasets would share "
            f"{count_of(pair.more_units, 'more key')} than as written. Keys written "
            f"differently are never matched.{caution} Only where they name the same thing, "
            f"make them alike in a Cleaning script.")


def _second_spelling_text(link: Link, column: str, second: SecondSpelling) -> str:
    """What was seen of the keys of `column` that one dataset writes in a `second` way."""
    return (f"Keys of `{column}` may be written two ways within {second.node}, such as "
            f"{second.example} beside {second.matched_example}. {count_of(second.keys, 'key')} "
            f"there would be found among the keys that {TARGET_DATASET} and {link.dataset} "
            f"share, ignoring {SPELLING_SET_ASIDE}. Keys written differently are never "
            f"matched. Only where they name the same thing, make them alike in a Cleaning "
            f"script.")


def time_text(seconds: float) -> str:
    """A stretch of time in days, or in hours up to two days."""
    hours = seconds / SECONDS_AN_HOUR
    if hours <= 48:
        return duration_text(hours, "hour")
    return duration_text(hours / 24, "day")


def _share_text(share: float) -> str:
    """A share as a percent, a whole one with no decimals."""
    return percent_text(share, whole_bare=True)


def _keys_text(link: Link) -> str:
    return joined_as_list([f"`{key}`" for key in link.keys])


# What each sign says, after the two shares.
_ORDER_SIGN_TEXTS = {
    ABOVE_SHUFFLED: f"The share as linked is more than in any of the {SHUFFLES} shuffles.",
    LIKE_SHUFFLED: f"The share as linked is no more than in at least one of the {SHUFFLES} "
                   f"shuffles, so the match could be chance.",
    BELOW_SHUFFLED: f"The share as linked is less than in any of the {SHUFFLES} shuffles: more "
                    f"of its rows come after the cutoff than the shuffles put there.",
    KINDS_DIFFER: "Some kinds of its rows were known in time far more often than others, so "
                  "the two shares can't tell whether the key is right.",
    CANNOT_TELL: "With these times, even a right key might do little better than shuffled "
                 "keys, so the two shares can't tell whether the key is right.",
}


def _evidence_text(link: Link, evidence: LinkEvidence, *, has_times: bool) -> str:
    """`evidence` in words, with what it can't show."""
    sentences = [
        f"{link.dataset}, linked by {_keys_text(link)}: "
        f"{number_text(evidence.rows_matched)} of "
        f"{count_of(evidence.target_rows, 'Target row')} have a match.",
        f"Its keys have {count_of(evidence.rows_per_key_most, 'row')} at most, and a median of "
        f"{number_text(evidence.rows_per_key_median)}."]
    rows_that_read = count_of(evidence.rows_known_before, "Target row")
    if has_times:
        sentences.append(f"For {rows_that_read}, at least one matching row was known before "
                         f"the cutoff (the outcome time, unless the Run file names an earlier "
                         f"one).")
    elif link.fixed:
        sentences.append(f"{rows_that_read} can read a row, since the Run file says that its "
                         f"values are fixed.")
    else:
        sentences.append(_left_out_text(link.dataset))
    if evidence.in_order_share is not None:
        sentences.append(
            f"The next two shares count pairs, not Target rows: each Target row is paired with "
            f"every row that has its key, so it can count several times. Of the pairs where "
            f"the cutoff and the matching row's time are both there, the matching row was "
            f"known before the cutoff in {_share_text(evidence.in_order_share)}. The share is "
            f"{_share_text(evidence.shuffled_in_order_share)} with the keys shuffled, so that "
            f"rows are paired at random: the mean of {SHUFFLES} shuffles. "
            f"{_ORDER_SIGN_TEXTS[evidence.order_sign]}")
    elif not has_times:
        sentences.append("With no times, whether its rows were known early enough can't be "
                         "checked.")
    sentences.append("Finding a match doesn't show that a key is right: two unrelated "
                     "datasets both numbered from 1 match in full, and times can't tell a key "
                     "from one whose rows have nearly the same times.")
    return " ".join(sentences)
