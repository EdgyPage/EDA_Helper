"""Score the runs by the ticket's rules: `python summary.py <results folder>`. Written before
the main run."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np

from cells import BREAKS, CHAINS, KINDS, RATIOS

RIGHT_CURVE = 0.98
NEAR_A_BREAK = 8.0
STEPS = {1: CHAINS[:3], 2: CHAINS[3:6], 3: CHAINS[6:]}
BREAK_COUNTS = {1: ("one bend", "late bend", "one jump", "late jump"),
                2: ("two bends", "two jumps", "bend and jump"),
                3: ("three bends", "three jumps")}


# --- One Study's scores -----------------------------------------------------------------------


def reads_split(entry: dict, name: str) -> bool:
    """Whether a column is, or is made from, one the plan's split reads: the store, but not its
    size, or the date."""
    plan = entry["cell"]["plan"]
    if name.startswith("order_date"):
        return "weekend" in plan or "day" in plan
    return "store" in plan and name in ("store", "store_count", "store_frequency")


def proposed(entry: dict, kind: str, column: str | None = None) -> bool:
    """Whether a Proposal of the feature `kind` stands, for `column` where one is named."""
    return any(item["change"].get("feature") == kind
               and (column is None or item["columns"] == [column])
               for item in entry["proposals"])


def right_curve(entry: dict) -> bool:
    return entry["fresh"]["r"] is not None and entry["fresh"]["r"] > RIGHT_CURVE


def right_own_curve(entry: dict) -> bool:
    return (entry["curve"]["r"] or 0) > RIGHT_CURVE


def shape_said(entry: dict) -> str:
    """The kind of shape today's output comes to, in its own few words."""
    pair = set(entry["truth"]["predictors"])
    if entry["truth"]["shape"] == "ratio" and kept_ratio(entry):
        return "ratio"
    if any(proposed(entry, "splines", name) for name in pair):
        return "not straight"
    return "line" if entry["picked"] else "none"


def kept_ratio(entry: dict) -> bool:
    return any(item["operation"] == "ratio" and is_the_pair(entry, item)
               for item in entry["interactions_kept"])


def is_the_pair(entry: dict, item: dict) -> bool:
    return {item["first"], item["second"]} == set(entry["truth"]["predictors"][-2:])


def kept_pair(entry: dict) -> bool:
    return any(is_the_pair(entry, item) for item in entry["interactions_kept"])


def noticed_split(entry: dict) -> bool:
    """Whether an interaction is kept between the split's column and a Segment's top one."""
    tops = {name for segment in entry["truth"]["segments"] for name in segment["predictors"]}
    if not tops:
        tops = {"order_volume", "back_orders", "staff_hours"}
    for item in entry["interactions_kept"]:
        names = [item["first"], item["second"]]
        if tops & set(names) and any(reads_split(entry, name) for name in names):
            return True
    return False


def has_lead(entry: dict) -> bool:
    return bool(entry["leads"])


def something_found(entry: dict) -> bool:
    """The headline of an invented find, for a Study with nothing planted."""
    return (entry["picked"] or bool(entry["interactions_kept"]) or proposed(entry, "splines")
            or has_lead(entry))


def alarmed(entry: dict) -> bool:
    """A line called something else: a spline, or an interaction kept."""
    return proposed(entry, "splines") or bool(entry["interactions_kept"])


def tree_matches(entry: dict) -> bool:
    """Whether the shallow tree's splits on the planted column are as many as the breaks, each
    near one."""
    true = sorted(item["percentile"] for item in entry["truth"]["breaks"])
    seen = sorted(item["percentile"] for item in entry["tree_splits"])
    return len(true) == len(seen) and all(
        abs(a - b) <= NEAR_A_BREAK for a, b in zip(true, seen, strict=True))


# --- Counts, means and tables ---------------------------------------------------------------


def wilson(count: int, of: int) -> str:
    """`count` of `of`, its percentage and 95% Wilson interval."""
    if not of:
        return "-"
    z, p = 1.96, count / of
    centre = (p + z * z / 2 / of) / (1 + z * z / of)
    reach = z * np.sqrt(p * (1 - p) / of + z * z / 4 / of ** 2) / (1 + z * z / of)
    low, high = max(centre - reach, 0), min(centre + reach, 1)
    return f"{count}/{of}, {100 * p:.0f}% ({100 * low:.0f} to {100 * high:.0f})"


def rate(entries: list[dict], test: Callable[[dict], bool]) -> str:
    return wilson(sum(bool(test(entry)) for entry in entries), len(entries))


