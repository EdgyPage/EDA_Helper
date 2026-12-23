# 69: The four Predictor screens, one module

Type: task
Status: open
Blocked by: 50

## What to build

The part of [52](52-screens-as-predictors-stage-options.md) that stands alone, split out by the
maintainer on 2026-12-22 so it builds beside the search tickets: `eda_helper/screens.py`, the four
screens of 52's table (`grid`, `mutual_information`, `relief`, `stability`), each run once on a
Target's Training rows and returning its survivors with its evidence (p-values, scores, selection
shares). 52's text states each test, its copies and its bound; the research code is on
`research/27-noise-funnel` (read it with `git show`; port what holds, don't copy its harness).
Each screen's survivors are VIF-pruned at 10 by `collinearity`'s pruning, and the result keeps the
list before and after. The grid's screen reads the grid's own tests and makes none. A Predictor
is judged whole: a one-hot block counts as one. A Unit key moves whole Units in every shuffle
and every half-sample. Missing values are handled as the search's design handles them.
52 then only offers the lists, removes duplicates and writes the table.

**No result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): no
Workflow imports the module yet, so every Workflow is byte-equal by construction. The
module is deep: its callers name what they want kept or decided and read a frozen result with
its evidence; the matrices, tables and batches stay inside. Bound its memory by blocks, as
`tests/toolbox/performance.md` asks, and give it a scaling test. Reuse what the Toolbox has
(`shuffle_test`, `intervals.benjamini_hochberg_adjusted`, `collinearity`, `reduction`,
`units`) and no second way to do any of it.

## Files

- A new `eda_helper/screens.py`, registered in `tools/toolbox_registry.py`.
- `tests/toolbox/test_screens.py`: 52's tests of the screens (each keeps a planted relation;
  mutual information and ReliefF keep an interaction-only pair alone; each keeps noise at its
  stated rate on seeded noise Targets; a seeded run repeats exactly), and its scaling test.
- The Statistics guide's entries for mutual information, ReliefF and stability selection, and the
  rebuilt guide.
- `CONTEXT.md` if a word is new, 52's text (what is left there), and this ticket.

## Done when

- The tests pass and the byte check shows every Workflow byte-equal.
- The beginner reader has read the guide entries, and its report is linked here.

## Comments
