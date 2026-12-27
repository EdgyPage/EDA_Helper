"""The tables of ticket 03, by the rules its Comment sets: `python summary.py <results folder>`."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cells import BREAKS, CHAINS  # noqa: E402

PLANTED = (*CHAINS, *BREAKS)


def wilson(hits: list) -> str:
    n = len(hits)
    if not n:
        return "-"
    p, z = np.mean(hits), 1.96
    middle, half = (p + z * z / 2 / n), z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n)
    low, high = ((middle + s * half) / (1 + z * z / n) for s in (-1, 1))
    return f"{sum(hits)}/{n}, {100 * p:.0f}% ({100 * max(low, 0):.0f} to {100 * high:.0f})"


def mean_of(values: list, digits: int = 1) -> str:
    v = np.array(values, float)
    if not len(v):
        return "-"
    again = v[np.random.default_rng(0).integers(0, len(v), (2000, len(v)))].mean(1)
    low, high = np.quantile(again, [0.025, 0.975])
    return f"{v.mean():.{digits}f} ({low:.{digits}f} to {high:.{digits}f})"


def judged(r: dict, plan: str) -> dict:
    """One Study's marks. A ratio's own shape is a line, or a bend where it bends. A break past the
    values seen isn't expected, and a limit by site is one break on the scale of the sites' peaks."""
    r = r | {"shape": {"ratio": "line", "ratio with a bend": "bend"}.get(plan, r["shape"])}
    r["true_breaks"] = [b for b in r["true_breaks"] if b[2] < 99.5]
    if plan == "limit by site":
        r["true_breaks"] = r["true_breaks"][:1]
    says, planted = r["says"], r["planted"]
    found = {k: s for k, s in says.items() if s["kind"] != "none"}
    j = {"any": bool(found), "seconds": r["seconds"],
         "beside": any(k not in planted for k in found),
         "takeoff_beside": any(s["takeoffs"] for k, s in says.items() if k not in planted)}
    if not planted:
        return j
    s = says[planted[0]]
    want, got = sorted(b[2] for b in r["true_breaks"]), [b[2] for b in s["breaks"]]
    j |= {"whole": r["whole"] > 0.98, "whole_r": r["whole"], "caught": r["caught"],
          "count": len(got) == len(want), "got": len(got), "want": len(want),
          "placed": len(got) == len(want) and all(abs(a - b) <= 8 for a, b in zip(got, want)),
          "kind": s["kind"] == r["shape"], "named": s["kind"], "open": bool(s["possible"]),
          "kind_or_open": s["kind"] == r["shape"] or r["shape"] in s["possible"],
          "count_or_open": len(got) == len(want) or len(want) in s["counts"],
          "gate": s["shape_t"] > 1, "capped": s["capped"],
          "bent": s["kind"] not in ("none", "line"), "sure": not s["possible"],
          "alarm": s["kind"] not in ("none", "line") or any(k not in planted for k in found),
          "covered": [lo - 0.05 <= b <= hi + 0.05 for (lo, hi), b in zip(sorted(s["intervals"]), want)]
          if len(got) == len(want) else []}
    if "own" in r:
        j |= {"own": r["own"] > 0.98, "own_r": r["own"]}
    if "true_takeoffs" in r:
        true, told = r["true_takeoffs"], s["takeoffs"]
        if true:
            near = [min(abs(t[0] - a[0]) for a in told) <= 10 if told else False for t in true]
            j |= {"takeoff": bool(told) and min(abs(told[0][0] - t[0]) for t in true) <= 10,
                  "takeoffs_all": all(near) and len(told) == len(true),
                  "takeoff_told": bool(told)}
            if told:
                a = told[0]
                j |= {"inside": any(a[3] - 0.5 <= t[0] <= a[4] + 0.5 for t in true),
                      "width": a[4] - a[3]}
        else:
            j["no_takeoff"] = not told
    return j


def main() -> None:
    rows: dict[tuple[str, str, str, str], list[dict]] = defaultdict(list)
    raw = defaultdict(list)
    for path in sorted(Path(sys.argv[1]).glob("*.json")):
        held = json.loads(path.read_text(encoding="utf-8"))
        block, plan, kind = held["job"]["cell"].split("=")
        for label, r in held["result"].items():
            rows[block, plan, kind, label].append(judged(r, plan))
            raw[block, plan, kind, label].append(r)
    blocks = list(dict.fromkeys(k[0] for k in rows))

    def get(field, block, plans=None, kind=None, label="chosen"):
        return [j[field] for (b, p, k, one), js in rows.items() for j in js
                if b == block and one == label and (plans is None or p in plans)
                and (kind is None or k == kind) and field in j]

    print("## Marks (5,000 rows, 20% signal)\n\n| Mark | Number | Yes/no | Both |\n|---|---|---|---|")
    with_queue = (*PLANTED, "queue", "line")
    for title, field, plans in (
            ("Right curve, whole prediction", "whole", PLANTED), ("Right curve, own column", "own", PLANTED),
            ("Right number of breaks", "count", PLANTED), ("Something found, nothing planted", "any", ("nothing",)),
            ("Takeoff within 10", "takeoff", with_queue), ("No takeoff, where none", "no_takeoff", with_queue),
            ("Every takeoff, no more", "takeoffs_all", with_queue),
            ("Placed within 8", "placed", PLANTED), ("Right kind", "kind", PLANTED),
            ("Right kind, or among those open", "kind_or_open", PLANTED),
            ("Right number, or among those open", "count_or_open", PLANTED),
            ("Said for certain", "sure", PLANTED), ("Passed the gate", "gate", PLANTED),
            ("Interval holds the takeoff", "inside", with_queue)):
        print(f"| {title} |", " | ".join(wilson(get(field, "mark", plans, k)) for k in (*("numeric", "boolean"), None)), "|")
    sure = [(j["kind"]) for (b, p, k, one), js in rows.items() for j in js
            if b == "mark" and one == "chosen" and p in PLANTED and j["sure"]]
    print("\nRight kind where said for certain:", wilson(sure))
    print("Width of the takeoff's interval, median:", np.median(get("width", "mark") or [0]))
    print("Breaks inside their intervals:", wilson(sum(get("covered", "mark", PLANTED), [])))

    print("\n## By plan\n\n| Planted | Target | Own r | Whole r | Own | Whole | Count | Placed | Kind | Open | Takeoff | Beside |\n|" + "---|" * 12)
    for (b, p, k, one), js in rows.items():
        if b == "mark" and one == "chosen" and p != "nothing":
            f = lambda name: f"{sum(j[name] for j in js if name in j)}/{sum(name in j for j in js)}" if any(name in j for j in js) else "-"
            take = f("takeoff") if any("takeoff" in j for j in js) else f("no_takeoff") + " none"
            print(f"| {p} | {k} | {np.mean([j['own_r'] for j in js]):.3f} | {np.mean([j['whole_r'] for j in js]):.3f} |",
                  " | ".join(f(n) for n in ("own", "whole", "count", "placed", "kind", "open")), f"| {take} | {f('beside')} |")

    print("\n## Counting and the limit, the same tables\n\n| Rules | Own | Whole | Caught | Count | Kind | Takeoff | Capped | Seconds | Fits | Passes |\n|" + "---|" * 11)
    for block in ("mark", "limit", "everything"):
        for label in ("chosen", "criterion", "most 50", "most 3", "most 2", "everything"):
            for plans in ((PLANTED, ("three bends", "three jumps")) if block == "mark" else (("eight bends",), ("wave",)) if block == "limit" else (None,)):
                if get("count", block, plans, label=label):
                    all_raw = [r for (b, p, k, one), rs in raw.items() for r in rs if b == block and one == label and (plans is None or p in plans)]
                    print(f"| {block}, {label}, {'all' if plans is None or len(plans) > 9 else '+'.join(plans)} |", " | ".join(
                        [wilson(get("own", block, plans, label=label)), wilson(get("whole", block, plans, label=label)),
                         mean_of(get("caught", block, plans, label=label)), wilson(get("count", block, plans, label=label)),
                         wilson(get("kind", block, plans, label=label)), wilson(get("takeoff", block, plans, label=label)),
                         str(sum(get("capped", block, plans, label=label))),
                         *[f"{np.mean([r[n] for r in all_raw]):.{d}f}" for n, d in (("seconds", 2), ("fits", 0), ("passes", 0))]]), "|")
            if block == "limit" and get("got", block, ("eight bends",), label=label):
                print(f"<!-- breaks found, {label}: eight bends {np.bincount(get('got', block, ('eight bends',), label=label)).tolist()}, wave {np.bincount(get('got', block, ('wave',), label=label)).tolist()} -->")

    print("\n## False finds\n\n| Cell | Anything beside what was planted, or a line named otherwise | Units ignored | A takeoff said |\n|---|---|---|---|")
    for (b, p, k, one), js in rows.items():
        if one == "chosen" and p in ("nothing", "line", "bend faked by averaging", "store levels", "one kind of store") and len(js) >= 20:
            field = "any" if p == "nothing" else "alarm"
            other = [j[field] for j in rows.get((b, p, k, "units ignored"), [])]
            print(f"| {b}, {p}, {k} | {wilson([j[field] for j in js])} | {wilson(other)} | {sum(j['takeoff_beside'] or not j.get('no_takeoff', True) for j in js)} |")
    print("\nBeside a planted shape:", wilson(get("beside", "mark", PLANTED)), "number", wilson(get("beside", "mark", PLANTED, "numeric")), "yes/no", wilson(get("beside", "mark", PLANTED, "boolean")))

    print("\n## Other cells\n\n| Cell | Target | Own | Whole | Caught | Count | Kind | Kind or open | Takeoff | None where none | Interval holds | Beside |\n|" + "---|" * 12)
    for block in blocks:
        # In "background" another column counts too, so "beside" says nothing there.
        if block in ("mark", "everything", "limit") or block.startswith(("rows", "more")):
            continue
        for plans in ((PLANTED,), ("ratio",), ("ratio with a bend",), ("limit by site",), ("queue",)):
            plans = plans[0] if isinstance(plans[0], tuple) else plans
            for kind in ("numeric", "boolean"):
                if get("count", block, plans, kind):
                    print(f"| {block}{'' if len(plans) > 9 else ', ' + plans[0]} | {kind} |", " | ".join(
                        [wilson(get(n, block, plans, kind)) if n != "caught" else mean_of(get(n, block, plans, kind))
                         for n in ("own", "whole", "caught", "count", "kind", "kind_or_open", "takeoff", "no_takeoff", "inside", "beside")]), "|")

    print("\n## Cost\n\n| Cell | Planted | Seconds | Fits | Passes | Peak MB |\n|---|---|---|---|---|---|")
    for block in blocks:
        if block.startswith(("rows", "more")) and block != "more45many":
            for plan in ("nothing", "one bend", "log", "three bends"):
                rs = [r for (b, p, k, one), many in raw.items() for r in many if b == block and p == plan]
                if rs:
                    print(f"| {block} | {plan} |", " | ".join(f"{np.mean([r[n] for r in rs]):.{d}f}" for n, d in (("seconds", 2), ("fits", 0), ("passes", 0), ("peak_mb", 0))), "|")


if __name__ == "__main__":
    main()
