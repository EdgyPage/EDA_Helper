"""effects's Report, built in the Report's shell from the results of effects's
steps and their Artifacts.

Written by build ticket 47 (effects's Report); until then a stub.
"""

from __future__ import annotations

from .records import StepInputs


def effects_report(inputs: StepInputs) -> str:
    """effects's Report, as the text of its HTML page, from the earlier steps'
    results in `inputs`; the runner writes it."""
    raise NotImplementedError("build ticket 47 writes effects_report")
