# 50: The shuffle test, one module for every caller

Type: task
Status: resolved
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

## Comments
- 2026-12-20, tests phase: `tests/toolbox/test_shuffle_test.py` pins `eda_helper/shuffle_test.py`'s public seam: `p_value(real, copies)` (ties count), `DEFAULT_COPIES = 99`, `run(statistic, values, *, seed, name, copies=99, alpha=0.05, units=None)` returning a frozen result (`p`, `kept`, `copies`, `alpha`, `seed`, `name`, `statistic`, `.sentence(what)`), the statistic called on 2-D stacks (B + 1 rows in all, a block's stack 3-D), exactness (400 noise Targets, Wilson holds 0.05), Units and blocks moving together, seeded repeats, `null(...)` and `NullTable(target, *, seed, name, copies).null(key, statistic)` (one null per shape, equal in distribution), `copies_for_family(m)` and `kept_in_family(p_values)` (BH). Not yet measured into `tests/file_seconds.json`: the implementation phase measures it.
- 2026-12-20, implementation phase: built `eda_helper/shuffle_test.py` (registered, layer L2): `run` scores the real rows as a one-row stack then `null`, whose copies are drawn one generator per copy, `default_rng([seed, sha256(name) as int, copy])`, so a copy never depends on how many share a stack (stacks capped at 64 MiB); Units swap only with Units of as many rows; `NullTable` caches one null per caller-given shape key; `copies_for_family(m) = max(99, m/alpha - 1)`; `ShuffleTest` is a frozen record with `kept` as a property. Open choices: the guide entry `docs/guide/shuffle-test.md` is Level Black Belt and `Source checked: no` (its sources are the ones `block-permutation-test.md` cites, not re-read first-hand here, so someone reads them before export); CONTEXT.md's entry avoids "randomization test". Fixed a tests-phase slip: `test_the_statistic_reads_stacks...` concatenated `seen` after its own extra `gain(...)` call, so it counted 51 stacks; it now concatenates first. Regenerated `eda_helper/guide.html`; measured the new file into `tests/file_seconds.json`.
- 2026-12-20, review fixes: Standards 1 fixed, the module function `null` is now `shuffled_statistics` (it returns the copies' scores; `NullTable.null` keeps its name), the shared-null test's call renamed with it. Standards 6 fixed: `_order_drawer`'s Unit line names `source_start` and says in a comment what each grouped row takes. Standards 2 declined: `run` is always read as `shuffle_test.run` (the guide's "Runs as" names it so), and `p_value` returns the field `ShuffleTest.p` holds, while `text.p_value_text` writes one; renaming adds length, not clarity. Standards 3 declined: `seed, name, copies, units` is the call's own spec, `NullTable` already holds it, and a spec record would be a second way to pass them. Standards 4 answered: `ALPHA` is the shuffle test's one default (forecasting's `PATTERN_ALPHA` is another test's); ticket 51 onward's callers read `shuffle_test.ALPHA` and must not restate 0.05. Standards 5: agreed it earns its place (the cache). Spec (a): the mutual-information-by-bin-count table and tying `copies_for_family` to `run` are the callers' (ticket 51 onward); the beginner reader's report, the byte-check result, `Source checked: no` and the status are the finish phase's to close.

- 2026-12-20, wording phase: the beginner reader's report is [reports/50-beginner-reader.md](../reports/50-beginner-reader.md), saved verbatim but for its worktree path, written `<user folder>`. Fixed: the Report sentence puts the verdict and the error rate in two sentences, "...from seed 41: p = 0.010, not kept at 0.05. Its cut is set so that in 95 of 100 runs on data with no relation, this test would not keep it." (stop 1); the guide, module docstring and `_order_drawer` say a Unit no other Unit matches in size keeps its own Target, so with no two sizes alike p is 1 (stop 2); the guide's screen paragraph uses k for Predictors, says "at or below", names b and m in the Sources line (stop 3), points to the Benjamini-Hochberg entry and says a screen keeps by adjusted p (stop 4); the reuse paragraph is in plain words (stop 5); the guide's example matches the printed sentence (stop 6); "the run's seed (so the copies repeat exactly)" (stop 7); CONTEXT.md and the guide name the block as one-hot columns or a cluster of closely correlated Predictors (stop 8); "alike" is "tend to resemble each other, so they are not independent" (stop 9). Regenerated `eda_helper/guide.html`. Left for the user: stop 10 (the heading is every entry's), 11 (`Source checked: no`, the finish phase's), 12 (`>>>` examples, a builder-facing docstring), and the five over-claiming sentences, each of which changes a claim (and the "at least 95" one, a tests-phase pin).
- 2026-12-20, finish phase: every review finding is answered above (Standards 1 and 6 fixed, 2 and 3 declined with reasons, 4 and 5 answered; Spec (a) handed to ticket 51 onward and to this phase). No Workflow imports `eda_helper/shuffle_test.py` yet, so every Workflow's bytes are unchanged by construction; the byte check, 2f00504 against 25510c4 (this commit before its amend, which adds only this line and the result file), passes: 1964 files the same once per-run noise is out ([result](../../byte-check/2f00504-25510c4.md)). Status resolved. Left for the user: `Source checked: no` on `docs/guide/shuffle-test.md` (its sources need a first-hand read before export), and the beginner reader's stops 10-12 and five over-claiming sentences.
