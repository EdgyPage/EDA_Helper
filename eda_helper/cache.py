"""The column cache: one `.npy` memmap per column, written in the convert-and-cache pass
with one-pass statistics merged across chunks, and kept in the Study between runs. Exact
quantiles come from a column's memmap, and a stated, seeded sample from here.

A column folder (the cache, a Clean dataset or a Derived set) holds `columns.json`, which
lists its columns in order with each one's type and file; one `<file>.npy` per column; and
`<file>.levels.json` beside each column stored as codes. How each type is stored:

- numeric and integer: float64, a missing value NaN. float64 keeps money exactly as written
  (19999.99 stays 19999.99, where float32 would not) and every whole number below 2**53;
  an integer column's value beyond that counts as failed;
- date and timestamp: datetime64 at one-second resolution, a missing value NaT;
- boolean, categorical, ordinal, identifier and free text: integer codes into the column's
  levels, a missing value -1. A boolean's levels are "false" and "true"; an ordinal's are in
  its order; any other's in the order the values first appear.
"""

from __future__ import annotations

import json
import math
import re
import shutil
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd

from .records import Sample
from .read import SOURCE_ROWS_FILE, raw_files_of
from .refusals import refuse

# The file in a column cache that holds the size and hash of each Raw data file it was made
# from.
RAW_FILES_FILE = ".raw-files.json"
# The eleven types a column can be decided as, by how each is stored.
MEASURE_TYPES = ("numeric", "integer")
DATE_TYPES = ("date", "timestamp")
CODED_TYPES = ("boolean", "categorical", "ordinal", "identifier", "free text")
# A latitude's and a longitude's largest size either side of 0. Each is stored as a number, with
# a value past it, or a 0, read as missing. Neither is a measure: a place is read only through
# its location features, so neither enters the one-pass statistics.
COORDINATE_LIMITS = {"latitude": 90, "longitude": 180}
# The types stored as float64.
NUMBER_TYPES = (*MEASURE_TYPES, *COORDINATE_LIMITS)
# The coded types whose values are counted per level as the pass goes. An identifier's or free
# text's levels are nearly one per row, so counting them says nothing.
COUNTED_TYPES = ("boolean", "categorical", "ordinal")
# The largest whole number float64 tells apart from its neighbours, 2**53 - 1: an integer
# column's value beyond it may not be stored as written (2**53 + 1 reads as 2**53), so it
# counts as failed.
LARGEST_EXACT_WHOLE_NUMBER = 2 ** 53 - 1
# How a boolean is written in Raw data, read without regard to case: the code of each word.
BOOLEAN_CODES = {"false": 0, "no": 0, "n": 0, "f": 0, "0": 0,
                 "true": 1, "yes": 1, "y": 1, "t": 1, "1": 1}
BOOLEAN_LEVELS = ["false", "true"]
# The date format read when a date or timestamp's type names none.
DEFAULT_DATE_FORMAT = "ISO8601"
# The file that lists a column folder's columns.
COLUMN_INDEX_FILE = "columns.json"
# What `columns.json` says a folder is, so nothing mistakes one kind of folder for another.
CACHE_KIND = "column cache"
# How many rows a step that walks a whole column reads at once: 800 KB of float64.
SLICE_ROWS = 100_000
# The most bins a histogram has, however many the Freedman–Diaconis rule asks for.
MOST_BINS = 100


@dataclass(frozen=True, kw_only=True)
class CacheStatistics:
    """What the convert-and-cache pass learned in its one pass over the rows.

    `measures` are the numeric and integer columns, in order. For each pair of measures `a`
    and `b`, at `[a, b]`: `counts` is the rows where both are present, `means` the mean of
    `a` over those rows, and `comoments` the sum of the products of each one's distance from
    its mean over those rows (a centred cross-product: divided by the count less one, it is
    the covariance). On the diagonal these are each measure's count, mean and sum of squared
    distances, which `column_means` and `column_variances` give by name. `missing` counts
    each column's missing values; `failed` counts the values that were present but couldn't
    be read as the column's type, and are missing now; `level_counts` counts each level of a
    boolean, categorical or ordinal column, in the order of its levels.
    """

    rows: int
    measures: list[str]
    counts: np.ndarray
    means: np.ndarray
    comoments: np.ndarray
    column_means: dict[str, float]
    column_variances: dict[str, float]
    missing: dict[str, int]
    failed: dict[str, int]
    level_counts: dict[str, list[int]]


