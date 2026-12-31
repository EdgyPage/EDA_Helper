"""What judges a small table: one Validation part, or every row in turn.

`python judges.py <out.json> <first seed> <tables a plan> <rows,rows> <kind,kind>`. On each planted
table of ticket 46's open plans the Target is drawn afresh on the same rows, from the truth's own
mean and noise. Two models are set side by side: a line in every Predictor, and the same with the
planted effect beside them. Each judge says which loses less, and whether it is sure of it, by 2
standard errors, a Unit at a time. Every judge reads the same rows and no more:

- `one part`: fitted on Training and judged on Validation, as the Toolbox does today;
- `folds`: Training and Validation as one, in five parts of whole Units; each part is judged by the
  fit on the other four;
- `folds, 3 times`: the same with the parts drawn three times, each row's losses averaged.

`right` is how often the judge prefers the planted effect, and `sure` how often it is sure of it.
`false` is how often it is sure of it where the Target was drawn from the plain lines instead, so
that the effect isn't there: what the judge must keep low."""

from __future__ import annotations

import quiet  # noqa: F401 - first

import json
import sys

import numpy as np

import fits
import hard46
from hard_studies import FAMILIES, hard_study
from model import plain

DRAWS = 60
FOLDS = 5


def tables(first: int, count: int, sizes: list[int], kinds: list[str]):
    """Each planted table asked for: what names it, and its study."""
    for number in range(count):
        for rows in sizes:
            for kind in kinds:
                for plan in hard46.open_plans():
                    family = hard46.FAMILY[plan]
                    if FAMILIES[family].kind == "nothing":
                        continue
                    seed = [first, list(FAMILIES).index(family), rows, number]
                    study = hard_study(seed, plan=plan, training=rows, **hard46.TYPES[kind])
                    yield {"plan": plan, "kind": kind, "rows": rows, "number": number}, study


def losses(designs, y, train, held, yes_no: bool) -> list[np.ndarray]:
    """What each design loses on the rows `held`, fitted on the rows `train`."""
    found = []
    for X in designs:
        beta = fits.fitted(X[train], y[train], yes_no)
        found.append(fits.lost(X[held] @ beta, y[held], yes_no))
    return found


def verdict(fall: np.ndarray, units: np.ndarray) -> tuple[bool, bool]:
    """Whether the second model loses less over all, and whether that is sure."""
    _, codes = np.unique(units, return_inverse=True)
    by_unit = np.bincount(codes, weights=fall)
    total, error = by_unit.sum(), by_unit.std(ddof=1) * np.sqrt(len(by_unit))
    return bool(total > 0), bool(total > 2 * error)


def folded(designs, y, units, yes_no: bool, rng, times: int) -> np.ndarray:
    """How much less the second model loses on each row, judged by fits that never read it."""
    names, codes = np.unique(units, return_inverse=True)
    fall = np.zeros(len(y))
    for _ in range(times):
        fold = rng.permutation(np.arange(len(names)) % FOLDS)[codes]
        for one in range(FOLDS):
            held = np.flatnonzero(fold == one)
            old, new = losses(designs, y, np.flatnonzero(fold != one), held, yes_no)
            fall[held] += (old - new) / times
    return fall


def judged(study, kind: str) -> dict[str, dict[str, float]]:
    """How often each judge is right, sure, and falsely sure, on one table's rows."""
    yes_no = kind != "number"
    whole = study.table.drop(columns="value")
    y = study.table["value"].to_numpy(float)
    training, validation = (np.arange(len(y))[study.parts[name]]
                            for name in ("training", "validation"))
    read = np.concatenate([training, validation])
    whole = hard46.filled(whole, whole.iloc[training])
    lines = plain(whole.iloc[training].reset_index(drop=True), y[training], yes_no)
    signal = np.asarray(study.truth.signal_of(study.table), float)
    mean = np.asarray(study.truth.expected_of(study.table), float)
    spread = 0.0 if yes_no else float(np.std(y[training] - mean[training]))
    design = lines.design(whole)[read]
    effect = (signal[read] - signal[read].mean()) / signal[read].std()
    designs = [design, np.column_stack([design, effect])]
    units = np.asarray(study.units)[read]
    first, rest = np.arange(len(training)), np.arange(len(training), len(read))
    rng = np.random.default_rng([57, len(y)])
    counts = {name: np.zeros(3) for name in ("one part", "folds", "folds, 3 times")}
    for true_mean, there in ((mean[read], True), (lines.mean(whole)[read], False)):
        for _ in range(DRAWS):
            drawn = (rng.random(len(read)) < true_mean).astype(float) if yes_no else (
                true_mean + spread * rng.normal(size=len(read)))
            if yes_no and min(drawn[first].sum(), (1 - drawn[first]).sum()) < FOLDS:
                continue
            old, new = losses(designs, drawn, first, rest, yes_no)
            found = {"one part": verdict(old - new, units[rest])}
            for name, times in (("folds", 1), ("folds, 3 times", 3)):
                found[name] = verdict(folded(designs, drawn, units, yes_no, rng, times), units)
            for name, (right, sure) in found.items():
                counts[name] += np.array([right, sure, 0]) if there else np.array([0, 0, sure])
    return {name: dict(zip(("right", "sure", "false"), (count / DRAWS).round(3).tolist(),
                           strict=True)) for name, count in counts.items()}


def main() -> None:
    """Write each table's judges as they are done."""
    out, first, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    sizes, kinds = [int(v) for v in sys.argv[4].split(",")], sys.argv[5].split(",")
    results = []
    for named, study in tables(first, count, sizes, kinds):
        results.append(named | judged(study, named["kind"]))
        with open(out, "w", encoding="utf-8") as file:
            json.dump(results, file)


if __name__ == "__main__":
    main()
