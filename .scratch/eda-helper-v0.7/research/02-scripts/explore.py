"""After the grid beat the first rule: which cheap rule comes nearest to it, tried on the grid's own
Studies, which are for choosing only. short.py holds the one then tested on new ones. Run as
`python explore.py <results folder>`."""

from __future__ import annotations

import sys
from pathlib import Path

import ratios as r

import numpy as np
import pandas as pd
from scipy import stats

import grid
import run
import stage

from tools.side_by_side import run_side_by_side


def measure(job: dict, folder: Path) -> dict:
    """What each evidence, gate and length of list is worth: how many were listed, then the percent
    caught and the gain of the one Validation picks."""
    study = stage.study_of(job)
    table, target, units = study["table"], study["target"], study["units"]
    training, validation, _ = study["parts"]
    listed, features = grid.candidates_of(study)
    found = pd.DataFrame(listed, columns=["first", "second", "form"])
    for name, bent in (("line", False), ("bent", True)):
        design = r.additive_design_of(table, training, bent=bent)
        for part, rows in (("training", training), ("validation", validation)):
            found[f"{name} {part}"] = np.nan_to_num(r.slopes_of(
                target[rows], design[rows], features[rows], units[rows]))
    known = {}

    def worth_with(places: list[int]) -> dict[str, float]:
        key = tuple(sorted(map(int, places)))
        if key not in known:
            known[key] = r.worth_of(table, features[:, list(key)], target, study["expected"],
                                    study["parts"], is_yes_no=study["is_yes_no"])
        return known[key]

    out = {}
    for name in ("line", "bent"):
        slope = found[f"{name} training"].to_numpy()
        turned = np.sign(slope) * found[f"{name} validation"].to_numpy()
        adjusted = r.adjusted_of(2 * stats.norm.sf(np.abs(slope)))
        for level in (0.05, 0.10):
            sent = np.flatnonzero(adjusted <= level)
            passed = sent[r.adjusted_of(stats.norm.sf(turned[sent])) <= r.LEVEL]
            for length in (1, 3, 5, 10):
                top = passed[np.argsort(-np.abs(slope[passed]))][:length]
                tried = [worth_with([]), *(worth_with([at]) for at in top)]
                if len(top):
                    tried.append(worth_with(top))
                best = min(tried, key=lambda worth: worth["validation"])
                out[f"{name} gate {level} top {length}"] = [
                    len(top), best.get("best caught"), best["best gain"]]
    return {"pair": study["pair"], "out": out}


if __name__ == "__main__":
    run_side_by_side(run.grid_jobs("both ways, share | gate | bent slope"), measure,
                     Path(sys.argv[1]) / "explore", processes=run.PROCESSES, jobs_a_process=20)
