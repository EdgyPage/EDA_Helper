"""prepare's steps, in the order build ticket 09's Workflow lists them: each a plain
function from `StepInputs` to `StepResult` that writes nothing; the runner writes what it
returns.

Written by build ticket 40 (prepare's steps), without renaming or adding a step;
until then each raises NotImplementedError.
"""

from __future__ import annotations

from .records import StepInputs, StepResult


def raw_data_profile(inputs: StepInputs) -> StepResult:
    """Read every Raw data source as strings and profile it."""
    raise NotImplementedError("build ticket 40 writes raw_data_profile")


def cleaning_scripts(inputs: StepInputs) -> StepResult:
    """Run each Cleaning script on its Raw data source."""
    raise NotImplementedError("build ticket 40 writes cleaning_scripts")


def type_proposals(inputs: StepInputs) -> StepResult:
    """Propose each column's type (a Decision)."""
    raise NotImplementedError("build ticket 40 writes type_proposals")


def column_proposals(inputs: StepInputs) -> StepResult:
    """Propose missing markers, drops, and constant and identifier columns (a Decision)."""
    raise NotImplementedError("build ticket 40 writes column_proposals")


def transform_proposals(inputs: StepInputs) -> StepResult:
    """Propose transforms, Target-blind, each a new column beside its raw one (a
    Decision)."""
    raise NotImplementedError("build ticket 40 writes transform_proposals")


def split_proposal(inputs: StepInputs) -> StepResult:
    """Propose the Split (a Decision)."""
    raise NotImplementedError("build ticket 40 writes split_proposal")


def clean_dataset_export(inputs: StepInputs) -> StepResult:
    """Export the Clean dataset."""
    raise NotImplementedError("build ticket 40 writes clean_dataset_export")
