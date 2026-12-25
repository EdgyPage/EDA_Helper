"""Raw data read in chunks of strings: every CSV file, every CSV file in a folder, and every
member of a zip of CSV files, in a stable order (source, then file, then row), each chunk
tagged with its source, never a whole file held at once. The chunk size is chosen from the
memory free, read once at the start, never by the person.

- A Raw data source is one CSV file, a folder of CSV files, or a zip of CSV files, as the
  person's own script writes a table in chunks. The files of a folder or a zip are one table,
  read in name order, with numbers in names counted as numbers, so `orders-10.csv` comes after
  `orders-9.csv`; each must have the same columns. A zip's `__MACOSX/` folder, which a Mac
  adds and which holds no data, is left out.
- Each file, or zip member, is opened on its own and read by pandas' C parser in chunks, every
  value as the string written: never the pyarrow engine, which can't read in chunks, and never
  `read_csv` on a zip, which pandas reads only when it holds one file.
- `NULL`, an empty value and a value of only spaces or tabs are missing from the start.
  Every other value stays as written, `N/A` included: a type pass proposes that as a
  column's missing marker.
- Each chunk's index is each row's number in its source, from 0, so a later pass and a
  Cleaning script name the same rows, and the last chunk's last number counts the rows.

How big a chunk is: reading in chunks of strings was measured at 25 to 83 MiB at its peak,
about 12 times the chunk's text, whatever the file's size. Each chunk's text is held
to `MOST_TEXT_BYTES` (about 50 MiB at the peak), or a 256th of the memory free where that is
less, and its rows worked out from the length of the file's first lines. A source that a
Cleaning script reads is cut the same whatever memory is free, since a script's answer may
depend on which rows share a chunk.
"""

from __future__ import annotations

import contextlib
import io
import re
import zipfile
from collections.abc import Collection, Iterator, Sequence
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from .records import RawFileRecord
from .refusals import refuse
from .run_file import hash_of_file

# The folder a Mac adds to a zip it makes, holding the files' Mac details, never data.
MAC_FOLDER = "__MACOSX/"
# The values that are missing whatever the column, besides a value of only spaces or tabs.
MISSING_VALUES = ("NULL", "")
# Where Linux says how much memory is free, and where a container's limit and use are kept
# (cgroup version 2, then version 1). A file that isn't there says nothing.
MEMINFO = Path("/proc/meminfo")
CGROUP_V2_LIMIT = Path("/sys/fs/cgroup/memory.max")
CGROUP_V2_USED = Path("/sys/fs/cgroup/memory.current")
CGROUP_V1_LIMIT = Path("/sys/fs/cgroup/memory/memory.limit_in_bytes")
CGROUP_V1_USED = Path("/sys/fs/cgroup/memory/memory.usage_in_bytes")
# The memory free where the system doesn't say (on Windows, say): the 1 GB the Toolbox
# is built to stay within.
ASSUMED_FREE_BYTES = 2**30
# A chunk's text is at most this, and at most this share of the memory free.
MOST_TEXT_BYTES = 4 * 2**20
FREE_BYTES_PER_TEXT_BYTE = 256
# The fewest and the most rows a chunk holds, whatever the lines' length.
FEWEST_ROWS = 1_000
MOST_ROWS = 200_000
# The file beside a dataset's columns that holds each row's place in the Raw data
# (`source_places`).
SOURCE_ROWS_FILE = ".source-rows.npy"
# A row's place holds its number in its source below this many bits, and its source above them.
ROW_NUMBER_BITS = 32
# How much of each file is read first to measure its lines' length.
SAMPLE_BYTES = 2**20


