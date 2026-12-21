"""What periods' step results hold, read the same way by each part of periods' Report: the
Artifacts and the Claims citing them, where a part was run, the guide links, and the timeline
and its periods rebuilt from their Artifacts.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from . import report
from .report_results import claims_of
from .artifacts import artifact_id_of
from .period_search import PeriodSearch, TimelinePeriods, TimeTable
from .records import ArtifactData, Claim, StepInputs
from .steps_periods import PERIOD_COLUMNS_ID


# What steps_periods writes in a caption before the boundaries the cross-check moves (in the
# Periods found) and around the weeks cut short (in the bands), which its Artifacts hold in
# no other field.
FRAGILE_WORDS = "so read them as uncertain: "


DROPPED_WORDS = re.compile(r"The weeks starting (.+?) are cut short by the first or last date")


# What a search's data are when its test keeps no Period: the default.
ONE_PERIOD = "one Period"


def _artifact(links: report.ReportLinks, artifact_id: str) -> ArtifactData | None:
    """The Artifact `artifact_id`, or None where the run made none."""
    return links.artifacts.get(artifact_id)


def _artifacts_starting(links: report.ReportLinks, start: str) -> list[ArtifactData]:
    """Every Artifact whose id starts with `start`, in the order the steps made them."""
    return [artifact for artifact_id, artifact in links.artifacts.items()
            if artifact_id.startswith(start)]


def _claims_citing(inputs: StepInputs, artifact_ids: list[str]) -> list[Claim]:
    """The claims that cite any of `artifact_ids`, in step order."""
    return [claim for claim in claims_of(inputs)
            if set(claim.citations) & set(artifact_ids)]


def _where(search: PeriodSearch) -> str:
    """Which rows a search read, in words: "Every row" or "At site = north"."""
    if search.segment is None:
        return "Every row"
    return f"At {search.segment}"


def _where_long(search: PeriodSearch) -> str:
    """Where a search looked, in words, its Target named: "staffing's Predictors, every row
    of clean-shifts-1, along shift_date"."""
    rows = "every row"
    if search.segment is not None:
        rows = f"the rows at {search.segment}"
    return (f"{search.target}'s Predictors, {rows} of {search.clean_dataset}, along "
            f"{search.date_column}")


def _guides(entries: list[str], links: report.ReportLinks) -> str:
    """A method span linking each of `entries` in the Statistics guide."""
    shown = ", ".join(report.guide_link(entry, links) for entry in entries)
    return f'<span class="method">The Statistics guide explains: {shown}</span>'


# --- The timeline and the distances, rebuilt from their Artifacts -----------------------------


def _time_table_of(links: report.ReportLinks, search: PeriodSearch) -> TimeTable:
    """What the strip and the heatmap draw of a search's time table, from its bands: each
    step's first day and rows, and the steps cut short by the first or last date."""
    bands = links.artifacts[artifact_id_of("table:bands", search.key)]
    grain = str(bands.data.columns[0])
    dropped = []
    cut_short = DROPPED_WORDS.search(bands.caption)
    if cut_short is not None:
        dropped = [np.datetime64(day, "D") for day in cut_short.group(1).split(", ")]
    return TimeTable(grain=grain, predictors=list(search.predictors),
                     starts=bands.data[grain].to_numpy().astype("datetime64[D]"),
                     rows=bands.data["rows"].to_numpy(dtype=np.int64), dropped=dropped,
                     quantiles={}, scales={}, medians={}, shares={}, levels={})


def _periods_of(links: report.ReportLinks, search: PeriodSearch, table: TimeTable
                ) -> TimelinePeriods:
    """The search's Periods for each count, as step 4's table holds them, with its distances:
    the count at the cost curve's bend, the runner-up, the modified BIC's marker, and each
    first step the cross-check moves."""
    found = links.artifacts[artifact_id_of("table:period-search", search.key)]
    labels = [str(start) for start in table.starts]
    starts = {}
    for row in found.data.to_dict("records"):
        starts[int(row["periods"])] = [labels.index(day) for day in
                                       str(row["first_steps"]).split(", ")]
    fragile = []
    if FRAGILE_WORDS in found.caption:
        moved = found.caption.split(FRAGILE_WORDS, 1)[1].rstrip(".")
        fragile = [labels.index(day) for day in moved.split(", ")]
    distances = links.artifacts[artifact_id_of("table:distances", search.key)].data
    return TimelinePeriods(
        distances=distances.drop(columns=table.grain).to_numpy(dtype=float),
        costs=dict(zip(found.data["periods"], found.data["cost"], strict=True)),
        starts=starts, count=_count_where(found.data, "at_the_bend"),
        runner_up=_count_where(found.data, "runner_up"),
        marked_count=_count_where(found.data, "modified_bic"), cross_check=[],
        fragile=fragile)


def _count_where(found: pd.DataFrame, marked: str) -> int:
    """The count of Periods on the row of step 4's table that `marked` marks."""
    (count,) = found.loc[found[marked].astype(bool), "periods"]
    return int(count)


def _timeline_test(links: report.ReportLinks, search: PeriodSearch) -> ArtifactData | None:
    """The search's timeline test, or None where it wasn't searched."""
    return _artifact(links, artifact_id_of("test:timeline", search.key))


def _summary_sentence(links: report.ReportLinks, search: PeriodSearch) -> str:
    """The search's sentence in the summary of Period columns: what its test said, or why it
    wasn't searched."""
    summary = links.artifacts[PERIOD_COLUMNS_ID].data
    (sentence,) = summary.loc[summary["search"] == search.key, "sentence"]
    return str(sentence)
