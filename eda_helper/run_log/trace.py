"""The trace, `trace.json` in the Data packet: which step made each packet file, and what each
step was given, back to the Raw data."""

from __future__ import annotations

import json
from pathlib import Path

from ..refusals import refuse
from ..run_file import hash_of_file

TRACE_FILE = "trace.json"
# The trace's step for what no Workflow step made: the Report's own work.
REPORT_STEP = "report"


def write_trace(packet: Path, *, raw_data: dict[str, dict[str, object]],
                steps: dict[str, dict[str, list[str]]], made_by: dict[str, str]) -> None:
    """Write `trace.json` to `packet`, once its other files are final: `raw_data`, each Raw data
    file's size and hash as prepare read it last; `steps`, what each step was `given`, which can
    be more than it used: the steps before it, the Run file and the run's data, and what each
    Clean dataset or Derived set was made from; and `files`, each packet file's hash and the
    step that made it, by `made_by`, or the Report."""
    files = {path.relative_to(packet).as_posix(): {
                 "sha256": hash_of_file(path),
                 "step": made_by.get(path.relative_to(packet).as_posix(), REPORT_STEP)}
             for path in sorted(packet.rglob("*")) if path.is_file()}
    (packet / TRACE_FILE).write_text(
        json.dumps({"raw_data": raw_data, "steps": steps, "files": files},
                   ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def follow_file(packet: Path, name: str) -> list[str]:
    """What the file `name` of `packet`, such as "table/run-plan.csv", came from, nearest first:
    the step that made it, then what that step was given and what each of those came from: the
    steps before it, items of the Study and Raw data files."""
    trace_file = packet / TRACE_FILE
    if not trace_file.is_file():
        refuse(f"This Data packet has no {TRACE_FILE}, so {name} can't be followed. Call "
               "run.go() to the end of the run, which writes it.")
    trace = json.loads(trace_file.read_text(encoding="utf-8"))
    if name not in trace["files"]:
        refuse(f'{TRACE_FILE} lists no file "{name}". Give its path in the Data packet, such '
               'as "table/run-plan.csv".')
    trail = []
    to_follow = [trace["files"][name]["step"]]
    while to_follow:
        found = to_follow.pop(0)
        if found not in trail:
            trail.append(found)
            # A step's list of what it was given ends with the step just before it.
            to_follow += reversed(trace["steps"].get(found, {}).get("given", []))
    return trail
