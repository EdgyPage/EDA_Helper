"""The main run of ticket 03, on seeds that start with 303.

    python cells.py <results folder> <processes> [first seed number, 303] [share of the counts, 1]
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure import ROOT, measured  # noqa: E402

sys.path.insert(0, str(ROOT))
from tools.side_by_side import run_side_by_side  # noqa: E402

TYPES = ("numeric", "boolean")
CHAINS = ("log", "inverse", "square", "inverse, root", "log, hinge", "hinge, root",
          "exp, inverse, square", "exp, inverse, hinge", "inverse, hinge, root")
BREAKS = ("one bend", "late bend", "two bends", "three bends", "one jump", "late jump",
          "two jumps", "three jumps", "bend and jump")
CHOSEN = {"chosen": {}}
LIMITS = CHOSEN | {"most 50": {"most_breaks": 50}, "most 3": {"most_breaks": 3},
                   "most 2": {"most_breaks": 2}}
COUNTED = CHOSEN | {"most 3": {"most_breaks": 3}, "most 2": {"most_breaks": 2},
                    "criterion": {"counting": "criterion"}}
UNITS = CHOSEN | {"units ignored": {"ignore_units": True}}
EVERYTHING = CHOSEN | {"everything": {"everything": True}}


def cells() -> dict[str, tuple[int, dict]]:
    """Each cell by name: its number of Studies, and its job."""
    found: dict[str, tuple[int, dict]] = {}

    def add(block: str, plans, count: int, rules=CHOSEN, types=TYPES, **job) -> None:
        for plan in plans:
            for kind in types:
                found[f"{block}={plan}={kind}"] = (count, {
                    "plan": plan, "target_type": kind, "rules": rules} | job)

    add("mark", (*CHAINS, *BREAKS), 20, COUNTED)
    add("mark", ("nothing",), 300)
    add("mark", ("line",), 100)
    add("mark", ("queue",), 20)
    add("everything", (*CHAINS, *BREAKS, "queue", "line"), 2, EVERYTHING)
    # False finds elsewhere.
    add("yes10", ("nothing",), 300, types=TYPES[1:], yes_share=0.1)
    add("units4", ("nothing",), 200, UNITS, rows_a_unit=4)
    add("skewed", ("nothing",), 300, types=TYPES[:1], noise="skewed")
    for noise in ("skewed", "spreading"):
        add(noise, ("line",), 100, types=TYPES[:1], noise=noise)
    add("yes10", ("line",), 100, types=TYPES[1:], yes_share=0.1)
    add("units4", ("line",), 100, UNITS, rows_a_unit=4)
    add("other", ("bend faked by averaging", "store levels", "one kind of store"), 50)
    add("nodays", ("bend faked by averaging",), 20, drop=["days_averaged"])
    add("small", ("nothing", "line"), 100, rows=1200)
    # The same shapes in harder tables.
    shapes = ("log", "one bend", "two bends", "one jump", "three jumps", "bend and jump")
    for noise in ("skewed", "spreading"):
        add(noise, shapes, 10, types=TYPES[:1], noise=noise)
    add("units4", shapes, 10, UNITS, rows_a_unit=4)
    add("yes10", shapes, 10, types=TYPES[1:], yes_share=0.1)
    add("background", shapes, 10, background=0.1)
    add("small", (*CHAINS, *BREAKS), 10, rows=1200)
    for share in (0.05, 0.5):
        for rows in (5000, 1200):
            add(f"share{int(100 * share)}rows{rows}", (*CHAINS, *BREAKS), 5, share=share, rows=rows)
    # The limit, a curve no scale draws, less of the range, a ratio, and a limit by site.
    add("limit", ("eight bends", "wave"), 10, LIMITS)
    for below in (0.6, 0.8):
        add(f"below{int(100 * below)}", ("queue", "one bend"), 10, below=below)
    add("ratio", ("ratio", "ratio with a bend"), 20, ratio=True)
    add("relative", ("limit by site",), 10, relative=True)
    add("raw", ("limit by site",), 10)
    # Cost, by rows and by Predictors.
    costly = ("nothing", "one bend", "log", "three bends")
    for rows in (1250, 2500, 5000, 10000):
        add(f"rows{rows}", costly, 5, rows=rows, memory=True)
    for more in (0, 15, 45):
        add(f"more{more}", costly, 5, more=more, memory=True)
    add("more45many", ("nothing",), 60, more=45)
    return found


def jobs(first: int, share: float = 1.0) -> dict[str, dict]:
    listed = {}
    for i, (name, (count, job)) in enumerate(cells().items()):
        for number in range(max(int(count * share), 1)):
            listed[f"{i:03d}-{number:03d}"] = job | {"cell": name, "first": first, "number": number}
    # Mixed, so that a run stopped early holds a share of each cell.
    return dict(sorted(listed.items(), key=lambda item: (item[1]["number"], item[0])))


if __name__ == "__main__":
    folder, processes = Path(sys.argv[1]), int(sys.argv[2])
    first = int(sys.argv[3]) if len(sys.argv) > 3 else 303
    share = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
    listed = jobs(first, share)
    print(len(listed), "Studies", flush=True)
    run_side_by_side(listed, measured, folder, processes=processes, jobs_a_process=100)
