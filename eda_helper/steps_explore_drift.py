"""explore's `unusual_rows_and_drift` step: the unusual rows of each Clean dataset and how
far its Predictors drift between the Split's parts and between years, with the adversarial
validation of the parts, each added by `steps_explore`'s `add_unusual_row_findings` and
`add_drift_findings`, which describe's steps add too.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from . import intervals
from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, PARTS
from .records import StepInputs, StepResult
from .run_plan import add_result
from .run_summary import gathered_sizes
from .steps_explore import (
    PREDICTOR_TYPES, TRAINING, add_drift_findings, add_unusual_row_findings,
    _feature_origins, _opened_columns, _profile_of, _targets_of,
)
from .steps_prepare import WEIGHT_COLUMN


def unusual_rows_and_drift(inputs: StepInputs) -> StepResult:
    """Compare each Clean dataset once using its offered Predictors and Split."""
    targets = _targets_of(inputs)
    offered = {}
    for target in targets:
        profile = _profile_of(inputs.earlier, target)
        offered.setdefault(profile["dataset"], []).append(profile)
    result = StepResult()
    met = []
    for dataset, profiles in offered.items():
        found = _unusual_and_drift_of(inputs, dataset, profiles, set(targets))
        add_result(result, found)
        met.append(found.sizes)
    return replace(result, sizes=gathered_sizes(met))


def _unusual_and_drift_of(inputs: StepInputs, dataset: str, profiles: list[dict[str, object]],
                           targets: set[str]) -> StepResult:
    """Read only offered Predictor values, the Split and the date of this dataset."""
    profile, names = _drift_predictors_of(inputs.study_folder, profiles, targets)
    date = profile["date_column"]
    metadata = [PART_COLUMN, LEFT_OUT_COLUMN]
    if date is not None:
        metadata.append(date)
    columns = _opened_columns(inputs.study_folder, profile, [*names, *metadata])
    codes = columns.pop(PART_COLUMN).cat.codes.to_numpy(copy=True)
    marked = columns.pop(LEFT_OUT_COLUMN, None)
    if marked is not None:
        codes[marked.isin([True]).to_numpy()] = -1
    training = codes == PARTS.index(TRAINING)
    method = "isolation_forest"
    if "mahalanobis" in inputs.run_file["suite"]["add"]:
        method = "mahalanobis"
    result = StepResult(sizes={"p": len(names), "n_tr": int(training.sum())})
    add_unusual_row_findings(result, columns, names, training, method,
                             dataset=dataset, part=codes)
    add_drift_findings(result, columns, names, codes, date,
                       intervals.confidence_of(inputs.run_file), dataset=dataset)
    return result


def _drift_predictors_of(study: Path, profiles: list[dict[str, object]], targets: set[str]
                         ) -> tuple[dict[str, object], list[str]]:
    """Merge saved pooling Decisions and keep columns independent of outcome Lineage."""
    profile = profiles[0]
    top_levels = {}
    offered = set()
    reserved = {PART_COLUMN, LEFT_OUT_COLUMN, WEIGHT_COLUMN}
    for view in profiles:
        top_levels.update(view["top_levels"])
        offered.update(name for name in view["predictors"]
                       if view["types"].get(name) in PREDICTOR_TYPES)
    candidates = sorted(offered - targets - reserved)
    origins = _feature_origins(study, study / profile["dataset"], profile["derived_sets"],
                               [*candidates, *sorted(targets | reserved)])
    blocked = targets | reserved
    for name in targets | reserved:
        blocked |= set(origins[name])
    kept = [name for name in candidates if origins[name] and blocked.isdisjoint(origins[name])]
    return profile | {"top_levels": top_levels}, kept
