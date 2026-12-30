"""Predictor drift between Split parts and calendar years."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping

import numpy as np
import pandas as pd
import pytest
import scaling

from eda_helper import drift, intervals, understanding
from eda_helper.split import CONFIRMATION, TRAINING, VALIDATION


class _GuardedColumns(Mapping[str, pd.Series]):
    """Expose names as a column reader would and catch any request for outcomes."""

    def __init__(self, predictors: dict[str, pd.Series]) -> None:
        self.predictors = predictors

    def __getitem__(self, name: str) -> pd.Series:
        if name in ("target", "confirmation_score"):
            pytest.fail(f"Drift tried to read {name}.")
        return self.predictors[name]

    def __iter__(self) -> Iterator[str]:
        yield from self.predictors
        yield "target"
        yield "confirmation_score"

    def __len__(self) -> int:
        return len(self.predictors) + 2


def test_psi_uses_training_deciles_for_numbers() -> None:
    training = np.arange(100)
    validation = np.repeat(np.arange(5, 100, 10), [18, 2] + [10] * 8)
    columns = {"wait": pd.Series(np.concatenate((training, validation, training)))}
    part = np.repeat([TRAINING, VALIDATION, CONFIRMATION], 100)

    result = drift.psi_between_parts(columns, ["wait"], part)

    # The Training bins each have 10%. Validation moves 8 points from the second bin
    # to the first, contributing 0.08 ln(1.8) - 0.08 ln(0.2). The rest contribute zero.
    table = result.table.set_index(["reference", "comparison", "predictor"])
    assert len(table) == 2
    validation_row = table.loc[("training", "validation", "wait"), :]
    assert validation_row["psi"] == pytest.approx(0.1757779662)
    assert validation_row["reading"] == "moderate"
    confirmation_row = table.loc[("training", "confirmation", "wait"), :]
    assert confirmation_row["psi"] == pytest.approx(0)
    assert confirmation_row["reading"] == "stable"


def test_psi_uses_category_levels_and_reports_the_predictor_parts_read() -> None:
    site = pd.Categorical(["north", "south"] * 5 + ["north"] * 6 + ["south"] * 4
                          + ["north"] * 8 + ["south"] * 2)
    columns = _GuardedColumns({"site": pd.Series(site)})
    part = np.repeat([TRAINING, VALIDATION, CONFIRMATION], 10)

    result = drift.psi_between_parts(columns, ["site"], part)

    table = result.table.set_index(["reference", "comparison", "predictor"])
    assert len(table) == 2
    validation_row = table.loc[("training", "validation", "site"), :]
    assert validation_row["psi"] == pytest.approx(0.0405465108)
    assert validation_row["reading"] == "stable"
    confirmation_row = table.loc[("training", "confirmation", "site"), :]
    assert confirmation_row["psi"] == pytest.approx(0.4158883083)
    assert confirmation_row["reading"] == "large"
    assert set(result.parts_read) == {"training", "validation", "confirmation"}


def test_psi_compares_each_year_to_the_earliest_and_points_to_periods() -> None:
    dates = pd.Series(pd.to_datetime(np.repeat(["2023-04-01", "2021-09-01", "2022-04-01"],
                                               10)))
    site = pd.Categorical(["north"] * 8 + ["south"] * 2 + ["north", "south"] * 5
                          + ["north"] * 7 + ["south"] * 3)

    result = drift.psi_between_years({"site": pd.Series(site)}, ["site"], dates)

    table = result.table.set_index(["reference", "comparison", "predictor"])
    assert len(table) == 2
    assert table.loc[(2021, 2022, "site"), "psi"] == pytest.approx(0.1694595721)
    assert table.loc[(2021, 2023, "site"), "psi"] == pytest.approx(0.4158883083)
    assert any("periods" in sentence.lower() for sentence in result.sentences)


@pytest.mark.parametrize(("shifted_part", "shifted_name", "alike_name"), [
    (VALIDATION, "validation", "confirmation"),
    (CONFIRMATION, "confirmation", "validation"),
])
def test_adversarial_validation_names_the_shift_only_for_the_distinguishable_part(
        shifted_part: int, shifted_name: str, alike_name: str) -> None:
    rng = np.random.default_rng(42)
    part = np.repeat([TRAINING, VALIDATION, CONFIRMATION], 700)
    columns = {f"noise_{number}": pd.Series(rng.normal(size=len(part))) for number in range(6)}
    columns["wait"] = pd.Series(rng.normal(size=len(part)) + 8 * (part == shifted_part))
    source = _GuardedColumns(columns) if shifted_part == CONFIRMATION else columns

    result = drift.adversarial_validation_of(source, list(columns), part, seed=17)

    table = result.table.set_index(["reference", "comparison"])
    assert len(table) == 2
    shifted = table.loc[("training", shifted_name), :]
    assert shifted["auc"] > 0.9
    assert len(shifted["predictors"]) == 5
    assert shifted["predictors"][0] == "wait"
    alike = table.loc[("training", alike_name), :]
    assert alike["auc"] == pytest.approx(0.5, abs=0.15)
    assert len(alike["predictors"]) == 0
    assert set(result.parts_read) == {"training", "validation", "confirmation"}


def test_adversarial_importance_ranks_the_drops_without_resampling_units(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(42)
    part = np.repeat([TRAINING, VALIDATION], 700)
    columns = {f"noise_{number}": pd.Series(rng.normal(size=len(part))) for number in range(3)}
    columns["wait"] = pd.Series(rng.normal(size=len(part)) + 2 * (part == VALIDATION))
    columns["age"] = pd.Series(rng.normal(size=len(part)) + (part == VALIDATION))
    measured = understanding.permutation_importances_of
    drawn = []
    batches = intervals.unit_count_batches

    def counted_batches(units: int, rows: int, draws: int, seed: int) -> Iterator[np.ndarray]:
        drawn.append(draws)
        return batches(units, rows, draws, seed)

    monkeypatch.setattr(intervals, "unit_count_batches", counted_batches)

    def ranked() -> list[str]:
        report = drift.adversarial_validation_of(columns, list(columns), part, seed=17)
        return report.table.set_index("comparison").loc["validation", "predictors"]

    found = ranked()
    assert drawn == []
    assert found[:2] == ["wait", "age"]
    monkeypatch.setattr(understanding, "permutation_importances_of",
                        lambda fit, rows, **_: measured(fit, rows))
    assert ranked() == found
    assert drawn == [500] * len(columns)


def _sized_columns(rows: int, width: int) -> tuple[dict[str, pd.Series], np.ndarray]:
    """Keep the parts alike and build the Predictor columns before measuring."""
    part = np.arange(rows) % 3
    position_in_part = np.arange(rows) // 3
    columns = {f"predictor_{number}": pd.Series(position_in_part % (number + 11))
               for number in range(width)}
    return columns, part


def _psi_job(rows: int, width: int) -> Callable[[], None]:
    columns, part = _sized_columns(rows, width)
    predictors = list(columns)

    def run() -> None:
        result = drift.psi_between_parts(columns, predictors, part)
        assert len(result.table) == 2 * width

    return run


@pytest.mark.slow
@pytest.mark.scaling
def test_psi_runtime_tracks_rows_and_predictors() -> None:
    scaling.check_time_scales(lambda rows: _psi_job(rows, 8), scaling.ROWS)
    scaling.check_time_scales(lambda width: _psi_job(scaling.ROWS[0], width), (8, 16))


@pytest.mark.slow
@pytest.mark.scaling
def test_psi_peak_stays_flat_when_predictors_double() -> None:
    scaling.check_peak_flat(lambda width: _psi_job(scaling.ROWS[0], width), (8, 16))


@pytest.mark.slow
@pytest.mark.scaling
def test_adversarial_work_is_capped_as_pair_population_doubles() -> None:
    def job_at(pair_rows: int) -> Callable[[], None]:
        columns, part = _sized_columns(3 * pair_rows // 2, 2)
        predictors = list(columns)

        def run() -> None:
            result = drift.adversarial_validation_of(columns, predictors, part, seed=17)
            assert set(result.samples) == {"validation", "confirmation"}
            for sample in result.samples.values():
                assert sample.population == pair_rows
                assert sample.size == len(sample.rows) == 200_000
                assert sample.seed == 17

        return run

    # Both fits use real boosting. The nearly identical parts keep permutation scoring
    # out of this timing. Pair populations double above the cap and fit samples stay fixed.
    scaling.check_time_scales(job_at, scaling.ROWS)


def test_an_adversarial_fit_failure_leaves_the_other_comparison_readable() -> None:
    rows = 14_000
    part = np.repeat([TRAINING, VALIDATION, CONFIRMATION], [rows, 2, 256])
    predictor = (np.arange(len(part)) % 2).astype(float)

    report = drift.adversarial_validation_of({"site": pd.Series(predictor)}, ["site"],
                                             part, seed=7)
    comparisons = report.table.set_index("comparison")
    validation = comparisons.loc["validation"]
    if pd.isna(validation["auc"]):
        assert "could not fit" in validation["reason"]
        assert validation["fit_rows"] == 0
    else:
        assert 0 <= validation["auc"] <= 1
        assert validation["score_rows"] > 0
    confirmation = comparisons.loc["confirmation"]
    assert 0 <= confirmation["auc"] <= 1
    assert confirmation["fit_rows"] > 0


def test_adversarial_importance_keeps_the_only_rare_row_in_its_capped_sample() -> None:
    part = np.repeat([TRAINING, VALIDATION], [140_000, 5])
    columns = {"constant": pd.Series(np.zeros(len(part))),
               "shift": pd.Series((np.arange(len(part)) >= 139_000).astype(float))}

    report = drift.adversarial_validation_of(columns, ["constant", "shift"], part, seed=7)
    comparison = report.table.set_index("comparison").loc["validation"]
    assert comparison["auc"] > 0.99
    assert comparison["predictors"][0] == "shift"
    held_out = report.importance_samples["validation"]
    assert held_out.population == comparison["score_rows"] == 28_001
    assert held_out.size == len(np.unique(held_out.rows)) == 20_000
    assert held_out.rows[-1] == 28_000
    assert held_out.seed == 7
    assert "stratified" in held_out.method


def test_a_year_has_no_decimal_where_a_row_has_no_date() -> None:
    dates = pd.Series(pd.to_datetime(["2024-03-01"] * 10 + ["2025-03-01"] * 10 + [None]))
    site = pd.Series(pd.Categorical(["north", "south"] * 10 + ["north"]))
    table = drift.psi_between_years({"site": site}, ["site"], dates).table
    assert [str(year) for year in (*table["reference"], *table["comparison"])] == [
        "2024", "2025"]
