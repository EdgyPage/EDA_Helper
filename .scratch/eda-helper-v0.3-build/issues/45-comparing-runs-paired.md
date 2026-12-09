# Comparing runs: the paired difference

Type: task
Status: open
Blocked by: G21 (the user, 2026-12-08: G21 has the runner compute the paired difference, so comparing.py loads no model and needs nothing from 40)

## What to build

D45 Q23 and Q24: beyond 0.2's side-by-side (v02b-27), a paired difference when two runs read
the same data the same way.

- **When** (Q23): only when both runs read the same Clean dataset version and the same Split
  (the same part per row).
- **What** (Q23): each Target's best model in each run, plus every model present in both runs
  under the same name and Predictor list.
- **How** (Q23): both runs' saved models predict the same Validation rows, computed inside the
  Toolbox from the Clean dataset's columns through 40's replay and loader, not through the
  public `predict`; each error measure's difference (newer less earlier) on the same Unit
  resamples (the count follows the level, reading R10), so the interval is paired. The
  Confirmation part is never used.
- **The wording** (Q24): "On these 200,000 Validation rows, the newer run's gradient boosting
  misses by 0.4 days less at the median (0.2 to 0.6). Both runs chose their models on these
  rows, so each run's own score may be slightly flattering; the difference is a description of
  these rows."
- **When the data or the Split differ** (Q24): nothing is refused; 0.2's side-by-side shows,
  with one sentence on why no paired difference is possible ("the runs read clean-orders-3 and
  clean-orders-4").

## Files

- `eda_helper/comparing.py`
- `tests/toolbox/test_comparing.py`
- `docs/guide/comparing-runs-paired.md` (new)

## Implements

D45 Q23, Q24; G21.

## Done when

- Two planted runs on one Split give a paired interval narrower than the unpaired one; two on
  different Clean versions give the sentence.
- No Confirmation row is read (a test counts the parts read).
- Scaling along models compared; memory flat as models double.
- The sentences and the guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
