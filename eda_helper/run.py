"""A run of a Workflow, its public methods, and the one runner that writes everything.

A Run's `apply_edit`, `go`, `decide` and `accept_all` are what a Workflow notebook calls. The
runner calls each step with its `records.StepInputs`, takes its `records.StepResult`, and
writes what it returns; no step writes anything itself (v1-16 Q102).

**What `go` does**, step by step in the Workflow's order (`workflows.py`):

- **Skips a step done before**: one whose Checkpoint was saved under its fingerprint now
  (`study.step_fingerprints_of`, each fingerprint made from the one before), its result read
  back from the Checkpoint.
- **Runs a step in pieces** (v1-16 Q106): a step that reads the Objective is called once for
  each Target, with the Objective narrowed to that Target and its declared hypotheses; a step
  that reads the inputs is called once for each Batch folder, as a batch. Each piece is
  checkpointed as it finishes, so a run that stops inside a step carries on at the piece it
  stopped on. A Decision step (◆) is called once, on every Target, as the Run plan must be.
  Clean datasets, Raw data sources and Causal graphs reach a step as whole lists.
- **Takes each piece's result**: it refuses a column added or changed without a complete
  change record (`lineage.check_change_records`), or made from a Proposal no Decision accepts
  yet; writes each Artifact into the Data packet, `packet/` (`artifacts.write_artifact`);
  records the piece's run time and the memory Python allocated at its peak, and each opening
  of the Confirmation part, warning past one (v1-13 Q48, v1-30 Q123); and prints its progress.
- **Writes the Study items the step made** once every piece is done (v1-16 Q102: a step
  writes nothing): a column cache (`cache.write_column_cache`), kept when one is already
  written under its name, which says what it is made from; a Clean dataset
  (`clean_dataset.write_clean_dataset`) or a Derived set (`write_derived_set`), each with the
  run's Lineage so far and a copy of its Run file, so the Study's overview traces it to its
  run. Once a Clean dataset is written, the column caches it supersedes (those of the same
  data read under other Decisions) are deleted. Then it **writes the step's Proposals** into
  the Run file, first marking stale each Decision whose Proposal now proposes something
  else, and saves the step's Checkpoint.
- **Stops at a Decision step** until each of its Proposals has a Decision that isn't stale, and
  at a rejected Run plan (v1-31 Q131): no later step runs before. A Decision is held to its
  Proposal's checks (a Refuse is never accepted, a Warn needs a reason), and the Run plan's
  to `run_plan.check_run_plan_decision`, whether `decide`, `accept_all`, an edit or a hand
  wrote it.
- **At the end**, writes one Report, `report.html`, from the Workflow's Report function, and
  the Artifacts of each step's run time and of each opening of the Confirmation part, which
  the Report is given under `RUN_RECORD`, with the Run plan's warnings for the Test ledger.
  Every time, it writes the run's Lineage, `lineage.json` in the run's folder, and the
  Study's overview, which lists what each run wrote and read.

**Columns.** `StepInputs.columns` holds the columns earlier steps of this `go` made; a step
opens a Clean dataset or Derived set it reads from the Study's folder itself. A step adds or
changes a column by putting it in the `columns` it was given, with its change record. Those
columns live in memory only, so a step done before that made some runs again when a later
step runs.

Decided in v1 tickets 13, 14, 16, 19, 23, 30 and 31; written by build ticket 37, and its
Study items by build ticket 40.
"""

from __future__ import annotations

import copy
import dataclasses
import datetime
import json
import re
import shutil
import time
import tracemalloc
import warnings
from pathlib import Path

import pandas as pd

# study.py imports Run from this file, so this file reads study's functions at call time.
from . import run_plan, study
from .artifacts import write_artifact
from .cache import is_column_folder, write_column_cache
from .checkpoints import (
    piece_results,
    saved_result,
    steps_to_run,
    write_checkpoint,
    write_piece_checkpoint,
)
from .clean_dataset import write_clean_dataset, write_derived_set
from .lineage import (
    check_change_records,
    decision_in,
    lineage_json_of,
    run_lineage_of,
    write_lineage,
)
from .records import ArtifactData, ChangeRecord, Decision, LineageEntry, Proposal, StepInputs
from .records import CleaningScriptRecord, CleanDatasetToWrite, ColumnCacheToWrite
from .records import DerivedSetToWrite, StepResult
from .refusals import Refused, refuse
from .run_file import (
    DECISION_KEYS,
    HISTORY_FOLDER,
    changes_between,
    mark_stale_decisions,
    read_edit,
    read_run_file,
    write_run_file,
)
from .wording import count_of
from .workflows import WORKFLOWS, Step, Workflow

