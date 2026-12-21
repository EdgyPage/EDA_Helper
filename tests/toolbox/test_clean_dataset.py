"""The Clean dataset's folder, `eda_helper/clean_dataset.py`: written once from the column
cache and the columns prepare made, never written again under the same name, opened with its
columns mapped rather than read, written out by `to_csv`, and Derived sets kept row for row
beside it."""

from __future__ import annotations

import ast
import json
import tracemalloc
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import eda_helper as eh
from eda_helper import cache, clean_dataset, intervals
from eda_helper.refusals import Refused
from repo.test_one_way import code_strings_of, toolbox_trees

RAW = pd.DataFrame({
    "order date": ["2024-01-05", "2024-02-29", None, "2024-12-31"],
    "price": ["19999.99", "0.10", "N/A", "250"],
    "site": ["north", "south", "north", None],
    "size": ["S", "L", "M", "M"],
    "late": ["yes", "no", None, "YES"],
    "units": ["3", "", "12", "7"],
    "note": ["call first", "x", "y", "z"],
})
TYPES = {
    "order date": {"type": "date", "format": "%Y-%m-%d"},
    "price": {"type": "numeric", "missing": ["N/A"]},
    "site": {"type": "categorical"},
    "size": {"type": "ordinal", "order": ["S", "M", "L"]},
    "late": {"type": "boolean"},
    "units": {"type": "integer"},
    "note": {"type": "free text"},
}
KEPT = ["order date", "price", "site", "size", "late", "units"]
PART = pd.Series(["training", "validation", "training", "confirmation"])


def write_example(study: Path, name: str = "clean-orders-1") -> Path:
    """A Clean dataset of RAW in `study`: every column but the dropped note, plus a
    transformed price, its Split and its records."""
    cache.write_column_cache([RAW.iloc[:2], RAW.iloc[2:]], TYPES, study / "cache-orders")
    run_file = study / "run.json"
    run_file.write_text('{"objective": "why orders run late"}', encoding="utf-8")
    log_price = pd.Series(np.log([19999.99, 0.10, np.nan, 250.0]))
    clean_dataset.write_clean_dataset(
        study / name, cache_folder=study / "cache-orders", cached_columns=KEPT,
        new_columns={"log price": log_price}, part=PART,
        lineage={"log price": [{"step": "transform", "raw_columns": ["price"]}]},
        profile={"rows": 4}, run_file=run_file)
    return study / name


def is_mapped(array: np.ndarray) -> bool:
    """Whether `array` is a file mapped into memory, or a view of one."""
    while array is not None:
        if isinstance(array, np.memmap):
            return True
        array = array.base
    return False


def test_eligible_part_rows_excludes_only_rows_marked_left_out() -> None:
    columns = {
        clean_dataset.PART_COLUMN: pd.Series(pd.Categorical(PART, clean_dataset.PARTS)),
        clean_dataset.LEFT_OUT_COLUMN: pd.Series([True, False, pd.NA, False], dtype="boolean"),
    }

    assert clean_dataset.eligible_part_rows(columns, "training").tolist() == [
        False, False, True, False]
    assert clean_dataset.eligible_part_rows(columns, "validation").tolist() == [
        False, True, False, False]


def test_a_clean_dataset_holds_its_columns_split_and_records(tmp_path: Path) -> None:
    folder = write_example(tmp_path)

    columns = clean_dataset.open_clean_dataset(folder)
    assert list(columns) == KEPT + ["log price", "part"]
    assert columns["price"][0] == 19999.99 and np.isnan(columns["price"][2])
    assert columns["order date"][1] == pd.Timestamp("2024-02-29")
    assert columns["site"].tolist()[:3] == ["north", "south", "north"]
    assert pd.isna(columns["site"][3])
    assert columns["size"].array.ordered
    assert list(columns["size"].array.categories) == ["S", "M", "L"]
    assert columns["size"].min() == "S"
    assert columns["late"].tolist()[:2] == [True, False] and columns["late"][3]
    assert columns["units"].tolist()[0] == 3.0 and np.isnan(columns["units"][1])
    assert columns["part"].tolist() == PART.tolist()
    assert "note" not in columns

    assert json.loads((folder / "lineage.json").read_text(encoding="utf-8")) == {
        "log price": [{"step": "transform", "raw_columns": ["price"]}]}
    assert json.loads((folder / "profile.json").read_text(encoding="utf-8")) == {"rows": 4}
    assert "why orders run late" in (folder / "run.json").read_text(encoding="utf-8")
    assert [path.name for path in tmp_path.iterdir() if "partial" in path.name] == []


