"""The date and number Predictors a run can make, fit and replay."""

from __future__ import annotations

import tracemalloc
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import scaling
from eda_helper import features
from eda_helper.text_features import BagOfWords
from eda_helper.refusals import Refused
from eda_helper.steps_prepare import WAS_MISSING_SHARE


@pytest.mark.parametrize(("column_type", "expected"), [
    ("date", {
        "month": "on", "quarter": "on", "week of year": "on", "weekend": "on",
        "days between dates": "named", "holidays": "named",
    }),
    ("timestamp", {
        "month": "on", "quarter": "on", "week of year": "on", "weekend": "on", "hour": "on",
        "days between dates": "named", "holidays": "named",
    }),
    ("numeric", {
        "missing indicator": "on", "clipping": "proposed", "quantile bins": "proposed",
        "splines": "proposed",
    }),
    ("integer", {
        "missing indicator": "on", "clipping": "proposed", "quantile bins": "proposed",
        "splines": "proposed",
    }),
    # Free text is read only through these: its raw value never enters a model.
    ("free text", {
        "characters": "on", "words": "on", "empty or missing": "on",
        "bag of words": "proposed", "TF-IDF": "named",
    }),
    # A paired coordinate is read only through these: it never enters a model as a number.
    *((kind, {
        "distance between locations": "on", "nearest site": "proposed",
        "sites within radius": "named", "grid cell": "proposed", "location clusters": "named",
    }) for kind in ("latitude", "longitude")),
])
def test_catalog_tells_a_run_what_each_type_gets(
        column_type: str, expected: dict[str, str]) -> None:
    entries = [entry for entry in features.FEATURE_CATALOG if column_type in entry.column_types]
    assert len({entry.name for entry in entries}) == len(entries)
    assert {entry.name: entry.default for entry in entries} == expected
    assert all(entry.leakage_rule and entry.guide_entry for entry in entries)


def test_each_text_feature_names_a_guide_entry_the_guide_holds() -> None:
    guide = Path(__file__).resolve().parents[2] / "docs" / "guide"
    text = {entry.name: entry for entry in features.FEATURE_CATALOG
            if "free text" in entry.column_types}
    assert {"characters", "words", "empty or missing", "bag of words", "TF-IDF"} <= set(text)
    for entry in text.values():
        assert (guide / f"{entry.guide_entry}.md").is_file(), (entry.name, entry.guide_entry)


def test_each_location_feature_names_a_guide_entry_the_guide_holds() -> None:
    guide = Path(__file__).resolve().parents[2] / "docs" / "guide"
    placed = {entry.name: entry for entry in features.FEATURE_CATALOG
              if {"latitude", "longitude"} & set(entry.column_types)}
    assert set(placed) == {"distance between locations", "nearest site", "sites within radius",
                           "grid cell", "location clusters"}
    for entry in placed.values():
        assert set(entry.column_types) == {"latitude", "longitude"}, entry.name
        assert (guide / f"{entry.guide_entry}.md").is_file(), (entry.name, entry.guide_entry)


def test_date_parts_keep_iso_weeks_and_only_timestamps_get_an_hour() -> None:
    columns = {
        "ordered": np.array(["2021-01-01", "2021-04-04", "NaT"], dtype="datetime64[D]"),
        "shipped": np.array(["2021-01-04T17:15", "2021-04-03T00:00", "NaT"],
                            dtype="datetime64[s]"),
    }
    fitted = features.fit_features(
        columns, {"ordered": "date", "shipped": "timestamp"}, np.array([True, True, False]),
        missing_share=WAS_MISSING_SHARE,
    )
    actual = {(feature.columns[0], feature.name): features.apply_feature(feature, columns)
              for feature in fitted}
    expected = {
        ("ordered", "month"): [1, 4, np.nan],
        ("ordered", "quarter"): [1, 2, np.nan],
        ("ordered", "week of year"): [53, 13, np.nan],
        ("ordered", "weekend"): [0, 1, np.nan],
        ("shipped", "month"): [1, 4, np.nan],
        ("shipped", "quarter"): [1, 2, np.nan],
        ("shipped", "week of year"): [1, 13, np.nan],
        ("shipped", "weekend"): [0, 1, np.nan],
        ("shipped", "hour"): [17, 0, np.nan],
    }
    assert actual.keys() == expected.keys()
    for key, values in expected.items():
        np.testing.assert_array_equal(actual[key], values)


