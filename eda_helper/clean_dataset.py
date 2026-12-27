"""The folder a Clean dataset or a Derived set is kept in, never changed once written, and
`to_csv`, which writes a Clean dataset out for use elsewhere.

A Clean dataset's folder, `clean-<dataset>-<n>`, holds what prepare exported: one `.npy`
file per column, the cast columns and the transformed ones alike, with `<file>.levels.json`
beside each column stored as codes; `part`, the Split's column, saying which part each row is
in; `columns.json`, which lists the columns in order; `lineage.json`, `profile.json`, and
`run.json`, a copy of the Run file that made it. A Derived set's folder, `<kind>-<name>-<n>`
such as `periods-weekly-2`, sits beside its Clean dataset and holds columns a run made from
it, row for row. `cache.py` says how each type of column is stored. Neither is ever written
again under the same name: a change writes the next version. No Parquet.
"""

from __future__ import annotations

import json
import re
import shutil
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .cache import (BOOLEAN_LEVELS, CACHE_KIND, CODED_TYPES, NUMBER_TYPES, SLICE_ROWS,
                    cached_column, code_dtype_of, file_names_of, holds_only_dates,
                    is_column_folder, read_column_entry, read_column_index, read_levels,
                    write_column_index, write_levels)
from .run_log.lineage import read_lineage
from .paths import CLEANING_FOLDER, LINEAGE_FILE, PROFILE_FILE, RUN_FILE, SPLIT_UNITS_FILE
from .read import SOURCE_ROWS_FILE, raw_file_hashes
from .records import CleaningScriptRecord, LineageEntry
from .refusals import refuse
from .wording import joined_as_list

CLEAN_KIND = "Clean dataset"
DERIVED_KIND = "Derived set"
# The Split's column, and its parts in code order.
PART_COLUMN = "part"
# The parts of the Split, as the `part` column names them.
TRAINING, VALIDATION, CONFIRMATION = "training", "validation", "confirmation"
PARTS = [TRAINING, VALIDATION, CONFIRMATION]
LEFT_OUT_COLUMN = "split_left_out"
WEIGHT_COLUMN = "split_stratum_weight"
# Every column that says how prepare divided the rows, and nothing of the data.
SPLIT_COLUMNS = (PART_COLUMN, LEFT_OUT_COLUMN, WEIGHT_COLUMN)
# What each kind of folder is named: its version is the number at the end.
CLEAN_NAME = re.compile(r"clean-.+-\d+")
DERIVED_NAME = re.compile(r"(?!clean-).+-.+-\d+")
# How to_csv writes a date and a timestamp: to the day, and to the second.
CSV_DATE_FORMATS = {"date": "%Y-%m-%d", "timestamp": "%Y-%m-%d %H:%M:%S"}


def data_columns_of(names: Iterable[str]) -> list[str]:
    """Those of a Clean dataset's columns `names` that hold the data: all but the Split's
    (`SPLIT_COLUMNS`), which no measure, graph or count of the data's columns reads."""
    return [name for name in names if name not in SPLIT_COLUMNS]


def eligible_part_rows(columns: dict[str, pd.Series], part: str) -> np.ndarray:
    """Mark rows of this Split part eligible for fitting or scoring."""
    eligible = (columns[PART_COLUMN] == part).to_numpy()
    if LEFT_OUT_COLUMN in columns:
        return eligible & ~columns[LEFT_OUT_COLUMN].isin([True]).to_numpy()
    return eligible


def rows_in_parts(columns: dict[str, pd.Series], parts: list[str]) -> np.ndarray:
    """Mark rows eligible for fitting or scoring in any of these Split parts."""
    return np.logical_or.reduce([eligible_part_rows(columns, part) for part in parts])


def population_parts(whole_population: bool) -> list[str]:
    """The Split's parts a run reads: every part for the whole eligible population, else
    Training."""
    return PARTS if whole_population else [TRAINING]


def read_profile(folder: Path) -> dict[str, object]:
    """Read the profile saved with the Clean dataset in this folder."""
    return json.loads((folder / PROFILE_FILE).read_text(encoding="utf-8"))


