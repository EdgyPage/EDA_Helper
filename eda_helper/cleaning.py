"""Running each Cleaning script on its Raw data source, as strings, after reading and before
type inference, and recording each in the Lineage with its hash.

A Cleaning script is a Python file in the Study's `cleaning/` folder, named
`<raw source>-<n>.py` for the Raw data source it cleans: `orders-1.py` cleans `orders.csv`,
`orders.zip` or the folder `orders` in `raw/`. It defines `clean(chunk)`, which takes one chunk
of that source as strings and returns it cleaned, as strings, keeping each kept row's index: it
may drop rows, replace values, and add or remove columns. A run names its scripts in its Run
file's `cleaning_scripts`, one per source at most. `cleaning_template.py`, which `new_study`
copies into `cleaning/`, is the doc a person follows to write one.

prepare's `cleaning_scripts` step calls `cleaning_script_records`, which runs every script over
its whole source once and returns each one's record for the Lineage. The steps after it read
the Raw data through `cleaned_raw_chunks`, which runs the same scripts chunk by chunk. A script
that fails, or returns what a Cleaning script may not, is refused with its name, and its line
when the failure is in the script. Each script runs on a copy of its chunk, and a refusal stops
the step before anything is written, so nothing a failing script touched is kept. A source
with a script is cut into the same chunks whatever memory is free, so a script that uses its
chunk's own values, such as their mean, gives the same result on every read.
"""

from __future__ import annotations

import gc
import importlib.util
import linecache
import sys
import traceback
from collections.abc import Callable, Iterator
from contextlib import closing
from pathlib import Path
from typing import NoReturn

import pandas as pd

from .run_log.lineage import script_hash_of
from .read import raw_chunks
from .records import CleaningScriptRecord
from .refusals import refuse
from .run_file import CLEANING_SCRIPT_NAME

# The endings of a Raw data source's name that its Cleaning script's name leaves out:
# `orders-1.py` cleans `orders.csv`, `orders.zip` or the folder `orders`.
SOURCE_ENDINGS = (".csv", ".zip")


def cleaning_script_records(sources: list[Path], cleaning_folder: Path,
                            script_names: list[str]) -> list[CleaningScriptRecord]:
    """Run each Cleaning script in `script_names`, files in `cleaning_folder`, over every chunk
    of its Raw data source in `sources`, and return what the Lineage records of each, in the
    order `script_names` lists them: its file name, hash and text, its source, the rows that
    went in and came out, and the columns it added, removed or changed.

    Every name is checked before any script runs; a script that fails, or returns what a
    Cleaning script may not, is refused with its name, and nothing is returned.
    """
    scripts = _scripts_by_source(sources, cleaning_folder, script_names)
    texts = {source: _text_of(script_file) for source, (script_file, _) in scripts.items()}
    rows_in = dict.fromkeys(scripts, 0)
    rows_out = dict.fromkeys(scripts, 0)
    columns_in = {source: [] for source in scripts}
    columns_out = {source: [] for source in scripts}
    changed = {source: set() for source in scripts}
    for source, chunk, cleaned in _chunks_with_cleaned(sources, scripts):
        if source not in scripts:
            continue
        rows_in[source] += len(chunk)
        rows_out[source] += len(cleaned)
        # Every chunk of a source comes with the same columns, and every cleaned chunk too
        # (`_chunks_with_cleaned` refuses one that doesn't), so the last chunk's are all of
        # them.
        columns_in[source] = list(chunk.columns)
        columns_out[source] = list(cleaned.columns)
        changed[source].update(_changed_columns(chunk, cleaned))
    found = []
    for source, (script_file, _) in scripts.items():
        found.append(CleaningScriptRecord(
            file_name=script_file.name, script_hash=script_hash_of(script_file),
            raw_source=source, rows_in=rows_in[source], rows_out=rows_out[source],
            columns_added=[column for column in columns_out[source]
                           if column not in columns_in[source]],
            columns_removed=[column for column in columns_in[source]
                             if column not in columns_out[source]],
            columns_changed=[column for column in columns_in[source]
                             if column in changed[source]],
            text=texts[source]))
    return found


