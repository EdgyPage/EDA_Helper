"""Add a measurement's tables to the failure log:

    python failure_log.py <ticket> <raw results folder> <scripts folder>

The scripts folder is the ticket's own, whose `summary46.py` reads its raw results and gives
each failure its place. Every table with an answer key gets one row in `failure-log.csv`, right
or wrong, so that rates can be read. Rows of the same ticket are written again."""

from __future__ import annotations

import csv
import importlib
import json
import sys
from pathlib import Path

LOG = Path(__file__).resolve().parent / "failure-log.csv"
FIELDS = ("ticket", "plan", "seed", "target", "training_rows", "answer", "found", "outcome",
          "place", "lost", "possible", "caught", "points_short", "codex_caught", "search")
TARGETS = {"number": "a number", "half": "a yes in 50%", "tenth": "a yes in 10%",
           "fiftieth": "a yes in 2%"}


def found_text(says: list) -> str:
    """What the served model says, a part at a time: its rows, then the columns it kept."""
    parts = []
    for part in says:
        kept = []
        for name in [*part["kept"], *part["groups"]]:
            shape = part["shapes"].get(name, "")
            kept.append(f"{name} (bent)" if shape and shape != "['line 1', ()]" else name)
        rows = " and ".join(part["path"]) or "every row"
        parts.append(f"{rows}: {', '.join(kept) or 'nothing'}")
    return " | ".join(parts)


def relation_text(stage: dict) -> str:
    """A planted relation, or the Segments, with how far it came."""
    says = stage["says"] if stage["kind"] == "relation" else "its Segments"
    return f"{says}: {stage['stage']}"


def row_of(ticket: str, job: dict, table: object, summary: object) -> dict[str, object]:
    """The log's row of one table."""
    got = table.got
    row = {"ticket": ticket, "plan": table.plan, "seed": f"{job['first']}/{job['number']}",
           "target": TARGETS[job["kind"]], "training_rows": job["rows"],
           "found": found_text(got["says"])}
    if table.plan == "nothing" or table.plan in summary.hard.LOOKALIKES:
        answer = "nothing" if table.plan == "nothing" else "a line, and nothing more"
        if got["found"][0]:
            return row | {"answer": answer, "outcome": "false find",
                          "place": "found what isn't there"}
        return row | {"answer": answer, "outcome": "right"}
    place = table.place()
    row |= {"answer": got["truth"]["says"], "outcome": "failed",
            "possible": f"{table.fresh['truth']:.1f}",
            "caught": f"{table.fresh[summary.OURS]:.1f}", "points_short": f"{table.short:.1f}",
            "codex_caught": f"{table.fresh['codex']:.1f}"}
    if place is None or place == "too hard":
        return row | {"outcome": place or "right"}
    lost = [relation_text(stage) for stage in got["stages"] if stage["stage"] != "kept"]
    return row | {"place": place, "lost": "; ".join(lost)}


def main() -> None:
    """Write the ticket's rows after those of the others."""
    ticket, raw, scripts = sys.argv[1:]
    sys.path.insert(0, scripts)
    summary = importlib.import_module("summary46")
    rows = []
    for path in sorted(Path(raw).glob("*.json")):
        job = json.loads(path.read_text(encoding="utf-8"))["job"]
        rows.append(row_of(ticket, job, summary.T(path), summary))
    held = []
    if LOG.exists():
        with LOG.open(encoding="utf-8", newline="") as file:
            held = [row for row in csv.DictReader(file) if row["ticket"] != ticket]
    with LOG.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, FIELDS, restval="", lineterminator="\n")
        writer.writeheader()
        writer.writerows([*held, *rows])
    print(len(rows), "tables of ticket", ticket)


if __name__ == "__main__":
    main()