def test_a_clean_dataset_s_json_files_are_written_the_toolbox_s_one_way(
        tmp_path: Path) -> None:
    # Indented one space, each character as it is, each line ending in \n on every computer.
    folder = write_example(tmp_path)
    assert (folder / "profile.json").read_bytes() == b'{\n "rows": 4\n}'
    assert (folder / "columns.json").read_bytes().startswith(b'{\n "kind": ')
    assert b"\r" not in (folder / "lineage.json").read_bytes()


def test_opening_a_clean_dataset_maps_its_columns_without_reading_them(
        tmp_path: Path) -> None:
    folder = write_example(tmp_path)
    columns = clean_dataset.open_clean_dataset(folder)
    for name in ("price", "log price", "units"):
        assert is_mapped(columns[name].to_numpy()), name
    assert is_mapped(columns["order date"].array._ndarray)
    assert is_mapped(columns["site"].array.codes)
    assert is_mapped(columns["part"].array.codes)
    with pytest.raises(ValueError, match="read-only"):
        columns["price"].to_numpy()[0] = 1.0


def test_a_clean_dataset_is_never_written_again_under_the_same_name(tmp_path: Path) -> None:
    folder = write_example(tmp_path)
    before = (folder / "price.npy").read_bytes()
    with pytest.raises(Refused, match="clean-orders-1 already exists"):
        write_example(tmp_path)
    assert (folder / "price.npy").read_bytes() == before


def test_a_clean_dataset_s_name_carries_its_version(tmp_path: Path) -> None:
    with pytest.raises(Refused, match="clean-<dataset>-<n>"):
        write_example(tmp_path, name="orders")


def test_a_column_not_row_for_row_with_the_cache_is_refused(tmp_path: Path) -> None:
    write_example(tmp_path)
    with pytest.raises(Refused, match="3 rows, but the Clean dataset has 4"):
        clean_dataset.write_clean_dataset(
            tmp_path / "clean-orders-2", cache_folder=tmp_path / "cache-orders",
            cached_columns=KEPT, new_columns={"short": pd.Series([1.0, 2.0, 3.0])},
            part=PART, lineage={}, profile={}, run_file=tmp_path / "run.json")
    assert not (tmp_path / "clean-orders-2").exists()


def test_to_csv_writes_the_typed_values_back_out(tmp_path: Path) -> None:
    folder = write_example(tmp_path)
    eh.to_csv(folder, tmp_path / "orders.csv")

    lines = (tmp_path / "orders.csv").read_text(encoding="utf-8").splitlines()
    assert lines == [
        "order date,price,site,size,late,units,log price,part",
        f"2024-01-05,19999.99,north,S,true,3,{float(np.log(19999.99))!r},training",
        f"2024-02-29,0.1,south,L,false,,{float(np.log(0.1))!r},validation",
        ",,north,M,,12,,training",
        f"2024-12-31,250.0,,M,true,7,{float(np.log(250.0))!r},confirmation",
    ]
    assert float(lines[1].split(",")[6]) == np.log(19999.99)


def test_to_csv_writes_a_timestamp_to_the_second(tmp_path: Path) -> None:
    raw = pd.DataFrame({"shipped": ["2024-03-01 08:15:42", None]})
    cache.write_column_cache([raw], {"shipped": {"type": "timestamp"}}, tmp_path / "cache")
    (tmp_path / "run.json").write_text("{}", encoding="utf-8")
    clean_dataset.write_clean_dataset(
        tmp_path / "clean-ships-1", cache_folder=tmp_path / "cache", cached_columns=["shipped"],
        new_columns={}, part=pd.Series(["training", "validation"]), lineage={}, profile={},
        run_file=tmp_path / "run.json")
    eh.to_csv(tmp_path / "clean-ships-1", tmp_path / "ships.csv")
    assert (tmp_path / "ships.csv").read_text(encoding="utf-8").splitlines() == [
        "shipped,part", "2024-03-01 08:15:42,training", ",validation"]


def test_to_csv_writes_a_coordinate_as_a_number(tmp_path: Path) -> None:
    raw = pd.DataFrame({"store_lat": ["51.5", "0"], "store_lon": ["-0.125", "2.35"]})
    cache.write_column_cache([raw], {"store_lat": {"type": "latitude"},
                                     "store_lon": {"type": "longitude"}}, tmp_path / "cache")
    (tmp_path / "run.json").write_text("{}", encoding="utf-8")
    clean_dataset.write_clean_dataset(
        tmp_path / "clean-stores-1", cache_folder=tmp_path / "cache",
        cached_columns=["store_lat", "store_lon"], new_columns={},
        part=pd.Series(["training", "validation"]), lineage={}, profile={},
        run_file=tmp_path / "run.json")
    eh.to_csv(tmp_path / "clean-stores-1", tmp_path / "stores.csv")
    assert (tmp_path / "stores.csv").read_text(encoding="utf-8").splitlines() == [
        "store_lat,store_lon,part", "51.5,-0.125,training", ",2.35,validation"]