REPORT_FILE = "report.html"
PACKET_FOLDER = "packet"
# The runner's own record of the run, in its folder: each piece's run time and memory peak,
# and each opening of the Confirmation part.
RECORD_FILE = "run-record.json"
# The key, in the Report's earlier results, of the runner's own Artifacts.
RUN_RECORD = "run_record"
STEP_TIMES_ID = "table:step-run-times"
OPENINGS_ID = "table:confirmation-openings"
# The step that opens the Confirmation part, in explore and effects.
CONFIRMATION_STEP = "confirmation"
# The answers that let a Proposal's change go ahead.
GOING_AHEAD = ("accept", "change")
MEBIBYTE = 2**20


class Run:
    """One run of a Workflow, with its Run file, Report and Data packet. Get one from a
    Study's `new_run` or `open_run`."""

    # The run's folder in its Study, which the Study sets.
    _folder: Path

    def apply_edit(self, path: str | Path) -> None:
        """Apply an edit you saved from the Dashboard (the file at `path`, such as
        `run.edit.json`) to this run's Run file.

        It first prints what will change, section by section. If the Run file has changed
        since the Dashboard read it, it refuses, so no change is lost: open the Dashboard
        again and redo the edit. The Run file as it was before the edit is kept in the run's
        `history/` folder, so no earlier version is lost.
        """
        edit_path = Path(path)
        run_path = self._folder / study.RUN_FILE
        current = read_run_file(run_path)
        proposed = read_edit(edit_path, run_path)
        _check_new_decisions(current, proposed)
        changes = changes_between(current, proposed)
        if not changes:
            print(f"{edit_path.name} changes nothing in the Run file.")
            return
        print(f"{edit_path.name} changes the Run file so:")
        for section, lines in changes.items():
            print(f"  {section}:")
            for line in lines:
                print(f"    {line}")
        write_run_file(proposed, run_path)
        print(f"Applied. The Run file as it was is kept in {self._folder / HISTORY_FOLDER}. "
              "Call run.go() to run with it.")

    def go(self) -> None:
        """Run the Workflow's steps in order, until a Proposal needs your Decision or the
        run is done and its Report written.

        A step already done with the same inputs is skipped, so a run that stopped, or that
        you come back to later, carries on where it left off. It prints each step, and each
        Target (and each Batch folder, where the Run file names some), as it goes. When it
        stops at a Proposal, answer it with `decide` or `accept_all`, then call `go` again.
        """
        _go(self._folder)

    def decide(self, proposal_id: str, answer: object, *, reason: str = "") -> None:
        """Give your Decision on one Proposal, by its id, such as "type:order_date".

        `answer` is "accept" or "reject", or, to change the Proposal, the value to use
        instead, such as "date" for a column's type or ["Low", "Medium", "High"] for an
        ordinal's order. `reason` says why, in your own words; it is kept in the Run file
        and shown in the Report. A Proposal that carries a warning needs a reason.
        """
        run_path = self._folder / study.RUN_FILE
        content = read_run_file(run_path)
        proposals = {entry["id"]: Proposal(**entry) for entry in content["proposals"]}
        if proposal_id not in proposals:
            refuse(f'No Proposal of this run has the id "{proposal_id}". '
                   f"{_open_ids_text(content)}")
        if answer is None or answer == "change":
            refuse(f'To change {proposal_id}, give the value to use instead as the answer, '
                   f'such as run.decide("{proposal_id}", "date") for a column\'s type.')
        word = "change"
        new_value = answer
        if answer in ("accept", "reject"):
            word = answer
            new_value = None
        decision = Decision(proposal_id=proposal_id, answer=word, reason=reason,
                            date=datetime.date.today().isoformat(), new_value=new_value)
        _check_decision(proposals[proposal_id], decision)
        content["decisions"][proposal_id] = _decision_json(decision)
        write_run_file(content, run_path)
        print(f"Decided {proposal_id}: {word}. {_open_ids_text(content)}")

    def accept_all(self) -> None:
        """Accept, at once, every open Proposal that needs no reason, for a first pass.

        Each Decision is marked "accepted in bulk", and the Report says how many there were.
        A Proposal that fails its own check is skipped and stays open for your Decision: one
        that carries a warning, such as a Split that misses its balance rule, needs `decide`
        with your reason. One that carries a refusal can't be accepted while it does: change
        what it names in the Run file, and the next `go` proposes it again; or reject it with
        `decide`. The Run plan,
        the list of what an explore, effects or periods run will make by Target and Grouping
        column, is refused this way when it gives a column a role it can't take, such as an
        identifier as a Grouping column.
        """
        run_path = self._folder / study.RUN_FILE
        content = read_run_file(run_path)
        today = datetime.date.today().isoformat()
        accepted = []
        left = []
        for entry in content["proposals"]:
            proposal = Proposal(**entry)
            if not _is_open(proposal.id, content):
                continue
            decision = Decision(proposal_id=proposal.id, answer="accept", reason="",
                                date=today, made_in_bulk=True)
            # The Proposal's own checks decide what is left: a Refuse, or a Warn, which
            # needs a reason.
            try:
                _check_decision(proposal, decision)
            except Refused:
                left.append(proposal)
                continue
            content["decisions"][proposal.id] = _decision_json(decision)
            accepted.append(proposal)
        write_run_file(content, run_path)
        print(_accepted_in_bulk_text(accepted, left))


