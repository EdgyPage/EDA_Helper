# Beginner reader: ticket 45, the performance log

**What I read:** the changed text in the diff, the guide entry `signal-recovered`, and the Report. To see the Report I ran the small example's explore run (about 5,000 orders) from the worktree. It wrote only to `<scratchpad>/reader45/`. No repo file changed.

**Not covered:**
- No Target in this run had a share of the ceiling, so I never saw a real range in a Report.
- The run had one search and no category searches, so I saw no several-search legend and no category model's gain over the all-rows model.
- No public function's docstring changed and no Copilot file changed. I did not reread the cheat sheet or the Workflow notebook.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-45/`.

## Stops

### Stuck

**1. "At most" on a negative share.** `eda_helper/report_explore_performance.py:71`: "Read it as at most: if every model missed something, each one's true share is lower."
- In Target `late`, Naive Bayes shows −704.8 under "share of the best found, at most (%)".
- I expected a percent of something to lie between 0 and 100. The section says "Below 0 is worse" only of gains, two paragraphs earlier. Only the guide says it of the shares.
- The rule also turns round below 0. If the best possible gain is larger than the best found, −42.78 is divided by a larger number, so the true share is nearer 0, which is higher. The baseline stays at 0. "Each one's true share is lower" holds only for models above 0.
- The graph suffers too. Its axis runs from −800 to 200, so the dots at 0, 50.59 and 100 are squeezed into the top fifth.

**2. A share of 100 where there is almost no gain.** `eda_helper/charts_models.py:332-335` (caption) and the `late` graph and table.
- Logit sits at 100, under the title "Signal recovered by model size".
- I read that as a model that caught everything. Its gain over the baseline is 6.071% and its AUC is 0.6628. It is 100 only because it is the best of four.
- Neither the graph nor the text beside it says how big the best gain was, or which model had it. I found it only by opening the table and matching columns.

**3. Gain over the baseline against R².** `docs/guide/signal-recovered.md:66`: "R² sets B − M beside B alone, so it can't reach 1 while N is above 0."
- By that sentence the gain and R² should be the same number for a number Target. In `order_value` on Confirmation, the Gamma model has a gain of 48.23 and an R² of 0.4527. The baseline has a gain of 0 and an R² of −0.05732.
- I had to open `docs/guide/baseline-model.md`, which says the baseline for a number Target predicts the Training median. R² measures against the mean, so the guide's sentence is not true for a number Target.
- Neither the Report section nor the new entry says what the baseline predicts.

### A reread

**4. "the all-rows model that serves".** `eda_helper/report_explore_performance.py:56-57`: "or below those of the all-rows model that serves".
- I didn't know "all-rows model" or "serves", and the section doesn't say which model it is. I looked in `CONTEXT.md:707` (counted as a stop).
- I then worked out that it is the row whose gain over it is 0: the Gamma model, number 57.
- `CHANGES.md:77` uses "the all-rows model" with no explanation too.

**5. Search: "both".** `eda_helper/report_explore_performance.py:98`, the filter at `:37`, and the graph's data table.
- Every row says "both", and the filter offers "all" or "both". Both of what? The answer is only in a code comment, `eda_helper/performance_log.py:37-38`.
- In this run the column and the filter do nothing.

**6. Which models are missing from Confirmation, and why.** `eda_helper/report_explore_performance.py:52-53`: "Every model ... on each part of the Split it was scored on."
- OLS and Elastic net have Training and Validation rows but none on Confirmation and no dot on the graph. The section doesn't say how the checked ones were picked.
- "Best of any model there" therefore leaves out models I can see in the table.

**7. The model that serves isn't the best in the table.**
- On Confirmation, Log-OLS (number 58) beats the serving Gamma model by 6.084% and both robust regressions beat it by about 3%.
- "The log chooses no model" is stated, but nothing says what did choose, or where to read about it. My first thought was that the run had picked wrongly.

**8. "Reasons says why an empty cell is empty".** `eda_helper/run_log/actions.py:174`; the Report says it at `eda_helper/report_explore_performance.py:55`: "why each empty cell is empty".
- In `performance-log.csv`, an `order_value` row has empty `auc`, `log_loss`, `by_class`, `set` and `route`, and `reasons` mentions none of them.
- A measure for another kind of Target gets no reason, so the sentence promises more than the file gives.