def to_csv(clean_folder: str | Path, csv_path: str | Path) -> None:
    """Write a Clean dataset out as one CSV file, to use outside the Toolbox.

    `clean_folder` is the Clean dataset's folder in the Study, such as
    `my-study/clean-orders-3`; `csv_path` is the CSV file to write, which must not exist
    yet. The file has a column for each of the Clean dataset's columns, in order, and its
    `part` column last, saying which part of the Split each row is in (training, validation
    or confirmation). Numbers are written at full precision, dates as 2024-03-01, times as
    2024-03-01 08:15:42, yes/no columns as true and false, and a missing value as nothing.
    The Clean dataset itself is left as it was.

    >>> eh.to_csv("my-study/clean-orders-3", "orders.csv")
    """
    clean_folder = Path(clean_folder)
    csv_path = Path(csv_path)
    index = read_column_index(clean_folder)
    if index["kind"] != CLEAN_KIND:
        refuse(f"{clean_folder.name} isn't a Clean dataset. Give to_csv the folder of a "
               "Clean dataset, such as my-study/clean-orders-3.")
    if csv_path.exists():
        refuse(f"{csv_path.name} already exists, and to_csv doesn't write over a file. Give "
               "it a new file name, or move the old file first.")
    if clean_folder.resolve() in csv_path.resolve().parents:
        refuse(f"{csv_path.name} would be written inside the Clean dataset "
               f"{clean_folder.name}, which is never changed. Write it somewhere else.")
    columns = [_column_to_write(clean_folder, entry) for entry in index["columns"]]
    partial = csv_path.with_name(f"{csv_path.name}.partial")
    for start in range(0, index["rows"], SLICE_ROWS):
        frame = pd.DataFrame({name: _csv_values(values[start:start + SLICE_ROWS], kind, text)
                              for name, values, kind, text in columns})
        if start == 0:
            frame.to_csv(partial, mode="w", header=True, index=False, lineterminator="\n")
        else:
            frame.to_csv(partial, mode="a", header=False, index=False, lineterminator="\n")
    partial.replace(csv_path)


def open_clean_dataset(folder: Path, columns: list[str] | None = None
                       ) -> dict[str, pd.Series]:
    """Each column of the Clean dataset or Derived set in `folder`, by name, or only the
    `columns` named, mapped from its file without being read into memory, and read-only. A
    measure opens as float64, a date as datetime64, and any other column as a pandas
    Categorical: an ordinal's ordered, a yes/no column's levels False and True. A Derived set
    opens only while its Clean dataset beside it has as many rows. prepare opens its column
    cache this way too, before any Clean dataset is written. The one function that opens
    one."""
    index = read_column_index(folder)
    if index["kind"] == DERIVED_KIND:
        _check_beside_its_clean_dataset(folder, index)
    elif index["kind"] not in (CLEAN_KIND, CACHE_KIND):
        refuse(f"{folder.name} isn't a Clean dataset or a Derived set: it is a "
               f"{index['kind']}.")
    opened = {}
    for entry in index["columns"]:
        if columns is None or entry["name"] in columns:
            opened[entry["name"]] = _series_of(folder, entry)
    return opened


@dataclass(frozen=True, kw_only=True)
class UnitKey:
    """A coded Unit key read as numbers, never as its text: `codes`, each row's code as
    stored, mapped read-only from its file, -1 where the key is missing; and `text_ranks`,
    each level's rank in the sorted order of its text, so `text_ranks[codes]` numbers the
    Units as their text does. Read-only, so a pandas Series that carries it
    (`unit_key_codes_column_of`) shares it rather than copying it with each operation."""

    codes: np.ndarray
    text_ranks: np.ndarray

    def __deepcopy__(self, memo: dict[int, object]) -> UnitKey:
        return self

    def numbers_in_text_order(self, codes: np.ndarray) -> np.ndarray:
        """Each of `codes`' Unit as a number that sorts as its text does, NaN where the
        code is -1, the key missing."""
        present = codes >= 0
        numbers = np.full(len(codes), np.nan)
        numbers[present] = self.text_ranks[codes[present]]
        return numbers