# --- go ---------------------------------------------------------------------------------------


def _go(run_folder: Path) -> None:
    """Run the Workflow of the run in `run_folder`, as `Run.go` says."""
    run_path = run_folder / study.RUN_FILE
    content = read_run_file(run_path)
    workflow = WORKFLOWS[content["workflow"]]
    fingerprints = study.step_fingerprints_of(run_folder.parent, content)
    anything_to_run = len(steps_to_run(run_folder, list(fingerprints), fingerprints)) > 0
    columns: dict[str, pd.Series] = {}
    results: dict[str, StepResult] = {}
    stopped = False
    for number, step in enumerate(workflow.steps, start=1):
        name = step.function.__name__
        label = f"Step {number} of {len(workflow.steps)}: {step.title}"
        saved = saved_result(run_folder, name, fingerprints[name])
        if saved is not None and not (anything_to_run and len(saved.change_records) > 0):
            print(f"{label}: done before, kept from its Checkpoint.")
            results[name] = saved
        else:
            print(label)
            if saved is not None:
                print("  It runs again, to make the columns it made before: a run keeps "
                      "those in memory only.")
            results[name] = _run_step(run_folder, workflow, step, fingerprints[name],
                                      content, columns, results)
            content = read_run_file(run_path)
            fingerprints = study.step_fingerprints_of(run_folder.parent, content)
        if step.decision and _is_waiting_at(label, results[name], content):
            stopped = True
            break
    _write_run_lineage(run_folder, workflow, results, content)
    report_path = run_folder / REPORT_FILE
    if not stopped:
        _write_report(run_folder, workflow, content, results, columns)
    elif report_path.is_file():
        print(f"The Report at {report_path} is from an earlier run.go() that ran to the end; "
              "it is written again when this run does.")
    study.write_overview(run_folder.parent)


def _run_step(run_folder: Path, workflow: Workflow, step: Step, fingerprint: str,
              content: dict[str, object], columns: dict[str, pd.Series],
              earlier: dict[str, StepResult]) -> StepResult:
    """Run `step` of `workflow` piece by piece, each piece it saved before under its
    `fingerprint` now kept, then write the Study items it made, write its Proposals into the
    Run file and save its Checkpoint; return its whole result. `columns` gains the columns it
    makes."""
    name = step.function.__name__
    saved_pieces = piece_results(run_folder, name, fingerprint)
    results = []
    for piece, piece_content in _pieces_of(step, content):
        saved = saved_pieces.get(piece)
        if saved is not None and len(saved.change_records) == 0:
            print(f"  {_piece_text(piece)}: done before, kept from its Checkpoint.")
            results.append(saved)
            continue
        sections = {section: piece_content[section] for section in step.reads}
        inputs = StepInputs(columns=dict(columns), run_file=sections, earlier=dict(earlier),
                            study_folder=run_folder.parent)
        result = _take_piece_result(run_folder, step, piece, inputs, content)
        columns.update(inputs.columns)
        write_piece_checkpoint(run_folder, name, fingerprint, piece, result)
        results.append(result)
    merged = StepResult()
    for result in results:
        run_plan.add_result(merged, result)
    _write_study_items(run_folder, workflow, {**earlier, name: merged}, content, columns)
    _write_proposals(run_folder / study.RUN_FILE, name, merged.proposals)
    write_checkpoint(run_folder, name, fingerprint, merged)
    return merged


