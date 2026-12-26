"""Every final Predictor's Lineage, back to its Raw data columns.

A Lineage is a list of `LineageEntry` records in the order their steps ran. The runner, the
one writer, keeps it so:

- `check_change_records` after each step: a step that adds or changes a column without a
  complete change record is refused, so no column's Lineage is ever short;
- `lineage_entry_of` turns each change record into an entry once its Decision accepts it,
  marked when `accept_all` made that Decision; `left_as_it_was_entries` records each column a
  rejected Proposal would have changed; `add_lineage_entry` adds either to the Lineage;
- `run_lineage_of` is a run's whole Lineage, from its steps' results and its Decisions, as
  the runner writes it and prepare's Report shows it;
- `write_lineage` writes the Lineage, with each Cleaning script's record and hash, as
  `lineage.json` in the Clean dataset's folder (`lineage_json_of` is that file's JSON, which a
  Clean dataset or a Derived set is written with), and `read_lineage` reads it back in a later
  run.

`lineage_of` is one column's entries, from its Raw data columns to itself, and
`raw_columns_of` the Raw data columns it is made from. An entry's `raw_columns` are the
columns its step made it from, so the Lineage runs back through each of them: a column that
no earlier entry made from other columns is a Raw data column. A cast keeps its column's name,
so its entry names its own column.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path

import pandas as pd

from ..paths import LINEAGE_FILE
from ..records import ChangeRecord, CleaningScriptRecord, Decision, LineageEntry, Proposal
from ..records import StepResult
from ..refusals import refuse

# The answers that let a Proposal's change go ahead: accepted as proposed, or changed.
GOING_AHEAD = ("accept", "change")
# What each of a step's change records holds, as its refusals say.
WHAT_A_CHANGE_RECORD_HOLDS = (
    "A step that adds or changes a column returns a change record for it (a "
    "records.ChangeRecord, in its result's change_records) that gives the column; raw_columns, "
    "the columns it is made from; the reason; artifact_id, the id of the Artifact that shows "
    "it; and proposal_id, the id of the step's Proposal for the change, which the Decision "
    "that accepted it answers. Without all of these the column's Lineage would be short.")


def check_change_records(step: str, columns_before: dict[str, pd.Series],
                         columns_after: dict[str, pd.Series],
                         change_records: list[ChangeRecord]) -> None:
    """Refuse a step that added or changed a column without a complete change record for it.

    `columns_before` are the columns, by name, as the step was given them, and
    `columns_after` as they are once its result is taken; `change_records` are the records
    the step returned. A column is changed when its values or its type differ, as a cast's
    do. A complete record names the columns it is made from, the reason, the Artifact and
    the Proposal.
    """
    recorded = {record.column: record for record in change_records}
    unrecorded = []
    for name, column in columns_after.items():
        if name not in columns_before:
            change = "added"
        elif not column.equals(columns_before[name]):
            change = "changed"
        else:
            continue
        if name in recorded:
            _check_change_record_is_complete(step, recorded[name])
        else:
            unrecorded.append(f"{name} ({change})")
    if unrecorded:
        refuse(f"The step {step} added or changed these columns without a change record: "
               f"{', '.join(unrecorded)}. {WHAT_A_CHANGE_RECORD_HOLDS}")


def _check_change_record_is_complete(step: str, record: ChangeRecord) -> None:
    """Refuse `record` if it lacks the columns it is made from, its reason, its Artifact or
    its Proposal."""
    missing = []
    if not record.raw_columns:
        missing.append("no columns it is made from")
    if not record.reason.strip():
        missing.append("no reason")
    if not record.artifact_id:
        missing.append("no Artifact")
    if not record.proposal_id:
        missing.append("no Proposal")
    if missing:
        refuse(f"The step {step} returned a change record for {record.column} with "
               f"{' and '.join(missing)}. {WHAT_A_CHANGE_RECORD_HOLDS}")


def add_lineage_entry(lineage: list[LineageEntry], entry: LineageEntry) -> None:
    """Add `entry` to the end of `lineage`, refusing one without its reason or its Raw data
    columns. The one function that adds to a Lineage."""
    if not entry.reason.strip():
        refuse(f"The Lineage entry for {entry.column} from the step {entry.step} has no "
               "reason, so the Report couldn't say why the column is as it is. Give each "
               "change record a reason.")
    if not entry.raw_columns:
        refuse(f"The Lineage entry for {entry.column} from the step {entry.step} names no "
               "Raw data columns, so its Lineage can't be followed back to the data. Name the "
               "columns it is made from.")
    lineage.append(entry)


def lineage_entry_of(record: ChangeRecord, step: str, decision: Decision) -> LineageEntry:
    """The Lineage entry for the change `record` that `step` made, once `decision`, the
    Decision on the record's Proposal, has accepted it (or changed its value). The entry is
    marked accepted in bulk when `accept_all` wrote the Decision."""
    if decision.proposal_id != record.proposal_id:
        raise ValueError(f"The change to {record.column} comes from the Proposal "
                         f"{record.proposal_id}, not {decision.proposal_id}.")
    if decision.answer == "reject":
        raise ValueError(f"The step {step} changed {record.column}, though the Decision on "
                         f"{record.proposal_id} was to reject it.")
    return LineageEntry(column=record.column, step=step, reason=record.reason,
                        raw_columns=list(record.raw_columns), artifact_id=record.artifact_id,
                        decision_id=record.proposal_id,
                        accepted_in_bulk=decision.made_in_bulk)


def left_as_it_was_entries(proposal: Proposal, decision: Decision) -> list[LineageEntry]:
    """A "left as it was" entry for each column `proposal` offered to change and `decision`
    rejected, with the Decision's reason (or, where it gave none, a sentence saying so) and
    the Proposal's first Artifact as its evidence."""
    if decision.answer != "reject":
        raise ValueError(f"The Decision on {proposal.id} is to {decision.answer}, not to "
                         "reject it, so it leaves nothing as it was.")
    reason = decision.reason.strip()
    if not reason:
        reason = f"The Proposal {proposal.id} was rejected, and no reason was given."
    artifact_id = None
    if proposal.artifact_ids:
        artifact_id = proposal.artifact_ids[0]
    return [LineageEntry(column=column, step=proposal.step, reason=reason,
                         raw_columns=[column], artifact_id=artifact_id,
                         decision_id=proposal.id, left_as_it_was=True,
                         accepted_in_bulk=decision.made_in_bulk)
            for column in proposal.columns]


