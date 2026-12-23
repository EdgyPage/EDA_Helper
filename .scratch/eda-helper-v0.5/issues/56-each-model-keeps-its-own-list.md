# 56: Each Family keeps one Predictor list where Validation shows it

Type: task
Status: open
Blocked by: 27, 53, 60

## What to build

[D27](../decisions.md#d27---removals-shorten-prediction-lists-the-record-keeps-every-predictor)
left the choice of Predictor lists open until [27](27-verifying-the-noise-funnel.md)
compared shared and individual lists
([findings](../research/27-noise-funnel.md), "The AutoML measurements", 1). A **result
change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): a model's
Predictors, scores and the pick can move. It is stated where the result is read and in
`CHANGES.md`, and it opens the version item for 0.5.0 (D01).

The search currently takes its choices from two stand-ins, one for tree Families and one for
the others. D31 and D35 settle the change. In round 2 of 53, use the actual Family in the
Model library. Compare its best fit on each list by Validation loss, including its best on
the full list. Change lists only when 60's paired interval of full less best lies wholly
above zero. Use 60's fallback and warning for missing evidence. All unpinned Family members
share the choice. Honour pinned choices and keep the evidence for unscorable fits. Use
the winning list consistently for ranking, subsequent rounds, Model cards and predictions.
The leaderboard names the Family's list and the fits that decided it.

What 27 measured was a proxy, one list per named model against a single shared list, on
160 samples. It used raw Validation loss. It did not test D35 or 60's paired rule.

- The same pick as one shared list in 143; worse on Confirmation (paired) in 0/160 (0.00 to
  0.02); better in 7/160 = 0.04 (0.02 to 0.09), 6 of them on the orders' late flag.
- Each model keeps what suits it: boosting the long list, kNN and the linear models 2 to 6
  Predictors.
- Fits: none more in the rounds. Against today's stand-in design it would double them
  (2,588 against 1,287), so it is not worth building without 53.

The user chose separate lists per family in D31. Use the fits already made in the rounds.

## Files

- `eda_helper/steps_explore_models.py`, `eda_helper/search.py` and the writers of the
  leaderboard and its Report text. Reuse the fits and paired comparison in 53 and 60.
- `tests/toolbox/test_steps_explore_search.py` and `test_search.py`: a short linear relation
  among noise, two Families that prefer different lists, two models in one Family that
  disagree, a tie, a pin, and a failed fit. Check that the Family choice costs no new fit.
- `CHANGES.md` (the line below), and this ticket.

## Done when

- The tests pass; the byte check's differences are each in a model's list or a pick it
  moved, listed here.
- `CHANGES.md` carries the line below; the version item for 0.5.0 is opened for the user.
- The beginner reader has read the leaderboard's wording, and its report is linked here.

`CHANGES.md` line:

- **Models in a Family share a Predictor list.** A Family switches lists when its best fit
  on another list clearly beats its best fit on the full list on Validation rows.

- 2026-12-23, maintainer. Built beside 62 and 79. 62 owns importance, `understanding.py`,
  `model_cards.py`'s importances and `report_explore_cards.py`'s importance table; 79 owns
  `intervals.py`. kNN already compares its own lists (30): say how a Family of its own reads there,
  and keep one path, not two.