def mean(values: list[float], digits: int = 2) -> str:
    """The mean with its 95% bootstrap interval over Studies."""
    if not values:
        return "-"
    values = np.array(values, dtype=float)
    drawn = np.random.default_rng(0).integers(0, len(values), (4000, len(values)))
    low, high = np.quantile(values[drawn].mean(axis=1), [0.025, 0.975])
    return f"{values.mean():.{digits}f} ({low:.{digits}f} to {high:.{digits}f})"


def curve_row(name: str, entries: list[dict]) -> str:
    """A group's picks, correlation, share caught, right curves and what was said."""
    caught = [100 * entry["fresh"]["caught"] for entry in entries]
    probed = [entry for entry in entries if "curve" in entry]
    own = rate(probed, right_own_curve)
    said = {}
    for entry in entries:
        said[shape_said(entry)] = said.get(shape_said(entry), 0) + 1
    return (f"| {name} | {rate(entries, lambda entry: entry['picked'])} | "
            f"{mean([entry['fresh']['r'] for entry in entries])} | {mean(caught, 0)} | "
            f"{rate(entries, right_curve)} | {own} | "
            f"{', '.join(f'{key} {count}' for key, count in sorted(said.items()))} |")


CURVE_HEAD = ("| Planted | A model picked | Correlation | Percent caught | Right curve | "
              "Right in its own column | Said |\n|---|---|---|---|---|---|---|")


def cell_of(entries: list[dict], plans: tuple[str, ...], **wanted: object) -> list[dict]:
    """The Studies of `plans` at the usual cell but for `wanted`; None there takes any."""
    usual = {"share": 0.2, "rows": 5000, "noise": "normal", "yes_share": 0.5,
             "rows_a_unit": 1, "background": 0.0} | wanted
    return [entry for entry in entries if entry["cell"]["plan"] in plans and all(
        value is None or entry["cell"][key] == value for key, value in usual.items())]


def print_curves(entries: list[dict], **wanted: object) -> None:
    """The curve table of one cell, by group and Target type."""
    groups = {f"{count} step{'s' * (count > 1)}": plans for count, plans in STEPS.items()}
    groups |= {f"{count} break{'s' * (count > 1)}": plans
               for count, plans in BREAK_COUNTS.items()}
    groups |= {"every chain": CHAINS, "every break plan": BREAKS, "line": ("line",),
               "queue": ("queue",), "limit by site": ("limit by site",), "ratios": RATIOS}
    print(CURVE_HEAD)
    for name, plans in groups.items():
        for kind in ("numeric", "boolean", None):
            found = cell_of(entries, plans, target_type=kind, **wanted)
            if found:
                print(curve_row(f"{name}, {kind or 'both'}", found))


def print_invented(entries: list[dict]) -> None:
    """What is found where nothing is planted, and each part of it."""
    print("| Cell | Something found | A model picked | Interaction kept | Spline | Lead | "
          "Bins proposed |\n|---|---|---|---|---|---|---|")
    cells = {"number": {"target_type": "numeric"}, "yes/no": {"target_type": "boolean"},
             "both": {}, "yes 10%": {"yes_share": 0.1}, "4 rows a Unit": {"rows_a_unit": 4},
             "number, 1,200": {"rows": 1200, "target_type": "numeric"},
             "yes/no, 1,200": {"rows": 1200, "target_type": "boolean"}}
    for name, wanted in cells.items():
        found = cell_of(entries, ("nothing",), **wanted)
        tests = (something_found, lambda entry: entry["picked"],
                 lambda entry: bool(entry["interactions_kept"]),
                 lambda entry: proposed(entry, "splines"), has_lead,
                 lambda entry: proposed(entry, "quantile bins"))
        print(f"| {name} | {' | '.join(rate(found, test) for test in tests)} |")


def print_alarms(entries: list[dict]) -> None:
    """Lines, and the traps that are lines: what calls them something else."""
    print("| Planted | Called something else | Spline | Interaction kept | Lead | "
          "Bins for its column |\n|---|---|---|---|---|---|")
    cells = [("line", {"target_type": "numeric"}), ("line", {"target_type": "boolean"}),
             ("line", {"noise": "skewed"}), ("line", {"noise": "spreading"}),
             ("line", {"yes_share": 0.1}), ("bend faked by averaging", {}),
             ("one kind of store", {}), ("store levels", {}), ("same every day", {})]
    for plan, wanted in cells:
        found = cell_of(entries, (plan,), **wanted)
        tests = (alarmed, lambda entry: proposed(entry, "splines"),
                 lambda entry: bool(entry["interactions_kept"]), has_lead,
                 lambda entry: proposed(entry, "quantile bins",
                                        entry["truth"]["predictors"][0]))
        name = f"{plan} {', '.join(map(str, wanted.values()))}"
        print(f"| {name} | {' | '.join(rate(found, test) for test in tests)} |")


