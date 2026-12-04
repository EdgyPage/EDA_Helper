"""periods's Report, built in the Report's shell from the results of periods's
steps and their Artifacts.

Written by build ticket 46 (periods's Report); until then a stub.
"""

from __future__ import annotations

from .records import StepInputs


def periods_report(inputs: StepInputs) -> str:
    """periods's Report, as the text of its HTML page, from the earlier steps'
    results in `inputs`; the runner writes it."""
    raise NotImplementedError("build ticket 46 writes periods_report")
