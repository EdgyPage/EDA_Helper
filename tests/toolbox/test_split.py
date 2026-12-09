"""The Split, `eda_helper/split.py`: the shape `auto` picks, whole weeks and whole Units, the
buffers and their cost, the floors, the redraw rule and its count, the merges of small strata,
the match checks, the weights, a forward Split extended by a new year, each group of exact
duplicate rows kept in one part, and that no Target is ever read; on synthetic panels this file
makes."""

from __future__ import annotations

import dataclasses
import time
import tracemalloc
from collections.abc import Iterator, Mapping
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from eda_helper import split as split_module
from eda_helper.refusals import Refused
from eda_helper.run_file import starting_run_file
from eda_helper.text import number_text
from synthetic import seasonal_daily_table

SITES = ("north", "south", "east")
SITE_SHARES = (0.5, 0.3, 0.2)
CHECKS = ["staff", "weight"]
DAY = np.timedelta64(1, "D")


def orders_panel(first_day: str, last_day: str, seed: int = 0, orders_per_day: int = 12,
                 small_site_orders_per_day: float = 0.0) -> dict[str, pd.Series]:
    """A Clean dataset's columns, as `open_clean_dataset` gives them: one to three rows per
    order (the Unit, `order_id`), its rows within two days of the order's first date, every
    day from `first_day` to `last_day`; `site` the Grouping column; `staff` and `weight`
    numbers; `revenue` the Target. A fourth site, "west", gets `small_site_orders_per_day`."""
    rng = np.random.default_rng(seed)
    days = pd.date_range(first_day, last_day, freq="D").to_numpy().astype("datetime64[D]")
    order_days = np.repeat(days, orders_per_day)
    sites = rng.choice(SITES, p=SITE_SHARES, size=len(order_days))
    if small_site_orders_per_day > 0:
        west_count = int(len(days) * small_site_orders_per_day)
        order_days = np.concatenate([order_days, np.sort(rng.choice(days, west_count))])
        sites = np.concatenate([sites, np.full(west_count, "west")])
    lines = rng.integers(1, 4, size=len(order_days))
    order_of_row = np.repeat(np.arange(len(order_days)), lines)
    first_line = np.r_[True, order_of_row[1:] != order_of_row[:-1]]
    offsets = np.where(first_line, 0, rng.integers(0, 3, size=len(order_of_row)))
    order_date = order_days[order_of_row] + offsets * DAY
    rows = len(order_of_row)
    return {
        "order_date": pd.Series(order_date.astype("datetime64[s]")),
        "site": pd.Series(pd.Categorical(sites[order_of_row])),
        "order_id": pd.Series(pd.Categorical.from_codes(
            order_of_row, categories=[f"O{number:07d}" for number in range(len(order_days))])),
        "staff": pd.Series(rng.poisson(8, rows).astype(float)),
        "weight": pd.Series(rng.normal(10, 2, rows)),
        "revenue": pd.Series(rng.lognormal(4, 0.5, rows)),
    }


def options_with(**changes: object) -> dict[str, object]:
    """The Run file's starting `split` section, with `changes`."""
    options = starting_run_file("prepare")["split"]
    options.update(changes)
    return options


def two_year_options(**changes: object) -> dict[str, object]:
    return options_with(date_column="order_date", unit_key="order_id", seed=7, **changes)


def split_of(columns: Mapping[str, pd.Series], options: dict[str, object],
             grouping_columns: list[str] | None = None,
             check_columns: list[str] | None = None,
             name: str = "split-orders-1") -> split_module.Split:
    if grouping_columns is None:
        grouping_columns = ["site"]
    if check_columns is None:
        check_columns = CHECKS
    return split_module.split_of(columns, options, grouping_columns=grouping_columns,
                                 check_columns=check_columns, name=name)


@pytest.fixture(scope="module")
def two_years() -> dict[str, pd.Series]:
    return orders_panel("2023-01-01", "2024-12-31", small_site_orders_per_day=0.4)


@pytest.fixture(scope="module")
def blocked(two_years: dict[str, pd.Series]) -> split_module.Split:
    return split_of(two_years, two_year_options())


@pytest.fixture(scope="module")
def three_years() -> dict[str, pd.Series]:
    return orders_panel("2022-01-01", "2024-12-31", orders_per_day=6)


@pytest.fixture(scope="module")
def forward(three_years: dict[str, pd.Series]) -> split_module.Split:
    return split_of(three_years, two_year_options())


def parts_frame(columns: Mapping[str, pd.Series], split: split_module.Split) -> pd.DataFrame:
    """Each row's date, its order's first date, its order, site, part and whether it is
    left out."""
    frame = pd.DataFrame({"date": columns["order_date"], "order": columns["order_id"],
                          "site": columns["site"], "part": split.part,
                          "left_out": split.left_out})
    frame["first_date"] = frame.groupby("order", observed=True)["date"].transform("min")
    return frame


