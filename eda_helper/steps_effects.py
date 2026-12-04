"""effects's steps, in the order build ticket 09's Workflow lists them: each a plain
function from `StepInputs` to `StepResult` that writes nothing; the runner writes what it
returns.

Written by build ticket 43 (effects's steps), without renaming or adding a step;
until then each raises NotImplementedError.
"""

from __future__ import annotations

from .records import StepInputs, StepResult


def run_plan_proposal(inputs: StepInputs) -> StepResult:
    """The Run plan (a Decision); no later step runs before its Decision."""
    raise NotImplementedError("build ticket 43 writes run_plan_proposal")


def graphs_and_units(inputs: StepInputs) -> StepResult:
    """Read the Causal graphs and their datasets, built into one row per Unit."""
    raise NotImplementedError("build ticket 43 writes graphs_and_units")


def graph_checks(inputs: StepInputs) -> StepResult:
    """Check each graph: time order, Unit keys, coverage and its implied independences."""
    raise NotImplementedError("build ticket 43 writes graph_checks")


def graph_search(inputs: StepInputs) -> StepResult:
    """Search the data for a graph, proposed as a new graph version."""
    raise NotImplementedError("build ticket 43 writes graph_search")


def adjustment_sets(inputs: StepInputs) -> StepResult:
    """Each Node's adjustment set, or why it can't be estimated."""
    raise NotImplementedError("build ticket 43 writes adjustment_sets")


def node_effects(inputs: StepInputs) -> StepResult:
    """One total-effect model per Node and exposure."""
    raise NotImplementedError("build ticket 43 writes node_effects")


def robustness(inputs: StepInputs) -> StepResult:
    """Robustness: each effect's E-value or robustness value."""
    raise NotImplementedError("build ticket 43 writes robustness")


def confirmation(inputs: StepInputs) -> StepResult:
    """The effects confirmed on the Confirmation part."""
    raise NotImplementedError("build ticket 43 writes confirmation")
