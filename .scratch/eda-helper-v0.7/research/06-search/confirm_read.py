"""Reads the confirming run against `confirm-marks.md`.

`python confirm_read.py <folder>` reads, from one folder: `mine-*.json` (`hard46.py`), `theirs-*.json` (`theirs.py`),
`causes.json` (`causes.py`), `empty-*.json` (`empty.py`), `plans01.json` and `real.json` (`beside53.py`), `scaling.json`."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

# The cells where ticket 46 found that even the fitted truth can't be learned: run, shown apart, and in no mark.
TOO_HARD = {
    ("moving break, by a rate", "fiftieth", 1200),
    ("several at once, 4", "fiftieth", 1200),
    ("several at once, 6", "fiftieth", 1200),
    ("parity, two numbers", "fiftieth", 1200),
    ("missing, two meanings", "fiftieth", 1200),
    ("a Segment faked, by store levels", "fiftieth", 1200),
}
KINDS = {
    "number": "a number",
    "half": "a yes in 50%",
    "tenth": "a yes in 10%",
    "fiftieth": "a yes in 2%",
}


def interval(values, draws: int = 4000) -> str:
    values = np.asarray(values, float)
    rng = np.random.default_rng(5699)
    means = [rng.choice(values, len(values)).mean() for _ in range(draws)]
    low, high = np.percentile(means, [2.5, 97.5])
    word = (
        "exceeds"
        if low > 0
        else "matches"
        if low > -0.5
        else "worse"
        if high < 0
        else "not shown to match"
    )
    return f"{values.mean():+.1f} ({low:+.1f} to {high:+.1f}), {word}"


def exact(k: int, n: int) -> str:
    high = 100 * stats.beta.ppf(0.975, k + 1, n - k) if k < n else 100.0
    return f"{k} of {n} ({100 * k / max(n, 1):.1f}%, at most {high:.1f}%)"


def main(folder: Path) -> None:
    pd.set_option("display.width", 250)
    loaded = lambda pattern: [
        t
        for path in sorted(folder.glob(pattern))
        for t in json.loads(path.read_text(encoding="utf-8"))
    ]
    # --- False finds ---
    empty = pd.DataFrame(loaded("empty-*.json"))
    if len(empty):
        print("## 1. False finds\n")
        for lines, word, column in (
            (False, "noise alone: anything found, a line counted", "found"),
            (True, "two plain lines: something beyond a line", "beyond a line"),
        ):
            some = empty[empty["lines"] == lines]
            for rows in sorted(some["rows"].unique()):
                at = some[some["rows"] == rows]
                print(f"{word}, {rows:,} rows: {exact(int((at[column] > 0).sum()), len(at))}")
                for (kind, unit), cell in at.groupby(["kind", "rows a unit"], sort=False):
                    print(
                        f"    {KINDS[kind]}, {unit} row{'s' if unit > 1 else ''} a Unit: {exact(int((cell[column] > 0).sum()), len(cell))}"
                    )
            if not lines:
                print(
                    f"    and something beyond a line in noise alone: {exact(int((some['beyond a line'] > 0).sum()), len(some))}"
                )
    # --- Beside 53's ---
    mine, theirs = pd.DataFrame(loaded("mine-*.json")), pd.DataFrame(loaded("theirs-*.json"))
    if len(mine):
        key = ["plan", "kind", "rows", "number"]
        d = (
            mine.merge(
                theirs[key + ["recovered", "could be", "cpu"]],
                on=key,
                how="left",
                suffixes=("", " theirs"),
            )
            if len(theirs)
            else mine.assign(
                **{"recovered theirs": np.nan, "could be theirs": np.nan, "cpu theirs": np.nan}
            )
        )
        d["hard"] = [(p, k, r) in TOO_HARD for p, k, r in zip(d["plan"], d["kind"], d["rows"])]
        planted = d[d["planted"] & ~d["hard"]].copy()
        planted["diff"] = planted["recovered"] - planted["recovered theirs"]
        planted["bar"] = planted["recovered"] >= 0.95 * planted["could be"]
        planted["their bar"] = planted["recovered theirs"] >= 0.95 * planted["could be"]
        print("\n## 2. Beside 53's search, and 3. the bar\n")
        both = planted[planted["recovered theirs"].notna()]
        if len(both):
            print(
                f"the same tables (the fitted truth's score differs by at most {(both['could be'] - both['could be theirs']).abs().max():.3f})"
            )
        # Every figure of a row is of the tables both searches have finished, and the row says how many those are.
        print(
            "| Rows | Target | Tables both finished | Of | Could be | This search | 53's | This less 53's | At the bar, this | At the bar, 53's | CPU, this | CPU, 53's |"
        )
        print("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for (rows, kind), cell in planted.groupby(["rows", "kind"], sort=False):
            paired = cell[cell["recovered theirs"].notna()]
            if not len(paired):
                print(f"| {rows:,} | {KINDS[kind]} | 0 | {len(cell)} | | | | | | | | |")
                continue
            print(
                f"| {rows:,} | {KINDS[kind]} | {len(paired)} | {len(cell)} | {paired['could be'].mean():.1f} | {paired['recovered'].mean():.1f} | {paired['recovered theirs'].mean():.1f} | "
                f"{interval(paired['diff'])} | {int(paired['bar'].sum())} | {int(paired['their bar'].sum())} | {paired['cpu'].mean():.1f} | {paired['cpu theirs'].mean():.1f} |"
            )
        paired = planted[planted["recovered theirs"].notna()]
        if len(paired):
            print(
                f"| all | | {len(paired)} | {len(planted)} | {paired['could be'].mean():.1f} | {paired['recovered'].mean():.1f} | {paired['recovered theirs'].mean():.1f} | {interval(paired['diff'])} | "
                f"{int(paired['bar'].sum())} | {int(paired['their bar'].sum())} | {paired['cpu'].mean():.1f} | {paired['cpu theirs'].mean():.1f} |"
            )
            print("\nby plan, this less 53's:")
            print(
                paired.groupby("plan", sort=False)
                .agg(
                    tables=("diff", "size"),
                    this=("recovered", "mean"),
                    theirs=("recovered theirs", "mean"),
                    could_be=("could be", "mean"),
                    at_bar=("bar", "sum"),
                    their_bar=("their bar", "sum"),
                )
                .round(1)
                .to_string()
            )
        too = d[d["planted"] & d["hard"]]
        if len(too):
            print(
                f"\nthe cells too hard for the fitted truth, in no mark: {len(too)} tables; this search {too['recovered'].mean():.1f}, could be {too['could be'].mean():.1f}"
            )
        causes = folder / "causes.json"
        if causes.exists():
            c = pd.DataFrame(json.loads(causes.read_text(encoding="utf-8")))
            c = c[
                [(p, k, r) not in TOO_HARD for p, k, r in zip(c["plan"], c["kind"], c["rows"])]
            ]
            print("\ntables under the bar, by cause:")
            print(
                c.groupby(["rows", "kind", "cause"], sort=False)
                .size()
                .unstack(fill_value=0)
                .to_string()
            )
            short = c.assign(short=c["could be"] - c["recovered"]).groupby("cause")[
                "short"
            ].sum() / max(len(planted), 1)
            print("points short a planted table, by cause:", short.round(2).to_dict())
        looks = d[~d["planted"]]
        if len(looks):
            print("\n## 4. Lookalikes: what was found")
            for _, t in looks.iterrows():
                print(
                    f"    {t['plan']} | {t['kind']} | {t['rows']}: {[s[:70] for s in t['search says']][:4]}"
                )
    # --- 01's plans and the real tables ---
    plans = folder / "plans01.json"
    if plans.exists():
        p = pd.DataFrame(json.loads(plans.read_text(encoding="utf-8"))).dropna(
            subset=["mine", "theirs"]
        )
        print(
            f"\n## 5. Ticket 01's plans: {len(p)} tables; this search {p['mine'].mean():.1f}, 53's {p['theirs'].mean():.1f}; this less 53's {interval(p['mine'] - p['theirs'])}"
        )
        print(
            p.groupby(["rows", "kind"], sort=False)
            .agg(tables=("mine", "size"), this=("mine", "mean"), theirs=("theirs", "mean"))
            .round(1)
            .to_string()
        )
    real = folder / "real.json"
    if real.exists():
        r = pd.DataFrame(json.loads(real.read_text(encoding="utf-8")))
        print(
            "\n## 5. The real tables: squared loss on the rows held out, less the plain model's, as a percent of it"
        )
        rows = r.groupby("task", sort=False).agg(
            folds=("mine", "size"),
            mine=("mine", "mean"),
            theirs=("theirs", "mean"),
            plain=("plain", "mean"),
            cpu=("cpu", "mean"),
        )
        rows["this search"] = 100 * (rows["mine"] / rows["plain"] - 1)
        rows["53's"] = 100 * (rows["theirs"] / rows["plain"] - 1)
        rows["this over 53's, %"] = 100 * (rows["mine"] / rows["theirs"] - 1)
        print(
            rows[["folds", "this search", "53's", "this over 53's, %", "cpu"]]
            .round(1)
            .to_string()
        )
    scaling = folder / "scaling.json"
    if scaling.exists():
        print("\n## 6. Cost")
        print(
            pd.DataFrame(json.loads(scaling.read_text(encoding="utf-8"))).to_string(index=False)
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