def test_only_the_named_date_pair_gets_the_signed_days_between() -> None:
    columns = {
        "ordered": np.array(["2024-02-28", "2024-03-03", "NaT"], dtype="datetime64[D]"),
        "shipped": np.array(["2024-03-01", "2024-03-02", "2024-03-05"], dtype="datetime64[D]"),
        "arrived": np.array(["2024-03-02", "2024-03-03", "2024-03-06"], dtype="datetime64[D]"),
    }
    fitted = features.fit_features(
        columns, dict.fromkeys(columns, "date"), np.array([True, True, False]),
        missing_share=WAS_MISSING_SHARE, date_pairs=(("ordered", "shipped"),),
    )
    days, = [feature for feature in fitted if feature.name == "days between dates"]
    assert days.columns == ("ordered", "shipped")
    np.testing.assert_array_equal(features.apply_feature(days, columns), [2, -1, np.nan])


def test_study_holidays_match_calendar_dates_and_replay_after_the_table_changes(
        tmp_path: Path) -> None:
    folder = tmp_path / "holidays"
    folder.mkdir()
    table = folder / "closures.csv"
    table.write_text("date\n2024-01-01\n2024-07-04\n", encoding="utf-8")
    columns = {"shipped": np.array(["2024-01-01T18:00", "2024-01-02T00:00", "NaT"],
                                   dtype="datetime64[s]")}
    fitted = features.fit_features(
        columns, {"shipped": "timestamp"}, np.array([True, False, False]),
        missing_share=WAS_MISSING_SHARE, holidays=features.read_holidays(tmp_path, table.name),
    )
    holiday, = [feature for feature in fitted if feature.name == "holidays"]
    np.testing.assert_array_equal(features.apply_feature(holiday, columns), [1, 0, np.nan])

    table.write_text("date\n2024-07-05\n", encoding="utf-8")
    later = {"shipped": np.array(["2024-07-04T17:30", "2024-07-05T00:00"],
                                 dtype="datetime64[s]")}
    np.testing.assert_array_equal(features.apply_feature(holiday, later), [1, 0])


@pytest.mark.parametrize("alias_directory", [True, False])
def test_holiday_calendar_cannot_reach_outside_the_study(
        tmp_path: Path, alias_directory: bool) -> None:
    study = tmp_path / "study"
    study.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    table = outside / "closures.csv"
    table.write_text("wrong_header\n2024-01-01\n", encoding="utf-8")
    holidays = study / "holidays"
    try:
        if alias_directory:
            holidays.symlink_to(outside, target_is_directory=True)
        else:
            holidays.mkdir()
            (holidays / table.name).symlink_to(table)
    except (NotImplementedError, OSError) as error:
        pytest.skip(f"This system cannot create the test alias: {error}")

    with pytest.raises(Refused, match="in the Study's holidays folder"):
        features.read_holidays(study, table.name)


@pytest.mark.parametrize("date", [
    "", "2024-2-04", "2024/02/04", " 2024-02-04", "2024-02-04 ",
    "2024-02-30", "2024-02-04T00:00",
])
def test_holiday_dates_need_the_exact_written_calendar_date(tmp_path: Path, date: str) -> None:
    holidays = tmp_path / "holidays"
    holidays.mkdir()
    (holidays / "closures.csv").write_text(f'date\n"{date}"\n', encoding="utf-8")

    with pytest.raises(Refused, match="valid date in YYYY-MM-DD"):
        features.read_holidays(tmp_path, "closures.csv")


def test_missing_indicator_uses_the_training_share_and_marks_new_rows() -> None:
    columns = {
        "rarely_missing": np.r_[np.nan, np.arange(199), np.full(20, np.nan)],
        "often_missing": np.r_[np.full(4, np.nan), np.arange(196), np.zeros(20)],
    }
    training = np.arange(220) < 200
    missing, = features.fit_features(
        columns, dict.fromkeys(columns, "numeric"), training, missing_share=WAS_MISSING_SHARE,
    )
    assert missing.name == "missing indicator"
    assert missing.columns == ("often_missing",)
    later = {"often_missing": np.array([np.nan, 8.0, 0.0])}
    np.testing.assert_array_equal(features.apply_feature(missing, later), [1, 0, 0])


