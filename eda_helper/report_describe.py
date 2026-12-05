"""The Report of the `describe` Workflow, built from its steps' results in the Report's shell.

The describe Report comes later: in this version `describe_report` refuses, so a `describe`
run stops before its Report, after its steps, which are named and find nothing yet.
"""

from __future__ import annotations

from .records import StepInputs
from .refusals import refuse
from .report import ReportPage


def describe_report(inputs: StepInputs) -> ReportPage:
    """The `describe` Workflow's Report, which this version doesn't write yet: it refuses,
    saying so."""
    refuse("The describe Report isn't in this version of the Toolbox yet, so a describe run "
           "stops here, before its Report: its steps are named, and find nothing yet. To look "
           "at a Clean dataset now, start an explore run of it.")
