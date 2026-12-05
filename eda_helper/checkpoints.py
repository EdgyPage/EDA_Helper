"""Checkpoints: what each step of a run saves, with a fingerprint of its inputs, so a run
that stops resumes at the first step whose fingerprint doesn't match; and how far a run
got, for `open_run` and a Workflow notebook's first cell to print.

The runner, the one writer, uses them in this order:

- `fingerprint_of` each step of the Workflow, in order, each from the step before it;
- `steps_to_run`: the first step without a finished Checkpoint under its fingerprint now,
  and every step after it. A step before those is skipped, and its result read back with
  `saved_result`;
- in a long step, `piece_results` gives each Target or model it saved before it stopped, with
  `piece_lines` its Run summary line, and `write_piece_checkpoint` saves each one it does
  next, with its line;
- `write_checkpoint` saves the step's whole result once it finishes, with every piece's Run
  summary line.

Each step's Checkpoint is one JSON file, `checkpoints/<step>.json` in the run's folder. A
saved result loads back as it was saved: its records, its tables with their dtypes and
labels, its samples' rows, its intervals as pairs. The JSON values a record holds (a
Proposal's change, a test result) load back as JSON keeps them, as the records ask: a tuple
inside them comes back a list, and a dict's keys come back as text. A table a Checkpoint
can't hold exactly (a column of time-zoned dates, of periods, or labels on more than one
level) is a bug in the step that made it, and raises ValueError before anything is written.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .records import (
    ArtifactData,
    ChangeRecord,
    Claim,
    CleaningScriptRecord,
    LedgerEntry,
    LineageEntry,
    Proposal,
    RunSummaryRow,
    Sample,
    StepResult,
)
from .refusals import refuse

# The folder inside a run's folder that holds its Checkpoints, one file per step.
CHECKPOINTS_FOLDER = "checkpoints"
# The pandas column types a Checkpoint saves by their values, with None for a missing value:
# whole numbers and decimals that may be missing, yes/no that may be missing, and text.
SAVED_PANDAS_TYPES = frozenset({"Int8", "Int16", "Int32", "Int64", "UInt8", "UInt16",
                                "UInt32", "UInt64", "Float32", "Float64", "boolean", "string",
                                "str"})


def fingerprint_of(step: str, data_versions: list[str], sections: dict[str, object],
                   toolbox_version: str, *, earlier_fingerprint: str) -> str:
    """The fingerprint of a step's inputs: the data versions it reads, such as
    `clean-orders-3`; the Run file sections it reads, by section name, as JSON values; the
    Toolbox's version; and `earlier_fingerprint`, the fingerprint of the step before it in its
    Workflow, or "" for the first step. The one function for a step's fingerprint.

    A step reads the results of the steps before it, so their fingerprints are its inputs too:
    a change to any step's inputs changes the fingerprint of that step and of every step after
    it. The fingerprint is the SHA-256 hash of all of these written as JSON, with each
    section's keys in order, so the order a Run file keeps them in changes nothing.
    """
    inputs = {"step": step, "data_versions": data_versions, "sections": sections,
              "toolbox_version": toolbox_version, "earlier_fingerprint": earlier_fingerprint}
    text = json.dumps(inputs, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_checkpoint(run_folder: Path, step: str, fingerprint: str, result: StepResult, *,
                     lines: list[RunSummaryRow] | None = None) -> None:
    """Save `step`'s whole result in the run's folder, as the step finished under
    `fingerprint`, with the Run summary's `lines`, one for each piece it ran in; none for a
    result saved without being run, as a test saves one."""
    if lines is None:
        lines = []
    step_file = {"step": step, "fingerprint": fingerprint, "finished": True,
                 "result": _result_json(result), "pieces": [],
                 "run_summary": [dataclasses.asdict(line) for line in lines]}
    _write_step_file(run_folder, step, step_file)


def write_piece_checkpoint(run_folder: Path, step: str, fingerprint: str,
                           piece: tuple[str, ...], result: StepResult, *,
                           line: RunSummaryRow) -> None:
    """Save the result of one piece of a long step, such as one Target, `("revenue",)`, or
    one model of one Target, `("revenue", "ols")`, with its Run summary `line`, so a run that
    stops inside the step resumes after it. The step's earlier pieces stay saved while the
    step's fingerprint is the same; under a new fingerprint, or once the step has finished, it
    starts afresh."""
    step_file = _read_step_file(run_folder, step)
    if step_file is None or step_file["finished"] or step_file["fingerprint"] != fingerprint:
        step_file = {"step": step, "fingerprint": fingerprint, "finished": False,
                     "result": None, "pieces": []}
    pieces = []
    for saved_piece in step_file["pieces"]:
        if tuple(saved_piece["piece"]) != piece:
            pieces.append(saved_piece)
    pieces.append({"piece": list(piece), "result": _result_json(result),
                   "run_summary": dataclasses.asdict(line)})
    step_file["pieces"] = pieces
    _write_step_file(run_folder, step, step_file)


def saved_result(run_folder: Path, step: str, fingerprint: str) -> StepResult | None:
    """The result `step` saved when it finished under `fingerprint`, as it was returned, or
    None when it has no such Checkpoint."""
    step_file = _read_step_file(run_folder, step)
    if not _is_finished_under(step_file, fingerprint):
        return None
    return _result_from(step_file["result"])


def piece_results(run_folder: Path, step: str,
                  fingerprint: str) -> dict[tuple[str, ...], StepResult]:
    """The result of each piece a step saved under `fingerprint` before it stopped, by piece,
    in the order they were saved; none when the step saved its pieces under another
    fingerprint, or finished."""
    step_file = _read_step_file(run_folder, step)
    if step_file is None or step_file["finished"] or step_file["fingerprint"] != fingerprint:
        return {}
    return {tuple(saved_piece["piece"]): _result_from(saved_piece["result"])
            for saved_piece in step_file["pieces"]}


def piece_lines(run_folder: Path, step: str,
                fingerprint: str) -> dict[tuple[str, ...], RunSummaryRow]:
    """The Run summary line of each piece a step saved under `fingerprint` before it stopped,
    by piece, as `piece_results` gives their results."""
    step_file = _read_step_file(run_folder, step)
    if step_file is None or step_file["finished"] or step_file["fingerprint"] != fingerprint:
        return {}
    return {tuple(saved_piece["piece"]): RunSummaryRow(**saved_piece["run_summary"])
            for saved_piece in step_file["pieces"]}


def steps_to_run(run_folder: Path, steps: list[str], fingerprints: dict[str, str]) -> list[str]:
    """The steps a run runs next, given its Workflow's `steps` in order and each step's
    fingerprint now: the first step with no finished Checkpoint under its fingerprint, and
    every step after it. None when every step's Checkpoint matches."""
    for position, step in enumerate(steps):
        if not _is_finished(run_folder, step, fingerprints[step]):
            return steps[position:]
    return []