def test_to_csv_refuses_to_overwrite_a_file_or_to_read_a_folder_that_is_not_one(
        tmp_path: Path) -> None:
    folder = write_example(tmp_path)
    (tmp_path / "orders.csv").write_text("mine", encoding="utf-8")
    with pytest.raises(Refused, match="orders.csv already exists"):
        eh.to_csv(folder, tmp_path / "orders.csv")
    assert (tmp_path / "orders.csv").read_text(encoding="utf-8") == "mine"
    with pytest.raises(Refused, match="inside the Clean dataset"):
        eh.to_csv(folder, folder / "orders.csv")
    with pytest.raises(Refused, match="isn't a Clean dataset"):
        eh.to_csv(tmp_path / "cache-orders", tmp_path / "cache.csv")
    with pytest.raises(Refused, match="isn't a Clean dataset's folder"):
        eh.to_csv(tmp_path, tmp_path / "study.csv")


def test_a_derived_set_is_kept_row_for_row_beside_its_clean_dataset(tmp_path: Path) -> None:
    clean_folder = write_example(tmp_path)
    period = pd.Series(pd.Categorical(["quiet", "busy", "busy", "quiet"]))
    clean_dataset.write_derived_set(tmp_path / "periods-weekly-1", clean_folder,
                                    {"period": period}, lineage={"period": []})

    derived = clean_dataset.open_clean_dataset(tmp_path / "periods-weekly-1")
    assert derived["period"].tolist() == ["quiet", "busy", "busy", "quiet"]
    with pytest.raises(Refused, match="periods-weekly-1 already exists"):
        clean_dataset.write_derived_set(tmp_path / "periods-weekly-1", clean_folder,
                                        {"period": period}, lineage={})
    with pytest.raises(Refused, match="isn't a Clean dataset"):
        eh.to_csv(tmp_path / "periods-weekly-1", tmp_path / "periods.csv")


def test_a_derived_set_not_row_for_row_with_its_clean_dataset_is_refused(
        tmp_path: Path) -> None:
    clean_folder = write_example(tmp_path)
    with pytest.raises(Refused, match="5 rows, but the Clean dataset clean-orders-1 has 4"):
        clean_dataset.write_derived_set(tmp_path / "periods-weekly-1", clean_folder,
                                        {"period": pd.Series(["a"] * 5)}, lineage={})
    assert not (tmp_path / "periods-weekly-1").exists()


def test_a_new_column_of_whole_days_is_a_date_and_one_with_times_a_timestamp(
        tmp_path: Path) -> None:
    clean_folder = write_example(tmp_path)
    days = pd.Series(pd.to_datetime(["2024-01-01", "2024-01-02", None, "2024-01-04"]))
    times = pd.Series(pd.to_datetime(["2024-01-01 09:30", None, None, "2024-01-04 00:00"]))
    clean_dataset.write_derived_set(tmp_path / "dates-made-1", clean_folder,
                                    {"day": days, "time": times}, lineage={})
    index = json.loads((tmp_path / "dates-made-1" / "columns.json").read_text(
        encoding="utf-8"))
    assert [entry["type"] for entry in index["columns"]] == ["date", "timestamp"]


def test_saved_split_units_are_internal_and_absent_from_legacy_datasets(tmp_path: Path) -> None:
    old = write_example(tmp_path)
    assert clean_dataset.read_split_units(old, len(PART)) is None
    folder = tmp_path / "clean-orders-2"
    codes = np.array([7, 8, 7, 9], dtype=np.int64)
    clean_dataset.write_clean_dataset(
        folder, cache_folder=tmp_path / "cache-orders", cached_columns=KEPT,
        new_columns={}, part=PART, lineage={}, profile={}, run_file=tmp_path / "run.json",
        split_units=codes)
    saved = clean_dataset.read_split_units(folder, len(PART))
    np.testing.assert_array_equal(saved, codes)
    assert is_mapped(saved)
    assert list(clean_dataset.open_clean_dataset(folder)) == KEPT + ["part"]
    exported = tmp_path / "orders-with-units.csv"
    eh.to_csv(folder, exported)
    names = exported.read_text(encoding="utf-8").splitlines()[0].split(",")
    assert names == KEPT + ["part"]
    with pytest.raises(Refused, match="one Unit code per row"):
        clean_dataset.read_split_units(folder, len(PART) + 1)