# The name of the attribute (`pd.Series.attrs`) a Unit key's column carries its UnitKey in.
UNIT_KEY_ATTRS_ENTRY = "unit_key"


def read_unit_key_levels(folder: Path, column: str) -> tuple[np.ndarray, np.ndarray]:
    """Return each row's Unit key code (-1 for missing) and each code's value.

    Each dataset has its own codes. Match Unit keys across datasets by their values.
    A coded key opens as stored. A measure key gets codes in the order its values first occur.
    """
    entry = read_column_entry(folder, column)
    values = cached_column(folder, column)
    if entry["type"] not in CODED_TYPES:
        return pd.factorize(values)
    return values, np.array(_levels_of(folder, entry), dtype=object)


def read_unit_key(folder: Path, column: str) -> UnitKey:
    """The coded Unit key `column` of the column folder `folder` as numbers (`UnitKey`): its
    levels' text is read once, for their ranks, and let go. The one reader of a Unit key that
    keeps none of its text, a few bytes a Unit where its levels as text keep tens."""
    codes, levels = read_unit_key_levels(folder, column)
    ranks = np.empty(len(levels), dtype=np.int64)
    ranks[np.argsort(levels, kind="stable")] = np.arange(len(levels))
    del levels
    ranks.flags.writeable = False
    return UnitKey(codes=codes, text_ranks=ranks)


def unit_key_codes_column_of(folder: Path, column: str) -> pd.Series:
    """The Unit key `column` of the column folder `folder` as a column of numbers: a coded
    key's codes as float64, NaN where it is missing, carrying its `UnitKey` in its attrs
    (`UNIT_KEY_ATTRS_ENTRY`) for `unit_numbers_in_text_order_of`; a measure key as
    `open_clean_dataset` opens it. The attrs are for explore's model columns alone, which
    travel by name through the model rows and the interaction tests; any other caller
    reads the key with `read_unit_key` or `unit_key_text_ranks_of` instead."""
    if read_column_entry(folder, column)["type"] not in CODED_TYPES:
        return open_clean_dataset(folder, [column])[column]
    key = read_unit_key(folder, column)
    series = pd.Series(_codes_as_numbers(key.codes), name=column, copy=False)
    series.attrs[UNIT_KEY_ATTRS_ENTRY] = key
    return series


def unit_numbers_in_code_order_of(key: pd.Series) -> np.ndarray:
    """Each row's Unit as a number that sorts as the Unit key's codes do, taken as pandas holds
    it, so no copy of the key's text is made: a category key's codes and a column from
    `unit_key_codes_column_of`'s codes, each -1 where the key is missing, or any other
    key's values as they are."""
    if isinstance(key.dtype, pd.CategoricalDtype):
        return key.array.codes
    if UNIT_KEY_ATTRS_ENTRY in key.attrs:
        return _numbers_as_codes(key.to_numpy())
    return key.to_numpy()


def unit_numbers_in_text_order_of(key: pd.Series) -> np.ndarray:
    """Each row's Unit as a number that sorts as the Unit key's text does, NaN where the key
    is missing (a missing text's row is left for the caller to drop): a column from
    `unit_key_codes_column_of` numbered by its levels' text ranks, and any other key's values as
    they are."""
    unit_key = key.attrs.get(UNIT_KEY_ATTRS_ENTRY)
    if unit_key is None:
        return key.to_numpy()
    return unit_key.numbers_in_text_order(_numbers_as_codes(key.to_numpy()))


def _codes_as_numbers(codes: np.ndarray) -> np.ndarray:
    """A Unit key's codes as float64, NaN where a code is -1, the key missing: how a column
    from `unit_key_codes_column_of` holds them. `_numbers_as_codes` reads them back."""
    numbers = codes.astype(np.float64)
    numbers[codes < 0] = np.nan
    return numbers


def _numbers_as_codes(numbers: np.ndarray) -> np.ndarray:
    """A Unit key's codes held as `_codes_as_numbers` holds them, back as codes, -1 where
    the key is missing."""
    return np.where(np.isnan(numbers), -1, numbers).astype(np.intp)


