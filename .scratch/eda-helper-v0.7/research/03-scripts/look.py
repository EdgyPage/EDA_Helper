"""Development: one line a cell and set of rules, from the folders given."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

rows = defaultdict(list)
for folder in sys.argv[1:]:
    for path in sorted(Path(folder).glob("*.json")):
        held = json.loads(path.read_text())
        job = held["job"]
        name = " ".join(str(job[k]) for k in ("plan", "target_type", "noise", "yes_share", "rows_a_unit",
                                              "rows", "share") if k in job)
        for label, r in held["result"].items():
            rows[label, name].append(r)


def line(rs):
    own = [r["own"] > .98 for r in rs if "own" in r]
    whole = [r["whole"] > .98 for r in rs if "whole" in r]
    count, place, kind, told, none, extra, untold = [], [], [], [], [], 0, 0
    inside, wide, covered = [], [], []
    for r in rs:
        says, planted = r["says"], r["planted"]
        extra += any(s["kind"] != "none" if k not in planted else
                     (r["shape"] == "line" and s["kind"] not in ("line", "none")) for k, s in says.items())
        if not planted:
            continue
        s = says[planted[0]]
        want = sorted(b[2] for b in r["true_breaks"])
        got = [b[2] for b in s["breaks"]]
        count.append(len(got) == len(want))
        place.append(len(got) == len(want) and all(abs(a - b) <= 8 for a, b in zip(got, want)))
        kind.append(s["kind"] == r["shape"])
        untold += bool(s["possible"])
        if len(got) == len(want) and s["intervals"]:
            for (lo, hi), b in zip(sorted(s["intervals"]), want):
                covered.append(lo - 0.05 <= b <= hi + 0.05)
        if "true_takeoffs" in r:
            t = r["true_takeoffs"]
            if t:
                told.append(bool(s["takeoffs"]) and min(abs(s["takeoffs"][0][0] - a[0]) for a in t) <= 10)
                if s["takeoffs"]:
                    a = s["takeoffs"][0]
                    inside.append(min(max(a[3] - b[0], b[0] - a[4]) for b in t) <= 0.5)
                    wide.append(a[4] - a[3])
            else:
                none.append(not s["takeoffs"])
    f = lambda v: f"{sum(v):3d}/{len(v):<3d}" if v else "   -   "
    return (f"own {f(own)} whole {f(whole)} count {f(count)} placed {f(place)} kind {f(kind)} "
            f"open {untold:3d} takeoff {f(told)} none {f(none)} within {f(inside)} width {np.median(wide or [0]):4.1f} breaks within {f(covered)} false {extra:3d}/{len(rs):<3d} "
            f"{np.mean([r['seconds'] for r in rs]):.2f}s fits {np.mean([r['fits'] for r in rs]):.0f} "
            f"passes {np.mean([r['passes'] for r in rs]):.0f}")


for label in dict.fromkeys(k[0] for k in rows):
    print("==", label)
    whole = []
    for (one, name), rs in rows.items():
        if one == label:
            print(f"{name:40s}", line(rs))
            whole += rs
    print(f"{'ALL':40s}", line(whole))