def write_column_cache(chunks: Iterable[pd.DataFrame],
                       column_types: dict[str, dict[str, object]],
                       cache_folder: Path, sources: Sequence[Path] = ()) -> CacheStatistics:
    """Convert each chunk of Raw data strings to each column's decided type and cache every
    column in `cache_folder`, one `.npy` file each, holding one chunk at a time. Returns the
    one-pass statistics, also written to the folder's `statistics.json`.

    `column_types` maps each column to cache to its decided type, as a type Proposal's
    change gives it: `{"type": "numeric"}`, and where it applies `"missing"` (the column's
    missing markers, such as ["N/A", "-"]), `"strip"` (characters to remove before reading a
    number, such as ["$", ","]), `"format"` (a date's format, such as "%d/%m/%Y") and
    `"order"` (an ordinal's levels, lowest first). `sources` are the Raw data the chunks come
    from, whose files are hashed once the last chunk is read (`read_raw_files`). A cache already
    in `cache_folder` is replaced only once the new one is whole.
    """
    _check_column_types(column_types)
    _check_cache_folder(cache_folder)
    partial = cache_folder.with_name(f"{cache_folder.name}.partial")
    if partial.exists():
        shutil.rmtree(partial)
    partial.mkdir(parents=True)
    files = file_names_of(list(column_types))
    try:
        tally = _pass_over(chunks, column_types, partial, files)
        if tally.rows == 0:
            refuse("The Raw data has no rows, so there is nothing to prepare.")
        if sources:
            text = json.dumps({"sources": raw_files_of(sources)}, ensure_ascii=False, indent=1)
            (partial / RAW_FILES_FILE).write_text(text, encoding="utf-8", newline="\n")
        statistics = _finish_cache(partial, tally, column_types, files)
    except BaseException:
        shutil.rmtree(partial)
        raise
    if cache_folder.exists():
        shutil.rmtree(cache_folder)
    partial.rename(cache_folder)
    return statistics


def read_raw_files(cache_folder: Path) -> list[list[dict[str, object]]] | None:
    """Each source's files as the pass that wrote `cache_folder` read them
    (`read.raw_files_of`), or None where it saved none."""
    path = cache_folder / RAW_FILES_FILE
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))["sources"]


def read_cache_statistics(cache_folder: Path) -> CacheStatistics:
    """The one-pass statistics the convert-and-cache pass wrote into `cache_folder`, read
    again in a later run without another pass over the rows."""
    saved = json.loads((cache_folder / "statistics.json").read_text(encoding="utf-8"))
    for name in ("counts", "means", "comoments"):
        saved[name] = np.array(saved[name], dtype=np.float64).reshape(
            len(saved["measures"]), len(saved["measures"]))
    return CacheStatistics(**saved)


def cached_column(cache_folder: Path, column: str) -> np.ndarray:
    """The cached `column` from `cache_folder`, mapped from its `.npy` file without being
    read into memory: float64 for a measure, datetime64 for a date, and codes into its
    levels (`read_levels`) for any other. The one function that opens a cached column, in
    the cache, a Clean dataset or a Derived set alike."""
    entry = read_column_entry(cache_folder, column)
    return np.load(cache_folder / f"{entry['file']}.npy", mmap_mode="r")


def exact_quantiles(values: np.ndarray, probabilities: list[float]) -> list[float]:
    """The exact quantiles of `values` at each of `probabilities`, such as [0.25, 0.5,
    0.75], missing values left out: from every value, not an estimate, and between two
    values the straight line between them (numpy's default). All missing gives NaN each.
    The one function for quantiles.

    It holds one copy of the column's present values, 8 bytes a row, while it works."""
    # A plain array of the present values, which np.quantile may reorder: a memmap's own
    # values are read-only.
    in_memory = np.asarray(values)
    present = in_memory[~np.isnan(in_memory)]
    if present.size == 0:
        return [math.nan for _ in probabilities]
    with np.errstate(over="ignore", invalid="ignore"):
        quantiles = np.quantile(present, probabilities, overwrite_input=True)
    if not np.isfinite(quantiles).all():
        _restore_finite_quantiles(present, probabilities, quantiles)
    return [float(quantile) for quantile in quantiles]


def _restore_finite_quantiles(values: np.ndarray, probabilities: list[float],
                              quantiles: np.ndarray) -> None:
    """Interpolate without subtracting opposite-sign bounds whose spread overflows."""
    indices = np.flatnonzero(~np.isfinite(quantiles))
    positions = np.asarray(probabilities)[indices] * (len(values) - 1)
    lower = np.floor(positions).astype(np.intp)
    upper = np.ceil(positions).astype(np.intp)
    values.partition(np.unique(np.r_[lower, upper]))
    for index, position, low, high in zip(indices, positions, lower, upper, strict=True):
        left, right = float(values[low]), float(values[high])
        if math.isfinite(left) and math.isfinite(right):
            share = float(position - low)
            quantiles[index] = left * (1 - share) + right * share


@dataclass(frozen=True, kw_only=True)
class Histogram:
    """A measure's histogram: `counts[i]` values fall from `edges[i]` up to `edges[i + 1]`,
    the last bin taking its top edge too. `n` is the values counted, missing ones left out;
    `rule` says how the bins were chosen, for the graph's caption."""

    edges: np.ndarray
    counts: np.ndarray
    n: int
    rule: str


