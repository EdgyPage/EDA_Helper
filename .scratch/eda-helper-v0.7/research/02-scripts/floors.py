"""Question 1: the floor below the line. One job is one Study: a planted rate over one of ten low
columns, with stray values or none, read by a line, neighbours and a linear support vector model
with the ratio made by each floor."""

from __future__ import annotations

from pathlib import Path

import ratios as r

import numpy as np
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.svm import LinearSVC, LinearSVR

ROWS, VALIDATION, FRESH = 1200, 400, 4000
# Ten kinds of column below the line: 0.6's nine, with its column of few values first, and one
# more of few values that holds zeros.
KINDS = ("few values", "few values and zeros", "a quarter zeros", "over half zeros",
         "long tail", "longer tail", "crosses 0", "two humps", "far from 0", "outliers")
STRAYS = {"none": 0.0, "1 in 1,000": 0.001, "3 in 100": 0.03}
STRAY_SIZE = 1e-6
# What the process divides by where the column is low: at least its lowest 1% of ordinary sizes;
# the value there was before it was lost, an ordinary one; or a small amount always added.
TRUTHS = ("held at the lowest 1%", "lost values are ordinary", "a little always added")


def low_column_of(kind: str, rows: int, rng: np.random.Generator) -> np.ndarray:
    """One column of the kind, before any stray value."""
    if kind == "few values":
        return rng.choice([5.0, 10.0, 15.0, 20.0, 50.0], size=rows, p=[.5, .2, .15, .1, .05])
    if kind == "few values and zeros":
        return rng.choice([0.0, 1.0, 2.0, 3.0, 5.0], size=rows, p=[.05, .5, .25, .15, .05])
    if kind == "a quarter zeros":
        return rng.negative_binomial(1.2, 0.3, rows).astype(float)
    if kind == "over half zeros":
        return np.where(rng.random(rows) < 0.55, 0.0, rng.poisson(2.0, rows) + 1.0)
    if kind == "long tail":
        return rng.lognormal(6, 0.8, rows)
    if kind == "longer tail":
        return rng.lognormal(2, 1.5, rows)
    if kind == "crosses 0":
        return rng.lognormal(5, 0.8, rows) - rng.lognormal(4.5, 0.8, rows)
    if kind == "two humps":
        return np.where(rng.random(rows) < 0.4, rng.normal(85, 4, rows), rng.normal(20, 3, rows))
    if kind == "far from 0":
        return rng.normal(500, 25, rows)
    values = rng.normal(5, 0.4, rows)
    return np.where(rng.random(rows) < 0.02, values * rng.uniform(5, 200, rows), values)


def floors_of(seen: np.ndarray) -> dict[str, float]:
    """Each floor measured, learned on the Training values `seen`."""
    sizes = r.sizes_of(seen)
    lowest = float(np.quantile(sizes, 0.01))
    floors = {f"{multiple} robust SD": r.floor_of(seen, multiple)
              for multiple in (1.0, 1.5, 2.0, 2.5, 3.0)}
    floors["lowest 1%"] = lowest
    floors["lowest 5%"] = float(np.quantile(sizes, 0.05))
    floors["a tenth of the median"] = float(np.median(sizes)) / 10
    floors["a quarter of the median"] = float(np.median(sizes)) / 4
    floors["0.1 plain SD"] = max(float(seen.std()) / 10, 1e-12)
    floors["higher of 2 SD and lowest 1%"] = max(floors["2.0 robust SD"], lowest)
    floors["1e-9"] = 1e-9
    return floors


def predicted_with(columns: np.ndarray, target: np.ndarray, parts: tuple[np.ndarray, ...], *,
                is_yes_no: bool) -> list[np.ndarray]:
    """What the three models that read size predict on Validation, then on fresh rows."""
    training = parts[0]
    fresh = np.concatenate(parts[1:])
    line = r.predicted_of(np.column_stack([np.ones(len(target)), columns]), target, training,
                          is_yes_no=is_yes_no)[fresh]
    centre, spread = columns[training].mean(axis=0), columns[training].std(axis=0)
    scaled = (columns - centre) / np.where(spread > 0, spread, 1)
    seen, fresh_rows = scaled[training], scaled[fresh]
    if is_yes_no:
        labels = target[training] > 0.5
        near = KNeighborsClassifier(25).fit(seen, labels).predict_proba(fresh_rows)[:, 1]
        near = np.clip(near, 0.01, 0.99)
        support = LinearSVC(C=0.1, random_state=0).fit(seen, labels)
        # The margin as a chance, by a Logit on Training, as the Toolbox calibrates one.
        margin = support.decision_function(scaled)
        wide = r.predicted_of(np.column_stack([np.ones(len(target)), margin]), target, training,
                              is_yes_no=True)[fresh]
    else:
        near = KNeighborsRegressor(25).fit(seen, target[training]).predict(fresh_rows)
        support = LinearSVR(C=0.1, random_state=0, max_iter=5000).fit(seen, target[training])
        wide = support.predict(fresh_rows)
    return [line, near, wide]