def monday_of(dates: pd.Series) -> pd.Series:
    return dates.dt.normalize() - pd.to_timedelta(dates.dt.day_of_week, unit="D")


# --- The shape auto picks ------------------------------------------------------------------

def test_auto_holds_out_whole_weeks_with_fewer_than_three_whole_years(
        blocked: split_module.Split) -> None:
    assert blocked.method == "blocked_season"


def test_auto_splits_forward_by_whole_years_with_three(forward: split_module.Split) -> None:
    assert forward.method == "forward_cycles"


def test_auto_shuffles_units_within_segments_with_no_date(
        two_years: dict[str, pd.Series]) -> None:
    split = split_of(two_years, options_with(unit_key="order_id", seed=1))
    assert split.method == "units_within_segments"


def test_auto_draws_rows_within_strata_with_no_unit_key_and_no_date(
        two_years: dict[str, pd.Series]) -> None:
    split = split_of(two_years, options_with(seed=1))
    assert split.method == "stratified_random"


def test_parts_are_near_the_shares(blocked: split_module.Split) -> None:
    shares = blocked.part.value_counts(normalize=True)
    assert shares["training"] == pytest.approx(0.6, abs=0.05)
    assert shares["validation"] == pytest.approx(0.2, abs=0.05)
    assert shares["confirmation"] == pytest.approx(0.2, abs=0.05)


def test_every_row_is_in_one_of_the_three_parts(blocked: split_module.Split) -> None:
    assert list(blocked.part.cat.categories) == ["training", "validation", "confirmation"]
    assert blocked.part.notna().all()


# --- Whole weeks, every month, whole Units -------------------------------------------------

def test_no_week_is_cut(two_years: dict[str, pd.Series], blocked: split_module.Split) -> None:
    frame = parts_frame(two_years, blocked)
    parts_per_week = frame.groupby(monday_of(frame["first_date"]))["part"].nunique()
    assert (parts_per_week == 1).all()


def test_no_week_is_cut_without_a_unit_key(two_years: dict[str, pd.Series]) -> None:
    split = split_of(two_years, options_with(date_column="order_date", seed=3))
    frame = parts_frame(two_years, split)
    assert (frame.groupby(monday_of(frame["date"]))["part"].nunique() == 1).all()


def test_every_part_sees_every_month(two_years: dict[str, pd.Series],
                                     blocked: split_module.Split) -> None:
    frame = parts_frame(two_years, blocked)
    months = frame.groupby("part", observed=True)["first_date"].agg(
        lambda dates: dates.dt.month.nunique())
    assert (months == 12).all()


def test_no_unit_spans_parts_in_any_shape(two_years: dict[str, pd.Series],
                                          three_years: dict[str, pd.Series],
                                          blocked: split_module.Split,
                                          forward: split_module.Split) -> None:
    by_units = split_of(two_years, options_with(unit_key="order_id", seed=1))
    for columns, split in [(two_years, blocked), (three_years, forward),
                           (two_years, by_units)]:
        frame = parts_frame(columns, split)
        assert (frame.groupby("order", observed=True)["part"].nunique() == 1).all()
        assert split.units_in_more_than_one_part == 0


def test_a_unit_seen_over_the_whole_span_is_seen_in_every_part() -> None:
    # Long-lived Units, such as locations: "known Units, held-out weeks" (v1-14 Q89).
    table = seasonal_daily_table(seed=0, units=40)
    columns = {name: table[name] for name in table.columns}
    split = split_of(columns, options_with(date_column="order_date", unit_key="unit_id",
                                           seed=2), check_columns=["staff"])
    assert split.method == "blocked_season"
    assert split.units_in_more_than_one_part == 40


def test_holding_out_units_keeps_held_out_units_out_of_the_training_part() -> None:
    table = seasonal_daily_table(seed=0, units=60)
    columns = {name: table[name] for name in table.columns}
    split = split_of(columns, options_with(date_column="order_date", unit_key="unit_id",
                                           hold_out_units=True, seed=2),
                     check_columns=["staff"])
    kept = pd.DataFrame({"unit": table["unit_id"], "part": split.part})[~split.left_out]
    assert (kept.groupby("unit")["part"].nunique() == 1).all()
    assert split.rows_of_units_held_out > 0
    assert "Units" in split.sentence


# --- Buffers ------------------------------------------------------------------------------

def test_the_blocked_buffer_drops_two_days_beside_each_held_out_week_from_training(
        two_years: dict[str, pd.Series], blocked: split_module.Split) -> None:
    frame = parts_frame(two_years, blocked)
    day = frame["first_date"].dt.normalize()
    held_out_days = set(day[frame["part"] != "training"])
    near = day.map(lambda one_day: any(one_day + pd.Timedelta(days=gap) in held_out_days
                                       for gap in (-2, -1, 1, 2)))
    training = frame["part"] == "training"
    assert (frame["left_out"] == (training & near)).all()
    assert blocked.buffer_rows == int(frame["left_out"].sum())


