"""Run one part of ticket 02's measuring: `python run.py <part> <results folder>`, the part one of
`PARTS`. "whole" and "grid" need the chosen rule as a third word."""

from __future__ import annotations

import random
import sys
from pathlib import Path

import ratios  # noqa: F401 - first, for the paths and threads it sets

import floors
import grid
import order
import peaks
import short
import stage
import whole

from tools.side_by_side import run_side_by_side

PROCESSES = 2
BOTH = (False, True)
RATIOS = ("ratio", "ratio with zeros", "ratio with tiny values", "ratio with negatives",
          "ratio with a bend")
CURVES = ("log", "inverse", "square", "inverse, root", "one bend", "one jump")
RATES = ("rate", "reverse rate", "log rate", "share")
SIZES = (1200, 5000)


def stage_jobs() -> dict[str, dict]:
    """The Studies of questions 2 and 4: by group, plan, rows and Target type."""
    cells = []
    for rows in SIZES:
        for yes_no in BOTH:
            usual = {"source": "adversarial", "rows": rows, "yes_no": yes_no}
            cells += [(30, usual | {"group": "planted", "plan": plan}) for plan in RATIOS]
            cells += [(8, usual | {"group": "planted", "source": "shaped", "plan": truth,
                                   "zeros": zeros}) for truth in RATES for zeros in (0.0, 0.05)]
            cells.append((100, usual | {"group": "nothing", "plan": "nothing"}))
            cells += [(8, usual | {"group": "one column", "plan": plan}) for plan in CURVES]
            cells += [(15, usual | {"group": "line", "plan": "line"}),
                      (15, usual | {"group": "line", "plan": "line", "background": 0.1})]
        cells += [(15, {"source": "adversarial", "rows": rows, "yes_no": False, "group": "line",
                        "plan": "line", "noise": noise}) for noise in ("skewed", "spreading")]
    for yes_no in BOTH:
        usual = {"source": "adversarial", "rows": 5000, "yes_no": yes_no}
        cells += [(15, usual | {"group": "units", "plan": plan, "rows_a_unit": 4})
                  for plan in ("ratio", "nothing")]
        cells += [(8, usual | {"group": "wide", "plan": plan, "wide": True})
                  for plan in ("ratio", "ratio with zeros", "nothing")]
    return {f"cell{at}-{number}": cell | {"cell": at, "number": number}
            for at, (count, cell) in enumerate(cells) for number in range(count)}


def floor_jobs() -> dict[str, dict]:
    cells = [(kind, strays, truth, yes_no) for kind in floors.KINDS for strays in floors.STRAYS
             for truth in floors.TRUTHS for yes_no in BOTH]
    return {f"cell{at}-{number}": {"kind": kind, "strays": strays, "truth": truth,
                                   "yes_no": yes_no, "number": number}
            for at, (kind, strays, truth, yes_no) in enumerate(cells) for number in range(8)}


def order_jobs() -> dict[str, dict]:
    return {f"truth{at}-{yes_no:d}-{number}": {"truth": truth, "yes_no": yes_no,
                                               "number": number}
            for at, truth in enumerate(order.TRUTHS) if truth != "nothing" for yes_no in BOTH for number in range(16)}


def peak_jobs() -> dict[str, dict]:
    cells = [(truth, busy, strays, yes_no) for truth in peaks.TRUTHS for busy in peaks.BUSY
             for strays in BOTH for yes_no in BOTH]
    return {f"cell{at}-{number}": {"truth": truth, "busy": busy, "strays": strays,
                                   "yes_no": yes_no, "number": number}
            for at, (truth, busy, strays, yes_no) in enumerate(cells) for number in range(15)}


def whole_jobs(rule: str) -> dict[str, dict]:
    """New Studies of 5,000 rows, their seeds apart from the stage's."""
    cells = []
    for yes_no in BOTH:
        usual = {"rows": 5000, "yes_no": yes_no, "source": "adversarial", "told": "ratio"}
        cells += [(3, usual | {"group": "planted", "plan": plan}) for plan in RATIOS]
        cells.append((3, usual | {"group": "planted", "source": "shaped", "plan": "share",
                                  "zeros": 0.0, "told": "share"}))
        cells.append((6, usual | {"group": "nothing", "plan": "nothing"}))
    jobs = {}
    for at, (count, cell) in enumerate(cells):
        arms = {"today": "today", "chosen": rule}
        if cell["group"] == "planted":
            arms["told"] = "told"
        for number in range(count):
            for name, arm in arms.items():
                jobs[f"cell{at}-{number}-{name}"] = cell | {"cell": 1000 + at, "number": number,
                                                            "arm": arm}
    return jobs