def cleaned_raw_chunks(sources: list[Path], cleaning_folder: Path,
                       script_names: list[str], *,
                       as_source: str | None = None,
                       continuous_rows: bool = False,
                       cut_alike: bool = False) -> Iterator[tuple[str, pd.DataFrame]]:
    """Each chunk of every Raw data source in `sources`, as `read.raw_chunks` gives it, with
    the source's name, after its Cleaning script in `script_names` (files in
    `cleaning_folder`) has cleaned it; a source with no script comes as it was read. What
    prepare's steps after its Cleaning scripts read in place of the Raw data itself.

    With `as_source`, a single input uses the script of that original Raw data source,
    even if the new input has a different name. With `continuous_rows`, original row numbers
    carry on across sources. With `cut_alike`, every source is cut into the same chunks
    whatever memory is free, as one with a script always is. A script that fails or returns
    what a Cleaning script may not is refused with its name.
    """
    script_sources = sources
    if as_source is not None:
        (source,) = sources
        script_sources = [source.with_name(as_source)]
    scripts = _scripts_by_source(script_sources, cleaning_folder, script_names)
    if as_source is not None and script_sources[0].name in scripts:
        scripts = {sources[0].name: scripts[script_sources[0].name]}
    previous = None
    seen = offset = 0
    for source, raw, cleaned in _chunks_with_cleaned(sources, scripts, cut_alike=cut_alike):
        if continuous_rows:
            if source != previous:
                previous = source
                offset = seen
            seen += len(raw)
            if offset:
                cleaned.index = cleaned.index + offset
        yield source, cleaned


def cleaned_chunk(clean: Callable[[pd.DataFrame], pd.DataFrame], script_file: Path,
                  source: str, chunk: pd.DataFrame) -> pd.DataFrame:
    """`chunk`, of the Raw data source `source`, as the `clean` function of the Cleaning script
    `script_file` returns it, run on a copy, so `chunk` itself is never changed.

    Refused, with the script's name, if `clean` fails (naming the line of the script it failed
    at, and the error), or returns anything but a DataFrame of strings whose columns each have
    a name of their own and whose rows each keep an index from `chunk`.
    """
    try:
        cleaned = clean(chunk.copy())
    except Exception as error:
        _refuse_failed_script(script_file, source, chunk, error)
    else:
        _check_cleaned_chunk(script_file, source, chunk, cleaned)
        return cleaned


def clean_function_of(script_file: Path) -> Callable[[pd.DataFrame], pd.DataFrame]:
    """The `clean` function the Cleaning script `script_file` defines, read from its file;
    refused, with the script's name and line, if it can't be read as Python, fails as it is
    read, or defines no `clean`; or, with its name alone, if it isn't UTF-8.

    The script is loaded as a module of its own, named for its file and never put in
    `sys.modules`, so two scripts, or one script edited between runs, never meet. Python
    writes no bytecode while it loads, so no `__pycache__` folder is left in `cleaning/`.
    """
    _text_of(script_file)
    module_name = f"cleaning_script_{script_file.stem.replace('-', '_')}"
    spec = importlib.util.spec_from_file_location(module_name, script_file)
    module = importlib.util.module_from_spec(spec)
    linecache.checkcache(str(script_file))
    bytecode_was_off = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except SyntaxError as error:
        line_text = linecache.getline(str(script_file), error.lineno).strip()
        refuse(f"The Cleaning script {script_file.name} can't be read as Python at line "
               f'{error.lineno} ("{line_text}"): {error.msg}. Fix that line in the '
               f"Study's cleaning/ folder, then run run.go() again.")
    except Exception as error:
        line = _line_in_script(error, script_file)
        line_text = linecache.getline(str(script_file), line).strip()
        refuse(f"The Cleaning script {script_file.name} failed at line {line} "
               f'("{line_text}") as it was read, before clean ran: {type(error).__name__}: '
               f"{error}. Fix that line in the Study's cleaning/ folder, then run run.go() "
               f"again.")
    finally:
        sys.dont_write_bytecode = bytecode_was_off
    clean = getattr(module, "clean", None)
    if not callable(clean):
        refuse(f"The Cleaning script {script_file.name} defines no function `clean`. Write "
               f"it as the template does, def clean(chunk: pd.DataFrame) -> pd.DataFrame, "
               f"ending with return chunk.")
    return clean