def test_the_blocked_buffer_states_its_cost_near_23_percent(
        blocked: split_module.Split) -> None:
    assert blocked.buffer_share_of_training == pytest.approx(0.23, abs=0.07)


def test_the_forward_buffer_drops_the_seven_days_before_each_cut(
        three_years: dict[str, pd.Series], forward: split_module.Split) -> None:
    frame = parts_frame(three_years, forward)
    validation_from = pd.Timestamp(forward.cut_dates["validation_from"])
    confirmation_from = pd.Timestamp(forward.cut_dates["confirmation_from"])
    day = frame["first_date"]
    in_buffer = (((day >= validation_from - pd.Timedelta(days=7)) & (day < validation_from))
                 | ((day >= confirmation_from - pd.Timedelta(days=7))
                    & (day < confirmation_from)))
    assert (frame["left_out"] == in_buffer).all()
    assert forward.buffer_rows == int(in_buffer.sum())


def test_buffer_days_can_be_changed(two_years: dict[str, pd.Series],
                                    blocked: split_module.Split) -> None:
    narrower = split_of(two_years, two_year_options(buffer_days=1))
    assert narrower.buffer_share_of_training < blocked.buffer_share_of_training


# --- Forward by whole years ---------------------------------------------------------------

def test_forward_fits_the_earliest_year_and_confirms_on_the_latest(
        three_years: dict[str, pd.Series], forward: split_module.Split) -> None:
    frame = parts_frame(three_years, forward)
    first_dates = frame.groupby("part", observed=True)["first_date"].agg(["min", "max"])
    assert first_dates.loc["training", "max"] < pd.Timestamp("2023-01-01")
    assert first_dates.loc["validation", "min"] == pd.Timestamp("2023-01-01")
    assert first_dates.loc["confirmation", "min"] == pd.Timestamp("2024-01-01")
    assert forward.cut_dates == {"validation_from": "2023-01-01",
                                 "confirmation_from": "2024-01-01",
                                 "last_day": "2024-12-31"}


def test_five_years_go_three_one_one() -> None:
    columns = orders_panel("2020-01-01", "2024-12-31", orders_per_day=2)
    split = split_of(columns, two_year_options())
    assert split.cut_dates["validation_from"] == "2023-01-01"
    assert split.cut_dates["confirmation_from"] == "2024-01-01"


def test_forward_cycles_with_fewer_than_three_whole_years_is_refused(
        two_years: dict[str, pd.Series]) -> None:
    with pytest.raises(Refused, match="three whole years") as refusal:
        split_of(two_years, two_year_options(method="forward_cycles"))
    assert split_module.method_text("blocked_season", "week") in str(refusal.value)


def test_each_shape_s_name_is_said_with_what_it_does() -> None:
    assert split_module.method_text("blocked_season", "week") == (
        "blocked_season (whole weeks held out throughout the year, so every part sees every "
        "month)")
    assert "whole months held out" in split_module.method_text("blocked_season", "month")
    for method in ("forward_cycles", "units_within_segments", "stratified_random", "column"):
        text = split_module.method_text(method, "week")
        assert text.startswith(f"{method} (") and text.endswith(")")


def test_forward_draws_nothing_at_random(forward: split_module.Split) -> None:
    assert forward.draws == 1
    assert forward.rule_met is None


# --- Floors and strata --------------------------------------------------------------------

def test_floors_are_met_by_the_redraw_rule_in_the_blocked_shape(
        blocked: split_module.Split) -> None:
    held_out = blocked.coverage[blocked.coverage["part"] != "training"]
    assert set(held_out["stratum"]) == {"east", "north", "south", "west"}
    assert (held_out["rows"] >= 100).all()
    assert (held_out["units"] >= 5).all()
    assert blocked.rule_met is True


def small_segments_panel() -> dict[str, pd.Series]:
    """Orders with no date: a big site, a small one that holds its floors only if given more
    than its share, and a tiny one too small to judge."""
    rng = np.random.default_rng(4)
    sizes = {"big": 3000, "small": 150, "tiny": 20}
    sites = np.concatenate([np.full(count, site) for site, count in sizes.items()])
    lines = np.full(len(sites), 3)
    order_of_row = np.repeat(np.arange(len(sites)), lines)
    return {
        "site": pd.Series(pd.Categorical(sites[order_of_row])),
        "order_id": pd.Series(order_of_row),
        "staff": pd.Series(rng.normal(8, 1, len(order_of_row))),
    }