def histogram_of(values: np.ndarray) -> Histogram:
    """The histogram of a measure's `values`, missing ones left out, on fixed edges from its
    smallest to its largest value, counted a slice at a time and summed. The bins are as
    wide as the Freedman–Diaconis rule says (twice the interquartile range over the cube
    root of n), but never more than 100 of them."""
    lowest, lower_quartile, upper_quartile, highest = exact_quantiles(
        values, [0.0, 0.25, 0.75, 1.0])
    if math.isnan(lowest):
        return Histogram(edges=np.array([0.0, 1.0]), counts=np.zeros(1, dtype=np.int64), n=0,
                         rule="no values")
    n = int(np.count_nonzero(~np.isnan(values)))
    if lowest == highest:
        return Histogram(edges=np.array([lowest - 0.5, highest + 0.5]),
                         counts=np.array([n], dtype=np.int64), n=n,
                         rule="one value, so one bin")
    # The bins the rule asks for; a column whose middle half is one value asks for endless
    # narrow ones.
    asked = math.inf
    width = 2 * (upper_quartile - lower_quartile) / n ** (1 / 3)
    if width > 0:
        asked = max(1, math.ceil((highest - lowest) / width))
    edges = np.linspace(lowest, highest, min(asked, MOST_BINS) + 1)
    counts = np.zeros(len(edges) - 1, dtype=np.int64)
    for start in range(0, len(values), SLICE_ROWS):
        part = np.asarray(values[start:start + SLICE_ROWS])
        counts += np.histogram(part[~np.isnan(part)], bins=edges)[0]
    rule = f"Freedman–Diaconis, {len(counts)} bins"
    if asked > MOST_BINS:
        rule = f"Freedman–Diaconis, capped at {MOST_BINS} bins"
    return Histogram(edges=edges, counts=counts, n=n, rule=rule)


def stated_sample(population: int, size: int, seed: int) -> Sample:
    """A seeded sample of `size` row numbers out of `population` rows, with how it was
    drawn, for work that can't read every row; the Report states N, n, the method and the
    seed. The rows are drawn without replacement, each as likely as any other, and come in
    the order they are stored. Asked for as many rows as there are, or more, it is every
    row. The one function that draws a sample; its caller sizes it to the memory it has."""
    if size >= population:
        return Sample(rows=np.arange(population), population=population, size=population,
                      method="every row", seed=seed)
    generator = np.random.default_rng(seed)
    rows = np.sort(generator.choice(population, size=size, replace=False))
    return Sample(rows=rows, population=population, size=size,
                  method="simple random sample of rows, without replacement", seed=seed)


def nested_sample_positions(population: int, largest: int, seed: int,
                            rng: np.random.Generator) -> np.ndarray:
    """Shuffle a stated sample so its prefixes give smaller nested samples."""
    return rng.permutation(stated_sample(population, largest, seed).rows)


def read_levels(folder: Path, column: str) -> list[str]:
    """The levels of a column stored as codes in the column folder `folder`, in code order:
    code 0 is the first level."""
    entry = read_column_entry(folder, column)
    path = folder / f"{entry['file']}.levels.json"
    return json.loads(path.read_text(encoding="utf-8"))


def count_levels(folder: Path, column: str, rows: np.ndarray) -> int:
    """How many of the coded `column`'s levels in the column folder `folder` occur on the rows
    at positions `rows`, read `SLICE_ROWS` codes at a time, so never the column whole. A
    missing code (below 0) is no level. It reads codes at chosen positions, where
    `rows_per_level` tallies a run of codes already in hand."""
    codes = cached_column(folder, column)
    level_count = len(read_levels(folder, column))
    rows_at = np.zeros(level_count + 1, dtype=np.int64)
    for start in range(0, len(rows), SLICE_ROWS):
        part = np.asarray(codes[rows[start:start + SLICE_ROWS]]).astype(np.int64) + 1
        rows_at += np.bincount(part, minlength=level_count + 1)
    return int((rows_at[1:] > 0).sum())


def rows_per_level(codes: np.ndarray, level_count: int, values: np.ndarray | None
                   ) -> np.ndarray:
    """The rows at each level of a category, counted a slice of rows at a time: at [0] the
    rows left out (a missing code, or a missing value of `values` where it is given), at
    [code + 1] the rows of each level."""
    counts = np.zeros(level_count + 1, dtype=np.int64)
    for start in range(0, len(codes), SLICE_ROWS):
        part = np.asarray(codes[start:start + SLICE_ROWS]).astype(np.int64) + 1
        if values is not None:
            part[np.isnan(np.asarray(values[start:start + SLICE_ROWS]))] = 0
        counts += np.bincount(part, minlength=level_count + 1)
    return counts