def progress_text(run_folder: Path, steps: list[str], fingerprints: dict[str, str]) -> str:
    """How far a run got, for `open_run` and a Workflow notebook's first cell to print: how
    many of the Workflow's `steps` are done, where `run.go()` carries on, and a line for each
    step. The next step says which Targets or models it has done already, or why it runs
    again."""
    to_run = steps_to_run(run_folder, steps, fingerprints)
    done = len(steps) - len(to_run)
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
                   f"Checkpoint. Call run.go() to carry on at {to_run[0]}.")
    lines = [heading]
    for step in steps[:done]:
        lines.append(f"  done   {step}")
    if to_run:
        lines.append(_next_step_line(run_folder, to_run[0], fingerprints[to_run[0]]))
    for step in to_run[1:]:
        lines.append(_later_step_line(run_folder, step))
    return "\n".join(lines)


def _next_step_line(run_folder: Path, step: str, fingerprint: str) -> str:
    """The line for the step a run carries on at: the pieces it has done already, or why it
    runs again."""
    step_file = _read_step_file(run_folder, step)
    if step_file is None:
        return f"  next   {step}"
    if not step_file["finished"] and step_file["fingerprint"] == fingerprint:
        # The pieces' names only: their results aren't read back to say how far it got.
        names = "; ".join(" with ".join(saved_piece["piece"])
                          for saved_piece in step_file["pieces"])
        return f"  next   {step}: already done for {names}. It keeps those and does the rest."
    return (f"  next   {step}: runs again from its start, because something it reads (a "
            "dataset, a Run file section, an earlier step's result) or the Toolbox's version "
            "has changed since it ran.")


def _later_step_line(run_folder: Path, step: str) -> str:
    """The line for a step after the one a run carries on at, which runs again if it ran
    before."""
    if _read_step_file(run_folder, step) is not None:
        return f"  to do  {step}: runs again, because a step before it runs again."
    return f"  to do  {step}"


def _is_finished(run_folder: Path, step: str, fingerprint: str) -> bool:
    """Whether `step` saved a finished Checkpoint under `fingerprint`."""
    return _is_finished_under(_read_step_file(run_folder, step), fingerprint)


def _is_finished_under(step_file: dict[str, object] | None, fingerprint: str) -> bool:
    """Whether a step's Checkpoint file says it finished under `fingerprint`."""
    return (step_file is not None and step_file["finished"]
            and step_file["fingerprint"] == fingerprint)


