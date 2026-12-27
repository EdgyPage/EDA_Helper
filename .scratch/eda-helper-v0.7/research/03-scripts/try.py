"""Development: try sets of rules on development seeds, which start with 30.

    python try.py <results folder> <Studies a cell> <set of cells> <processes> [first number]
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure import ROOT, measured  # noqa: E402

sys.path.insert(0, str(ROOT))
from tools.side_by_side import run_side_by_side  # noqa: E402

CHAINS = ("log", "inverse", "square", "inverse, root", "log, hinge", "hinge, root",
          "exp, inverse, square", "exp, inverse, hinge", "inverse, hinge, root")
BREAKS = ("one bend", "late bend", "two bends", "three bends", "one jump", "late jump",
          "two jumps", "three jumps", "bend and jump")
CELLS = {
    "marks": [{"plan": p, "target_type": t} for p in (*CHAINS, *BREAKS, "line", "queue")
              for t in ("numeric", "boolean")],
    "nothing": [{"plan": "nothing", "target_type": t} for t in ("numeric", "boolean")]
    + [{"plan": "nothing", "target_type": "boolean", "yes_share": 0.1},
       {"plan": "nothing", "rows_a_unit": 4}, {"plan": "nothing", "noise": "skewed"},
       {"plan": "line", "noise": "skewed"}, {"plan": "line", "noise": "spreading"},
       {"plan": "line"}, {"plan": "line", "target_type": "boolean"},
       {"plan": "bend faked by averaging"}, {"plan": "store levels"},
       {"plan": "line", "rows_a_unit": 4}],
    "passes": [{"plan": p, "target_type": "boolean", "share": s} for p in ("late jump", "late bend", "one jump", "one bend")
               for s in (0.2, 0.5)] + [{"plan": p, "target_type": "boolean"} for p in ("two bends", "line", "nothing")],
    "hard": [{"plan": p} | more for p in ("log", "one bend", "two bends", "one jump", "three jumps")
             for more in ({"noise": "skewed"}, {"noise": "spreading"}, {"rows_a_unit": 4},
                          {"rows_a_unit": 4, "target_type": "boolean"},
                          {"target_type": "boolean", "yes_share": 0.1}, {"rows": 1200})],
}

if __name__ == "__main__":
    folder, count, cells, processes = sys.argv[1:5]
    first = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    rules = json.loads((Path(folder) / "rules.txt").read_text())
    jobs = {}
    for i, cell in enumerate(CELLS[cells]):
        for number in range(first, first + int(count)):
            jobs[f"{cells}-{i:02d}-{number:03d}"] = cell | {"first": 30, "number": number, "rules": rules}
    run_side_by_side(jobs, measured, Path(folder), processes=int(processes), jobs_a_process=40)
