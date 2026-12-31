# 45 · A performance log of every model

Type: task
Status: open
Blocked by: 31, 41

Design decisions · [D42](../decisions.md#d42---q7), [D56](../decisions.md#d56---a-performance-log-and-how-much-signal-a-model-recovered)

## What to build

**In the one search:** one table with a row for each model, set, part of the Split and group of rows it was scored on, so any two can be compared without opening their cards.

**`performance-log.csv` in the Data packet,** made from the statistics 31 keeps and never counted a second way. Each row has the model's number and full name (05), its search, set, branch and Segment, whether it was kept, its size, the part (Training, Validation, Confirmation), the rows and Units scored, and:

| Target | Measures |
|---|---|
| A number | MAE, RMSE, R², median and 90th percentile miss, bias |
| Yes/no | AUC, log loss, Brier, calibration, and at the threshold: accuracy, balanced accuracy, sensitivity, specificity, precision, F1 |
| Classes | log loss, accuracy, balanced accuracy, macro F1, and each class's precision, sensitivity and F1 |
| All | the gain over the baseline, the gain over the all-rows model on the same rows, and **signal recovered** |

A measure that can't be computed is empty, with the reason beside it. A model dropped before Validation has Training's row alone.

**Signal recovered: how much of what could be predicted, the model does predict.** The noise in a Target can't be predicted by any model, so an R² of 0.40 may be nearly all there is, or half of it.

- **Where the truth is known** (tables we make): 100 less the squared miss from the true function, as a percent of that function's variance. 100 is the truth, 0 its average, below 0 worse than the average. This is "caught" in 02, 03, 04, 28 and 32.
- **On a user's data the truth isn't known,** so it is an estimate, is named as one, and has an interval. Two readings, kept apart:
  1. *Share of the best found:* the model's gain over the baseline, as a percent of the best gain of any model in the run on the same rows. Always there. It flatters every model if all of them missed something.
  2. *Share of the estimated ceiling:* only where enough rows repeat the same Predictor values, from different Units, for their spread to say how much is noise. The ceiling belongs to the Predictors offered: a column nobody collected could raise it.
- Neither chooses a model. That is [D55](../decisions.md#d55---when-one-model-replaces-another)'s.
- 41 measures how far each estimate lies from the truth. One that misleads there isn't built, and the log says "can't tell".

**In the Report,** the log is a table to sort and filter, with a graph of signal recovered against the model's size, one dot a model, in the three searches' colours.

## Files

A new module for the log, 31's score publisher, `replay_functions.py`, the Report's explore pages, tests, the guide, `CONTEXT.md` ("signal recovered"), `CHANGES.md`.

## Done when

- Tests: each measure against an independent calculation, for a number, yes/no and three classes; no yes at all; a Target with no variance; one Unit; repeated rows; weights; a model worse than the average; no signal.
- On made tables of each kind of Target, both estimates are set beside the known truth.
- The log agrees with the Leaderboard, the Model cards and Replay on every number they share.
- Its size and the time it adds on the example Study are here.

## Comments

- 2026-12-30, from 41: *share of the best found* reads too high, by 1 to 3 points at 5,000 rows and 5 to 11 at 1,200 on Confirmation, and says nothing with a yes in 2% at 1,200. Show it from Confirmation, as "at most". *Share of the ceiling* leans little for a number and a yes in 50% at 5,000 rows, but its interval is about 60 points wide: show it as a range, never as one number.
- 2026-12-31, maintainer, before the tests phase, **what is ready.** `raw_statistics.statistics_of` and `served_statistics_of`, and `run_log.statistics_of` which reads them back (31), have every measure's counts and sums: make the log from them and count nothing again. A category's own fits are there too, under their branch (13), and a table of each category's model beside the all-rows one is `CATEGORY_SEARCHES`.
  - *Signal recovered,* by 41's finding below: from Confirmation, "at most", and the ceiling as a range, never one number. Where neither can be said, say why.
  - It chooses no model, and changes no published score.
  - *Built beside this one:* 26. `docs/guide` and `CHANGES.md` are shared: keep to your own entries.
