"""The Run plan: the list of what a run will make, by Target, Grouping column and Period,
with each column role's checks (Refuse and Warn), written as a Proposal the suite waits
on.

Written by build ticket 31 (the Run plan); until then a stub.
"""

from __future__ import annotations

from .records import StepInputs, StepResult


def run_plan_result(inputs: StepInputs, workflow: str) -> StepResult:
    """The Run plan of a run of `workflow` ("explore", "effects" or "periods"): its Proposal,
    with its checks and counts, and its Artifact. The one function the first step of each of
    those Workflows calls."""
    raise NotImplementedError("build ticket 31 writes run_plan_result")
