"""Every final Predictor's Lineage, back to its Raw data columns: entries made from
change records, "left as it was" entries, entries accepted in bulk and each Cleaning
script's record, and `lineage.json` read and written in a Clean dataset's folder. The
runner refuses a step result that adds or changes a column without a change record.

Written by build ticket 06 (Lineage and Artifacts); until then a stub.
"""

from __future__ import annotations

from .records import LineageEntry


def add_lineage_entry(lineage: list[LineageEntry], entry: LineageEntry) -> None:
    """Add `entry` to `lineage`, refusing one without its reason. The one function that
    adds to a Lineage."""
    raise NotImplementedError("build ticket 06 writes add_lineage_entry")