def _text_of(script_file: Path) -> str:
    """The Cleaning script's text, its line endings as they are, so writing it again as UTF-8
    gives the same bytes; refused where it isn't UTF-8."""
    try:
        return script_file.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        refuse(f"The Cleaning script {script_file.name} isn't UTF-8 text, so the run can't "
               f"keep a copy of it. Open it in the editor it was written in and save it as "
               f"UTF-8 in the Study's cleaning/ folder (in Notepad, File, Save As, then UTF-8 "
               f"under Encoding), then run run.go() again.")


# --- Naming scripts and their sources ------------------------------------------------------

def _scripts_by_source(
        sources: list[Path],
        cleaning_folder: Path,
        script_names: list[str],
) -> dict[str, tuple[Path, Callable[[pd.DataFrame], pd.DataFrame]]]:
    """Each Cleaning script in `script_names`, by the name of the source in `sources` it
    cleans, in the order listed, as its file in `cleaning_folder` and its `clean` function.
    Every name is checked before any script is read."""
    source_names = [source.name for source in sources]
    script_files = {}
    for script_name in script_names:
        source = _source_of_script(script_name, source_names)
        if source in script_files:
            refuse(f"The Run file names two Cleaning scripts for the Raw data source "
                   f'"{source}", "{script_files[source].name}" and "{script_name}"; a run uses '
                   f"one script per source. Keep one of the two in cleaning_scripts.")
        script_file = cleaning_folder / script_name
        if not script_file.is_file():
            refuse(f'There is no Cleaning script "{script_name}" in the Study\'s cleaning/ '
                   f"folder, {cleaning_folder}. Write it there, from cleaning_template.py, or "
                   f"take its name out of the Run file's cleaning_scripts.")
        script_files[source] = script_file
    return {source: (script_file, clean_function_of(script_file))
            for source, script_file in script_files.items()}


def _source_of_script(script_name: str, source_names: list[str]) -> str:
    """The name of the Raw data source in `source_names` that the Cleaning script
    `script_name` cleans; refused if its name names none of them, or more than one."""
    matched = CLEANING_SCRIPT_NAME.fullmatch(script_name)
    if matched is None:
        refuse(f'"{script_name}" isn\'t a Cleaning script\'s name, which is the Raw data '
               f"source's name without .csv or .zip, a hyphen, a number from 1, then .py, such "
               f'as "orders-1.py" for orders.csv, orders.zip or the folder orders. Rename the '
               f"file in cleaning/ and its entry in the Run file's cleaning_scripts.")
    raw_source = matched.group(1)
    if not source_names:
        refuse(f'"{script_name}" is for the Raw data source "{raw_source}", but this run reads '
               f"no Raw data. Add the source's file in raw/, such as {raw_source}.csv, to the "
               f"Run file's inputs, under raw_data_sources.")
    matching = [name for name in source_names if _name_without_ending(name) == raw_source]
    if not matching:
        refuse(f'"{script_name}" is for the Raw data source "{raw_source}", which this run '
               f"doesn't read. It reads {', '.join(source_names)}. Rename the script, in "
               f"cleaning/ and in the Run file's cleaning_scripts, for one of them, such as "
               f'"{_name_without_ending(source_names[0])}-1.py"; or add {raw_source}\'s file '
               f"in raw/, such as {raw_source}.csv, to the Run file's inputs, under "
               f"raw_data_sources.")
    if len(matching) > 1:
        refuse(f'"{script_name}" could be for {" or ".join(matching)}, so prepare can\'t tell '
               f"which it cleans. Rename one of the two in raw/, so their names differ by more "
               f"than .csv or .zip, and in the Run file's inputs, under raw_data_sources.")
    return matching[0]


