"""The Segment reading of the best level: in each Segment, which level of a category gives
the best Target."""

from __future__ import annotations

import pandas as pd


def columns_of(table: pd.DataFrame) -> pd.DataFrame:
    """The columns this reading adds to the Segment table `table`
    (`segments.segment_table_of`), row for row with it; none yet."""
    return pd.DataFrame(index=table.index)


def report_lines_of(table: pd.DataFrame) -> list[str]:
    """This reading's lines of the Report's Segments section, read from the Segment table
    `table`; none yet."""
    return []