def test_units_within_segments_meets_the_floors_where_the_segment_has_them() -> None:
    columns = small_segments_panel()
    split = split_of(columns, options_with(unit_key="order_id", seed=5),
                     check_columns=["staff"])
    coverage = split.coverage.set_index(["part", "stratum"])
    for part in ("validation", "confirmation"):
        assert coverage.loc[(part, "small"), "rows"] >= 100
        assert coverage.loc[(part, "small"), "units"] >= 5
        assert not coverage.loc[(part, "small"), "too_small_to_judge"]
        assert coverage.loc[(part, "tiny"), "too_small_to_judge"]
    # The tiny site keeps proportional shares: about a fifth of its 20 Units in each.
    assert coverage.loc[("confirmation", "tiny"), "units"] in (3, 4, 5)


def test_no_floors_keeps_every_segment_at_its_share() -> None:
    columns = small_segments_panel()
    split = split_of(columns, options_with(unit_key="order_id", seed=5, floors=None),
                     check_columns=["staff"])
    coverage = split.coverage.set_index(["part", "stratum"])
    assert coverage.loc[("confirmation", "small"), "units"] == pytest.approx(30, abs=2)


def test_a_small_stratum_is_merged_into_other_and_listed() -> None:
    columns = small_segments_panel()
    sites = columns["site"].astype(str).to_numpy().copy()
    sites[:6] = "rare"  # two orders of three rows
    columns["site"] = pd.Series(pd.Categorical(sites))
    split = split_of(columns, options_with(unit_key="order_id", seed=5),
                     check_columns=["staff"])
    merges = split.merges.set_index("stratum")
    assert merges.loc["rare", "merged_into"] == "other"
    assert merges.loc["rare", "rows"] == 6
    assert merges.loc["rare", "units"] == 2
    assert "rare" not in set(split.coverage["stratum"])


def test_a_crossed_stratum_drops_its_last_column_first() -> None:
    columns = small_segments_panel()
    channel = np.where(np.arange(len(columns["site"])) % 2 == 0, "web", "phone")
    channel[:9] = "fax"  # three orders, and three more by telex: six "other" together
    channel[9:18] = "telex"
    columns["channel"] = pd.Series(pd.Categorical(channel))
    split = split_of(columns, options_with(unit_key="order_id", seed=5),
                     grouping_columns=["site", "channel"], check_columns=["staff"])
    merges = split.merges.set_index("stratum")
    assert merges.loc["big | fax", "merged_into"] == "big | other"


def test_strata_named_in_the_run_file_replace_the_grouping_columns(
        two_years: dict[str, pd.Series]) -> None:
    columns = dict(two_years)
    columns["region"] = pd.Series(pd.Categorical(
        np.where(columns["site"].astype(str) == "north", "upper", "lower")))
    split = split_of(columns, two_year_options(strata=["region"]))
    assert set(split.coverage["stratum"]) == {"upper", "lower"}


def test_found_groups_are_one_more_stratum_only_when_named(
        two_years: dict[str, pd.Series], blocked: split_module.Split) -> None:
    assert not blocked.coverage["stratum"].str.contains("group").any()
    split = split_of(two_years, two_year_options(
        cluster_strata={"k": 3, "predictors": ["staff", "weight"]}))
    assert split.coverage["stratum"].str.contains("found group").any()
    assert len(split.samples) == 3  # the groups' sample, then one per held-out part


# --- The redraw rule ----------------------------------------------------------------------

def test_one_draw_when_the_run_file_sets_no_rule(two_years: dict[str, pd.Series]) -> None:
    split = split_of(two_years, two_year_options(rebalance=None))
    assert split.draws == 1
    assert split.rule_met is None


def test_a_rule_no_draw_can_meet_stops_at_the_most_draws_and_says_so(
        two_years: dict[str, pd.Series]) -> None:
    rule = {"max_draws": 4, "floors_met": True, "max_abs_smd": 1e-9, "max_share_gap": 0.01}
    split = split_of(two_years, two_year_options(rebalance=rule))
    assert split.draws == 4
    assert split.rule_met is False
    assert len(split.rule_failures) > 0
    smd = split.checks.loc[(split.checks["column"] == "staff")
                           & (split.checks["compared"] == "training and validation"),
                           "standardized_mean_difference"].iloc[0]
    assert (f"the standardized mean difference of staff between the Training and Validation "
            f"parts is {number_text(abs(smd))}, above the rule's limit (below 0.001)") in (
        split.rule_failures)


def test_a_rule_met_or_not_set_lists_no_failure(blocked: split_module.Split,
                                                forward: split_module.Split) -> None:
    assert blocked.rule_met is True
    assert blocked.rule_failures == []
    assert forward.rule_failures == []


def test_a_failed_share_gap_says_its_stratum_and_values() -> None:
    columns = small_segments_panel()
    strict = {"max_draws": 2, "floors_met": True, "max_abs_smd": 10.0, "max_share_gap": 1e-6}
    split = split_of(columns, options_with(unit_key="order_id", seed=5, rebalance=strict),
                     check_columns=["staff"])
    assert split.rule_met is False
    assert len(split.rule_failures) > 0
    assert all(failure.startswith("the stratum ") and "above the rule's limit (below 0.001)"
               in failure for failure in split.rule_failures)
    assert not any("share gap of 0," in failure for failure in split.rule_failures)


def test_a_failed_floor_says_its_part_stratum_and_counts() -> None:
    rows = SimpleNamespace(stratum_names=["north", "west"])
    rows_in = np.array([[900, 400], [300, 90], [300, 140]])
    units_in = np.array([[90, 40], [30, 1], [30, 14]])
    failures = split_module._floors_failures(rows, rows_in, units_in,
                                             {"rows": 100, "units": 5})
    assert failures == ["the Validation part holds 90 rows and 1 Unit of the stratum west, "
                        "below the floors of 100 rows and 5 Units"]


def test_draws_stop_at_the_first_that_meets_the_rule() -> None:
    columns = small_segments_panel()
    strict = {"max_draws": 20, "floors_met": True, "max_abs_smd": 0.03,
              "max_share_gap": 0.01}
    split = split_of(columns, options_with(unit_key="order_id", seed=5, rebalance=strict),
                     check_columns=["staff"])
    assert split.rule_met is True
    assert split.draws > 1
    smds = split.checks["standardized_mean_difference"].abs()
    assert (smds <= 0.03).all()
    # The draw before it fails the rule: one draw fewer can't meet it.
    fewer = dict(strict, max_draws=split.draws - 1)
    earlier = split_of(columns, options_with(unit_key="order_id", seed=5, rebalance=fewer),
                       check_columns=["staff"])
    assert earlier.rule_met is False


# --- Seeds, versions, the Target ----------------------------------------------------------

def test_the_same_seed_draws_the_same_split(two_years: dict[str, pd.Series],
                                            blocked: split_module.Split) -> None:
    again = split_of(two_years, two_year_options())
    assert (again.part == blocked.part).all()
    assert blocked.seed == 7


def test_a_seed_the_toolbox_picks_is_recorded_and_draws_the_same_again(
        two_years: dict[str, pd.Series]) -> None:
    picked = split_of(two_years, options_with(date_column="order_date", seed=None))
    again = split_of(two_years, options_with(date_column="order_date", seed=picked.seed))
    assert (again.part == picked.part).all()


def test_the_name_carries_the_version(two_years: dict[str, pd.Series]) -> None:
    assert split_of(two_years, two_year_options(), name="split-orders-2").name == \
        "split-orders-2"
    with pytest.raises(Refused, match="version"):
        split_of(two_years, two_year_options(), name="split-orders")


class TargetRaises(Mapping[str, pd.Series]):
    """Columns whose Target raises when it is read."""

    def __init__(self, columns: dict[str, pd.Series], target: str) -> None:
        self.columns = columns
        self.target = target

    def __getitem__(self, name: str) -> pd.Series:
        if name == self.target:
            raise AssertionError(f"the Split read the Target {name}")
        return self.columns[name]

    def __iter__(self) -> Iterator[str]:
        raise AssertionError("the Split listed every column, the Target with them")

    def __len__(self) -> int:
        return len(self.columns)


@pytest.mark.parametrize("changes", [
    {"date_column": "order_date", "unit_key": "order_id"},
    {"unit_key": "order_id"},
    {},
    {"method": "column", "partition_column": "site",
     "partition_map": {"training": ["north", "west"], "validation": ["south"],
                       "confirmation": ["east"]}},
])
def test_the_target_is_never_read(two_years: dict[str, pd.Series],
                                  changes: dict[str, object]) -> None:
    columns = TargetRaises(two_years, "revenue")
    split = split_of(columns, options_with(seed=1, **changes))
    assert len(split.part) == len(two_years["revenue"])


def test_a_column_the_split_needs_that_is_missing_is_refused(
        two_years: dict[str, pd.Series]) -> None:
    with pytest.raises(Refused, match="shipped_on"):
        split_of(two_years, options_with(date_column="shipped_on", seed=7))


def test_a_missing_date_is_refused(two_years: dict[str, pd.Series]) -> None:
    columns = dict(two_years)
    dates = columns["order_date"].copy()
    dates.iloc[5] = pd.NaT
    columns["order_date"] = dates
    with pytest.raises(Refused, match="1 row has no order_date"):
        split_of(columns, two_year_options())


# --- The user's own column ----------------------------------------------------------------

def test_the_column_method_uses_the_persons_partition(
        two_years: dict[str, pd.Series]) -> None:
    partition = {"training": ["north", "west"], "validation": ["south"],
                 "confirmation": ["east"]}
    split = split_of(two_years, options_with(method="column", partition_column="site",
                                             partition_map=partition, seed=1))
    sites = two_years["site"].astype(str)
    assert (split.part[sites == "east"] == "confirmation").all()
    assert (split.part[sites == "south"] == "validation").all()
    assert "east" in split.sentence


def test_a_value_the_partition_sends_nowhere_is_refused(
        two_years: dict[str, pd.Series]) -> None:
    partition = {"training": ["north"], "validation": ["south"], "confirmation": ["east"]}
    with pytest.raises(Refused, match="west"):
        split_of(two_years, options_with(method="column", partition_column="site",
                                         partition_map=partition, seed=1))


# --- Checks and weights -------------------------------------------------------------------

def test_the_match_checks_are_sizes_for_every_check_column(
        two_years: dict[str, pd.Series]) -> None:
    split = split_of(two_years, two_year_options(), check_columns=["staff", "weight", "site"])
    checks = split.checks.set_index(["column", "compared"])
    for column in ("staff", "weight"):
        for compared in ("training and validation", "training and confirmation"):
            assert abs(checks.loc[(column, compared), "standardized_mean_difference"]) < 0.1
            assert 0 <= checks.loc[(column, compared), "ks_statistic"] < 0.05
    assert checks.loc[("site", "training and validation"), "largest_share_gap"] < 0.02
    assert set(split.energy_distances) == {"validation", "confirmation"}
    assert all(0 <= distance < 0.05 for distance in split.energy_distances.values())


def test_the_checks_see_a_part_that_differs() -> None:
    columns = small_segments_panel()
    staff = columns["staff"].to_numpy().copy()
    partition = np.select([np.arange(len(staff)) < 6000, np.arange(len(staff)) < 8000],
                          ["a", "b"], "c")
    staff[partition == "b"] += 5
    columns["staff"] = pd.Series(staff)
    columns["batch"] = pd.Series(pd.Categorical(partition))
    split = split_of(columns, options_with(
        method="column", partition_column="batch", seed=1,
        partition_map={"training": ["a"], "validation": ["b"], "confirmation": ["c"]}),
        check_columns=["staff"])
    checks = split.checks.set_index(["column", "compared"])
    assert checks.loc[("staff", "training and validation"), "ks_statistic"] > 0.9
    assert split.energy_distances["validation"] > 1


def test_the_standardized_mean_difference_takes_any_group_coding() -> None:
    rng = np.random.default_rng(3)
    codes = rng.integers(0, 5, 4000)
    numbers = rng.normal(0, 1, 4000) + 0.5 * (codes == 4)
    numbers[::17] = np.nan
    first, second = numbers[(codes == 4) & ~np.isnan(numbers)], numbers[
        (codes == 1) & ~np.isnan(numbers)]
    expected = (first.mean() - second.mean()) / np.sqrt(
        (first.var(ddof=1) + second.var(ddof=1)) / 2)
    assert split_module.standardized_mean_difference(numbers, codes, 4, 1) == pytest.approx(
        expected)
    kept = codes != 3
    assert split_module.standardized_mean_difference(numbers, codes, 4, 1, kept=kept) == (
        pytest.approx(expected))


def test_weights_bring_each_part_back_to_the_real_mix() -> None:
    columns = small_segments_panel()
    split = split_of(columns, options_with(unit_key="order_id", seed=5),
                     check_columns=["staff"])
    frame = pd.DataFrame({"site": columns["site"].astype(str), "part": split.part,
                          "weight": split.weights})
    real = frame["site"].value_counts(normalize=True)
    for part in ("validation", "confirmation"):
        rows = frame[frame["part"] == part]
        weighted = rows.groupby("site")["weight"].sum() / rows["weight"].sum()
        assert weighted.to_dict() == pytest.approx(real.to_dict())
    assert split.weights.dtype == np.float32


# --- What the Confirmation score means ----------------------------------------------------

def test_each_shape_says_what_its_confirmation_score_means(
        two_years: dict[str, pd.Series], blocked: split_module.Split,
        forward: split_module.Split) -> None:
    assert "2024-01-01 to 2024-12-31" in forward.sentence
    assert "next year" in forward.sentence
    assert "flatters" in blocked.sentence
    assert f"{blocked.held_out_blocks} weeks" in blocked.sentence
    by_units = split_of(two_years, options_with(unit_key="order_id", seed=1))
    assert "new Units" in by_units.sentence
    by_rows = split_of(two_years, options_with(seed=1))
    assert "at random" in by_rows.sentence


# --- Duplicate rows in one part -------------------------------------------------------------


def with_duplicates(unit_key_missing: bool = False
                    ) -> tuple[dict[str, pd.Series], np.ndarray]:
    """Orders with no date, two rows to an order, and 400 exact duplicate rows among them,
    copies of 300 rows, 100 of them copied twice; and each row's duplicate group, the row it
    copies (its own row number where it copies none). With `unit_key_missing`, every copied
    row, its copies with it, has no Unit key, so each is a Unit of its own."""
    rng = np.random.default_rng(11)
    rows = 3_000
    columns = pd.DataFrame({
        "site": pd.Categorical(rng.choice(SITES, p=SITE_SHARES, size=rows)),
        "order_id": pd.Categorical([f"O{number:05d}" for number in np.arange(rows) // 2]),
        "staff": rng.poisson(8, rows).astype(float),
        "weight": rng.normal(10, 2, rows)})
    copied = rng.choice(rows, 300, replace=False)
    if unit_key_missing:
        columns.loc[copied, "order_id"] = np.nan
    copies = np.concatenate([copied, copied[:100]])
    whole = pd.concat([columns, columns.iloc[copies]], ignore_index=True)
    groups = np.concatenate([np.arange(rows), copies])
    return {name: whole[name] for name in whole}, groups


def groups_cut(split: split_module.Split, groups: np.ndarray) -> int:
    """How many duplicate groups have rows in more than one part."""
    parts = pd.DataFrame({"group": groups, "part": split.part.to_numpy()})
    return int((parts.groupby("group")["part"].nunique() > 1).sum())


def test_a_split_drawn_by_rows_keeps_each_duplicate_group_in_one_part() -> None:
    columns, groups = with_duplicates()
    options = options_with(seed=3)
    unkept = split_of(columns, options)
    assert unkept.method == "stratified_random"
    # Drawn row by row, many duplicates would sit in another part than the row they copy.
    assert groups_cut(unkept, groups) > 0
    split = split_module.split_of(columns, options, grouping_columns=["site"],
                                  check_columns=CHECKS, name="split-orders-1",
                                  duplicate_groups=groups)
    assert groups_cut(split, groups) == 0
    shares = split.part.value_counts(normalize=True)
    assert shares["training"] == pytest.approx(0.6, abs=0.05)


def test_duplicates_with_no_unit_key_are_kept_in_one_part_by_units_too() -> None:
    columns, groups = with_duplicates(unit_key_missing=True)
    options = options_with(unit_key="order_id", seed=3)
    assert groups_cut(split_of(columns, options), groups) > 0
    split = split_module.split_of(columns, options, grouping_columns=["site"],
                                  check_columns=CHECKS, name="split-orders-1",
                                  duplicate_groups=groups)
    assert split.method == "units_within_segments"
    assert groups_cut(split, groups) == 0


# --- A new year extends a forward Split ---------------------------------------------------

def test_a_new_year_extends_a_forward_split(forward: split_module.Split) -> None:
    four_years = orders_panel("2022-01-01", "2025-12-31", orders_per_day=6)
    extended = split_module.extended_split(
        forward, four_years, two_year_options(), grouping_columns=["site"],
        check_columns=CHECKS, name="split-orders-2")
    assert extended.cut_dates == {"validation_from": "2023-01-01",
                                  "confirmation_from": "2025-01-01",
                                  "last_day": "2025-12-31"}
    frame = parts_frame(four_years, extended)
    in_2024 = frame["first_date"].dt.year == 2024
    assert (frame.loc[in_2024, "part"] == "validation").all()
    assert extended.method == "forward_cycles"


def test_less_than_a_whole_new_year_does_not_extend(forward: split_module.Split) -> None:
    longer = orders_panel("2022-01-01", "2025-06-30", orders_per_day=6)
    with pytest.raises(Refused, match="whole new year"):
        split_module.extended_split(forward, longer, two_year_options(),
                                    grouping_columns=["site"], check_columns=CHECKS,
                                    name="split-orders-2")


def test_other_shapes_are_drawn_again_as_a_new_version(
        two_years: dict[str, pd.Series], blocked: split_module.Split) -> None:
    with pytest.raises(Refused, match="new version"):
        split_module.extended_split(blocked, two_years, two_year_options(),
                                    grouping_columns=["site"], check_columns=CHECKS,
                                    name="split-orders-2")


def test_an_extension_needs_the_next_version_name(forward: split_module.Split,
                                                  three_years: dict[str, pd.Series]) -> None:
    with pytest.raises(Refused, match="new name"):
        split_module.extended_split(forward, three_years, two_year_options(),
                                    grouping_columns=["site"], check_columns=CHECKS,
                                    name=forward.name)


# --- A million rows -----------------------------------------------------------------------

def test_a_million_rows_split_in_seconds_within_the_memory_budget() -> None:
    rng = np.random.default_rng(9)
    rows = 1_000_000
    days = np.sort(rng.integers(0, 730, rows)) + np.datetime64("2023-01-01", "D").astype(int)
    order_of_row = np.cumsum(rng.random(rows) < 0.5)
    order_of_row -= order_of_row[0]
    columns = {
        "order_date": pd.Series(days.astype("datetime64[D]").astype("datetime64[s]")),
        "order_id": pd.Series(pd.Categorical.from_codes(
            order_of_row, categories=np.arange(order_of_row[-1] + 1).astype(str))),
        "site": pd.Series(pd.Categorical.from_codes(rng.integers(0, 30, rows),
                                                    categories=[f"s{n}" for n in range(30)])),
        "staff": pd.Series(rng.normal(8, 2, rows)),
        "weight": pd.Series(rng.normal(10, 2, rows)),
    }
    tracemalloc.start()
    started = time.perf_counter()
    split = split_of(columns, two_year_options())
    seconds = time.perf_counter() - started
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert len(split.part) == rows
    assert seconds < 20
    assert peak < 400 * 2**20


# --- Rows dated in another part's time ------------------------------------------------------

def test_rows_of_a_unit_dated_in_another_parts_weeks_are_counted() -> None:
    # Orders whose rows run up to three weeks past their first date: each order stays whole
    # with its first week, and its rows dated in another part's weeks are counted.
    columns = orders_panel("2023-01-01", "2024-12-31", orders_per_day=3)
    first = columns["order_date"].groupby(columns["order_id"], observed=True).transform("min")
    rng = np.random.default_rng(11)
    columns["order_date"] = first + pd.to_timedelta(rng.integers(0, 22, len(first)), unit="D")
    columns["order_date"] = columns["order_date"].where(
        columns["order_date"] <= pd.Timestamp("2024-12-31"), first)
    split = split_of(columns, two_year_options())
    frame = parts_frame(columns, split)
    assert (frame.groupby("order", observed=True)["part"].nunique() == 1).all()
    week_part = frame.groupby(monday_of(frame["first_date"]))["part"].first()
    own_week_part = monday_of(frame["date"]).map(week_part)
    expected = int((own_week_part.notna() & (own_week_part != frame["part"])).sum())
    assert split.rows_dated_in_another_part == expected
    assert expected > 0


def test_a_forward_split_counts_the_rows_dated_past_a_cut(
        three_years: dict[str, pd.Series], forward: split_module.Split) -> None:
    dates = three_years["order_date"]
    own_part = np.select(
        [dates >= pd.Timestamp(forward.cut_dates["confirmation_from"]),
         dates >= pd.Timestamp(forward.cut_dates["validation_from"])],
        ["confirmation", "validation"], "training")
    expected = int((own_part != forward.part.astype(str)).sum())
    assert forward.rows_dated_in_another_part == expected
    assert expected > 0


def test_holding_out_units_is_still_one_sentence() -> None:
    table = seasonal_daily_table(seed=0, units=60)
    columns = {name: table[name] for name in table.columns}
    split = split_of(columns, options_with(date_column="order_date", unit_key="unit_id",
                                           hold_out_units=True, seed=2),
                     check_columns=["staff"])
    assert split.sentence.count(".") == 1
    assert split.sentence.endswith("new Units.")


def test_weeks_held_out_two_at_a_time_are_counted_as_weeks(
        two_years: dict[str, pd.Series]) -> None:
    split = split_of(two_years, two_year_options(held_out_run=2))
    frame = parts_frame(two_years, split)
    confirmation = frame[frame["part"] == "confirmation"]
    assert split.held_out_blocks == monday_of(confirmation["first_date"]).nunique()
    assert f"{split.held_out_blocks} weeks" in split.sentence


def test_rows_with_nothing_to_stratify_on_are_never_drawn_at_plain_random(
        two_years: dict[str, pd.Series]) -> None:
    with pytest.raises(Refused, match="plain random"):
        split_of(two_years, options_with(seed=1), grouping_columns=[])


def test_the_persons_column_names_each_value_it_confirms_on(
        two_years: dict[str, pd.Series]) -> None:
    partition = {"training": ["north"], "validation": ["south"],
                 "confirmation": ["east", "west"]}
    split = split_of(two_years, options_with(method="column", partition_column="site",
                                             partition_map=partition, seed=1))
    assert "east or west" in split.sentence


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(split_module).values()
               if isinstance(value, type) and dataclasses.is_dataclass(value)
               and value.__module__ == split_module.__name__]
    loose = [record.__name__ for record in records
             if not record.__dataclass_params__.frozen
             or not all(field.kw_only for field in dataclasses.fields(record))]
    assert records
    assert loose == []


def test_the_week_split_holds_out_the_last_weeks_by_the_horizon() -> None:
    parts = split_module.week_split(60, 13)
    assert list(parts) == ([split_module.TRAINING] * 34 + [split_module.VALIDATION] * 13
                           + [split_module.CONFIRMATION] * 13)


def test_the_week_split_follows_a_shorter_horizon() -> None:
    parts = split_module.week_split(30, 4)
    assert list(parts[-4:]) == [split_module.CONFIRMATION] * 4
    assert list(parts[-8:-4]) == [split_module.VALIDATION] * 4
    assert (parts[:-8] == split_module.TRAINING).all()
    assert len(parts) == 30