def grid_jobs(rule: str) -> dict[str, dict]:
    """Some of the stage's own Studies, by number, with 5 number columns and one row a Unit."""
    jobs = {}
    for name, job in stage_jobs().items():
        steps = {"nothing": 8, "planted": 4 if job["source"] == "adversarial" else 2}
        step = steps.get(job["group"])
        if step and job["number"] % step == 1 and (step != 2 or job["number"] < 4):
            jobs[name] = job | {"rule": rule}
    return jobs


def half_the_floor_jobs() -> dict[str, dict]:
    return {name: job for name, job in floor_jobs().items() if job["number"] < 4}


def short_jobs() -> dict[str, dict]:
    """New Studies: the stage's cells of 5 number columns, their seeds moved."""
    counts = {"nothing": 50, "one column": 6, "line": 6}
    jobs = {}
    for name, job in stage_jobs().items():
        count = counts.get(job["group"], 16 if job["source"] == "adversarial" else 8)
        if job["group"] in (*counts, "planted") and job["number"] < count:
            with_grid = job["group"] == "planted" or (job["group"] == "nothing"
                                                      and job["number"] < 15)
            jobs[name] = job | {"cell": job["cell"] + 3000, "with_grid": with_grid}
    return jobs


def new_floor_jobs() -> dict[str, dict]:
    """New Studies of question 1: the numbers after the main run's."""
    return {f"{name}-new": job | {"number": job["number"] + 8}
            for name, job in half_the_floor_jobs().items()}


def new_order_jobs() -> dict[str, dict]:
    """New Studies of question 3: the numbers after the main run's."""
    return {f"{name}-new": job | {"number": job["number"] + 16}
            for name, job in order_jobs().items()}


def new_peak_jobs() -> dict[str, dict]:
    """New Studies of question 5, those with a relation planted."""
    return {f"{name}-new": job | {"number": job["number"] + 15}
            for name, job in peak_jobs().items() if job["truth"] in peaks.TRUTHS[:2]}


def empty_jobs() -> dict[str, dict]:
    """Studies with nothing planted for the picks of questions 3 and 5."""
    jobs = {f"order-{yes_no:d}-{number}": {"part": "order", "truth": "nothing",
                                           "yes_no": yes_no, "number": number}
            for yes_no in BOTH for number in range(60)}
    for name, job in peak_jobs().items():
        if job["truth"] == "nothing":
            jobs[f"peak-{name}"] = job | {"part": "peaks", "number": job["number"] + 15}
    return jobs


def measure_empty(job: dict, folder: Path) -> dict:
    return {"order": order, "peaks": peaks}[job["part"]].measure(job, folder)


PARTS = {"stage": (stage_jobs, stage.measure), "floors": (floor_jobs, floors.measure),
         "order": (order_jobs, order.measure), "peaks": (peak_jobs, peaks.measure),
         "whole": (whole_jobs, whole.measure), "grid": (grid_jobs, grid.measure),
         "short": (short_jobs, short.measure), "floors-new": (new_floor_jobs, floors.measure),
         "floors-again": (half_the_floor_jobs, floors.measure),
         "empty": (empty_jobs, measure_empty), "order-new": (new_order_jobs, order.measure),
         "peaks-new": (new_peak_jobs, peaks.measure), "order-again": (order_jobs, order.measure), "peaks-again": (peak_jobs, peaks.measure)}


def main() -> None:
    part, results, *rest = sys.argv[1:]
    listed, measure = PARTS[part]
    jobs = listed(*rest)
    # A mixed order, so a run stopped early has lost some of every cell and all of none.
    names = random.Random(1).sample(sorted(jobs), len(jobs))
    if part == "whole":
        # By Study, so that each one reached has every arm.
        places = {name.rsplit("-", 1)[0]: at for at, name in enumerate(names)}
        names.sort(key=lambda name: places[name.rsplit("-", 1)[0]])
    print(part, len(jobs), "jobs", flush=True)
    run_side_by_side({name: jobs[name] for name in names}, measure, Path(results) / part,
                     processes=PROCESSES, jobs_a_process=20)


if __name__ == "__main__":
    main()
