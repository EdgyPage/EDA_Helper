"""Reading Raw data in chunks, `eda_helper/read.py` (build ticket 02; v1-07, v1-14, v1-15 Q54).

The order, missing-value and refusal tests read the shared synthetic Raw data
(`tests/toolbox/synthetic.py`), written into `tmp_path` as the user's own script writes it:
CSV files in a folder, a zip of CSV members, or one CSV file. The memory test makes its own,
larger file, with values that rarely repeat, as real Raw data's money and keys do.
"""

from __future__ import annotations

import hashlib
import math
import os
import time
import tracemalloc
import zipfile
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import read
from eda_helper.refusals import Refused
from synthetic import raw_strings, seasonal_daily_table, write_csv_chunks, write_zip_of_csvs

# The top of research v1-07's measured peak for reading in chunks: 25 to 83 MiB, set by the
# chunk size, never by the file's size.
MOST_PEAK_BYTES = 83 * 2**20
# The work computer's memory free while it works, about 1 GB.
WORK_COMPUTER_FREE_BYTES = 2**30


def synthetic_raw() -> pd.DataFrame:
    """The shared synthetic Raw data: 2,190 rows of strings with `NULL`, empty and `N/A`
    markers."""
    return raw_strings(seasonal_daily_table())


def as_the_reader_gives_it(raw: pd.DataFrame) -> pd.DataFrame:
    """`raw` as the reader should give it back: `NULL` and empty values missing, every other
    value the string as written."""
    return raw.mask(raw.isin(["NULL", ""]))


def values_of(table: pd.DataFrame) -> list[list[object]]:
    """Each row of `table` as a list, with None for a missing value, so a table read by pandas 2
    (object columns) and one read by pandas 3 (`str` columns) compare alike."""
    as_objects = table.astype(object)
    return as_objects.where(as_objects.notna(), None).to_numpy().tolist()


def read_whole(sources: list[Path]) -> pd.DataFrame:
    """Every chunk of `sources` put together, in the order the reader gives them."""
    return pd.concat([chunk for _, chunk in read.raw_chunks(sources)])


# --- Order ------------------------------------------------------------------------------------


def test_a_zip_of_csv_members_reads_its_rows_in_order_every_time(tmp_path: Path) -> None:
    raw = synthetic_raw()
    # 200 rows a member makes eleven members, so orders-10.csv must come after orders-9.csv.
    zip_path = write_zip_of_csvs(raw, tmp_path / "orders.zip", rows_per_member=200)

    first = read_whole([zip_path])
    second = read_whole([zip_path])

    assert values_of(first) == values_of(as_the_reader_gives_it(raw))
    assert values_of(second) == values_of(first)
    assert list(first.columns) == list(raw.columns)


def test_a_folder_of_csv_files_reads_its_rows_in_order_every_time(tmp_path: Path) -> None:
    raw = synthetic_raw()
    folder = tmp_path / "orders"
    folder.mkdir()
    write_csv_chunks(raw, folder, rows_per_chunk=200)

    first = read_whole([folder])
    second = read_whole([folder])

    assert values_of(first) == values_of(as_the_reader_gives_it(raw))
    assert values_of(second) == values_of(first)


def test_sources_come_in_the_order_given_each_chunk_named_and_numbered_by_its_source(
        tmp_path: Path) -> None:
    raw = synthetic_raw()
    folder = tmp_path / "staffing"
    folder.mkdir()
    write_csv_chunks(raw, folder, rows_per_chunk=1000)
    zip_path = write_zip_of_csvs(raw, tmp_path / "orders.zip", rows_per_member=500)
    one_file = write_csv_chunks(raw.head(30), tmp_path, rows_per_chunk=30, stem="sites")[0]

    names = []
    rows_by_source: dict[str, list[int]] = {}
    for name, chunk in read.raw_chunks([folder, zip_path, one_file]):
        names.append(name)
        rows_by_source.setdefault(name, []).extend(chunk.index)

    assert list(dict.fromkeys(names)) == ["staffing", "orders.zip", "sites-1.csv"]
    assert rows_by_source["staffing"] == list(range(len(raw)))
    assert rows_by_source["orders.zip"] == list(range(len(raw)))
    assert rows_by_source["sites-1.csv"] == list(range(30))


