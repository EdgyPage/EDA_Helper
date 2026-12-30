"""A run's index of rows by Segment: each column's rows found once, kept with the run and read
by every search, and the rows a Segment's models are compared on, the same after a resume.

The interface these tests set:

- `segments.RowIndex(dataset, kept)` indexes the Clean dataset in the folder `dataset`. `kept`
  is the run's folder, where what it finds is kept for a later sitting, or None to keep nothing.
- `RowIndex.rows_of(conditions)` gives the positions `segments.rows_meeting` gives on the same
  columns, in the Clean dataset's order. The first condition on a column's levels finds the
  rows of every level of that column. Later ones, nested or not, read what it found.
- `steps_explore_model_rows.comparison_rows_of(competitors, inside, columns, part)` gives the
  rows of a part, among the positions `inside`, that every one of `competitors` (a `ModelRows`
  by name) can predict: `positions`, in order, and `units`, each one's Unit. Its
  `excluded` table has one line for each other row of the part: its `row`; its `reason`, by the
  names `ModelRows.counts` uses, "marked_left_out" before "incomplete"; and `models`, a tuple
  of the competitors that can't read it.
"""

from __future__ import annotations

import gc
import time
from collections.abc import Callable
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import segments, steps_explore_model_rows, suite_models
from eda_helper.branch import Branch
from eda_helper.clean_dataset import (LEFT_OUT_COLUMN, PART_COLUMN, VALIDATION,
                                      open_clean_dataset)
from eda_helper.segments import SegmentCondition

import scaling
from test_run_plan import write_clean_dataset


ROWS = 1_200
TYPES = {
    "store": {"type": "categorical"}, "weekend": {"type": "boolean"},
    "order_date": {"type": "date"}, "unit_id": {"type": "identifier"},
    "staff": {"type": "numeric"}, "orders": {"type": "numeric"},
    "amount": {"type": "numeric"}, "value": {"type": "numeric"},
}
STORE_A = SegmentCondition(column="store", levels=["a"])
STORES_A_AND_B = SegmentCondition(column="store", levels=["a", "b"])
WEEKENDS = SegmentCondition(column="weekend", levels=["True"])
MANY_STAFF = SegmentCondition(column="staff", low=4.0, high=8.0, low_included=True)
FEW_STAFF_OR_UNKNOWN = SegmentCondition(column="staff", high=4.0, high_included=True,
                                        missing=True)
# How many direct searches for one store's rows finding every store's may take: 300 stores
# found one after another take 300.
DIRECT_SEARCHES = 30
STORES = 300


def store_table(seed: int = 0) -> pd.DataFrame:
    """Rows in no order of store, each column with its own missing values. One store is named
    "missing", which a rule can't tell from a store that isn't known."""
    rng = np.random.default_rng(seed)
    row = np.arange(ROWS)
    days = pd.Timestamp("2024-01-01") + pd.to_timedelta(rng.integers(0, 90, ROWS), "D")
    table = pd.DataFrame({
        "store": rng.choice(["a", "b", "c", "missing"], ROWS, p=[0.5, 0.3, 0.15, 0.05]),
        "weekend": rng.choice(["yes", "no"], ROWS),
        "order_date": days.strftime("%Y-%m-%d"),
        "unit_id": [f"{number:03d}" for number in rng.integers(0, 150, ROWS)],
        "staff": rng.integers(1, 10, ROWS), "orders": rng.normal(size=ROWS),
        "amount": rng.normal(size=ROWS), "value": rng.normal(size=ROWS),
    }).astype("string")
    for name, every in [("store", 13), ("weekend", 17), ("order_date", 19), ("unit_id", 59),
                        ("staff", 23), ("orders", 11), ("amount", 7), ("value", 41)]:
        table.loc[row % every == 1, name] = pd.NA
    return table


@pytest.fixture
def dataset(tmp_path: Path) -> Path:
    return write_clean_dataset(tmp_path, store_table(), TYPES,
                               left_out=np.arange(ROWS) % 29 == 2)


@pytest.fixture
def run_folder(tmp_path: Path) -> Path:
    folder = tmp_path / "run-explore-orders-1"
    folder.mkdir()
    return folder


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> Callable[[Path], list[str]]:
    """The files of a dataset's columns opened since the test began, once for each time."""
    paths = []
    load = np.load

    def counted(file: object, *arguments: object, **options: object) -> object:
        paths.append(Path(str(file)))
        return load(file, *arguments, **options)

    monkeypatch.setattr(np, "load", counted)
    return lambda folder: [path.stem for path in paths if path.parent == folder]


