"""The Segment reading of the detectable difference: the difference in its 90th-percentile
error each Segment's rows could detect 80% of the time in a two-sided test at the run's level,
read from that error's interval, and a mark on a Segment whose interval is
wide: its detectable difference is more than twice the one on every row, or more than the
Objective's `smallest_difference`. A marked Segment is kept in the table and the Report, never
hidden."""

from __future__ import annotations

import math

import pandas as pd

from .intervals import detectable_difference_of
from .text import number_text, percent_text
from .wording import DETECTABLE_POWER

# A Segment is marked where its detectable difference is more than this many times
# the one on every row.
FLAG_RATIO = 2
# The measure whose interval the detectable difference is read from.
MEASURE = "p90_error"
# The columns this reading adds: the detectable difference, the mark or "", and what marked
# it, read at the run's level, or "".
DETECTABLE = "detectable_difference"
# The mark is of a wide interval, whatever the rows; the columns keep the names the Data packet
# has given them.
FEW_ROWS = "few_rows"
FEW_ROWS_WHY = "few_rows_why"


def columns_of(table: pd.DataFrame, *, level: float,
               smallest_difference: float | None) -> pd.DataFrame:
    """The columns this reading adds to the Segment table `table`
    (`segments.segment_table_of`, its intervals at confidence `level`), row for row with it:
    each row's `detectable_difference`, from its 90th-percentile error's interval, judged at 1
    minus `level`; `few_rows`, "wide interval: could only detect 12.5 or more" past `FLAG_RATIO`
    times the overall row's or past `smallest_difference` (None where the Objective states
    none), else ""; and `few_rows_why`, the sentence of what marked it, else "". A table
    without that error (a yes/no Target's) gets no value and no mark."""
    added = pd.DataFrame(index=table.index)
    added[FEW_ROWS] = ""
    added[FEW_ROWS_WHY] = ""
    if f"{MEASURE}_low" not in table.columns:
        added[DETECTABLE] = math.nan
        return added
    half_widths = (table[f"{MEASURE}_high"] - table[f"{MEASURE}_low"]).to_numpy(float) / 2
    detectable = half_widths * detectable_difference_of(1.0, level=level)
    added[DETECTABLE] = detectable
    is_overall = (table["kind"] == "overall").to_numpy()
    past_ratio = ~is_overall & (detectable > FLAG_RATIO * detectable[is_overall][0])
    reach = math.inf if smallest_difference is None else smallest_difference
    past_smallest = ~is_overall & (detectable > reach)
    marked = past_ratio | past_smallest
    added.loc[marked, FEW_ROWS] = [
        f"wide interval: could only detect {number_text(value)} or more"
        for value in detectable[marked]]
    added.loc[marked, FEW_ROWS_WHY] = [
        _why_of(value, past_ratio=bool(ratio), past_smallest=bool(smallest), reach=reach,
                level=level)
        for value, ratio, smallest in zip(detectable[marked], past_ratio[marked],
                                          past_smallest[marked], strict=True)]
    return added


def _why_of(value: float, *, past_ratio: bool, past_smallest: bool, reach: float,
            level: float) -> str:
    """What a Segment's detectable difference `value` is, read at confidence `level`, and what
    marked it: past `FLAG_RATIO` times every row's, past `reach`, the Objective's
    `smallest_difference`, or both."""
    rules = []
    if past_ratio:
        rules.append(f"more than {FLAG_RATIO} times the same shift for all the rows together")
    if past_smallest:
        rules.append(f"more than {number_text(reach)}, the smallest difference "
                     "the Objective says matters")
    return (f"{number_text(value)}, in the Target's units, is the shift in its 90th-percentile "
            f"error that its rows would find {percent_text(DETECTABLE_POWER)} of the time in a "
            f"two-sided test at {percent_text(1 - level)}, read from that error's "
            f"{percent_text(level)} interval; a smaller one could be missed. That is "
            f"{' and '.join(rules)}. The mark measures how wide the interval is, not how many "
            "rows the Segment has")


def report_lines_of(table: pd.DataFrame) -> list[str]:
    """This reading's lines of the Report's Segments section, read from the Segment table
    `table`: one for each marked Segment, naming it with its mark and what marked it."""
    marked = table[table[FEW_ROWS] != ""]
    return (marked["segment"] + " (" + marked[FEW_ROWS] + "): " + marked[FEW_ROWS_WHY]
            + ".").to_list()