def _name_without_ending(source_name: str) -> str:
    """A Raw data source's name as its Cleaning script's name gives it: without `.csv` or
    `.zip`, in any letter case, at its end."""
    for ending in SOURCE_ENDINGS:
        if source_name.lower().endswith(ending):
            return source_name[:-len(ending)]
    return source_name


# --- Running scripts on chunks -------------------------------------------------------------

def _chunks_with_cleaned(
        sources: list[Path],
        scripts: dict[str, tuple[Path, Callable[[pd.DataFrame], pd.DataFrame]]],
        *, cut_alike: bool = False,
) -> Iterator[tuple[str, pd.DataFrame, pd.DataFrame]]:
    """Each chunk of every source in `sources`, with its source's name, as read and as its
    Cleaning script in `scripts` (by source) returns it; a source with no script comes as it
    was read, twice. Refused if a script returns other columns for a chunk than for the first
    chunk of its source. A source with a script, and with `cut_alike` every source, is cut into
    the same chunks whatever memory is free. The reader is closed as soon as this stops, so a
    refusal leaves no file open."""
    first_columns: dict[str, list[str]] = {}
    alike = list(scripts)
    if cut_alike:
        alike = [source.name for source in sources]
    with closing(raw_chunks(sources, cut_alike=alike)) as chunks:
        for source, chunk in chunks:
            if source not in scripts:
                yield source, chunk, chunk
                continue
            script_file, clean = scripts[source]
            cleaned = cleaned_chunk(clean, script_file, source, chunk)
            columns = list(cleaned.columns)
            if source not in first_columns:
                first_columns[source] = columns
            if columns != first_columns[source]:
                refuse(f"The Cleaning script {script_file.name} "
                       f"{_columns_difference_text(columns, first_columns[source])} for "
                       f"{_chunk_text(source, chunk)}, against the chunks before it. Return "
                       f"the same columns, in the same order, for every chunk: add each new "
                       f"column to every chunk, even a chunk where all its values are "
                       f'missing, such as chunk["note"] = None.')
            yield source, chunk, cleaned
            # pandas' `.str` and `.dt`, which scripts use, leave reference cycles that keep a
            # chunk until a full garbage collection, so a long source would pile its chunks up
            # without one.
            gc.collect()


def _refuse_failed_script(script_file: Path, source: str, chunk: pd.DataFrame,
                          error: Exception) -> NoReturn:
    """Refuse the Cleaning script `script_file`, which failed with `error` on `chunk` of
    `source`, naming the line of the script it failed at, where the failure is in the
    script."""
    at_line = ""
    line = _line_in_script(error, script_file)
    if line is not None:
        linecache.checkcache(str(script_file))
        line_text = linecache.getline(str(script_file), line).strip()
        at_line = f' at line {line} ("{line_text}")'
    refuse(f"The Cleaning script {script_file.name} failed{at_line} on "
           f"{_chunk_text(source, chunk)}: {type(error).__name__}: {error}. Nothing it changed "
           f"was kept, and the Raw data is as it was. Fix the script in the Study's cleaning/ "
           f"folder, then run run.go() again.")


def _line_in_script(error: Exception, script_file: Path) -> int | None:
    """The line of `script_file` that `error` was raised at, or passed through last on its
    way out of a library the script called; None when the error never passed through it."""
    lines = [frame.lineno for frame in traceback.extract_tb(error.__traceback__)
             if frame.filename == str(script_file)]
    if not lines:
        return None
    return lines[-1]


def _chunk_text(source: str, chunk: pd.DataFrame) -> str:
    """Which chunk of `source` `chunk` is, by the first and last row numbers of its index, as
    a refusal names it."""
    if len(chunk) == 0:
        return f"an empty chunk of {source}"
    return f"the chunk of {source} whose index runs from {chunk.index[0]} to {chunk.index[-1]}"


