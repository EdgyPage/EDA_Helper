"""Asked after the main run: does holding a curved scale at Training's range mend the worst predictions?

    python guarded.py <results folder> <processes>
    python guarded.py <results folder> <processes> <main run's folder>      prints both

The main run's Studies with a planted shape, by the same procedure. Only predicting changes: where a Predictor's
scale isn't a line, a value past Training's lowest or highest counts as that one."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure  # noqa: E402
import shapes  # noqa: E402
from cells import BREAKS, CHAINS, jobs  # noqa: E402

sys.path.insert(0, str(measure.ROOT))
import numpy as np  # noqa: E402

from summary import mean_of  # noqa: E402
from tools.side_by_side import results_in, run_side_by_side  # noqa: E402

FIND = shapes.shapes_of


def held(table, y, codes, rules):
    result = FIND(table, y, codes, rules)
    curved = [k for k, shape in result.cost["shapes"].items() if shape.scale.family != "line"]
    predict = result.predict
    result.predict = lambda now: predict(now.assign(**{
        k: now[k].clip(table[k].min(), table[k].max()) for k in curved}))
    return result


def guarded(job: dict, folder: Path) -> dict:
    measure.shapes_of = held
    try:
        return measure.measured(job | {"rules": {"chosen": {}}}, folder)
    finally:
        measure.shapes_of = FIND


if __name__ == "__main__":
    folder, processes = Path(sys.argv[1]), int(sys.argv[2])
    blocks = ("mark", "units4")
    listed = {name: job for name, job in jobs(303).items()
              if job["cell"].split("=")[0] in blocks and job["plan"] in (*CHAINS, *BREAKS)}
    if len(sys.argv) < 4:
        run_side_by_side(listed, guarded, folder, processes=processes, jobs_a_process=100)
    else:
        after, before = results_in(folder), results_in(Path(sys.argv[3]))
        for block in blocks:
            names = [n for n in after if listed[n]["cell"].startswith(block + "=")]
            a, b = ([r[n]["chosen"]["caught"] for n in names] for r in (after, before))
            print(f"| {block} | {len(names)} | {mean_of(b)} | {min(b):.0f} | {mean_of(a)} | {min(a):.0f} | {max(np.abs(np.subtract(a, b))):.1f} |")
