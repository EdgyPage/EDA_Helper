# 45 · A performance log of every model

Type: task
Status: resolved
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
- 2026-12-31, tests phase: `tests/toolbox/test_performance_log.py` tests a new module, `performance_log` (`log_of`, `caught_of`, `ceiling_of`), and `charts_models.signal_recovered_chart`, on logs and tables made there. `tests/toolbox/test_performance_log_in_a_run.py` tests what a run makes of them: its Run log, packet and Report. Each file's docstring sets its interface. All fail today for want of the module. Choices they set:
  - *Names:* a measure keeps the Run log's name, so `recall` is sensitivity, `mean_error` the mean bias and `bias` the median one. A Target of classes has `macro_f1` and `by_class`.
  - *Scale:* both gains and signal recovered are read on the squared miss (Brier for a yes/no), as 41 read them, since that is what "caught" is measured on. They are percents and never clipped.
  - *The best found* is read on Confirmation, so it is the best of the models checked there. It can't tell with under 100 Training rows of a class. 41 found that for a yes/no Target; for three classes it is the same rule, unmeasured.
  - *The ceiling* needs the Predictor values, which no log holds. So the Confirmation step works it out and logs it, as `ceiling` in a fit's `statistics_kept` row. `run_log/actions.py` needs that parameter, and the step a small edit (outside Files).
  - *The gain over the all-rows model* of a category's model needs both squared misses on the rows both predict. `CATEGORY_SEARCHES` has only the ranking loss, so the models step must log them too (outside Files).
  - *Repeats within one Unit* say nothing of the noise. A plain spread of 8 rows from 2 Units would halve it, and a test holds this.
  - `test_raw_statistics_in_a_run.py`: its yes/no run is made by a function, `confirmed_in`, that both files call. No expectation changed.
  - *Tried on a throwaway stand-in outside the repo:* the arithmetic, the made tables, and the run's gains and scores passed. The packet, the Report, the graph, the logged ceiling and a category's gain had none, so their fixtures ran and their expectations haven't been seen to pass.
  - *For the next phases:* `CONTEXT.md` tells writers to avoid "performance log" for a Run summary, which needs a word now that it is a term of its own. The guide's entry, the size and the added time on the example Study, and both files' times in `tests/file_seconds.json` are still to do.
