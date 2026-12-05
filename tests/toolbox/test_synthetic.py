"""The synthetic data the build's tests share, `tests/toolbox/synthetic.py`: read-only after
build ticket 01, so what each generator promises is held here."""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

import pandas as pd

import synthetic


def rows_of_csv(text: str) -> list[list[str]]:
    """Each row of a CSV file's text, header first, every value as written."""
    return list(csv.reader(io.StringIO(text)))


def test_the_table_is_one_row_per_day_per_site_over_two_whole_years() -> None:
    table = synthetic.seasonal_daily_table()
    assert list(table.columns) == ["order_date", "site", "unit_id", "staff", "revenue",
                                   "late"]
    assert table["order_date"].min() == pd.Timestamp("2024-01-01")
    assert table["order_date"].max() == pd.Timestamp("2025-12-31")
    assert len(table) == (366 + 365) * len(synthetic.SITES)
    assert sorted(table["site"].unique()) == sorted(synthetic.SITES)


def test_the_unit_key_repeats_so_a_unit_can_be_kept_in_one_part() -> None:
    table = synthetic.seasonal_daily_table()
    assert 1 < table["unit_id"].nunique() <= 200
    assert table["unit_id"].str.fullmatch(r"U\d{4}").all()


def test_revenue_is_positive_and_skewed_and_late_is_yes_or_no() -> None:
    table = synthetic.seasonal_daily_table()
    assert (table["revenue"] > 0).all()
    assert table["revenue"].mean() > table["revenue"].median()
    assert table["revenue"].skew() > 1
    assert set(table["late"]) == {True, False}


def test_revenue_is_seasonal_by_month_and_by_day_of_week() -> None:
    table = synthetic.seasonal_daily_table()
    by_month = table.groupby(table["order_date"].dt.month)["revenue"].median()
    by_weekday = table.groupby(table["order_date"].dt.day_of_week)["revenue"].median()
    assert by_month.max() / by_month.min() > 1.5
    assert by_weekday.max() / by_weekday.min() > 1.2


def test_the_same_seed_gives_the_same_table_and_another_seed_another() -> None:
    assert synthetic.seasonal_daily_table(seed=3).equals(synthetic.seasonal_daily_table(seed=3))
    assert not synthetic.seasonal_daily_table(seed=3).equals(
        synthetic.seasonal_daily_table(seed=4))


def test_raw_data_is_every_value_a_string_with_null_empty_and_na_markers() -> None:
    raw = synthetic.raw_strings(synthetic.seasonal_daily_table())
    assert all(isinstance(value, str) for value in raw.to_numpy().ravel())
    assert raw.loc[0, "order_date"] == "2024-01-01"
    values = raw[["staff", "revenue", "late"]].to_numpy().ravel().tolist()
    for marker in synthetic.MISSING_MARKERS:
        assert values.count(marker) > 0, marker
    assert raw["order_date"].isin(synthetic.MISSING_MARKERS).sum() == 0
    assert set(raw["late"]) - set(synthetic.MISSING_MARKERS) == {"yes", "no"}


def test_csv_chunks_hold_every_row_once_in_order_each_with_its_header(tmp_path: Path) -> None:
    raw = synthetic.raw_strings(synthetic.seasonal_daily_table())
    paths = synthetic.write_csv_chunks(raw, tmp_path, rows_per_chunk=500)
    assert [path.name for path in paths] == ["orders-1.csv", "orders-2.csv", "orders-3.csv",
                                             "orders-4.csv", "orders-5.csv"]
    rows = []
    for path in paths:
        header, *chunk = rows_of_csv(path.read_text(encoding="utf-8"))
        assert header == list(raw.columns)
        rows += chunk
    assert rows == raw.to_numpy().tolist()


def test_a_zip_holds_one_csv_member_per_chunk_with_every_row(tmp_path: Path) -> None:
    raw = synthetic.raw_strings(synthetic.seasonal_daily_table())
    path = synthetic.write_zip_of_csvs(raw, tmp_path / "orders.zip", rows_per_member=1000)
    rows = []
    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == ["orders-1.csv", "orders-2.csv", "orders-3.csv"]
        for name in archive.namelist():
            header, *chunk = rows_of_csv(archive.read(name).decode("utf-8"))
            assert header == list(raw.columns)
            rows += chunk
    assert rows == raw.to_numpy().tolist()