def test_clipping_and_bins_replay_training_values_with_a_validation_extreme() -> None:
    training = np.ones(102, dtype=bool)
    training[11] = False
    numbers = np.insert(np.arange(101, dtype=float), 11, 50)
    replay = {"amount": np.array([-8, 12, 31, 58, 91, 1000, np.nan])}
    selected = {"amount": ("clipping", "quantile bins")}
    for validation_value in (50, 1_000_000):
        numbers[11] = validation_value
        fitted = {feature.name: feature for feature in features.fit_features(
            {"amount": numbers}, {"amount": "numeric"}, training,
            missing_share=WAS_MISSING_SHARE, selected=selected, quantile_bins=4,
        )}
        assert fitted.keys() == {"clipping", "quantile bins"}
        np.testing.assert_array_equal(features.apply_feature(fitted["clipping"], replay),
                                      [1, 12, 31, 58, 91, 99, np.nan])
        np.testing.assert_array_equal(features.apply_feature(fitted["quantile bins"], replay),
                                      [0, 0, 1, 2, 3, 3, np.nan])


def test_requested_bin_count_needs_distinct_training_cut_points() -> None:
    columns = {
        "tied": np.array([0, 0, 0, 0, 1, 2, 3, 4, 1000]),
        "constant": np.array([1, 1, 1, 1, 1, 1, 1, 1, 1000]),
    }
    types = dict.fromkeys(columns, "integer")
    selected = dict.fromkeys(columns, ("quantile bins",))
    training = np.arange(9) < 8
    assert list(features.fit_features(
        columns, types, training, missing_share=WAS_MISSING_SHARE, selected=selected,
        quantile_bins=4,
    )) == []
    bins, = features.fit_features(
        columns, types, training, missing_share=WAS_MISSING_SHARE, selected=selected,
        quantile_bins=2,
    )
    assert bins.columns == ("tied",)
    np.testing.assert_array_equal(features.apply_feature(bins, columns),
                                  [0, 0, 0, 0, 1, 1, 1, 1, 1])


def test_each_bin_needs_distinct_training_units_when_unit_support_is_requested() -> None:
    columns = {
        "supported": np.array([0, 1, 4, 5, 2, 3, 6, 7, 1, 5]),
        "unsupported": np.array([0, 1, 2, 3, 4, 5, 6, 7, 1, 5]),
    }
    bins, = features.fit_features(
        columns, dict.fromkeys(columns, "integer"), np.arange(10) < 8,
        missing_share=WAS_MISSING_SHARE, selected=dict.fromkeys(columns, ("quantile bins",)),
        quantile_bins=2, units=np.array([1, 1, 1, 1, 2, 3, 2, 3, 4, 5]), minimum_bin_units=2,
    )
    assert bins.columns == ("supported",)
    np.testing.assert_array_equal(features.apply_feature(bins, columns),
                                  [0, 0, 1, 1, 0, 0, 1, 1, 0, 1])


def test_fitted_quantiles_preserve_bound_bytes_and_the_bin_edge_rule() -> None:
    observed = np.array([-8.5, -3.125, -0.0, 0.0, 0.1, 1.3, 2.6, 4.4, 21.3])
    values = np.r_[observed, np.nan, np.inf, 1000]
    training = np.arange(len(values)) < len(values) - 1
    fitted = {feature.name: feature for feature in features.fit_features(
        {"amount": values}, {"amount": "numeric"}, training, missing_share=WAS_MISSING_SHARE,
        selected={"amount": ("clipping", "quantile bins", "splines")}, quantile_bins=3,
    )}
    # These are the probabilities of the previous NumPy path.
    for name, parameter, probabilities in (
        ("clipping", "bounds", [0.01, 0.99]),
        ("quantile bins", "edges", np.linspace(0, 1, 4)),
        ("splines", "knots", np.linspace(0, 1, 4)),
    ):
        before = np.quantile(observed, probabilities)
        after = np.asarray(fitted[name].parameters[parameter])
        assert after.tobytes() == before.tobytes()
    lower, upper = fitted["quantile bins"].parameters["edges"][1:-1]
    replay = {"amount": np.array([np.nextafter(lower, -np.inf), lower,
                                  np.nextafter(upper, -np.inf), upper])}
    np.testing.assert_array_equal(features.apply_feature(fitted["quantile bins"], replay),
                                  [0, 1, 1, 2])


def test_quantile_bins_need_an_explicit_count() -> None:
    columns = {"amount": np.arange(100)}
    assert list(features.fit_features(
        columns, {"amount": "integer"}, np.ones(100, dtype=bool),
        missing_share=WAS_MISSING_SHARE, selected={"amount": ("quantile bins",)},
    )) == []


