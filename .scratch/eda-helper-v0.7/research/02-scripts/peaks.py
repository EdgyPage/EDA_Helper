"""Question 5: a load relative to its own site's usual peak. Which statistic is the peak, and
what a site never seen gets. One job is one Study of 12 sites, 2 of them only in the fresh rows,
the rest of very different sizes."""

from __future__ import annotations

from pathlib import Path

import ratios as r

import numpy as np
import pandas as pd

ROWS, VALIDATION, FRESH = 4000, 1333, 6000
SITES, UNSEEN = 12, 2
SMALL_SITE = 40
STATISTICS = ("max", "99th", "95th", "90th", "75th", "median", "mean", "2 robust SD above",
              "95th, held to the rest")
# How many rows of the all-sites level a small site's own peak is mixed with, in the last one.
HELD_BY = 20
# The most a relative load can be in the arm that holds it: half as much again as the peak.
CEILING = 1.5
# Every site as busy as the next, or some seldom near their limit. A bend at 70% of the load a
# site can hold, or at its own 70th percentile. Nothing, or a line in the raw load.
BUSY = ("alike", "different")
TRUTHS = ("share of capacity", "share of own usual peak", "nothing", "a line in the load")


def peak_of(values: np.ndarray, statistic: str) -> float:
    """One site's peak, from its Training rows."""
    if statistic == "2 robust SD above":
        logs = np.log(r.sizes_of(values))
        middle = np.median(logs)
        return float(np.exp(middle + 2 * 1.4826 * np.median(np.abs(logs - middle))))
    if statistic in ("max", "mean", "median"):
        return float(getattr(np, statistic)(values))
    return float(np.percentile(values, float(statistic[:2])))


def relative_of(load: np.ndarray, site: np.ndarray, training: np.ndarray, statistic: str,
                unseen: str) -> np.ndarray:
    """The load over its site's peak. A site not in Training gets the middle of the sites' peaks
    ("middle peak"), the peak of all Training rows ("all rows"), or the middle relative load
    whatever its own ("no answer")."""
    own = pd.Series(load[training]).groupby(site[training])
    name = "95th" if statistic.startswith("95th") else statistic
    peaks = own.apply(lambda values: peak_of(values.to_numpy(), name))
    if statistic == "95th, held to the rest":
        middle = np.log(peaks).median()
        counts = own.size()
        peaks = np.exp((counts * np.log(peaks) + HELD_BY * middle) / (counts + HELD_BY))
    peaks = peaks.where(peaks > 0, float(peaks[peaks > 0].median()))
    fallback = {"middle peak": float(peaks.median()), "no answer": np.nan,
                "all rows": peak_of(load[training], name)}[unseen]
    relative = load / pd.Series(site).map(peaks).fillna(fallback).to_numpy()
    return np.where(np.isnan(relative), np.median(relative[training]), relative)


