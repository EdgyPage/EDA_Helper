"""explore's first step, the Run plan (`run_plan.run_plan_result`): no later step
runs before its Decision (`steps_explore` describes the Workflow whole).
"""

from __future__ import annotations

from .records import StepInputs, StepResult
from .run_plan import run_plan_result
from .steps_explore_run_log import log_run_plan


def run_plan_proposal(inputs: StepInputs) -> StepResult:
    """The Run plan (a Decision); no later step runs before its Decision."""
    result = run_plan_result(inputs, "explore")
    log_run_plan(inputs, result)
    return result