- 2026-12-31, implement phase, **what was built.** `performance_log.py` makes the log from the Run log alone (`log_of`), writes `performance-log.csv` where the register is written, and works out the ceiling (`ceilings_of`), which the Confirmation step logs. `report_explore_performance.py` shows each Target's log in the Report's Confirmation Topic, since its estimates are read there. Choices the ticket left open:
  - *The ceiling needs half the rows, by weight, to repeat another Unit's Predictor values.* 41 measured it only where all do, so the half is a judgement and unmeasured. It also can't tell where the room left above the noise isn't shown to be above 0. The models of a Target share the resamples and the noise.
  - *`search` is "both" for every model:* a run has one search today, which may use every kind of model. 14 and 15 must give it the search's own name.
  - *Training's rarest class* is scaled up where Training was scored on a sample, so its count is "about".
  - *A branch has a baseline for each list of Predictors, and Confirmation scores one,* so a gain is read against any of them on the same rows. The small example showed this; no log made in a test does.
  - *Size and time:* on the small example the file is 69 KB for 107 rows, and is made in 0.03 s. The ceiling, where rows repeat, takes about 1.2 s a Target at 5,000 Confirmation rows, 12 s at 50,000 and 40 s at 200,000, about the same for ten models as for one. Without repeats it takes next to nothing. The full-size example wasn't run here.
  - *Outside Files:* `run_log/actions.py` (the parameters `ceiling` and `beside_all_rows`, and the packet's README text), `steps_explore_models.py` (both misses of a category's model), `run.py` and `report_publish.py` (they write the file), `charts_models.py` (the graph), `page.py` and `report_pages.py` (the table's script), and `tools/toolbox_registry.py` (the two new modules).
  - *Routine:* `test_run.py`'s OWN_RECORDS names the new file beside the register it is like. `dashboard.html` and `guide.html` made again.
  - *Still to do:* both test files' times in `tests/file_seconds.json`, the size and time on the full example, and the guide entry `signal-recovered`, which says "Source checked: no" since its two sources weren't read. The export refuses it until they are.
  - **Rows for the one-function table:**

| Task | Function |
|---|---|
| Every model's measures, gains and signal recovered, from a run's log | `performance_log.log_of` (0.7's 45) |
| How much of a known truth a model caught | `performance_log.caught_of` (0.7's 45) |
| The share of the ceiling, from rows that repeat their Predictor values | `performance_log.ceilings_of` (0.7's 45) |
| Each row's squared miss, of a number or of chances | `raw_statistics.squared_misses_of` (0.7's 45) |
- 2026-12-31, fix phase: the Report names `performance-log.csv` and no longer links it, since a shared copy leaves the file out and refused the link. The graph joined `test_charts_models.py`'s `MODEL_GRAPHS`, so the chart contract holds it. `test_the_log_s_time_follows_the_rows_a_step_adds` needed no change: run alone it grew 2.25, 1.88 and 1.46 times (bound 2.5), and this ticket changes none of the code it times.
- 2026-12-31, review fixes, **what changed.** Percents are written by `percent_text`. Both logs' tables share one filter (`page.filter_html`, and one filter function in their scripts). The ceiling keeps only each Unit's sums for a model, not its rows. `ceiling_of`, which only tests called, is gone: the tests' one helper calls `ceilings_of`, and no expectation changed. The Report works the log out once for all Targets, and sorts on `fit` with no special case. Names that said nothing are renamed.
  - *Growth with the models:* `test_the_ceiling_scales_with_the_models` doubles 10 models to 20, on 20,000 rows of 2,000 Units, for time and peak memory. It took 1.06 times as long, and the peak went from 54.9 to 57.3 MiB. Where each row is its own Unit, each model still holds three sums a row.
  - *Agreement:* a test now holds the log to every measure it shares with the published Leaderboards and Confirmation scores, for a number, a yes/no and three classes. A Model card publishes no measure, so its names, numbers and sizes are all there is to compare.
  - *The Report shows no sets and no dot for an unchecked model:* a set's row repeats the numbers of the fit that served, and only Confirmation has a share to draw. The file has them all, and the page now says it has the sets.
  - *A gap against the ticket:* of a category's fits, only the leader on Validation has a gain over the all-rows model. The others need both misses logged on the rows both predict; until then the log gives the reason. A set always has the all-rows branch, so it never gets that reason.
  - *Declined:* `caught_of` stays, since the ticket asks for it on made tables. `SEARCHES`, its filter and its colours stay, since the ticket asks for the three searches' colours and 14 and 15 fill them in. The log is written at each step because the register beside it is. The ceiling's range stays at every size, as the 41 comment asks; whether to hide it at small sizes is the maintainer's to decide.
  - *Still open:* the full-size example's size and time, both test files' times in `tests/file_seconds.json`, and the source check of `signal-recovered`.
  - *Outside Files:* `report_decided.py` (its filter uses the shared one).
- 2026-12-31, wording phase. The beginner reader's report is [reports/45-beginner-reader.md](../reports/45-beginner-reader.md), word for word but for its local paths, written as `<user folder>` and `<scratchpad>`.
  - **Reworded:** its stops 4 to 7, 10 to 16 and 18, in the Report's section (with notes above the table on search, the class rule and calibration), the packet's README text, the guide, `CONTEXT.md` and `CHANGES.md`. Of stop 12, what a yes rarer than 10% does is left.
  - **Left, since the fix changes what a sentence claims:** stops 1, 2, 3 and 8, and the guide's "little is lost by using it".
  - **Left, a choice of what is shown:** stop 1's graph axis, stop 5's filter with one choice, stop 9 (two fits with one full name) and stop 17 (the reason for an empty cell is only in the file).
  - *Routine:* `eda_helper/guide.html` made again.
- 2026-12-31, finish phase: **not committed, and the ticket stays open.** The standard suite was killed at its 90-minute limit, about 91% through, on a machine running other work. Two tests had failed by then (at about 41% and 46%), and their names were never printed. Three more were marked failed as the workers went down. Nothing was run again in this phase, so whether the two are this ticket's isn't known. Next: run `tools/run_tests.py standard` on a quiet machine, and fix or explain each failure before the commit.
- 2027-01-01, maintainer: the standard suite ran whole, without a time limit: two failures, both in tests. One read a CSV with a function that the offline rule bars, and one didn't list the Report's new section. Both are mended.
  - *Size and time on the full example:* `performance-log.csv` is 227 KB with 365 rows, in a packet of 32 MB. It is written three times, 0.12 s in all, and the ceilings take 0.05 s, of an explore run of 29 minutes on a busy machine.
  - *Said wrongly, now right:* a share is "at most" only above 0; the Report names the best model found and its gain beside the shares; the guide no longer says that the gain and R² are one thing, nor that little is lost by a small model; `reasons` doesn't explain a measure of another kind of Target. The guide entry's two sources are checked.
  - *For 48, the user's:* the graph's axis where a model is far below 0, a filter with one choice, and two fits with one full name.
  - *Left:* a gain over the all-rows model for a category's fits other than the leader.
