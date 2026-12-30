"""The weekly control charts of explore's `distributions` step: one for each Target with
a date, and one for each Predictor the suite names with `control_chart:<column>`, each read
with the run rules the suite adds. Beside them, the process capability of the Target or a
measured Predictor that the suite names with `capability:<column>:<LSL>:<USL>[:<target>]`
(`capability.capability_of`), read on the rows its control chart reads: by weeks of the
Target's date where it has one, else Pp and Ppk alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .artifacts import artifact_id_of
from .capability import Capability, capability_of
from .clean_dataset import (LEFT_OUT_COLUMN, PART_COLUMN, TRAINING, eligible_part_rows,
                            open_clean_dataset, read_split_units)
from .records import ArtifactData
from .refusals import refuse
from .run_file import capability_limits
from .run_log.lineage import read_lineage
from .steps_describe import _capability_table_of, _weekly_chart_artifact, _weeks_by_part_of
from .steps_explore import (
    MEASURE_TYPES, SEED, YES_NO_TYPES, _arguments_of,
)
from .suite_control_charts import RUN_RULES, day_count_columns_of, weekly_chart_of
from .suite_transforms import numbers_of


# The suite's names that take arguments after a colon.
CONTROL_CHART = "control_chart"
CAPABILITY = "capability"
# The ids of a capability's table and graph, and the size that counts the capabilities read.
CAPABILITY_ID = "table:capability"
CAPABILITY_GRAPH_ID = "graph:capability"
CAPABILITY_CALLS = "capability_week_resampling_calls"


def _charts_and_capabilities(added: list[str], profile: dict[str, object],
                             columns: dict[str, pd.Series], study_folder: Path,
                             level: float) -> tuple[list[ArtifactData], dict[str, int]]:
    """The weekly control charts (`_control_chart_artifacts`) and, beside them, the
    capability of each column a `capability:` name in `added` asks for, read on `columns`
    (the eligible Training rows) at confidence `level`; with the sizes they cost."""
    artifacts = _control_chart_artifacts(added, profile, columns, study_folder)
    asked = _capabilities_asked(added, profile)
    units = None
    if asked:
        units = _capability_units(study_folder, profile)
    charted = {profile["target"], *(parts[1] for parts in _arguments_of(added, CONTROL_CHART))}
    for request in asked:
        _, capability = _capability_of(request, columns, units, profile["date_column"], level)
        artifacts.append(_capability_artifact(request, profile["date_column"], capability,
                                              request.column in charted))
    return artifacts, {CAPABILITY_CALLS: len(asked)}


def _control_chart_artifacts(added: list[str], profile: dict[str, object],
                             columns: dict[str, pd.Series], study_folder: Path
                             ) -> list[ArtifactData]:
    """The weekly control chart of a number or yes/no Target, and of each Predictor
    `control_chart:` names, where the Target has a date; none without one, nor of a column
    that counts the days since a date's first."""
    date = profile["date_column"]
    if date is None:
        return []
    target = profile["target"]
    chartable = (*MEASURE_TYPES, *YES_NO_TYPES)
    rule_names = [rule.name for rule in RUN_RULES]
    rules = [name for name in added if name in rule_names]
    charted = []
    if profile["types"][target] in chartable:
        charted.append((target, artifact_id_of("table:control-chart", target)))
    for parts in _arguments_of(added, CONTROL_CHART):
        if parts[1] in profile["predictors"]:
            charted.append((parts[1], artifact_id_of("table:control-chart", target, parts[1])))
    folder = study_folder / profile["dataset"]
    not_charted = _uncharted_day_counts(added, profile, study_folder)
    split = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
    weeks = _weeks_by_part_of(folder, date, np.flatnonzero(eligible_part_rows(split, TRAINING)))
    artifacts = []
    for name, artifact_id in charted:
        if name in not_charted:
            continue
        if profile["types"][name] not in chartable:
            refuse(f"A control chart charts a number or yes/no column, and {name} is a "
                   f"{profile['types'][name]} column. Take control_chart:{name} out of "
                   "suite.add.")
        chart = weekly_chart_of(columns[name], columns[date], rules)
        if chart is not None:
            artifacts.append(_weekly_chart_artifact(artifact_id, name, chart, weeks,
                                                    rows_read="the eligible Training rows"))
    return artifacts


