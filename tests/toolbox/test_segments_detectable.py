"""The Segment reading of the detectable difference, `eda_helper/segments_detectable.py`: each
Segment row's detectable difference beside its estimate, and the mark on a Segment whose rows
could only detect a difference more than twice the one every row could.

The tests read the Segment table of test_segments' planted sites but "harbour", whose planted
gap would widen every row's 90th-percentile error interval past any one site's; its "tiny"
site has 40 Validation rows from 5 Units and its "few" site 300 rows from 3.
"""

from __future__ import annotations

import math

import pandas as pd
import pytest

from eda_helper import intervals, segments, segments_detectable
from eda_helper.text import number_text

from test_segments import planted_rows, table_of

DETECTABLE = "detectable_difference"
FEW_ROWS = "few_rows"
MARK = "few rows: could only detect "


def _site_table() -> pd.DataFrame:
    rows = planted_rows()
    rows = rows[rows["site"] != "harbour"].reset_index(drop=True)
    return table_of(rows, segments.naive_segments_of(rows, ["site"], None))


def _table() -> pd.DataFrame:
    return _site_table().set_index("segment")


def _overall_detectable(table: pd.DataFrame) -> float:
    return float(table.loc["overall", DETECTABLE])


def test_every_segment_row_carries_its_detectable_difference_from_its_own_interval() -> None:
    table = _table()
    assert DETECTABLE in table.columns
    for name, row in table.iterrows():
        low, high = row["p90_error_low"], row["p90_error_high"]
        if math.isnan(low) or math.isnan(high):
            continue
        expected = intervals.detectable_difference_of((high - low) / 2, level=0.95)
        assert row[DETECTABLE] == pytest.approx(expected, rel=1e-6), name


def test_the_planted_small_segment_is_marked_and_never_hidden() -> None:
    table = _table()
    assert "site = tiny" in table.index
    tiny = table.loc["site = tiny"]
    overall = _overall_detectable(table)
    assert tiny[DETECTABLE] > segments_detectable.FLAG_RATIO * overall
    assert tiny[FEW_ROWS].startswith(MARK)
    assert number_text(tiny[DETECTABLE]) in tiny[FEW_ROWS]
    assert tiny[FEW_ROWS].endswith(" or more")


def test_a_segment_is_marked_only_past_twice_the_every_row_detectable_difference() -> None:
    table = _table()
    overall = _overall_detectable(table)
    assert table.loc["overall", FEW_ROWS] == ""
    for name, row in table.drop(index="overall").iterrows():
        past = (not math.isnan(row[DETECTABLE])
                and row[DETECTABLE] > segments_detectable.FLAG_RATIO * overall)
        assert (row[FEW_ROWS] != "") == past, name


def test_the_report_lines_name_each_marked_segment_with_its_mark() -> None:
    table = _site_table()
    lines = segments_detectable.report_lines_of(table)
    tiny = table.set_index("segment").loc["site = tiny"]
    assert any("site = tiny" in line and tiny[FEW_ROWS] in line for line in lines), lines


def test_the_segment_table_holds_the_reading_s_columns() -> None:
    table = _site_table()
    added = segments_detectable.columns_of(table.drop(columns=[DETECTABLE, FEW_ROWS],
                                                      errors="ignore"))
    assert {DETECTABLE, FEW_ROWS} <= set(added.columns)
    assert set(added.columns) <= set(table.columns)
    assert segments.READINGS[0] is segments_detectable
