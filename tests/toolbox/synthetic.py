"""Small synthetic data the build's tests share, generated and seeded, never real data.

- `seasonal_daily_table`: one row per day per site over two whole years, with a Grouping
  column (`site`), a Unit key (`unit_id`, each Unit seen many times), a number (`staff`), a
  skewed positive measure (`revenue`, seasonal by month and by day of week) and a yes/no
  column (`late`).
- `raw_strings`: that table as Raw data, every value a string, with `NULL`, empty and `N/A`
  markers in the measured columns.
- `write_csv_chunks` and `write_zip_of_csvs`: Raw data written as the user's own script
  writes it, in chunks: CSV files, or one zip of CSV members, each with its header.

Read-only after build ticket 01, since every ticket's tests read it: a test that needs other
data makes it in its own file. tests/toolbox/test_synthetic.py holds what each promises.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

FIRST_DAY = "2024-01-01"
SITES = ("north", "south", "east")
# The markers Raw data uses for a missing value, in the turn raw_strings uses them.
MISSING_MARKERS = ("NULL", "", "N/A")
# How much busier each month is than a quiet one, January to December: a seasonal business,
# busy in summer and before the year's end.
MONTH_FACTORS = (0.8, 0.8, 0.9, 1.0, 1.1, 1.4, 1.6, 1.5, 1.1, 1.0, 1.3, 1.6)
# How much busier each day of the week is, Monday to Sunday.
WEEKDAY_FACTORS = (1.0, 1.0, 1.0, 1.05, 1.15, 1.4, 1.3)
SITE_FACTORS = {"north": 1.0, "south": 1.25, "east": 0.85}
# The share of the measured columns' values raw_strings replaces with a missing marker.
MARKED_SHARE = 0.02


def seasonal_daily_table(seed: int = 0, units: int = 200) -> pd.DataFrame:
    """One row per day per site from 2024-01-01 to 2025-12-31, seeded by `seed`.

    `order_date` is the day; `site` is the Grouping column; `unit_id`, such as "U0042", is the
    Unit key, drawn from `units` Units so each is seen many times; `staff` is a whole number;
    `revenue` is positive and right-skewed (log-normal), higher in busy months, at weekends
    and at the south site; `late` is True or False, more often True when busy.
    """
    rng = np.random.default_rng(seed)
    days = pd.date_range(FIRST_DAY, "2025-12-31", freq="D")
    order_date = np.repeat(days, len(SITES))
    site = np.tile(SITES, len(days))
    busy = (np.array(MONTH_FACTORS)[order_date.month - 1]
            * np.array(WEEKDAY_FACTORS)[order_date.day_of_week])
    site_factor = np.array([SITE_FACTORS[name] for name in site])
    revenue = 80 * busy * site_factor * rng.lognormal(mean=0, sigma=0.6, size=len(site))
    staff = rng.poisson(8 * busy) + 1
    late = rng.random(len(site)) < 0.1 + 0.15 * (busy - 0.8)
    unit_numbers = rng.integers(1, units + 1, size=len(site))
    return pd.DataFrame({
        "order_date": order_date,
        "site": site,
        "unit_id": [f"U{number:04d}" for number in unit_numbers],
        "staff": staff,
        "revenue": revenue.round(2),
        "late": late,
    })


def raw_strings(table: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    """`table` (as `seasonal_daily_table` makes it) as Raw data: every value a string, dates
    written as 2024-01-31, revenue with two decimals, `late` as "yes" or "no"; then a seeded
    share of the `staff`, `revenue` and `late` values replaced by the missing markers `NULL`,
    empty and `N/A`, in turn."""
    raw = pd.DataFrame({
        "order_date": table["order_date"].dt.strftime("%Y-%m-%d"),
        "site": table["site"].astype(str),
        "unit_id": table["unit_id"].astype(str),
        "staff": table["staff"].astype(str),
        "revenue": [f"{value:.2f}" for value in table["revenue"]],
        "late": np.where(table["late"], "yes", "no"),
    }, dtype=object)
    rng = np.random.default_rng(seed)
    marked = 0
    for column in ("staff", "revenue", "late"):
        rows = np.flatnonzero(rng.random(len(raw)) < MARKED_SHARE)
        for row in rows:
            marker = MISSING_MARKERS[marked % len(MISSING_MARKERS)]
            raw.iloc[row, raw.columns.get_loc(column)] = marker
            marked += 1
    return raw


def write_csv_chunks(raw: pd.DataFrame, folder: Path, rows_per_chunk: int,
                     stem: str = "orders") -> list[Path]:
    """Write `raw` into `folder` as CSV files of `rows_per_chunk` rows each, in order, each
    with its header, named `orders-1.csv`, `orders-2.csv` and so on; return their paths."""
    paths = []
    for name, text in _csv_chunks(raw, rows_per_chunk, stem):
        path = folder / name
        path.write_text(text, encoding="utf-8")
        paths.append(path)
    return paths


def write_zip_of_csvs(raw: pd.DataFrame, path: Path, rows_per_member: int,
                      stem: str = "orders") -> Path:
    """Write `raw` as one zip at `path` holding CSV members of `rows_per_member` rows each, in
    order, each with its header, named `orders-1.csv`, `orders-2.csv` and so on; return
    `path`."""
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, text in _csv_chunks(raw, rows_per_member, stem):
            archive.writestr(name, text)
    return path


def _csv_chunks(raw: pd.DataFrame, rows_per_chunk: int, stem: str) -> list[tuple[str, str]]:
    """`raw` cut into chunks of `rows_per_chunk` rows, in order, each as its file name
    (`orders-1.csv`, `orders-2.csv` and so on) and the text of a CSV file, header first,
    every value as it is written."""
    chunks = []
    for number, start in enumerate(range(0, len(raw), rows_per_chunk), start=1):
        rows = raw.iloc[start:start + rows_per_chunk]
        chunks.append((f"{stem}-{number}.csv", rows.to_csv(index=False, lineterminator="\n")))
    return chunks
