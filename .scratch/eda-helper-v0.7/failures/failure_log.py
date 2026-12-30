"""Add a measurement's tables to the failure log: `python failure_log.py <ticket> <raw results folder> <scripts folder>`.

The scripts folder is the ticket's own, whose `summary46.py` reads its raw results and gives each failure its place. Every table
with an answer key gets one row in `failure-log.csv`, right or wrong, so that rates can be read. Rows of the same ticket are
written again."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE / "failure-log.csv"
FIELDS = ("ticket", "plan", "seed", "target", "training_rows", "answer", "found", "outcome", "place", "lost", "possible",
          "caught", "points_short", "codex_caught")
TARGETS = {"number": "a number", "half": "a yes in 50%", "tenth": "a yes in 10%", "fiftieth": "a yes in 2%"}


def found_text(says: list) -> str:
    """What the served model says, a part at a time: its rows, then the columns it kept with their shapes."""
    parts = []
    for part in says:
        kept = []
        for name in [*part["kept"], *part["groups"]]:
            shape = part["shapes"].get(name, "")
            kept.append(f"{name} (bent)" if shape and shape != "['line 1', ()]" else name)
        parts.append(f"{' and '.join(part['path']) or 'every row'}: {', '.join(kept) or 'nothing'}")
    return " | ".join(parts)


def row_of(ticket: str, table, summary) -> dict[str, object]:
    job, got = table.got_job, table.got
    planted = table.plan != "nothing" and table.plan not in summary.hard.LOOKALIKES
    row = {"ticket": ticket, "plan": table.plan, "seed": f"{job['first']}/{job['number']}", "target": TARGETS[job["kind"]],
           "training_rows": job["rows"], "found": found_text(got["says"])}
    if not planted:
        more = bool(got["found"][0])
        return row | {"answer": "nothing" if table.plan == "nothing" else "a line, and nothing more",
                      "outcome": "false find" if more else "right", "place": "found what isn't there" if more else ""}
    place = table.place()
    lost = [f"{s['says'] if s['kind'] == 'relation' else 'its Segments'}: {s['stage']}" for s in got["stages"] if s["stage"] != "kept"]
    outcome = "right" if place is None else "too hard" if place == "too hard" else "failed"
    return row | {"answer": got["truth"]["says"], "outcome": outcome, "place": place if outcome == "failed" else "",
                  "lost": "; ".join(lost) if outcome == "failed" else "", "possible": f"{table.fresh['truth']:.1f}",
                  "caught": f"{table.fresh[summary.OURS]:.1f}", "points_short": f"{table.short:.1f}",
                  "codex_caught": f"{table.fresh['codex']:.1f}"}


def main() -> None:
    ticket, raw, scripts = sys.argv[1:]
    sys.path.insert(0, scripts)
    import json

    import summary46 as summary

    rows = []
    for path in sorted(Path(raw).glob("*.json")):
        table = summary.T(path)
        table.got_job = json.loads(path.read_text(encoding="utf-8"))["job"]
        rows.append(row_of(ticket, table, summary))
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
