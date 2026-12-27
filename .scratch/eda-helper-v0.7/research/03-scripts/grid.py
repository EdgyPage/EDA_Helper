"""The rival of ticket 03: the naive grid, on the main run's own Studies.

    python grid.py <results folder> <processes> [first seed number, 303] [Studies a cell]

For every Predictor, whatever the gate says, every transform chain of up to three steps, and every
scale of `shapes.py`, has a full break search of its own: bends, jumps and both at every whole
percentile, all moved together. The winner is chosen by the same criterion and counts as a find by the same
gate, and the final model is made the same way. So only the search differs. The chains use
the generator's own steps, so the grid holds the very curves that were planted."""

from __future__ import annotations

import itertools
import sys
from dataclasses import dataclass, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure  # noqa: E402
import shapes  # noqa: E402
from cells import BREAKS, CHAINS, TYPES  # noqa: E402

sys.path.insert(0, str(measure.ROOT))
import numpy as np  # noqa: E402

from adversarial_studies import chain_of  # noqa: E402
from tools.side_by_side import run_side_by_side  # noqa: E402

STEPS = ("log", "root", "inverse", "square", "exp")
SAME_CURVE = 0.999
UNGATED: list[bool] = []


@dataclass(frozen=True)
class Chain:
    """A chain of steps, its constants learned from one column, on a standard scale."""

    family: str
    learned: object
    centre: float
    spread: float
    constant: float = 0.0

    def of(self, x: np.ndarray) -> np.ndarray:
        with np.errstate(all="ignore"):
            values = (self.learned(x) - self.centre) / self.spread
        return np.nan_to_num(values, nan=0.0, posinf=0.0, neginf=0.0)

    @property
    def name(self) -> str:
        return self.family


def every_scale(x: np.ndarray) -> list:
    """Every different curve among the chains and the scales of `shapes.py`; two that go together
    above `SAME_CURVE` count once."""
    found, drawn = [], [(x - x.mean()) / x.std()]

    def add(scale, values) -> None:
        if not np.isfinite(values).all() or values.std() < 1e-9 * (abs(values.mean()) + 1e-9):
            return
        z = (values - values.mean()) / values.std()
        if max(abs(float(np.mean(z * one))) for one in drawn) < SAME_CURVE:
            drawn.append(z)
            found.append(scale)

    steps = (*STEPS, "queue") if x.min() >= 0 and x.max() < 1 else STEPS
    for length in (1, 2, 3):
        for chain in itertools.product(steps, repeat=length):
            with np.errstate(all="ignore"):
                learned = chain_of(chain, x)
                values = learned(x)
            if np.isfinite(values).all():
                add(Chain(", ".join(chain), learned, float(values.mean()),
                          float(values.std()) or 1.0), values)
    for scale in shapes.scales_for(x):
        add(scale, scale.of(x))
    return found


class GridPredictor(shapes._OnePredictor):
    """One Predictor's shape by the grid."""

    def __init__(self, x, A, work, codes, rules):
        super().__init__(x, A, work, codes, replace(rules, counting="criterion"))
        rows = np.unique((np.arange(1, 100) / 100 * len(x)).astype(int))
        # A place on the grid is the last row of the value found there.
        ends = np.searchsorted(self.xs, self.xs[rows], side="right") - 1
        on_grid = np.zeros(len(x), dtype=bool)
        on_grid[ends] = True
        self.scan.allowed &= on_grid
        self.places = self.xs[np.flatnonzero(self.scan.allowed)]

    def _best_place(self, shape, kinds=("bend", "jump", "both")):
        self.fits += len(kinds) * len(self.places)
        return super()._best_place(shape, kinds)

    def search(self):
        most = len(self.x) if self.rules.most_breaks is None else self.rules.most_breaks
        for scale in [shapes.Scale(), *every_scale(self.x)]:
            self.grow(shapes.Shape(scale), most)
        best = min(self.tried.values(), key=lambda t: t.criterion).shape
        for i in range(len(best.breaks)):
            for kind in ("root", "root before"):
                for place in self.places:
                    breaks = [*best.breaks[:i], (kind, float(place)), *best.breaks[i + 1:]]
                    self.try_(replace(best, breaks=tuple(sorted(breaks, key=lambda b: b[1]))))
        best = min(self.tried.values(), key=lambda t: t.criterion).shape
        UNGATED.append(best.kind != "line")
        return best, False


ONE_PREDICTOR = shapes._OnePredictor


def compared(job: dict, folder: Path) -> dict:
    """The procedure and the grid on one Study, one after the other."""
    job = job | {"rules": {"chosen": {}}}
    out = measure.measured(job, folder)
    UNGATED.clear()
    shapes._OnePredictor = GridPredictor
    try:
        out["grid"] = measure.measured(job | {"rules": {"grid": {"everything": True}}}, folder)["grid"]
    finally:
        shapes._OnePredictor = ONE_PREDICTOR
    out["grid"]["ungated"] = any(UNGATED)
    return out


def jobs(first: int, share: float = 1.0) -> dict[str, dict]:
    """The first Studies of the main run's cells, by the main run's own numbers."""
    planted = (*CHAINS, *BREAKS)
    cells = [({"plan": plan}, 5) for plan in (*planted, "queue", "line")]
    cells += [({"plan": "nothing"}, 20)]
    cells += [({"plan": plan, "rows": 1200}, 3) for plan in planted]
    cells += [({"plan": plan, "share": size}, 2) for plan in planted for size in (0.05, 0.5)]
    listed = {}
    for i, (cell, count) in enumerate(cells):
        for kind in TYPES:
            for number in range(max(int(count * share), 1)):
                listed[f"{number:03d}-{i:03d}-{kind}"] = cell | {
                    "target_type": kind, "first": first, "number": number}
    return dict(sorted(listed.items()))


if __name__ == "__main__":
    folder, processes = Path(sys.argv[1]), int(sys.argv[2])
    first = int(sys.argv[3]) if len(sys.argv) > 3 else 303
    listed = jobs(first, float(sys.argv[4]) if len(sys.argv) > 4 else 1.0)
    print(len(listed), "Studies", flush=True)
    run_side_by_side(listed, compared, folder, processes=processes, jobs_a_process=20)
