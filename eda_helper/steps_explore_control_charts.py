"""The weekly control charts of explore's `distributions` step: one for each Target with
a date, and one for each Predictor the suite names with `control_chart:<column>`, each read
with the run rules the suite adds.
"""

from __future__ import annotations

import pandas as pd

from .artifacts import artifact_id_of
from .charts_distributions import left_out_sentence
from .records import ArtifactData
from .refusals import refuse
from .steps_explore import MEASURE_TYPES, YES_NO_TYPES, _arguments_of
from .suite_control_charts import RUN_RULES, ControlChart, chart_table_of, weekly_chart_of


# The suite's names that take arguments after a colon.
CONTROL_CHART = "control_chart"


def _chart_artifacts(added: list[str], profile: dict[str, object],
                     columns: dict[str, pd.Series]) -> list[ArtifactData]:
    """The weekly control chart of a number or yes/no Target, and of each Predictor
    `control_chart:` names, where the Target has a date; none without one."""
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
    artifacts = []
    for name, artifact_id in charted:
        if profile["types"][name] not in chartable:
            refuse(f"A control chart charts a number or yes/no column, and {name} is a "
                   f"{profile['types'][name]} column. Take control_chart:{name} out of "
                   "suite.add.")
        chart = weekly_chart_of(columns[name], columns[date], rules)
        if chart is not None:
            artifacts.append(_chart_artifact(artifact_id, name, chart))
    return artifacts


def _chart_artifact(artifact_id: str, name: str, chart: ControlChart) -> ArtifactData:
    """A weekly control chart as its table (`suite_control_charts.chart_table_of`)."""
    each_week = "the week's mean (for yes/no, its share of yes) as one point"
    return ArtifactData(
        id=artifact_id, kind="table", title=f"{name} week by week",
        caption=" ".join([f"{name} each week on the {chart.chart} chart, {each_week}, from the "
                          "Training and Validation rows, with limits at 3 sigma.",
                          *chart.notes, left_out_sentence(chart.rows_missing,
                                                          "with no value")]),
        n=chart.n, data=chart_table_of(chart))
