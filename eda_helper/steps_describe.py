"""The steps of the `describe` Workflow, which describes each column of a Clean dataset and
how the columns relate, with no Target: each a plain function from `StepInputs` to
`StepResult` that writes nothing, in the order its Workflow (`workflows`) lists them.

1. `distributions` shows each column's whole distribution, with its fitted family.
2. `missingness` profiles where values are missing, and which columns go missing together.
3. `associations` measures how strongly each pair of columns is associated, ranked by
   effect size.
4. `collinearity` finds clusters of columns that overlap, with each column's VIF.
5. `row_groups` finds groups of rows alike, each described by how it differs from the rest.
6. `weekly_charts` charts each column week by week, when the data has a date.
7. `confirmation` measures the strongest pairs, found on the Training part, once on the
   Confirmation part.

In this version each step is named and finds nothing yet, so a `describe` run starts, and
stops at its Report, which comes later.
"""

from __future__ import annotations

from .records import StepInputs, StepResult


def distributions(inputs: StepInputs) -> StepResult:
    """Show each column's whole distribution, with the family of distributions that fits it
    best. Finds nothing yet."""
    return StepResult()


def missingness(inputs: StepInputs) -> StepResult:
    """Profile where values are missing: how many in each column, and which columns go
    missing together. Finds nothing yet."""
    return StepResult()


def associations(inputs: StepInputs) -> StepResult:
    """Measure how strongly each pair of columns is associated, ranked by effect size, the
    strongest with intervals at the run's confidence level. Finds nothing yet."""
    return StepResult()


def collinearity(inputs: StepInputs) -> StepResult:
    """Find clusters of columns that overlap (collinearity), with each column's variance
    inflation factor (VIF). Finds nothing yet."""
    return StepResult()


def row_groups(inputs: StepInputs) -> StepResult:
    """Find groups of rows alike, each described by how it differs from the rest. Finds
    nothing yet."""
    return StepResult()


def weekly_charts(inputs: StepInputs) -> StepResult:
    """Chart each column week by week (control charts), when the data has a date. Finds
    nothing yet."""
    return StepResult()


def confirmation(inputs: StepInputs) -> StepResult:
    """Measure the strongest pairs, found on the Training part, once on the Confirmation
    part. Finds nothing yet."""
    return StepResult()
