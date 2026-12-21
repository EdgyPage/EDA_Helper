# 50: The shuffle test, one module for every caller

Type: task
Status: open
Blocked by: 27

## What to build

[D25](../decisions.md#d25---a-funnel-that-only-removes-and-a-shuffle-test-for-noise),
verified by [27](27-verifying-the-noise-funnel.md) ([findings](../research/27-noise-funnel.md),
part 1). **No result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number))
by itself: a new module with no caller until 51 to 54 read it; every Workflow is
byte-equal.

One module, the only place a Monte Carlo permutation test is made:

- `p = (1 + the copies at least as good as the real rows) / (B + 1)`, with ties counted as
  at least as good, and the decision `p <= alpha`. This is exact at any B: under no relation
  P(p <= alpha) <= alpha. 27 measured it at alpha 0.05, B 99: 68 keeps in 1,100 noise
  Targets, 0.062 (0.049 to 0.078).
- B shuffles from the run's seed (`steps_explore.SEED` and the Target's or Predictor's
  name), so a run repeats exactly. B is 99 by default. 27 found B = 19, 49 and 99 differ in
  3.2% and 1.8% of decisions, almost all near alpha on noise; 99 makes p's floor 0.01.
- Shuffles move whole Units where the rows have a Unit key (every row of a Unit takes
  another Unit's Target together), and move a Predictor's one-hot block, or a collinear
  cluster, together when a Predictor is shuffled.
- Callers pass a statistic that re-reads fixed work across the copies: a linear fit's
  pseudo-inverse times B shuffled Targets, kNN's neighbour table re-averaged, ReliefF's
  neighbour table, and a null shared by every Predictor of one binned shape (a lookup table:
  mutual information of equal-count bins has the same null for every Predictor with the same
  bin counts, so 1,999 shuffles serve them all). No caller refits per copy.
- Benjamini-Hochberg over a family's p-values (the Toolbox's
  `intervals.benjamini_hochberg_adjusted`). The floor 1/(B + 1) must sit below alpha/m for m
  tests, so a screen of m Predictors draws B >= m/alpha - 1 copies (999 for 50 Predictors).
- Its sentence for the Report: what was shuffled, B, the seed, p, and what p <= alpha means
  ("in 95 of 100 runs on data with no relation, this test would not keep it").

## Files

- A new `eda_helper/shuffle_test.py` (registered in `tools/toolbox_registry.py`).
- `tests/toolbox/test_shuffle_test.py`: p's formula and ties; exactness (on 400 seeded
  pure-noise Targets of a small design, the keep rate's Wilson interval holds 0.05); Units
  and blocks move together; a seeded run repeats exactly; the lookup-table null equals the
  per-Predictor null in distribution (same shape, same copies).
- The Statistics guide entry "shuffle test" (what it is, why it is exact, B and the floor).
- `CONTEXT.md`: "shuffle test".

## Done when

- The tests pass; the byte check shows every Workflow byte-equal.
- The Statistics guide entry is written and the beginner reader's report is linked here.