def measure(job: dict, folder: Path) -> dict:
    """What each peak is worth to a line with one bend, and to boosting for three of them."""
    is_yes_no, truth = job["yes_no"], job["truth"]
    rng = np.random.default_rng([202, 99, TRUTHS.index(truth), BUSY.index(job["busy"]),
                                 int(job["strays"]), int(is_yes_no), job["number"]])
    parts = r.parts_of(ROWS, VALIDATION, FRESH)
    total = parts[2][-1] + 1
    shares = 0.65 ** np.arange(SITES - UNSEEN)
    site = rng.choice(SITES - UNSEEN, size=total, p=shares / shares.sum())
    fresh = parts[2]
    site[fresh[:FRESH // 2]] = rng.integers(SITES, size=FRESH // 2)
    order = rng.permutation(SITES)
    capacity = rng.lognormal(4.5, 0.8, SITES)
    level = np.full(SITES, 0.55)
    if job["busy"] == "different":
        level = np.linspace(0.3, 0.75, SITES)[order]
    use = rng.beta(6 * level[site], 6 * (1 - level[site]))
    peak = capacity.copy()
    if truth == "share of own usual peak":
        for place in range(SITES):
            sample = rng.beta(6 * level[place], 6 * (1 - level[place]), 20000)
            peak[place] *= np.quantile(sample, 0.95)
    load = capacity[site] * use
    relative = load / peak[site]
    if truth == "nothing":
        form = np.zeros(total)
    elif truth == "a line in the load":
        form = load.copy()
    else:
        form = np.maximum(relative - np.quantile(relative[parts[0]], 0.7), 0)
    if job["strays"]:
        load = np.where(rng.random(total) < 0.005, load * rng.uniform(5, 20, total), load)
    target, expected = r.planted_target_of(form, 0.2, rng, is_yes_no=is_yes_no)
    table = pd.DataFrame({"load": load, "other": rng.normal(size=total),
                          "site": pd.Series(site).map(lambda at: f"s{at}").astype(object)})
    training, validation, _ = parts
    sizes = np.bincount(site[training], minlength=SITES)
    groups = {"seen": sizes[site[fresh]] > 0, "small": (sizes[site[fresh]] > 0)
              & (sizes[site[fresh]] <= SMALL_SITE), "unseen": sizes[site[fresh]] == 0}
    base_level = target[training].mean() if is_yes_no else np.median(target[training])

    def scores_of(features: np.ndarray, *, boosting: bool) -> dict[str, float]:
        line, inputs = r.model_inputs_of(table, features, training)
        found = {"line": r.predicted_of(line, target, training, is_yes_no=is_yes_no)}
        if boosting:
            found["boosted"] = r.boosted_of(inputs, target, training, is_yes_no=is_yes_no)
        scores = {}
        for model, values in found.items():
            for group, rows in groups.items():
                at = fresh[rows]
                if not len(at):
                    continue
                loss = r.losses_of(target[at], values[at], is_yes_no=is_yes_no).mean()
                base = r.losses_of(target[at], np.full(len(at), base_level),
                                   is_yes_no=is_yes_no).mean()
                scores[f"{model} {group}"] = float(100 * (1 - loss / base))
            scores[f"{model} validation"] = float(r.losses_of(
                target[validation], values[validation], is_yes_no=is_yes_no).mean())
            real = expected[fresh[groups["seen"]]]
            if real.std() > 1e-9:
                missed = np.mean((real - values[fresh[groups["seen"]]]) ** 2)
                scores[f"{model} caught"] = float(100 * (1 - missed / real.var()))
        return scores

    def with_bend_of(values: np.ndarray) -> np.ndarray:
        """The feature and one bend, where the line's misses turn."""
        line, _ = r.model_inputs_of(table, values[:, None], training)
        missed = target - r.predicted_of(line, target, training, is_yes_no=False)
        knot = r.turning_point_of(values[training], missed[training])
        return np.column_stack([values, np.maximum(values - knot, 0)])

    worth = {"load alone": scores_of(with_bend_of(load)[:, 1:], boosting=True)}
    slopes, costs = {}, {}

    def keep(name: str, values: np.ndarray, *, boosting: bool) -> None:
        """Score one relative load with its bend, and note what it costs on Training."""
        features = with_bend_of(values)
        line, _ = r.model_inputs_of(table, features, training)
        costs[name] = r.training_cost_of(line[training], target[training])
        worth[name] = scores_of(features, boosting=boosting)

    alone, _ = r.model_inputs_of(table, with_bend_of(load)[:, 1:], training)
    costs_alone = r.training_cost_of(alone[training], target[training])
    design = r.additive_design_of(table, training, bent=True)
    for statistic in STATISTICS:
        values = relative_of(load, site, training, statistic, "middle peak")
        keep(statistic, values, boosting=statistic in ("max", "95th", "median"))
        held = np.minimum(relative_of(load, site, training, statistic, "no answer"), CEILING)
        keep(f"{statistic}, held, no answer", held, boosting=False)
        slopes[statistic] = [float(np.nan_to_num(r.slopes_of(
            target[rows], design[rows], values[rows][:, None], np.arange(len(rows)))[0]))
            for rows in (training, validation)]
    values = np.minimum(relative_of(load, site, training, "95th", "middle peak"), CEILING)
    worth["95th, held to 1.5 peaks"] = scores_of(with_bend_of(values), boosting=True)
    for unseen in ("all rows", "no answer"):
        values = relative_of(load, site, training, "95th", unseen)
        worth[f"95th, a new site: {unseen}"] = scores_of(with_bend_of(values), boosting=False)
    told = np.maximum(relative - np.quantile(relative[training], 0.7), 0)
    worth["told"] = scores_of(np.column_stack([relative, told]), boosting=False)
    return {"worth": worth, "slopes": slopes, "costs": costs, "cost_alone": costs_alone, "small_rows": int(groups["small"].sum())}
