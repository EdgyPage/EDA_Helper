# 56: Each model keeps its own Predictor list where Validation shows it

Type: task
Status: open
Blocked by: 27, 53, 60, and the user's decision on D27's last clause

## What to build

[D27](../decisions.md#d27---removals-shorten-prediction-lists-the-record-keeps-every-predictor)
left open "whether each model family keeps its own list (AutoGluon's per-model acceptance)"
until [27](27-verifying-the-noise-funnel.md) measured it
([findings](../research/27-noise-funnel.md), "The AutoML measurements", 1). A **result
change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): a model's
Predictors, scores and the pick can move. It is stated where the result is read and in
`CHANGES.md`, and it opens the version item for 0.5.0 (D01).

Today the predictors stage chooses one list per Target from stand-in models, and every
model fits it. Here, in the rounds' round 2 (53), which fits every model on every list
anyway: each model keeps the list with its best Validation score only where 60's rule shows
it better than that model on the full list (the paired Validation interval wholly above 0);
otherwise the full list. The pick is the best model on its own list. The leaderboard shows
each model's list.

What 27 measured, with AutoGluon's rule (the best list where its Validation loss is lower
than the full list's; 60's interval rule is stricter) on 160 samples:

- The same pick as one shared list in 143; worse on Confirmation (paired) in 0/160 (0.00 to
  0.02); better in 7/160 = 0.04 (0.02 to 0.09), 6 of them on the orders' late flag.
- Each model keeps what suits it: boosting the long list, kNN and the linear models 2 to 6
  Predictors.
- Fits: none more in the rounds. Against today's stand-in design it would double them
  (2,588 against 1,287), so it is not worth building without 53.

**The user's to decide before the build:** D27's last clause, with this evidence: a small
gain on one real Target, no loss anywhere, no cost inside the rounds.

## Files

- `eda_helper/steps_explore_models.py`: each model's list and its rule.
- `tests/toolbox/test_steps_explore_search.py`: on small planted data with a short linear
  relation among noise, the linear model keeps the short list and boosting the full one.
- `CHANGES.md` (the line below), and this ticket.

## Done when

- The tests pass; the byte check's differences are each in a model's list or a pick it
  moved, listed here.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the leaderboard's wording, and its report is linked here.

`CHANGES.md` line:

- **Each model keeps the Predictors that suit it.** Where a shorter list scores clearly
  better for one model on rows it hasn't seen, that model uses it, while the others keep
  theirs.