@pytest.mark.parametrize("missing_key", [None, np.nan, pd.NA])
def test_missing_training_keys_cannot_supply_distinct_unit_support(missing_key: object) -> None:
    columns = {"amount": np.arange(8)}
    kwargs = {"missing_share": WAS_MISSING_SHARE, "selected": {"amount": ("quantile bins",)},
              "quantile_bins": 2, "minimum_bin_units": 2}
    training = np.ones(8, dtype=bool)
    units = np.array(["a", "a", "a", missing_key, "b", "b", "c", "d"], dtype=object)
    assert list(features.fit_features(columns, {"amount": "integer"}, training,
                                      units=units, **kwargs)) == []
    units[3] = "e"
    bins, = features.fit_features(columns, {"amount": "integer"}, training,
                                 units=units, **kwargs)
    assert bins.name == "quantile bins"


def test_splines_replay_four_training_knots_with_a_validation_extreme() -> None:
    training = np.array([True, True, True, True, False])
    replay = {"amount": np.array([0, 1.5, 3, np.nan])}
    worked = []
    for validation_value in (2, 1_000_000):
        columns = {"amount": np.array([0, 1, 2, 3, validation_value], dtype=float)}
        spline, = features.fit_features(
            columns, {"amount": "numeric"}, training,
            missing_share=WAS_MISSING_SHARE, selected={"amount": ("splines",)},
        )
        assert spline.name == "splines"
        np.testing.assert_allclose(spline.parameters["knots"], [0, 1, 2, 3])
        basis = features.apply_feature(spline, replay)
        # The basis weights make one at an endpoint and between knots.
        np.testing.assert_allclose(basis.sum(axis=1), [1, 1, 1, np.nan])
        assert not np.allclose(basis[0], basis[1])
        np.testing.assert_array_equal(basis, [
            [1, 0, 0, 0, 0, 0],
            [0, 1 / 32, 15 / 32, 15 / 32, 1 / 32, 0],
            [0, 0, 0, 0, 0, 1],
            [np.nan, np.nan, np.nan, np.nan, np.nan, np.nan],
        ])
        worked.append(basis)
    np.testing.assert_allclose(*worked)


def test_spline_replay_matches_across_batches_and_outside_training_bounds() -> None:
    spline = features.FittedFeature(
        name="splines", columns=("amount",), parameters={"knots": (0.0, 1.0, 2.0, 3.0)},
    )
    columns = {"amount": np.array([-3, 0, 1.5, np.nan, np.inf, 3, 7])}
    basis = features.apply_feature(spline, columns)
    np.testing.assert_array_equal(basis[0], basis[1])
    np.testing.assert_array_equal(basis[5], basis[6])
    assert np.isnan(basis[3:5]).all()
    for batch_rows in (1, 2, 3):
        batched = features.apply_feature(spline, columns, spline_batch_rows=batch_rows)
        np.testing.assert_array_equal(batched, basis)


_BAG = BagOfWords(terms=("refund", "late"), pairs=False, stop_words=(), sample_rows=4)


def _notes(rows: int) -> pd.Series:
    """Synthetic notes that hold each of `_BAG`'s terms on some rows."""
    return pd.Series(np.resize(np.array(["refund issued", "late again", "fine", None],
                                         dtype=object), rows))


def test_term_cross_products_match_across_batches() -> None:
    text = _notes(9)
    rows = np.array([0, 1, 2, 3, 5, 8])
    values = np.arange(9, dtype=np.float64)
    whole = features.term_cross_products_of(_BAG, text, rows, values)
    assert whole[0, 0] == len(rows)
    for batch_rows in (1, 2, 4):
        np.testing.assert_array_equal(
            features.term_cross_products_of(_BAG, text, rows, values, batch_rows=batch_rows),
            whole)


@pytest.mark.scaling
@pytest.mark.slow
def test_term_cross_products_keep_a_flat_peak_as_rows_double() -> None:
    """Each batch's masked text and term columns are let go before the next, so the peak
    holds one batch, not the rows."""
    def job_at(count: int) -> Callable[[], np.ndarray]:
        text = _notes(count)
        rows = np.arange(count)
        values = np.arange(count, dtype=np.float64)
        return lambda: features.term_cross_products_of(_BAG, text, rows, values,
                                                       batch_rows=25_000)

    scaling.check_peak_flat(job_at, scaling.ROWS)

@pytest.mark.parametrize(("outliers", "expected"), [(1, set()), (2, {"clipping"})])
def test_clipping_is_proposed_above_one_percent_training_outliers(
        outliers: int, expected: set[str]) -> None:
    numbers = np.r_[np.arange(100 - outliers), np.full(outliers, 1000), np.full(20, 1e6)]
    training = np.arange(len(numbers)) < 100
    assert set(features.proposed_number_features(numbers, training)) == expected


