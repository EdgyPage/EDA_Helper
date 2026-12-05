"""The example Study's Raw data, `eda_helper/example.py` (build ticket 22): what
`write_example_raw_data` writes, read back by the standard library as the user's Raw data is
(`read.py` isn't written yet). `example_study` itself, which makes the Study through
`new_study`, is tested end to end by ticket 32."""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import example


@pytest.fixture(scope="module")
def raw_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """One example's Raw data, written once for the module's tests."""
    folder = tmp_path_factory.mktemp("raw")
    example.write_example_raw_data(folder)
    return folder


def test_the_same_seed_writes_the_same_files_and_another_seed_does_not(tmp_path: Path) -> None:
    first, second, other = tmp_path / "first", tmp_path / "second", tmp_path / "other"
    for folder in (first, second, other):
        folder.mkdir()
    example.write_example_raw_data(first, seed=7)
    example.write_example_raw_data(second, seed=7)
    example.write_example_raw_data(other, seed=8)
    names = sorted(path.name for path in first.iterdir())
    assert names == sorted(path.name for path in second.iterdir())
    for name in names:
        assert (first / name).read_bytes() == (second / name).read_bytes()
    assert (first / "orders.zip").read_bytes() != (other / "orders.zip").read_bytes()


# What the example's Raw data must stay within: the README promises a quick start, and the
# work computer works in about 1 GB.
MOST_RAW_DATA_BYTES = 3_000_000
FEWEST_ORDERS = 45_000
MOST_ORDERS = 55_000


def rows_of_csv(text: str) -> list[list[str]]:
    """Each row of a CSV file's text, header first, every value as written."""
    return list(csv.reader(io.StringIO(text)))


def columns_of(rows: list[list[str]]) -> dict[str, list[str]]:
    """Each column of a CSV file's rows, header first, by its name."""
    header, values = rows[0], rows[1:]
    return {name: [row[index] for row in values] for index, name in enumerate(header)}


def csv_texts_of_zip(path: Path) -> list[str]:
    """The text of each CSV member of the zip at `path`, in its order."""
    with zipfile.ZipFile(path) as archive:
        return [archive.read(name).decode("utf-8") for name in archive.namelist()]


def joined_rows(texts: list[str]) -> list[list[str]]:
    """The rows of several CSV files' texts, one after another, with the first header only;
    every file must have the same header."""
    first = rows_of_csv(texts[0])
    rows = list(first)
    for text in texts[1:]:
        more = rows_of_csv(text)
        assert more[0] == first[0]
        rows += more[1:]
    return rows


@pytest.fixture(scope="module")
def orders(raw_folder: Path) -> dict[str, list[str]]:
    """The example's orders, every value as written, by column."""
    return columns_of(joined_rows(csv_texts_of_zip(raw_folder / "orders.zip")))


@pytest.fixture(scope="module")
def staffing(raw_folder: Path) -> dict[str, list[str]]:
    """The example's staffing, every value as written, by column."""
    paths = sorted(raw_folder.glob("staffing-*.csv"))
    return columns_of(joined_rows([path.read_text(encoding="utf-8") for path in paths]))


def test_orders_are_a_zip_of_csv_members_and_staffing_is_csv_files(raw_folder: Path) -> None:
    names = sorted(path.name for path in raw_folder.iterdir())
    assert names == ["orders.zip", "staffing-1.csv", "staffing-2.csv"]
    with zipfile.ZipFile(raw_folder / "orders.zip") as archive:
        members = archive.namelist()
    assert members == [f"orders-{number}.csv" for number in range(1, len(members) + 1)]
    assert len(members) >= 2


def test_the_raw_data_stays_within_its_stated_size(raw_folder: Path,
                                                   orders: dict[str, list[str]]) -> None:
    assert FEWEST_ORDERS <= len(orders["order_id"]) <= MOST_ORDERS
    written = sum(path.stat().st_size for path in raw_folder.iterdir())
    assert written <= MOST_RAW_DATA_BYTES


def test_orders_cover_two_whole_dated_years(orders: dict[str, list[str]]) -> None:
    days = sorted(set(orders["order_date"]))
    assert days[0] == "2024-01-01"
    assert days[-1] == "2025-12-31"
    assert len(days) == 366 + 365


def number_of(text: str) -> float | None:
    """`text` as a number, or None where it doesn't read as one."""
    try:
        return float(text)
    except ValueError:
        return None


def money_of(text: str) -> float | None:
    """A currency string such as "$1,234.56" as a number, or None where it isn't one."""
    if not text.startswith("$"):
        return None
    return number_of(text[1:].replace(",", ""))


