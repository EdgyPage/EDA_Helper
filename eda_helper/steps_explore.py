"""explore's steps, in the order build ticket 09's Workflow lists them: each a plain
function from `StepInputs` to `StepResult` that writes nothing; the runner writes what it
returns.

Written by build ticket 41 (explore's steps), without renaming or adding a step;
until then each raises NotImplementedError.
"""

from __future__ import annotations

from .records import StepInputs, StepResult


def run_plan_proposal(inputs: StepInputs) -> StepResult:
    """The Run plan (a Decision); no later step runs before its Decision."""
    raise NotImplementedError("build ticket 41 writes run_plan_proposal")


def clean_dataset_and_objective(inputs: StepInputs) -> StepResult:
    """Read the Clean dataset and the Objective."""
    raise NotImplementedError("build ticket 41 writes clean_dataset_and_objective")


def distributions(inputs: StepInputs) -> StepResult:
    """Each Predictor's whole distribution, with fits before and after its transform."""
    raise NotImplementedError("build ticket 41 writes distributions")


def predictors_against_targets(inputs: StepInputs) -> StepResult:
    """Each Predictor against each Target: the test grid and the association matrix."""
    raise NotImplementedError("build ticket 41 writes predictors_against_targets")


def collinearity_and_pruning(inputs: StepInputs) -> StepResult:
    """Collinearity, and the VIF pruning Proposal (a Decision)."""
    raise NotImplementedError("build ticket 41 writes collinearity_and_pruning")


def models(inputs: StepInputs) -> StepResult:
    """The naive and pruned models, scored on the Validation part."""
    raise NotImplementedError("build ticket 41 writes models")


def segments_and_leads(inputs: StepInputs) -> StepResult:
    """Segments and Leads, with the best model per Segment."""
    raise NotImplementedError("build ticket 41 writes segments_and_leads")


def confirmation(inputs: StepInputs) -> StepResult:
    """The chosen models scored once on the Confirmation part."""
    raise NotImplementedError("build ticket 41 writes confirmation")