@pytest.mark.parametrize(("gain", "interval", "expected"), [
    (None, None, {"quantile bins"}),
    (0.1, (-0.01, 0.2), {"quantile bins"}),
    (-0.1, (-0.2, -0.01), {"quantile bins"}),
    (0.1, (0.01, 0.2), {"quantile bins", "splines"}),
])
def test_proposals_use_the_model_family_and_validation_gain_interval(
        gain: float | None, interval: tuple[float, float] | None, expected: set[str]) -> None:
    numbers = np.arange(100)
    proposals = features.proposed_number_features(
        numbers, np.ones(len(numbers), dtype=bool), linear_model=True,
        linearity_gain=gain, linearity_interval=interval,
    )
    assert set(proposals) == expected


def _clipping_job(rows: int, count: int) -> Callable[[], None]:
    rng = np.random.default_rng(21)
    columns = {f"amount_{index}": rng.normal(size=rows) for index in range(count)}
    types = dict.fromkeys(columns, "numeric")
    selected = dict.fromkeys(columns, ("clipping",))
    training = np.arange(rows) % 5 != 0

    def job() -> None:
        fitted = features.fit_features(
            columns, types, training, missing_share=WAS_MISSING_SHARE, selected=selected,
        )
        made = 0
        for made, feature in enumerate(fitted, start=1):
            assert len(features.apply_feature(feature, columns)) == rows
        assert made == count

    return job


@pytest.mark.scaling
@pytest.mark.slow
def test_clipping_fit_and_replay_scale_when_rows_double() -> None:
    scaling.check_time_scales(lambda rows: _clipping_job(rows, 4), scaling.ROWS)


@pytest.mark.scaling
@pytest.mark.slow
def test_clipping_fit_and_replay_scale_with_columns_and_keep_a_flat_peak() -> None:
    def job_at(count: int) -> Callable[[], None]:
        return _clipping_job(scaling.ROWS[0], count)

    scaling.check_time_scales(job_at, (4, 8))
    scaling.check_peak_flat(job_at, (4, 8))


def _bin_candidate_job(rows: int, counts: tuple[int, ...]) -> Callable[[], None]:
    columns = {"amount": np.random.default_rng(21).normal(size=rows)}
    units = np.arange(rows) // 4
    training = np.arange(rows) % 5 != 0

    def job() -> None:
        for count in counts:
            bins, = features.fit_features(
                columns, {"amount": "numeric"}, training, missing_share=WAS_MISSING_SHARE,
                selected={"amount": ("quantile bins",)}, quantile_bins=count,
                units=units, minimum_bin_units=10,
            )
            assert len(bins.parameters["edges"]) == count + 1
            assert len(features.apply_feature(bins, columns)) == rows

    return job


@pytest.mark.scaling
@pytest.mark.slow
def test_quantile_bin_candidates_scale_with_rows_and_candidate_count() -> None:
    counts = (4, 8, 16, 32)
    scaling.check_time_scales(lambda rows: _bin_candidate_job(rows, counts[:2]), scaling.ROWS)

    def job_at(count: int) -> Callable[[], None]:
        return _bin_candidate_job(scaling.ROWS[0], counts[:count])

    scaling.check_time_scales(job_at, (2, 4))
    scaling.check_peak_flat(job_at, (2, 4))


@pytest.mark.scaling
@pytest.mark.slow
def test_spline_replay_bounds_working_memory_as_rows_double() -> None:
    spline = features.FittedFeature(
        name="splines", columns=("amount",), parameters={"knots": (0.0, 1.0, 2.0, 3.0)},
    )

    def job_at(rows: int) -> Callable[[], np.ndarray]:
        columns = {"amount": np.linspace(-1, 4, rows)}
        columns["amount"][::7] = np.nan

        def job() -> np.ndarray:
            return features.apply_feature(spline, columns, spline_batch_rows=25_000)

        return job

    scaling.check_time_scales(job_at, scaling.ROWS)
    working_peaks = []
    for rows in scaling.ROWS:
        job = job_at(rows)
        tracemalloc.start()
        try:
            basis = job()
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        assert basis.shape == (rows, 6)
        working_peak = peak - basis.nbytes
        working_peaks.append(working_peak)
        print(f"Spline replay at {rows:,} rows: {basis.nbytes:,} output bytes, "
              f"{working_peak:,} traced working bytes")
    assert working_peaks[1] <= scaling.FLAT_PEAK_GROWTH * working_peaks[0]

