"""prepare's Report, built in the Report's shell from the results of prepare's
steps and their Artifacts.

Written by build ticket 44 (prepare's Report); until then a stub.
"""

from __future__ import annotations

from .records import StepInputs


def prepare_report(inputs: StepInputs) -> str:
    """prepare's Report, as the text of its HTML page, from the earlier steps'
    results in `inputs`; the runner writes it."""
    raise NotImplementedError("build ticket 44 writes prepare_report")