def _take_piece_result(run_folder: Path, step: Step, piece: tuple[str, ...],
                       inputs: StepInputs, content: dict[str, object]) -> StepResult:
    """Call `step` on one piece's `inputs` and take its result: refuse a column it made
    without a change record or an accepting Decision, before anything is written; write its
    Artifacts; record its run time and memory peak, and an opening of the Confirmation part;
    and print that it is done."""
    name = step.function.__name__
    columns_before = dict(inputs.columns)
    result, seconds, peak = _measured_call(step, inputs)
    check_change_records(name, columns_before, inputs.columns, result.change_records)
    for record in result.change_records:
        _check_accepted(step, record, content)
    for artifact in result.artifacts:
        write_artifact(artifact, run_folder / PACKET_FOLDER)
    record_file = run_folder / RECORD_FILE
    record = _read_record(record_file)
    piece_text = _piece_text(piece)
    record["step_times"] = [
        entry for entry in record["step_times"]
        if (entry["step"], entry["piece"]) != (name, piece_text)]
    record["step_times"].append({"step": name, "title": step.title, "piece": piece_text,
                                 "seconds": round(seconds, 3),
                                 "memory_peak_mib": round(peak, 1)})
    if name == CONFIRMATION_STEP:
        record["confirmation_openings"].append(
            {"step": name, "piece": piece_text, "date": datetime.date.today().isoformat()})
    _write_json(record_file, record)
    print(f"  {piece_text}: done in {seconds:.1f} s, Python's memory peak {peak:.0f} MiB "
          "(columns read from their files not counted).")
    if name == CONFIRMATION_STEP:
        _warn_past_one_opening(record, piece_text)
    return result


def _measured_call(step: Step, inputs: StepInputs) -> tuple[StepResult, float, float]:
    """`step`'s result on `inputs`, the seconds it took, and the most memory, in MiB, that
    Python had allocated while it ran (a column mapped from its file isn't counted)."""
    was_tracing = tracemalloc.is_tracing()
    if was_tracing:
        tracemalloc.reset_peak()
    else:
        tracemalloc.start()
    started = time.perf_counter()
    try:
        result = step.function(inputs)
        seconds = time.perf_counter() - started
        peak = tracemalloc.get_traced_memory()[1] / MEBIBYTE
    finally:
        if not was_tracing:
            tracemalloc.stop()
    return result, seconds, peak


def _pieces_of(step: Step, content: dict[str, object]
               ) -> list[tuple[tuple[str, ...], dict[str, object]]]:
    """Each piece `step` is called on, by its name, with the Run file narrowed to it: one per
    Target when it reads the Objective, times one per Batch folder when it reads the inputs.
    A Decision step, or a list that is empty, makes one piece of everything."""
    pieces = [((), content)]
    if step.decision:
        return pieces
    if "objective" in step.reads:
        by_target = []
        for piece, piece_content in pieces:
            for target in piece_content["objective"]["targets"]:
                by_target.append(((*piece, target["target"]),
                                  _with_target(piece_content, target)))
        if by_target:
            pieces = by_target
    if "inputs" in step.reads:
        by_folder = []
        for piece, piece_content in pieces:
            for folder in piece_content["inputs"]["batch_folders"]:
                narrowed = copy.deepcopy(piece_content)
                narrowed["inputs"]["batch_folders"] = [folder]
                by_folder.append(((*piece, folder), narrowed))
        if by_folder:
            pieces = by_folder
    return pieces


def _with_target(content: dict[str, object], target: dict[str, object]) -> dict[str, object]:
    """A copy of the Run file `content` whose Objective names `target` alone, with its own
    declared hypotheses."""
    narrowed = copy.deepcopy(content)
    objective = narrowed["objective"]
    objective["targets"] = [copy.deepcopy(target)]
    objective["hypotheses"] = [hypothesis for hypothesis in objective["hypotheses"]
                               if hypothesis["target"] == target["target"]]
    return narrowed


def _piece_text(piece: tuple[str, ...]) -> str:
    """A piece's name as the progress and the run times say it: its Targets and Split
    folders, or "all" for a piece of everything."""
    if not piece:
        return "all"
    return ", ".join(piece)


