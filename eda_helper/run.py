"""A run of a Workflow, its public methods, and the one runner that writes everything.

A Run's `apply_edit`, `go`, `decide` and `accept_all` are what a Workflow notebook calls. The
runner calls each step with its `records.StepInputs`, takes its `records.StepResult`, and
writes the Artifacts, the Proposals and stale Decisions into the Run file, the Lineage and the
checkpoints; no step writes anything itself.

Written by build ticket 37 (the runner); until then each method raises NotImplementedError.
"""

from __future__ import annotations

from pathlib import Path


class Run:
    """One run of a Workflow, with its Run file, Report and Data packet. Get one from a
    Study's `new_run` or `open_run`."""

    def apply_edit(self, path: str | Path) -> None:
        """Apply an edit you saved from the Dashboard (the file at `path`, such as
        `run.edit.json`) to this run's Run file.

        It first prints what will change, section by section. If the Run file has changed
        since the Dashboard read it, it refuses, so no change is lost: open the Dashboard
        again and redo the edit. The old Run file is kept in the run's folder, never
        overwritten.
        """
        raise NotImplementedError("build ticket 37 (the runner) writes apply_edit")

    def go(self) -> None:
        """Run the Workflow's steps in order, until a Proposal needs your Decision or the
        run is done and its Report written.

        A step already done with the same inputs is skipped, so a run that stopped, or that
        you come back to later, carries on where it left off. It prints each step, and each
        Target, as it goes. When it stops at a Proposal, answer it with `decide` or
        `accept_all`, then call `go` again.
        """
        raise NotImplementedError("build ticket 37 (the runner) writes go")

    def decide(self, proposal_id: str, answer: object, *, reason: str = "") -> None:
        """Give your Decision on one Proposal, by its id, such as "type:order_date".

        `answer` is "accept" or "reject", or, to change the Proposal, the value to use
        instead, such as "date" for a column's type or ["Low", "Medium", "High"] for an
        ordinal's order. `reason` says why, in your own words; it is kept in the Run file
        and shown in the Report. A Proposal that carries a warning needs a reason.
        """
        raise NotImplementedError("build ticket 37 (the runner) writes decide")

    def accept_all(self) -> None:
        """Accept, at once, every open Proposal that needs no reason, for a first pass.

        Each Decision is marked "accepted in bulk", and the Report says how many there were.
        A Proposal that carries a warning still needs `decide` with your reason. One that
        carries a refusal can't be accepted at all: explore, effects and periods first
        propose a Run plan, the list of what the run will make by Target and Grouping
        column, and the Toolbox refuses one that gives a column a role it can't take (an
        identifier as a Grouping column, say) until you change it in the Run file.
        """
        raise NotImplementedError("build ticket 37 (the runner) writes accept_all")
