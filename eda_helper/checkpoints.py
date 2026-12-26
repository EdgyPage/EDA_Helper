"""Checkpoints: what each step of a run saves, with a fingerprint of its inputs, so a run
that stops resumes at the first step whose fingerprint doesn't match, and keeps each later
step whose fingerprint still matches; and how far a run got, for `open_run` and a Workflow
notebook's first cell to print.

The runner uses them in this order:

- `fingerprint_of` each step of the Workflow, in order, each from the step before it;
- `steps_to_run`: each step without a finished Checkpoint under its fingerprint now. Any
  other is skipped, and its result read back with `saved_result`;
- in a long step, `piece_results` gives each Target or model it saved before it stopped, with
  `piece_lines` its Run summary line, and `write_piece_checkpoint` saves each one it does
  next, with its line;
- `write_checkpoint` saves the step's whole result once it finishes, with every piece's Run
  summary line.

Inside a piece, a long step marks each part of its work that ends, such as one model's fit
or one stage of the search, with `inner_part` (`inner_parts` for each turn of a loop, or
`write_inner_line` where it timed the part itself): a line inside the piece, named
"<Target> · <what> <k>/<n>" (`inner_piece`). The runner hands each to its writer
(`lines_inside`), which records and prints it as it ends, so a run that stops keeps the
lines written before; outside a run nothing is written.

A step can also save small results of its own work with `write_nested_checkpoint`. These
Checkpoints are kept below that step's files and the runner leaves them to the step to read.

Each step's Checkpoint is two files in the run's `checkpoints` folder: its arrays (a table's
columns of numbers and dates, a sample's rows) in a NumPy file, `<step>.npz`, and the rest in
`<step>.json`, with the fingerprint of that .npz, so a changed array runs the step again as a
changed input does. Which steps run next, how far a run got and each piece's Run summary line
read the JSON alone; a step's result reads its arrays too. A saved result loads back as it
was saved: its records, its tables with their dtypes and
labels, its samples' rows, its intervals as pairs. The JSON values a record holds (a
Proposal's change, a test result) load back as JSON keeps them, as the records ask: a tuple
inside them comes back a list, and a dict's keys come back as text. A table a Checkpoint
can't hold exactly (a column of time-zoned dates, of periods, or labels on more than one
level) is a bug in the step that made it, and raises ValueError before anything is written.
"""

from __future__ import annotations

import dataclasses
import datetime
import hashlib
import itertools
import json
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from warnings import warn

import numpy as np
import pandas as pd

from .records import (
    ArtifactData,
    ChangeRecord,
    Claim,
    CleaningScriptRecord,
    LedgerEntry,
    LineageEntry,
    LogRow,
    Proposal,
    RunSummaryRow,
    Sample,
    StepResult,
)
from .refusals import refuse
from .run_file import hash_of_file
from .wording import joined_as_list

# The folder inside a run's folder that holds its Checkpoints, one file per step.
CHECKPOINTS_FOLDER = "checkpoints"
# The pandas column types a Checkpoint saves as an array of values and an array of which are
# missing: whole numbers and decimals that may be missing, and yes/no that may be missing.
MASKED_PANDAS_TYPES = frozenset({"Int8", "Int16", "Int32", "Int64", "UInt8", "UInt16",
                                 "UInt32", "UInt64", "Float32", "Float64", "boolean"})
# The pandas text types, which a Checkpoint saves in its JSON, with None for a missing value.
TEXT_PANDAS_TYPES = frozenset({"string", "str"})
# What parts a line inside a piece's name: its Target, then what ended and its count.
INNER = " · "

# The runner's writer of the lines inside the piece it is running: given each line's piece
# name, its start and its seconds. None outside a run, where nothing is written.
InnerWriter = Callable[[str, datetime.datetime, float], None]
_inner_writer: ContextVar[InnerWriter | None] = ContextVar("inner_writer", default=None)


def inner_piece(target: str, what: str, k: int, n: int) -> str:
    """The name of a line inside a piece: the `target` it is for, `what` ended and its count,
    the `k`th of `n`, as "order_value · knn (full) fit 9/14"."""
    return f"{target}{INNER}{what} {k}/{n}"


def is_inner(piece: str) -> bool:
    """Whether the line named `piece` is inside a piece (`inner_piece`), not a piece's own."""
    return INNER in piece