def test_rows_are_counted_per_source(tmp_path: Path) -> None:
    raw = synthetic_raw()
    zip_path = write_zip_of_csvs(raw, tmp_path / "orders.zip", rows_per_member=700)
    one_file = write_csv_chunks(raw.head(30), tmp_path, rows_per_chunk=30, stem="sites")[0]

    assert read.rows_per_source([zip_path, one_file]) == {"orders.zip": len(raw),
                                                          "sites-1.csv": 30}


# --- The chunk size ---------------------------------------------------------------------------


def test_each_raw_data_file_is_recorded_with_its_size_and_hash(tmp_path: Path) -> None:
    raw = synthetic_raw()
    folder = tmp_path / "orders"
    folder.mkdir()
    write_csv_chunks(raw, folder, rows_per_chunk=1000)
    zip_path = write_zip_of_csvs(raw, tmp_path / "returns.zip", rows_per_member=1000)
    one_file = tmp_path / "staffing.csv"
    one_file.write_bytes(b"site,staff\r\nnorth,3\r\n")

    records = read.raw_file_records([folder, zip_path, one_file])

    # A folder's files come in the order they are read; a zip is one file, as it is on disk.
    files = [("orders", folder / name) for name in ("orders-1.csv", "orders-2.csv",
                                                    "orders-3.csv")]
    files += [("returns.zip", zip_path), ("staffing.csv", one_file)]
    assert [(found.source, found.name, found.bytes, found.sha256) for found in records] == [
        (source, path.name, path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest())
        for source, path in files]


def test_one_changed_byte_changes_a_raw_data_file_s_hash(tmp_path: Path) -> None:
    path = tmp_path / "staffing.csv"
    path.write_bytes(b"site,staff\nnorth,3\n")
    (before,) = read.raw_file_records([path])
    path.write_bytes(b"site,staff\nnorth,4\n")
    (after,) = read.raw_file_records([path])
    assert after.bytes == before.bytes
    assert after.sha256 != before.sha256


def test_hashing_a_raw_data_file_never_holds_it_whole(tmp_path: Path) -> None:
    path = tmp_path / "orders.csv"
    path.write_bytes(b"site,staff\n" + b"north,3\n" * (2 * 2**20))
    tracemalloc.start()
    try:
        read.raw_file_records([path])
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < path.stat().st_size / 8