def raw_chunks(sources: list[Path], *,
               cut_alike: Collection[str] = ()) -> Iterator[tuple[str, pd.DataFrame]]:
    """Each chunk of every Raw data source in `sources`, as strings, with the name of the
    source it came from; `NULL`, empty and whitespace-only values are missing. The one
    function that streams Raw data.

    A source is a CSV file, a folder of CSV files or a zip of CSV files, named in chunks by its
    own name, such as "orders.zip". Sources come in the order given; a folder's or a zip's
    files in name order; rows in the order written, each chunk's index numbering its rows
    within its source from 0. A source that is anything else is refused by its name before
    any source is read. Each source named in `cut_alike` is cut into the same chunks whatever
    memory is free, as if `ASSUMED_FREE_BYTES` of it were free.
    """
    _check_sources(sources)
    free_bytes = free_memory_bytes()
    for source in sources:
        chunk_bytes = ASSUMED_FREE_BYTES if source.name in cut_alike else free_bytes
        first_file = ""
        first_columns: list[str] = []
        next_row = 0
        for file_name, handle in _opened_csv_files(source):
            rows = rows_per_chunk(_average_line_bytes(handle), chunk_bytes)
            # Closed at once when a reader stops early, so pandas has no reader left to
            # close on a file this function has already closed.
            with contextlib.closing(_chunks_of_one_csv(file_name, handle, rows)) as chunks:
                for chunk in chunks:
                    if not first_file:
                        first_file = file_name
                        first_columns = list(chunk.columns)
                    if list(chunk.columns) != first_columns:
                        refuse(f'"{file_name}" and "{first_file}" have different header '
                               f"rows ({', '.join(chunk.columns)}, against "
                               f"{', '.join(first_columns)}), so the two can't be read as one "
                               f"table of Raw data. Give every CSV file in one folder or zip "
                               f"the same column names, in the same order.")
                    chunk.index = pd.RangeIndex(next_row, next_row + len(chunk))
                    next_row += len(chunk)
                    _mark_missing_values(chunk)
                    yield source.name, chunk


def raw_file_records(sources: list[Path]) -> list[RawFileRecord]:
    """The size and SHA-256 of each file of every Raw data source in `sources`, in the order
    `raw_chunks` reads them: a folder's CSV files each, and a zip as the one file it is on
    disk. Each file is read a block at a time, never held whole."""
    _check_sources(sources)
    found = []
    for source in sources:
        for path in _csv_files_in_folder(source) if source.is_dir() else [source]:
            found.append(RawFileRecord(source=source.name, name=path.name,
                                       bytes=path.stat().st_size, sha256=hash_of_file(path)))
    return found


def raw_files_of(sources: Sequence[Path]) -> list[list[dict[str, object]]]:
    """`raw_file_records` of each of `sources` in turn, as JSON values, for a list that may
    name one source in several Batch folders."""
    found = []
    for source in sources:
        found.append([asdict(record) for record in raw_file_records([source])])
    return found


def raw_file_hashes(source_path: str, files: list[dict[str, object]]
                    ) -> dict[str, dict[str, object]]:
    """The size and hash of each of `files`, a source's entry of `raw_files_of`, by its path in
    the Study, where the source is at `source_path`."""
    hashes = {}
    for file in files:
        # A folder's files each have their own path; a CSV file or a zip is the source.
        name = (source_path if file["name"] == file["source"]
                else f"{source_path}/{file['name']}")
        hashes[name] = {"bytes": file["bytes"], "sha256": file["sha256"]}
    return hashes


def source_places(position: int, rows: pd.Index) -> pd.Index:
    """The place in the Raw data of each of `rows`, numbers in the source at `position` among
    a run's sources, as one whole number that `sources_and_rows` takes apart."""
    return rows + (position << ROW_NUMBER_BITS)


