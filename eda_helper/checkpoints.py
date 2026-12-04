"""Checkpoints: what each step of a run saves, with a fingerprint of its inputs, so a run
that stops resumes at the first step whose fingerprint doesn't match; and how far a run
got, for `open_run` and a Workflow notebook's first cell to print.

Written by build ticket 07 (checkpoints); until then a stub.
"""

from __future__ import annotations


def fingerprint_of(step: str, data_versions: list[str], sections: dict[str, object],
                   toolbox_version: str) -> str:
    """The fingerprint of a step's inputs: the data versions it reads, the Run file
    sections it reads, and the Toolbox's version. The one function for a step's
    fingerprint."""
    raise NotImplementedError("build ticket 07 writes fingerprint_of")
