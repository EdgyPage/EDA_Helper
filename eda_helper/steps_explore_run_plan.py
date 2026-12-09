"""explore's first step, the Run plan (`run_plan.run_plan_result`): no later step
runs before its Decision (`steps_explore` describes the Workflow whole).
"""

from __future__ import annotations

from .records import StepInputs, StepResult
from .run_plan import run_plan_result


def run_plan_proposal(inputs: StepInputs) -> StepResult:
    """The Run plan (a Decision); no later step runs before its Decision."""
    return run_plan_result(inputs, "explore")