def test_no_chunk_exceeds_the_size_chosen_from_the_memory_free(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    raw = synthetic_raw()
    zip_path = write_zip_of_csvs(raw, tmp_path / "orders.zip", rows_per_member=len(raw))
    chosen: list[int] = []
    choose_rows = read.rows_per_chunk

    def recorded_rows_per_chunk(line_bytes: float, free_bytes: int) -> int:
        rows = choose_rows(line_bytes, free_bytes)
        chosen.append(rows)
        return rows

    monkeypatch.setattr(read, "free_memory_bytes", lambda: 2**20)
    monkeypatch.setattr(read, "rows_per_chunk", recorded_rows_per_chunk)

    sizes = [len(chunk) for _, chunk in read.raw_chunks([zip_path])]

    assert chosen == [read.FEWEST_ROWS]
    assert max(sizes) == chosen[0]
    assert sum(sizes) == len(raw)


def test_the_memory_free_reads_once_at_the_start(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    raw = synthetic_raw()
    folder = tmp_path / "orders"
    folder.mkdir()
    write_csv_chunks(raw, folder, rows_per_chunk=500)
    reads = []

    def counted_free_memory() -> int:
        reads.append(1)
        return WORK_COMPUTER_FREE_BYTES

    monkeypatch.setattr(read, "free_memory_bytes", counted_free_memory)
    list(read.raw_chunks([folder, folder / "orders-1.csv"]))

    assert len(reads) == 1


def test_more_memory_free_gives_bigger_chunks_up_to_a_ceiling() -> None:
    line_bytes = 40.0
    sizes = [read.rows_per_chunk(line_bytes, free) for free in (2**20, 2**28, 2**30, 2**34)]

    assert sizes == sorted(sizes)
    assert sizes[0] == read.FEWEST_ROWS
    assert sizes[2] == sizes[3]
    assert sizes[2] * line_bytes <= read.MOST_TEXT_BYTES


def test_wider_lines_give_fewer_rows_a_chunk() -> None:
    narrow = read.rows_per_chunk(40.0, WORK_COMPUTER_FREE_BYTES)
    wide = read.rows_per_chunk(400.0, WORK_COMPUTER_FREE_BYTES)

    assert wide < narrow
    assert read.rows_per_chunk(4.0, WORK_COMPUTER_FREE_BYTES) == read.MOST_ROWS
    assert read.rows_per_chunk(10**6, WORK_COMPUTER_FREE_BYTES) == read.FEWEST_ROWS


# --- The memory free --------------------------------------------------------------------------


def point_memory_files_at(monkeypatch: pytest.MonkeyPatch, folder: Path) -> None:
    """Point the reader's system files at `folder`, where a test writes the ones it wants."""
    for name in ("MEMINFO", "CGROUP_V2_LIMIT", "CGROUP_V2_USED", "CGROUP_V1_LIMIT",
                 "CGROUP_V1_USED"):
        monkeypatch.setattr(read, name, folder / name.lower())


def test_the_memory_free_is_linuxs_available_memory(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    point_memory_files_at(monkeypatch, tmp_path)
    (tmp_path / "meminfo").write_text("MemTotal:  4000000 kB\nMemFree:  900000 kB\n"
                                      "MemAvailable:  1500000 kB\nBuffers:  1000 kB\n")

    assert read.free_memory_bytes() == 1500000 * 1024


def test_a_smaller_cgroup_limit_bounds_the_memory_free(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    point_memory_files_at(monkeypatch, tmp_path)
    (tmp_path / "meminfo").write_text("MemAvailable:  8000000 kB\n")
    (tmp_path / "cgroup_v2_limit").write_text(f"{2 * 2**30}\n")
    (tmp_path / "cgroup_v2_used").write_text(f"{2**29}\n")

    assert read.free_memory_bytes() == 2 * 2**30 - 2**29


def test_a_cgroup_without_a_limit_leaves_the_available_memory(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    point_memory_files_at(monkeypatch, tmp_path)
    (tmp_path / "meminfo").write_text("MemAvailable:  1000 kB\n")
    (tmp_path / "cgroup_v2_limit").write_text("max\n")
    (tmp_path / "cgroup_v2_used").write_text("5000\n")
    (tmp_path / "cgroup_v1_limit").write_text("9223372036854771712\n")
    (tmp_path / "cgroup_v1_used").write_text("5000\n")

    assert read.free_memory_bytes() == 1000 * 1024


def test_a_cgroup_v1_limit_bounds_the_memory_free(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    point_memory_files_at(monkeypatch, tmp_path)
    (tmp_path / "meminfo").write_text("MemAvailable:  8000000 kB\n")
    (tmp_path / "cgroup_v1_limit").write_text(f"{2**30}\n")
    (tmp_path / "cgroup_v1_used").write_text(f"{2**28}\n")

    assert read.free_memory_bytes() == 2**30 - 2**28


def test_without_linuxs_files_the_memory_free_is_the_assumed_budget(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    point_memory_files_at(monkeypatch, tmp_path)

    assert read.free_memory_bytes() == read.ASSUMED_FREE_BYTES


# --- Missing values ---------------------------------------------------------------------------


def test_null_empty_and_whitespace_only_values_are_missing(tmp_path: Path) -> None:
    csv = tmp_path / "markers.csv"
    csv.write_text('site,staff,note,empty\n'
                   'NULL,4,N/A,\n'
                   '"",  ,null,""\n'
                   'north,\t, x ,NULL\n'
                   'south,-,NULL ,   \n', encoding="utf-8")

    table = read_whole([csv])

    assert values_of(table) == [[None, "4", "N/A", None],
                                [None, None, "null", None],
                                ["north", None, " x ", None],
                                ["south", "-", "NULL ", None]]


def test_the_synthetic_raw_datas_markers_are_missing_and_na_is_kept(tmp_path: Path) -> None:
    raw = synthetic_raw()
    zip_path = write_zip_of_csvs(raw, tmp_path / "orders.zip", rows_per_member=1000)

    table = read_whole([zip_path])

    for column in ("staff", "revenue", "late"):
        assert table[column].isna().tolist() == raw[column].isin(["NULL", ""]).tolist()
        assert (raw[column] == "N/A").sum() > 0
        assert (table[column] == "N/A").sum() == (raw[column] == "N/A").sum()


# --- Refusals ---------------------------------------------------------------------------------


def test_a_source_that_isnt_a_csv_or_a_zip_of_csvs_is_refused_by_its_name(
        tmp_path: Path) -> None:
    text_file = tmp_path / "orders.txt"
    text_file.write_text("site,staff\nnorth,4\n", encoding="utf-8")

    with pytest.raises(Refused, match=r'"orders\.txt" isn\'t a CSV file'):
        list(read.raw_chunks([text_file]))


def test_a_zip_holding_a_file_that_isnt_a_csv_is_refused_by_its_names(tmp_path: Path) -> None:
    zip_path = tmp_path / "orders.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("orders-1.csv", "site,staff\nnorth,4\n")
        archive.writestr("notes.txt", "written by the export")

    with pytest.raises(Refused, match=r'"orders\.zip" holds "notes\.txt"'):
        list(read.raw_chunks([zip_path]))


def test_a_folder_holding_a_file_that_isnt_a_csv_is_refused_by_its_names(
        tmp_path: Path) -> None:
    folder = tmp_path / "orders"
    folder.mkdir()
    write_csv_chunks(synthetic_raw(), folder, rows_per_chunk=1000)
    (folder / "orders.xlsx").write_bytes(b"PK")

    with pytest.raises(Refused, match=r'"orders" holds "orders\.xlsx"'):
        list(read.raw_chunks([folder]))


def test_a_zip_made_on_a_mac_reads_without_its_mac_folder(tmp_path: Path) -> None:
    zip_path = tmp_path / "orders.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("orders-1.csv", "site,staff\nnorth,4\n")
        archive.writestr("__MACOSX/._orders-1.csv", b"\x00\x05\x16\x07 Mac details")

    assert values_of(read_whole([zip_path])) == [["north", "4"]]


def test_no_source_is_read_before_a_bad_one_is_refused(tmp_path: Path) -> None:
    good = write_csv_chunks(synthetic_raw(), tmp_path, rows_per_chunk=5000, stem="sites")[0]
    zip_path = tmp_path / "orders.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("orders-1.csv", "site,staff\nnorth,4\n")
        archive.writestr("orders-2.json", "{}")
    chunks = read.raw_chunks([good, zip_path])

    with pytest.raises(Refused):
        next(chunks)


def _written(path: Path, content: bytes) -> Path:
    """`path`, after writing `content` into it."""
    path.write_bytes(content)
    return path


def _made_folder(path: Path) -> Path:
    """`path`, after making it an empty folder."""
    path.mkdir()
    return path


@pytest.mark.parametrize(("make_source", "message"), [
    (lambda folder: folder / "orders.csv", r'"orders\.csv" isn\'t there'),
    (lambda folder: _written(folder / "orders.zip", b"not a zip"),
     r'"orders\.zip" ends in \.zip but isn\'t a zip file'),
    (lambda folder: _made_folder(folder / "orders"), r'"orders" holds no CSV files'),
    (lambda folder: _written(folder / "orders.csv", b""), r'"orders\.csv" is empty'),
    (lambda folder: _written(folder / "orders.csv", "site\nZürich\n".encode("latin-1")),
     r'"orders\.csv" isn\'t UTF-8 text'),
    (lambda folder: _written(folder / "orders.csv", b"site,staff\nnorth,4,9\nsouth,5\n"),
     r'"orders\.csv" can\'t be read as a CSV file: its first row'),
    (lambda folder: _written(folder / "orders.csv", b"site,staff\nnorth,4\nsouth,5,9\n"),
     r'"orders\.csv" can\'t be read as a CSV file\. pandas says: .*line 3'),
], ids=["missing", "not a zip", "empty folder", "empty file", "not UTF-8", "long first row",
        "long later row"])
def test_a_source_that_cant_be_read_is_refused_by_its_name(
        tmp_path: Path, make_source: Callable[[Path], Path], message: str) -> None:
    source = make_source(tmp_path)

    with pytest.raises(Refused, match=message):
        list(read.raw_chunks([source]))


def test_csv_files_of_one_source_with_different_columns_are_refused(tmp_path: Path) -> None:
    zip_path = tmp_path / "orders.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("orders-1.csv", "site,staff\nnorth,4\n")
        archive.writestr("orders-2.csv", "site,revenue\nsouth,12.50\n")

    with pytest.raises(Refused, match=r'"orders\.zip/orders-2\.csv" and '
                                      r'"orders\.zip/orders-1\.csv" have different header rows '
                                      r'\(site, revenue, against site, staff\)'):
        list(read.raw_chunks([zip_path]))


def test_two_sources_of_one_name_are_refused(tmp_path: Path) -> None:
    for folder in ("a", "b"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "orders.csv").write_text("site\nnorth\n", encoding="utf-8")

    with pytest.raises(Refused, match=r'both called "orders\.csv"'):
        list(read.raw_chunks([tmp_path / "a" / "orders.csv", tmp_path / "b" / "orders.csv"]))


# --- Memory -----------------------------------------------------------------------------------


def write_large_raw_csv(path: Path, rows: int, seed: int = 0) -> None:
    """Write `rows` rows of Raw data to `path` as one CSV file, like the synthetic table's but
    with each order's time to the second, and Unit keys and revenue that rarely repeat, as a
    database export's times, keys and money don't: so nearly every value read is a string of
    its own (pandas shares one string among a chunk's repeats)."""
    rng = np.random.default_rng(seed)
    seconds = rng.integers(0, 2 * 365 * 24 * 3600, size=rows)
    ordered_at = np.datetime64("2024-01-01T00:00:00") + seconds.astype("timedelta64[s]")
    raw = pd.DataFrame({
        "ordered_at": np.datetime_as_string(ordered_at, unit="s"),
        "site": rng.choice(["north", "south", "east"], size=rows),
        "unit_id": [f"U{number:07d}" for number in rng.integers(0, 10**7, size=rows)],
        "staff": rng.integers(1, 30, size=rows).astype(str),
        "revenue": [f"{value:.2f}" for value in rng.lognormal(4.5, 0.6, size=rows)],
        "late": rng.choice(["yes", "no"], size=rows),
    })
    raw.to_csv(path, index=False, lineterminator="\n")


def test_reading_holds_one_chunk_at_a_time_within_the_measured_peak(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # The work computer's memory free, so the chunk size is the one it would choose.
    monkeypatch.setattr(read, "free_memory_bytes", lambda: WORK_COMPUTER_FREE_BYTES)
    csv = tmp_path / "orders.csv"
    write_large_raw_csv(csv, rows=700_000)
    # Read a small file first, so the libraries' first-use imports aren't counted.
    write_large_raw_csv(tmp_path / "warm-up.csv", rows=2_000)
    list(read.raw_chunks([tmp_path / "warm-up.csv"]))
    chunk_sizes = []
    whole_bytes = 0

    tracemalloc.start()
    try:
        before = tracemalloc.get_traced_memory()[0]
        for _, chunk in read.raw_chunks([csv]):
            chunk_sizes.append(len(chunk))
            # What this chunk holds: a whole-file read would hold every chunk's at once.
            whole_bytes += tracemalloc.get_traced_memory()[0] - before
            del chunk
        peak = tracemalloc.get_traced_memory()[1] - before
    finally:
        tracemalloc.stop()

    assert len(chunk_sizes) >= 5
    assert sum(chunk_sizes) == 700_000
    assert peak <= MOST_PEAK_BYTES
    assert whole_bytes > MOST_PEAK_BYTES
    assert peak * 2 < whole_bytes


# How many times as long a GitHub shared runner may take, against this computer, for a timed
# bound that compares two of its own runs.
SHARED_RUNNER_ROOM = 3


def fastest_read_seconds(csv: Path) -> float:
    """The fastest of three reads of every chunk of `csv`, in seconds."""
    fastest = math.inf
    for _ in range(3):
        started = time.perf_counter()
        for _, chunk in read.raw_chunks([csv]):
            del chunk
        fastest = min(fastest, time.perf_counter() - started)
    return fastest


@pytest.mark.scaling
@pytest.mark.slow
def test_reading_twice_the_rows_takes_at_most_two_and_a_half_times_as_long(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Marking whitespace-only values missing is one operation on each whole column, never a
    # Python call per value, so the time grows with the rows and no faster.
    monkeypatch.setattr(read, "free_memory_bytes", lambda: WORK_COMPUTER_FREE_BYTES)
    write_large_raw_csv(tmp_path / "quarter.csv", rows=250_000, seed=1)
    write_large_raw_csv(tmp_path / "half.csv", rows=500_000, seed=2)
    list(read.raw_chunks([tmp_path / "quarter.csv"]))
    room = 1
    if os.environ.get("GITHUB_ACTIONS") == "true":
        room = SHARED_RUNNER_ROOM

    quarter = fastest_read_seconds(tmp_path / "quarter.csv")
    half = fastest_read_seconds(tmp_path / "half.csv")

    assert half <= 2.5 * quarter * room
