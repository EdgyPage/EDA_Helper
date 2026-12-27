"""How the cost of the procedure and of the grid grows: with rows, with Predictors, with breaks.

    python growth.py <results folder> <processes>
    python growth.py <results folder>            prints the tables

One job is one Study's plan and number along one of the three. At each size the two methods take turns on the same
table. Cost is the process's own CPU time, the fits, and the values worked through: rows times columns, summed over every
pass and fit of the search, and apart from it
over the repeated test. Those are the same on any machine."""

import sys
import time
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grid  # noqa: E402
import measure  # noqa: E402
import shapes  # noqa: E402

sys.path.insert(0, str(measure.ROOT))
import numpy as np  # noqa: E402

from tools.side_by_side import results_in, run_side_by_side  # noqa: E402

ROWS = (1250, 2500, 5000, 10000)
# With the five number columns each Study has, these double the Predictors: 5, 10, 20, 40.
MORE = (0, 5, 15, 35)
BROKEN = {0: "line", 1: "one bend", 2: "two bends", 3: "three bends", 8: "eight bends"}
WORKED = {"search": 0, "test": 0}
METHODS = {"procedure": (grid.ONE_PREDICTOR, shapes.Rules()),
           "grid": (grid.GridPredictor, shapes.Rules(everything=True))}


def counted(function, size_of, part="search"):
    def inner(*given, **named):
        WORKED[part] += size_of(*given)
        return function(*given, **named)
    return inner


shapes._Scan.gains = counted(shapes._Scan.gains, lambda scan, scale, Q, *_: Q.size)
shapes._OnePredictor._terms = counted(
    shapes._OnePredictor._terms, lambda one, shape: one.QA.size * (1 + len(shape.breaks)))
shapes._repeated_scores = counted(
    shapes._repeated_scores, lambda Z, left, codes, rules, *_: Z.size * rules.draws, "test")


def cost(table, y, codes, one, rules, times: int) -> dict:
    shapes._OnePredictor = one
    shapes._signs(int(codes.max()) + 1, rules)
    WORKED.update(search=0, test=0)
    started = time.process_time()
    for _ in range(times):
        result = shapes.shapes_of(table, y, codes, rules)
    taken = (time.process_time() - started) / times
    shapes._OnePredictor = grid.ONE_PREDICTOR
    return {"cpu": taken, "search": WORKED["search"] / times, "test": WORKED["test"] / times, "fits": result.cost["fits"] + result.cost["passes"]
            if one is grid.ONE_PREDICTOR else result.cost["fits"]}


def grown(job: dict, folder: Path) -> dict:
    warnings.filterwarnings("ignore")
    out = {}
    for turn, size in enumerate(job["sizes"]):
        plan = BROKEN[size] if job["along"] == "breaks" else job["plan"]
        rows = size if job["along"] == "rows" else job["rows"]
        study, training, _ = measure.study_of({"plan": plan, "first": 303, "number": job["number"], "rows": rows})
        table = training.drop(columns="value")
        if job["along"] == "predictors":
            rng = np.random.default_rng([303, 7, job["number"]])
            table = table.assign(**{f"more_{i}": rng.normal(size=rows) for i in range(size)})
        names = list(METHODS) if turn % 2 == job["number"] % 2 else list(METHODS)[::-1]
        out[str(size)] = {name: cost(table, training["value"].to_numpy(), study.units[:rows], *METHODS[name],
                                     3 if name == "procedure" else 1) for name in names}
    return out


def jobs() -> dict[str, dict]:
    listed = {}
    for number in range(4):
        for plan in ("nothing", "one bend", "three bends"):
            listed[f"rows-{plan.replace(' ', '_')}-{number}"] = {
                "along": "rows", "plan": plan, "number": number, "sizes": ROWS}
        for plan in ("nothing", "one bend"):
            listed[f"predictors-{plan.replace(' ', '_')}-{number}"] = {
                "along": "predictors", "plan": plan, "number": number, "sizes": MORE, "rows": 1250}
        listed[f"breaks-any-{number}"] = {"along": "breaks", "number": number, "sizes": tuple(BROKEN), "rows": 5000}
    return listed


def printed(held: dict) -> None:
    print("| Along | Planted | Method | What | At each size | Times, each doubling | Power (lowest to highest Study) |\n|" + "---|" * 7)
    for group in dict.fromkeys(name.rsplit("-", 1)[0] for name in held):
        along, plan = group.split("-")
        some = [r for name, r in held.items() if name.rsplit("-", 1)[0] == group]
        sizes = sorted(some[0], key=int)
        for method in METHODS:
            for what in ("cpu", "search", "test", "fits"):
                values = np.array([[r[s][method][what] for s in sizes] for r in some], float)
                row = f"| {along} | {plan.replace('_', ' ')} | {method} | {what} | " + ", ".join(f"{v:,.3g}" for v in values.mean(0)) + " |"
                if along == "breaks":
                    print(row, "by", ", ".join(sizes), "breaks | |")
                    continue
                at = np.log([int(s) + (5 if along == "predictors" else 0) for s in sizes])
                safe = np.log(np.maximum(values, 1e-3))
                powers = [np.polyfit(at, one, 1)[0] for one in safe]
                steps = values.mean(0)[1:] / np.maximum(values.mean(0)[:-1], 1e-3)
                print(row, ", ".join(f"{s:.1f}" for s in steps), f"| {np.mean(powers):.2f} ({min(powers):.2f} to {max(powers):.2f}) |")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if len(sys.argv) > 2:
        run_side_by_side(jobs(), grown, folder, processes=int(sys.argv[2]), jobs_a_process=2)
    printed(results_in(folder))