@dataclass(frozen=True, kw_only=True)
class RowsByLevel:
    """A column's row positions sorted by level (one distinct value of the column, such as one
    category) once, so a level's rows are a slice. `order` is
    every row's position, level after level and in row order within one; level `i` has those
    from `starts[i]` to `starts[i + 1]`; and `codes` is each row's level. `labels` are the
    levels as text, or None for a column of numbers, whose levels are its `numbers`, NaN for
    a missing value."""

    order: np.ndarray
    starts: np.ndarray
    codes: np.ndarray
    labels: list[str] | None = None
    numbers: np.ndarray | None = None

    @cached_property
    def label_index(self) -> pd.Index:
        """The labels as an index that finds each one's levels: more than one where a value
        reads as a missing one."""
        return pd.Index(self.labels, dtype=object)

    def row_count_of(self, chosen: np.ndarray) -> int:
        """How many rows have one of the levels `chosen` marks."""
        return int(np.diff(self.starts)[chosen].sum())

    def positions_of(self, chosen: np.ndarray) -> np.ndarray:
        """The positions of the rows at the levels `chosen` marks, in row order."""
        counts = np.diff(self.starts)[chosen]
        # Where each chosen level's slice of `order` starts, less the rows taken before it.
        shifts = self.starts[:-1][chosen] - (np.cumsum(counts) - counts)
        rows = self.order[np.repeat(shifts, counts) + np.arange(counts.sum())].astype(np.intp)
        if len(counts) > 1:
            rows.sort()
        return rows


def code_slices_of(codes: np.ndarray, levels: int) -> tuple[np.ndarray, np.ndarray]:
    """Each level's row count and where its slice of the rows sorted by code starts."""
    counts = np.bincount(codes, minlength=levels)
    return counts, np.cumsum(counts) - counts


def rows_by_level_of(codes: np.ndarray, *, labels: list[str] | None = None,
                     numbers: np.ndarray | None = None) -> RowsByLevel:
    """Sort the rows of a column by level, each row's in `codes`, none below 0."""
    level_count = len(numbers) if labels is None else len(labels)
    codes = codes.astype(code_dtype_of(level_count))
    position = np.int32 if len(codes) <= np.iinfo(np.int32).max else np.int64
    _, starts = code_slices_of(codes, level_count)
    return RowsByLevel(order=np.argsort(codes, kind="stable").astype(position),
                       starts=np.append(starts, len(codes)), codes=codes,
                       labels=labels, numbers=numbers)


def write_rows_by_level(folder: Path, file: str, rows: RowsByLevel) -> None:
    """Keep `rows` in `folder` under a column's `file` name, for `read_rows_by_level`."""
    folder.mkdir(parents=True, exist_ok=True)
    np.save(folder / f"{file}.order.npy", rows.order)
    np.save(folder / f"{file}.starts.npy", rows.starts)
    np.save(folder / f"{file}.codes.npy", rows.codes)
    if rows.labels is None:
        np.save(folder / f"{file}.numbers.npy", rows.numbers)
    # Last, so a column whose writing was stopped has no labels, or cut ones. A column of
    # numbers has null.
    (folder / f"{file}.labels.json").write_text(json.dumps(rows.labels, ensure_ascii=False),
                                                encoding="utf-8", newline="\n")


def read_rows_by_level(folder: Path, file: str) -> RowsByLevel | None:
    """What `write_rows_by_level` kept in `folder` under `file`, mapped from its files; None
    where it isn't there, or a stop cut it short."""
    try:
        labels = json.loads((folder / f"{file}.labels.json").read_text(encoding="utf-8"))
        names = ["order", "starts", "codes", *(["numbers"] if labels is None else [])]
        arrays = {name: np.asarray(np.load(folder / f"{file}.{name}.npy", mmap_mode="r"))
                  for name in names}
    except (OSError, ValueError, EOFError):
        return None
    return RowsByLevel(labels=labels, **arrays)


def is_column_folder(folder: Path) -> bool:
    """Whether `folder` is a written column folder: the column cache, a Clean dataset or a
    Derived set, holding its `columns.json`. The one check of whether one is there."""
    return (folder / COLUMN_INDEX_FILE).is_file()


def read_column_index(folder: Path) -> dict[str, object]:
    """The `columns.json` of the column folder `folder`: what kind of folder it is, its row
    count, and its columns in order, each with its name, file and type."""
    path = folder / COLUMN_INDEX_FILE
    if not is_column_folder(folder):
        refuse(f"{folder.name} isn't a Clean dataset's folder: it has no columns.json, the "
               "list of a Clean dataset's columns. Give a folder such as "
               "my-study/clean-orders-3.")
    return json.loads(path.read_text(encoding="utf-8"))


def read_column_entry(folder: Path, column: str) -> dict[str, str]:
    """`column`'s entry in the `columns.json` of the column folder `folder`: its name, file
    and type. Refused if the folder has no such column."""
    index = read_column_index(folder)
    for entry in index["columns"]:
        if entry["name"] == column:
            return entry
    refuse(f"{folder.name} has no column named {column!r}. Its columns are "
           f"{', '.join(entry['name'] for entry in index['columns'])}.")