def test_order_value_is_written_as_currency_with_dollar_signs_and_commas(
        orders: dict[str, list[str]]) -> None:
    written = [value for value in orders["order_value"] if value not in ("NULL", "")]
    assert all(money_of(value) is not None for value in written)
    assert any("," in value for value in written)
    assert all(number_of(value) is None for value in written)


def test_null_and_empty_mark_missing_values_in_several_columns(
        orders: dict[str, list[str]]) -> None:
    for marker in ("NULL", ""):
        marked = [name for name, values in orders.items() if marker in values]
        assert len(marked) >= 2, marker


def test_n_a_alone_keeps_late_from_reading_as_yes_or_no(orders: dict[str, list[str]]) -> None:
    assert set(orders["late"]) == {"yes", "no", "N/A", "NULL"}
    share = orders["late"].count("N/A") / len(orders["late"])
    assert 0.005 <= share <= 0.05


def test_a_few_distances_fail_to_read_as_numbers_none_of_them_a_marker(
        orders: dict[str, list[str]]) -> None:
    written = [value for value in orders["distance_km"] if value not in ("NULL", "")]
    failures = [value for value in written if number_of(value) is None]
    # Few enough that a number type is still proposed (99% of values read), so each failure
    # is listed; varied enough that none alone looks like a missing marker.
    assert 0.001 <= len(failures) / len(written) < 0.01
    assert len(set(failures)) >= 4
    assert max(failures.count(value) for value in set(failures)) < len(failures) / 2


def test_billing_date_reads_as_day_first_or_month_first_on_every_row(
        orders: dict[str, list[str]]) -> None:
    for value in set(orders["billing_date"]):
        first, second, year = value.split("/")
        assert len(year) == 4
        assert 1 <= int(first) <= 12
        assert 1 <= int(second) <= 12


def test_priority_is_an_ordinal_of_low_medium_and_high(orders: dict[str, list[str]]) -> None:
    assert set(orders["priority"]) == {"Low", "Medium", "High"}


def test_supplier_is_a_category_of_more_than_fifty_levels(
        orders: dict[str, list[str]]) -> None:
    levels = set(orders["supplier"])
    assert 50 < len(levels) < len(orders["supplier"]) / 100


def test_order_id_names_each_order_once_so_it_can_be_the_unit_key(
        orders: dict[str, list[str]]) -> None:
    assert len(set(orders["order_id"])) == len(orders["order_id"])
    assert all(value.startswith("ORD-") for value in orders["order_id"])


def test_currency_is_the_same_on_every_row(orders: dict[str, list[str]]) -> None:
    assert set(orders["currency"]) == {"USD"}


BUSY_MONTHS = ("06", "07", "08", "11", "12")
QUIET_MONTHS = ("01", "02")
LEAD_SITE = "harbour"


def readable_orders(orders: dict[str, list[str]]) -> pd.DataFrame:
    """The orders whose numbers and late all read, typed: the rows a model of the example
    would use."""
    table = pd.DataFrame({
        "order_id": orders["order_id"],
        "date": pd.to_datetime(pd.Series(orders["order_date"])),
        "site": orders["site"],
        "channel": orders["channel"],
        "priority": orders["priority"],
        "items": [number_of(value) for value in orders["items"]],
        "distance_km": [number_of(value) for value in orders["distance_km"]],
        "travel_minutes": [number_of(value) for value in orders["travel_minutes"]],
        "fuel_cost": [number_of(value) for value in orders["fuel_cost"]],
        "order_value": [money_of(value) for value in orders["order_value"]],
        "late": pd.Series(orders["late"]).map({"yes": 1.0, "no": 0.0}),
    })
    return table.dropna().reset_index(drop=True)


@pytest.fixture(scope="module")
def typed_orders(orders: dict[str, list[str]]) -> pd.DataFrame:
    """The readable orders, typed, as `readable_orders` makes them."""
    return readable_orders(orders)


def months_of(table: pd.DataFrame, months: tuple[str, ...]) -> pd.DataFrame:
    """The rows of `table` in any of `months`, written "01" to "12"."""
    return table[table["date"].dt.strftime("%m").isin(months)]


def test_order_value_is_positive_and_skewed_to_the_right(typed_orders: pd.DataFrame) -> None:
    value = typed_orders["order_value"]
    assert (value > 0).all()
    assert value.mean() > 1.1 * value.median()
    assert value.skew() > 1