def test_rows_in_parts_marks_the_eligible_rows_of_any_part_named() -> None:
    columns = {
        clean_dataset.PART_COLUMN: pd.Series(pd.Categorical(PART, clean_dataset.PARTS)),
        clean_dataset.LEFT_OUT_COLUMN: pd.Series([True, False, pd.NA, False], dtype="boolean"),
    }

    assert clean_dataset.rows_in_parts(columns, ["training"]).tolist() == [
        False, False, True, False]
    assert clean_dataset.rows_in_parts(columns, ["training", "confirmation"]).tolist() == [
        False, False, True, True]
    assert clean_dataset.rows_in_parts(columns, clean_dataset.PARTS).tolist() == [
        False, True, True, True]


def test_read_profile_reads_the_profile_saved_with_a_clean_dataset(tmp_path: Path) -> None:
    folder = write_example(tmp_path)

    assert clean_dataset.read_profile(folder) == {"rows": 4}


def test_only_clean_dataset_reads_rows_in_parts_and_the_profile() -> None:
    """Which parts' rows a step reads, and `profile.json`, are each read in one place:
    no other Toolbox file joins `eligible_part_rows` over parts, and only `paths` names
    `profile.json`."""
    found = []
    for name, tree in toolbox_trees():
        if name == "clean_dataset.py":
            continue
        for node in ast.walk(tree):
            joins_parts = (isinstance(node, ast.Attribute) and node.attr == "reduce"
                           and isinstance(node.value, ast.Attribute)
                           and node.value.attr == "logical_or")
            joins_parts |= (isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr)
                            and all(isinstance(side, ast.Call)
                                    and getattr(side.func, "id", "") == "eligible_part_rows"
                                    for side in (node.left, node.right)))
            if joins_parts:
                found.append((name, node.lineno, "rows in parts"))
        # paths.py names the file, as it names every fixed name a Study holds.
        found += [(name, node.lineno, "profile.json") for node in code_strings_of(tree)
                  if "profile.json" in node.value and name != "paths.py"]

    assert found == []


@pytest.mark.parametrize("module", ["steps_effects.py", "report_explore_shared.py",
                                    "report_explore_drift.py"])
def test_the_split_s_part_names_come_from_the_clean_dataset(module: str) -> None:
    # A module that names the Split's parts takes them from clean_dataset, never writing
    # "training", "validation" or "confirmation" as its own constant or list of parts.
    tree = dict(toolbox_trees())[module]
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and node in tree.body:
            values = [node.value]
        elif isinstance(node, (ast.Tuple, ast.List)):
            values = node.elts
        else:
            continue
        found += [(module, value.lineno) for value in values
                  if isinstance(value, ast.Constant) and value.value in clean_dataset.PARTS]
    assert found == []


# --- A Unit key read as numbers ------------------------------------------------------------


def unit_key_study(study: Path, table: pd.DataFrame, types: dict[str, dict[str, object]],
                   *, part: pd.Series, target: str, key: str = "unit"
                   ) -> tuple[Path, dict[str, object]]:
    """A Clean dataset of the Raw data strings `table` in `study`, its Split `part`, and the
    Target profile explore opens its model columns with, `key` its Unit key."""
    name = "clean-units-1"
    cache.write_column_cache([table], types, study / "cache-units")
    run_file = study / "run.json"
    run_file.write_text('{"objective": "why orders run late"}', encoding="utf-8")
    clean_dataset.write_clean_dataset(
        study / name, cache_folder=study / "cache-units", cached_columns=list(table),
        new_columns={}, part=part, lineage={}, profile={"rows": len(table)},
        run_file=run_file)
    profile = {"dataset": name, "target": target, "unit_key": key, "derived_sets": [],
               "top_levels": {}}
    return study / name, profile


def keyed_orders(rows: int = 600, seed: int = 4) -> pd.DataFrame:
    """Orders as Raw data strings, each of 60 Units named "u<number>", so the order the rows
    first name the Units (their codes) differs from the sorted order of their text, every
    13th row's Unit missing; a number Target and two Predictors."""
    rng = np.random.default_rng(seed)
    units = rng.permutation(np.resize(np.arange(60), rows))
    x = rng.normal(size=rows)
    target = 3 + 2 * x + rng.normal(size=rows)
    key = np.array([f"u{number}" for number in units], dtype=object)
    key[::13] = None
    return pd.DataFrame({"unit": key, "x": [f"{value:.4f}" for value in x],
                         "site": rng.choice(["north", "south"], rows),
                         "target": [f"{value:.4f}" for value in target]})


