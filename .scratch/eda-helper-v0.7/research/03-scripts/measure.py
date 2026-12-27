"""Score the shapes procedure on one Study of the adversarial set (ticket 03 of 0.7).

A job is a dict: ticket 01's cell (`plan`, `share`, `rows`, `target_type`, `noise`, `yes_share`,
`rows_a_unit`, `background`), its `number`, the `first` number of its seed, and the `rules` that
differ from the defaults, by a name for each set of them. Every set of rules is scored on the same table.
"""

from __future__ import annotations

import sys
import time
import tracemalloc
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / name) for name in ("tests/toolbox", "tests", "tools", ".")]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import eda_helper  # noqa: E402, F401 - before numpy, for the threads it sets

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from adversarial_studies import (  # noqa: E402
    BREAK_COLUMNS, PLANS, STEPS, Plan, Relation, adversarial_study)
from shapes import Rules, _signs_of, _takeoffs, shapes_of  # noqa: E402

# Three relations the generator doesn't plant, for the limit on breaks and for a curve no scale draws.
# Their seeds have numbers of their own, so every other Study stays ticket 01's kind of draw.
UP_DOWN = ((0, 1), (1, 0))
OWN_PLANS = {
    "eight bends": Plan(shape="bend", says="up and down, nine stretches", choices=BREAK_COLUMNS,
                        relations=(Relation(columns=(), places=tuple(range(11, 89, 11)),
                                            heights=(UP_DOWN * 5)[:9]),)),
    "wave": Plan(shape="curve", says="two smooth waves", choices=(("busy_share",),),
                 relations=(Relation(columns=(), steps=("wave",)),)),
}
NUMBERS = {name: i for i, name in enumerate([*sorted(PLANS), *OWN_PLANS])}
PLANS.update(OWN_PLANS)
STEPS["wave"] = lambda values: lambda now: np.sin(4 * np.pi * now / 0.97)

FRESH = 4000
GRID = 40
BEHIND = 50
USUAL = {"share": 0.2, "rows": 5000, "target_type": "numeric", "noise": "normal",
         "yes_share": 0.5, "rows_a_unit": 1, "background": 0.0}


def study_of(job: dict):
    """The job's Study, its Training rows and its fresh rows."""
    cell = {key: job.get(key, usual) for key, usual in USUAL.items()}
    rows = cell.pop("rows")
    seed = [job["first"], NUMBERS[job["plan"]], int(cell["share"] * 1000), rows,
            int(cell["target_type"] == "boolean"),
            ("normal", "skewed", "spreading").index(cell["noise"]), int(cell["yes_share"] * 100),
            cell["rows_a_unit"], int(cell["background"] * 1000), job["number"]]
    study = adversarial_study(seed, rows=rows + FRESH, plan=job["plan"], **cell)
    return study, study.table.iloc[:rows], study.table.iloc[rows:]


def is_probed(plan: str) -> bool:
    planted = PLANS[plan]
    return (len(planted.relations) == 1 and not planted.split
            and planted.relations[0].by_site is False and planted.shape != "ratio")


def correlation(a, b) -> float:
    if np.std(a) < 1e-12 or np.std(b) < 1e-12:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def true_takeoffs(study, name: str, x: np.ndarray, gap: float):
    """The same reading of the true curve: the Target's own scale, or the number a yes is cut from."""
    at = np.linspace(1, 99, 393)
    v = np.percentile(x, at)
    base = pd.concat([study.table.iloc[[0]]] * len(v), ignore_index=True)
    base[name] = v
    return _takeoffs(at, v, study.truth.signal_of(base), gap)