def sources_and_rows(places: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each place's source, by its position among the run's sources, and its number there."""
    return places >> ROW_NUMBER_BITS, places & ((1 << ROW_NUMBER_BITS) - 1)


def rows_per_source(sources: list[Path]) -> dict[str, int]:
    """How many rows each Raw data source in `sources` holds, by its name, read through once."""
    counts = {source.name: 0 for source in sources}
    for name, chunk in raw_chunks(sources):
        counts[name] += len(chunk)
    return counts


def rows_per_chunk(line_bytes: float, free_bytes: int) -> int:
    """How many rows a chunk holds, for lines of `line_bytes` bytes on average and
    `free_bytes` of memory free: as many as fit `MOST_TEXT_BYTES` of text, or a 256th of the
    memory free where that is less, from `FEWEST_ROWS` to `MOST_ROWS`."""
    text_bytes = min(free_bytes // FREE_BYTES_PER_TEXT_BYTE, MOST_TEXT_BYTES)
    rows = int(text_bytes / line_bytes)
    return min(max(rows, FEWEST_ROWS), MOST_ROWS)


def free_memory_bytes() -> int:
    """The memory free now, in bytes: Linux's available memory, or the room left under the
    container's limit where that is less; `ASSUMED_FREE_BYTES` where neither says."""
    known = []
    available = _available_memory_bytes()
    if available is not None:
        known.append(available)
    for limit_file, used_file in ((CGROUP_V2_LIMIT, CGROUP_V2_USED),
                                  (CGROUP_V1_LIMIT, CGROUP_V1_USED)):
        limit = _number_in(limit_file)
        used = _number_in(used_file)
        if limit is not None and used is not None:
            known.append(max(limit - used, 0))
    if not known:
        return ASSUMED_FREE_BYTES
    return min(known)


def _available_memory_bytes() -> int | None:
    """Linux's estimate of the memory a program can still take, from its `MemAvailable` line;
    None where there is no such line."""
    if not MEMINFO.is_file():
        return None
    for line in MEMINFO.read_text(encoding="ascii").splitlines():
        name, _, value = line.partition(":")
        if name == "MemAvailable":
            kilobytes = value.split()[0]
            return int(kilobytes) * 1024
    return None


def _number_in(path: Path) -> int | None:
    """The whole number `path` holds, such as a cgroup's limit; None where the file isn't
    there or holds something else, as a cgroup with no limit holds "max"."""
    if not path.is_file():
        return None
    text = path.read_text(encoding="ascii").strip()
    if not text.isdigit():
        return None
    return int(text)


def _check_sources(sources: list[Path]) -> None:
    """Refuse two sources of one name, or a source that isn't Raw data, before any is read."""
    _check_names_differ(sources)
    for source in sources:
        _check_source(source)


def _check_names_differ(sources: list[Path]) -> None:
    """Refuse two sources of one name, whose chunks couldn't be told apart."""
    seen = set()
    for source in sources:
        if source.name in seen:
            refuse(f'Two files or folders given as Raw data are both called "{source.name}", '
                   f"so what was read from each couldn't be told apart. Rename one, so each "
                   f"name is used once.")
        seen.add(source.name)


def _check_source(source: Path) -> None:
    """Refuse `source` unless it is a CSV file, a folder of CSV files or a zip of CSV files."""
    if not source.exists():
        refuse(f'"{source.name}" isn\'t there, so it can\'t be read as Raw data. Check its '
               f"name, and that it is in the Study's raw/ folder.")
    if source.is_dir():
        _csv_files_in_folder(source)
    elif source.suffix.lower() == ".zip":
        with _opened_zip(source) as archive:
            _csv_members(source, archive)
    elif source.suffix.lower() != ".csv":
        refuse(f'"{source.name}" isn\'t a CSV file, a zip of CSV files or a folder of CSV '
               f"files, so it can't be read as Raw data. Save the data as CSV files (ending "
               f".csv): one file, or several in a zip or a folder.")


def _opened_csv_files(source: Path) -> Iterator[tuple[str, io.BufferedIOBase]]:
    """Each CSV file of `source`, a source `_check_source` let through, in order, opened to
    read as bytes, with the name a refusal calls it by, such as "orders.zip/orders-1.csv"."""
    if source.is_dir():
        for path in _csv_files_in_folder(source):
            with path.open("rb") as handle:
                yield f"{source.name}/{path.name}", handle
    elif source.suffix.lower() == ".zip":
        with _opened_zip(source) as archive:
            for member in _csv_members(source, archive):
                with archive.open(member) as handle:
                    yield f"{source.name}/{member.filename}", handle
    else:
        with source.open("rb") as handle:
            yield source.name, handle


def _csv_files_in_folder(folder: Path) -> list[Path]:
    """The CSV files in `folder`, in name order; refuse anything else in it, or none."""
    paths = sorted(folder.iterdir(), key=lambda path: _name_order(path.name))
    for path in paths:
        if not path.is_file() or path.suffix.lower() != ".csv":
            refuse(f'"{folder.name}" holds "{path.name}", which isn\'t a CSV file (a folder '
                   f"or a hidden file counts too), so the folder can't be read as Raw data. A "
                   f'folder of Raw data holds only CSV files: move "{path.name}" out of it.')
    if not paths:
        refuse(f'"{folder.name}" holds no CSV files, so there is no Raw data in it to read. '
               f"Put its CSV files in it, or take it out of the Raw data the run reads.")
    return paths


def _opened_zip(path: Path) -> zipfile.ZipFile:
    """The zip at `path`, opened to read; refuse one that isn't a zip file."""
    try:
        return zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        refuse(f'"{path.name}" ends in .zip but isn\'t a zip file that can be opened, so it '
               f"can't be read as Raw data. Make the zip again, or save its CSV files "
               f"unzipped in a folder.")


def _csv_members(path: Path, archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    """The CSV files in the zip at `path`, in name order, leaving out its folders and the
    `__MACOSX/` folder a Mac adds, which holds no data; refuse anything else in it, or none."""
    members = [member for member in archive.infolist()
               if not member.is_dir() and not member.filename.startswith(MAC_FOLDER)]
    members.sort(key=lambda member: _name_order(member.filename))
    for member in members:
        if not member.filename.lower().endswith(".csv"):
            refuse(f'"{path.name}" holds "{member.filename}", which isn\'t a CSV file, so the '
                   f"zip can't be read as Raw data. A zip of Raw data holds only CSV files: "
                   f'take "{member.filename}" out of it.')
    if not members:
        refuse(f'"{path.name}" holds no CSV files, so there is no Raw data in it to read. '
               f"Put its CSV files in it, or take it out of the Raw data the run reads.")
    return members


def _name_order(name: str) -> list[str | int]:
    """What `name` sorts by: its text, with each run of digits counted as a number, so
    "orders-10.csv" comes after "orders-9.csv"."""
    parts = re.split(r"(\d+)", name)
    return [int(part) if part.isdigit() else part for part in parts]


def _average_line_bytes(handle: io.BufferedIOBase) -> float:
    """The average length in bytes of the first lines `handle` holds, read from its first
    `SAMPLE_BYTES`; the handle is put back at its start."""
    sample = handle.read(SAMPLE_BYTES)
    handle.seek(0)
    lines = max(sample.count(b"\n"), 1)
    return max(len(sample) / lines, 1.0)


def _chunks_of_one_csv(file_name: str, handle: io.BufferedIOBase,
                       rows: int) -> Iterator[pd.DataFrame]:
    """Each chunk of `rows` rows of the CSV file `handle` reads, every value the string
    written; refuse a file that is empty, isn't UTF-8 or isn't laid out as CSV, by
    `file_name`. The Toolbox's one `read_csv`: `handle` is a file or zip member already
    opened from this computer, never a URL.

    pandas reads a first row with one value more than the header has names by making the
    first column the index, which would shift every value one column along, so that is
    refused too; a later row of the wrong length is pandas' own error."""
    try:
        with pd.read_csv(handle, engine="c", dtype=str, keep_default_na=False,
                         na_filter=False, encoding="utf-8", chunksize=rows) as reader:
            for chunk in reader:
                if not isinstance(chunk.index, pd.RangeIndex):
                    refuse(f'"{file_name}" can\'t be read as a CSV file: its first row after '
                           f"the header has more values than the header row has names. Check "
                           f"that a value holding a comma is written in quotes.")
                yield chunk
    except pd.errors.EmptyDataError:
        refuse(f'"{file_name}" is empty, without even a header row, so it can\'t be read as '
               f"Raw data. Write it again with its header row, or take it out.")
    except UnicodeDecodeError:
        refuse(f'"{file_name}" isn\'t UTF-8 text, so it can\'t be read as Raw data. Save it as '
               f'UTF-8, the usual setting for CSV files (in Excel, Save As "CSV UTF-8"), '
               f"then run the step again.")
    except pd.errors.ParserError as error:
        refuse(f'"{file_name}" can\'t be read as a CSV file. pandas says: {error}. Most often '
               f"a row has more values than the header row has names; check that a value "
               f"holding a comma is written in quotes.")


def _mark_missing_values(chunk: pd.DataFrame) -> None:
    """Make every `NULL`, empty or whitespace-only value in `chunk` missing, in place. Each
    column is tested whole, by numpy's string functions on its values as numpy strings, never
    with a Python call per value."""
    for column in chunk.columns:
        values = chunk[column]
        as_strings = values.to_numpy(dtype=object).astype(np.dtypes.StringDType())
        missing = values.isin(MISSING_VALUES).to_numpy() | np.strings.isspace(as_strings)
        chunk[column] = values.mask(missing)
