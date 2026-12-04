"""The Workflow notebooks, written from code: `new_run` writes each run's notebook from its
Workflow's own definition, so no notebook file ships in the Toolbox (gap G1). Its code
cells are exactly the public calls.

Written by build ticket 48 (the Workflow notebooks); until then a stub.
"""

from __future__ import annotations


def notebook_text(workflow: str, run_name: str) -> str:
    """The Workflow notebook for one run of `workflow`, named `run_name`, as the text of
    an `.ipynb` file."""
    raise NotImplementedError("build ticket 48 writes notebook_text")