def unit_key_text_ranks_of(folder: Path, column: str, positions: np.ndarray) -> pd.Series:
    """The Unit key `column` of the column folder `folder` on the rows at `positions`,
    numbered from 0, as numbers that sort as its text does, NaN where it is missing, read
    straight from its `UnitKey` with none of its text kept; a measure key as
    `open_clean_dataset` opens it."""
    if read_column_entry(folder, column)["type"] not in CODED_TYPES:
        opened = open_clean_dataset(folder, [column])[column]
        return opened.iloc[positions].reset_index(drop=True)
    key = read_unit_key(folder, column)
    return pd.Series(key.numbers_in_text_order(np.asarray(key.codes[positions])), name=column)


def write_clean_dataset(folder: Path, *, cache_folder: Path, cached_columns: list[str],
                        new_columns: dict[str, pd.Series], part: pd.Series,
                        lineage: dict[str, object], profile: dict[str, object],
                        run_file: Path, split_units: np.ndarray | None = None) -> None:
    """Write the Clean dataset `folder`, named `clean-<dataset>-<n>`, once: the
    `cached_columns` kept from the column cache in `cache_folder`, copied file by file; the
    `new_columns` prepare made, such as a transformed Predictor, each row for row with the
    cache; `part`, each row's part of the Split ("training", "validation" or
    "confirmation"); its `lineage` and `profile` as JSON; and a copy of `run_file`. A new
    column's type comes from its dtype: float is numeric, integer is integer, bool is
    boolean, datetime is a date where every value is a whole day and a timestamp otherwise,
    a Categorical is categorical or, ordered, ordinal, and text is categorical. It is
    written to a folder beside it first and renamed only once whole."""
    _check_new_folder(folder, CLEAN_NAME, CLEAN_KIND, "clean-<dataset>-<n>",
                      "clean-orders-3")
    rows = read_column_index(cache_folder)["rows"]
    names = cached_columns + list(new_columns)
    _check_names(names)
    _check_row_for_row(new_columns | {PART_COLUMN: part}, rows, "the Clean dataset")
    if split_units is not None:
        _check_split_units(split_units, rows)
    part_codes = pd.Index(PARTS).get_indexer(part)
    if np.any(part_codes < 0):
        refuse("The Split's part column holds a value that is missing or isn't one of "
               f"{', '.join(PARTS)}: every row must be in one of those parts.")
    partial = _empty_partial_folder(folder)
    files = file_names_of(names + [PART_COLUMN])
    entries = [_copy_cached_column(cache_folder, column, partial, files[column])
               for column in cached_columns]
    for column, series in new_columns.items():
        entries.append(_write_series(partial, column, files[column], series))
    np.save(partial / f"{files[PART_COLUMN]}.npy", part_codes.astype(code_dtype_of(3)))
    write_levels(partial, files[PART_COLUMN], PARTS)
    if split_units is not None:
        np.save(partial / SPLIT_UNITS_FILE, split_units, allow_pickle=False)
    if (cache_folder / SOURCE_ROWS_FILE).is_file():
        shutil.copyfile(cache_folder / SOURCE_ROWS_FILE, partial / SOURCE_ROWS_FILE)
    entries.append({"name": PART_COLUMN, "file": files[PART_COLUMN], "type": "categorical"})
    write_column_index(partial, {"kind": CLEAN_KIND, "rows": rows, "columns": entries})
    (partial / LINEAGE_FILE).write_text(json.dumps(lineage, ensure_ascii=False, indent=1),
                                        encoding="utf-8", newline="\n")
    (partial / PROFILE_FILE).write_text(json.dumps(profile, ensure_ascii=False, indent=1),
                                       encoding="utf-8", newline="\n")
    shutil.copyfile(run_file, partial / RUN_FILE)
    partial.rename(folder)


def read_preparation_evidence(folder: Path) -> dict[str, object] | None:
    """Read the preparation counts and Training summaries saved with a Clean dataset.

    A folder with no profile, and an older profile, have no such evidence. Never reopen the
    original Raw data.
    """
    if not (folder / PROFILE_FILE).is_file():
        return None
    return read_profile(folder).get("preparation")