def write_column_index(folder: Path, index: dict[str, object]) -> None:
    """Write `index` as the `columns.json` of the column folder `folder`."""
    text = json.dumps(index, ensure_ascii=False, indent=1)
    (folder / COLUMN_INDEX_FILE).write_text(text, encoding="utf-8", newline="\n")


def write_levels(folder: Path, file: str, levels: list[str]) -> None:
    """Write a coded column's `levels`, in code order, beside its `.npy` file `file`."""
    text = json.dumps(levels, ensure_ascii=False, indent=1)
    (folder / f"{file}.levels.json").write_text(text, encoding="utf-8", newline="\n")


def file_names_of(columns: list[str]) -> dict[str, str]:
    """Each column's file name in a column folder, without its extension: its name with
    anything but letters, digits, `-` and `_` made `_`, and a number added where two would
    be the same on a disk that ignores case."""
    names = {}
    taken = set()
    for column in columns:
        base = re.sub(r"[^A-Za-z0-9_-]+", "_", column).strip("_")
        if base == "":
            base = "column"
        name = base
        number = 2
        while name.lower() in taken:
            name = f"{base}-{number}"
            number += 1
        taken.add(name.lower())
        names[column] = name
    return names


def holds_only_dates(times: np.ndarray) -> bool:
    """Whether every time there is in `times` falls at midnight, as a date is read."""
    timed = times[~np.isnat(times)]
    return bool((timed == timed.astype("datetime64[D]")).all())


def code_dtype_of(level_count: int) -> np.dtype:
    """The smallest integer type that holds codes for `level_count` levels and -1 for a
    missing value, the type pandas gives a Categorical's codes, so a column opens as one
    without a copy."""
    if level_count < np.iinfo(np.int8).max:
        return np.dtype(np.int8)
    if level_count < np.iinfo(np.int16).max:
        return np.dtype(np.int16)
    return np.dtype(np.int32)


@dataclass(frozen=True, kw_only=True)
class _Tally:
    """What the pass over the chunks has counted so far. `shift` is a value near each
    measure's mean, taken from the first chunk that holds it; `means` are kept less it, so
    sums stay small and nothing cancels."""

    rows: int
    level_codes: dict[str, dict[str, int]]
    shift: np.ndarray
    has_shift: np.ndarray
    counts: np.ndarray
    means: np.ndarray
    comoments: np.ndarray
    missing: dict[str, int]
    failed: dict[str, int]
    level_counts: dict[str, np.ndarray]


def _pass_over(chunks: Iterable[pd.DataFrame], column_types: dict[str, dict[str, object]],
               folder: Path, files: dict[str, str]) -> _Tally:
    """Convert every chunk, append each column's values to its file, and tally the one-pass
    statistics, one chunk at a time."""
    measures = _measures_of(column_types)
    tally = _empty_tally(column_types, len(measures))
    handles = {column: (folder / f"{files[column]}.part").open("wb") for column in column_types}
    source_rows = (folder / SOURCE_ROWS_FILE).with_suffix(".part").open("wb")
    try:
        for chunk in chunks:
            _check_chunk(chunk, column_types)
            np.asarray(chunk.index, dtype=np.int64).tofile(source_rows)
            typed = {}
            failed = {}
            for column, column_type in column_types.items():
                # A coded column's levels grow here as new values are seen, in the order
                # they first appear: the one part of the tally the pass writes into.
                typed[column], failed[column] = _typed_values(chunk[column], column_type,
                                                              tally.level_codes.get(column))
                typed[column].tofile(handles[column])
            tally = _tally_with_chunk(tally, typed, failed, measures)
    finally:
        for handle in (*handles.values(), source_rows):
            handle.close()
    return tally


def _finish_cache(folder: Path, tally: _Tally, column_types: dict[str, dict[str, object]],
                  files: dict[str, str]) -> CacheStatistics:
    """Turn each column's appended values into its `.npy` file, write its levels, the
    folder's `columns.json` and `statistics.json`, and return the statistics."""
    entries = []
    for column, column_type in column_types.items():
        stored = _stored_dtype(column_type, tally.level_codes.get(column))
        _write_npy(folder / files[column], stored, tally.rows)
        entries.append({"name": column, "file": files[column], "type": column_type["type"]})
        if column in tally.level_codes:
            write_levels(folder, files[column], list(tally.level_codes[column]))
    _write_npy((folder / SOURCE_ROWS_FILE).with_suffix(""), np.dtype(np.int64), tally.rows)
    write_column_index(folder, {"kind": CACHE_KIND, "rows": tally.rows, "columns": entries})
    statistics = _statistics_of(tally, column_types)
    _write_statistics(folder, statistics)
    return statistics


