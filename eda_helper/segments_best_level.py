"""The Segment reading of the best level: each Grouping column's Segments compared with the
best of them by `best_level.comparison_with_best`, with each Segment's spread, raw and after
the model, and the Report's lines saying how far each ran from the best, with no causal
clause."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Protocol

import numpy as np
import pandas as pd

from .best_level import comparison_with_best
from .text import number_text
from .wording import joined_as_list

# The columns this reading adds, with their types, each NA on a row it compares with nothing.
COLUMNS = {"best_level_column": "string", "compared_with": "string", "tied_for_best": "boolean",
           "difference_from_best": "float64", "difference_from_best_low": "float64",
           "difference_from_best_high": "float64", "spread": "float64",
           "adjusted_spread": "float64", "tied_for_consistent": "boolean",
           "best_level_reading": "string"}
# Each of `COLUMNS` read from `best_level.comparison_with_best`'s table, by its name there.
_FROM_COMPARISON = {"tied_for_best": "tied_for_best", "difference_from_best": "difference",
                    "difference_from_best_low": "low", "difference_from_best_high": "high",
                    "spread": "spread", "adjusted_spread": "adjusted_spread",
                    "tied_for_consistent": "tied_for_consistent",
                    "best_level_reading": "reading"}


class _Segment(Protocol):
    """What this reading reads of a `segments.Segment`, named apart to keep `segments`, which
    imports this module, out of its imports."""

    name: str
    kind: str
    columns: list[str]

    @property
    def positions(self) -> np.ndarray: ...


def columns_of(table: pd.DataFrame, *, segments: Sequence[_Segment], actual: np.ndarray,
               predicted: np.ndarray, better: str | None, level: float,
               smallest_difference: float | None) -> pd.DataFrame:
    """The columns this reading adds to the Segment table `table`
    (`segments.segment_table_of`, of `segments` scored on `actual` by `predicted`), row for
    row with it. Every reading is given `smallest_difference`; this one doesn't use it.

    The Segments of one Grouping column (naive, by that column alone) are compared with each
    other at the confidence level `level` (such as 0.95, not a level of a column), one
    comparison per column, in the direction `better` ("higher" or "lower"; with None, each is
    compared with one with as many rows as any and none is called best). Each such row gets
    `best_level_column`, the column; `compared_with`, the
    Segment it is compared with; `tied_for_best`; `difference_from_best`, its mean less that
    Segment's, with its interval `difference_from_best_low` to `_high` (Hsu's comparison with
    the best: wide enough to hold for every Segment compared at once, so a Segment whose
    interval holds 0 is tied with the best); `spread`, its rows' standard deviation;
    `adjusted_spread`, that of what the Target's explanatory model leaves
    (`actual - predicted`);
    `tied_for_consistent`; and `best_level_reading`, one of the four readings ("" where none
    is given). Every other row (overall, a Segment by two columns or found by a search, one
    folded into "Other" past `best_level.LEVELS_SHOWN`) gets NA."""
    added = pd.DataFrame({name: pd.Series(np.nan, index=table.index).astype(kind)
                          for name, kind in COLUMNS.items()})
    place_of = dict(zip(table["segment"], table.index, strict=True))
    by_column: dict[str, list[_Segment]] = {}
    for segment in segments:
        if segment.kind == "naive" and len(segment.columns) == 1 and segment.name in place_of:
            by_column.setdefault(segment.columns[0], []).append(segment)
    for column, compared in by_column.items():
        if len(compared) < 2:
            continue
        positions = np.concatenate([segment.positions for segment in compared])
        # Each row's Segment as its place in `compared`, never as its name's text.
        codes = np.repeat(np.arange(len(compared)),
                          [len(segment.positions) for segment in compared])
        comparison = comparison_with_best(
            actual[positions], codes, better=better, level=level,
            adjusted=actual[positions] - predicted[positions])
        name_of = {code: segment.name for code, segment in enumerate(compared)}
        read = comparison.table[comparison.table["level"].isin(list(name_of))]
        rows = [place_of[name_of[code]] for code in read["level"]]
        added.loc[rows, "best_level_column"] = column
        added.loc[rows, "compared_with"] = name_of[comparison.reference]
        for name, source in _FROM_COMPARISON.items():
            added.loc[rows, name] = read[source].to_numpy()
    return added


def report_lines_of(table: pd.DataFrame) -> list[str]:
    """This reading's lines of the Report's Segments section, read from the Segment table
    `table` with `columns_of`'s columns: for each Grouping column compared, which Segment ran
    best and which tied with it, how far each other Segment ran from the best with its
    interval, and where the best and the most consistent Segments clearly differ. A Segment
    tied for best is said not to be shown to run worse than it, never to run the same; where
    every Segment ties, none is named best.
    A table this reading wasn't added to, such as one whose Target has no Grouping column to
    compare by, gets none."""
    if "best_level_column" not in table:
        return []
    lines: list[str] = []
    # Every compared row has both ties read, so each is a plain bool here.
    compared = table[table["best_level_column"].notna()].astype(
        {"tied_for_best": bool, "tied_for_consistent": bool})
    for column, group in compared.groupby("best_level_column", sort=False):
        reference = group["compared_with"].iloc[0]
        if not group["tied_for_best"].any():
            lines += _lines_with_no_best(column, reference, group)
        else:
            lines += _lines_with_a_best(column, reference, group)
    return lines


def _lines_with_a_best(column: str, best: str, group: pd.DataFrame) -> list[str]:
    """One column's lines where a direction is better: the best, those tied with it, how far
    each other ran from it, and a clear mismatch with the most consistent. Where every
    Segment tied for best, none is named best, since the data can't tell them apart."""
    if group["tied_for_best"].all():
        return [f"Every Segment by {column} tied for best, so none is named best: the data "
                f"can't tell {joined_as_list(group['segment'].tolist())} apart."]
    tied = group.loc[group["tied_for_best"] & (group["segment"] != best), "segment"].tolist()
    opening = f"{best} ran best"
    if tied:
        verb = "wasn't" if len(tied) == 1 else "weren't"
        opening += f", and {joined_as_list(tied)} {verb} shown to run worse than it"
    lines = [opening + "."]
    for row in group[~group["tied_for_best"]].to_dict("records"):
        lines.append(_difference_line(row, "the best Segment's"))
    if not group["spread"].notna().any():
        return lines
    steadiest = group.loc[group["spread"].astype(float).idxmin()]
    if steadiest["segment"] != best:
        best_row = group[group["segment"] == best].iloc[0]
        if not steadiest["tied_for_best"] and not best_row["tied_for_consistent"]:
            lines.append(f"The best Segment by {column}, {best}, isn't the most consistent "
                         f"one, {steadiest['segment']}: the pair is worth investigating.")
    return lines