def _write_proposals(run_path: Path, step_name: str, proposals: list[Proposal]) -> None:
    """Put `proposals`, the Proposals the step `step_name` made, in the Run file in place of
    the ones it made before, marking stale each Decision whose Proposal now proposes another
    change."""
    for proposal in proposals:
        if proposal.step != step_name:
            raise ValueError(f"The step {step_name} made the Proposal {proposal.id} with "
                             f"step {proposal.step!r}; a Proposal names the step that made it.")
    content = read_run_file(run_path)
    mark_stale_decisions(content, proposals)
    new_ids = {proposal.id for proposal in proposals}
    kept = [entry for entry in content["proposals"]
            if entry["step"] != step_name and entry["id"] not in new_ids]
    content["proposals"] = kept + [dataclasses.asdict(proposal) for proposal in proposals]
    write_run_file(content, run_path)


def _check_accepted(step: Step, record: ChangeRecord, content: dict[str, object]) -> None:
    """Refuse the column of `record` unless a Decision that isn't stale accepted (or
    changed) the Proposal it was made from."""
    decision = decision_in(content["decisions"], record.proposal_id)
    if decision is None:
        state = "has no Decision yet"
    elif decision.stale:
        state = "has a stale Decision, asked again since the Proposal changed"
    elif decision.answer not in GOING_AHEAD:
        state = "was rejected"
    else:
        return
    refuse(f'The step "{step.title}" made the column {record.column} from the Proposal '
           f"{record.proposal_id}, which {state}, so the data would change before you "
           "decided. If you mean to accept it, decide it with "
           f'run.decide("{record.proposal_id}", "accept") and call run.go() again. If you '
           "rejected it, the step should not have made the column: that is a fault in the "
           "step, not in what you did.")


# --- Stopping at a Decision -------------------------------------------------------------------


def _is_waiting_at(label: str, result: StepResult, content: dict[str, object]) -> bool:
    """Whether the run waits at the Decision step `label` names, whose result is `result`:
    while one of its Proposals has no Decision, or a stale one, and at a rejected Run plan.
    It prints why. A Decision on one of them that its Proposal's checks don't allow (written
    by hand, say) is refused."""
    open_proposals = []
    for proposal in result.proposals:
        decision = decision_in(content["decisions"], proposal.id)
        if decision is None or decision.stale:
            open_proposals.append(proposal)
        else:
            _check_decision(proposal, decision)
    if open_proposals:
        print(_open_proposals_text(label, open_proposals))
        return True
    for proposal in result.proposals:
        decision = decision_in(content["decisions"], proposal.id)
        if proposal.id == run_plan.PROPOSAL_ID and decision.answer == "reject":
            because = ""
            if decision.reason.strip():
                because = f' ("{decision.reason}")'
            print(f"The Run plan was rejected{because}, so the run stops before "
                  "anything it plans. Change the Run file's Objective or columns, in the "
                  "Dashboard or the Workflow notebook, then call run.go() for a new Run "
                  f'plan; or decide it again with run.decide("{proposal.id}", "accept").')
            return True
    return False


def _open_proposals_text(label: str, open_proposals: list[Proposal]) -> str:
    """What the run prints when it stops at a Decision step: each open Proposal with its
    evidence and checks, and how to answer."""
    lines = [f"{label}: the run waits here for your Decision on these Proposals "
             f"({len(open_proposals)}):"]
    for proposal in open_proposals:
        lines.append(f"- {proposal.id}, on {', '.join(proposal.columns)}: proposes "
                     f"{json.dumps(proposal.change, ensure_ascii=False)}. "
                     f"{proposal.evidence}")
        lines += [f"  A warning, so its Decision needs your reason: {sentence}"
                  for sentence in proposal.warn]
        lines += [f"  Refused by the Toolbox, so it can't be accepted until you change what "
                  f"this names in the Run file: {sentence}" for sentence in proposal.refuse]
    first = open_proposals[0]
    example = f'run.decide("{first.id}", "accept")'
    if first.warn or first.refuse:
        example = f'run.decide("{first.id}", <answer>, reason="...")'
    lines.append(f"Answer each with run.decide, such as {example}: the answer is "
                 '"accept", "reject", or the value to use instead, and reason="..." says '
                 "why. Or accept every one that needs no reason with run.accept_all(). "
                 "You can answer them in the Dashboard too. Then call run.go() again.")
    return "\n".join(lines)