# --- Saving and reading one step's file ---------------------------------------------------


def _write_step_file(run_folder: Path, step: str, step_file: dict[str, object]) -> None:
    """Write one step's Checkpoint file whole, so a crash while writing leaves the last one
    it saved: the text goes to a file beside it, which then takes its place."""
    folder = run_folder / CHECKPOINTS_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    partial = folder / f"{step}.json.partial"
    partial.write_text(json.dumps(step_file, ensure_ascii=False, indent=1), encoding="utf-8",
                       newline="\n")
    partial.replace(folder / f"{step}.json")


def _read_step_file(run_folder: Path, step: str) -> dict[str, object] | None:
    """One step's Checkpoint file as it was written, or None when the step saved none."""
    path = run_folder / CHECKPOINTS_FOLDER / f"{step}.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        refuse(f"The Checkpoint {path.name}, in {path.parent}, can't be read. Delete it, "
               f"and the next run.go() does the step {step}, and every step after it, "
               "again.")


# --- A step's result as JSON values, and back -----------------------------------------------
#
# Every record of a result is its fields as JSON values, but for three kinds of value that
# JSON doesn't hold: an Artifact's table, a sample's row numbers, and an interval, a pair that
# JSON would turn into a list. A float is written with every digit Python needs to read it
# back the same, and a missing decimal as NaN, which Python's json reads back.


def _result_json(result: StepResult) -> dict[str, object]:
    """A step's result as JSON values."""
    return {
        "proposals": [dataclasses.asdict(proposal) for proposal in result.proposals],
        "artifacts": [_artifact_json(artifact) for artifact in result.artifacts],
        "change_records": [dataclasses.asdict(record) for record in result.change_records],
        "lineage_entries": [dataclasses.asdict(entry) for entry in result.lineage_entries],
        "ledger_entries": [dataclasses.asdict(entry) for entry in result.ledger_entries],
        "claims": [dataclasses.asdict(claim) for claim in result.claims],
        "cleaning_scripts": [dataclasses.asdict(record)
                             for record in result.cleaning_scripts],
        "samples": [_sample_json(sample) for sample in result.samples],
    }


def _result_from(saved: dict[str, list[dict[str, object]]]) -> StepResult:
    """A step's result, from the JSON values `_result_json` made of it."""
    return StepResult(
        proposals=[Proposal(**fields) for fields in saved["proposals"]],
        artifacts=[_artifact_from(fields) for fields in saved["artifacts"]],
        change_records=[ChangeRecord(**fields) for fields in saved["change_records"]],
        lineage_entries=[LineageEntry(**fields) for fields in saved["lineage_entries"]],
        ledger_entries=[LedgerEntry(**_with_interval_as_pair(fields))
                        for fields in saved["ledger_entries"]],
        claims=[Claim(**_with_interval_as_pair(fields)) for fields in saved["claims"]],
        cleaning_scripts=[CleaningScriptRecord(**fields)
                          for fields in saved["cleaning_scripts"]],
        samples=[_sample_from(fields) for fields in saved["samples"]],
    )


def _with_interval_as_pair(fields: dict[str, object]) -> dict[str, object]:
    """A ledger entry's or a claim's fields, its interval a pair again, as JSON made it a
    list."""
    if fields["interval"] is not None:
        fields["interval"] = tuple(fields["interval"])
    return fields


def _artifact_json(artifact: ArtifactData) -> dict[str, object]:
    """An Artifact as JSON values: its table saved column by column, or its JSON values."""
    # Its data set aside first, so asdict doesn't copy a table it only replaces.
    fields = dataclasses.asdict(dataclasses.replace(artifact, data={}))
    if isinstance(artifact.data, pd.DataFrame):
        fields["data"] = {"table": _table_json(artifact.data)}
    else:
        fields["data"] = {"values": artifact.data}
    return fields


def _artifact_from(fields: dict[str, object]) -> ArtifactData:
    """An Artifact, from the JSON values `_artifact_json` made of it."""
    data = fields["data"]
    if "table" in data:
        fields["data"] = _table_from(data["table"])
    else:
        fields["data"] = data["values"]
    return ArtifactData(**fields)


def _sample_json(sample: Sample) -> dict[str, object]:
    """A sample as JSON values, its row numbers with their dtype."""
    # Its rows set aside first, so asdict doesn't copy the rows it only replaces.
    fields = dataclasses.asdict(dataclasses.replace(sample, rows=np.empty(0)))
    if sample.rows.dtype.kind not in "biuf":
        raise ValueError(f"A Checkpoint can't save a sample's rows of dtype "
                         f"{sample.rows.dtype}.")
    fields["rows"] = {"dtype": str(sample.rows.dtype), "shape": list(sample.rows.shape),
                      "values": sample.rows.ravel().tolist()}
    return fields


