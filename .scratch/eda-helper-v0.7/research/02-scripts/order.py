"""Question 3: a transform before a ratio or after it, and a break on a ratio or on its parts.
The pair is told, so only the order is compared. One job is one Study."""

from __future__ import annotations

from pathlib import Path

import ratios as r

import numpy as np
import pandas as pd

from eda_helper.suite_transforms import fitted_power_of, straightened_values_of

from shaped_studies import columns_of

ROWS, VALIDATION, FRESH = 5000, 1666, 4000
PAIRS = (("amount", "hours"), ("distance_km", "hours"), ("amount", "amount_second"),
         ("amount", "items"))
OTHERS = ("price", "yield_percent", "defects")
# What the Target follows, from the two columns, the second held at its lowest 1%.
TRUTHS = {
    "plain": lambda a, b: a / b,
    "after: log": lambda a, b: np.log(a / b),
    "after: root": lambda a, b: np.sqrt(a / b),
    "after: levels off": lambda a, b: a / b / (np.median(a / b) + a / b),
    "before: root above": lambda a, b: np.sqrt(a) / b,
    "before: root below": lambda a, b: a / np.sqrt(b),
    "before: log above": lambda a, b: np.log1p(a / np.median(a)) / b,
    "break: bend on the ratio": lambda a, b: np.maximum(a / b - np.quantile(a / b, 0.7), 0),
    "break: jump on the ratio": lambda a, b: (a / b > np.quantile(a / b, 0.7)).astype(float),
    "break: bend above, then ratio": lambda a, b: np.maximum(a - np.median(a), 0) / b,
    "break: bend below, then ratio": lambda a, b: a / np.maximum(b, np.median(b)),
    "nothing": lambda a, b: np.zeros(len(a)),
}


def straightened_of(values: np.ndarray, training: np.ndarray) -> np.ndarray:
    return straightened_values_of(values, fitted_power_of(values[training], 0))


def arms_of(first: np.ndarray, second: np.ndarray, target: np.ndarray, training: np.ndarray
            ) -> dict[str, list[np.ndarray]]:
    """The features each arm adds to the raw columns, every constant learned on Training."""
    ratio = first / r.held_up(second, r.floor_of(second[training]))
    after = straightened_of(ratio, training)
    before = [straightened_of(values, training) for values in (first, second)]
    before_ratio = before[0] / r.held_up(before[1], r.floor_of(before[1][training]))
    floors = (r.floor_of(first[training]), r.floor_of(second[training]))
    plain = np.column_stack([np.ones(len(first)), first, second])
    seen = target[training]

    def knot_of(values: np.ndarray, design: np.ndarray) -> float:
        predicted = r.predicted_of(design, target, training, is_yes_no=False)
        return r.turning_point_of(values[training], seen - predicted[training])

    with_ratio = np.column_stack([plain, ratio])
    on_ratio, on_first, on_second = (knot_of(values, with_ratio)
                                     for values in (ratio, first, second))
    bent = np.maximum(ratio - on_ratio, 0)
    jumped = (ratio > on_ratio).astype(float)
    bent_first = np.maximum(first - knot_of(first, plain), 0)
    held_second = np.maximum(second, knot_of(second, plain))
    return {
        "nothing": [],
        "ratio": [ratio],
        "ratio, then straightened": [after],
        "ratio, and it straightened": [ratio, after],
        "straightened, then ratio": [before_ratio],
        "ratio, and the straightened's ratio": [ratio, before_ratio],
        "share": [r.form_of("share", first, second, floors)],
        "log ratio": [r.form_of("log ratio", first, second, floors)],
        "ratio, a bend on it": [ratio, bent],
        "ratio, a bend and a jump on it": [ratio, bent, jumped],
        "ratio, a bend on each part": [ratio, np.maximum(first - on_first, 0),
                                       np.maximum(second - on_second, 0)],
        "ratio, and ratios of bent parts": [
            ratio, bent_first / r.held_up(second, floors[1]),
            first / r.held_up(held_second, floors[1])],
    }


def measure(job: dict, folder: Path) -> dict:
    """What each arm is worth on fresh rows, to a line and to boosting."""
    is_yes_no = job["yes_no"]
    names = list(TRUTHS)
    rng = np.random.default_rng([202, 88, names.index(job["truth"]), int(is_yes_no),
                                 job["number"]])
    parts = r.parts_of(ROWS, VALIDATION, FRESH)
    columns = columns_of(parts[2][-1] + 1, rng)
    pair = PAIRS[job["number"] % len(PAIRS)]
    first, second = (columns[name] for name in pair)
    held = np.maximum(second, np.quantile(second, 0.01))
    form = TRUTHS[job["truth"]](first, held)
    target, expected = r.planted_target_of(form, 0.2, rng, is_yes_no=is_yes_no)
    table = pd.DataFrame({name: columns[name] for name in (*pair, *OTHERS)})
    worth, costs = {}, {}
    for name, features in arms_of(first, second, target, parts[0]).items():
        made = np.column_stack(features) if features else np.empty((len(target), 0))
        line, _ = r.model_inputs_of(table, made, parts[0])
        costs[name] = r.training_cost_of(line[parts[0]], target[parts[0]])
        worth[name] = r.worth_of(table, made, target, expected, parts, is_yes_no=is_yes_no)
    worth["told"] = r.worth_of(table, form[:, None], target, expected, parts,
                               is_yes_no=is_yes_no)
    return {"pair": pair, "worth": worth, "costs": costs}
