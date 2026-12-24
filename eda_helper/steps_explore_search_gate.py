"""The shuffle check on the first rows a search would read: of a Target, before its search
(the Target gate), and of the space kNN would read (`steps_explore_search_neighbours`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict

import numpy as np

from .artifacts import artifact_id_of
from .clean_dataset import TRAINING, VALIDATION
from .halving import round_samples
from .records import ArtifactData, StepInputs
from .run_file import target_units_of
from .steps_explore import SEED
from .steps_explore_model_rows import _part_positions_of
from .suite_models import ModelRows, _design_of
from .target_gate import TARGET_GATE, TargetGate, target_gate_of


def _target_gate_of(inputs: StepInputs, rows: ModelRows) -> TargetGate:
    """The Target gate's check of the Target of `rows`, on the plain fit's design of every
    Predictor offered, each missing cell filled."""
    predictors = rows.predictor_sets["full"]

    def designs(training: np.ndarray, validation: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return (_design_of(rows, predictors, training, constant=False),
                _design_of(rows, predictors, validation, constant=False))
    return _shuffle_check_of(inputs, rows, designs)


def _shuffle_check_of(inputs: StepInputs, rows: ModelRows,
                      designs_of: Callable[[np.ndarray, np.ndarray],
                                           tuple[np.ndarray, np.ndarray]], *,
                      neighbours_alone: bool = False) -> TargetGate:
    """The Target of `rows` checked by its shuffles (`target_gate_of`), on the Training
    and Validation rows the search's first round of successive halving reads
    (`halving.round_samples`), and none of the Confirmation part. `designs_of` gives both
    parts' designs at their positions."""
    training_offered = _part_positions_of(rows, TRAINING)
    validation_offered = _part_positions_of(rows, VALIDATION)
    training, validation = next(round_samples(training_offered, validation_offered,
                                              rows.units, SEED))
    training_design, validation_design = designs_of(training, validation)
    return target_gate_of(
        rows.target, rows.target_type, neighbours_alone=neighbours_alone,
        training_design=training_design, training_values=rows.values[training],
        validation_design=validation_design, validation_values=rows.values[validation],
        seed=SEED, units=None if rows.units is None else rows.units[training],
        unit=target_units_of(inputs.run_file["objective"]).get(rows.target, ""),
        training_offered=len(training_offered), validation_offered=len(validation_offered))


def _target_gate_artifact(rows: ModelRows, gate: TargetGate) -> ArtifactData:
    """The gate's record: its scores, and each shuffle's count and p or why it couldn't run
    (TARGET_GATE)."""
    return ArtifactData(
        id=artifact_id_of(TARGET_GATE, rows.target), kind="test result",
        title=f"The Target gate of {rows.target}", caption=gate.sentences,
        n=gate.validation_rows, data=asdict(gate))
