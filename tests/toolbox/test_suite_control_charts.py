"""The control charts table, `eda_helper/suite_control_charts.py`: each chart's limits held to
NIST's worked examples where NIST gives one, and to NIST's formulas with its published
constants where it doesn't; the constants computed in code held to the published tables; each
run rule held to a pattern planted in synthetic data; and no word of defects or spec limits."""

from __future__ import annotations

import ast
import dataclasses
import math
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda_helper import suite_control_charts as charts
from eda_helper.refusals import Refused
from eda_helper.text import number_text

import scaling

REPO = Path(__file__).resolve().parents[2]
GUIDE = REPO / "docs" / "guide"

# NIST/SEMATECH e-Handbook of Statistical Methods, section 6.3.2.1: A2, D3 and D4 by subgroup
# size, as printed.
NIST_A2_D3_D4 = {2: (1.880, 0, 3.267), 3: (1.023, 0, 2.575), 4: (0.729, 0, 2.282),
                 5: (0.577, 0, 2.115), 6: (0.483, 0, 2.004), 7: (0.419, 0.076, 1.924),
                 8: (0.373, 0.136, 1.864), 9: (0.337, 0.184, 1.816),
                 10: (0.308, 0.223, 1.777)}
# Wikipedia, "Unbiased estimation of standard deviation": c4 by subgroup size, as printed.
WIKIPEDIA_C4 = {2: 0.7978845608, 3: 0.8862269255, 4: 0.9213177319, 5: 0.9399856030,
                6: 0.9515328619, 7: 0.9593687891, 8: 0.9650304561, 9: 0.9693106998,
                10: 0.9726592741, 100: 0.9974779761}

# NIST 6.3.2.2: the flow rate of the first 10 batches of a new process.
NIST_FLOW_RATES = np.array([49.6, 47.6, 49.9, 51.3, 47.8, 51.2, 52.6, 52.4, 53.6, 52.1])
# NIST 6.3.3.1: the count on each of 25 wafers, one wafer to a subgroup.
NIST_WAFER_COUNTS = np.array([16, 14, 28, 16, 12, 20, 10, 12, 10, 17, 19, 17, 14, 16, 15, 13,
                              14, 16, 11, 20, 11, 19, 16, 31, 13])
# NIST 6.3.3.2: the share of 50 chips flagged on each of 30 wafers.
NIST_SHARES = np.array([0.24, 0.30, 0.16, 0.20, 0.08, 0.14, 0.32, 0.18, 0.28, 0.20, 0.10,
                        0.12, 0.34, 0.24, 0.44, 0.16, 0.20, 0.10, 0.26, 0.22, 0.40, 0.36,
                        0.48, 0.30, 0.18, 0.24, 0.14, 0.26, 0.18, 0.12])
NIST_CHIPS_PER_WAFER = 50

RULE_1 = "western_electric_1"


def _one_value_each(values: np.ndarray) -> np.ndarray:
    """A subgroup label for each value, one value to each subgroup, in time order."""
    return np.arange(len(values))


