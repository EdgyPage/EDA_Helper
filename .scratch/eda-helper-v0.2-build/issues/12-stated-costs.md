# Each method's stated cost

Type: task
Status: open
Blocked by: 11, G3, G11

## What to build

The stated cost of every method the Toolbox runs, as data both Python and the Dashboard can
fill in, in the form G3 settles.

- **The costs** in `rules.json`: for every `MODELS` row and every other heavy method of
  research 06's table (the test grid, the bootstraps and Unit-resampled intervals, distribution
  fits, associations, VIFs and condition indices, the four Segment kinds and their tables, the
  Periods search and gate, the effects models), its big O as text and its time and memory in
  the Toolbox's sizes (rows n, Predictors p, levels k, resamples B, trees, weeks), each with
  its source from research 06; and each Workflow step's cost, the methods it runs.
- **`costs.py`**: the one evaluator, filling a stated cost with a run's sizes, returning the
  count of work (D07 Q5: the leading terms' operations, constants dropped) and the memory in
  bytes.

## Files

- `eda_helper/costs.py`, `eda_helper/rules.json` (its costs section)
- `tests/toolbox/test_costs.py` (new)

## Implements

D07 Q5 (one unit; the cost beside each method, so a page and the estimate can't drift); D06
(each method's big O); D05 Q11 (the big O with its numbers filled in); D12's Comments (the page
computes from the shared cost data).

## Done when

- Each cost, filled in at research 06's worked sizes, gives the count its formula gives.
- Every `MODELS` row and every step of the four Workflows (and `describe`'s) has a cost; a
  test fails on a row or step without one.
- Nothing a user sees changes yet; the Definition of done.

## Comments