# --- Decisions --------------------------------------------------------------------------------


def _check_decision(proposal: Proposal, decision: Decision) -> None:
    """Refuse a Decision its Proposal's checks don't allow (v1-31 Q131): accepting or
    changing a Proposal that refuses; and, on one that warns, a Decision made in bulk or one
    without a reason. Rejecting a Proposal that refuses is allowed. The Run plan's Decision
    is checked by its own rule, `run_plan.check_run_plan_decision`, which says so in the
    Run plan's words."""
    if proposal.id == run_plan.PROPOSAL_ID:
        run_plan.check_run_plan_decision(proposal, decision)
        return
    if decision.answer in GOING_AHEAD and proposal.refuse:
        refusals = "\n".join(f"- {sentence}" for sentence in proposal.refuse)
        refuse(f"The Toolbox can't accept or change {proposal.id} while its check refuses "
               f"it:\n{refusals}\nChange what this names in the Run file, in the Dashboard "
               "or the Workflow notebook, and run.go() proposes it again; or reject it.")
    if proposal.warn and decision.made_in_bulk:
        refuse(f"accept_all doesn't decide {proposal.id}, which warns: it needs your reason. "
               f'Decide it with run.decide("{proposal.id}", <answer>, reason="..."): the '
               'answer is "accept", "reject", or the value to use instead, such as a change '
               "its warning gives.")
    if proposal.warn and not decision.reason.strip():
        warnings_text = "\n".join(f"- {sentence}" for sentence in proposal.warn)
        refuse(f"{proposal.id} carries a warning:\n{warnings_text}\nSo its Decision needs a "
               f'reason, in your own words: run.decide("{proposal.id}", <answer>, '
               'reason="..."): the answer is "accept", "reject", or the value to use '
               "instead, such as a change the warning gives.")


def _check_new_decisions(current: dict[str, object], proposed: dict[str, object]) -> None:
    """Refuse an edit with a new or changed Decision its Proposal's checks don't allow."""
    proposals = {entry["id"]: Proposal(**entry) for entry in proposed["proposals"]}
    for proposal_id, entry in proposed["decisions"].items():
        if proposal_id in proposals and current["decisions"].get(proposal_id) != entry:
            _check_decision(proposals[proposal_id],
                            Decision(proposal_id=proposal_id, **entry))


def _decision_json(decision: Decision) -> dict[str, object]:
    """A Decision as the Run file's `decisions` holds it, under its Proposal's id."""
    return {key: getattr(decision, key) for key in DECISION_KEYS}


def _is_open(proposal_id: str, content: dict[str, object]) -> bool:
    """Whether the Proposal `proposal_id` waits for a Decision: it has none, or a stale one."""
    decision = decision_in(content["decisions"], proposal_id)
    return decision is None or decision.stale


def _open_ids_text(content: dict[str, object]) -> str:
    """A sentence naming every Proposal that waits for a Decision, and what to call next."""
    open_ids = [entry["id"] for entry in content["proposals"] if _is_open(entry["id"], content)]
    if not open_ids:
        return "No Proposal waits for a Decision now: call run.go() to carry on."
    return (f"These wait for a Decision: {', '.join(open_ids)}. Answer them, then call "
            "run.go() to carry on.")


def _accepted_in_bulk_text(accepted: list[Proposal], left: list[Proposal]) -> str:
    """What `accept_all` prints: how many it accepted, and each Proposal it `left` open
    because it fails its own check, and why: each that carries a warning, then each the
    Toolbox refuses."""
    warned = [proposal for proposal in left if not proposal.refuse]
    refused = [proposal for proposal in left if proposal.refuse]
    lines = [f"Proposals accepted in bulk: {len(accepted)}, each marked so in the Run file; "
             "the Report says how many."]
    if left:
        lines.append("Skipped, since each carries a warning or a refusal, and left open for "
                     f"your Decision: {count_of(len(left), 'Proposal')}.")
    if warned:
        lines.append("Left for you, since each carries a warning and needs your reason:")
        for proposal in warned:
            lines += [f"- {proposal.id}: {sentence}" for sentence in proposal.warn]
        lines.append(f'Decide each with run.decide, such as run.decide("{warned[0].id}", '
                     '<answer>, reason="..."): the answer is "accept", "reject", or the value '
                     "to use instead, such as a change its warning gives.")
    if refused:
        lines.append("Not accepted, since the Toolbox refuses each: change what it names in "
                     "the Run file, and run.go() proposes it again; or reject it with "
                     "run.decide.")
        for proposal in refused:
            lines += [f"- {proposal.id}: {sentence}" for sentence in proposal.refuse]
    lines.append("Then call run.go() to carry on.")
    return "\n".join(lines)