KEYED_TYPES = {"unit": {"type": "identifier"}, "x": {"type": "numeric"},
               "site": {"type": "categorical"}, "target": {"type": "numeric"}}


def keyed_part(rows: int = 600) -> pd.Series:
    """Every row's part, in turn."""
    return pd.Series(np.resize(["training", "validation", "confirmation"], rows))


def text_ranks_of(levels: list[str]) -> np.ndarray:
    """Each level's rank among the levels sorted as text."""
    ranks = np.empty(len(levels), dtype=np.int64)
    ranks[np.argsort(np.array(levels, dtype=object), kind="stable")] = np.arange(len(levels))
    return ranks


def test_a_unit_key_s_codes_are_read_as_stored_mapped_and_minus_one_where_missing(
        tmp_path: Path) -> None:
    table = keyed_orders()
    folder, _ = unit_key_study(tmp_path, table, KEYED_TYPES, part=keyed_part(),
                               target="target")
    key = clean_dataset.read_unit_key(folder, "unit")
    stored = cache.cached_column(folder, "unit")
    assert is_mapped(key.codes)
    assert key.codes.dtype == stored.dtype
    np.testing.assert_array_equal(key.codes, stored)
    np.testing.assert_array_equal(key.codes < 0, table["unit"].isna().to_numpy())


def test_a_unit_key_s_levels_match_its_codes_for_joins_across_datasets(
        tmp_path: Path) -> None:
    folder = write_example(tmp_path)
    codes, levels = clean_dataset.read_unit_key_levels(folder, "size")
    assert is_mapped(codes)
    assert levels.tolist() == ["S", "M", "L"]
    assert codes.tolist() == [0, 2, 1, 1]
    codes, levels = clean_dataset.read_unit_key_levels(folder, "units")
    assert levels.tolist() == [3.0, 12.0, 7.0]
    assert codes.tolist() == [0, -1, 1, 2]
    codes, levels = clean_dataset.read_unit_key_levels(folder, "late")
    assert levels.tolist() == [False, True]
    assert codes.tolist() == [1, 0, -1, 1]


def test_a_unit_key_s_text_ranks_number_its_levels_in_sorted_text_order(
        tmp_path: Path) -> None:
    table = keyed_orders()
    folder, _ = unit_key_study(tmp_path, table, KEYED_TYPES, part=keyed_part(),
                               target="target")
    key = clean_dataset.read_unit_key(folder, "unit")
    levels = cache.read_levels(folder, "unit")
    assert key.text_ranks.dtype.kind in "iu"
    np.testing.assert_array_equal(key.text_ranks, text_ranks_of(levels))
    # Numbering the present rows by their text ranks numbers them as their text does.
    present = key.codes >= 0
    text = table["unit"].to_numpy()[present]
    np.testing.assert_array_equal(
        intervals.unit_codes_of(key.text_ranks[key.codes[present]]),
        intervals.unit_codes_of(text))


def test_a_unit_key_read_at_some_rows_sorts_as_its_text_there(tmp_path: Path) -> None:
    table = keyed_orders()
    folder, _ = unit_key_study(tmp_path, table, KEYED_TYPES, part=keyed_part(),
                               target="target")
    positions = np.arange(1, len(table), 2)
    numbers = clean_dataset.unit_key_text_ranks_of(folder, "unit", positions).to_numpy()
    text = table["unit"].to_numpy()[positions]
    missing = table["unit"].isna().to_numpy()[positions]
    np.testing.assert_array_equal(np.isnan(numbers), missing)
    np.testing.assert_array_equal(intervals.unit_codes_of(numbers[~missing]),
                                  intervals.unit_codes_of(text[~missing]))


def test_a_unit_key_s_numbers_keep_none_of_its_text(tmp_path: Path) -> None:
    # A key of one distinct text a row, as an order number is: its numbers hold a few bytes a
    # Unit, where the key opened as a Categorical keeps every text and an Index over them.
    rows = 20_000
    table = pd.DataFrame({"order_id": [f"order-{number:08d}" for number in range(rows)]})
    folder, _ = unit_key_study(tmp_path, table, {"order_id": {"type": "identifier"}},
                               part=keyed_part(rows), target="order_id", key="order_id")
    tracemalloc.start()
    try:
        key = clean_dataset.read_unit_key(folder, "order_id")
        kept = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()
    assert len(key.text_ranks) == rows
    assert kept < 16 * rows
