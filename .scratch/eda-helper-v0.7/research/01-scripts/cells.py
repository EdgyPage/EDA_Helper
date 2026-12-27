"""Write the main run's list of Studies: `python cells.py <cells file>`. Those D23 marks come
first, then the smaller tables, then the other signals, each block in a mixed order, so that a
run stopped early has lost only the last."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

USUAL = {"share": 0.2, "rows": 5000, "target_type": "numeric", "noise": "normal",
         "yes_share": 0.5, "rows_a_unit": 1, "background": 0.0}
TYPES = ("numeric", "boolean")
CHAINS = ("log", "inverse", "square", "inverse, root", "log, hinge", "hinge, root",
          "exp, inverse, square", "exp, inverse, hinge", "inverse, hinge, root")
BREAKS = ("one bend", "late bend", "two bends", "three bends", "one jump", "late jump",
          "two jumps", "three jumps", "bend and jump")
RATIOS = ("ratio", "ratio with zeros", "ratio with tiny values", "ratio with negatives",
          "ratio with a bend")
KINDS = ("one kind of store", "store levels", "two kinds of store", "three kinds of store",
         "two close kinds of store", "same every day", "another weekend",
         "a weekend in one kind of store")


def studies(plans: tuple[str, ...], count: int, types: tuple[str, ...] = TYPES,
            **changed: object) -> list[list[object]]:
    """`count` Studies of each plan for each Target type, at the usual cell but `changed`."""
    return [[USUAL | changed | {"plan": plan, "target_type": kind}, number]
            for plan in plans for kind in types for number in range(count)]


MARKED = [
    *studies(("nothing",), 50), *studies(("line",), 15), *studies(CHAINS, 5),
    *studies(BREAKS, 5), *studies(("queue", "limit by site"), 6),
    *studies(("line",), 15, ("numeric",), noise="skewed"),
    *studies(("line",), 15, ("numeric",), noise="spreading"),
    *studies(("bend faked by averaging",), 8), *studies(RATIOS, 4), *studies(KINDS, 5),
    *studies(("a ratio with a bend in one kind of store",), 5),
    *studies(("nothing",), 30, ("boolean",), yes_share=0.1),
    *studies(("line", "one bend", "one jump"), 10, ("boolean",), yes_share=0.1),
    *studies(("nothing",), 12, rows_a_unit=4), *studies(("one bend",), 6, rows_a_unit=4),
    *studies(("one bend", "one jump"), 3, background=0.1),
]
SMALLER = [
    *studies(("nothing",), 30, rows=1200), *studies(("line",), 10, rows=1200),
    *studies((*CHAINS, *BREAKS), 2, rows=1200), *studies(RATIOS, 2, rows=1200),
    *studies(("two kinds of store", "another weekend", "a weekend in one kind of store"), 4,
             rows=1200),
]
OTHER_SIGNALS = []
for signal in (0.05, 0.5):
    for size in (5000, 1200):
        OTHER_SIGNALS += studies((*CHAINS, *BREAKS), 1, share=signal, rows=size)
        OTHER_SIGNALS += studies(("line",), 5, share=signal, rows=size)


def main() -> None:
    """Write the three blocks, each mixed by its own fixed seed."""
    listed = []
    for block in (MARKED, SMALLER, OTHER_SIGNALS):
        listed += random.Random(1).sample(block, len(block))
        print(len(block), "Studies")
    Path(sys.argv[1]).write_text(json.dumps(listed), encoding="utf-8")


if __name__ == "__main__":
    main()
