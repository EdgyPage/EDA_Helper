"""EDA Helper: put Raw data in, get a Report out in which every claim cites the Artifact
behind it, the file of the table, graph or test result that shows it.

Import it first, before numpy, pandas or any other library, as `import eda_helper as eh`.

Make or open a Study in a notebook of your own; each run then gets its own Workflow
notebook, in its folder, to run it from. Everything you call is one of these fourteen names:

- `eh.new_study(folder)` makes a Study, and `eh.open_study(folder)` opens one;
- a Study's `new_run(workflow, name)` starts a run of a Workflow, and its `open_run(name)`
  opens a run again;
- a run's `apply_edit(path)` applies an edit saved from the Dashboard, `go()` runs the
  Workflow until a Proposal needs your Decision, `decide(proposal_id, answer, reason=...)`
  gives one Decision, and `accept_all()` accepts every open Proposal that needs no reason,
  for a first pass;
- after a run, its `model(target, model, predictors="full")` loads one of the models the run
  fitted: the model's `card` is its Model card, and its `predict(path)` predicts on new Raw
  data;
- `eh.to_csv(clean_folder, csv_path)` writes a Clean dataset out as a CSV file;
- `eh.guide()` prints where the Statistics guide is;
- `eh.example_study(folder)` makes an example Study of made-up data to learn on.

Everything else is an edit to a run's Run file, `run.json` in its folder, which holds the
run's Objective (its question, its Targets and the Predictors offered for each), its settings
and your Decisions. Edit it in the Workflow notebook or the Dashboard.
"""

import os
import sys
import warnings

# The variables that set how many threads numpy's maths libraries start. Each thread reserves
# memory, so a library left to start one per CPU core can take over a gigabyte at import:
# the Toolbox sets each to 1 before anything imports numpy.
_THREAD_VARIABLES = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                     "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS")

if "numpy" in sys.modules:
    warnings.warn(
        "numpy was imported before eda_helper, so its maths libraries may have started one "
        "thread per CPU core, which can take far more memory than the Toolbox is built to "
        "stay within. Restart the kernel and import eda_helper first, before numpy, pandas, "
        "scipy, statsmodels or scikit-learn.", stacklevel=2)
for _variable in _THREAD_VARIABLES:
    os.environ[_variable] = "1"

# The five public names that are functions; the other nine are a Study's, a Run's and a fitted
# model's methods, and the fitted model's `card`.
# Imported only now, after the thread variables are set, since these files import numpy.
from .clean_dataset import to_csv  # noqa: E402
from .example import example_study  # noqa: E402
from .guide import guide  # noqa: E402
from .study import new_study, open_study  # noqa: E402

__all__ = ["example_study", "guide", "new_study", "open_study", "to_csv"]
