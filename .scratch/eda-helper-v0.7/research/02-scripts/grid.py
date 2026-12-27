"""The naive grid on the stage's own Studies, beside a rule: every pair, every form and every order
(a ratio straightened after it is made, or made of straightened columns), each fitted in both small
models and the best taken by Validation. Asked for by the user after the main run began."""

from __future__ import annotations

import time
from itertools import combinations
from pathlib import Path

import ratios as r

import numpy as np
import pandas as pd

import order
import stage


def candidates_of(study: dict) -> tuple[list[tuple[str, str, str]], np.ndarray]:
    """Each candidate's pair and form, and its values: the four forms, then the ratio both ways
    straightened after, and made of the straightened columns."""
    table, training = study["table"], study["parts"][0]
    values = {name: table[name].to_numpy() for name in table if table[name].dtype == float}
    straight = {name: order.straightened_of(held, training) for name, held in values.items()}
    listed, made = [], []
    for pair in combinations(sorted(values), 2):
        for form in r.FORMS:
            raw = r.form_of(form, *(values[name] for name in pair),
                            tuple(r.floor_of(values[name][training]) for name in pair))
            listed.append((*pair, form))
            made.append(raw)
            if form in ("ratio", "reverse"):
                before = r.form_of(form, *(straight[name] for name in pair), tuple(
                    r.floor_of(straight[name][training]) for name in pair))
                listed += [(*pair, f"{form}, then straightened"),
                           (*pair, f"straightened, then {form}")]
                made += [order.straightened_of(raw, training), before]
    return listed, np.column_stack(made)


def quick_kept_of(study: dict, rule: str) -> np.ndarray:
    """The features a gated rule keeps, from the two additive fits alone."""
    table, target, units = study["table"], study["target"], study["units"]
    training, validation, _ = study["parts"]
    values = {name: table[name].to_numpy() for name in table if table[name].dtype == float}
    floors = {name: r.floor_of(held[training]) for name, held in values.items()}
    listed = [(first, second, form) for first, second in combinations(sorted(values), 2)
              for form in r.FORMS]
    features = np.column_stack([r.form_of(form, values[first], values[second],
                                          (floors[first], floors[second]))
                                for first, second, form in listed])
    found = pd.DataFrame(listed, columns=["first", "second", "form"])
    design = r.additive_design_of(table, training, bent=True)
    for name, rows in (("training", training), ("validation", validation)):
        found[f"slope {name}"] = np.nan
        found[f"bent {name}"] = r.slopes_of(target[rows], design[rows], features[rows],
                                            units[rows])
    found["rank"], found["p loss"], found["p square"] = 1, 1.0, 1.0
    return features[:, stage.rules_of(found)[rule]]


def measure(job: dict, folder: Path) -> dict:
    """What the grid's pick, the grid held to today's proof, and the rule are worth, with the
    fits and seconds each took."""
    study = stage.study_of(job)
    training, validation, _ = study["parts"]
    is_yes_no = study["is_yes_no"]

    def worth_with(features: np.ndarray) -> dict[str, float]:
        return r.worth_of(study["table"], features, study["target"], study["expected"],
                          study["parts"], is_yes_no=is_yes_no)

    none = worth_with(np.empty((len(study["target"]), 0)))
    started = time.perf_counter()
    kept = quick_kept_of(study, job["rule"])
    chosen = worth_with(kept)
    chosen_seconds = time.perf_counter() - started
    started = time.perf_counter()
    listed, features = candidates_of(study)
    tried = [worth_with(features[:, [at]]) for at in range(len(listed))]
    best = min([none, *tried], key=lambda worth: worth["validation"])
    grid_seconds = time.perf_counter() - started
    gains = []
    for at, (first, second, _) in enumerate(listed):
        mains = np.column_stack([np.ones(len(study["target"])),
                                 study["table"][[first, second]].to_numpy()])
        gains.append(r.loss_gains_of(study["target"], mains, features[:, [at]], training,
                                     validation, is_yes_no=is_yes_no)[0])
    p_values = r.bootstrap_p_of(np.column_stack(gains), study["units"][validation], 0)
    passed = r.adjusted_of(p_values) <= r.LEVEL
    return {"pair": study["pair"], "none": none, "chosen": chosen, "chosen_kept": kept.shape[1],
            "chosen_seconds": chosen_seconds, "chosen_fits": 2 + 2, "grid": best,
            "grid_is_none": best is none, "grid_seconds": grid_seconds,
            "grid_fits": 2 * (len(listed) + 1), "proved": worth_with(features[:, passed]),
            "proved_kept": int(passed.sum()),
            "proved_fits": 2 * len(listed) + 2}