def _rows_of_yes_and_no(shares: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """Rows of 1 (yes) and 0 (no), `size` to a subgroup, with each subgroup's share of yes as
    `shares` gives it, and each row's subgroup label."""
    values = []
    for share in shares:
        yes = round(share * size)
        values += [1] * yes + [0] * (size - yes)
    return np.array(values), np.repeat(np.arange(len(shares)), size)


def _subgroups_with_means(means: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Subgroups of three values each, `mean - 1`, `mean` and `mean + 1`: each subgroup's mean
    as `means` gives it, and each subgroup's range 2."""
    values = np.concatenate([[mean - 1.0, mean, mean + 1.0] for mean in means])
    return values, np.repeat(np.arange(len(means)), 3)


# For `_subgroups_with_means`: every range is 2, so the spread of one value is 2 / d2(3), and
# of a subgroup's mean that over the square root of 3.
SIGMA_OF_A_MEAN_OF_THREE = 2 / 1.6925687506432688 / math.sqrt(3)


def _means_at(z_scores: list[float]) -> np.ndarray:
    """Subgroup means that sit `z_scores` sigmas from the centre line, where the pattern is
    followed by its mirror image so the centre line lands at 0."""
    pattern = np.array(z_scores) * SIGMA_OF_A_MEAN_OF_THREE
    return np.concatenate([pattern, -pattern])


# The constants, computed in code


def test_a2_d3_and_d4_match_nist_s_published_table() -> None:
    for size, (a2, d3, d4) in NIST_A2_D3_D4.items():
        d2_value = charts.d2(size)
        d3_value = charts.d3(size)
        assert 3 / (d2_value * math.sqrt(size)) == pytest.approx(a2, abs=0.0006)
        assert max(0.0, 1 - 3 * d3_value / d2_value) == pytest.approx(d3, abs=0.0006)
        assert 1 + 3 * d3_value / d2_value == pytest.approx(d4, abs=0.0006)


def test_d2_for_two_values_is_its_exact_value() -> None:
    # The expected range of two standard normal values is 2 / sqrt(pi), the 1.128 NIST rounds.
    assert charts.d2(2) == pytest.approx(2 / math.sqrt(math.pi), rel=1e-10)


def test_c4_matches_the_published_table() -> None:
    for size, c4 in WIKIPEDIA_C4.items():
        # Wikipedia prints c4(7) as 0.9593687891; its exact value, (15 / 16) sqrt(pi / 3), is
        # 0.95936878870, so the table is held to 1e-9.
        assert charts.c4(size) == pytest.approx(c4, abs=1e-9)
    assert charts.c4(7) == pytest.approx(15 / 16 * math.sqrt(math.pi / 3), rel=1e-12)


def test_a_constant_for_fewer_than_two_values_is_refused() -> None:
    with pytest.raises(Refused, match="at least 2"):
        charts.d2(1)


# Each chart against NIST's worked example, or NIST's formulas where it gives none


def test_the_i_mr_chart_matches_nist_s_flow_rate_example() -> None:
    chart = charts.i_mr_chart(NIST_FLOW_RATES, _one_value_each(NIST_FLOW_RATES), rules=[])
    individuals, moving_ranges = chart.panels
    assert individuals.statistic == "value"
    assert moving_ranges.statistic == "moving range"
    assert individuals.center == pytest.approx(np.full(10, 50.81))
    # NIST divides by d2 rounded to 1.128; the exact d2 moves the limits by under 0.002.
    assert individuals.upper == pytest.approx(np.full(10, 55.8041), abs=0.002)
    assert individuals.lower == pytest.approx(np.full(10, 45.8159), abs=0.002)
    assert np.isnan(moving_ranges.points[0])
    assert moving_ranges.points[1:] == pytest.approx([2.0, 2.3, 1.4, 3.5, 3.4, 1.4, 0.2, 1.2,
                                                      1.5])
    assert moving_ranges.center[1:] == pytest.approx(np.full(9, 1.8778), abs=1e-4)
    assert moving_ranges.upper[1:] == pytest.approx(np.full(9, 3.267 * 1.8778), abs=0.002)
    assert moving_ranges.lower[1:] == pytest.approx(np.zeros(9))
    # NIST: no point falls outside the limits.
    assert individuals.signals == {RULE_1: []} and moving_ranges.signals == {RULE_1: []}


def test_the_c_chart_matches_nist_s_wafer_example_and_rule_1_flags_wafer_24() -> None:
    chart = charts.c_chart(NIST_WAFER_COUNTS, _one_value_each(NIST_WAFER_COUNTS), rules=[])
    (counts,) = chart.panels
    assert counts.statistic == "count"
    assert counts.center == pytest.approx(np.full(25, 16.0))
    assert counts.upper == pytest.approx(np.full(25, 28.0))
    assert counts.lower == pytest.approx(np.full(25, 4.0))
    # Wafer 3's 28 sits on the upper limit, not beyond it; wafer 24's 31 is beyond.
    assert counts.signals == {RULE_1: [23]}


def test_the_p_chart_follows_nist_s_formulas_on_its_example() -> None:
    values, subgroups = _rows_of_yes_and_no(NIST_SHARES, NIST_CHIPS_PER_WAFER)
    chart = charts.p_chart(values, subgroups, rules=[])
    (shares,) = chart.panels
    p_bar = NIST_SHARES.sum() / 30
    half_width = 3 * math.sqrt(p_bar * (1 - p_bar) / NIST_CHIPS_PER_WAFER)
    assert shares.statistic == "share of yes"
    assert shares.points == pytest.approx(NIST_SHARES)
    assert shares.center == pytest.approx(np.full(30, p_bar))
    assert shares.upper == pytest.approx(np.full(30, p_bar + half_width))
    assert shares.lower == pytest.approx(np.full(30, p_bar - half_width))
    # Wafers 15 (0.44) and 23 (0.48) are above p-bar + 3 sigma, about 0.410.
    assert shares.signals == {RULE_1: [14, 22]}
    assert list(chart.sizes) == [50] * 30


def test_the_p_chart_takes_subgroups_of_different_sizes() -> None:
    values = np.array([1, 0, 0, 0] + [1, 1, 0, 0, 0, 0, 0, 0] + [1, 0])
    subgroups = np.repeat([0, 1, 2], [4, 8, 2])
    (shares,) = charts.p_chart(values, subgroups, rules=[]).panels
    p_bar = 4 / 14
    assert shares.points == pytest.approx([0.25, 0.25, 0.5])
    assert shares.upper == pytest.approx(
        [p_bar + 3 * math.sqrt(p_bar * (1 - p_bar) / size) for size in (4, 8, 2)])
    assert shares.lower == pytest.approx(np.zeros(3))


def test_the_np_chart_follows_its_formulas_on_nist_s_p_example() -> None:
    values, subgroups = _rows_of_yes_and_no(NIST_SHARES, NIST_CHIPS_PER_WAFER)
    (counts,) = charts.np_chart(values, subgroups, rules=[]).panels
    p_bar = NIST_SHARES.sum() / 30
    np_bar = NIST_CHIPS_PER_WAFER * p_bar
    half_width = 3 * math.sqrt(np_bar * (1 - p_bar))
    assert counts.statistic == "count of yes"
    assert counts.points == pytest.approx(NIST_SHARES * NIST_CHIPS_PER_WAFER)
    assert counts.center == pytest.approx(np.full(30, np_bar))
    assert counts.upper == pytest.approx(np.full(30, np_bar + half_width))
    assert counts.lower == pytest.approx(np.full(30, np_bar - half_width))


def test_the_np_chart_refuses_subgroups_of_different_sizes() -> None:
    with pytest.raises(Refused, match="the p chart"):
        charts.np_chart(np.array([1, 0, 0, 1, 0]), np.array([0, 0, 1, 1, 1]), rules=[])


def test_the_u_chart_has_limits_for_each_subgroup_s_size() -> None:
    # Four weeks of 2, 4, 5 and 9 rows, each row a count.
    counts = [np.array([1, 2]), np.array([0, 1, 1, 2]), np.array([3, 0, 1, 0, 1]),
              np.array([1, 0, 0, 2, 1, 0, 1, 2, 1])]
    values = np.concatenate(counts)
    subgroups = np.repeat(np.arange(4), [2, 4, 5, 9])
    (per_row,) = charts.u_chart(values, subgroups, rules=[]).panels
    u_bar = values.sum() / 20
    assert per_row.statistic == "count per row"
    assert per_row.points == pytest.approx([1.5, 1.0, 1.0, 8 / 9])
    assert per_row.center == pytest.approx(np.full(4, u_bar))
    assert per_row.upper == pytest.approx(
        [u_bar + 3 * math.sqrt(u_bar / size) for size in (2, 4, 5, 9)])
    assert per_row.lower == pytest.approx(
        [max(0.0, u_bar - 3 * math.sqrt(u_bar / size)) for size in (2, 4, 5, 9)])


def test_the_c_chart_refuses_subgroups_of_different_sizes() -> None:
    with pytest.raises(Refused, match="the u chart"):
        charts.c_chart(np.array([1, 2, 3]), np.array([0, 0, 1]), rules=[])


def test_the_x_bar_r_chart_follows_nist_s_formulas_and_table() -> None:
    rng = np.random.default_rng(19)
    values = rng.normal(100.0, 4.0, 5 * 30)
    subgroups = np.repeat(np.arange(30), 5)
    means, ranges = charts.xbar_r_chart(values, subgroups, rules=[]).panels
    by_subgroup = values.reshape(30, 5)
    grand_mean = by_subgroup.mean()
    r_bar = np.ptp(by_subgroup, axis=1).mean()
    a2, _, d4 = NIST_A2_D3_D4[5]
    assert means.statistic == "subgroup mean" and ranges.statistic == "range"
    assert means.points == pytest.approx(by_subgroup.mean(axis=1))
    assert means.center == pytest.approx(np.full(30, grand_mean))
    # NIST's table rounds to 3 places.
    assert means.upper == pytest.approx(np.full(30, grand_mean + a2 * r_bar), abs=0.005)
    assert means.lower == pytest.approx(np.full(30, grand_mean - a2 * r_bar), abs=0.005)
    assert ranges.points == pytest.approx(np.ptp(by_subgroup, axis=1))
    assert ranges.center == pytest.approx(np.full(30, r_bar))
    assert ranges.upper == pytest.approx(np.full(30, d4 * r_bar), abs=0.005)
    assert ranges.lower == pytest.approx(np.zeros(30))


def test_the_x_bar_s_chart_follows_nist_s_formulas() -> None:
    rng = np.random.default_rng(20)
    values = rng.normal(50.0, 2.0, 10 * 25)
    subgroups = np.repeat(np.arange(25), 10)
    means, spreads = charts.xbar_s_chart(values, subgroups, rules=[]).panels
    by_subgroup = values.reshape(25, 10)
    grand_mean = by_subgroup.mean()
    s_bar = by_subgroup.std(axis=1, ddof=1).mean()
    c4 = WIKIPEDIA_C4[10]
    assert spreads.statistic == "standard deviation"
    half_width = 3 * s_bar / (c4 * math.sqrt(10))
    assert means.upper == pytest.approx(np.full(25, grand_mean + half_width))
    assert means.lower == pytest.approx(np.full(25, grand_mean - half_width))
    assert spreads.points == pytest.approx(by_subgroup.std(axis=1, ddof=1))
    assert spreads.center == pytest.approx(np.full(25, s_bar))
    width = 3 * s_bar / c4 * math.sqrt(1 - c4**2)
    assert spreads.upper == pytest.approx(np.full(25, s_bar + width))
    assert spreads.lower == pytest.approx(np.full(25, max(0.0, s_bar - width)))


def test_the_x_bar_s_chart_gives_bigger_subgroups_narrower_limits() -> None:
    rng = np.random.default_rng(21)
    sizes = np.array([12, 40, 12, 40] * 7)
    values = rng.normal(10.0, 1.0, sizes.sum())
    subgroups = np.repeat(np.arange(len(sizes)), sizes)
    means, _ = charts.xbar_s_chart(values, subgroups, rules=[]).panels
    width = means.upper - means.center
    assert width[1] < width[0]
    assert width[1] == pytest.approx(width[0] * math.sqrt(12 / 40))
    assert list(charts.xbar_s_chart(values, subgroups, rules=[]).sizes) == list(sizes)


def test_a_subgroup_of_one_value_has_a_mean_but_no_range() -> None:
    values = np.array([1.0, 2.0, 3.0, 5.0, 2.0, 3.0, 4.0])
    subgroups = np.array([0, 0, 0, 1, 2, 2, 2])
    means, ranges = charts.xbar_r_chart(values, subgroups, rules=[]).panels
    assert means.points == pytest.approx([2.0, 5.0, 3.0])
    assert np.isnan(ranges.points[1])
    assert ranges.points[[0, 2]] == pytest.approx([2.0, 2.0])


def test_rows_out_of_time_order_make_the_same_chart() -> None:
    rng = np.random.default_rng(22)
    values = rng.normal(0.0, 1.0, 4 * 20)
    subgroups = np.repeat(np.arange(20), 4)
    order = rng.permutation(len(values))
    in_order = charts.xbar_r_chart(values, subgroups, rules=[])
    shuffled = charts.xbar_r_chart(values[order], subgroups[order], rules=[])
    assert list(shuffled.subgroups) == list(range(20))
    assert shuffled.panels[0].points == pytest.approx(in_order.panels[0].points)
    assert shuffled.panels[1].upper == pytest.approx(in_order.panels[1].upper)


def test_weeks_label_the_subgroups_in_time_order() -> None:
    weeks = np.array(["2025-03-10", "2025-03-03", "2025-03-17"], dtype="datetime64[D]")
    values = np.array([4.0, 5.0, 1.0, 2.0, 7.0, 8.0])
    subgroups = np.repeat(weeks, 2)
    chart = charts.xbar_r_chart(values, subgroups, rules=[])
    assert [str(week) for week in chart.subgroups] == ["2025-03-03", "2025-03-10", "2025-03-17"]
    assert chart.panels[0].points == pytest.approx([1.5, 4.5, 7.5])


def test_a_weekly_chart_whose_weeks_cross_a_year_s_end_gives_the_same_table() -> None:
    # Five weeks from Monday 2025-12-15 to Sunday 2026-01-18, two rows a day (one with no
    # value, one with no date), each week's values its own: the table's weeks are each week's
    # Monday as ISO text, in time order across the year's end, as before the weeks were
    # grouped by day number.
    days = pd.date_range("2025-12-15", "2026-01-18", freq="D").repeat(2)
    week = (np.arange(len(days)) // 14).astype(float)
    values = pd.Series(10.0 * week + np.tile([0.0, 1.0], len(days) // 2))
    dates = pd.Series(days)
    values[3] = np.nan
    dates[4] = pd.NaT
    chart = charts.weekly_chart_of(values, dates, rules=[])
    table = charts.chart_table_of(chart)
    mondays = ["2025-12-15", "2025-12-22", "2025-12-29", "2026-01-05", "2026-01-12"]
    assert list(table["week"]) == mondays
    assert all(isinstance(label, str) for label in table["week"])
    assert list(table["rows"]) == [12, 14, 14, 14, 14]
    assert table["rows_missing"].iloc[0] == 1
    assert table["value"].to_numpy() == pytest.approx(
        [(6 * 0.0 + 6 * 1.0) / 12, 10.5, 20.5, 30.5, 40.5])


@pytest.mark.scaling
def test_a_weekly_chart_grows_by_a_few_copies_of_its_columns_as_the_rows_grow() -> None:
    # A weekly chart groups its rows by each row's Monday as a day number and writes only the
    # weeks' labels as text: a row's week as text, 112 bytes, sorted to group it, would grow
    # the chart by hundreds of bytes for each row more.
    def job_at(rows: int) -> Callable[[], object]:
        generator = np.random.default_rng(19)
        dates = pd.Series(pd.Timestamp("2020-01-06")
                          + pd.to_timedelta(generator.integers(0, 7 * 200, rows), unit="D"))
        values = pd.Series(generator.normal(50.0, 8.0, rows))
        return lambda: charts.weekly_chart_of(values, dates, rules=[])

    smaller, larger = scaling.ROWS
    peaks = [scaling.peak_bytes_of(job_at(rows)) / 2**20 for rows in (smaller, larger)]
    grew = scaling.bytes_a_row_more(*peaks, larger - smaller)
    assert grew < scaling.COLUMN_COPIES_BYTES / 2, (grew, peaks)


# The run rules: rule 1 always, the others when the Run file names them


def test_rule_1_flags_a_planted_shift_in_one_week() -> None:
    rng = np.random.default_rng(24)
    values = rng.normal(200.0, 5.0, 5 * 40)
    values[5 * 17:5 * 18] += 25.0
    chart = charts.xbar_r_chart(values, np.repeat(np.arange(40), 5), rules=[])
    assert chart.panels[0].signals[RULE_1] == [17]


def test_rule_1_runs_even_when_no_rule_is_named_and_the_others_only_when_named() -> None:
    means = _means_at([0.5] * 8)
    values, subgroups = _subgroups_with_means(means)
    without = charts.xbar_r_chart(values, subgroups, rules=[]).panels[0].signals
    named = charts.xbar_r_chart(values, subgroups,
                                  rules=["western_electric_4"]).panels[0].signals
    assert without == {RULE_1: []}
    assert named == {RULE_1: [], "western_electric_4": [7, 15]}


def test_rule_2_flags_two_of_three_beyond_two_sigma_on_one_side() -> None:
    means = _means_at([0.0, 2.5, 0.5, 2.5, 0.0, 0.0, 0.0])
    values, subgroups = _subgroups_with_means(means)
    signals = charts.xbar_r_chart(values, subgroups,
                                  rules=["western_electric_2"]).panels[0].signals
    # Only the window of three ending at subgroup 3 (2.5, 0.5, 2.5) holds two beyond 2 sigma;
    # its mirror image ends at subgroup 10, below the centre line.
    assert signals["western_electric_2"] == [3, 10]
    assert signals[RULE_1] == []


def test_rule_3_flags_four_of_five_beyond_one_sigma_on_one_side() -> None:
    means = _means_at([1.5, 1.5, 0.0, 1.5, 1.5, 0.0, 0.0, 0.0])
    values, subgroups = _subgroups_with_means(means)
    signals = charts.xbar_r_chart(values, subgroups,
                                  rules=["western_electric_3"]).panels[0].signals
    assert signals["western_electric_3"] == [4, 12]


def test_an_unknown_rule_is_refused_with_the_names_it_takes() -> None:
    with pytest.raises(Refused, match="western_electric_2"):
        charts.i_mr_chart(NIST_FLOW_RATES, _one_value_each(NIST_FLOW_RATES), rules=["nelson_5"])


def test_the_rules_table_holds_rule_1_always_and_the_others_by_name() -> None:
    tiers = {rule.name: rule.tier for rule in charts.RUN_RULES}
    assert tiers == {"western_electric_1": "always", "western_electric_2": "named",
                     "western_electric_3": "named", "western_electric_4": "named"}


# Which charts a Target takes, and what each refuses


@pytest.mark.parametrize(("column_type", "values", "subgroups", "expected"), [
    ("numeric", np.arange(6.0), np.arange(6), ["i_mr"]),
    ("numeric", np.arange(20.0), np.repeat(np.arange(4), 5), ["xbar_r"]),
    ("numeric", np.arange(44.0), np.repeat(np.arange(4), 11), ["xbar_s"]),
    ("integer", np.arange(20), np.repeat(np.arange(4), 5), ["xbar_r", "c"]),
    ("integer", np.arange(9), np.repeat(np.arange(3), [2, 3, 4]), ["xbar_r", "u"]),
    ("integer", np.arange(-3, 6), np.repeat(np.arange(3), 3), ["xbar_r"]),
    ("boolean", np.array([1, 0, 1, 1, 0, 0]), np.repeat(np.arange(3), 2), ["np"]),
    ("boolean", np.array([1, 0, 1, 1, 0, 0]), np.repeat(np.arange(2), [2, 4]), ["p"]),
    ("categorical", np.array(["a", "b"]), np.arange(2), []),
])
def test_charts_for_picks_by_type_and_subgroup_size(column_type: str, values: np.ndarray,
                                                     subgroups: np.ndarray,
                                                     expected: list[str]) -> None:
    assert charts.charts_for(column_type, values, subgroups) == expected


def test_charts_for_names_only_rows_that_apply_to_the_type() -> None:
    rows = {row.name: row for row in charts.CHARTS}
    for column_type in ("numeric", "integer", "boolean"):
        values = np.arange(12) % 2
        for name in charts.charts_for(column_type, values, np.repeat(np.arange(4), 3)):
            assert column_type in rows[name].target_types


def test_the_i_mr_chart_refuses_a_subgroup_of_more_than_one_value() -> None:
    with pytest.raises(Refused, match="xbar_r") as refused:
        charts.i_mr_chart(np.array([1.0, 2.0, 3.0]), np.array([0, 0, 1]), rules=[])
    assert "i_mr_chart_of_means" in str(refused.value)


def test_each_week_s_mean_of_many_rows_is_one_value_on_the_i_mr_chart() -> None:
    # 30 weeks of 300 rows, a few with no value: each week's mean is one point, the limits
    # from the spread between the weeks' means, as the I-MR chart of those means draws them.
    generator = np.random.default_rng(11)
    weeks = np.repeat(np.arange(30), 300)
    values = generator.normal(50.0, 8.0, size=len(weeks)) + generator.normal(
        0.0, 1.0, size=30)[weeks]
    values[[5, 700, 701]] = np.nan
    chart = charts.i_mr_chart_of_means(values, weeks, rules=["western_electric_2"])
    present = ~np.isnan(values)
    means = np.bincount(weeks[present], weights=values[present]) / np.bincount(weeks[present])
    of_means = charts.i_mr_chart(means, np.arange(30), rules=["western_electric_2"])
    assert chart.chart == "i_mr"
    for panel, expected in zip(chart.panels, of_means.panels, strict=True):
        assert panel.points == pytest.approx(expected.points, nan_ok=True)
        assert panel.lower == pytest.approx(expected.lower)
        assert panel.upper == pytest.approx(expected.upper)
        assert panel.signals == expected.signals
    assert list(chart.sizes) == [299, 300, 298] + [300] * 27
    assert chart.n == len(values) - 3 and chart.rows_missing == 3
    # Limits from the spread within weeks would be far narrower: an X-bar chart's.
    within = charts.xbar_s_chart(values, weeks, rules=[])
    assert (within.panels[0].upper - within.panels[0].lower).max() < (
        chart.panels[0].upper - chart.panels[0].lower).min()
    mean = within.panels[0]
    assert chart.outside_within_limits == int(np.sum((mean.points < mean.lower)
                                                     | (mean.points > mean.upper))) > 0


@pytest.mark.parametrize("values", [[1.0, 2.0, 4.0], [1.0, 1.0, 2.0, 2.0, 3.0, 3.0]], ids=len)
def test_with_no_spread_within_the_weeks_no_count_falls_outside_its_limits(values: list[float]
                                                                         ) -> None:
    weeks = np.arange(len(values)) // (len(values) // 3)
    chart = charts.i_mr_chart_of_means(np.array(values), weeks, rules=[])
    assert chart.outside_within_limits is None


def test_the_centre_line_of_means_says_it_is_their_mean_not_every_row_s() -> None:
    # Three weeks of 4, 1 and 2 rows: shares of yes 1, 0 and 0.5. The centre line is their
    # mean, 0.5, each week counting once; over all 7 rows the share of yes is 5 / 7, 0.7143.
    # A yes/no column's mean is its share of yes, which the note gives as a Report's overview
    # does, 50.0% and 71.4%.
    weeks = np.array([0, 0, 0, 0, 1, 2, 2])
    values = np.array([1.0, 1.0, 1.0, 1.0, 0.0, 1.0, 0.0])
    chart = charts.i_mr_chart_of_means(values, weeks, rules=[])
    assert chart.panels[0].center == pytest.approx([0.5] * 3)
    said = " ".join(chart.notes)
    assert "The centre line, 0.5 (50.0% yes), is the mean of the 3 points" in said
    assert "Over all 7 rows" in said and "the mean is 0.7143 (71.4% yes)" in said


def test_a_number_column_s_centre_line_note_gives_no_share() -> None:
    weeks = np.array([0, 0, 0, 0, 1, 2, 2])
    values = np.array([3.0, 3.0, 3.0, 3.0, 0.0, 2.0, 0.0])
    said = " ".join(charts.i_mr_chart_of_means(values, weeks, rules=[]).notes)
    assert "Over all 7 rows" in said and "%" not in said


def test_a_centre_line_of_equal_subgroups_needs_no_word_on_its_rows() -> None:
    weeks = np.repeat(np.arange(3), 2)
    values = np.array([1.0, 0.0, 1.0, 1.0, 0.0, 0.0])
    chart = charts.i_mr_chart_of_means(values, weeks, rules=[])
    assert not any("centre line" in note for note in chart.notes)


def test_a_chart_with_no_spread_is_refused() -> None:
    with pytest.raises(Refused, match="no spread"):
        charts.xbar_r_chart(np.full(12, 3.0), np.repeat(np.arange(4), 3), rules=[])


def test_a_chart_of_one_subgroup_is_refused() -> None:
    with pytest.raises(Refused, match="at least 2 subgroups"):
        charts.xbar_r_chart(np.array([1.0, 2.0, 3.0]), np.zeros(3), rules=[])


def test_the_p_chart_refuses_values_other_than_yes_and_no() -> None:
    with pytest.raises(Refused, match="1 for yes"):
        charts.p_chart(np.array([1, 0, 2, 0]), np.array([0, 0, 1, 1]), rules=[])


def test_the_u_chart_refuses_a_negative_count() -> None:
    with pytest.raises(Refused, match="whole numbers of 0 or more"):
        charts.u_chart(np.array([1, -1, 2, 0]), np.array([0, 0, 1, 1]), rules=[])


def test_a_row_with_no_subgroup_is_refused() -> None:
    weeks = np.array(["2025-03-03", "NaT", "2025-03-10", "2025-03-10"], dtype="datetime64[D]")
    with pytest.raises(Refused, match="no subgroup"):
        charts.xbar_r_chart(np.array([1.0, 2.0, 3.0, 5.0]), weeks, rules=[])


def test_missing_values_are_left_out_and_counted() -> None:
    values = np.array([1.0, np.nan, 3.0, 2.0, 4.0, np.nan, 3.0, 5.0])
    chart = charts.xbar_r_chart(values, np.repeat(np.arange(4), 2), rules=[])
    assert chart.n == 6 and chart.rows_missing == 2
    assert list(chart.sizes) == [1, 2, 1, 2]
    # `rows_missing` says it; the notes, about reading the limits, don't say it again.
    assert "left out" not in " ".join(chart.notes)


def test_fewer_than_25_subgroups_make_the_limits_provisional() -> None:
    few = charts.i_mr_chart(NIST_FLOW_RATES, _one_value_each(NIST_FLOW_RATES), rules=[])
    many = charts.c_chart(NIST_WAFER_COUNTS, _one_value_each(NIST_WAFER_COUNTS), rules=[])
    assert any("provisional" in note for note in few.notes)
    assert not any("provisional" in note for note in many.notes)


def test_a_low_mean_count_is_written_as_number_text_writes_it() -> None:
    counts = np.tile([2, 2, 3], 10)
    chart = charts.c_chart(counts, _one_value_each(counts), rules=[])
    assert (f"The mean count per subgroup is {number_text(counts.mean())}, under 5"
            in " ".join(chart.notes))


# One way: records and numbers in text


def test_every_record_here_is_frozen_and_built_by_name() -> None:
    records = [value for value in vars(charts).values()
               if dataclasses.is_dataclass(value) and value.__module__ == charts.__name__]
    assert records
    for record in records:
        assert record.__dataclass_params__.frozen, record.__name__
        assert all(field.kw_only for field in dataclasses.fields(record)), record.__name__


def test_no_number_here_is_written_by_a_format_spec() -> None:
    # Every number a person reads goes through `text.number_text`.
    tree = ast.parse(Path(charts.__file__).read_text(encoding="utf-8"))
    specs = [f"line {node.lineno}: {ast.unparse(node.value)}" for node in ast.walk(tree)
             if isinstance(node, ast.FormattedValue) and node.format_spec is not None]
    assert specs == []


# The table, its guide entries, and its wording


def test_the_table_holds_a_row_per_chart_each_of_one_shape() -> None:
    names = [row.name for row in charts.CHARTS]
    assert names == ["i_mr", "xbar_r", "xbar_s", "p", "np", "c", "u"]
    for row in charts.CHARTS:
        assert row.tier == "always"
        assert row.predictor_types == ("date", "timestamp")
        chart = row.function(*_data_any_chart_takes(row.name), rules=[])
        assert chart.chart == row.name


def _data_any_chart_takes(name: str) -> tuple[np.ndarray, np.ndarray]:
    """Values and subgroups the chart `name` takes: counts of 0 or 1, in subgroups of one value
    for the I-MR chart and of four values for the rest."""
    values = np.array([0, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 0])
    if name == "i_mr":
        return values, np.arange(len(values))
    return values, np.repeat(np.arange(3), 4)


def test_every_row_and_the_run_rules_have_a_guide_entry_naming_them() -> None:
    for row in [*charts.CHARTS, *charts.RUN_RULES]:
        entry = (GUIDE / f"{row.guide}.md").read_text(encoding="utf-8")
        assert f"`suite_control_charts: {row.name}`" in entry


def test_no_word_of_defects_or_spec_limits_appears() -> None:
    texts = [Path(charts.__file__).read_text(encoding="utf-8")]
    texts += [(GUIDE / f"{row.guide}.md").read_text(encoding="utf-8")
              for row in [*charts.CHARTS, *charts.RUN_RULES]]
    for text in texts:
        lowered = text.lower()
        for phrase in ("defect", "out of spec", "out of control", "nonconform"):
            assert phrase not in lowered


def test_an_unusual_point_is_worded_against_the_process_s_own_spread() -> None:
    assert charts.UNUSUAL == "unusual against this process's own spread"


# --- Weeks that aren't next to each other ----------------------------------------------------

# The Monday week 0 of these tests starts on.
FIRST_WEEK = pd.Timestamp("2024-01-01")
# Twelve weekly means, six before three missing weeks and six after, and what a hand
# calculation makes of them: the moving ranges 2, 1, 2, 1, 2 and 1, 2, 1, 2, 1 have the mean
# 1.5; the mean is 165 / 12 = 13.75; the limits are 13.75 -/+ 3 * 1.5 / 1.128379, and the
# moving range's upper limit is 1.5 * (1 + 3 * 0.852502 / 1.128379).
HAND_MEANS = np.array([10, 12, 11, 13, 12, 14, 15, 16, 14, 15, 17, 16], dtype=float)
HAND_WEEKS = np.array([0, 1, 2, 3, 4, 5, 9, 10, 11, 12, 13, 14])
HAND_LIMITS = (9.7620, 13.75, 17.7380)
HAND_MOVING_LIMITS = (0.0, 1.5, 4.8998)
# Twenty weekly means of which week 17 leaps by 4 from the week before, past the moving range's
# limit, while no mean passes its own.
LEAPING_MEANS = np.array([-0.5, 0.5] * 7 + [-0.5, -1.0, -2.0, 2.0, 1.0, 0.5])
LEAP = 17


def _weekly(means: np.ndarray, weeks: np.ndarray, rules: list[str] | None = None
            ) -> charts.ControlChart:
    """The weekly chart of two rows a week, a half either side of the week's mean, in the
    weeks numbered `weeks` from FIRST_WEEK."""
    values = pd.Series(np.repeat(means, 2) + np.tile([-0.5, 0.5], len(means)))
    dates = pd.Series(FIRST_WEEK + pd.to_timedelta(np.repeat(weeks, 2) * 7, unit="D"))
    chart = charts.weekly_chart_of(values, dates, rules or [])
    assert chart is not None
    return chart


def _monday(week: int) -> str:
    return str((FIRST_WEEK + pd.Timedelta(days=7 * int(week))).date())


def _with_a_gap_after(position: int, count: int, *, missing: int = 3) -> np.ndarray:
    """`count` week numbers, with `missing` weeks left out before the one at `position`."""
    weeks = np.arange(count)
    weeks[position:] += missing
    return weeks


def test_weeks_with_no_gap_keep_their_limits() -> None:
    # As version 0.6 gave them for these ten weeks. The last digit or two is the computer's.
    chart = _weekly(NIST_FLOW_RATES, np.arange(10))
    value, moving = chart.panels
    assert (value.center[0], value.lower[0], value.upper[0]) == pytest.approx(
        (50.81, 45.817588319949465, 55.80241168005054), rel=1e-12)
    assert (moving.center[0], moving.lower[0], moving.upper[0]) == pytest.approx(
        (1.8777777777777784, 0.0, 6.133821048441526), rel=1e-12)
    assert np.flatnonzero(np.isnan(moving.points)).tolist() == [0]


def test_the_first_week_after_a_gap_has_no_moving_range_and_the_limits_leave_the_jump_out(
        ) -> None:
    chart = _weekly(HAND_MEANS, HAND_WEEKS)
    value, moving = chart.panels
    assert list(chart.subgroups) == [_monday(week) for week in HAND_WEEKS]
    assert np.flatnonzero(np.isnan(moving.points)).tolist() == [0, 6]
    assert moving.points[~np.isnan(moving.points)] == pytest.approx(
        [2, 1, 2, 1, 2, 1, 2, 1, 2, 1])
    for panel, limits in ((value, HAND_LIMITS), (moving, HAND_MOVING_LIMITS)):
        lines = (panel.lower, panel.center, panel.upper)
        for line, expected in zip(lines, limits, strict=True):
            assert line == pytest.approx(np.full(12, expected), abs=1e-3)


def test_the_chart_says_how_many_weeks_it_holds_of_those_in_its_span() -> None:
    assert "12 of the 15 weeks" in " ".join(_weekly(HAND_MEANS, HAND_WEEKS).notes)
    assert "of the 12 weeks" not in " ".join(_weekly(HAND_MEANS, np.arange(12)).notes)


def test_with_a_gap_after_every_week_there_are_no_limits_and_the_chart_says_so() -> None:
    chart = _weekly(HAND_MEANS, 2 * np.arange(12))
    for panel in chart.panels:
        assert np.isnan(panel.lower).all() and np.isnan(panel.upper).all()
        assert not any(panel.signals.values())
    assert chart.panels[0].points == pytest.approx(HAND_MEANS)
    assert "no limits" in " ".join(chart.notes).lower()


def test_limits_need_the_stated_number_of_moving_ranges() -> None:
    # Pairs of neighbouring weeks, each pair a week from the next, give one moving range each.
    for ranges, has_limits in ((charts.FEWEST_MOVING_RANGES, True),
                               (charts.FEWEST_MOVING_RANGES - 1, False)):
        weeks = np.array([3 * pair + week for pair in range(ranges) for week in (0, 1)])
        chart = _weekly(np.tile([10.0, 12.0], ranges), weeks)
        assert np.isfinite(chart.panels[0].upper).all() == has_limits, ranges
        said = " ".join(chart.notes)
        assert ("no limits" in said.lower()) != has_limits, ranges
        if not has_limits:
            assert number_text(charts.FEWEST_MOVING_RANGES) in said


def test_a_short_chart_with_no_gap_keeps_its_limits() -> None:
    # Five weeks give four moving ranges, 2, 1, 2 and 1: too few only where gaps left them.
    chart = _weekly(HAND_MEANS[:5], np.arange(5))
    value, moving = chart.panels
    assert value.upper == pytest.approx(np.full(5, 11.6 + 3 * 1.5 / 1.128379), abs=1e-3)
    assert moving.upper == pytest.approx(np.full(5, HAND_MOVING_LIMITS[2]), abs=1e-3)
    assert "no limits" not in " ".join(chart.notes).lower()


def test_a_moving_range_past_its_limit_is_flagged_in_the_chart_s_table() -> None:
    chart = _weekly(LEAPING_MEANS, np.arange(20))
    value, moving = chart.panels
    assert value.signals[RULE_1] == [] and moving.signals[RULE_1] == [LEAP]
    table = charts.chart_table_of(chart)
    # Each panel's flags have a column; the first panel's keeps the rule's own name.
    assert not table[RULE_1].any()
    assert np.flatnonzero(table[f"moving range {RULE_1}"]).tolist() == [LEAP]


# Weekly means that close on a pattern a run rule looks for: the rule, the means of the
# pattern, how many sigmas from the centre line its points lie beyond, and how many weeks of the
# pattern come before the gap that breaks it.
PATTERNS = [("western_electric_2", [5.0, 5.0], 2, 1),
            ("western_electric_3", [2.6] * 4, 1, 2),
            ("western_electric_4", [0.8] * 8, 0, 4)]


@pytest.mark.parametrize(("rule", "pattern", "sigmas", "before_the_gap"), PATTERNS)
def test_a_run_rule_reads_no_row_of_points_across_a_gap(rule: str, pattern: list[float],
                                                        sigmas: int, before_the_gap: int
                                                        ) -> None:
    means = np.array([1.0, -1.0] * 10 + pattern)
    together = _weekly(means, np.arange(len(means)), [rule])
    assert together.panels[0].signals[rule][-1] == len(means) - 1
    apart = _weekly(means, _with_a_gap_after(20 + before_the_gap, len(means)), [rule])
    value = apart.panels[0]
    # The points still lie where the rule looks: only the gap parts them.
    sigma = (value.upper[0] - value.center[0]) / 3
    assert (value.points[20:] > value.center[20:] + sigmas * sigma).all()
    assert value.signals[rule] == []


def test_the_caller_says_what_makes_two_subgroups_neighbours() -> None:
    # Batch numbers with holes in them: no week is missing, so every range is taken, as before.
    batches = np.array([1, 2, 3, 7, 8, 20, 21, 22, 40, 41, 42, 43])
    holed = charts.i_mr_chart(HAND_MEANS, batches, [])
    whole = charts.i_mr_chart(HAND_MEANS, np.arange(12), [])
    for one, other in zip(holed.panels, whole.panels, strict=True):
        for line in ("points", "center", "lower", "upper"):
            assert np.array_equal(getattr(one, line), getattr(other, line), equal_nan=True)
    assert holed.notes == whole.notes
    # Told that neighbours lie 7 apart, as the days of two Mondays do, it takes none across.
    parted = charts.i_mr_chart(HAND_MEANS, 7 * HAND_WEEKS, [], step=7)
    assert np.flatnonzero(np.isnan(parted.panels[1].points)).tolist() == [0, 6]