@dataclass(frozen=True, kw_only=True)
class CleanOrigin:
    """What prepare saved with the Clean dataset in `folder` of where it came from: each Raw
    data source it read, in order, with its path in the Study, its rows and its files' hashes,
    each column's type as its Decision kept it, each Cleaning script as it ran, and the Lineage.
    One an older version wrote lacks some of these."""

    folder: Path
    sources: list[dict[str, object]]
    scripts: list[CleaningScriptRecord]
    types: dict[str, dict[str, object]] = field(default_factory=dict)
    lineage: list[LineageEntry] = field(default_factory=list)

    def holds_rows(self) -> bool:
        """Whether prepare saved each row's place in the Raw data, and its sources."""
        return bool(self.sources) and (self.folder / SOURCE_ROWS_FILE).is_file()

    def is_replayable(self) -> bool:
        """Whether a Replay script could start from its Raw data: each row's place there and
        each file's hash were saved."""
        return self.holds_rows() and all(source.get("files") for source in self.sources)

    def raw_files(self) -> dict[str, dict[str, object]]:
        """Each Raw data file's size and hash, by its path in the Study."""
        records = {}
        for source in self.sources:
            records.update(raw_file_hashes(str(source["path"]), source.get("files", [])))
        return records

    def made_from(self) -> list[str]:
        """What prepare made it from: each Raw data file, or a source whose files have no saved
        hash, and each Cleaning script."""
        unhashed = [str(source["path"]) for source in self.sources if not source.get("files")]
        return [*self.raw_files(), *unhashed,
                *(f"{CLEANING_FOLDER}/{script.file_name}" for script in self.scripts)]


def read_clean_origin(folder: Path) -> CleanOrigin:
    """What prepare saved with the Clean dataset in `folder` of where it came from."""
    lineage, scripts = [], []
    if (folder / LINEAGE_FILE).is_file():
        lineage, scripts = read_lineage(folder, allow_empty=True)
    evidence = read_preparation_evidence(folder) or {}
    return CleanOrigin(folder=folder, sources=evidence.get("sources", []), scripts=scripts,
                       types=evidence.get("types", {}), lineage=lineage)


def raw_files_changed_text(files: list[str]) -> str:
    """The warning a run prints, and its Report shows, where the Raw data `files` changed
    between two of prepare's reads."""
    return (f"{joined_as_list(files)} changed while this prepare run was under way, so the "
            "Clean dataset, or its comparison with the Raw data, may mix two versions of the "
            "same file. Nothing was repaired. To read one version throughout, start a new "
            "prepare run, leave the Raw data as it is until that run is done, and use the "
            "Clean dataset it exports.")


def read_split_units(folder: Path, rows: int) -> np.ndarray | None:
    """Map the Split's saved Unit codes, where a Clean dataset carries them."""
    path = folder / SPLIT_UNITS_FILE
    if not path.is_file():
        return None
    try:
        codes = np.load(path, mmap_mode="r", allow_pickle=False)
    except (OSError, ValueError):
        refuse("The Clean dataset's saved Split Units could not be read. Export it again "
               "from Prepare to restore them.")
    _check_split_units(codes, rows)
    return codes


def _check_split_units(codes: np.ndarray, rows: int) -> None:
    if codes.shape != (rows,) or codes.dtype.kind not in "iu" or np.any(codes < 0):
        refuse("The Clean dataset's saved Split Units must give one Unit code per row.")