def _lines_with_no_best(column: str, reference: str, group: pd.DataFrame) -> list[str]:
    """One column's lines where no direction is better: what each is compared with, and how
    far each Segment whose interval leaves out 0 ran from it."""
    lines = [f"The Target has no `better` direction in its Objective, so each Segment by "
             f"{column} is compared with {reference}, which has as many rows as any, and none "
             "is called best."]
    for row in group.to_dict("records"):
        interval_holds_zero = (row["difference_from_best_low"] <= 0
                               <= row["difference_from_best_high"])
        if row["segment"] != reference and not interval_holds_zero:
            lines.append(_difference_line(row, f"{reference}'s"))
    return lines


def _difference_line(row: dict, compared_with: str) -> str:
    """How far a Segment's row ran from `compared_with`, with its interval: "north ran 3.3
    above the best Segment's (2.9 to 3.7).", the interval on the same scale as the size, so
    a Segment that ran below gets its interval's ends turned positive, and each number to the
    first significant figure of the interval's width, but never fewer than one decimal, so a
    wide interval doesn't round the size onto one of its ends."""
    low, high = row["difference_from_best_low"], row["difference_from_best_high"]
    width = high - low
    decimals = max(1, -math.floor(math.log10(width))) if width > 0 else 1
    difference = row["difference_from_best"]
    direction = "above" if difference > 0 else "below"
    if difference <= 0:
        low, high = -high, -low
    return (f"{row['segment']} ran {number_text(abs(difference), decimals=decimals)} "
            f"{direction} {compared_with} ({number_text(low, decimals=decimals)} to "
            f"{number_text(high, decimals=decimals)}).")
