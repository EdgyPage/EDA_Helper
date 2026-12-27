"""How cost grows by rows and by number columns: the fits, slopes and CPU time of the short list, with
one floor and with four, and of the grid, taken in turn on the same tables.
`python scaling.py <file>`."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import ratios as r

import numpy as np

from scipy.optimize._optimize import BracketError

import grid
import order
import short

from adversarial_studies import adversarial_study
from shaped_studies import columns_of

ROWS = (1250, 2500, 5000, 10000)
COLUMNS = (5, 10, 20)
TABLES = 3
METHODS = ("short", "short, floors", "grid")


STRAIGHTENED = order.straightened_of


def straightened_or_raw(values: np.ndarray, training: np.ndarray) -> np.ndarray:
    """A wide table holds a ratio whose power can't be found (SciPy's search finds no bracket): it
    stays as it is, for both methods."""
    try:
        return STRAIGHTENED(values, training)
    except BracketError:
        return values


order.straightened_of = straightened_or_raw


def study_with(rows: int, columns: int, number: int) -> dict:
    """A planted ratio in a table of `rows` Training rows and `columns` number columns."""
    parts = r.parts_of(rows, rows // 3, 500)
    total = parts[2][-1] + 1
    seed = [202, 5000, number]
    made = adversarial_study(seed, rows=total, plan="ratio")
    table = made.table
    target = table.pop("value").to_numpy(dtype=float)
    batch = 0
    while len(table.select_dtypes("float").columns) < columns:
        extra = columns_of(total, np.random.default_rng([*seed, batch]))
        for name, values in extra.items():
            if values.dtype.kind == "f" and len(table.select_dtypes("float").columns) < columns:
                table[f"more{batch}_{name}"] = values
        batch += 1
    return {"table": table, "target": target, "expected": made.truth.expected_of(made.table),
            "units": np.arange(total), "pair": None, "parts": parts, "is_yes_no": False}


def costs_of(study: dict, method: str) -> dict[str, float]:
    """One method's CPU seconds, model fits and slopes on one table."""

    def fitted(features: np.ndarray) -> None:
        r.worth_of(study["table"], features, study["target"], study["expected"],
                   study["parts"], is_yes_no=False)

    started = time.process_time()
    if method == "grid":
        features, slopes = grid.candidates_of(study)[1], 0
        lists = [[at] for at in range(features.shape[1])]
    else:
        floors = ("2 SD",) if method == "short" else tuple(short.FLOORS)
        features, ranked = short.short_list_of(study, floors)
        count = features.shape[1]
        slopes = 2 * ranked
        lists = [[at] for at in range(count)] + ([list(range(count))] if count > 1 else [])
    ranking = time.process_time() - started
    for places in [[], *lists]:
        fitted(features[:, places])
    return {"cpu": time.process_time() - started, "before the fits": ranking,
            "fits": 2 * (len(lists) + 1) + (0 if method == "grid" else 2), "slopes": slopes}


def main() -> None:
    out = Path(sys.argv[1])
    found = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
    held = {(one["rows"], one["columns"], one["number"], one["method"]) for one in found}
    sizes = [(rows, 5) for rows in ROWS] + [(1250, columns) for columns in COLUMNS[1:]]
    for number in range(TABLES):
        for rows, columns in sizes:
            study = study_with(rows, columns, number)
            for method in METHODS if number % 2 else METHODS[::-1]:
                if (rows, columns, number, method) not in held:
                    found.append({"rows": rows, "columns": columns, "number": number,
                                  "method": method} | costs_of(study, method))
                    out.write_text(json.dumps(found), encoding="utf-8")


if __name__ == "__main__":
    main()
