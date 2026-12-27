"""The short list: every pair, form and order gets its slope on Training in closed form, those that pass
a gate there and on Validation are ranked, the best `LISTED` are fitted, and Validation picks. Tried
beside the naive grid on new Studies, after `explore.py` chose it on the grid's own."""

from __future__ import annotations

import time
from pathlib import Path

import ratios as r

import numpy as np
from scipy import stats

import grid
import stage

GATE = 0.10
LISTED = 5
# The floors tried by slope in the second arm.
FLOORS = {"2 SD": lambda seen: r.floor_of(seen), "1 SD": lambda seen: r.floor_of(seen, 1.0),
          "3 SD": lambda seen: r.floor_of(seen, 3.0),
          "lowest 5%": lambda seen: float(np.quantile(r.sizes_of(seen), 0.05))}


def short_list_of(study: dict, floors: tuple[str, ...]) -> tuple[np.ndarray, int]:
    """The features listed, best first, and how many were ranked. Where several floors are
    given, each candidate keeps the one with the strongest Training slope."""
    target, units = study["target"], study["units"]
    training, validation, _ = study["parts"]
    design = r.additive_design_of(study["table"], training, bent=False)

    def slopes_on(rows: np.ndarray, features: np.ndarray) -> np.ndarray:
        return np.nan_to_num(r.slopes_of(target[rows], design[rows], features[rows],
                                         units[rows]))

    made, slopes = [], []
    original = r.floor_of
    for name in floors:
        r.floor_of = lambda seen, multiple=2.0, name=name: (
            FLOORS[name](seen) if name == "lowest 5%"
            else original(seen, float(name.split()[0])))
        try:
            made.append(grid.candidates_of(study)[1])
        finally:
            r.floor_of = original
        slopes.append(slopes_on(training, made[-1]))
    best = np.abs(slopes).argmax(axis=0)
    at = np.arange(len(best))
    features = np.stack(made)[best, :, at].T
    slope = np.stack(slopes)[best, at]
    # Each floor tried counts in the family.
    p_values = np.minimum(1, len(floors) * 2 * stats.norm.sf(np.abs(slope)))
    sent = np.flatnonzero(r.adjusted_of(p_values) <= GATE)
    turned = np.sign(slope[sent]) * slopes_on(validation, features[:, sent]) \
        if len(sent) else np.empty(0)
    passed = sent[r.adjusted_of(stats.norm.sf(turned)) <= r.LEVEL]
    listed = passed[np.argsort(-np.abs(slope[passed]))][:LISTED]
    return features[:, listed], len(slope) * len(floors)


def measure(job: dict, folder: Path) -> dict:
    """The short list with one floor and with four, and the grid where the job asks for it."""
    study = stage.study_of(job)

    def worth_with(features: np.ndarray) -> dict[str, float]:
        return r.worth_of(study["table"], features, study["target"], study["expected"],
                          study["parts"], is_yes_no=study["is_yes_no"])

    result = {"pair": study["pair"]}
    none = worth_with(np.empty((len(study["target"]), 0)))
    for arm, floors in (("short", ("2 SD",)), ("short, floors", tuple(FLOORS))):
        started = time.perf_counter()
        features, _ = short_list_of(study, floors)
        count = features.shape[1]
        tried = [none, *(worth_with(features[:, [at]]) for at in range(count))]
        if count > 1:
            tried.append(worth_with(features))
        best = min(tried, key=lambda worth: worth["validation"])
        # The model without a feature is fitted anyway: each arm's count holds it, as the grid's.
        result[arm] = best | {"kept": count, "reads": best is not none,
                              "seconds": time.perf_counter() - started,
                              "fits": 2 + 2 * len(tried)}
    result["none"] = none
    if job["with_grid"]:
        started = time.perf_counter()
        features = grid.candidates_of(study)[1]
        tried = [none, *(worth_with(features[:, [at]]) for at in range(features.shape[1]))]
        best = min(tried, key=lambda worth: worth["validation"])
        result["grid"] = best | {"kept": int(best is not none), "reads": best is not none,
                                 "seconds": time.perf_counter() - started,
                                 "fits": 2 * len(tried)}
    return result
