# The Model library panel

Type: task
Status: open
Blocked by: 12, 18, 22, 32

## What to build

D12 Q1 to Q3 with its Comments (the prototype on `prototype/12-16-dashboard-panels`, found usable
by the user) and D01 Q17: the Dashboard's suite panel shows the Model library.

- **What the page embeds** (D12 Q1): the Model library's rows from `rules.json`; when the page is
  written (`new_run`, `apply_edit`, `go()`, ticket 22), Python adds each model's units of work
  and memory at default settings for each Target at this run's sizes, and, where the Study has
  earlier runs, the models step's seconds per unit; the page shows "about 4 minutes" or a share
  of the work, as the Run plan does.
- **The page works out cost and memory** from the shared cost data when settings change (D12
  Comments): one JavaScript evaluator, held to `costs.py` by the parity test (G3).
- **Ticking** (D12 Q2): a three-way switch: "The defaults" (the always-run models plus any you
  tick, writing `suite.add`), "Only the ticked models" (`suite.only` as a list), "The best of
  each family from the latest run" (`suite.only: "best"`, round 9's Q8). Ticking a proposed model
  fits it without waiting for its check, and the panel says so; a model listed under both is a
  warning and written once.
- **Each row** (D12 Q3 as changed): per Target, "fits" or "doesn't fit: Target is a count"; a
  model that fits no Target can be ticked, with a warning that it will be skipped; out rows in a
  closed "Not offered" list with their reasons and what to run instead; a ticked model (and an
  always-run one, through a Settings button) opens its settings with default, range and stated
  effect; a value outside its range is kept with a warning; memory over 600 MB and over 1 GB
  warns, naming the setting to lower.

## Files

- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_dashboard.py`

## Implements

D12 Q1, Q2, Q3 and Comments; D01 Q17; round 9's Q8 (the "best" choice's words).

## Done when

- Each switch writes the Run file the Python check accepts, and the parity test holds the page's
  cost and memory to `costs.py` on every row at two settings.
- The page never refuses (D12 Q3): a test drives every warning the panel names.
- The page passes the page checks and loads nothing from outside its file.
- The panel is what a user sees: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments
