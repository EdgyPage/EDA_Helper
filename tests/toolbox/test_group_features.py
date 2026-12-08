"""Training-only group aggregates and strictly earlier Unit histories."""

from collections.abc import Callable
from functools import partial

import numpy as np
import pandas as pd
import pytest

from eda_helper import group_features
from scaling import ROWS, check_peak_flat, check_time_scales


@pytest.fixture
def grouped_rows() -> tuple[pd.DataFrame, np.ndarray]:
    frame = pd.DataFrame({
        "site": ["north", "north", "north", "south", "south", "north", "north", "north",
                 "new", "north"],
        "value": [10, 30, 50, 8, None, 25, 35, 29, 11, None],
    }, index=[19, 5, 101, 8, 40, 32, 2, 17, 4, 73])
    training = np.array([True] * 5 + [False] * 5)
    return frame, training


def test_only_the_training_group_count_is_made_by_default(
        grouped_rows: tuple[pd.DataFrame, np.ndarray]) -> None:
    frame, training = grouped_rows
    features = group_features.group_aggregates(
        frame, group="site", values=["value"], training_rows=training)

    assert list(features) == ["site_count"]
    assert features.index.equals(frame.index)
    assert features.loc[32, "site_count"] == 3
    assert features.loc[8, "site_count"] == 2  # Both south Training rows count.


def test_group_aggregates_use_training_even_to_rank_a_validation_row(
        grouped_rows: tuple[pd.DataFrame, np.ndarray]) -> None:
    frame, training = grouped_rows
    original = frame.copy()
    features = group_features.group_aggregates(
        frame, group="site", values=["value"], training_rows=training, include_proposed=True)

    assert features.index.equals(frame.index)
    assert features.loc[[32, 2], "value_by_site_mean"].tolist() == [30, 30]
    assert features.loc[[32, 2], "value_by_site_deviation"].tolist() == [-5, 5]
    ranks = features.loc[[32, 2], "value_by_site_rank"]
    assert ranks.notna().all()
    assert ranks.iloc[0] != ranks.iloc[1]
    pd.testing.assert_frame_equal(frame, original)

    changed = frame.copy()
    changed.loc[17, "value"] = 10_000
    repeated = group_features.group_aggregates(
        changed, group="site", values=["value"], training_rows=training, include_proposed=True)
    pd.testing.assert_frame_equal(features.loc[[32, 2]], repeated.loc[[32, 2]])


def test_missing_values_and_unseen_groups_do_not_get_invented_aggregates(
        grouped_rows: tuple[pd.DataFrame, np.ndarray]) -> None:
    frame, training = grouped_rows
    features = group_features.group_aggregates(
        frame, group="site", values=["value"], training_rows=training, include_proposed=True)

    assert features.loc[40, "value_by_site_mean"] == 8
    assert features.loc[73, ["value_by_site_deviation", "value_by_site_rank"]].isna().all()
    assert features.loc[4, ["value_by_site_mean", "value_by_site_deviation",
                            "value_by_site_rank"]].isna().all()


def test_group_percentile_ranks_share_the_midrank_and_use_the_same_groups_training() -> None:
    frame = pd.DataFrame({
        "site": ["north"] * 5 + ["south"] * 2 + ["north", "south"],
        "value": [10, 20, 20, 30, 40, 5, 15, 20, 20],
    })
    training = np.array([True] * 7 + [False] * 2)
    features = group_features.group_aggregates(
        frame, group="site", values=["value"], training_rows=training, include_proposed=True)

    ranks = features["value_by_site_rank"]
    midpoint = (ranks.loc[0] + ranks.loc[3]) / 2
    assert ranks.loc[[1, 2, 7]].tolist() == pytest.approx([midpoint] * 3)
    assert ranks.loc[0] < ranks.loc[7] < ranks.loc[3] < ranks.loc[4]
    assert ranks.loc[8] > ranks.loc[7]


def test_a_filled_row_uses_the_observed_training_reference_for_its_group() -> None:
    frame = pd.DataFrame({"site": ["north"] * 4 + ["south"],
                          "value": [10., 30., np.nan, np.nan, np.nan]})
    training = np.array([True, True, True, False, True])
    features = group_features.group_aggregates(
        frame, group="site", values=["value"], training_rows=training, include_proposed=True,
        application_fills={"value": 30.})

    assert features.loc[[2, 3], "value_by_site_mean"].tolist() == [20., 20.]
    assert features.loc[[2, 3], "value_by_site_deviation"].tolist() == [10., 10.]
    assert features.loc[[2, 3], "value_by_site_rank"].tolist() == [0.75, 0.75]
    assert features.loc[4, ["value_by_site_mean", "value_by_site_deviation",
                            "value_by_site_rank"]].isna().all()
    assert frame["value"].isna().sum() == 3


def test_no_grouping_column_adds_no_group_features(
        grouped_rows: tuple[pd.DataFrame, np.ndarray]) -> None:
    frame, training = grouped_rows
    features = group_features.group_aggregates(frame, values=["value"], training_rows=training)

    assert list(features) == []
    assert features.index.equals(frame.index)


@pytest.fixture
def dated_rows() -> tuple[pd.DataFrame, np.ndarray]:
    frame = pd.DataFrame({
        "unit": ["a", "a", "b", "a", "a", "a", "a", "b", "a", None, "a"],
        "date": pd.to_datetime([
            "2024-02-04", "2024-02-02", "2024-02-01", "2024-02-01", "2024-02-02",
            "2024-01-24", "2024-01-02", "2024-02-02", "2024-03-07", "2024-02-02", None,
        ]),
        "value": [1_000, 60, 90, 777, 333, 5, 2, 300, 120, 555, 888],
    }, index=[17, 19, 4, 29, 35, 23, 25, 47, 60, 16, 30])
    eligible = np.ones(len(frame), dtype=bool)
    eligible[3] = False
    return frame, eligible


def test_lag_reads_the_previous_eligible_value_for_the_same_unit(
        dated_rows: tuple[pd.DataFrame, np.ndarray]) -> None:
    frame, eligible = dated_rows
    original = frame.copy()
    features = group_features.lagged_features(
        frame, unit="unit", date="date", values=["value"], eligible_rows=eligible)

    assert features.index.equals(frame.index)
    assert features.loc[[19, 35, 47, 60], "value_lag"].tolist() == [5, 5, 90, 1_000]
    assert features.loc[[25, 16, 30], "value_lag"].isna().all()
    assert features.loc[[16, 30]].isna().all().all()
    pd.testing.assert_frame_equal(frame, original)


def test_rolling_windows_exclude_future_same_time_held_out_and_other_units(
        dated_rows: tuple[pd.DataFrame, np.ndarray]) -> None:
    frame, eligible = dated_rows
    features = group_features.lagged_features(
        frame, unit="unit", date="date", values=["value"], eligible_rows=eligible)

    # The one eligible earlier value for a is nine days old. A's oldest value is 31 days old.
    assert features.loc[[19, 35], "value_rolling_7d"].isna().all()
    assert features.loc[[19, 35], "value_rolling_7d_count"].tolist() == [0, 0]
    assert features.loc[[19, 35], "value_rolling_28d"].tolist() == [5, 5]
    assert features.loc[[19, 35], "value_rolling_28d_count"].tolist() == [1, 1]
    assert features.loc[47, "value_rolling_7d"] == 90
    assert features.loc[47, "value_rolling_7d_count"] == 1
    assert features.loc[60, ["value_rolling_7d", "value_rolling_28d"]].isna().all()

    changed = frame.copy()
    changed.loc[[17, 4, 29, 35, 25], "value"] = [10_000, 20_000, 30_000, 40_000, 50_000]
    repeated = group_features.lagged_features(
        changed, unit="unit", date="date", values=["value"], eligible_rows=eligible)
    pd.testing.assert_series_equal(features.loc[19], repeated.loc[19])

    eligible[5] = False
    no_recent_history = group_features.lagged_features(
        frame, unit="unit", date="date", values=["value"], eligible_rows=eligible)
    assert pd.isna(no_recent_history.loc[19, "value_rolling_28d"])
    assert no_recent_history.loc[19, "value_rolling_28d_count"] == 0


def test_rolling_means_and_observed_counts_include_exact_day_boundaries() -> None:
    frame = pd.DataFrame({
        "unit": ["a"] * 7,
        "date": pd.to_datetime([
            "2024-02-02 11:59:59", "2024-02-02 12:00:00", "2024-02-23 11:59:59",
            "2024-02-23 12:00:00", "2024-02-24 12:00:00", "2024-02-28 12:00:00",
            "2024-03-01 12:00:00",
        ]),
        "value": [100, 40, 30, 10, 20, None, 200],
    })
    features = group_features.lagged_features(
        frame, unit="unit", date="date", values=["value"],
        eligible_rows=np.ones(len(frame), dtype=bool))

    assert features.loc[6, ["value_rolling_7d", "value_rolling_7d_count"]].tolist() == [15, 2]
    assert features.loc[6, ["value_rolling_28d", "value_rolling_28d_count"]].tolist() == [25, 4]


def test_unit_history_resets_at_each_forward_cut() -> None:
    frame = pd.DataFrame({
        "unit": ["a"] * 5,
        "date": pd.date_range("2023-12-31", periods=5),
        "value": [777, 8, 25, 4, 31],
    })
    eligible = np.ones(len(frame), dtype=bool)
    cuts = [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-01-03")]
    features = group_features.lagged_features(
        frame, unit="unit", date="date", values=["value"], eligible_rows=eligible, cuts=cuts)

    values = ["value_lag", "value_rolling_7d", "value_rolling_28d"]
    counts = ["value_rolling_7d_count", "value_rolling_28d_count"]
    assert features.loc[[1, 3], values].isna().all().all()
    assert features.loc[[1, 3], counts].to_numpy().tolist() == [[0, 0], [0, 0]]
    assert features.loc[[2, 4], values].to_numpy().tolist() == [[8, 8, 8], [4, 4, 4]]
    assert features.loc[[2, 4], counts].to_numpy().tolist() == [[1, 1], [1, 1]]

    frame.loc[[0, 2], "value"] = [77_000, 25_000]
    repeated = group_features.lagged_features(
        frame, unit="unit", date="date", values=["value"], eligible_rows=eligible, cuts=cuts)
    pd.testing.assert_frame_equal(features.loc[1:], repeated.loc[1:])


@pytest.mark.parametrize(("unit", "date", "values"), [
    (None, "date", ["value"]), ("unit", None, ["value"]), ("unit", "date", []),
])
def test_lags_and_windows_need_named_columns_and_a_request(
        dated_rows: tuple[pd.DataFrame, np.ndarray], unit: str | None, date: str | None,
        values: list[str]) -> None:
    frame, eligible = dated_rows
    features = group_features.lagged_features(
        frame, unit=unit, date=date, values=values, eligible_rows=eligible)

    assert list(features) == []
    assert features.index.equals(frame.index)


def _dated_rows_at(rows: int, units: int) -> pd.DataFrame:
    row = np.arange(rows)
    return pd.DataFrame({
        "unit": pd.Categorical(row % units),
        "date": pd.Timestamp("2024-01-01") + pd.to_timedelta(row // units, unit="D"),
        "value": (row % 101).astype(float),
    })


def _unit_history_job_at(rows: int, units: int) -> Callable[[], pd.DataFrame]:
    return partial(group_features.lagged_features, _dated_rows_at(rows, units),
                   unit="unit", date="date", values=["value"],
                   eligible_rows=np.ones(rows, dtype=bool))


@pytest.mark.scaling
@pytest.mark.slow
def test_group_aggregate_time_scales_with_rows() -> None:
    def job_at(rows: int) -> Callable[[], pd.DataFrame]:
        return partial(group_features.group_aggregates, _dated_rows_at(rows, 25_000),
                       group="unit", values=["value"], training_rows=np.ones(rows, dtype=bool),
                       include_proposed=True)

    check_time_scales(job_at, ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_unit_history_time_scales_with_rows() -> None:
    def job_at(rows: int) -> Callable[[], pd.DataFrame]:
        return _unit_history_job_at(rows, 25_000)

    check_time_scales(job_at, ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_unit_history_time_and_peak_stay_bounded_as_units_double() -> None:
    def job_at(units: int) -> Callable[[], pd.DataFrame]:
        return _unit_history_job_at(ROWS[0], units)

    # The same rows and output columns, spread across twice as many Units.
    counts = (25_000, 50_000)
    check_time_scales(job_at, counts)
    check_peak_flat(job_at, counts)


def test_lag_requires_agreement_at_the_latest_eligible_timestamp() -> None:
    frame = pd.DataFrame({
        "unit": ["a"] * 9,
        "date": pd.to_datetime([
            "2024-03-01", "2024-03-01", "2024-03-02", "2024-03-03", "2024-03-03",
            "2024-03-04", "2024-03-05", "2024-03-06", "2024-03-06",
        ]),
        "value": [10, 20, 40, 50, 50, 60, None, 70, 80],
    }, index=[3, 3, 2, 4, 4, 8, 8, 2, 2])
    eligible = np.ones(len(frame), dtype=bool)
    eligible[2] = False

    features = group_features.lagged_features(
        frame, unit="unit", date="date", values=["value"], eligible_rows=eligible)

    assert features.index.equals(frame.index)
    assert pd.isna(features["value_lag"].iloc[2])
    assert features["value_lag"].iloc[5] == 50
    assert features["value_lag"].iloc[7:].isna().all()
    assert features["value_rolling_7d"].iloc[[2, 5, 7, 8]].tolist() == [15, 32.5, 38, 38]
    assert features["value_rolling_7d_count"].iloc[[2, 5, 7, 8]].tolist() == [2, 4, 5, 5]


def test_large_finite_training_values_have_a_finite_group_mean() -> None:
    frame = pd.DataFrame({
        "site": ["north", "north", "north", "south"],
        "value": [1e308, 1e308, 0, 2],
    })
    training = np.array([True, True, False, True])
    features = group_features.group_aggregates(
        frame, group="site", values=["value"], training_rows=training, include_proposed=True)

    assert features["value_by_site_mean"].tolist() == [1e308, 1e308, 1e308, 2]
    assert features["value_by_site_deviation"].tolist() == [0, 0, -1e308, 0]
    means, deviations = group_features.training_group_means_and_deviations(
        frame["value"].to_numpy(), np.array([0, 0, 0, 1]), training)
    np.testing.assert_array_equal(means, features["value_by_site_mean"])
    np.testing.assert_array_equal(deviations, features["value_by_site_deviation"])


def test_large_finite_values_only_enter_their_own_rolling_windows() -> None:
    frame = pd.DataFrame({
        "unit": ["a"] * 7,
        "date": pd.to_datetime([
            "1900-01-01", "1900-01-01", "1900-01-02", "2024-01-01", "2024-01-02",
            "2024-01-03", "2024-01-04",
        ]),
        "value": [1e308, 1e308, None, 1, 2, None, 3],
    })
    features = group_features.lagged_features(
        frame, unit="unit", date="date", values=["value"],
        eligible_rows=np.ones(len(frame), dtype=bool))

    for days in (7, 28):
        mean = f"value_rolling_{days}d"
        count = f"{mean}_count"
        assert features.loc[2, [mean, count]].tolist() == [1e308, 2]
        assert features.loc[6, [mean, count]].tolist() == [1.5, 2]