def lineage_of(lineage: list[LineageEntry], column: str) -> list[LineageEntry]:
    """Every entry of `lineage` that made `column` as it is, from its Raw data columns to
    itself, in the order they were added; none for a column no step touched.

    Read from the last entry back: an entry for a column being followed is kept, and the
    columns it was made from are followed from there back. So where log_price is made from
    price, and a later Proposal to transform price is rejected, price's "left as it was" entry
    isn't in log_price's Lineage: log_price was made before it.
    """
    followed = {column}
    kept = []
    for entry in reversed(lineage):
        if entry.column in followed:
            kept.append(entry)
            followed.update(entry.raw_columns)
    kept.reverse()
    return kept


def raw_columns_of(lineage: list[LineageEntry], column: str) -> list[str]:
    """The Raw data columns `column` is made from, in name order: every column its Lineage
    names but those an entry made from other columns. A column no step touched is its own."""
    named = {column}
    made = set()
    for entry in lineage_of(lineage, column):
        named.update(entry.raw_columns)
        if entry.column not in entry.raw_columns:
            made.add(entry.column)
    return sorted(named - made)


def script_hash_of(script_file: Path) -> str:
    """A Cleaning script's hash, as its Lineage record keeps it: the SHA-256 of its file's
    bytes, so any change to its text changes the hash."""
    return hashlib.sha256(script_file.read_bytes()).hexdigest()


def run_lineage_of(results: dict[str, StepResult], decisions: dict[str, dict[str, object]],
                   *, changing_no_column: tuple[str, ...] = ()
                   ) -> tuple[list[LineageEntry], list[CleaningScriptRecord]]:
    """A run's Lineage, as the runner writes it into `lineage.json` and into the Study items
    it writes, and as prepare's Report shows it, with each Cleaning script's record.

    `results` are the steps' results by step name, in the order the steps ran, and
    `decisions` the Run file's `decisions`, as it holds them. From each step in order: an
    entry for each column it made, with the Decision that accepted it; a "left as it was"
    entry for each column a rejected Proposal (its Decision not stale) would have changed,
    but for a Proposal in `changing_no_column`, such as the Run plan's, which changes no
    column; and the step's own entries.
    """
    lineage: list[LineageEntry] = []
    cleaning_scripts: list[CleaningScriptRecord] = []
    for step, result in results.items():
        for record in result.change_records:
            decision = decision_in(decisions, record.proposal_id)
            add_lineage_entry(lineage, lineage_entry_of(record, step, decision))
        for proposal in result.proposals:
            decision = decision_in(decisions, proposal.id)
            if stands(decision, ("reject",)) and proposal.id not in changing_no_column:
                for entry in left_as_it_was_entries(proposal, decision):
                    add_lineage_entry(lineage, entry)
        for entry in result.lineage_entries:
            add_lineage_entry(lineage, entry)
        cleaning_scripts += result.cleaning_scripts
    return lineage, cleaning_scripts