def _sample_from(fields: dict[str, object]) -> Sample:
    """A sample, from the JSON values `_sample_json` made of it."""
    rows = fields["rows"]
    fields["rows"] = np.array(rows["values"], dtype=rows["dtype"]).reshape(rows["shape"])
    return Sample(**fields)


# --- A table as JSON values, and back -------------------------------------------------------


def _table_json(table: pd.DataFrame) -> dict[str, object]:
    """A table as JSON values: its row and column labels, and each column with its dtype."""
    return {"index": _index_json(table.index), "labels": _index_json(table.columns),
            "columns": [_column_json(table.iloc[:, position])
                        for position in range(table.shape[1])]}


def _table_from(saved: dict[str, object]) -> pd.DataFrame:
    """A table, from the JSON values `_table_json` made of it."""
    index = _index_from(saved["index"])
    columns = {position: _column_from(column)
               for position, column in enumerate(saved["columns"])}
    table = pd.DataFrame(columns, index=pd.RangeIndex(len(index)))
    table.index = index
    table.columns = _index_from(saved["labels"])
    return table


def _index_json(index: pd.Index) -> dict[str, object]:
    """A table's row or column labels as JSON values: a range as its start, stop and step,
    and any other labels as a column, with a date index's frequency."""
    if isinstance(index, pd.MultiIndex):
        raise ValueError("A Checkpoint can't save a table with labels on more than one level.")
    if isinstance(index, pd.RangeIndex):
        return {"name": index.name, "range": [index.start, index.stop, index.step]}
    frequency = None
    if isinstance(index, pd.DatetimeIndex | pd.TimedeltaIndex):
        frequency = index.freqstr
    return {"name": index.name, "labels": _column_json(index.to_series()),
            "frequency": frequency}


def _index_from(saved: dict[str, object]) -> pd.Index:
    """A table's row or column labels, from the JSON values `_index_json` made of them."""
    if "range" in saved:
        start, stop, step = saved["range"]
        return pd.RangeIndex(start, stop, step, name=saved["name"])
    index = pd.Index(_column_from(saved["labels"]), name=saved["name"])
    if isinstance(index, pd.DatetimeIndex):
        return pd.DatetimeIndex(index, freq=saved["frequency"], name=saved["name"])
    if isinstance(index, pd.TimedeltaIndex):
        return pd.TimedeltaIndex(index, freq=saved["frequency"], name=saved["name"])
    return index


def _column_json(column: pd.Series) -> dict[str, object]:
    """One column as JSON values with its dtype. A category column is its categories and each
    row's code; a date or a time span is its count of the dtype's units, as numpy keeps it,
    with NaT as numpy's least whole number; a pandas type that may be missing is its values,
    None where missing."""
    dtype = column.dtype
    if isinstance(dtype, pd.CategoricalDtype):
        return {"dtype": "category", "ordered": bool(dtype.ordered),
                "categories": _column_json(dtype.categories.to_series()),
                "codes": column.array.codes.tolist()}
    if str(dtype) in SAVED_PANDAS_TYPES:
        return {"dtype": str(dtype), "values": _values_with_none(column)}
    if not isinstance(dtype, np.dtype) or dtype.kind not in "biufmMO":
        raise ValueError(f"A Checkpoint can't save the column {column.name!r} of dtype "
                         f"{dtype}.")
    if dtype.kind in "mM":
        return {"dtype": str(dtype), "values": column.to_numpy().view("int64").tolist()}
    return {"dtype": str(dtype), "values": column.to_numpy().tolist()}


def _column_from(saved: dict[str, object]) -> pd.Series:
    """One column, from the JSON values `_column_json` made of it."""
    if saved["dtype"] == "category":
        categories = pd.Index(_column_from(saved["categories"]))
        dtype = pd.CategoricalDtype(categories, ordered=saved["ordered"])
        return pd.Series(pd.Categorical.from_codes(saved["codes"], dtype=dtype))
    if saved["dtype"] in SAVED_PANDAS_TYPES:
        return pd.Series(pd.array(saved["values"], dtype=saved["dtype"]))
    dtype = np.dtype(saved["dtype"])
    if dtype.kind in "mM":
        return pd.Series(np.array(saved["values"], dtype="int64").view(dtype))
    if dtype.kind == "O":
        return pd.Series(saved["values"], dtype=object)
    return pd.Series(np.array(saved["values"], dtype=dtype))


def _values_with_none(column: pd.Series) -> list[object]:
    """A column's values as Python's, with None for pandas' missing value, which JSON can't
    hold."""
    return column.astype(object).where(column.notna(), None).tolist()