**9. Two rows with the same name.** `performance-log.csv`: fits 25 and 55 are both "OLS for order_value on every Predictor offered", one with `size` 18 and the other with 35.
- Both say "every Predictor offered", yet they read different numbers of Predictors. Only `kept` (False, True) and `number` tell them apart. I couldn't tell why there are two.

**10. Columns the README doesn't explain.** `eda_helper/run_log/actions.py:168-175`.
- The paragraph explains some measure names and the shares, but not `policy`, `route`, `search`, `branch`, `segment` or `size`.
- A set has two rows a part with the same numbers. Only `route` differs, empty or `order_value-branch-1`.

**11. "How much of what could be predicted a model does predict".** `CONTEXT.md:701`, `docs/guide/signal-recovered.md:10`, and `eda_helper/run_log/actions.py:760`: "how much of the most that could be predicted the model does predict".
- I read each twice to find which "predict" was the verb. The Report's own sentence, "how much of the rest a model does predict", was easier.

**12. The guide's accuracy figures.** `docs/guide/signal-recovered.md:46-51`.
- "a yes in 10% or more of the rows" applies to one estimate and "a yes in half the rows" to the other. I reread it to see that they were different tests.
- It doesn't say what happens with a yes rarer than 10%.

**13. "isn't shown to be above 0".** `docs/guide/signal-recovered.md:38`: "Where the baseline's miss less the noise isn't shown to be above 0".
- I read "miss less" as one phrase at first. It means the baseline's miss minus the noise, with an interval that doesn't clear 0.

### A moment

**14. "classes decided by: standard / error costs".** `eda_helper/report_explore_performance.py:101`. I guessed it is the 0.5 cut-off against one set from my costs. Nothing beside the table says so.

**15. "calibration" with no unit or good value.** `eda_helper/report_explore_performance.py:28`. Cells read "−0.02194" and "above −0.001". I didn't know whether 0 is best.

**16. "Its interval" after "a range".** `docs/guide/signal-recovered.md:41`. "Its" follows a bullet list and could mean either estimate. The Report never says at what confidence level the range is.

**17. An empty precision cell.** The baseline for `late` has a blank precision. The reason, "No row scored is predicted as yes.", is only in the CSV.

**18. The row order.** The table lists Training and Validation in pairs for every model, then all the Confirmation rows at the end. To follow one model across the three parts I had to press "Sort by model number".

## Sentences that claim more than their numbers show

1. `eda_helper/report_explore_performance.py:71-72`: "Read it as at most: if every model missed something, each one's true share is lower." This is false for a share at or below 0 (stop 1). Above 0, "at most" is stated as a limit, but it comes from a sample. The guide's evidence is that it "read 1 to 3 points too high", which is a tendency.
2. `docs/guide/signal-recovered.md:46`: "OLS recovered at most 92% of the signal". The same problem: a certain limit from one estimate with no interval.
3. `docs/guide/signal-recovered.md:53`: "A small model with a high share has found most of what any model found, so little is lost by using it." The first half follows. "Little is lost" doesn't, since the share has no interval and says nothing of the miss in the Target's own unit.
4. `docs/guide/signal-recovered.md:66`: "R² sets B − M beside B alone". Not true for a number Target (stop 3).
5. `eda_helper/charts_models.py:334-335`: "A small model high up recovered most of what any model found." This is true of the sample, but it is printed even where the best gain is 6% and every fitted model reads the same 24 Predictors, as in `late`.
6. `eda_helper/run_log/actions.py:174`: "`reasons` says why an empty cell is empty." Not for every cell (stop 8).

I found no sentence in the new text that claims a cause, and none that says "significant".

## The three costliest stops

1. **"At most" beside −704.8** (stop 1). The reading rule is wrong for that row, and the row flattens the graph.
2. **A share of 100 for a model with a 6% gain** (stop 2). It is the easiest number to misread, and the size of the best gain isn't beside it.
3. **Gain against R²** (stop 3). The two disagree in the same row, the guide says they match, and the median baseline that explains it is in another entry.

**What worked:** the "can't tell" sentences give their number and the limit it missed, such as "36.4% of the rows ... and it needs at least 50%". The opening on noise, that an R² of 0.40 "may be nearly all there is to find, or half of it", made the idea clear on first reading.
