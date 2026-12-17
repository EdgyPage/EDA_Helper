"""The column cache, `eda_helper/cache.py`: the convert-and-cache pass writes one `.npy` per
column with one-pass statistics merged across chunks, and the cached columns give exact
quantiles, fixed-edge histograms and a seeded, stated sample."""

from __future__ import annotations

import dataclasses
import tracemalloc
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import cache
from eda_helper.refusals import Refused

# A measure far from zero with a small spread: the case where a naive sum of squares cancels.
OFFSET = 1e9


def chunks_of(table: pd.DataFrame, rows_per_chunk: int) -> Iterator[pd.DataFrame]:
    """`table` as Raw data arrives: every value a string, a missing one None, in chunks."""
    for start in range(0, len(table), rows_per_chunk):
        part = table.iloc[start:start + rows_per_chunk]
        yield part.astype(object).where(part.notna(), None).map(_as_string)


def _as_string(value: object) -> str | None:
    """`value` as Raw data writes it: a number by its repr, missing as None."""
    if value is None:
        return None
    return repr(float(value)) if isinstance(value, float) else str(value)


def offset_table(rows: int, seed: int) -> pd.DataFrame:
    """Two related measures far from zero with a spread near 1, a few values missing."""
    rng = np.random.default_rng(seed)
    weight = OFFSET + rng.normal(0.0, 1.0, rows)
    length = OFFSET + 2.0 * (weight - OFFSET) + rng.normal(0.0, 1.0, rows)
    weight[rng.choice(rows, rows // 50, replace=False)] = np.nan
    return pd.DataFrame({"weight": weight, "length": length})


def test_merged_statistics_match_numpy_where_a_naive_sum_of_squares_cancels(
        tmp_path: Path) -> None:
    table = offset_table(rows=20_000, seed=1)
    weight = table["weight"].to_numpy()
    present = weight[~np.isnan(weight)]
    naive = (np.sum(present * present) - present.size * np.mean(present) ** 2) / (
        present.size - 1)
    # The naive formula's answer is rounding left over from cancelling sums near 2e22, in
    # steps of about 214: zero, or negative or positive by the order numpy sums in (numpy 2.1
    # gives -428, numpy 2.5 gives 214), never near the variance of about 1.
    assert abs(naive - np.var(present, ddof=1)) > 0.5 * np.var(present, ddof=1), (
        "the data must be a case the naive formula gets wrong")

    statistics = cache.write_column_cache(
        chunks_of(table, rows_per_chunk=1_000),
        {"weight": {"type": "numeric"}, "length": {"type": "numeric"}}, tmp_path / "cache")

    assert statistics.rows == 20_000
    assert statistics.missing == {"weight": 400, "length": 0}
    assert np.isclose(statistics.column_means["weight"], np.mean(present), rtol=0, atol=1e-6)
    assert np.isclose(statistics.column_variances["weight"], np.var(present, ddof=1),
                      rtol=1e-9, atol=0)
    both = ~np.isnan(weight)
    length = table["length"].to_numpy()
    expected = np.cov(weight[both], length[both], ddof=1)[0, 1]
    i = statistics.measures.index("weight")
    j = statistics.measures.index("length")
    covariance = statistics.comoments[i, j] / (statistics.counts[i, j] - 1)
    assert np.isclose(covariance, expected, rtol=1e-9, atol=0)
    assert statistics.counts[i, j] == both.sum()


def test_money_survives_the_round_trip_exactly(tmp_path: Path) -> None:
    raw = pd.DataFrame({"price": ["$19,999.99", "0.10", None, "N/A", "$1,234,567.89"]})
    statistics = cache.write_column_cache(
        [raw], {"price": {"type": "numeric", "strip": ["$", ","], "missing": ["N/A"]}},
        tmp_path / "cache")

    price = cache.cached_column(tmp_path / "cache", "price")
    assert price.dtype == np.float64
    assert price[0] == 19999.99
    assert repr(float(price[0])) == "19999.99"
    assert price[1] == 0.1 and price[4] == 1234567.89
    # Read exactly, to the last digit, as Python reads it.
    long_number = "1000000000.1234567"
    exact = cache.write_column_cache([pd.DataFrame({"x": [long_number]})],
                                     {"x": {"type": "numeric"}}, tmp_path / "exact")
    assert exact.rows == 1
    assert cache.cached_column(tmp_path / "exact", "x")[0] == float(long_number)
    assert np.isnan(price[2]) and np.isnan(price[3])
    assert statistics.missing == {"price": 2}
    assert statistics.failed == {"price": 0}


def test_each_type_is_stored_as_the_ticket_says_and_failures_are_counted(
        tmp_path: Path) -> None:
    raw = pd.DataFrame({
        "shipped": ["2024-03-01 08:15:42.900", "2024-03-02 23:59:59.000", "not a time", None],
        "ordered": ["01/03/2024", "02/03/2024", "31/12/2024", None],
        "size": ["M", "S", "XL", "L"],
        "site": ["north", "south", None, "north"],
        "late": ["Yes", "no", "TRUE", "maybe"],
        "units": ["3", "4.5", "12", "-"],
    })
    folder = tmp_path / "cache"
    statistics = cache.write_column_cache([raw.iloc[:2], raw.iloc[2:]], {
        "shipped": {"type": "timestamp", "format": "%Y-%m-%d %H:%M:%S.%f"},
        "ordered": {"type": "date", "format": "%d/%m/%Y"},
        "size": {"type": "ordinal", "order": ["S", "M", "L"]},
        "site": {"type": "categorical"},
        "late": {"type": "boolean"},
        "units": {"type": "integer", "missing": ["-"]},
    }, folder)

    shipped = cache.cached_column(folder, "shipped")
    assert shipped.dtype == np.dtype("datetime64[s]")
    assert shipped[0] == np.datetime64("2024-03-01T08:15:42")
    assert np.isnat(shipped[2]) and np.isnat(shipped[3])
    assert list(cache.cached_column(folder, "ordered")[:3]) == [
        np.datetime64("2024-03-01T00:00:00"), np.datetime64("2024-03-02T00:00:00"),
        np.datetime64("2024-12-31T00:00:00")]
    assert list(cache.cached_column(folder, "size")) == [1, 0, -1, 2]
    assert cache.read_levels(folder, "size") == ["S", "M", "L"]
    assert list(cache.cached_column(folder, "site")) == [0, 1, -1, 0]
    assert cache.read_levels(folder, "site") == ["north", "south"]
    assert cache.cached_column(folder, "site").dtype == np.int8
    assert list(cache.cached_column(folder, "late")) == [1, 0, 1, -1]
    assert cache.read_levels(folder, "late") == ["false", "true"]
    units = cache.cached_column(folder, "units")
    assert units[0] == 3 and units[2] == 12 and np.isnan(units[1]) and np.isnan(units[3])

    assert statistics.failed == {"shipped": 1, "ordered": 0, "size": 1, "site": 0,
                                 "late": 1, "units": 1}
    assert statistics.level_counts == {"size": [1, 1, 1], "site": [2, 1], "late": [1, 2]}
    assert statistics.measures == ["units"]
    assert statistics.column_means["units"] == 7.5


def test_quantiles_are_exact_order_statistics_with_missing_values_left_out(
        tmp_path: Path) -> None:
    rng = np.random.default_rng(5)
    values = rng.permutation(np.arange(1001, dtype=np.float64))
    raw = pd.DataFrame({"wait": [repr(float(value)) for value in values] + [None] * 30})
    cache.write_column_cache(chunks_of(raw, rows_per_chunk=97), {"wait": {"type": "numeric"}},
                             tmp_path / "cache")

    wait = cache.cached_column(tmp_path / "cache", "wait")
    assert cache.exact_quantiles(wait, [0.0, 0.25, 0.5, 0.9, 0.999, 1.0]) == [
        0.0, 250.0, 500.0, 900.0, 999.0, 1000.0]
    # Between two order statistics, the straight line between them: 0.0005 of the way.
    assert cache.exact_quantiles(wait, [0.0005]) == [0.5]


def test_quantiles_of_a_column_with_no_values_are_missing() -> None:
    quantiles = cache.exact_quantiles(np.array([np.nan, np.nan]), [0.5])
    assert len(quantiles) == 1 and np.isnan(quantiles[0])


def test_a_histogram_takes_freedman_diaconis_bins_on_fixed_edges() -> None:
    # 0 to 999: the quartiles are 249.75 and 749.25, so a bin is 2 x 499.5 / 1000^(1/3) =
    # 99.9 wide, and 999 / 99.9 is 10 bins of 100 values each.
    values = np.concatenate([np.arange(1000, dtype=np.float64), [np.nan] * 5])
    histogram = cache.histogram_of(values)
    assert histogram.n == 1000
    assert list(histogram.counts) == [100] * 10
    assert histogram.edges[0] == 0 and histogram.edges[-1] == 999 and len(histogram.edges) == 11
    assert histogram.rule == "Freedman–Diaconis, 10 bins"


def test_a_histogram_is_capped_at_100_bins_and_says_so() -> None:
    values = np.concatenate([np.arange(1000, dtype=np.float64), [1e6]])
    histogram = cache.histogram_of(values)
    assert len(histogram.counts) == 100
    assert histogram.rule == "Freedman–Diaconis, capped at 100 bins"
    assert histogram.counts.sum() == 1001


def test_a_histogram_of_more_rows_than_it_reads_at_once_counts_every_row() -> None:
    rng = np.random.default_rng(8)
    values = rng.lognormal(3.0, 1.0, 2_500_000)
    histogram = cache.histogram_of(values)
    expected, _ = np.histogram(values, bins=histogram.edges)
    assert list(histogram.counts) == list(expected)


def test_a_histogram_of_one_repeated_value_is_one_bin() -> None:
    histogram = cache.histogram_of(np.full(10, 4.0))
    assert list(histogram.counts) == [10]
    assert histogram.edges[0] < 4.0 < histogram.edges[1]
    assert histogram.rule == "one value, so one bin"


def test_a_stated_sample_is_seeded_and_says_how_it_was_drawn() -> None:
    sample = cache.stated_sample(population=1_000_000, size=200_000, seed=11)
    again = cache.stated_sample(population=1_000_000, size=200_000, seed=11)
    other = cache.stated_sample(population=1_000_000, size=200_000, seed=12)

    assert (sample.population, sample.size, sample.seed) == (1_000_000, 200_000, 11)
    assert sample.method == "simple random sample of rows, without replacement"
    assert len(sample.rows) == 200_000 and len(np.unique(sample.rows)) == 200_000
    assert np.all(np.diff(sample.rows) > 0), "the rows come in the order they are stored"
    assert sample.rows[0] >= 0 and sample.rows[-1] < 1_000_000
    assert np.array_equal(sample.rows, again.rows)
    assert not np.array_equal(sample.rows, other.rows)


def test_a_sample_no_smaller_than_its_population_is_every_row() -> None:
    sample = cache.stated_sample(population=50, size=200, seed=1)
    assert list(sample.rows) == list(range(50))
    assert (sample.population, sample.size, sample.method) == (50, 50, "every row")


def generated_chunks(rows: int, rows_per_chunk: int) -> Iterator[pd.DataFrame]:
    """A table of `rows` rows of Raw data strings, made a chunk at a time so the whole table
    is never held: a measure, a date, a category and a yes/no column."""
    rng = np.random.default_rng(21)
    for start in range(0, rows, rows_per_chunk):
        count = min(rows_per_chunk, rows - start)
        days = pd.Timestamp("2024-01-01") + pd.to_timedelta(rng.integers(0, 730, count), "D")
        yield pd.DataFrame({
            "revenue": [f"{value:.2f}" for value in rng.lognormal(5.0, 1.0, count)],
            "day": days.strftime("%Y-%m-%d").to_numpy(dtype=object),
            "site": rng.choice(np.array(["north", "south", "east"], dtype=object), count),
            "late": rng.choice(np.array(["yes", "no"], dtype=object), count),
        })


def peak_while_caching(rows: int, folder: Path) -> int:
    """The most memory Python held at once while caching `rows` rows of
    `generated_chunks`, in 3,000-row chunks, the making of each chunk included."""
    types = {"revenue": {"type": "numeric"}, "day": {"type": "date", "format": "%Y-%m-%d"},
             "site": {"type": "categorical"}, "late": {"type": "boolean"}}
    tracemalloc.start()
    try:
        statistics = cache.write_column_cache(generated_chunks(rows, 3_000), types, folder)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert statistics.rows == rows
    assert len(cache.cached_column(folder, "revenue")) == rows
    return peak


def test_caching_more_rows_than_a_chunk_holds_memory_to_a_few_chunks(tmp_path: Path) -> None:
    peak_of_fewer = peak_while_caching(30_000, tmp_path / "fewer")
    peak = peak_while_caching(120_000, tmp_path / "more")
    # Four times the rows takes no more memory: the pass holds a chunk or two, never the
    # table. The typed table alone, held whole, would be 8 + 8 + 1 + 1 bytes a row.
    assert peak < 1.25 * peak_of_fewer, f"{peak / 1e6:.1f} MB against {peak_of_fewer / 1e6:.1f}"
    assert peak < 120_000 * (8 + 8 + 1 + 1), f"the pass held {peak / 1e6:.1f} MB at its peak"


def test_the_statistics_are_kept_with_the_cache_for_a_later_run(tmp_path: Path) -> None:
    table = offset_table(rows=3_000, seed=2)
    types = {"weight": {"type": "numeric"}, "length": {"type": "numeric"}}
    written = cache.write_column_cache(chunks_of(table, 1_000), types, tmp_path / "cache")

    read = cache.read_cache_statistics(tmp_path / "cache")
    assert read.column_variances == written.column_variances
    assert read.missing == written.missing
    assert np.array_equal(read.comoments, written.comoments)


def test_a_cache_s_json_files_end_each_line_the_same_way_on_every_computer(
        tmp_path: Path) -> None:
    folder = tmp_path / "cache"
    cache.write_column_cache([pd.DataFrame({"x": ["1", "2"], "y": ["a", "b"]})],
                             {"x": {"type": "numeric"}, "y": {"type": "categorical"}}, folder)
    for path in folder.glob("*.json"):
        assert b"\r" not in path.read_bytes(), path.name
        assert path.read_bytes().startswith(b"{\n ") or path.name.endswith(".levels.json")


def test_a_cache_s_records_are_frozen_once_made(tmp_path: Path) -> None:
    statistics = cache.write_column_cache([pd.DataFrame({"x": ["1", "2"]})],
                                          {"x": {"type": "numeric"}}, tmp_path / "cache")
    with pytest.raises(dataclasses.FrozenInstanceError):
        statistics.rows = 3
    histogram = cache.histogram_of(np.array([1.0, 2.0, 3.0]))
    with pytest.raises(dataclasses.FrozenInstanceError):
        histogram.n = 4


def test_a_cache_is_replaced_whole_and_nothing_else_is(tmp_path: Path) -> None:
    folder = tmp_path / "cache"
    cache.write_column_cache([pd.DataFrame({"x": ["1", "2"]})], {"x": {"type": "numeric"}},
                             folder)
    cache.write_column_cache([pd.DataFrame({"y": ["a"]})], {"y": {"type": "categorical"}},
                             folder)
    assert cache.read_levels(folder, "y") == ["a"]
    with pytest.raises(Refused, match="has no column named 'x'"):
        cache.cached_column(folder, "x")

    other = tmp_path / "my-study"
    other.mkdir()
    (other / "notes.txt").write_text("keep me", encoding="utf-8")
    with pytest.raises(Refused, match="isn't a folder of typed columns"):
        cache.write_column_cache([pd.DataFrame({"x": ["1"]})], {"x": {"type": "numeric"}},
                                 other)
    assert (other / "notes.txt").read_text(encoding="utf-8") == "keep me"


def test_a_type_the_cache_cannot_store_is_refused_before_anything_is_written(
        tmp_path: Path) -> None:
    raw = [pd.DataFrame({"size": ["S"], "x": ["1"]})]
    with pytest.raises(Refused, match="isn't one of 'numeric', 'integer'"):
        cache.write_column_cache(raw, {"x": {"type": "money"}}, tmp_path / "cache")
    with pytest.raises(Refused, match="ordinal but its type Decision gives no order"):
        cache.write_column_cache(raw, {"size": {"type": "ordinal"}}, tmp_path / "cache")
    with pytest.raises(Refused, match="has no column 'weight'"):
        cache.write_column_cache(raw, {"weight": {"type": "numeric"}}, tmp_path / "cache")
    assert list(tmp_path.iterdir()) == [], "a pass refused part way leaves nothing behind"
    with pytest.raises(Refused, match="has no rows"):
        cache.write_column_cache([], {"x": {"type": "numeric"}}, tmp_path / "cache")
    assert not (tmp_path / "cache").exists()
    assert list(tmp_path.iterdir()) == []


def test_a_date_that_reads_both_ways_is_refused_until_its_format_is_chosen(
        tmp_path: Path) -> None:
    # Build ticket 03 proposes such a date with its two formats and no format: read as ISO 8601,
    # every value would fail.
    raw = [pd.DataFrame({"billed": ["01/02/2024", "01/03/2024"]})]
    ambiguous = {"type": "date", "format_choices": ["%d/%m/%Y", "%m/%d/%Y"]}
    with pytest.raises(Refused, match="reads both day first and month first") as refused:
        cache.write_column_cache(raw, {"billed": ambiguous}, tmp_path / "cache")
    assert '"format": "%d/%m/%Y"' in str(refused.value)
    assert '"%m/%d/%Y" in its place for month first' in str(refused.value)
    assert list(tmp_path.iterdir()) == []
    chosen = {**ambiguous, "format": "%d/%m/%Y"}
    cache.write_column_cache(raw, {"billed": chosen}, tmp_path / "cache")
    billed = cache.cached_column(tmp_path / "cache", "billed")
    assert list(billed) == [np.datetime64("2024-02-01"), np.datetime64("2024-03-01")]


def test_measure_values_reads_a_number_as_the_cast_does() -> None:
    text = pd.Series(["$1,234.50", "12%", "N/A", None], dtype=object)
    values = cache.measure_values(text, {"type": "numeric", "strip": ["$", ",", "%"]})
    np.testing.assert_array_equal(values, [1234.5, 12.0, np.nan, np.nan])


def test_a_whole_number_float64_cannot_hold_exactly_is_counted_as_failed(
        tmp_path: Path) -> None:
    # 2**53 + 1 reads as 2**53 in float64, so neither can be trusted to be as written.
    raw = pd.DataFrame({"count": ["9007199254740991", "9007199254740993", "-12"]})
    statistics = cache.write_column_cache([raw], {"count": {"type": "integer"}},
                                          tmp_path / "cache")
    count = cache.cached_column(tmp_path / "cache", "count")
    assert count[0] == 2 ** 53 - 1 and count[2] == -12
    assert np.isnan(count[1])
    assert statistics.failed == {"count": 1}


def test_a_column_folder_is_written_once_its_columns_json_is_there(tmp_path: Path) -> None:
    folder = tmp_path / "typed"
    assert not cache.is_column_folder(folder)
    cache.write_column_cache([pd.DataFrame({"price": ["1.5", "2"]})],
                             {"price": {"type": "numeric"}}, folder)
    assert cache.is_column_folder(folder)
    (folder / "columns.json").unlink()
    assert not cache.is_column_folder(folder)


def test_the_one_level_counter_tallies_each_level_and_the_rows_left_out() -> None:
    # One level counter, in the cache beside count_levels, for every step and chart.
    from eda_helper import charts_distributions

    codes = np.array([0, 1, 1, -1, 2, 2, 2] * cache.SLICE_ROWS)
    values = np.array([1.0, np.nan, 2.0, 3.0, 4.0, 5.0, np.nan] * cache.SLICE_ROWS)
    rows = cache.SLICE_ROWS
    assert cache.rows_per_level(codes, 3, None).tolist() == [rows, rows, 2 * rows, 3 * rows]
    assert cache.rows_per_level(codes, 3, values).tolist() == [3 * rows, rows, rows, 2 * rows]
    assert "rows_per_level" not in vars(charts_distributions) or (
        charts_distributions.rows_per_level is cache.rows_per_level)