def direct_rows(dataset: Path, conditions: list[SegmentCondition]) -> list[int]:
    """The rows a search of the whole columns finds."""
    names = [condition.column for condition in conditions] or ["store"]
    return segments.rows_meeting(pd.DataFrame(open_clean_dataset(dataset, names)),
                                 conditions).tolist()


@pytest.mark.parametrize("conditions", [
    [],
    [STORE_A],
    [STORES_A_AND_B],
    [SegmentCondition(column="store", levels=["missing"])],
    [SegmentCondition(column="store", levels=["c", "missing"])],
    [SegmentCondition(column="store", levels=["a store never seen"])],
    [WEEKENDS],
    [SegmentCondition(column="weekend", levels=["missing"])],
    [SegmentCondition(column="order_date", levels=["2024-02", "missing"])],
    [SegmentCondition(column="unit_id", levels=["007", "070"])],
    [SegmentCondition(column="staff", levels=["missing"])],
    [MANY_STAFF],
    [FEW_STAFF_OR_UNKNOWN],
    [STORE_A, WEEKENDS],
    [STORES_A_AND_B, STORE_A],
    [STORE_A, SegmentCondition(column="store", levels=["b"])],
    [WEEKENDS, STORES_A_AND_B, MANY_STAFF],
    [STORE_A, FEW_STAFF_OR_UNKNOWN, SegmentCondition(column="order_date", levels=["2024-03"])],
], ids=lambda conditions: " and ".join(
    f"{each.column} {each.levels or 'range'}" for each in conditions) or "every row")
def test_the_index_gives_the_rows_a_direct_search_gives(
        dataset: Path, run_folder: Path, conditions: list[SegmentCondition]) -> None:
    index = segments.RowIndex(dataset, run_folder)
    expected = direct_rows(dataset, conditions)
    assert index.rows_of(conditions).tolist() == expected
    # Asked again, and by a later sitting of the run.
    assert index.rows_of(conditions).tolist() == expected
    assert segments.RowIndex(dataset, run_folder).rows_of(conditions).tolist() == expected
    assert segments.RowIndex(dataset, None).rows_of(conditions).tolist() == expected


def test_a_segment_reached_two_ways_has_the_same_rows(dataset: Path, run_folder: Path) -> None:
    index = segments.RowIndex(dataset, run_folder)
    one_way = index.rows_of([STORE_A, WEEKENDS, MANY_STAFF])
    other_way = index.rows_of([MANY_STAFF, WEEKENDS, STORE_A])
    assert len(one_way) > 0
    np.testing.assert_array_equal(one_way, other_way)


def test_changing_one_branch_s_rows_changes_no_other_s(dataset: Path, run_folder: Path) -> None:
    index = segments.RowIndex(dataset, run_folder)
    rows = index.rows_of([STORE_A])
    if rows.flags.writeable:
        rows[:] = 0
    assert index.rows_of([STORE_A]).tolist() == direct_rows(dataset, [STORE_A])


def test_each_column_is_searched_once_however_many_segments_ask(
        dataset: Path, run_folder: Path, opened: Callable[[Path], list[str]]) -> None:
    index = segments.RowIndex(dataset, run_folder)
    for store in ("a", "b", "c", "missing"):
        index.rows_of([SegmentCondition(column="store", levels=[store])])
        for weekend in ("True", "False", "missing"):
            index.rows_of([SegmentCondition(column="store", levels=[store]),
                           SegmentCondition(column="weekend", levels=[weekend])])
    columns = opened(dataset)
    assert columns.count("store") == 1
    assert columns.count("weekend") == 1


def test_a_resumed_run_reads_the_index_it_kept_and_no_column(
        dataset: Path, run_folder: Path, opened: Callable[[Path], list[str]]) -> None:
    before = segments.RowIndex(dataset, run_folder)
    before.rows_of([STORE_A, WEEKENDS])
    already = len(opened(dataset))
    assert already > 0
    resumed = segments.RowIndex(dataset, run_folder)
    # A Segment no search asked for before the stop is there too.
    asked = [[STORE_A, WEEKENDS], [SegmentCondition(column="store", levels=["b", "missing"])],
             [SegmentCondition(column="weekend", levels=["False"]), STORES_A_AND_B]]
    found = [resumed.rows_of(conditions).tolist() for conditions in asked]
    assert opened(dataset)[already:] == []
    assert found == [direct_rows(dataset, conditions) for conditions in asked]


