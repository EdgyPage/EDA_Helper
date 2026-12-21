"""The step results, Lineage and Decisions a Report reads from a run.

Each Target's Split helps check whether an earlier Report showed findings
from rows held out in this run.
"""

from __future__ import annotations

from collections.abc import Iterable
from itertools import chain
from pathlib import Path

from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, open_clean_dataset
from .lineage import decision_in, read_lineage, run_lineage_of
from .records import (
    Claim, Decision, ExposureScope, LedgerEntry, LineageEntry, Proposal, StepInputs, StepResult,
)
from .run_file import one_clean_dataset

# What the runner names, which run.py imports from here: its own record among the results,
# and that record's Artifact of each opening of the Confirmation part; its other Artifact is
# the Run summary (`run_summary.ARTIFACT_ID`). The Data packet's folder beside the Report is
# `paths.PACKET_FOLDER`.
RUN_RECORD = "run_record"
OPENINGS_ID = "table:confirmation-openings"
# What the id of a Proposal of prepare's transform step starts with: a Lineage entry whose
# Decision is on one says its column was transformed (an entry the export step made, of the
# new column), or left as it was (the transform step's own, of the column offered one).
TRANSFORM_PROPOSAL_PREFIX = "transform:"


def exposure_scopes(inputs: StepInputs, datasets: dict[str, list[str | None]]
                    ) -> tuple[ExposureScope, ...]:
    """Share each Split across its Targets. A Unit can span rows, so it cannot
    establish row identity across versions of a Clean dataset."""
    if inputs.study_folder is None:
        return ()
    scopes = []
    for dataset, targets in datasets.items():
        folder = inputs.study_folder / dataset
        split = open_clean_dataset(folder, [PART_COLUMN, LEFT_OUT_COLUMN])
        lineage, _ = read_lineage(folder, allow_empty=True)
        for target in dict.fromkeys(targets):
            scopes.append(ExposureScope(dataset=dataset, target=target, columns=split,
                                        lineage=lineage, row_ids=None))
    return tuple(scopes)


# --- What the results hold, in step order ----------------------------------------------------


def results_of(inputs: StepInputs) -> dict[str, StepResult]:
    """Each step's result, by its step's name, in step order, the runner's record left out."""
    return {name: result for name, result in inputs.earlier.items() if name != RUN_RECORD}


def steps_lineage(inputs: StepInputs) -> list[LineageEntry]:
    """Every Lineage entry the run's steps returned, in step order."""
    return list(chain.from_iterable(
        result.lineage_entries for result in results_of(inputs).values()))


def decided_lineage(inputs: StepInputs, *, changing_no_column: tuple[str, ...] = ()
                    ) -> list[LineageEntry]:
    """The run's Lineage as the runner writes it into the Clean dataset and the run's
    `lineage.json` (`lineage.run_lineage_of`), from the steps' results and the Run file's
    Decisions; a Decision on a Proposal in `changing_no_column` changes no column."""
    lineage, _ = run_lineage_of(results_of(inputs), inputs.run_file.get("decisions", {}),
                                changing_no_column=changing_no_column)
    return lineage


def clean_folder_of(inputs: StepInputs) -> Path:
    """The folder of the one Clean dataset an experiment or forecast run read, as
    `folder_lineage` takes it."""
    return inputs.study_folder / one_clean_dataset(inputs.run_file)


def folder_lineage(folders: Iterable[Path]) -> list[LineageEntry]:
    """The Lineage of each Clean dataset or Derived set in `folders`, as its folder holds it,
    in their order: what a run that changes no column shows, and what the run read before its
    own steps."""
    return list(chain.from_iterable(read_lineage(folder)[0] for folder in folders))


def reasons_of(inputs: StepInputs) -> list[str]:
    """Each Decision's reason, in the person's own words."""
    return [str(decision["reason"]) for decision in inputs.run_file["decisions"].values()]


def claims_of(inputs: StepInputs) -> list[Claim]:
    """Every claim the run's steps made, in step order."""
    claims = []
    for result in results_of(inputs).values():
        claims += result.claims
    return claims


def ledger_entries_of(inputs: StepInputs) -> list[LedgerEntry]:
    """Every Test ledger entry, the steps' in step order, then the runner's (each warning of
    a decided Run plan)."""
    entries = []
    for result in inputs.earlier.values():
        entries += result.ledger_entries
    return entries


def proposals_of(inputs: StepInputs) -> list[Proposal]:
    """Every Proposal the run's steps made, in step order."""
    proposals = []
    for result in results_of(inputs).values():
        proposals += result.proposals
    return proposals


def decision_of(proposal_id: str, inputs: StepInputs) -> Decision | None:
    """The Decision the Run file holds for the Proposal `proposal_id`, or None while it has
    none."""
    return decision_in(inputs.run_file.get("decisions", {}), proposal_id)


def is_open(decision: Decision | None) -> bool:
    """Whether a Proposal with `decision` waits for one: it has none, or a stale one."""
    return decision is None or decision.stale
