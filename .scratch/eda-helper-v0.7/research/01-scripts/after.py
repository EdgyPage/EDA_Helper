"""What was asked of the runs after the results were seen: `python after.py <results folder>`.
Nothing here is a rule of the ticket's."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np

from cells import BREAKS, CHAINS, KINDS, RATIOS
from summary import (
    RIGHT_CURVE, cell_of, mean, proposed, rate, read_entries, reads_split,
)


def best_r(entry: dict) -> float:
    """The closest correlation with the truth of any ranked model, chosen by the truth."""
    return max(item["r"] or 0 for item in entry["each"].values())


def main() -> None:
    entries = read_entries(Path(sys.argv[1]))
    marked = cell_of(entries, (*CHAINS, *BREAKS))
    print("picks", Counter(entry["pick"].split(" ")[0] for entry in marked))
    for kind in ("numeric", "boolean"):
        found = [entry for entry in marked if entry["cell"]["target_type"] == kind]
        print(kind, "any ranked model right:", rate(found, lambda e: best_r(e) > RIGHT_CURVE),
              "best", mean([best_r(e) for e in found]), "pick",
              mean([e["fresh"]["r"] for e in found]))
        caught = np.array([100 * e["fresh"]["caught"] for e in found])
        print("  percent caught: median", np.median(caught).round(0), "lowest",
              np.sort(caught)[:5].round(0))
        for limit in (0.9, 0.95, 0.98):
            print("  pick above", limit, rate(found, lambda e, limit=limit:
                                              e["fresh"]["r"] > limit))
    print("\nLeads on lines, by Target type and errors")
    for wanted in ({"target_type": "boolean"}, {"target_type": "numeric"},
                   {"noise": "spreading"}):
        for entry in cell_of(entries, ("line",), **wanted)[:5]:
            print("  ", entry["truth"]["predictors"], [lead["segment"] for lead in
                                                      entry["leads"] or []][:3])
    planted = [entry for entry in entries if entry["cell"]["plan"] != "nothing"]
    for kind in ("numeric", "boolean"):
        found = [entry for entry in cell_of(planted, (*CHAINS, *BREAKS, *RATIOS, *KINDS))
                 if entry["cell"]["target_type"] == kind]
        print("a Lead, anything planted,", kind, rate(found, lambda e: bool(e["leads"])))
        inert = [entry for entry in found if any(
            item["change"].get("feature") == "splines"
            and item["columns"][0] not in entry["truth"]["predictors"]
            for item in entry["proposals"])]
        print("  a spline for a column nothing was planted in", len(inert), "of", len(found))
    print("\nWhat is kept across a split")
    kept = Counter()
    for entry in cell_of(entries, KINDS):
        for item in entry["interactions_kept"]:
            crosses = any(reads_split(entry, item[side]) for side in ("first", "second"))
            kept[item["operation"], crosses] += 1
    print(kept)
    bins = [sum(item["change"].get("feature") == "quantile bins" for item in e["proposals"])
            for e in cell_of(entries, ("nothing",))]
    print("bins proposed a Study, nothing planted:", mean(bins))
    print("spline Proposals, nothing planted, yes/no:", Counter(
        sum(item["change"].get("feature") == "splines" for item in e["proposals"])
        for e in cell_of(entries, ("nothing",), target_type="boolean")))
    print("queue spline", rate(cell_of(entries, ("queue",)),
                               lambda e: proposed(e, "splines", "busy_share")))
    seconds = {size: [sum(e["seconds"]) for e in entries if e["cell"]["rows"] == size]
               for size in (1200, 5000)}
    print("seconds a Study", {size: round(float(np.mean(v))) for size, v in seconds.items()})
    for plan in ("late jump", "two kinds of store", "a weekend in one kind of store"):
        print(plan, [(e["cell"]["target_type"][:4], e["cell"]["rows"], e["pick"],
                      round(100 * e["fresh"]["caught"]))
                     for e in entries if e["cell"]["plan"] == plan
                     and e["fresh"]["caught"] < 0.2])


if __name__ == "__main__":
    main()
