"""The Segment reading of the detectable difference, `eda_helper/segments_detectable.py`: each
Segment row's detectable difference beside its estimate, and the mark on a Segment whose rows
could only detect a difference more than twice the one every row could.

The tests read the Segment table of test_segments' planted sites but "harbour", whose planted
gap would widen every row's 90th-percentile error interval past any one site's; its "tiny"
site has 40 Validation rows from 5 Units and its "few" site 300 rows from 3.
"""

from __future__ import annotations

import inspect
import math
import re

import numpy as np
import pandas as pd
import pytest

from eda_helper import intervals, segments, segments_detectable
from eda_helper.text import number_text, percent_text

from test_segments import planted_rows, table_of

DETECTABLE = "detectable_difference"
FEW_ROWS = "few_rows"
# The mark is of a wide interval, which a Segment of many rows can have too.
MARK = "wide interval: could only detect "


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
    added = segments_detectable.columns_of(
        table.drop(columns=[DETECTABLE, FEW_ROWS, segments_detectable.FEW_ROWS_WHY],
                   errors="ignore"), level=0.95, smallest_difference=None)
    assert {DETECTABLE, FEW_ROWS} <= set(added.columns)
    assert set(added.columns) <= set(table.columns)
    assert segments.READINGS[0] is segments_detectable


# The run's level (`objective.confidence`) the tests below read the Segment table at, other
# than the 95% the reading once assumed.
RUN_LEVEL = 0.90


def _site_table_at(level: float, smallest_difference: float | None, *,
                   column: str = "site") -> pd.DataFrame:
    """`_site_table`'s Segments, read at the run's `level` against the Objective's
    `smallest_difference` (None where the Target states none). With `column` "half" the
    Segments are two halves of the rows instead, alternate rows each, one of whose
    detectable differences is within twice the every-row one."""
    rows = planted_rows()
    rows = rows[rows["site"] != "harbour"].reset_index(drop=True)
    rows["half"] = np.where(np.arange(len(rows)) % 2 == 0, "even", "odd")
    return segments.segment_table_of(
        segments.naive_segments_of(rows, [column], None), rows["actual"].to_numpy(),
        rows["predicted"].to_numpy(), rows["unit"].to_numpy(), rows["order_date"].to_numpy(),
        yes_no=False, seed=5, level=level, smallest_difference=smallest_difference)


def test_each_reading_s_columns_take_the_run_s_level_and_smallest_difference() -> None:
    for reading in segments.READINGS:
        parameters = inspect.signature(reading.columns_of).parameters
        assert {"level", "smallest_difference"} <= parameters.keys(), reading.__name__


def test_the_detectable_difference_is_read_at_the_run_s_level_not_a_fixed_95() -> None:
    table = _site_table_at(RUN_LEVEL, None).set_index("segment")
    read = 0
    for name, row in table.iterrows():
        low, high = row["p90_error_low"], row["p90_error_high"]
        if math.isnan(low) or math.isnan(high):
            continue
        expected = intervals.detectable_difference_of((high - low) / 2, level=RUN_LEVEL)
        assert row[DETECTABLE] == pytest.approx(expected, rel=1e-6), name
        assert row[DETECTABLE] != pytest.approx(
            intervals.detectable_difference_of((high - low) / 2, level=0.95), rel=1e-3), name
        read += 1
    assert read > 1


def test_the_report_line_names_the_run_s_level() -> None:
    table = _site_table_at(RUN_LEVEL, None)
    lines = segments_detectable.report_lines_of(table)
    (tiny,) = [line for line in lines if "site = tiny" in line]
    assert "at 95%" not in tiny, tiny
    assert percent_text(RUN_LEVEL) in tiny or percent_text(1 - RUN_LEVEL) in tiny, tiny


def _past_smallest_difference_only() -> tuple[pd.DataFrame, float, str]:
    """The halves' table at the run's level with a `smallest_difference` just under one
    Segment's detectable difference that is within twice the every-row one, with that
    Segment's name."""
    plain = _site_table_at(RUN_LEVEL, None, column="half").set_index("segment")
    overall = _overall_detectable(plain)
    within = plain.drop(index="overall")
    within = within[within[DETECTABLE] <= segments_detectable.FLAG_RATIO * overall]
    assert not within.empty
    name = str(within[DETECTABLE].idxmax())
    smallest = float(within.loc[name, DETECTABLE]) * 0.99
    return _site_table_at(RUN_LEVEL, smallest, column="half"), smallest, name


def test_a_segment_past_the_objective_s_smallest_difference_is_marked() -> None:
    table, smallest, name = _past_smallest_difference_only()
    table = table.set_index("segment")
    assert table.loc[name, FEW_ROWS].startswith(MARK), table.loc[name]
    overall = _overall_detectable(table)
    for segment, row in table.drop(index="overall").iterrows():
        past = (not math.isnan(row[DETECTABLE])
                and (row[DETECTABLE] > segments_detectable.FLAG_RATIO * overall
                     or row[DETECTABLE] > smallest))
        assert (row[FEW_ROWS] != "") == past, segment


def test_the_report_line_of_a_segment_past_the_smallest_difference_names_it() -> None:
    table, smallest, name = _past_smallest_difference_only()
    lines = [line for line in segments_detectable.report_lines_of(table) if name in line]
    assert len(lines) == 1, lines
    assert number_text(smallest) in lines[0], lines[0]


def test_the_mark_says_it_measures_the_interval_s_width_never_few_rows() -> None:
    # A Segment of half of every row is marked where the Objective's smallest difference is
    # finer than its interval can tell: its rows aren't few.
    table = _site_table_at(RUN_LEVEL, 0.001, column="half")
    lines = segments_detectable.report_lines_of(table)
    assert len(lines) == 2, lines
    for line in lines:
        assert MARK in line
        assert "few rows" not in line
        reason = line.replace(MARK, "")
        assert re.search(r"\b(wide|width)\b", reason), "why it is marked says what it measures"
        assert "90th-percentile error" in reason, line
