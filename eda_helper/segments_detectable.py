"""The Segment reading of the detectable difference: the difference in its 90th-percentile
error each Segment's rows could detect 80% of the time in a two-sided test at 5%, read from
that error's interval, and a mark on a Segment whose detectable difference is more than twice
the one on every row. A marked Segment is kept in the table and the Report, never hidden."""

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
# The columns this reading adds: the detectable difference, and the mark or "".
DETECTABLE = "detectable_difference"
FEW_ROWS = "few_rows"
# The detectable difference of an interval at 95% with a half-width of 1: each row's is its
# half-width times this, the same at every width.
DETECTABLE_PER_HALF_WIDTH = detectable_difference_of(1.0)


def columns_of(table: pd.DataFrame) -> pd.DataFrame:
    """The columns this reading adds to the Segment table `table`
    (`segments.segment_table_of`), row for row with it: each row's `detectable_difference`,
    from its 90th-percentile error's interval, taken as a 95% one, and `few_rows`, "few rows:
    could only detect 12.5 or more" past `FLAG_RATIO` times the overall row's, else "". A
    table without that error (a yes/no Target's) gets no value and no mark."""
    added = pd.DataFrame(index=table.index)
    added[FEW_ROWS] = ""
    if f"{MEASURE}_low" not in table.columns:
        added[DETECTABLE] = math.nan
        return added
    half_widths = (table[f"{MEASURE}_high"] - table[f"{MEASURE}_low"]).to_numpy(float) / 2
    detectable = half_widths * DETECTABLE_PER_HALF_WIDTH
    added[DETECTABLE] = detectable
    is_overall = (table["kind"] == "overall").to_numpy()
    marked = ~is_overall & (detectable > FLAG_RATIO * detectable[is_overall][0])
    added.loc[marked, FEW_ROWS] = [f"few rows: could only detect {number_text(value)} or more"
                                   for value in detectable[marked]]
    return added


def report_lines_of(table: pd.DataFrame) -> list[str]:
    """This reading's lines of the Report's Segments section, read from the Segment table
    `table`: one for each marked Segment, naming it with its mark and the rule that marked
    it."""
    marked = table[table[FEW_ROWS] != ""]
    closing = (f"): more than {FLAG_RATIO} times what every row could detect. The figure is "
               f"the shift in its 90th-percentile error its rows would find "
               f"{percent_text(DETECTABLE_POWER)} of the time in a two-sided test at 95%; a "
               "smaller one could be missed.")
    return (marked["segment"] + " (" + marked[FEW_ROWS] + closing).to_list()