def test_an_index_cut_short_by_a_stop_is_made_again(dataset: Path, run_folder: Path) -> None:
    index = segments.RowIndex(dataset, run_folder)
    index.rows_of([STORE_A, WEEKENDS])
    # Windows can't cut a file that is still mapped.
    del index
    gc.collect()
    kept = [path for path in run_folder.rglob("*") if path.is_file()]
    assert kept
    for path in kept:
        path.write_bytes(path.read_bytes()[:path.stat().st_size // 2])
    resumed = segments.RowIndex(dataset, run_folder)
    assert resumed.rows_of([STORE_A, WEEKENDS]).tolist() == direct_rows(dataset,
                                                                       [STORE_A, WEEKENDS])


def test_two_clean_datasets_of_one_run_keep_their_rows_apart(
        dataset: Path, run_folder: Path) -> None:
    other = write_clean_dataset(dataset.parent, store_table(seed=1), TYPES,
                                name="clean-returns-1")
    assert direct_rows(dataset, [STORE_A]) != direct_rows(other, [STORE_A])
    for folder in (dataset, other, dataset):
        index = segments.RowIndex(folder, run_folder)
        assert index.rows_of([STORE_A]).tolist() == direct_rows(folder, [STORE_A])


# --- The rows a specialist, its ancestor and the all-row model are compared on ----------------


def competitors_of(columns: dict[str, pd.Series], index: segments.RowIndex
                   ) -> dict[str, suite_models.ModelRows]:
    """The rows each of three models reads: one of every row, one of the weekends, and one of
    store a's weekends, each with a Predictor the others lack or without one they have."""
    competitors = {}
    for name, conditions, predictors in [
            ("all rows", [], ["staff", "amount"]), ("weekends", [WEEKENDS], ["staff"]),
            ("store a's weekends", [STORE_A, WEEKENDS], ["staff", "orders"])]:
        inside = np.zeros(ROWS, dtype=bool)
        inside[index.rows_of(conditions)] = True
        marked = Branch(target="value", rule=name, rows=inside).marked_columns_of(columns)
        competitors[name] = suite_models.model_rows_of(
            marked, "value", "numeric", {"full": predictors}, unit_key="unit_id", seed=1,
            level=0.95, left_out=LEFT_OUT_COLUMN)
    return competitors


def paired_on(dataset: Path, run_folder: Path) -> steps_explore_model_rows.ComparisonRows:
    """The Validation rows of store a's weekends the three models are compared on, each made
    from the index of the run in `run_folder`."""
    columns = open_clean_dataset(dataset)
    index = segments.RowIndex(dataset, run_folder)
    return steps_explore_model_rows.comparison_rows_of(
        competitors_of(columns, index), index.rows_of([STORE_A, WEEKENDS]), columns, VALIDATION)


def test_the_three_models_are_compared_on_the_rows_all_of_them_can_predict(
        dataset: Path, run_folder: Path) -> None:
    paired = paired_on(dataset, run_folder)
    table = pd.DataFrame(open_clean_dataset(dataset))
    inside = table[(table["store"] == "a") & table["weekend"].isin([True])
                   & (table[PART_COLUMN] == VALIDATION)]
    read_by_all = ["value", "unit_id", "staff"]
    marked = inside[LEFT_OUT_COLUMN].isin([True])
    predicted = inside[~marked].dropna(subset=[*read_by_all, "amount", "orders"])
    assert len(predicted) > 0
    assert paired.positions.tolist() == predicted.index.tolist()
    # Each row keeps its Unit: two rows share a code only where they share a Unit.
    units = pd.DataFrame({"code": paired.units, "unit": predicted["unit_id"].astype(str)})
    assert len(units.drop_duplicates()) == units["code"].nunique() == units["unit"].nunique()


def test_every_row_left_out_of_the_comparison_says_why_and_for_which_model(
        dataset: Path, run_folder: Path) -> None:
    paired = paired_on(dataset, run_folder)
    table = pd.DataFrame(open_clean_dataset(dataset))
    inside = table.loc[direct_rows(dataset, [STORE_A, WEEKENDS])]
    inside = inside[inside[PART_COLUMN] == VALIDATION]
    everyone = ("all rows", "weekends", "store a's weekends")
    expected = []
    for row, values in inside.iterrows():
        if values[LEFT_OUT_COLUMN]:
            expected.append((row, "marked_left_out", everyone))
        elif values[["value", "unit_id", "staff"]].isna().any():
            expected.append((row, "incomplete", everyone))
        elif values[["amount", "orders"]].isna().any():
            lacking = {"all rows": "amount", "store a's weekends": "orders"}
            expected.append((row, "incomplete", tuple(
                name for name in everyone
                if name in lacking and pd.isna(values[lacking[name]]))))
    assert {reason for _, reason, _ in expected} == {"marked_left_out", "incomplete"}
    assert {models for _, _, models in expected} >= {
        everyone, ("all rows",), ("store a's weekends",)}
    excluded = paired.excluded
    assert list(excluded.columns) == ["row", "reason", "models"]
    assert list(excluded.itertuples(index=False, name=None)) == expected
    # Each Validation row of the Segment is counted once.
    assert sorted([*paired.positions, *excluded["row"]]) == inside.index.tolist()


def test_a_resumed_run_compares_the_models_on_the_same_rows(
        dataset: Path, run_folder: Path) -> None:
    first = paired_on(dataset, run_folder)
    resumed = paired_on(dataset, run_folder)
    np.testing.assert_array_equal(resumed.positions, first.positions)
    np.testing.assert_array_equal(resumed.units, first.units)
    pd.testing.assert_frame_equal(resumed.excluded, first.excluded)


# --- What it costs as the rows and the stores grow --------------------------------------------


def stores_dataset(folder: Path, rows: int, stores: int) -> Path:
    """A Clean dataset of `rows` rows over `stores` stores, weekends among them."""
    row = np.arange(rows)
    table = pd.DataFrame({
        "store": pd.Series(np.char.add("store ", (row * 7919 % stores).astype(str))),
        "weekend": pd.Series(np.where(row % 7 < 2, "yes", "no"))}).astype("string")
    types = {name: TYPES[name] for name in table}
    return write_clean_dataset(scaling.new_folder_in(folder), table, types, unit_key=None)


def every_store_s_rows(dataset: Path, folder: Path, stores: int) -> list[np.ndarray]:
    """Index a dataset for a new run, then hold the rows of each store and of its weekends."""
    index = segments.RowIndex(dataset, scaling.new_folder_in(folder))
    held = []
    for number in range(stores):
        store = SegmentCondition(column="store", levels=[f"store {number}"])
        held += [index.rows_of([store]), index.rows_of([store, WEEKENDS])]
    return held


def index_job(folder: Path, rows: int, stores: int) -> Callable[[], object]:
    return partial(every_store_s_rows, stores_dataset(folder, rows, stores), folder, stores)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_rows_of_300_stores_take_time_and_memory_that_grow_with_the_rows(
        tmp_path: Path) -> None:
    scaling.check_time_scales(lambda rows: index_job(tmp_path, rows, STORES), scaling.ROWS)
    scaling.check_peak_grows_at_most(lambda rows: index_job(tmp_path, rows, STORES),
                                     scaling.ROWS, scaling.COLUMN_COPIES_BYTES)


@pytest.mark.slow
@pytest.mark.scaling
def test_twice_the_stores_take_no_more_memory_for_the_same_rows(tmp_path: Path) -> None:
    scaling.check_peak_flat(lambda stores: index_job(tmp_path, scaling.ROWS[0], stores),
                            (STORES // 2, STORES))


@pytest.mark.slow
@pytest.mark.scaling
def test_every_store_s_rows_take_far_less_than_a_search_for_each(tmp_path: Path) -> None:
    dataset = stores_dataset(tmp_path, scaling.ROWS[1], STORES)
    one_store = [SegmentCondition(column="store", levels=["store 0"])]

    def seconds_of(job: Callable[[], object]) -> float:
        started = time.perf_counter()
        job()
        return time.perf_counter() - started

    indexed = min(seconds_of(partial(every_store_s_rows, dataset, tmp_path, STORES))
                  for _ in range(scaling.TIMINGS))
    direct = min(seconds_of(partial(direct_rows, dataset, one_store))
                 for _ in range(scaling.TIMINGS))
    print(f"{STORES} stores and their weekends took {indexed / direct:.1f} direct searches")
    assert indexed <= DIRECT_SEARCHES * direct