def _tally_with_chunk(tally: _Tally, typed: dict[str, np.ndarray], failed: dict[str, int],
                      measures: list[str]) -> _Tally:
    """`tally` with one chunk merged in: its rows, each column's missing and `failed` values,
    the measures' moments and the level counts. `typed` holds each column's values."""
    rows = len(next(iter(typed.values())))
    block = np.empty((rows, len(measures)), dtype=np.float64)
    for position, column in enumerate(measures):
        block[:, position] = typed[column]
    shift, has_shift = _shift_with(tally, block)
    counts, means, comoments = _moments_of_chunk(block, shift)
    total = tally.counts + counts
    delta = means - tally.means
    share = np.divide(counts, total, out=np.zeros_like(total), where=total > 0)
    level_counts = {}
    for column, counted in tally.level_counts.items():
        codes = typed[column]
        found = np.bincount(codes[codes >= 0], minlength=len(tally.level_codes[column]))
        grown = np.zeros(len(found), dtype=np.int64)
        grown[:len(counted)] = counted
        level_counts[column] = grown + found
    missing = {column: count + int(np.sum(_is_missing(typed[column])))
               for column, count in tally.missing.items()}
    failed_so_far = {column: count + failed[column] for column, count in tally.failed.items()}
    merged_comoments = tally.comoments + comoments + delta * delta.T * tally.counts * share
    return _Tally(rows=tally.rows + rows, level_codes=tally.level_codes, shift=shift,
                  has_shift=has_shift, counts=total, means=tally.means + delta * share,
                  comoments=merged_comoments, missing=missing, failed=failed_so_far,
                  level_counts=level_counts)