def target_of_inner(piece: str) -> str:
    """The Target a line inside a piece, named `piece`, is for."""
    return piece.partition(INNER)[0]


@contextmanager
def lines_inside(write: InnerWriter) -> Iterator[None]:
    """Hand each line inside the piece that runs within to `write`, as it ends."""
    token = _inner_writer.set(write)
    try:
        yield
    finally:
        _inner_writer.reset(token)


def write_inner_line(target: str, what: str, k: int, n: int, *, start: datetime.datetime,
                     seconds: float) -> None:
    """Write the line inside the running piece for the part of `target`'s work, `what`, the
    `k`th of `n`, which started at `start` and took `seconds`; nothing outside a run."""
    write = _inner_writer.get()
    if write is not None:
        write(inner_piece(target, what, k, n), start, seconds)


@contextmanager
def inner_part(target: str, what: str | Callable[[], str], k: int, n: int) -> Iterator[None]:
    """Time the part of `target`'s work within, `what`, the `k`th of `n`, and write its line
    as it ends (`write_inner_line`). A callable gives the name when the part ends, so it can
    include a count made during the work. A part that raises ends no line."""
    start = datetime.datetime.now(datetime.UTC)
    started = time.perf_counter()
    yield
    if callable(what):
        what = what()
    write_inner_line(target, what, k, n, start=start, seconds=time.perf_counter() - started)


def inner_parts[T](target: str, what: str, items: Sequence[T]) -> Iterator[T]:
    """Each of `items` in turn, each turn of the loop over them one part of `target`'s work,
    `what`, counted among them, its line written as the turn ends (`inner_part`)."""
    for k, item in enumerate(items, start=1):
        with inner_part(target, what, k, len(items)):
            yield item


