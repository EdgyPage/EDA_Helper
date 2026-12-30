"""The comparison with the best level: each level against the best by Hsu's MCB, the overall
test, each level's spread, the four readings, the mismatch and the folding of many levels.

Every test goes through `best_level.comparison_with_best`, the one function effects,
experiment and explore call, on synthetic levels with a planted best and a planted steadiest.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest

from eda_helper import best_level
from scaling import ROWS, check_peak_flat, check_time_scales

LEVEL = 0.95
READINGS = {"Benchmark", "Erratic best", "Steady but off target", "Improvement candidate"}


def _numbers(plan: dict[str, tuple[float, float, int]], seed: int = 3
             ) -> tuple[np.ndarray, np.ndarray]:
    """A number Target and its levels: for each level its mean, standard deviation and rows."""
    rng = np.random.default_rng(seed)
    values = [rng.normal(mean, sd, rows) for mean, sd, rows in plan.values()]
    levels = [np.full(rows, name, dtype=object) for name, (_, _, rows) in plan.items()]
    return np.concatenate(values), np.concatenate(levels)


def _rates(plan: dict[str, tuple[float, int]], seed: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """A yes/no Target and its levels: for each level its rate and rows."""
    rng = np.random.default_rng(seed)
    values = [rng.random(rows) < rate for rate, rows in plan.values()]
    levels = [np.full(rows, name, dtype=object) for name, (_, rows) in plan.items()]
    return np.concatenate(values), np.concatenate(levels)


def _row(result: best_level.BestLevelComparison, name: str) -> pd.Series:
    table = result.table
    return table.loc[table["level"] == name].iloc[0]


def _tied_for_best(result: best_level.BestLevelComparison) -> set[str]:
    return set(result.table.loc[result.table["tied_for_best"], "level"])


def _tied_for_consistent(result: best_level.BestLevelComparison) -> set[str]:
    return set(result.table.loc[result.table["tied_for_consistent"], "level"])


# The best level by Hsu's MCB

def test_a_planted_best_is_found_and_a_level_within_noise_of_it_is_tied() -> None:
    values, levels = _numbers({"A": (10, 1, 400), "B": (10, 1, 400), "C": (8, 1, 400),
                               "D": (7, 1, 400)})
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    assert result.best in {"A", "B"}
    assert result.reference == result.best
    assert _tied_for_best(result) == {"A", "B"}


def test_lower_is_better_picks_the_lowest_level() -> None:
    values, levels = _numbers({"A": (5, 1, 300), "B": (7, 1, 300), "C": (9, 1, 300)})
    result = best_level.comparison_with_best(values, levels, better="lower", level=LEVEL)
    assert result.best == "A"
    assert _tied_for_best(result) == {"A"}


def test_each_difference_is_against_the_best_inside_its_interval() -> None:
    values, levels = _numbers({"A": (10, 1, 400), "B": (8, 1, 400), "C": (6, 1, 400)})
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    best = _row(result, "A")
    assert best["difference"] == pytest.approx(0)
    for name in ("B", "C"):
        row = _row(result, name)
        assert row["estimate"] == pytest.approx(values[levels == name].mean())
        assert row["difference"] == pytest.approx(row["estimate"] - best["estimate"])
        assert row["low"] < row["difference"] < row["high"]
        assert row["high"] < 0
        assert not row["tied_for_best"]


def test_a_level_is_tied_for_best_exactly_when_its_interval_reaches_zero() -> None:
    values, levels = _numbers({"A": (10, 2, 30), "B": (9.6, 2, 30), "C": (9, 2, 30),
                               "D": (6, 2, 30)}, seed=11)
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    table = result.table
    reaches = (table["low"] <= 0) & (table["high"] >= 0)
    assert table["tied_for_best"].tolist() == reaches.tolist()


def test_mcb_widens_each_interval_as_the_comparisons_grow() -> None:
    # Every level shares one noise pattern, so only the count of comparisons changes the
    # width of B's interval against the best, A.
    noise = np.random.default_rng(7).standard_normal(50)
    noise = (noise - noise.mean()) / noise.std()

    def result_with(extra: int) -> best_level.BestLevelComparison:
        means = {"A": 10.0, "B": 9.5, **{f"X{i}": 5.0 for i in range(extra)}}
        values = np.concatenate([mean + noise for mean in means.values()])
        levels = np.repeat(np.array(list(means), dtype=object), noise.size)
        return best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)

    few, many = result_with(1), result_with(5)
    width = lambda result: _row(result, "B")["high"] - _row(result, "B")["low"]  # noqa: E731
    assert width(many) > width(few)


def test_a_rate_target_finds_its_best_level() -> None:
    values, levels = _rates({"A": (0.10, 2000), "B": (0.20, 2000), "C": (0.30, 2000)})
    result = best_level.comparison_with_best(values, levels, better="lower", level=LEVEL)
    assert result.best == "A"
    assert _tied_for_best(result) == {"A"}
    assert _row(result, "C")["estimate"] == pytest.approx(values[levels == "C"].mean())


def test_with_no_better_the_most_rows_level_is_the_reference_and_none_is_best() -> None:
    values, levels = _numbers({"A": (5, 1, 100), "B": (6, 1, 300), "C": (7, 1, 200)})
    result = best_level.comparison_with_best(values, levels, better=None, level=LEVEL)
    assert result.best is None
    assert result.reference == "B"
    assert not result.table["tied_for_best"].any()
    assert _row(result, "B")["difference"] == pytest.approx(0)
    assert any("better" in warning for warning in result.warnings)


# The overall test

def test_a_level_named_beforehand_is_the_reference_whichever_is_best() -> None:
    values, levels = _numbers({"A": (10, 1, 300), "B": (8, 1, 300), "C": (6, 1, 400)})
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL,
                                             reference="C")
    assert (result.reference, result.best) == ("C", None)
    assert result.warnings == []
    assert _tied_for_best(result) == set()
    # With no direction the most rows' level is the reference, which is C here too.
    same = best_level.comparison_with_best(values, levels, better=None, level=LEVEL)
    pd.testing.assert_frame_equal(result.table, same.table)


def test_the_overall_test_reads_whether_the_levels_differ_and_counts_the_comparisons() -> None:
    noise = np.random.default_rng(2).standard_normal(80)
    same_values = np.concatenate([noise, noise, noise, noise])
    levels = np.repeat(np.array(["A", "B", "C", "D"], dtype=object), noise.size)
    same = best_level.comparison_with_best(same_values, levels, better="higher", level=LEVEL)
    apart = best_level.comparison_with_best(same_values + np.repeat([0, 1, 2, 3], noise.size),
                                            levels, better="higher", level=LEVEL)
    assert same.overall_p > 0.5
    assert apart.overall_p < 0.001
    assert same.comparisons == apart.comparisons == 3


# Spread

def test_a_number_targets_spread_is_each_levels_standard_deviation() -> None:
    values, levels = _numbers({"A": (5, 0.5, 300), "B": (5, 0.55, 300), "C": (5, 2, 300),
                               "D": (5, 3, 300)})
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    for name in "ABCD":
        row = _row(result, name)
        assert row["spread"] == pytest.approx(values[levels == name].std(ddof=1))
        assert row["spread_low"] < row["spread"] < row["spread_high"]
    assert result.most_consistent in {"A", "B"}
    assert _tied_for_consistent(result) == {"A", "B"}
    assert result.spread_note == ""


def test_a_rate_with_no_spread_by_says_stability_cannot_be_read_and_how_to_name_one() -> None:
    values, levels = _rates({"A": (0.1, 500), "B": (0.2, 500)})
    result = best_level.comparison_with_best(values, levels, better="lower", level=LEVEL)
    assert result.table["spread"].isna().all()
    assert result.most_consistent is None
    assert not result.mismatch
    assert "spread_by" in result.spread_note


def test_a_rates_spread_is_across_the_periods_of_spread_by() -> None:
    values, levels = _rates({"A": (0.1, 2000), "B": (0.3, 2000)})
    periods = np.tile(np.arange(20), values.size // 20)
    result = best_level.comparison_with_best(values, levels, better="lower", level=LEVEL,
                                             spread_by=periods)
    by_period = pd.DataFrame({"level": levels, "period": periods, "value": values})
    expected = by_period.groupby(["level", "period"])["value"].mean().groupby("level").std()
    for name in "AB":
        assert _row(result, name)["spread"] == pytest.approx(expected[name])
    assert result.spread_note == ""


def test_a_number_targets_spread_by_reads_spread_across_periods_in_place_of_rows() -> None:
    values, levels = _numbers({"A": (5, 1, 600), "B": (6, 3, 600)})
    periods = np.tile(np.arange(30), values.size // 30)
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL,
                                             spread_by=periods)
    by_period = pd.DataFrame({"level": levels, "period": periods, "value": values})
    expected = by_period.groupby(["level", "period"])["value"].mean().groupby("level").std()
    for name in "AB":
        assert _row(result, name)["spread"] == pytest.approx(expected[name])


def test_the_adjusted_spread_reads_what_the_callers_adjustment_leaves() -> None:
    rng = np.random.default_rng(9)
    levels = np.repeat(np.array(["A", "B", "C"], dtype=object), 400)
    explained = rng.normal(0, 4, levels.size)
    left = rng.normal(0, 1, levels.size)
    values = np.select([levels == "A", levels == "B"], [10, 8], 6) + explained + left
    adjusted = values - explained
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL,
                                             adjusted=adjusted)
    for name in "ABC":
        row = _row(result, name)
        assert row["spread"] == pytest.approx(values[levels == name].std(ddof=1))
        assert row["adjusted_spread"] == pytest.approx(adjusted[levels == name].std(ddof=1))
        assert row["adjusted_spread"] < row["spread"]


def test_with_no_adjustment_the_adjusted_spread_is_empty() -> None:
    values, levels = _numbers({"A": (5, 1, 100), "B": (6, 1, 100)})
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    assert result.table["adjusted_spread"].isna().all()


# The four readings and the mismatch

def test_each_level_gets_its_shift_and_spread_reading() -> None:
    values, levels = _numbers({"A": (10, 0.5, 500), "B": (10, 3, 500), "C": (6, 0.55, 500),
                               "D": (6, 3, 500)})
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    readings = dict(zip(result.table["level"], result.table["reading"]))
    assert readings == {"A": "Benchmark", "B": "Erratic best", "C": "Steady but off target",
                        "D": "Improvement candidate"}
    assert set(readings.values()) <= READINGS
    assert not result.mismatch


def test_a_clear_mismatch_between_best_and_most_consistent_is_flagged() -> None:
    values, levels = _numbers({"X": (10, 3, 400), "Y": (5, 0.5, 400), "Z": (5, 3, 400)})
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    assert result.best == "X"
    assert result.most_consistent == "Y"
    assert result.mismatch


def test_a_mismatch_within_noise_is_not_flagged() -> None:
    values, levels = _numbers({"X": (10, 2, 8), "Y": (9.5, 1.5, 8), "Z": (9, 2, 8)}, seed=4)
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    assert not result.mismatch


# Many levels

def _many_levels(count: int, first_rows: int = 200) -> tuple[np.ndarray, np.ndarray]:
    """`count` levels L0, L1, ..., each with ten rows fewer than the one before, the folded
    ones clearly worse so the best is among the levels kept."""
    plan = {f"L{i}": (10.0 - (i >= best_level.LEVELS_KEPT) * 5, 1.0, first_rows - 10 * i)
            for i in range(count)}
    return _numbers(plan)


def test_more_than_eight_levels_keep_the_seven_with_most_rows_and_fold_the_rest() -> None:
    values, levels = _many_levels(10)
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    kept = [f"L{i}" for i in range(best_level.LEVELS_KEPT)]
    assert list(result.table["level"]) == [*kept, best_level.OTHER_LEVEL]
    assert len(result.table) == best_level.LEVELS_SHOWN
    assert result.folded == ["L7", "L8", "L9"]
    folded_rows = int(np.isin(levels, ["L7", "L8", "L9"]).sum())
    assert _row(result, best_level.OTHER_LEVEL)["rows"] == folded_rows
    assert any(all(name in warning for name in result.folded) for warning in result.warnings)
    assert result.comparisons == best_level.LEVELS_SHOWN - 1


def test_one_line_says_why_other_is_never_named_best() -> None:
    # "Other" mixes levels, so a name there would be meaningless (the user's answer of
    # 2026-12-09, Q18); one line says so wherever levels are folded into it.
    values, levels = _many_levels(10)
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    said = [warning for warning in result.warnings
            if f'"{best_level.OTHER_LEVEL}"' in warning and "never" in warning
            and "best" in warning]
    assert len(said) == 1, result.warnings


def test_the_levels_the_run_file_lists_are_kept_and_the_rest_folded() -> None:
    values, levels = _many_levels(10)
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL,
                                             keep_levels=["L9", "L8"])
    assert set(result.table["level"]) == {"L9", "L8", best_level.OTHER_LEVEL}
    assert sorted(result.folded) == sorted(f"L{i}" for i in range(8))
    assert result.warnings


def test_a_few_levels_fold_nothing_and_warn_of_nothing() -> None:
    values, levels = _numbers({"A": (10, 1, 100), "B": (9, 1, 100)})
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    assert list(result.table["level"]) == ["A", "B"]
    assert result.folded == []
    assert result.warnings == []


def test_a_level_with_one_row_is_compared_without_a_refusal() -> None:
    values, levels = _numbers({"A": (10, 1, 100), "B": (9, 1, 100), "C": (5, 1, 1)})
    result = best_level.comparison_with_best(values, levels, better="higher", level=LEVEL)
    assert np.isnan(_row(result, "C")["spread"])
    assert result.best == "A"


# Scaling

def _scaling_job(rows: int, level_count: int = 8, period_count: int = 50
                 ) -> Callable[[], object]:
    rng = np.random.default_rng(1)
    levels = rng.integers(0, level_count, rows).astype(str).astype(object)
    values = rng.random(rows) < 0.2
    periods = rng.integers(0, period_count, rows)
    adjusted = values - rng.random(rows) * 0.1
    return lambda: best_level.comparison_with_best(values, levels, better="lower", level=LEVEL,
                                                   adjusted=adjusted, spread_by=periods)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_comparison_time_scales_as_rows_double() -> None:
    check_time_scales(_scaling_job, ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_comparison_scales_and_its_peak_stays_flat_as_the_levels_double() -> None:
    def job_at(count: int) -> Callable[[], object]:
        return _scaling_job(ROWS[0], level_count=count)
    check_time_scales(job_at, (500, 1000))
    check_peak_flat(job_at, (500, 1000))


@pytest.mark.slow
@pytest.mark.scaling
def test_the_comparison_scales_and_its_peak_stays_flat_as_the_periods_double() -> None:
    def job_at(count: int) -> Callable[[], object]:
        return _scaling_job(ROWS[0], period_count=count)
    check_time_scales(job_at, (500, 1000))
    check_peak_flat(job_at, (500, 1000))
