"""Tables with nothing planted, and tables where only plain lines count: what the search finds that isn't there.

`python empty.py <out.json> <first table> <tables> <rows> <number|half|tenth|fiftieth> <rows a Unit> [lines|noise]`.
Half the tables are noise alone. In the other half the Target follows two Predictors as plain lines (of the Predictors
as they are: a line in a log would be a curve), so a line found is right and anything beyond a line (a place, a joined
column, a Segment) is a false find. With more than one row a Unit, a Unit's rows share their Predictors and three
tenths of what no column holds. Made tables only, on seeds of their own."""

from __future__ import annotations

import quiet  # noqa: F401 - first

import json
import sys

import numpy as np
from scipy import stats

import made
from search import searched

YES = {"number": None, "half": 0.5, "tenth": 0.1, "fiftieth": 0.02}


def one(seed: int, rows: int, kind: str, lines: bool, rows_a_unit: int, rules=None) -> dict:
    yes_no = kind != "number"
    t = made.table_of(
        900_000 + seed,
        "nothing",
        rows,
        yes_no,
        rows_a_unit=rows_a_unit,
        yes_share=YES[kind] or 0.5,
    )
    y = list(t.y)
    if lines:  # two plain lines, a fifth of the variance
        rng = np.random.default_rng([56, 9, seed])
        names = [str(n) for n in rng.choice(made.NUMBERS, 2, replace=False)]
        parts = [t.training, t.validation, t.fresh]
        signal = [
            sum((p[n] - t.training[n].mean()) / t.training[n].std() for n in names).to_numpy()
            / np.sqrt(2)
            for p in parts
        ]
        noise = [rng.normal(size=len(p)) for p in parts]
        if rows_a_unit > 1:
            shared = [
                rng.normal(size=int(u.max()) + 1)[u] for u in (t.units[0], t.units[1])
            ] + [np.zeros(len(t.fresh))]
            noise = [
                np.sqrt(made.UNIT_SHARE) * s + np.sqrt(1 - made.UNIT_SHARE) * e
                for s, e in zip(shared, noise, strict=True)
            ]
        latent = [
            np.sqrt(0.2) * s + np.sqrt(0.8) * e for s, e in zip(signal, noise, strict=True)
        ]
        cut = stats.norm.ppf(1 - (YES[kind] or 0.5))
        y = [(v > cut).astype(float) if yes_no else v for v in latent]
    found = searched(
        t.training,
        y[0],
        t.validation,
        y[1],
        yes_no,
        units=t.units[1],
        units_training=t.units[0],
        **({"rules": rules} if rules else {}),
    ).model
    plain = lambda term: (
        term.column is not None
        and term.segment is None
        and term.form.kind == "line"
        and term.column.step == "raw"
    )
    return {
        "seed": seed,
        "rows": rows,
        "kind": kind,
        "lines": lines,
        "rows a unit": rows_a_unit,
        "found": len(found.terms),
        "beyond a line": sum(not plain(term) for term in found.terms),
        "says": found.says(t.training),
    }


def said(results) -> None:
    for lines in (False, True):
        some = [r for r in results if r["lines"] == lines]
        if not some:
            continue
        beyond, anything = (
            sum(r["beyond a line"] > 0 for r in some),
            sum(r["found"] > 0 for r in some),
        )
        high = lambda k: (
            100 * stats.beta.ppf(0.975, k + 1, len(some) - k) if k < len(some) else 100.0
        )
        print(
            f"{'two plain lines' if lines else 'noise alone'}: {len(some)} tables; anything found in {anything} ({100 * anything / len(some):.1f}%, at most {high(anything):.1f}%); "
            f"something beyond a line in {beyond} ({100 * beyond / len(some):.1f}%, at most {high(beyond):.1f}%)"
        )


if __name__ == "__main__":
    path, first, count, rows, kind, rows_a_unit = (
        sys.argv[1],
        int(sys.argv[2]),
        int(sys.argv[3]),
        int(sys.argv[4]),
        sys.argv[5],
        int(sys.argv[6]),
    )
    only = sys.argv[7] if len(sys.argv) > 7 else ""  # "lines" or "noise" for one half alone
    results = []
    for seed in range(first, first + count):
        if only and (seed % 2 == 1) != (only == "lines"):
            continue
        results.append(one(seed, rows, kind, seed % 2 == 1, rows_a_unit))
        with open(path, "w") as file:
            json.dump(results, file)
    said(results)