# --- The Lineage, the run's record and the Report ---------------------------------------------


def _write_run_lineage(run_folder: Path, workflow: Workflow, results: dict[str, StepResult],
                       content: dict[str, object]) -> None:
    """Write the run's Lineage so far, `lineage.json` in the run's folder, as
    `_run_lineage_of` gives it."""
    lineage, cleaning_scripts = _run_lineage_of(workflow, results, content)
    write_lineage(run_folder, lineage, cleaning_scripts)


def _run_lineage_of(workflow: Workflow, results: dict[str, StepResult],
                    content: dict[str, object]
                    ) -> tuple[list[LineageEntry], list[CleaningScriptRecord]]:
    """The run's Lineage so far, and each Cleaning script's record, as
    `lineage.run_lineage_of` gives them from each step's result in the Workflow's order,
    once each column a step made is held to a Decision that accepted it; the Run plan's
    Proposal changes no column."""
    in_order = {}
    for step in workflow.steps:
        name = step.function.__name__
        if name in results:
            for record in results[name].change_records:
                _check_accepted(step, record, content)
            in_order[name] = results[name]
    return run_lineage_of(in_order, content["decisions"],
                          changing_no_column=(run_plan.PROPOSAL_ID,))


# --- The Study items a step made --------------------------------------------------------------


def _write_study_items(run_folder: Path, workflow: Workflow, results: dict[str, StepResult],
                       content: dict[str, object], columns: dict[str, pd.Series]) -> None:
    """Write each Study item the last step in `results` made, in order, into the Study: a
    column cache, a Clean dataset or a Derived set, each of the last two with the run's
    Lineage so far and a copy of its Run file. A Clean dataset's superseded column caches
    are then deleted. The columns a Clean dataset or Derived set names as made by the step
    are taken from `columns`. Each is printed."""
    study_folder = run_folder.parent
    items = list(results.values())[-1].study_items
    for item in items:
        folder = study_folder / item.name
        if isinstance(item, ColumnCacheToWrite):
            _write_column_cache_item(folder, item)
            continue
        lineage_json = lineage_json_of(*_run_lineage_of(workflow, results, content))
        if isinstance(item, CleanDatasetToWrite):
            write_clean_dataset(
                folder, cache_folder=study_folder / item.cache_name,
                cached_columns=item.cached_columns,
                new_columns=_columns_named(item.new_columns, columns, item.name),
                part=item.part, lineage=lineage_json, profile=item.profile,
                run_file=run_folder / study.RUN_FILE)
            print(f"  Wrote the Clean dataset {item.name}: {folder}")
            _delete_superseded_caches(study_folder, item.cache_name)
        elif isinstance(item, DerivedSetToWrite):
            write_derived_set(folder, study_folder / item.clean_dataset,
                              _columns_named(item.columns, columns, item.name), lineage_json)
            shutil.copyfile(run_folder / study.RUN_FILE, folder / study.RUN_FILE)
            print(f"  Wrote the Derived set {item.name}: {folder}")


def _delete_superseded_caches(study_folder: Path, cache_name: str) -> None:
    """Delete each column cache in the Study that `cache_name`, the one a Clean dataset was
    just exported from, supersedes: one of the same data, its name the same but for the
    hex digits at its end, which come from other Decisions (`typed-columns-orders-<hex>`).
    Another dataset's caches are kept. Print each deleted."""
    stem, suffix = cache_name.rsplit("-", 1)
    superseded = re.compile(re.escape(stem) + f"-[0-9a-f]{{{len(suffix)}}}")
    for path in sorted(study_folder.iterdir()):
        if path.name != cache_name and path.is_dir() and superseded.fullmatch(path.name):
            shutil.rmtree(path)
            print(f"  Deleted {path.name}: the columns read before under other Decisions. "
                  "A Clean dataset keeps its own copy of its columns, and a run that needs "
                  "these reads them again.")