def fingerprint_of(step: str, data_versions: list[str], sections: dict[str, object],
                   toolbox_version: str, *, earlier_fingerprint: str) -> str:
    """The fingerprint of a step's inputs: the data versions it reads, such as
    `clean-orders-3`; the Run file sections it reads, by section name, as JSON values; the
    Toolbox's version; and `earlier_fingerprint`, the fingerprint the step before it in its
    Workflow hands on, or "" for the first step. The one function for a step's fingerprint.

    A step reads the results of the steps before it, so their fingerprints are its inputs too:
    a change to any step's inputs changes the fingerprint of that step and of every step after
    it. The exception is a Run file key in the step's `workflows.Step.own_reads`: it is left out
    of the fingerprint handed on, so a change to it reaches only the steps that read it. The
    fingerprint is the SHA-256 hash of all of these written as JSON, with each section's keys
    in order, so the order a Run file keeps them in changes nothing.
    """
    inputs = {"step": step, "data_versions": data_versions, "sections": sections,
              "toolbox_version": toolbox_version, "earlier_fingerprint": earlier_fingerprint}
    text = json.dumps(inputs, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def rows_fingerprint(rows: np.ndarray) -> str:
    """Fingerprint the stored bytes of ordered row positions or Unit codes."""
    contiguous = np.ascontiguousarray(rows)
    return hashlib.sha256(contiguous.view(np.uint8)).hexdigest()


def write_checkpoint(run_folder: Path, step: str, fingerprint: str, result: StepResult, *,
                     lines: list[RunSummaryRow] | None = None,
                     sections: dict[str, object] | None = None) -> None:
    """Save `step`'s whole result in the run's folder, as the step finished under
    `fingerprint`, with the Run summary's `lines`, one for each piece it ran in, and the Run
    file `sections` it read, for `progress_text` to name what changed; neither for a result
    saved without being run, as a test saves one."""
    if lines is None:
        lines = []
    arrays: dict[str, np.ndarray] = {}
    step_file = {"step": step, "fingerprint": fingerprint, "finished": True,
                 "result": _result_json(result, arrays), "pieces": [], "sections": sections,
                 "run_summary": [dataclasses.asdict(line) for line in lines]}
    _write_checkpoint_files(run_folder / CHECKPOINTS_FOLDER, step, step_file, arrays)


def write_piece_checkpoint(run_folder: Path, step: str, fingerprint: str,
                           piece: tuple[str, ...], result: StepResult, *,
                           line: RunSummaryRow) -> None:
    """Save the result of one piece of a long step, such as one Target, `("revenue",)`, or
    one model of one Target, `("revenue", "ols")`, with its Run summary `line`, so a run that
    stops inside the step resumes after it. The step's earlier pieces stay saved while the
    step's fingerprint is the same; under a new fingerprint, or once the step has finished, it
    starts afresh."""
    earlier = _step_file_under(run_folder, step, fingerprint)
    arrays: dict[str, np.ndarray] = {}
    pieces = []
    if earlier is not None and not earlier["finished"]:
        pieces = _pieces_kept_besides(run_folder, step, earlier["pieces"], piece, arrays)
    first_array = len(arrays)
    result_json = _result_json(result, arrays)
    pieces.append({"piece": list(piece), "result": result_json,
                   "array_names": list(arrays)[first_array:],
                   "run_summary": dataclasses.asdict(line)})
    step_file = {"step": step, "fingerprint": fingerprint, "finished": False,
                 "result": None, "pieces": pieces}
    _write_checkpoint_files(run_folder / CHECKPOINTS_FOLDER, step, step_file, arrays)


def write_nested_checkpoint(run_folder: Path, step: str, scope: tuple[str, ...],
                            name: tuple[str, ...], fingerprint: str,
                            result: dict[str, object]) -> None:
    """Save a step's own small JSON result, such as a stage's fit or its final choices.

    Names and scopes may include Target, model or option names. They are hashed for use
    in file paths. Each result has its own files, so saving one fit leaves earlier fits intact.
    """
    folder = _nested_folder_of(run_folder, step, scope)
    key = _nested_key_of(name)
    step_file = {"step": step, "fingerprint": fingerprint, "finished": True, "result": result}
    _write_checkpoint_files(folder, key, step_file, {})


def nested_result(run_folder: Path, step: str, scope: tuple[str, ...], name: tuple[str, ...],
                  fingerprint: str, *, quiet: bool = False) -> dict[str, object] | None:
    """Read a step's own saved result when its inputs and files still match. A later step
    that can make its own fit uses `quiet` to leave an unreadable Checkpoint alone."""
    folder = _nested_folder_of(run_folder, step, scope)
    key = _nested_key_of(name)
    path = folder / f"{key}.json"
    try:
        step_file = _read_checkpoint_json(path)
        if (not isinstance(step_file, dict) or step_file.get("finished") is not True
                or not isinstance(step_file.get("result"), dict)
                or not _is_current(folder, key, step_file, fingerprint)):
            return None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        if not quiet:
            warn(f"A Checkpoint for {', '.join(name)} in {step} cannot be read. "
                 "This part will run again.", stacklevel=2)
        return None
    return step_file["result"]


def _nested_folder_of(run_folder: Path, step: str, scope: tuple[str, ...]) -> Path:
    return run_folder / CHECKPOINTS_FOLDER / step / _nested_key_of(scope)


def _nested_key_of(name: tuple[str, ...]) -> str:
    return fingerprint_of("", [], {"name": name}, "", earlier_fingerprint="")


@dataclass(frozen=True, kw_only=True)
class ModelsCheckpoints:
    """Read and write one Target's nested Models Checkpoints, when a run has a folder."""

    run_folder: Path | None
    scope: tuple[str, ...]

    def read(self, name: tuple[str, ...], fingerprint: str, *,
             quiet: bool = False) -> dict[str, object] | None:
        if self.run_folder is None:
            return None
        return nested_result(self.run_folder, "models", self.scope, name, fingerprint,
                             quiet=quiet)

    def write(self, name: tuple[str, ...], fingerprint: str, result: dict[str, object]) -> None:
        if self.run_folder is not None:
            write_nested_checkpoint(self.run_folder, "models", self.scope,
                                    name, fingerprint, result)


def saved_result(run_folder: Path, step: str, fingerprint: str) -> StepResult | None:
    """The result `step` saved when it finished under `fingerprint`, as it was returned, or
    None when it has no such Checkpoint."""
    step_file = _step_file_under(run_folder, step, fingerprint)
    if step_file is None or not step_file["finished"]:
        return None
    with _open_saved_arrays(run_folder, step) as saved:
        return _result_from(step_file["result"], saved)


def retained_evidence(run_folder: Path, step: str, kept: list[Proposal],
                      current: list[ArtifactData]) -> list[ArtifactData]:
    """Recover missing feature checks from the decided Proposals' own earlier Checkpoint.

    Only open arrays for the cited Artifacts. No earlier fit or other step result
    becomes current because its evidence is still needed.
    """
    missing = set()
    for proposal in kept:
        missing.update(proposal.artifact_ids)
    missing.difference_update(artifact.id for artifact in current)
    if not missing:
        return []
    previous = _read_step_file(run_folder, step)
    if previous is None or not previous["finished"]:
        return []
    if not _arrays_intact(run_folder / CHECKPOINTS_FOLDER, step, previous):
        return []
    saved = previous["result"]
    by_id = {proposal.id: proposal for proposal in kept}
    cited = set()
    for entry in saved["proposals"]:
        kept_proposal = by_id.get(entry["id"])
        if kept_proposal is not None and dataclasses.asdict(kept_proposal) == {
                **entry, "no_longer_made": True}:
            cited.update(kept_proposal.artifact_ids)
    with _open_saved_arrays(run_folder, step) as arrays:
        return [_artifact_from(fields, arrays) for fields in saved["artifacts"]
                if fields["id"] in missing and fields["id"] in cited]


def piece_results(run_folder: Path, step: str,
                  fingerprint: str) -> dict[tuple[str, ...], StepResult]:
    """The result of each piece a step saved under `fingerprint` before it stopped, by piece,
    in the order they were saved; none when the step saved its pieces under another
    fingerprint, or finished."""
    step_file = _step_file_under(run_folder, step, fingerprint)
    if step_file is None or step_file["finished"]:
        return {}
    with _open_saved_arrays(run_folder, step) as saved:
        return {tuple(saved_piece["piece"]): _result_from(saved_piece["result"], saved)
                for saved_piece in step_file["pieces"]}


def piece_lines(run_folder: Path, step: str,
                fingerprint: str) -> dict[tuple[str, ...], RunSummaryRow]:
    """The Run summary line of each piece a step saved under `fingerprint` before it stopped,
    by piece, as `piece_results` gives their results. It reads none of their arrays."""
    step_file = _step_file_under(run_folder, step, fingerprint)
    if step_file is None or step_file["finished"]:
        return {}
    return {tuple(saved_piece["piece"]): RunSummaryRow(**saved_piece["run_summary"])
            for saved_piece in step_file["pieces"]}


def steps_to_run(run_folder: Path, steps: list[str], fingerprints: dict[str, str]) -> list[str]:
    """The steps a run runs next, given its Workflow's `steps` in order and each step's
    fingerprint now: each step with no finished Checkpoint under its fingerprint. None when
    every step's Checkpoint matches."""
    return [step for step in steps if not _is_finished(run_folder, step, fingerprints[step])]


def progress_text(run_folder: Path, steps: list[str], fingerprints: dict[str, str],
                  sections_by_step: dict[str, dict[str, object]]) -> str:
    """How far a run got, for `open_run` and a Workflow notebook's first cell to print: how
    many of the Workflow's `steps` are done, where `run.go()` carries on, and a line for each
    step. The next step says which Targets or models it has done already, or why it runs
    again, and so does the first to run after a step that is kept, where the heading says the
    run goes on. `sections_by_step` is what each step reads of the Run file now, whose changed
    keys those lines name."""
    to_run = steps_to_run(run_folder, steps, fingerprints)
    done = len(steps) - len(to_run)
    goes_on_at = [step for before, step in itertools.pairwise(steps)
                  if step in to_run[1:] and before not in to_run]
    if not to_run:
        heading = (f"All {done} of this run's steps are done, each saved as a Checkpoint. "
                   "run.go() has no step left to run.")
    elif done == 0:
        heading = (f"None of this run's {len(steps)} steps is done yet. Call run.go() to "
                   f"start at {to_run[0]}.")
    else:
        verb = "are"
        if done == 1:
            verb = "is"
        heading = (f"{done} of this run's {len(steps)} steps {verb} done, each saved as a "
                   f"Checkpoint. Call run.go() to carry on at {to_run[0]}")
        if goes_on_at:
            heading += (", keep the finished steps after it, then go on at "
                        + ", then at ".join(goes_on_at))
        heading += "."
    lines = [heading]
    for step in steps:
        if step not in to_run:
            lines.append(f"  done   {step}")
        elif step == to_run[0]:
            lines.append(_starting_step_line("next ", run_folder, step, fingerprints[step],
                                             sections_by_step[step]))
        elif step in goes_on_at:
            lines.append(_starting_step_line("to do", run_folder, step, fingerprints[step],
                                             sections_by_step[step]))
        else:
            lines.append(_later_step_line(run_folder, step))
    return "\n".join(lines)


def _starting_step_line(state: str, run_folder: Path, step: str, fingerprint: str,
                        sections: dict[str, object]) -> str:
    """The line, its `state` first, for a step a run carries on at, or goes on at after the
    steps it keeps: the pieces it has done already, or why it runs again, by the keys of its
    Run file `sections` that changed where any did."""
    step_file = _read_step_file(run_folder, step)
    if step_file is None:
        return f"  {state}  {step}"
    if (_is_current(run_folder / CHECKPOINTS_FOLDER, step, step_file, fingerprint)
            and not step_file["finished"]):
        # The pieces' names only: their results aren't read back to say how far it got.
        names = "; ".join(" with ".join(saved_piece["piece"])
                          for saved_piece in step_file["pieces"])
        return f"  {state}  {step}: already done for {names}. It keeps those and does the rest."
    changed = _changed_keys(step_file.get("sections"), sections)
    if changed:
        return (f"  {state}  {step}: runs again from its start, because the Run file's "
                f"{joined_as_list(changed)} changed since it ran.")
    return (f"  {state}  {step}: runs again from its start, because something it reads (a "
            "dataset, a Run file section, an earlier step's result) or the Toolbox's version "
            "has changed since it ran.")


def _changed_keys(saved: dict[str, object] | None, now: dict[str, object]) -> list[str]:
    """The Run file keys whose values differ between the sections a step read when it was
    `saved` and those it reads `now`, such as "suite.only"; none where none were saved."""
    if saved is None:
        return []
    changed = []
    for section, value in now.items():
        before = saved.get(section)
        if value == before:
            continue
        if isinstance(value, dict) and isinstance(before, dict):
            changed += [f"{section}.{key}" for key in {**before, **value}
                        if key not in before or key not in value or before[key] != value[key]]
        else:
            changed.append(section)
    return changed


def _later_step_line(run_folder: Path, step: str) -> str:
    """The line for a step after the one a run carries on at, which runs again if it ran
    before."""
    if _read_step_file(run_folder, step) is not None:
        return f"  to do  {step}: runs again, because a step before it runs again."
    return f"  to do  {step}"


def _is_finished(run_folder: Path, step: str, fingerprint: str) -> bool:
    """Whether `step` saved a finished Checkpoint under `fingerprint`."""
    step_file = _step_file_under(run_folder, step, fingerprint)
    return step_file is not None and step_file["finished"]


# --- Saving and reading one step's files --------------------------------------------------


def _write_checkpoint_files(folder: Path, name: str, step_file: dict[str, object],
                            arrays: dict[str, np.ndarray]) -> None:
    """Write one step's Checkpoint whole: its `arrays` to `<step>.npz`, and `step_file`, with
    the hash of that .npz added under "arrays", to `<step>.json`. Each goes to a file beside
    it, which then takes its place, so a crash while writing leaves the last Checkpoint it
    saved, or a .npz whose hash its .json doesn't match, and the step runs again. The caller's
    `step_file` is left as it was."""
    folder.mkdir(parents=True, exist_ok=True)
    partial_arrays = folder / f"{name}.npz.partial"
    with partial_arrays.open("wb") as file:
        np.savez(file, **arrays)
    json_value = {**step_file, "arrays": hash_of_file(partial_arrays)}
    partial = folder / f"{name}.json.partial"
    partial.write_text(json.dumps(json_value, ensure_ascii=False, indent=1), encoding="utf-8",
                       newline="\n")
    partial_arrays.replace(folder / f"{name}.npz")
    partial.replace(folder / f"{name}.json")


def _read_step_file(run_folder: Path, step: str) -> dict[str, object] | None:
    """One step's Checkpoint JSON as it was written, or None when the step saved none."""
    path = run_folder / CHECKPOINTS_FOLDER / f"{step}.json"
    try:
        return _read_checkpoint_json(path)
    except json.JSONDecodeError:
        refuse(f"The Checkpoint {path.name}, in {path.parent}, can't be read. Delete it, "
               f"and the next run.go() does the step {step} again.")


def _read_checkpoint_json(path: Path) -> dict[str, object] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def _step_file_under(run_folder: Path, step: str, fingerprint: str) -> dict[str, object] | None:
    """One step's Checkpoint JSON when the step saved it under `fingerprint` with the arrays
    its .npz holds now. None when the step saved none, saved it under another fingerprint, or
    its .npz has changed or gone since; and None for a Checkpoint written before its arrays
    moved to a .npz, whose step runs again as if its inputs had changed."""
    step_file = _read_step_file(run_folder, step)
    if (step_file is None
            or not _is_current(run_folder / CHECKPOINTS_FOLDER, step, step_file, fingerprint)):
        return None
    return step_file


def _is_current(folder: Path, name: str, step_file: dict[str, object],
                fingerprint: str) -> bool:
    """Whether `step_file`, one step's Checkpoint JSON, was saved under `fingerprint` with the
    arrays its .npz holds now. Not one written before its arrays moved to a .npz, which has no
    "arrays"."""
    return (step_file.get("fingerprint") == fingerprint
            and _arrays_intact(folder, name, step_file))


def _arrays_intact(folder: Path, name: str, step_file: dict[str, object]) -> bool:
    digest = step_file.get("arrays")
    return digest is not None and digest == hash_of_file(folder / f"{name}.npz")


def _open_saved_arrays(run_folder: Path, step: str) -> np.lib.npyio.NpzFile:
    """Open one step's saved arrays, each read from its .npz only when it is asked for by
    name, for the caller to close."""
    return np.load(run_folder / CHECKPOINTS_FOLDER / f"{step}.npz", allow_pickle=False)


def _add_array(arrays: dict[str, np.ndarray], values: np.ndarray) -> str:
    """Put `values` among a Checkpoint's `arrays`, and give the name its JSON keeps for it: one
    no array there has, since a long step's earlier pieces keep the names they were saved with,
    and the one it saves again leaves a gap among them."""
    number = len(arrays)
    while f"array{number}" in arrays:
        number += 1
    name = f"array{number}"
    arrays[name] = values
    return name


def _pieces_kept_besides(run_folder: Path, step: str, saved_pieces: list[dict[str, object]],
                         piece: tuple[str, ...],
                         arrays: dict[str, np.ndarray]) -> list[dict[str, object]]:
    """The pieces a long step saved before, but `piece`, which it saves again, as its JSON
    keeps them; each one's arrays copied across from the step's .npz into `arrays` under the
    names they were saved with, without building its result again."""
    kept = [saved_piece for saved_piece in saved_pieces if tuple(saved_piece["piece"]) != piece]
    with _open_saved_arrays(run_folder, step) as saved:
        for saved_piece in kept:
            for name in saved_piece["array_names"]:
                arrays[name] = saved[name]
    return kept


# --- A step's result as JSON values and arrays, and back -------------------------------------
#
# Every record of a result is its fields as JSON values, but for three kinds of value that
# JSON doesn't hold: an Artifact's table, a sample's row numbers, and an interval, a pair that
# JSON would turn into a list. A table's columns of numbers, dates and time spans, a category
# column's codes and a sample's rows go among the Checkpoint's arrays, which the JSON names;
# a column of text stays in the JSON.


def _result_json(result: StepResult, arrays: dict[str, np.ndarray]) -> dict[str, object]:
    """A step's result as JSON values, its arrays put among `arrays`."""
    return {
        "proposals": [dataclasses.asdict(proposal) for proposal in result.proposals],
        "artifacts": [_artifact_json(artifact, arrays) for artifact in result.artifacts],
        "change_records": [dataclasses.asdict(record) for record in result.change_records],
        "lineage_entries": [dataclasses.asdict(entry) for entry in result.lineage_entries],
        "ledger_entries": [dataclasses.asdict(entry) for entry in result.ledger_entries],
        "claims": [dataclasses.asdict(claim) for claim in result.claims],
        "cleaning_scripts": [dataclasses.asdict(record)
                             for record in result.cleaning_scripts],
        "samples": [_sample_json(sample, arrays) for sample in result.samples],
        "log_rows": (None if result.log_rows is None
                     else [dataclasses.asdict(row) for row in result.log_rows]),
    }


def _result_from(saved: dict[str, list[dict[str, object]]],
                 arrays: Mapping[str, np.ndarray]) -> StepResult:
    """A step's result, from the JSON values `_result_json` made of it and its `arrays`. One
    saved before the run log has no log rows."""
    log_rows = saved.get("log_rows")
    return StepResult(
        proposals=[Proposal(**fields) for fields in saved["proposals"]],
        artifacts=[_artifact_from(fields, arrays) for fields in saved["artifacts"]],
        change_records=[ChangeRecord(**fields) for fields in saved["change_records"]],
        lineage_entries=[LineageEntry(**fields) for fields in saved["lineage_entries"]],
        ledger_entries=[LedgerEntry(**_with_interval_as_pair(fields))
                        for fields in saved["ledger_entries"]],
        claims=[Claim(**_with_interval_as_pair(fields)) for fields in saved["claims"]],
        cleaning_scripts=[CleaningScriptRecord(**fields)
                          for fields in saved["cleaning_scripts"]],
        samples=[_sample_from(fields, arrays) for fields in saved["samples"]],
        log_rows=None if log_rows is None else [LogRow(**fields) for fields in log_rows],
    )


def _with_interval_as_pair(fields: dict[str, object]) -> dict[str, object]:
    """A ledger entry's or a claim's fields, its interval a pair again, as JSON made it a
    list."""
    if fields["interval"] is not None:
        fields["interval"] = tuple(fields["interval"])
    return fields


def _artifact_json(artifact: ArtifactData, arrays: dict[str, np.ndarray]) -> dict[str, object]:
    """An Artifact as JSON values: its table saved column by column, or its JSON values."""
    # Its data set aside first, so asdict doesn't copy a table it only replaces.
    fields = dataclasses.asdict(dataclasses.replace(artifact, data={}))
    if isinstance(artifact.data, pd.DataFrame):
        fields["data"] = {"table": _table_json(artifact.data, arrays)}
    else:
        fields["data"] = {"values": artifact.data}
    return fields


def _artifact_from(fields: dict[str, object], arrays: Mapping[str, np.ndarray]) -> ArtifactData:
    """An Artifact, from the JSON values `_artifact_json` made of it."""
    data = fields["data"]
    if "table" in data:
        fields["data"] = _table_from(data["table"], arrays)
    else:
        fields["data"] = data["values"]
    return ArtifactData(**fields)


def _sample_json(sample: Sample, arrays: dict[str, np.ndarray]) -> dict[str, object]:
    """A sample as JSON values, its row numbers put among `arrays`."""
    # Its rows set aside first, so asdict doesn't copy the rows it only replaces.
    fields = dataclasses.asdict(dataclasses.replace(sample, rows=np.empty(0)))
    if sample.rows.dtype.kind not in "biuf":
        raise ValueError(f"A Checkpoint can't save a sample's rows of dtype "
                         f"{sample.rows.dtype}.")
    fields["rows"] = _add_array(arrays, sample.rows)
    return fields


def _sample_from(fields: dict[str, object], arrays: Mapping[str, np.ndarray]) -> Sample:
    """A sample, from the JSON values `_sample_json` made of it."""
    fields["rows"] = arrays[fields["rows"]]
    return Sample(**fields)


# --- A table as JSON values and arrays, and back ----------------------------------------------


def _table_json(table: pd.DataFrame, arrays: dict[str, np.ndarray]) -> dict[str, object]:
    """A table as JSON values: its row and column labels, and each column with its dtype."""
    return {"index": _index_json(table.index, arrays),
            "labels": _index_json(table.columns, arrays),
            "columns": [_column_json(table.iloc[:, position], arrays)
                        for position in range(table.shape[1])]}


def _table_from(saved: dict[str, object], arrays: Mapping[str, np.ndarray]) -> pd.DataFrame:
    """A table, from the JSON values `_table_json` made of it."""
    index = _index_from(saved["index"], arrays)
    columns = {position: _column_from(column, arrays)
               for position, column in enumerate(saved["columns"])}
    table = pd.DataFrame(columns, index=pd.RangeIndex(len(index)))
    table.index = index
    table.columns = _index_from(saved["labels"], arrays)
    return table


def _index_json(index: pd.Index, arrays: dict[str, np.ndarray]) -> dict[str, object]:
    """A table's row or column labels as JSON values: a range as its start, stop and step,
    and any other labels as a column, with a date index's frequency."""
    if isinstance(index, pd.MultiIndex):
        raise ValueError("A Checkpoint can't save a table with labels on more than one level.")
    if isinstance(index, pd.RangeIndex):
        return {"name": index.name, "range": [index.start, index.stop, index.step]}
    frequency = None
    if isinstance(index, pd.DatetimeIndex | pd.TimedeltaIndex):
        frequency = index.freqstr
    return {"name": index.name, "labels": _column_json(index.to_series(), arrays),
            "frequency": frequency}


def _index_from(saved: dict[str, object], arrays: Mapping[str, np.ndarray]) -> pd.Index:
    """A table's row or column labels, from the JSON values `_index_json` made of them."""
    if "range" in saved:
        start, stop, step = saved["range"]
        return pd.RangeIndex(start, stop, step, name=saved["name"])
    index = pd.Index(_column_from(saved["labels"], arrays), name=saved["name"])
    if isinstance(index, pd.DatetimeIndex):
        return pd.DatetimeIndex(index, freq=saved["frequency"], name=saved["name"])
    if isinstance(index, pd.TimedeltaIndex):
        return pd.TimedeltaIndex(index, freq=saved["frequency"], name=saved["name"])
    return index


def _column_json(column: pd.Series, arrays: dict[str, np.ndarray]) -> dict[str, object]:
    """One column as JSON values with its dtype. A category column is its categories and its
    rows' codes; a pandas number or yes/no type that may be missing is its values, with a
    stand-in where missing, and which rows are missing; a pandas text type is its values,
    None where missing; an object column is its values; numpy's numbers, dates and time spans
    are their values. Every array of values goes among `arrays`."""
    dtype = column.dtype
    if isinstance(dtype, pd.CategoricalDtype):
        return {"dtype": "category", "ordered": bool(dtype.ordered),
                "categories": _column_json(dtype.categories.to_series(), arrays),
                "codes": _add_array(arrays, column.array.codes)}
    if str(dtype) in MASKED_PANDAS_TYPES:
        stand_in = dtype.numpy_dtype.type(0)
        values = column.array.to_numpy(dtype=dtype.numpy_dtype, na_value=stand_in)
        return {"dtype": str(dtype), "values": _add_array(arrays, values),
                "missing": _add_array(arrays, column.isna().to_numpy())}
    if str(dtype) in TEXT_PANDAS_TYPES:
        return {"dtype": str(dtype), "values": _values_with_none(column)}
    if not isinstance(dtype, np.dtype) or dtype.kind not in "biufmMO":
        raise ValueError(f"A Checkpoint can't save the column {column.name!r} of dtype "
                         f"{dtype}.")
    if dtype.kind == "O":
        return {"dtype": str(dtype), "values": column.to_numpy().tolist()}
    return {"dtype": str(dtype), "values": _add_array(arrays, column.to_numpy())}


def _column_from(saved: dict[str, object], arrays: Mapping[str, np.ndarray]) -> pd.Series:
    """One column, from the JSON values `_column_json` made of it."""
    if saved["dtype"] == "category":
        categories = pd.Index(_column_from(saved["categories"], arrays))
        dtype = pd.CategoricalDtype(categories, ordered=saved["ordered"])
        return pd.Series(pd.Categorical.from_codes(arrays[saved["codes"]], dtype=dtype))
    if saved["dtype"] in MASKED_PANDAS_TYPES:
        array_type = pd.api.types.pandas_dtype(saved["dtype"]).construct_array_type()
        return pd.Series(array_type(arrays[saved["values"]], arrays[saved["missing"]]))
    if saved["dtype"] in TEXT_PANDAS_TYPES:
        return pd.Series(pd.array(saved["values"], dtype=saved["dtype"]))
    if saved["dtype"] == "object":
        return pd.Series(saved["values"], dtype=object)
    return pd.Series(arrays[saved["values"]])


def _values_with_none(column: pd.Series) -> list[object]:
    """A column's values as Python's, with None for pandas' missing value, which JSON can't
    hold."""
    return column.astype(object).where(column.notna(), None).tolist()
