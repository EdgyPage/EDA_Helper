"""The best level across explore's Segments: each Grouping column's Segments compared with the
best Segment by `best_level.comparison_with_best`, with spread raw and after the Target's
explanatory model, and the Report's lines in words with no causal clause."""

from __future__ import annotations

import re
from collections.abc import Callable

import numpy as np
import pandas as pd
import pytest

from eda_helper import segments, segments_best_level
from eda_helper.wording import banned_phrases_in
from scaling import ROWS, check_peak_flat, check_time_scales

READINGS = {"Benchmark", "Erratic best", "Steady but off target", "Improvement candidate"}


def _naive(name: str, column: str, rows: np.ndarray) -> segments.Segment:
    return segments.Segment(name=f"{column} = {name}", kind="naive", columns=[column],
                            rows=rows)


def _read(found: list[segments.Segment], actual: np.ndarray, predicted: np.ndarray, *,
          better: str | None) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """The Segment table of `found`, the best level's columns added to it, and its lines."""
    units = np.arange(len(actual)) % 120
    table = segments.segment_table_of(found, actual, predicted, units, None, yes_no=False,
                                      seed=3, level=0.95)
    added = segments_best_level.columns_of(table, segments=found, actual=actual,
                                           predicted=predicted, better=better, level=0.95,
                                           smallest_difference=None)
    return table, added, segments_best_level.report_lines_of(pd.concat([table, added], axis=1))


def _planted_sites(seed: int = 0) -> tuple[list[segments.Segment], np.ndarray, np.ndarray]:
    """Three sites of 400 rows each: north's late rate is planted lowest (10), south's 13.3
    and harbour's 20, each with a spread of 2; the model predicts the overall mean."""
    rng = np.random.default_rng(seed)
    means = {"north": 10.0, "south": 13.3, "harbour": 20.0}
    actual = np.concatenate([rng.normal(mean, 2.0, 400) for mean in means.values()])
    found = [_naive(name, "site", np.arange(400 * place, 400 * (place + 1)))
             for place, name in enumerate(means)]
    return found, actual, np.full(len(actual), actual.mean())


def _row_of(table: pd.DataFrame, added: pd.DataFrame, segment: str) -> pd.Series:
    return added.loc[table.index[table["segment"] == segment][0]]


def test_the_columns_are_row_for_row_with_the_segment_table_and_new_to_it() -> None:
    found, actual, predicted = _planted_sites()
    table, added, _ = _read(found, actual, predicted, better="lower")
    assert added.index.equals(table.index)
    assert not set(added.columns) & set(table.columns)


def test_a_planted_best_segment_is_named_and_the_others_ran_above_it() -> None:
    found, actual, predicted = _planted_sites()
    table, added, lines = _read(found, actual, predicted, better="lower")

    assert bool(_row_of(table, added, "site = north")["tied_for_best"])
    assert not bool(_row_of(table, added, "site = south")["tied_for_best"])
    assert not bool(_row_of(table, added, "site = harbour")["tied_for_best"])
    south = _row_of(table, added, "site = south")
    assert 2.5 < south["difference_from_best"] < 4.1
    assert south["difference_from_best_low"] < 3.3 < south["difference_from_best_high"]
    assert {reading for reading in added["best_level_reading"].dropna() if reading} <= READINGS
    assert _row_of(table, added, "site = north")["best_level_reading"] in {
        "Benchmark", "Erratic best"}

    text = " ".join(lines)
    assert "site = north" in text and "best" in text
    above = [line for line in lines if "site = south" in line and "above the best Segment's"
             in line]
    assert above, lines
    assert re.search(r"ran 3\.\d .*above the best Segment's \(\d", above[0])


def test_with_higher_better_the_highest_segment_is_the_best_and_others_ran_below_it() -> None:
    found, actual, predicted = _planted_sites()
    table, added, lines = _read(found, actual, predicted, better="higher")
    assert bool(_row_of(table, added, "site = harbour")["tied_for_best"])
    assert not bool(_row_of(table, added, "site = north")["tied_for_best"])
    assert any("site = north" in line and "below the best Segment's" in line for line in lines)


def test_the_lines_use_no_causal_words() -> None:
    found, actual, predicted = _planted_sites()
    lines = _read(found, actual, predicted, better="lower")[2]
    assert lines
    for line in lines:
        assert banned_phrases_in(line, is_effects=False, inside_conditional=False) == []


def test_ties_keep_noise_from_being_flagged() -> None:
    """Three sites of 12 rows drawn alike: every one is tied for best, none is said to run
    above the best, and no mismatch between best and most consistent is flagged."""
    rng = np.random.default_rng(4)
    actual = rng.normal(10.0, 2.0, 36)
    found = [_naive(name, "site", np.arange(12 * place, 12 * (place + 1)))
             for place, name in enumerate(["north", "south", "harbour"])]
    table, added, lines = _read(found, actual, np.full(36, 10.0), better="lower")

    for name in ("north", "south", "harbour"):
        assert bool(_row_of(table, added, f"site = {name}")["tied_for_best"])
    text = " ".join(lines)
    assert "above the best Segment's" not in text
    assert "worth investigating" not in text