def _write_column_cache_item(folder: Path, item: ColumnCacheToWrite) -> None:
    """Write the column cache `item` into `folder`, unless one is written there already: its
    name says what it is made from, so it is the same. Print which."""
    if is_column_folder(folder):
        print(f"  Every column was read as its decided type before, into {folder.name}; "
              "reused it.")
        return
    write_column_cache(item.chunks, item.column_types, folder)
    print(f"  Read every column as its decided type, into {folder.name} in the Study.")


def _columns_named(names: list[str], columns: dict[str, pd.Series],
                   item_name: str) -> dict[str, pd.Series]:
    """The columns `names` lists, from the columns this run's steps made; a step that names
    one it didn't make is a fault in the step."""
    absent = [name for name in names if name not in columns]
    if absent:
        raise ValueError(f"{item_name} names columns no step of this run made: "
                         f"{', '.join(absent)}. A step puts each column it makes in its "
                         "StepInputs.columns.")
    return {name: columns[name] for name in names}


def _write_report(run_folder: Path, workflow: Workflow, content: dict[str, object],
                  results: dict[str, StepResult], columns: dict[str, pd.Series]) -> None:
    """Write the run's one Report, `report.html`, from the Workflow's Report function, given
    the sections it reads, every step's result, and the runner's own record under RUN_RECORD:
    its Artifacts (each piece's run time and memory peak, each opening of the Confirmation
    part) and a Test ledger entry for each warning of a decided Run plan, with its reason.
    Each graph the Report function drew is written into the Data packet beside it."""
    record = _read_record(run_folder / RECORD_FILE)
    step_times = pd.DataFrame(record["step_times"],
                              columns=["step", "title", "piece", "seconds", "memory_peak_mib"])
    openings = pd.DataFrame(record["confirmation_openings"], columns=["step", "piece", "date"])
    run_record = StepResult(artifacts=[
        ArtifactData(id=STEP_TIMES_ID, kind="table",
                     title="Each step's run time and memory peak",
                     caption="The seconds each step took in each piece it ran in, and the "
                             "most memory Python had allocated while it ran, in MiB, from its "
                             "last run. A piece is named by its Target or Batch folder, or is "
                             "\"all\" where the step ran once on everything. Columns a step "
                             "read from their files aren't counted in the memory.",
                     n=len(step_times), data=step_times),
        ArtifactData(id=OPENINGS_ID, kind="table",
                     title="Each opening of the Confirmation part",
                     caption="Each time a step opened the Confirmation part, by Target. It is "
                             "meant to be opened once.",
                     n=len(openings), data=openings),
    ])
    for artifact in run_record.artifacts:
        write_artifact(artifact, run_folder / PACKET_FOLDER)
    for entry in content["proposals"]:
        decision = decision_in(content["decisions"], entry["id"])
        if entry["id"] == run_plan.PROPOSAL_ID and decision is not None:
            run_record.ledger_entries += run_plan.warning_ledger_entries(Proposal(**entry),
                                                                         decision)
    sections = {section: content[section] for section in workflow.report_reads}
    inputs = StepInputs(columns=dict(columns), run_file=sections,
                        earlier={**results, RUN_RECORD: run_record},
                        study_folder=run_folder.parent)
    written = workflow.report(inputs)
    for chart in written.charts:
        write_artifact(chart.artifact, run_folder / PACKET_FOLDER, graph_css=chart.css)
    report_path = run_folder / REPORT_FILE
    report_path.write_text(written.text, encoding="utf-8", newline="\n")
    print(f"The run is done. Its Report is {report_path}: open it in a browser.")


def _warn_past_one_opening(record: dict[str, list[dict[str, object]]], piece_text: str) -> None:
    """Warn when the Confirmation part has been opened more than once for one piece."""
    count = len([opening for opening in record["confirmation_openings"]
                 if opening["piece"] == piece_text])
    if count > 1:
        warnings.warn(
            f"The Confirmation part has now been opened {count} times for {piece_text}. It "
            "is meant to be opened once, to confirm: a score from a later opening may follow "
            "choices made after seeing the first, so it can't be read as a fair check. The "
            "Report says how many times it was opened.", stacklevel=6)


def _read_record(record_file: Path) -> dict[str, list[dict[str, object]]]:
    """The runner's record of the run, or an empty one before its first step."""
    if not record_file.is_file():
        return {"step_times": [], "confirmation_openings": []}
    return json.loads(record_file.read_text(encoding="utf-8"))


def _write_json(path: Path, value: dict[str, object]) -> None:
    """Write `value` to `path` as indented JSON."""
    text = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
