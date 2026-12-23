# 54: kNN refused by the shuffle test, not by the contrast

Type: task
Status: open
Blocked by: 30, 50

## What to build

[D25](../decisions.md#d25---a-funnel-that-only-removes-and-a-shuffle-test-for-noise) names
kNN's refusal among the shuffle test's callers; [30](30-knn-reduced-or-refused-by-its-geometry.md)'s
Comment moves its refusal onto it. Within 30's **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): this ticket introduces
kNN's refusal. List the differences in the byte check and extend 30's `CHANGES.md` line.

After comparing the lists in 30, refuse kNN on a Target where its neighbour table, on the space kNN
would read (as is or reduced), doesn't predict the Validation rows better than 95 of 99
seeded shuffles of the Training Target. One call of 50's module: the table is found once
and re-averaged for each copy, no refit. The relative contrast is still measured and
reported on the Model card, no longer a gate. The refusal's sentence gives p, B and the seed.

What 27 measured, with kNN at 25 neighbours on the full design (the gate's kNN stand-in
alone; 1,820 samples, 20 seeds at 2k, 5k and 20k rows):

- On five pure-noise Targets, kNN alone kept 57/1,100 = 0.052: the test's stated rate.
- It keeps the interaction-only scenario `e_clear` in 60 of 60, where a linear fit keeps 1.
- Cost: one neighbour search, then 99 re-averagings.

Where the gate (51) has refused the Target, kNN is not fitted at all, and this test does
not run.

## Files

- `eda_helper/steps_explore_models.py` (kNN's refusal) and `eda_helper/shuffle_test.py`
  (its caller).
- `tests/toolbox/test_steps_explore_search.py`: kNN is refused on a seeded noise Target and
  kept on a planted relation that only a neighbourhood sees.
- 30's `CHANGES.md` line and Model card wording, and this ticket.

## Done when

- The tests pass; the byte check's differences are in kNN's refusals only, listed here.
- The beginner reader has read the refusal's wording, and its report is linked here.
- Maintainer. Once every caller of `shuffle_test.py` exists, check which thresholds they
  pass. If all use `ALPHA`, drop the wording of `ShuffleTest.sentence` for a threshold that
  is not finite, does not print exactly or is finer than 0.1%, with its test cases. Move the
  explanation of ties and rounding, which every result repeats, to
  `docs/guide/shuffle-test.md`.

- 2026-12-23, maintainer, from 72. A swap of whole Units can't see a relation inside Units, so with
  a Unit key kNN is refused only where both kinds of shuffle fail, as the Target gate does
  (`shuffle_test.run`'s shuffle within Units), on the same bounded sample of rows. Share the
  gate's code for this and don't write it a second time. Its sentence gives the same error rates.

- 2026-12-23, maintainer, from 30's reader ([its report](../reports/30-beginner-reader.md)), since this
  ticket edits the same card: put this model's own result before the rule and the version note
  (stop 4), give the loss's measure and starting value (5), say what one contrast number is and
  that no value is good or bad by itself (9), say when "every Predictor" leaves out the rote
  features the search turned off (3), say class balancing only where it ran (12), and soften the
  card's two over-claims. In `CHANGES.md` say how wide is wide, that the count is an estimate, and
  that kNN's scores can move a little from 0.4's on every column, where rows tie on distance.
- Built beside 73, which owns the Report's search section, the Run plan, the Run file,
  `rules.json` and `docs/guide/guided-search.md`.