def decision_in(decisions: dict[str, dict[str, object]], proposal_id: str) -> Decision | None:
    """The Decision the Run file's `decisions` hold for `proposal_id`, or None where they hold
    none. The one reader of a Decision from a Run file's `decisions`."""
    if proposal_id not in decisions:
        return None
    return Decision(proposal_id=proposal_id, **decisions[proposal_id])


def is_open(decision: Decision | None) -> bool:
    """Whether a Proposal with `decision` still waits for one: it has none, or a stale one.
    The one test of an open Proposal."""
    return decision is None or decision.stale


def stands(decision: Decision | None, answers: tuple[str, ...] = GOING_AHEAD) -> bool:
    """Whether `decision` lets its Proposal's change go ahead: there is one, it isn't stale,
    and its answer is one of `answers`, "accept" or "change" unless named. The one test of a
    Decision going ahead."""
    return not is_open(decision) and decision.answer in answers


def standing_ids_under(decisions: dict[str, dict[str, object]], prefix: str,
                       answers: tuple[str, ...] = GOING_AHEAD) -> list[str]:
    """The rest of each Proposal id in the Run file's `decisions` that starts with `prefix`
    and whose Decision `stands`, in the Run file's order: for `leave_out:late:`, the column
    of each `leave_out:late:<column>` Proposal a Decision went ahead on."""
    standing = []
    for proposal_id in decisions:
        if proposal_id.startswith(prefix) and stands(decision_in(decisions, proposal_id),
                                                     answers):
            standing.append(proposal_id.removeprefix(prefix))
    return standing


def lineage_json_of(lineage: list[LineageEntry], cleaning_scripts: list[CleaningScriptRecord]
                    ) -> dict[str, list[dict[str, object]]]:
    """`lineage` and the record of each Cleaning script, as JSON values in the shape
    `lineage.json` holds them: what `write_lineage` writes and `read_lineage` reads."""
    return {"entries": [dataclasses.asdict(entry) for entry in lineage],
            "cleaning_scripts": [dataclasses.asdict(script) for script in cleaning_scripts]}


def write_lineage(clean_folder: Path, lineage: list[LineageEntry],
                  cleaning_scripts: list[CleaningScriptRecord]) -> Path:
    """Write `lineage` and the record of each Cleaning script that ran, with its hash, as
    `lineage.json` in the Clean dataset's folder, `clean_folder`, and return that file."""
    saved = lineage_json_of(lineage, cleaning_scripts)
    lineage_file = clean_folder / LINEAGE_FILE
    lineage_file.write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8",
                            newline="\n")
    return lineage_file


def read_lineage(clean_folder: Path, *, allow_empty: bool = False
                 ) -> tuple[list[LineageEntry], list[CleaningScriptRecord]]:
    """The Lineage, and the record of each Cleaning script, that `write_lineage` wrote in the
    Clean dataset's folder, `clean_folder`, as they were written. Callers reading an older
    Derived set can accept an object with absent record fields as empty for those fields."""
    lineage_file = clean_folder / LINEAGE_FILE
    if not lineage_file.is_file():
        refuse(f"The Clean dataset {clean_folder.name} has no {LINEAGE_FILE}, so the Lineage "
               "of its columns can't be read. Export the Clean dataset again by running the "
               "prepare Workflow.")
    try:
        saved = json.loads(lineage_file.read_text(encoding="utf-8"))
        if allow_empty and isinstance(saved, dict):
            saved = {"entries": [], "cleaning_scripts": []} | saved
        lineage = [LineageEntry(**fields) for fields in saved["entries"]]
        cleaning_scripts = [CleaningScriptRecord(**fields)
                            for fields in saved["cleaning_scripts"]]
    except (ValueError, KeyError, TypeError) as error:
        refuse(f"{LINEAGE_FILE} in the Clean dataset {clean_folder.name} can't be read "
               f"({error}): it may have been damaged or edited. Export the Clean dataset again "
               "by running the prepare Workflow.")
    return lineage, cleaning_scripts
