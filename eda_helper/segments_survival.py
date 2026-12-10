"""The Segment reading of time to event: in each Segment, how long until the event happens.

A time-to-event Target's Segments are read by their follow-up, not by a model's misses:
`segment_table_of` gives each Segment's Units, events and censored Units, its median days to
the event and its restricted mean days without it, each with its interval; `columns_of` reads
each row's sentence from those figures, and `report_lines_of` gives the sentences to the
Report. A Segment table of a model's misses holds no follow-up, so this reading adds nothing
to it."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import survival
from .text import number_text
from .wording import count_of

# The column holding what the Target's event is, as a past participle ("reached
# churn_date"), and the column of each row's sentence this reading adds.
EVENT = "event"
READING = "time_to_event"
# The span a restricted mean reads, as a sentence says it.
RESTRICTED_SPAN = f"the first {number_text(survival.HORIZON_DAYS[-1])} days"
# The figures of a curve and its restricted mean, as `figures_of` names them.
FIGURES = ("median days", "median low", "median high", "restricted mean days",
           "restricted mean low", "restricted mean high")


def segment_table_of(segments: list[tuple[str, str, np.ndarray]],
                     durations: survival.Durations, *, event: str, level: float
                     ) -> pd.DataFrame:
    """One row per Segment, given as its name, its kind and its rows' positions in the part
    (`segments.Segment`), after one for every Unit ("overall"), of the follow-up `durations`
    of the same part's rows: its Units followed, events and
    censored Units, its median days to the `event` and its restricted mean days without it
    up to the last of `survival.HORIZON_DAYS`, each with its interval at confidence `level`
    (blank where under two Units are followed), and its sentence (`columns_of`)."""
    rows = [_row_of("overall", "overall", durations, level)]
    for name, kind, positions in segments:
        kept = np.isin(durations.rows, positions)
        rows.append(_row_of(name, kind, durations.at(kept), level))
    table = pd.DataFrame(rows)
    table[EVENT] = event
    return pd.concat([table, columns_of(table, level=level, smallest_difference=None)], axis=1)


def _row_of(name: str, kind: str, part: survival.Durations, level: float
            ) -> dict[str, object]:
    """One Segment's row of `segment_table_of`."""
    row: dict[str, object] = {"segment": name, "kind": kind, "units": len(part.time),
                              "events": int(part.event.sum()), "censored": part.censored}
    figures = dict.fromkeys(FIGURES, math.nan)
    if len(part.time) >= 2:
        curve, = survival.kaplan_meier_of(part, level=level)
        figures = figures_of(curve, survival.restricted_mean_of(part, level=level))
    return row | figures


def figures_of(curve: survival.Curve, restricted: survival.Estimate) -> dict[str, float]:
    """The `FIGURES` of a Kaplan-Meier `curve` and the `restricted` mean of the same Units:
    the median days to the event and the restricted mean days without it, each with its
    interval, as a Segment table and explore's table of each level hold them."""
    median_low, median_high = curve.median_interval
    restricted_low, restricted_high = restricted.interval
    return dict(zip(FIGURES, (curve.median, median_low, median_high, restricted.estimate,
                              restricted_low, restricted_high), strict=True))


def columns_of(table: pd.DataFrame, *, level: float,
               smallest_difference: float | None) -> pd.DataFrame:
    """The columns this reading adds to the Segment table `table`, row for row with it.
    Every reading is given `level` and `smallest_difference`; this one uses neither. It adds
    `time_to_event`, each Segment's sentence of how long until the event happens, read from
    the figures of `segment_table_of`. A table without them (a model's misses,
    `segments.segment_table_of`) gets none."""
    added = pd.DataFrame(index=table.index)
    if "median days" not in table.columns:
        return added
    added[READING] = [_sentence_of(row) for row in table.to_dict("records")]
    return added


def _sentence_of(row: dict[str, object]) -> str:
    """One row's sentence: its median days to the event, estimated from its Kaplan-Meier
    curve (past the censored Units, so never a count), or that the curve stays above half to
    the last day followed; and its restricted mean days without it, on average."""
    units, event = int(row["units"]), str(row[EVENT])
    if units < 2:
        return f"{count_of(units, 'Unit')} with a usable follow-up, too few to read"
    if math.isfinite(row["median days"]):
        sentence = (f"the median days to {event} of its {number_text(units)} Units, "
                    "estimated from its Kaplan-Meier curve, is "
                    f"{number_text(row['median days'])} days"
                    f"{_interval_text(row['median low'], row['median high'])}")
    else:
        sentence = (f"the Kaplan-Meier curve of its {number_text(units)} Units estimates "
                    f"over half without {event} to the last day followed, so its median "
                    "isn't known")
    return (f"{sentence}; in {RESTRICTED_SPAN}, its Units went "
            f"{number_text(row['restricted mean days'])} days on average before they had "
            f"{event}"
            f"{_interval_text(row['restricted mean low'], row['restricted mean high'])}")


def _interval_text(low: float, high: float) -> str:
    """An interval in brackets, " (400 to 560)", or "" where an end isn't known."""
    if not (math.isfinite(low) and math.isfinite(high)):
        return ""
    return f" ({number_text(low)} to {number_text(high)})"


def report_lines_of(table: pd.DataFrame) -> list[str]:
    """This reading's lines of the Report's Segments section, read from the Segment table
    `table`: each Segment's sentence (`columns_of`), every Unit's first; none for a table
    without them."""
    if READING not in table.columns:
        return []
    lines = []
    for row in table.to_dict("records"):
        name = row["segment"]
        if row["kind"] == "overall":
            name = "Every Unit"
        lines.append(f"{name}: {row[READING]}.")
    return lines
