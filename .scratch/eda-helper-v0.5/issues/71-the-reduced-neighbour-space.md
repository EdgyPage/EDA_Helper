# 71: kNN's reduced space, measured and replayed

Type: task
Status: open
Blocked by: 50

## What to build

The part of [30](30-knn-reduced-or-refused-by-its-geometry.md) that stands alone, split out by
the maintainer on 2026-12-22 so it builds beside the search tickets: 30's steps 1 to 3. On the
design kNN reads, from the Training rows only: TwoNN's intrinsic dimension d and the median
relative contrast on a seeded sample of at most 5,000 rows; as is where q <= 15; otherwise PCA to
k = ceil(d) components, capped by `RETAINED_VARIANCE_SHARE`, with the contrast measured again on
the k standardized scores. The result is a fitted transformation that new rows go through the same
way, saved and read back with a fit, with d, both contrasts, q and k as its description.
Neither number refuses anything (54 owns refusal). The research code is `reduction_procedure.py`
and `geometry.py` on `research/15-reduction-procedure` (read it with `git show`).
30 then only offers the space in kNN's search, compares it under D28 and writes the card.

**No result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): no
Workflow imports the module yet, so every Workflow is byte-equal by construction. The
module is deep: its callers name what they want kept or decided and read a frozen result with
its evidence; the matrices, tables and batches stay inside. Bound its memory by blocks, as
`tests/toolbox/performance.md` asks, and give it a scaling test. Reuse what the Toolbox has
(`shuffle_test`, `intervals.benjamini_hochberg_adjusted`, `collinearity`, `reduction`,
`units`) and no second way to do any of it.

## Files

- `eda_helper/reduction.py`, or a new module beside it if `tools/toolbox_registry.py`'s import
  rules or the module's size want one.
- `tests/toolbox/test_reduction.py` (or the new module's): 30's procedure tests on small planted
  data (a 3-dimensional sheet in 40 columns gets k within 3 ± 1; 12 columns are left as is; noise
  is never refused); new rows get the Training transformation; saved and read back exactly;
  constant and duplicate rows; its scaling test.
- 30's text (what is left there), and this ticket.

## Done when

- The tests pass and the byte check shows every Workflow byte-equal.

## Comments