def test_no_best_is_named_where_every_segment_ties() -> None:
    """Every site tied for best: the lines name none of them best, since the data can't tell
    them apart (the user's answer of 2026-12-09, Q18)."""
    rng = np.random.default_rng(4)
    actual = rng.normal(10.0, 2.0, 36)
    found = [_naive(name, "site", np.arange(12 * place, 12 * (place + 1)))
             for place, name in enumerate(["north", "south", "harbour"])]
    _, _, lines = _read(found, actual, np.full(36, 10.0), better="lower")

    text = " ".join(lines)
    assert lines, "the comparison still gets its lines"
    assert "ran best" not in text, text
    assert "tied" in text, text


def test_each_grouping_column_s_segments_are_compared_apart_and_other_rows_get_none() -> None:
    """The site Segments and the weekday Segments are two comparisons; the overall row, a
    Segment by two columns and one the tree found are compared with nothing."""
    found, actual, predicted = _planted_sites()
    rows = len(actual)
    days = np.arange(rows) % 2
    found += [_naive("Mon", "weekday", np.flatnonzero(days == 0)),
              _naive("Tue", "weekday", np.flatnonzero(days == 1)),
              segments.Segment(name="site = north and weekday = Mon", kind="naive",
                               columns=["site", "weekday"],
                               rows=np.flatnonzero((np.arange(rows) < 400) & (days == 0))),
              segments.Segment(name="staff > 7.5", kind="tree", columns=["staff"],
                               rows=np.arange(0, rows, 3))]
    table, added, _ = _read(found, actual, predicted, better="lower")

    assert bool(_row_of(table, added, "site = north")["tied_for_best"])
    # Mon and Tue each hold a third of every site: alike, so both tie for best.
    assert bool(_row_of(table, added, "weekday = Mon")["tied_for_best"])
    assert bool(_row_of(table, added, "weekday = Tue")["tied_for_best"])
    for segment in ("overall", "site = north and weekday = Mon", "staff > 7.5"):
        assert pd.isna(_row_of(table, added, segment)["tied_for_best"])
        assert pd.isna(_row_of(table, added, segment)["difference_from_best"])


def test_the_adjusted_spread_is_what_the_explanatory_model_leaves() -> None:
    """East's late rate swings with something the model predicts: its raw spread is wide, and
    what the model leaves is narrow; west's spread is noise the model can't explain."""
    rng = np.random.default_rng(6)
    swing = rng.normal(0.0, 5.0, 300)
    actual = np.r_[10.0 + swing + rng.normal(0.0, 0.5, 300), rng.normal(10.0, 2.0, 300)]
    predicted = np.r_[10.0 + swing, np.full(300, 10.0)]
    found = [_naive("east", "site", np.arange(300)),
             _naive("west", "site", np.arange(300, 600))]
    table, added, _ = _read(found, actual, predicted, better="lower")

    east = _row_of(table, added, "site = east")
    west = _row_of(table, added, "site = west")
    assert east["spread"] > 4.0 and east["adjusted_spread"] < 1.0
    assert 1.5 < west["spread"] < 2.5 and 1.5 < west["adjusted_spread"] < 2.5


def test_with_no_better_no_segment_is_called_best_and_the_lines_say_so() -> None:
    found, actual, predicted = _planted_sites()
    table, added, lines = _read(found, actual, predicted, better=None)
    read = added.loc[table["segment"].str.startswith("site = ")]
    assert not read["tied_for_best"].astype(bool).any()
    text = " ".join(lines)
    assert "best Segment's" not in text
    assert "better" in text


def _comparison_job(rows: int, columns: int) -> Callable[[], object]:
    """The best level's columns over `rows` rows and `columns` Grouping columns, each splitting
    the rows into 4 naive Segments; the table holds only the Segments' names, all it reads."""
    rng = np.random.default_rng(5)
    actual = rng.normal(10.0, 2.0, rows)
    predicted = np.full(rows, actual.mean())
    found = [_naive(f"level {level}", f"column {column}",
                    np.flatnonzero((np.arange(rows) + column) % 4 == level))
             for column in range(columns) for level in range(4)]
    table = pd.DataFrame({"segment": [segment.name for segment in found]})

    def job() -> object:
        return segments_best_level.columns_of(table, segments=found, actual=actual,
                                              predicted=predicted, better="lower", level=0.95,
                                              smallest_difference=None)

    return job


@pytest.mark.slow
@pytest.mark.scaling
def test_the_comparison_time_scales_as_the_rows_double() -> None:
    check_time_scales(lambda rows: _comparison_job(rows, 3), ROWS)


@pytest.mark.slow
@pytest.mark.scaling
def test_the_comparison_scales_and_its_peak_stays_flat_as_the_grouping_columns_double() -> None:
    check_time_scales(lambda columns: _comparison_job(100_000, columns), (4, 8))
    check_peak_flat(lambda columns: _comparison_job(100_000, columns), (4, 8))
