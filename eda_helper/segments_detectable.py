"""The Segment reading of the detectable difference: the difference each Segment's rows could
detect at 80% power in a two-sided test at 5%, and a flag on a Segment whose detectable
difference is more than twice the one on every row."""

from __future__ import annotations

import pandas as pd

# The z for a difference detectable at 80% power in a two-sided test at 5%: 1.96 + 0.84.
DETECTABLE_Z = 2.80
# The z for a 95% interval, `intervals.normal_reach_of(0.95)`: a claim's 95% half-width
# times 2.80 / 1.96 is its detectable difference.
INTERVAL_Z = 1.96
# A Segment is flagged where its detectable difference is more than this many times
# the one on every row.
FLAG_RATIO = 2


def columns_of(table: pd.DataFrame) -> pd.DataFrame:
    """The columns this reading adds to the Segment table `table`
    (`segments.segment_table_of`), row for row with it; none yet."""
    return pd.DataFrame(index=table.index)


def report_lines_of(table: pd.DataFrame) -> list[str]:
    """This reading's lines of the Report's Segments section, read from the Segment table
    `table`; none yet."""
    return []