def _shift_with(tally: _Tally, block: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each measure's shift, and whether it has one, once `block` is seen: a measure seen for
    the first time in `block` takes its mean in `block`. Every pair it is in has counted no
    rows before, so nothing counted moves."""
    present = ~np.isnan(block)
    found = present.sum(axis=0)
    new = ~tally.has_shift & (found > 0)
    sums = np.where(present, block, 0.0).sum(axis=0)
    shift = tally.shift.copy()
    shift[new] = sums[new] / found[new]
    return shift, tally.has_shift | new


def _moments_of_chunk(block: np.ndarray,
                      shift: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """One chunk's pairwise counts, means less `shift`, and centred cross-products, each
    over the rows where both of a pair are present. Each column is centred on its own mean
    in the chunk first, so the products are of small numbers."""
    present = ~np.isnan(block)
    weights = present.astype(np.float64)
    shifted = np.where(present, block - shift, 0.0)
    column_counts = weights.sum(axis=0)
    centre = np.divide(shifted.sum(axis=0), column_counts, out=np.zeros_like(column_counts),
                       where=column_counts > 0)
    centred = np.where(present, shifted - centre, 0.0)
    counts = weights.T @ weights
    sums = centred.T @ weights
    pair_means = np.divide(sums, counts, out=np.zeros_like(counts), where=counts > 0)
    comoments = centred.T @ centred - pair_means * sums.T
    return counts, centre[:, None] + pair_means, comoments


def _statistics_of(tally: _Tally, column_types: dict[str, dict[str, object]]
                   ) -> CacheStatistics:
    """The pass's statistics from its finished tally, means back in the columns' units."""
    measures = _measures_of(column_types)
    means = tally.means + tally.shift[:, None]
    column_means = {}
    column_variances = {}
    for position, column in enumerate(measures):
        count = tally.counts[position, position]
        column_means[column] = float(means[position, position]) if count > 0 else math.nan
        if count > 1:
            column_variances[column] = float(tally.comoments[position, position] / (count - 1))
        else:
            column_variances[column] = math.nan
    level_counts = {}
    for column, counted in tally.level_counts.items():
        level_counts[column] = counted.tolist()
    return CacheStatistics(
        rows=tally.rows, measures=measures, counts=tally.counts, means=means,
        comoments=tally.comoments, column_means=column_means,
        column_variances=column_variances, missing=tally.missing, failed=tally.failed,
        level_counts=level_counts)


def _write_statistics(folder: Path, statistics: CacheStatistics) -> None:
    """Write `statistics` as the folder's `statistics.json`, kept with the cache."""
    saved = dict(vars(statistics))
    for name in ("counts", "means", "comoments"):
        saved[name] = saved[name].tolist()
    text = json.dumps(saved, ensure_ascii=False, indent=1)
    (folder / "statistics.json").write_text(text, encoding="utf-8", newline="\n")


def _empty_tally(column_types: dict[str, dict[str, object]], measure_count: int) -> _Tally:
    """A tally before any chunk: an ordinal's levels already in its order."""
    level_codes = {}
    level_counts = {}
    for column, column_type in column_types.items():
        if column_type["type"] in CODED_TYPES:
            level_codes[column] = _starting_level_codes(column_type)
        if column_type["type"] in COUNTED_TYPES:
            level_counts[column] = np.zeros(len(level_codes[column]), dtype=np.int64)
    square = np.zeros((measure_count, measure_count), dtype=np.float64)
    return _Tally(rows=0, level_codes=level_codes, shift=np.zeros(measure_count),
                  has_shift=np.zeros(measure_count, dtype=bool), counts=square.copy(),
                  means=square.copy(), comoments=square.copy(),
                  missing=dict.fromkeys(column_types, 0), failed=dict.fromkeys(column_types, 0),
                  level_counts=level_counts)


def _starting_level_codes(column_type: dict[str, object]) -> dict[str, int]:
    """The levels a coded column starts with, each with its code: a boolean's two, an
    ordinal's in its order, none for any other."""
    if column_type["type"] == "boolean":
        return {level: code for code, level in enumerate(BOOLEAN_LEVELS)}
    if column_type["type"] == "ordinal":
        return {level: code for code, level in enumerate(column_type["order"])}
    return {}


def _typed_values(strings: pd.Series, column_type: dict[str, object],
                  level_codes: dict[str, int] | None) -> tuple[np.ndarray, int]:
    """One chunk of one column's strings as its decided type, and how many present values
    couldn't be read as it (each now missing)."""
    text = strings.astype(object)
    text = text.mask(text.isin(column_type.get("missing", [])))
    if column_type["type"] in NUMBER_TYPES:
        values = measure_values(text, column_type)
    elif column_type["type"] in DATE_TYPES:
        values = _date_values(text, column_type)
    else:
        values = _codes(text, column_type, level_codes)
    failed = int(np.sum(text.notna().to_numpy() & _is_missing(values)))
    return values, failed


def typed_column(strings: pd.Series, column_type: dict[str, object]) -> pd.Series:
    """Read one chunk as a saved column type, with its categorical labels intact.

    The column cache extends the codes across chunks. A consumer of this one chunk instead
    reads its values as labels, using the same cast and missing rules without fixed codes.
    """
    levels = _starting_level_codes(column_type)
    values, _ = _typed_values(strings, column_type, levels)
    kind = column_type["type"]
    if kind in CODED_TYPES:
        labels = list(levels)
        if kind == "boolean":
            labels = [False, True]
        values = pd.Categorical.from_codes(values, labels, ordered=kind == "ordinal")
    return pd.Series(values, name=str(strings.name))


def measure_values(text: pd.Series, column_type: dict[str, object]) -> np.ndarray:
    """A numeric, integer, latitude or longitude column's strings as float64, with each of its
    `strip` strings removed first; anything not a finite number, for an integer not a whole
    one that float64 holds exactly, and for a coordinate 0 or past its limit, is missing. The
    one function that reads a value as a number the way the column cache does, so a number
    made from text elsewhere never parts from it."""
    stripped = column_type.get("strip", [])
    if len(stripped) > 0:
        pattern = "|".join(re.escape(string) for string in stripped)
        text = text.replace(pattern, "", regex=True)
    # pd.to_numeric finds which values are numbers, but at pandas 2.2 it can read a long one
    # a last digit off, so each number is read again by Python's own float, which is exact.
    is_number = pd.to_numeric(text, errors="coerce").notna().to_numpy()
    values = np.full(len(text), np.nan)
    values[is_number] = text[is_number].astype(np.float64).to_numpy()
    values[~np.isfinite(values)] = np.nan
    if column_type["type"] == "integer":
        values[values != np.floor(values)] = np.nan
        values[np.abs(values) > LARGEST_EXACT_WHOLE_NUMBER] = np.nan
    if column_type["type"] in COORDINATE_LIMITS:
        limit = COORDINATE_LIMITS[column_type["type"]]
        values[(values == 0) | (np.abs(values) > limit)] = np.nan
    return values


def _date_values(text: pd.Series, column_type: dict[str, object]) -> np.ndarray:
    """A date or timestamp column's strings, read by its `format`, at one-second resolution.
    One written with a time zone is kept in UTC."""
    date_format = column_type.get("format", DEFAULT_DATE_FORMAT)
    stamps = pd.to_datetime(text.to_numpy(), format=date_format, errors="coerce", utc=True)
    return stamps.tz_convert(None).to_numpy(dtype="datetime64[s]")


def _codes(text: pd.Series, column_type: dict[str, object],
           level_codes: dict[str, int]) -> np.ndarray:
    """A coded column's strings as codes, by `level_codes` (each level's code), -1 for
    missing. Each distinct
    value in the chunk is looked up once."""
    chunk_codes, values = pd.factorize(text)
    lookup = np.full(len(values) + 1, -1, dtype=np.int32)
    for position, value in enumerate(values):
        lookup[position] = _code_of(value, column_type, level_codes)
    # A missing value's chunk code is -1, which reads the -1 at the lookup's end.
    return lookup[chunk_codes]


def _code_of(value: str, column_type: dict[str, object],
             level_codes: dict[str, int]) -> int:
    """One value's code. A boolean reads its words without regard to case, and an ordinal
    its order; either's value outside them is -1, missing. Any other column's new value
    becomes its next level."""
    if column_type["type"] == "boolean":
        return BOOLEAN_CODES.get(value.strip().lower(), -1)
    if column_type["type"] == "ordinal":
        return level_codes.get(value, -1)
    if value not in level_codes:
        level_codes[value] = len(level_codes)
    return level_codes[value]


def _is_missing(values: np.ndarray) -> np.ndarray:
    """Which of a typed column's values are missing, whatever its type."""
    if values.dtype.kind == "f":
        return np.isnan(values)
    if values.dtype.kind == "M":
        return np.isnat(values)
    return values < 0


def _stored_dtype(column_type: dict[str, object],
                  level_codes: dict[str, int] | None) -> np.dtype:
    """The type a column's `.npy` file holds."""
    if column_type["type"] in NUMBER_TYPES:
        return np.dtype(np.float64)
    if column_type["type"] in DATE_TYPES:
        return np.dtype("datetime64[s]")
    return code_dtype_of(len(level_codes))


def _write_npy(stem: Path, stored: np.dtype, rows: int) -> None:
    """Turn the values appended to `<stem>.part` into `<stem>.npy`, of type `stored`, a
    slice at a time, and remove the part file. Codes, stored in at most 4 bytes, were appended
    as int32."""
    part = stem.with_suffix(".part")
    appended = np.dtype(np.int32) if stored.kind == "i" and stored.itemsize < 8 else stored
    header = {"descr": np.lib.format.dtype_to_descr(stored), "fortran_order": False,
              "shape": (rows,)}
    with stem.with_suffix(".npy").open("wb") as npy:
        np.lib.format.write_array_header_1_0(npy, header)
        for start in range(0, rows, SLICE_ROWS):
            count = min(SLICE_ROWS, rows - start)
            values = np.fromfile(part, dtype=appended, count=count,
                                 offset=start * appended.itemsize)
            values.astype(stored, copy=False).tofile(npy)
    part.unlink()


def _measures_of(column_types: dict[str, dict[str, object]]) -> list[str]:
    """The numeric and integer columns, in order."""
    return [column for column, column_type in column_types.items()
            if column_type["type"] in MEASURE_TYPES]


def _check_column_types(column_types: dict[str, dict[str, object]]) -> None:
    """Refuse a decided type the cache can't store: an unknown type, a date that reads day
    first and month first with no format chosen, or an ordinal with no order."""
    known = NUMBER_TYPES + DATE_TYPES + CODED_TYPES
    for column, column_type in column_types.items():
        if column_type.get("type") not in known:
            refuse(f"{column!r} has the type {column_type.get('type')!r}, which isn't one of "
                   f"{', '.join(map(repr, known))}. Change its type Decision, in the Run "
                   "file, to one of these.")
        # A date that reads both ways is proposed with its two formats to choose from.
        is_format_unchosen = "format_choices" in column_type and "format" not in column_type
        if column_type["type"] in DATE_TYPES and is_format_unchosen:
            day_first, month_first = column_type["format_choices"]
            kind = column_type["type"]
            refuse(f"{column!r} reads both day first and month first, and its type Decision "
                   "doesn't say which, so its dates can't be read. Decide it again with the "
                   f'format to use: run.decide("type:{column}", {{"type": "{kind}", "format": '
                   f'"{day_first}"}}, reason="...") for day first, or "{month_first}" in its '
                   "place for month first. Then call run.go() again.")
        if column_type["type"] == "ordinal" and len(column_type.get("order", [])) == 0:
            refuse(f"{column!r} is ordinal but its type Decision gives no order. In the Run "
                   "file, write its levels in order, lowest first, as the Decision's "
                   "\"order\", such as \"order\": [\"low\", \"mid\", \"high\"].")


def _check_cache_folder(cache_folder: Path) -> None:
    """Refuse to replace a folder that isn't a column cache."""
    if not cache_folder.exists():
        return
    is_cache = (is_column_folder(cache_folder)
                and read_column_index(cache_folder).get("kind") == CACHE_KIND)
    if is_cache:
        return
    refuse(f"{cache_folder.name} already exists and isn't a folder of typed columns the "
           "Toolbox wrote, so the Toolbox won't replace it. Choose another folder.")


def _check_chunk(chunk: pd.DataFrame, column_types: dict[str, dict[str, object]]) -> None:
    """Refuse a chunk that lacks a column whose type was decided."""
    absent = [column for column in column_types if column not in chunk.columns]
    if absent:
        refuse(f"The Raw data has no column {', '.join(map(repr, absent))}, though a type "
               "was decided for each column named. Check the type Decisions, in the Run "
               "file, against the Raw data's columns.")