def write_derived_set(folder: Path, clean_folder: Path, columns: dict[str, pd.Series],
                      lineage: dict[str, object]) -> None:
    """Write the Derived set `folder`, named `<kind>-<name>-<n>` such as
    `periods-weekly-2`, once: `columns` a run made from the Clean dataset in
    `clean_folder`, each row for row with it, typed by dtype as `write_clean_dataset`
    types a new column, and their `lineage` as JSON. It records which Clean dataset it
    belongs to, and sits beside it."""
    _check_new_folder(folder, DERIVED_NAME, DERIVED_KIND, "<kind>-<name>-<n>",
                      "periods-weekly-2")
    clean_index = read_column_index(clean_folder)
    if clean_index["kind"] != CLEAN_KIND:
        refuse(f"A Derived set is made from a Clean dataset, and {clean_folder.name} is a "
               f"{clean_index['kind']}.")
    rows = clean_index["rows"]
    _check_names(list(columns))
    _check_row_for_row(columns, rows, f"the Clean dataset {clean_folder.name}")
    partial = _empty_partial_folder(folder)
    files = file_names_of(list(columns))
    entries = [_write_series(partial, column, files[column], series)
               for column, series in columns.items()]
    write_column_index(partial, {"kind": DERIVED_KIND, "rows": rows,
                                 "clean_dataset": clean_folder.name, "columns": entries})
    (partial / LINEAGE_FILE).write_text(json.dumps(lineage, ensure_ascii=False, indent=1),
                                        encoding="utf-8", newline="\n")
    partial.rename(folder)


def _levels_of(folder: Path, entry: dict[str, str]) -> list[str] | list[bool]:
    """The values of a coded column in code order, a yes/no column's as booleans."""
    if entry["type"] == "boolean":
        return [False, True]
    return read_levels(folder, entry["name"])


def _series_of(folder: Path, entry: dict[str, str]) -> pd.Series:
    """One column of a column folder as a pandas Series over its mapped file."""
    values = cached_column(folder, entry["name"])
    if entry["type"] not in CODED_TYPES:
        return pd.Series(values, name=entry["name"], copy=False)
    levels = _levels_of(folder, entry)
    dtype = pd.CategoricalDtype(levels, ordered=entry["type"] == "ordinal")
    categorical = pd.Categorical.from_codes(values, dtype=dtype, validate=False)
    return pd.Series(categorical, name=entry["name"], copy=False)


def _column_to_write(folder: Path, entry: dict[str, str]
                     ) -> tuple[str, np.ndarray, str, np.ndarray | None]:
    """What to_csv needs of one column: its name, its mapped values, its type, and for a
    coded column the text of each code, with nothing for -1 (missing) at the end."""
    values = cached_column(folder, entry["name"])
    if values.dtype.kind != "i":
        return entry["name"], values, entry["type"], None
    text = np.array(read_levels(folder, entry["name"]) + [""], dtype=object)
    return entry["name"], values, entry["type"], text


def _csv_values(values: np.ndarray, kind: str, text: np.ndarray | None) -> object:
    """A slice of one column as to_csv writes it."""
    if text is not None:
        return text[values]
    if kind == "integer":
        return pd.array(values, dtype="Int64")
    if kind in NUMBER_TYPES:
        return values
    return pd.DatetimeIndex(values).strftime(CSV_DATE_FORMATS[kind])


def _write_series(folder: Path, column: str, file: str, series: pd.Series) -> dict[str, str]:
    """Write one column a run made, typed by its dtype, and return its index entry."""
    dtype = series.dtype
    levels = None
    if isinstance(dtype, pd.CategoricalDtype):
        levels = [str(level) for level in dtype.categories]
        values = series.array.codes.astype(code_dtype_of(len(levels)))
        kind = "categorical"
        if dtype.ordered:
            kind = "ordinal"
    elif pd.api.types.is_bool_dtype(dtype):
        levels = BOOLEAN_LEVELS
        values = series.to_numpy(dtype=np.int8, na_value=-1)
        kind = "boolean"
    elif pd.api.types.is_datetime64_any_dtype(dtype):
        values, kind = _date_values_of(series)
    elif pd.api.types.is_integer_dtype(dtype):
        values = series.to_numpy(dtype=np.float64, na_value=np.nan)
        kind = "integer"
    elif pd.api.types.is_float_dtype(dtype):
        values = series.to_numpy(dtype=np.float64, na_value=np.nan)
        kind = "numeric"
    elif pd.api.types.is_string_dtype(dtype):
        codes, uniques = pd.factorize(series)
        levels = [str(level) for level in uniques]
        values = codes.astype(code_dtype_of(len(levels)))
        kind = "categorical"
    else:
        refuse(f"The column {column!r} has the dtype {dtype}, which a Clean dataset can't "
               "hold: make it numbers, true and false, dates, or text.")
    np.save(folder / f"{file}.npy", values)
    if levels is not None:
        write_levels(folder, file, levels)
    return {"name": column, "file": file, "type": kind}