def _uncharted_day_counts(added: list[str], profile: dict[str, object], study_folder: Path
                     ) -> list[str]:
    """The Target and the Predictors `control_chart:` names in `added` that would be charted
    but only count the days since a date's first; none where the Target has no date."""
    if profile["date_column"] is None:
        return []
    lineage, _ = read_lineage(study_folder / profile["dataset"])
    day_counts = day_count_columns_of(lineage)
    asked = [parts[1] for parts in _arguments_of(added, CONTROL_CHART)
             if parts[1] in profile["predictors"]]
    return [name for name in dict.fromkeys([profile["target"], *asked]) if name in day_counts]


@dataclass(frozen=True, kw_only=True)
class CapabilityAsked:
    """A `capability:` name in suite.add, read once: the name, its column, its spec limits
    and target (each None where it names none), and the ids of its table and graph."""

    name: str
    column: str
    lower: float | None
    upper: float | None
    target: float | None
    table_id: str
    graph_id: str


def _capabilities_asked(added: list[str], profile: dict[str, object]) -> list[CapabilityAsked]:
    """Each `capability:` name in `added` that asks for the Target or one of its Predictors
    (as `control_chart:` charts them), read; refused for a column that isn't a number
    column."""
    target = profile["target"]
    asked = []
    for parts in _arguments_of(added, CAPABILITY):
        name = ":".join(parts)
        column = parts[1]
        if column not in (target, *profile["predictors"]):
            continue
        if profile["types"][column] not in MEASURE_TYPES:
            refuse(f"{name} asks for the capability of {column}, which is a "
                   f"{profile['types'][column]} column, not a number column (a measure). "
                   f"Name a number column, or take {name} out of suite.add.")
        ids = [target]
        if column != target:
            ids.append(column)
        lower, upper, target_value = capability_limits(name)
        asked.append(CapabilityAsked(
            name=name, column=column, lower=lower, upper=upper, target=target_value,
            table_id=artifact_id_of(CAPABILITY_ID, *ids),
            graph_id=artifact_id_of(CAPABILITY_GRAPH_ID, *ids)))
    return asked


def _capability_units(study_folder: Path, profile: dict[str, object]) -> np.ndarray | None:
    """The Split's Unit codes on the eligible Training rows, in their order, where the
    Clean dataset carries them; None where it doesn't."""
    folder = study_folder / profile["dataset"]
    split = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
    units = read_split_units(folder, len(split[PART_COLUMN]))
    if units is None:
        return None
    positions = np.flatnonzero(eligible_part_rows(split, TRAINING))
    return np.asarray(units)[positions]


def _capability_of(request: CapabilityAsked, columns: dict[str, pd.Series],
                   units: np.ndarray | None, date: str | None,
                   level: float) -> tuple[np.ndarray, Capability]:
    """The values of the column `request` asks for and their capability at confidence
    `level`, read on `columns` (the eligible Training rows, with `units` their Units):
    by weeks of the Target's date `date` where it has one, the share outside spec resampling
    the Units where there are any. The one reading of explore's capability, the step's and
    the Report's graph's."""
    values = numbers_of(columns[request.column])
    dates = None
    if date is not None:
        dates = columns[date]
    capability = capability_of(values, lower=request.lower, upper=request.upper,
                               target=request.target, dates=dates, units=units, seed=SEED,
                               level=level)
    return values, capability


def _capability_artifact(request: CapabilityAsked, date: str | None, capability: Capability,
                         charted: bool) -> ArtifactData:
    """A capability reading as its table: the observed share outside spec first, then each
    index with its interval (describe's table of it), captioned with its wording; where the
    column has a date but no weekly control chart (`charted` false), the caption says how to
    draw the chart its flagged weeks come from."""
    column = request.column
    rows_read = "eligible Training rows with a value"
    chart_note = []
    if date is not None and charted:
        rows_read += f" and a date in {date}, the rows its weekly control chart reads"
    elif date is not None:
        rows_read += f" and a date in {date}, read week by week"
        chart_note.append(f"Its weekly control chart isn't drawn here: add "
                          f"{CONTROL_CHART}:{column} to suite.add to see the weeks it flags.")
    caption = " ".join([f"The capability of {column} against its spec limits, on the "
                        f"{rows_read}.", *chart_note, *capability.lines])
    return ArtifactData(id=request.table_id, kind="table", title=f"Capability of {column}",
                        caption=caption, n=capability.n, data=_capability_table_of(capability))
