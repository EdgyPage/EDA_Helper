"""explore's Report, built in the Report's shell from the results of explore's
steps and their Artifacts.

Written by build ticket 45 (explore's Report); until then a stub.
"""

from __future__ import annotations

from .records import StepInputs


def explore_report(inputs: StepInputs) -> str:
    """explore's Report, as the text of its HTML page, from the earlier steps'
    results in `inputs`; the runner writes it."""
    raise NotImplementedError("build ticket 45 writes explore_report")
