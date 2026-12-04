"""periods's steps, in the order build ticket 09's Workflow lists them: each a plain
function from `StepInputs` to `StepResult` that writes nothing; the runner writes what it
returns.

Written by build ticket 42 (periods's steps), without renaming or adding a step;
until then each raises NotImplementedError.
"""

from __future__ import annotations

from .records import StepInputs, StepResult


def run_plan_proposal(inputs: StepInputs) -> StepResult:
    """The Run plan (a Decision); no later step runs before its Decision."""
    raise NotImplementedError("build ticket 42 writes run_plan_proposal")


def dated_clean_dataset(inputs: StepInputs) -> StepResult:
    """Read a dated Clean dataset."""
    raise NotImplementedError("build ticket 42 writes dated_clean_dataset")


def weekly_distances(inputs: StepInputs) -> StepResult:
    """The week-by-week distances between distributions."""
    raise NotImplementedError("build ticket 42 writes weekly_distances")


def found_periods(inputs: StepInputs) -> StepResult:
    """Find Periods: on the timeline, recurring, and by day of week."""
    raise NotImplementedError("build ticket 42 writes found_periods")


def held_out_tests(inputs: StepInputs) -> StepResult:
    """Test the Periods on held-out time."""
    raise NotImplementedError("build ticket 42 writes held_out_tests")


def period_column_proposal(inputs: StepInputs) -> StepResult:
    """Propose a Period column (a Decision)."""
    raise NotImplementedError("build ticket 42 writes period_column_proposal")