def measured(job: dict, folder: Path) -> dict:
    warnings.filterwarnings("ignore")
    study, training, fresh = study_of(job)
    drop = job.get("drop", [])
    name = study.truth.predictors[0] if study.truth.predictors else ""
    if job.get("ratio"):
        training, fresh = with_ratio(training, fresh, *study.truth.predictors)
    if job.get("relative"):
        peak = training.groupby("site")[name].quantile(0.95)
        training, fresh = (rows.assign(**{f"{name}_of_peak": rows[name] / rows["site"].map(peak)})
                           for rows in (training, fresh))
    if job.get("below"):
        training = training[training[name] <= training[name].quantile(job["below"])]
    codes = study.units[training.index.to_numpy()]
    codes = np.unique(codes, return_inverse=True)[1]
    y = training["value"].to_numpy()
    table = training.drop(columns=["value", *drop])
    for i in range(job.get("more", 0)):
        # Columns the Target doesn't follow, bell-shaped and skewed by turns.
        rng = np.random.default_rng([job["first"], 7, job["number"], i])
        drawn = rng.normal(size=len(table))
        table = table.assign(**{f"more_{i}": np.exp(drawn) if i % 2 else drawn})
        fresh = fresh.assign(**{f"more_{i}": 0.0})
    out = {}
    for label, changed in job["rules"].items():
        rules = Rules(**changed)
        started = time.perf_counter()
        result = shapes_of(table, y, codes, rules)
        out[label] = {"seconds": time.perf_counter() - started,
                      **scored(study, table, fresh, result, rules, job)}
        if job.get("memory"):
            _signs_of.cache_clear()
            tracemalloc.start()
            shapes_of(table, y, codes, rules)
            out[label]["peak_mb"] = tracemalloc.get_traced_memory()[1] / 1e6
            tracemalloc.stop()
    return out


def with_ratio(training, fresh, first: str, second: str):
    """Both tables with the pair's ratio, the column below the line held at its lowest 1% or above."""
    floor = training[second].quantile(0.01)
    return tuple(rows.assign(planted_ratio=rows[first] / rows[second].clip(lower=floor))
                 for rows in (training, fresh))


def scored(study, training, fresh, result, rules, job) -> dict:
    truth = study.truth
    says = {name: {"kind": f.kind, "scale": f.shape.scale.name, "capped": f.capped,
                   "breaks": [[kind, place, float(100 * np.mean(training[name] <= place))]
                              for kind, place in f.shape.breaks],
                   "possible": f.possible, "counts": f.counts, "takeoffs": f.takeoffs,
                   "intervals": f.intervals, "none_share": f.none_share, "hint": f.hint, "line_t": f.line_t, "shape_t": f.shape_t}
            for name, f in result.found.items()}
    score = {"says": says, "planted": (["planted_ratio"] if job.get("ratio") else
                         [f"{truth.predictors[0]}_of_peak"] if job.get("relative") else
                         list(truth.predictors)), "shape": truth.shape,
             "true_breaks": [[b.kind, b.value, b.percentile if job.get("ratio") or truth.plan == "limit by site"
                              else float(100 * np.mean(training[truth.predictors[0]] <= b.value))]
                             for b in truth.breaks],
             **{key: result.cost[key] for key in ("fits", "passes", "rounds", "searched")}}
    if truth.shape != "none":
        expected = truth.expected_of(fresh)
        guess = result.predict(fresh)
        score["whole"] = correlation(guess, expected)
        score["caught"] = 100 * (1 - float(np.mean((guess - expected) ** 2) / np.var(expected)))
    if is_probed(job["plan"]) and truth.predictors:
        name = truth.predictors[0]
        whole = study.table[name]
        values = np.quantile(whole, np.linspace(0.01, 0.99, GRID))
        behind = fresh.iloc[np.tile(np.arange(len(fresh) - BEHIND, len(fresh)), GRID)]
        probes = behind.assign(**{name: np.repeat(values, BEHIND)}).reset_index(drop=True)
        mean = lambda v: np.asarray(v).reshape(GRID, BEHIND).mean(1)
        score["own"] = correlation(mean(result.predict(probes)), mean(truth.expected_of(probes)))
        score["true_takeoffs"] = true_takeoffs(study, name, training[name].to_numpy(), rules.takeoff_gap)
    return score