def _columns_difference_text(columns: list[str], first_columns: list[str]) -> str:
    """How a chunk's cleaned `columns` differ from the first chunk's, `first_columns`, as a
    refusal says it: the columns added, then those left out, else that their order differs."""
    added = [column for column in columns if column not in first_columns]
    left_out = [column for column in first_columns if column not in columns]
    if added:
        return f"added {_quoted_list(added)}"
    if left_out:
        return f"left out {_quoted_list(left_out)}"
    return f"returned the columns in another order ({', '.join(columns)})"


def _quoted_list(names: list[str]) -> str:
    """`names` in quotes, joined by commas, such as `"note", "size"`."""
    return ", ".join(f'"{name}"' for name in names)


# --- What a script may return --------------------------------------------------------------

def _check_cleaned_chunk(script_file: Path, source: str, chunk: pd.DataFrame,
                         cleaned: object) -> None:
    """Refuse what the Cleaning script `script_file` returned for `chunk` of `source`,
    `cleaned`, unless it is a DataFrame whose columns each have a name of their own, whose rows
    each keep an index from `chunk`, and whose every value is a string or missing."""
    name = script_file.name
    if cleaned is None:
        refuse(f"The Cleaning script {name} returned nothing (None), not a DataFrame. End "
               f"clean with return chunk, the chunk it was given, cleaned.")
    if not isinstance(cleaned, pd.DataFrame):
        refuse(f"The Cleaning script {name} returned a {type(cleaned).__name__}, not a "
               f"DataFrame. End clean with return chunk, the chunk it was given, cleaned.")
    _check_column_names(name, cleaned)
    if not (cleaned.index.isin(chunk.index).all() and cleaned.index.is_unique):
        refuse(f"The Cleaning script {name} changed the index of the rows it kept (such as "
               f"with reset_index or ignore_index=True), or repeated rows (such as with "
               f"pd.concat), for {_chunk_text(source, chunk)}. Keep each row's index as it "
               f"came: drop rows with a filter, such as chunk = chunk[~is_test], and add no "
               f"rows.")
    for column in cleaned.columns:
        values = cleaned[column].dropna()
        if len(values) > 0 and pd.api.types.infer_dtype(values, skipna=True) != "string":
            example = next(value for value in values if not isinstance(value, str))
            refuse(f'The Cleaning script {name} returned "{column}" holding values that '
                   f"aren't text, such as {example} (a {type(example).__name__}). Keep every "
                   f"value a string, or missing (None or NaN): leave numbers and dates as the "
                   f"strings they were, since prepare proposes each column's type after the "
                   f"Cleaning scripts have run.")


def _check_column_names(name: str, cleaned: pd.DataFrame) -> None:
    """Refuse the DataFrame the Cleaning script `name` returned, `cleaned`, unless each of its
    columns has a name of its own, as a string."""
    for column in cleaned.columns:
        if not isinstance(column, str):
            refuse(f"The Cleaning script {name} returned a column named {column!r}, which "
                   f"isn't text. Name each new column with a string, such as "
                   f'chunk["weight_value"].')
    repeated = cleaned.columns[cleaned.columns.duplicated()]
    if len(repeated) > 0:
        refuse(f'The Cleaning script {name} returned the column "{repeated[0]}" twice. Give '
               f"each column a name of its own.")


def _changed_columns(chunk: pd.DataFrame, cleaned: pd.DataFrame) -> list[str]:
    """The columns of `chunk` that `cleaned`, a Cleaning script's return for it, keeps with a
    value changed in at least one row it kept: a value replaced, made missing or filled in."""
    changed = []
    for column in cleaned.columns:
        if column not in chunk.columns:
            continue
        before = chunk.loc[cleaned.index, column]
        after = cleaned[column]
        before_missing = before.isna().to_numpy()
        after_missing = after.isna().to_numpy()
        missing_changed = bool((before_missing != after_missing).any())
        present = ~before_missing
        before_text = before.to_numpy(dtype=object)[present]
        after_text = after.to_numpy(dtype=object)[present]
        text_changed = bool((before_text != after_text).any())
        if missing_changed or text_changed:
            changed.append(column)
    return changed
