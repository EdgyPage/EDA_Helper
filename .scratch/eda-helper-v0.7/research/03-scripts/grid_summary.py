"""The procedure beside the naive grid, Study by Study: `python grid_summary.py <results folder>`."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adversarial_kinds import kind_of  # noqa: E402
from summary import judged, mean_of, wilson  # noqa: E402

MARGIN = -0.5


def interval(values: list[float]) -> tuple[float, float, float]:
    v = np.array(values, float)
    again = v[np.random.default_rng(0).integers(0, len(v), (4000, len(v)))].mean(1)
    return float(v.mean()), *(float(q) for q in np.quantile(again, [0.025, 0.975]))


def verdict(low: float, high: float) -> str:
    if low > 0:
        return "**exceeds**"
    if low > MARGIN:
        return "**matches**"
    return "worse" if high < MARGIN else "not decided"


def main() -> None:
    rows = []
    for path in sorted(Path(sys.argv[1]).glob("*.json")):
        held = json.loads(path.read_text(encoding="utf-8"))
        job, result = held["job"], held["result"]
        rows.append({"job": job, "kind": kind_of(job["plan"]), "size": job.get("rows", 5000),
                     "share": job.get("share", 0.2), "raw": result,
                     **{name: judged(result[name], job["plan"]) for name in ("chosen", "grid")}})
    planted = [r for r in rows if r["job"]["plan"] != "nothing"]
    usual = [r for r in planted if r["size"] == 5000 and r["share"] == 0.2]
    marked = [r for r in usual if r["job"]["plan"] not in ("line", "queue")]
    groups = [("**18 plans, 5,000 rows, 20%**", marked), ("Everything planted", planted)]
    groups += [(f"{kind}", [r for r in usual if r["kind"] == kind])
               for kind in ("line", "curve", "bend", "jump", "bend and jump")]
    groups += [(name, [r for r in marked if r["job"]["target_type"] == t])
               for name, t in (("number", "numeric"), ("yes/no", "boolean"))]
    groups += [(f"{size:,} rows, {100 * share:.0f}%", [r for r in planted if r["size"] == size and r["share"] == share
                                                       and r["job"]["plan"] not in ("line", "queue")])
               for size, share in ((1200, 0.2), (5000, 0.05), (5000, 0.5))]
    print("## Percent caught on fresh rows, of 100 for the true function\n\n| Studies | n | Procedure | Grid | Difference | | Median difference | Better, worse by over 0.5 |\n|" + "---|" * 8)
    for name, some in groups:
        if some:
            mine, its = ([r[one]["caught"] for r in some] for one in ("chosen", "grid"))
            gap = np.subtract(mine, its)
            middle, low, high = interval(gap)
            print(f"| {name} | {len(some)} | {mean_of(mine)} | {mean_of(its)} | {middle:+.2f} ({low:+.2f} to {high:+.2f}) |"
                  f" {verdict(low, high)} | {np.median(gap):+.2f} | {sum(gap > 0.5)}, {sum(gap < -0.5)} |")
    print("\n## Rates beside the grid's\n\n| Rate | Studies | Procedure | Grid | Difference, points | |\n|" + "---|" * 6)
    for scope, some in (("18 plans", marked), ("everything planted", planted)):
        for title, field in (("Right curve, whole", "whole"), ("Right curve, own column", "own"),
                             ("Right number of breaks", "count"), ("Placed within 8", "placed"), ("Right kind", "kind"),
                             ("Takeoff within 10", "takeoff"), ("Every takeoff, no more", "takeoffs_all"),
                             ("None where none", "no_takeoff")):
            both = [(r["chosen"][field], r["grid"][field]) for r in some if field in r["chosen"] and field in r["grid"]]
            if both:
                middle, low, high = interval([100.0 * a - 100.0 * b for a, b in both])
                print(f"| {title} | {scope} | {wilson([a for a, _ in both])} | {wilson([b for _, b in both])} |"
                      f" {middle:+.1f} ({low:+.1f} to {high:+.1f}) | {verdict(low, high)} |")
    print("\n## Something found where nothing is planted\n\n| Target | Procedure | Grid, with the same gate | Grid, by the criterion alone |\n|---|---|---|---|")
    for name, kinds in (("number", ("numeric",)), ("yes/no", ("boolean",)), ("both", ("numeric", "boolean"))):
        none = [r for r in rows if r["job"]["plan"] == "nothing" and r["job"]["target_type"] in kinds]
        print(f"| {name} |", " | ".join([wilson([r["chosen"]["any"] for r in none]), wilson([r["grid"]["any"] for r in none]),
                                          wilson([r["raw"]["grid"]["ungated"] for r in none])]), "|")
    print("\n## Search, a table of Predictors\n\n| Studies | Seconds, procedure | Seconds, grid | Times less | Fits and passes, procedure | Fits, grid | Passes, grid |\n|" + "---|" * 7)
    for name, some in (("nothing planted", [r for r in rows if r["job"]["plan"] == "nothing"]), *groups):
        if some:
            f = lambda one, *keys: np.mean([sum(r["raw"][one][k] for k in keys) for r in some])
            a, b = f("chosen", "seconds"), f("grid", "seconds")
            print(f"| {name} | {a:.2f} | {b:.1f} | {b / a:.0f} | {f('chosen', 'fits', 'passes'):.0f} | {f('grid', 'fits'):,.0f} | {f('grid', 'passes'):,.0f} |")


if __name__ == "__main__":
    main()