def _date_values_of(series: pd.Series) -> tuple[np.ndarray, str]:
    """A column of datetimes at one-second resolution, one with a time zone in UTC, and its
    type: a date where every value is a whole day, a timestamp otherwise."""
    stamps = pd.DatetimeIndex(series)
    if stamps.tz is not None:
        stamps = stamps.tz_convert(None)
    # Read before the seconds' rounding, so a fraction past midnight is still a time.
    kind = "date" if holds_only_dates(stamps.to_numpy()) else "timestamp"
    return stamps.to_numpy(dtype="datetime64[s]"), kind


def _copy_cached_column(cache_folder: Path, column: str, folder: Path,
                        file: str) -> dict[str, str]:
    """Copy one column's files from the cache, as they are, and return its index entry."""
    entry = read_column_entry(cache_folder, column)
    shutil.copyfile(cache_folder / f"{entry['file']}.npy", folder / f"{file}.npy")
    levels = cache_folder / f"{entry['file']}.levels.json"
    if levels.exists():
        shutil.copyfile(levels, folder / f"{file}.levels.json")
    return {"name": column, "file": file, "type": entry["type"]}


def _check_new_folder(folder: Path, name: re.Pattern[str], kind: str, shape: str,
                      example: str) -> None:
    """Refuse a folder not named as its kind is, or one already written."""
    if not name.fullmatch(folder.name):
        refuse(f"{folder.name} can't be a {kind}'s name: a {kind} is named {shape}, ending "
               f"in its version number, such as {example}.")
    if folder.exists():
        refuse(f"{folder.name} already exists, and a {kind} is never changed once written. "
               "Write it under the next version number instead.")


def _check_names(names: list[str]) -> None:
    """Refuse a column named twice, or named as the Split's column."""
    for name in names:
        if name == PART_COLUMN:
            refuse(f"A column is named {PART_COLUMN!r}, which is the Split's column. Rename "
                   "it: a Cleaning script can, for a column from the Raw data.")
        if names.count(name) > 1:
            refuse(f"Two columns are named {name!r}. Give each column its own name.")


def _check_row_for_row(columns: dict[str, pd.Series], rows: int, whole: str) -> None:
    """Refuse a column that hasn't the rows of the Clean dataset it belongs with."""
    for column, series in columns.items():
        if len(series) != rows:
            refuse(f"The column {column!r} has {len(series)} rows, but {whole} has {rows}: "
                   "every column needs one value for each of its rows. Check the step or "
                   f"Decision that made {column!r}.")


def _check_beside_its_clean_dataset(folder: Path, index: dict[str, object]) -> None:
    """Refuse to open a Derived set whose Clean dataset isn't beside it with its rows."""
    clean_folder = folder.parent / index["clean_dataset"]
    if not is_column_folder(clean_folder):
        refuse(f"The Derived set {folder.name} was made from the Clean dataset "
               f"{clean_folder.name}, which isn't beside it. Keep the two in one Study.")
    clean_rows = read_column_index(clean_folder)["rows"]
    if clean_rows != index["rows"]:
        refuse(f"The Derived set {folder.name} has {index['rows']} rows, but its Clean "
               f"dataset {clean_folder.name} has {clean_rows}: it needs one value for each of "
               "its rows. Make the Derived set again from the Clean dataset as it is.")


def _empty_partial_folder(folder: Path) -> Path:
    """The folder beside `folder` that a Clean dataset or a Derived set is written into
    before it is renamed, emptied of anything a stopped write left."""
    partial = folder.with_name(f"{folder.name}.partial")
    if partial.exists():
        shutil.rmtree(partial)
    partial.mkdir(parents=True)
    return partial