def test_orders_and_their_value_rise_and_fall_month_to_month(
        typed_orders: pd.DataFrame) -> None:
    busy, quiet = months_of(typed_orders, BUSY_MONTHS), months_of(typed_orders, QUIET_MONTHS)
    assert busy["order_value"].median() > 1.5 * quiet["order_value"].median()
    busy_per_day = len(busy) / busy["date"].nunique()
    quiet_per_day = len(quiet) / quiet["date"].nunique()
    assert busy_per_day > 1.5 * quiet_per_day


def test_the_day_of_the_week_matters_to_order_value_in_busy_months_only(
        typed_orders: pd.DataFrame) -> None:
    def saturday_over_monday(table: pd.DataFrame) -> float:
        median = table.groupby(table["date"].dt.day_of_week)["order_value"].median()
        return median[5] / median[0]

    assert saturday_over_monday(months_of(typed_orders, BUSY_MONTHS)) > 1.25
    assert saturday_over_monday(months_of(typed_orders, QUIET_MONTHS)) < 1.1


def test_late_is_a_yes_or_no_target_more_often_yes_in_busy_months(
        typed_orders: pd.DataFrame) -> None:
    busy, quiet = months_of(typed_orders, BUSY_MONTHS), months_of(typed_orders, QUIET_MONTHS)
    assert 0.05 < typed_orders["late"].mean() < 0.4
    assert busy["late"].mean() > quiet["late"].mean() + 0.05


def test_the_day_of_the_week_matters_to_late_in_busy_months_only(
        typed_orders: pd.DataFrame) -> None:
    def saturday_less_monday(table: pd.DataFrame) -> float:
        share_late = table.groupby(table["date"].dt.day_of_week)["late"].mean()
        return share_late[5] - share_late[0]

    assert saturday_less_monday(months_of(typed_orders, BUSY_MONTHS)) > 0.1
    assert abs(saturday_less_monday(months_of(typed_orders, QUIET_MONTHS))) < 0.05


def test_sites_and_channels_make_segments_large_enough_to_rank(
        orders: dict[str, list[str]]) -> None:
    sites = pd.Series(orders["site"]).value_counts()
    assert len(sites) >= 5
    assert sites.min() >= 4_000
    channels = pd.Series(orders["channel"])
    shares = channels[channels != ""].value_counts(normalize=True)
    assert len(shares) == 3
    assert shares.min() > 0.1


def residual_spread_by_site(table: pd.DataFrame) -> pd.Series:
    """The spread (standard deviation) of each site's errors when the log of order value is
    fitted by least squares on every column the orders hold that could explain it."""
    explaining = pd.get_dummies(
        table[["site", "channel", "priority"]].assign(
            month=table["date"].dt.month.astype(str),
            weekday=table["date"].dt.day_of_week.astype(str)),
        drop_first=True, dtype=float)
    explaining["log_items"] = np.log(table["items"])
    explaining["distance_km"] = table["distance_km"]
    explaining["constant"] = 1.0
    target = np.log(table["order_value"].to_numpy())
    coefficients = np.linalg.lstsq(explaining.to_numpy(), target, rcond=None)[0]
    errors = target - explaining.to_numpy() @ coefficients
    return pd.Series(errors).groupby(table["site"].to_numpy()).std()


def test_one_site_s_order_values_are_hit_by_something_no_column_holds(
        typed_orders: pd.DataFrame) -> None:
    for year in (2024, 2025):
        spread = residual_spread_by_site(typed_orders[typed_orders["date"].dt.year == year])
        others = spread.drop(LEAD_SITE)
        assert spread[LEAD_SITE] > 1.8 * others.max(), year


def variance_inflation_of(table: pd.DataFrame, column: str, others: list[str]) -> float:
    """How much `column`'s variance is inflated by the `others` explaining it: 1 / (1 - R²)
    of a least-squares fit of `column` on them."""
    explaining = np.column_stack([table[others].to_numpy(), np.ones(len(table))])
    target = table[column].to_numpy()
    coefficients = np.linalg.lstsq(explaining, target, rcond=None)[0]
    errors = target - explaining @ coefficients
    r_squared = 1 - errors.var() / target.var()
    return 1 / (1 - r_squared)


def test_distance_travel_time_and_fuel_cost_are_collinear(typed_orders: pd.DataFrame) -> None:
    columns = ["distance_km", "travel_minutes", "fuel_cost"]
    for column in columns:
        others = [other for other in columns if other != column]
        assert variance_inflation_of(typed_orders, column, others) > 10, column


def test_staffing_names_each_order_once_with_its_own_site_and_day(
        staffing: dict[str, list[str]], orders: dict[str, list[str]]) -> None:
    # Keyed by the Unit key, so an effects run joins each order to its own site's staff, not
    # to whichever site's row a day-only join would take.
    assert list(staffing) == ["order_id", "date", "site", "staff_scheduled", "staff_absent"]
    assert staffing["order_id"] == orders["order_id"]
    assert staffing["date"] == orders["order_date"]
    assert staffing["site"] == orders["site"]