def measure(job: dict, folder: Path) -> dict:
    """The gain of the ratio with each floor over the same models without it, in points of the
    baseline's loss."""
    is_yes_no = job["yes_no"]
    rng = np.random.default_rng([202, 77, KINDS.index(job["kind"]),
                                 list(STRAYS).index(job["strays"]), TRUTHS.index(job["truth"]),
                                 int(is_yes_no), job["number"]])
    parts = r.parts_of(ROWS, VALIDATION, FRESH)
    total = parts[2][-1] + 1
    above = rng.lognormal(6, 0.7, total)
    below = low_column_of(job["kind"], total, rng)
    ordinary = below.copy()
    is_low = ordinary == 0
    if job["truth"] == "lost values are ordinary" and is_low.any():
        ordinary[is_low] = rng.choice(ordinary[~is_low], size=int(is_low.sum()))
    is_stray = rng.random(total) < STRAYS[job["strays"]]
    before = ordinary
    below = np.where(is_stray, below * STRAY_SIZE, below)
    sizes = np.abs(before[before != 0])
    if job["truth"] == "a little always added":
        sign = np.where(before < 0, -1.0, 1.0)
        divisor = sign * (np.abs(before) + 0.2 * np.median(sizes))
    else:
        divisor = r.held_up(before, float(np.quantile(sizes, 0.01)))
    if job["truth"] == "held at the lowest 1%":
        # A stray row is as high as the lowest ordinary value makes it.
        divisor = r.held_up(below, float(np.quantile(sizes, 0.01)))
    form = above / divisor
    target, expected = r.planted_target_of(form, 0.2, rng, is_yes_no=is_yes_no)
    other = rng.normal(size=total)
    raw = np.column_stack([above, below, other])
    training, _, fresh = parts
    level = target[training].mean() if is_yes_no else np.median(target[training])
    base = r.losses_of(target[fresh], np.full(FRESH, level), is_yes_no=is_yes_no).mean()
    gains, validated, caught, slopes = {}, {}, {}, {}

    def losses_with(columns: np.ndarray, name: str) -> list[float]:
        """The three models' fresh losses; their Validation losses and percent caught are kept
        by the floor's name."""
        found = predicted_with(columns, target, parts, is_yes_no=is_yes_no)
        known = target[parts[1]]
        validated[name] = [float(r.losses_of(known, values[:VALIDATION],
                                             is_yes_no=is_yes_no).mean()) for values in found]
        truth = expected[fresh]
        caught[name] = [float(100 * (1 - np.mean((truth - values[VALIDATION:]) ** 2)
                                     / truth.var())) for values in found]
        return [float(r.losses_of(target[fresh], values[VALIDATION:],
                                  is_yes_no=is_yes_no).mean()) for values in found]

    plain = losses_with(raw, "none")
    for name, floor in floors_of(below[training]).items():
        ratio = above / r.held_up(below, floor)
        found = losses_with(np.column_stack([raw, ratio]), name)
        beside = np.column_stack([np.ones(ROWS), raw[training]])
        slopes[name] = float(np.nan_to_num(r.slopes_of(
            target[training], beside, ratio[training][:, None], training)[0]))
        gains[name] = [100 * (one - other) / base for one, other in zip(plain, found)]
    share = r.form_of("share", above, below, (1.0, 1.0))
    found = losses_with(np.column_stack([raw, share]), "the share, no floor")
    gains["the share, no floor"] = [100 * (one - other) / base
                                    for one, other in zip(plain, found)]
    return {"gains": gains, "validation": validated, "caught": caught,
            "slopes": slopes}
