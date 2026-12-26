"""The fills explore's models read for missing values: the Run file's, those of the fill
Proposal a Decision accepted, and the Proposal itself with the rows each Predictor costs.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import pandas as pd

from .artifacts import artifact_id_of
from .clean_dataset import TRAINING
from .run_log.lineage import decision_in, stands
from .missing_data import fill_costs_of, fill_proposal_of
from .records import ArtifactData, Proposal, StepResult
from .refusals import refuse
from .run_file import FILLS
from .steps_explore import _every_predictor_in, _table_artifact
from .steps_explore_model_rows import (
    _left_out_column_of, _part_positions_of, _unvarying_sentence,
)
from .suite_models import ModelRows, fill_lineage_of, fill_training_rows_of, fills_table_of


# The table of the Training rows each Predictor costs, which a fill Proposal cites.
FILL_COSTS = "table:fill-costs"
# The warning naming each fill's indicator left out since it never varies on Training.
FILL_WARNING = "test:fill-warning"


@dataclass(frozen=True, kw_only=True)
class _FillProposal:
    """A Target's fill Proposal and the table it cites, of the Training rows each
    Predictor costs its models (`missing_data.fill_costs_of`)."""

    proposal: Proposal
    costs: ArtifactData


def _fill_proposal_of(run_file: dict[str, object], profile: dict[str, object],
                      sets: dict[str, list[str]],
                      columns: dict[str, pd.Series]) -> _FillProposal | None:
    """The Target's fill Proposal (`missing_data.fill_proposal_of`), over the Predictors the
    Run file's `columns.fills` doesn't fill already, on the Training rows the models would
    read but for a missing Predictor (`suite_models.fill_training_rows_of`); with the table
    it cites. None where the complete rows keep enough."""
    target = profile["target"]
    named = run_file["columns"]["fills"]
    training = fill_training_rows_of(columns, target, unit_key=profile["unit_key"],
                                     left_out=_left_out_column_of(columns))
    unfilled = [name for name in _every_predictor_in(sets) if name not in named]
    costs_id = artifact_id_of(FILL_COSTS, target)
    proposal = fill_proposal_of(columns, target, unfilled, training, costs_id)
    if proposal is None:
        return None
    return _FillProposal(proposal=proposal, costs=_table_artifact(
        costs_id, f"The Training rows each Predictor costs {target}'s models",
        fill_costs_of(columns, unfilled, training),
        "Each number Predictor's count of the Training rows missing it, which a model would "
        "otherwise read, most first; a category costs none, as its missing values are read as "
        "their own level."))


def _fills_of(run_file: dict[str, object],
              proposal: Proposal | None) -> tuple[dict[str, str], dict[str, object] | None]:
    """The fills the models read: the Run file's `columns.fills`, and those of the fill
    Proposal its Decision accepted (its change) or changed (its new value, an object of
    columns each with its fill); with the Decision that added any, or None."""
    fills = dict(run_file["columns"]["fills"])
    if proposal is None:
        return fills, None
    if not stands(decision_in(run_file["decisions"], proposal.id)):
        return fills, None
    decision = run_file["decisions"][proposal.id]
    added = proposal.change["fills"]
    if decision["answer"] == "change":
        added = decision["new_value"]
        if isinstance(added, dict) and isinstance(added.get("fills"), dict):
            added = added["fills"]
        if not isinstance(added, dict) or not set(added.values()) <= set(FILLS):
            refuse(f"The Decision on {proposal.id} fills {added!r}, and a fill Decision names "
                   f"columns each with one of the fills: {', '.join(FILLS)}. Decide again "
                   f'with run.decide("{proposal.id}", {{...}}), such as '
                   f'{{"{proposal.columns[0]}": "median"}}.')
    return fills | added, {"id": proposal.id, "fills": added, **decision}


def _fills_result(rows: ModelRows, proposal: _FillProposal | None,
                  filled_by: dict[str, object] | None) -> StepResult:
    """The fills the models read, as a table and a Lineage entry for each filled
    Predictor, the Decision that added it named, and a warning naming each indicator left
    out since it never varies on Training; and the fill Proposal, citing the rows each
    Predictor costs, where one is made."""
    target = rows.target
    result = StepResult()
    if rows.fills:
        fills_id = artifact_id_of("table:model-fills", target)
        result.artifacts.append(_table_artifact(
                fills_id, f"The fills {target}'s models read", fills_table_of(rows),
                "Each Predictor's missing values filled for the models alone, worked out on "
                "the Training part only: its fill, the value it gives, the column marking the "
                "filled rows, and the rows it filled among those the models read in all three "
                "parts, Training, Validation and Confirmation. The Clean dataset keeps its "
                "missing values."))
        for entry in fill_lineage_of(rows, fills_id):
            if filled_by is not None and entry.column in filled_by["fills"]:
                entry = replace(entry, decision_id=str(filled_by["id"]),
                                accepted_in_bulk=bool(filled_by["made_in_bulk"]))
            result.lineage_entries.append(entry)
    if rows.unvarying_indicators:
        sentence = _unvarying_sentence(rows.unvarying_indicators)
        result.artifacts.append(ArtifactData(
            id=artifact_id_of(FILL_WARNING, target), kind="test result",
            title="A fill's indicator was left out", caption=sentence,
            n=len(_part_positions_of(rows, TRAINING)), data={"warning": sentence}))
    if proposal is not None:
        result.artifacts.append(proposal.costs)
        result.proposals.append(proposal.proposal)
    return result