def test_staffing_gives_every_order_of_a_site_and_day_the_same_staff(
        staffing: dict[str, list[str]]) -> None:
    rows = pd.DataFrame(staffing)
    per_site_day = rows.groupby(["date", "site"])[["staff_scheduled", "staff_absent"]].nunique()
    assert (per_site_day == 1).all().all()
    assert rows["staff_absent"].eq("NULL").any()


@pytest.fixture(scope="module")
def typed_staffing(staffing: dict[str, list[str]]) -> pd.DataFrame:
    """The staffing rows whose numbers read, typed, with the staff on shift each order's day
    (at least one)."""
    table = pd.DataFrame({
        "order_id": staffing["order_id"],
        "date": pd.to_datetime(pd.Series(staffing["date"])),
        "site": staffing["site"],
        "staff_scheduled": [number_of(value) for value in staffing["staff_scheduled"]],
        "staff_absent": [number_of(value) for value in staffing["staff_absent"]],
    }).dropna()
    on_shift = (table["staff_scheduled"] - table["staff_absent"]).clip(lower=1)
    return table.assign(on_shift=on_shift)


def test_the_staffing_plan_steps_up_in_the_same_spans_each_year(
        typed_staffing: pd.DataFrame) -> None:
    week = typed_staffing["date"].dt.isocalendar().week
    for year in (2024, 2025):
        in_year = typed_staffing["date"].dt.year == year
        summer = typed_staffing[in_year & week.between(24, 34)]["staff_scheduled"].mean()
        spring = typed_staffing[in_year & week.between(3, 19)]["staff_scheduled"].mean()
        assert summer > 1.2 * spring, year


@pytest.fixture(scope="module")
def orders_with_load(typed_orders: pd.DataFrame, typed_staffing: pd.DataFrame) -> pd.DataFrame:
    """The readable orders joined to their staffing by `order_id`, the Unit key, as an
    effects run joins them, with `load`: the day's orders per person on shift."""
    per_day = typed_orders.groupby(["date", "site"]).size().rename("day_orders").reset_index()
    joined = typed_orders.merge(per_day, on=["date", "site"]).merge(
        typed_staffing[["order_id", "on_shift"]], on="order_id")
    return joined.assign(load=joined["day_orders"] / joined["on_shift"])


def test_orders_are_late_more_often_where_each_person_on_shift_has_more_orders(
        orders_with_load: pd.DataFrame) -> None:
    load = orders_with_load["load"]
    heavy = orders_with_load[load > load.quantile(0.75)]
    light = orders_with_load[load < load.quantile(0.25)]
    assert heavy["late"].mean() > light["late"].mean() + 0.05


def late_overdispersion_by_site(table: pd.DataFrame) -> pd.Series:
    """For each site, how much more its daily count of late orders strays from a fit than
    chance alone would make it: the variance of each day's summed errors over the variance a
    yes/no draw at the fitted chances would give. Near 1 where every column the data holds
    explains the site's lateness. The fit is least squares of late on every column that
    could explain it, the day's load included."""
    explaining = pd.get_dummies(
        table[["site", "channel", "priority"]].assign(
            month=table["date"].dt.month.astype(str),
            weekday=table["date"].dt.day_of_week.astype(str)),
        drop_first=True, dtype=float)
    explaining[["distance_km", "load"]] = table[["distance_km", "load"]]
    explaining["constant"] = 1.0
    late = table["late"].to_numpy()
    coefficients = np.linalg.lstsq(explaining.to_numpy(), late, rcond=None)[0]
    chance = np.clip(explaining.to_numpy() @ coefficients, 0.01, 0.99)
    per_day = pd.DataFrame({"site": table["site"].to_numpy(), "date": table["date"].to_numpy(),
                            "error": late - chance, "chance_variance": chance * (1 - chance)})
    days = per_day.groupby(["site", "date"]).sum()
    by_site = days.groupby(level="site")
    return by_site["error"].var() / by_site["chance_variance"].mean()


def test_one_site_s_lateness_is_hit_by_something_no_column_holds(
        orders_with_load: pd.DataFrame) -> None:
    for year in (2024, 2025):
        in_year = orders_with_load[orders_with_load["date"].dt.year == year]
        overdispersion = late_overdispersion_by_site(in_year)
        others = overdispersion.drop(LEAD_SITE)
        assert overdispersion[LEAD_SITE] > 2 * others.max(), year