def print_kinds(entries: list[dict]) -> None:
    """The kinds of store and the weekends."""
    print("| Planted | A model picked | Correlation | Percent caught | Right curve | "
          "Split noticed | A Lead names it |\n|---|---|---|---|---|---|---|")
    for plan in (*KINDS, "a ratio with a bend in one kind of store"):
        for size in (5000, 1200):
            found = cell_of(entries, (plan,), rows=size)
            if not found:
                continue
            caught = [100 * entry["fresh"]["caught"] for entry in found]
            print(f"| {plan}, {size} | {rate(found, lambda entry: entry['picked'])} | "
                  f"{mean([entry['fresh']['r'] for entry in found])} | {mean(caught, 0)} | "
                  f"{rate(found, right_curve)} | {rate(found, noticed_split)} | "
                  f"{rate(found, lead_names_split)} |")


def lead_names_split(entry: dict) -> bool:
    """Whether a Lead's rule reads the split's column: its first word is the column."""
    parts = []
    for lead in entry["leads"] or []:
        parts += lead["segment"].replace(" and ", ", ").split(", ")
    return any(reads_split(entry, part.split(" ")[0]) for part in parts if part)


def print_ratios(entries: list[dict]) -> None:
    """Whether the planted ratio is kept."""
    print("| Planted | Ratio kept | Anything kept on the pair |\n|---|---|---|")
    for plan in (*RATIOS, None):
        for size in (5000, 1200):
            found = cell_of(entries, RATIOS if plan is None else (plan,), rows=size)
            print(f"| {plan or 'every ratio'}, {size} | {rate(found, kept_ratio)} | "
                  f"{rate(found, kept_pair)} |")


def read_entries(folder: Path) -> list[dict]:
    """Every Study's figures, saying which failed."""
    entries, failed = [], []
    for file in sorted(folder.glob("worker-*.jsonl")):
        for line in file.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            (failed if "failed" in entry else entries).append(entry)
    # A Study that failed through the script's own fault was run again, on the same seed.
    done = [[entry["cell"], entry["number"]] for entry in entries]
    failed = [entry for entry in failed if [entry["cell"], entry["number"]] not in done]
    print(len(entries), "Studies,", len(failed), "failed")
    for entry in failed:
        print("  failed:", entry["cell"], entry["number"], entry["failed"][:200])
    return entries


def main() -> None:
    entries = read_entries(Path(sys.argv[1]))
    print("\n## Marked cell: 5,000 rows, 20%")
    print_curves(entries)
    print("\n### By plan")
    print(CURVE_HEAD)
    for plan in (*CHAINS, *BREAKS, *RATIOS):
        print(curve_row(plan, cell_of(entries, (plan,))))
    print("\n### The shallow tree's splits as if they were breaks")
    for count, plans in BREAK_COUNTS.items():
        print(count, rate(cell_of(entries, plans), tree_matches))
    print("line, 0 splits", rate(cell_of(entries, ("line",)), tree_matches))
    print("\n## Nothing planted")
    print_invented(entries)
    print("\n## Lines")
    print_alarms(entries)
    print("\n## Kinds")
    print_kinds(entries)
    print("\n## Ratios")
    print_ratios(entries)
    print_other_cells(entries)


def print_other_cells(entries: list[dict]) -> None:
    """The cells D23 does not mark: rare yeses, Units of several rows, other signals, sizes."""
    print("\n## Harder and easier cells")
    print(CURVE_HEAD)
    for plan in ("line", "one bend", "one jump"):
        found = cell_of(entries, (plan,), yes_share=0.1)
        print(curve_row(f"{plan}, yes 10%", found))
    print(curve_row("one bend, 4 rows a Unit", cell_of(entries, ("one bend",), rows_a_unit=4)))
    print(curve_row("one bend or jump, background 10%",
                    cell_of(entries, ("one bend", "one jump"), background=0.1)))
    for share in (0.05, 0.2, 0.5):
        for size in (5000, 1200):
            for name, plans in (("chains", CHAINS), ("breaks", BREAKS), ("line", ("line",))):
                found = cell_of(entries, plans, share=share, rows=size)
                if found:
                    print(curve_row(f"{name}, {share:.0%}, {size}", found))


if __name__ == "__main__":
    main()
