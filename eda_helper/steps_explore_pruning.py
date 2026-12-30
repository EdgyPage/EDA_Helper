"""explore's `collinearity_and_pruning` step (a Decision): each Target's VIFs and condition
indices, and its pruning Proposals, `prune:<target>:<members>`.
"""

from __future__ import annotations

from dataclasses import replace

from .artifacts import artifact_id_of
from .collinearity import (NEAR_DEPENDENCY_INDEX, VIF_FLAGS_SENTENCE, condition_indices,
                           pruning_proposals, vif_table)
from .records import ArtifactData, StepInputs, StepResult
from .run_summary import gathered_sizes
from .run_file import fits_models
from .steps_explore import _analysis_columns, _profile_of, _targets_of


# The captions of the collinearity tables.
VIF_CAPTION = ("Each Predictor's variance inflation factor (VIF), from eligible "
               "Training rows: how much its coefficient's variance grows because the other "
               f"Predictors overlap it. {VIF_FLAGS_SENTENCE}")
CONDITION_CAPTION = ("The condition indices of the Predictors' correlations. A row is a "
                     f"near-dependency where it passes two tests: its index is over "
                     f"{NEAR_DEPENDENCY_INDEX}, and two or more coefficients have over half "
                     "of their variance on it (a share over 0.5 in that coefficient's column). "
                     "Then one Predictor is nearly a weighted sum of "
                     "others, so their coefficients are imprecise and hard to tell apart. An "
                     f"index over {NEAR_DEPENDENCY_INDEX} alone doesn't show that.")


def collinearity_and_pruning(inputs: StepInputs) -> StepResult:
    """Collinearity, and the VIF pruning Proposal (a Decision), for each Target of two
    Predictors or more; the most terms of one Target's design (`q`), 0 where none has."""
    result = StepResult()
    met: list[dict[str, float]] = [{"q": 0}]
    for target in _targets_of(inputs):
        profile = _profile_of(inputs.earlier, target)
        predictors = profile["predictors"]
        if len(predictors) < 2:
            continue
        columns = _analysis_columns(inputs.study_folder, profile, predictors)
        vif_id = artifact_id_of("table:collinearity", target)
        vifs = vif_table(columns, predictors)
        # The design's terms: the constant, and the columns each Predictor takes.
        met.append({"q": 1 + int(vifs["df"].sum())})
        result.artifacts.extend([
            ArtifactData(id=vif_id, kind="table",
                         title=f"How much {target}'s Predictors overlap",
                         caption=VIF_CAPTION, n=len(columns[predictors[0]]),
                         data=vifs),
            ArtifactData(id=artifact_id_of("table:condition-indices", target), kind="table",
                         title=f"{target}'s Predictors: combinations that nearly cancel out",
                         caption=CONDITION_CAPTION, n=len(columns[predictors[0]]),
                         data=condition_indices(columns, predictors))])
        if not fits_models(inputs.run_file):
            continue
        for proposal in pruning_proposals(columns, predictors, [], vif_id):
            result.proposals.append(replace(
                proposal, id=_pruning_id(target, proposal.id)))
    return replace(result, sizes=gathered_sizes(met))


def _pruning_id(target: str, proposal_id: str) -> str:
    """A pruning Proposal's id for one Target, `prune:<target>:<members>`, since each Target
    has its own Predictors and its own pruning Decision."""
    return f"prune:{target}:{proposal_id.removeprefix('prune:')}"
