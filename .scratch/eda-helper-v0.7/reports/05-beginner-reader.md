# Beginner read, 0.7 ticket 05: every tested model has a number

**What I read**
- The user-facing diff against `4b2683fc`: `CHANGES.md`, `CONTEXT.md`, two guide entries, the changed docstrings, the action dictionary, the packet README, Report wording and refusals. This was not the full cheat-sheet and notebook pass.
- Run A: the small three-Target walk of `test_predict_script.py`. It has 57 fits, no search, and a Decision that made the models step run twice.
- Run B: one searched run of `test_fit_numbers.py`, 35 fits. I read only its packet, not its pages.
- Both runs are in the scratchpad. I edited nothing in the repo.

Paths below are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-05/`.

## Stops

**1. A rejected fit's `decision` is the id of a different model being kept. Stuck.**
- `eda_helper/run_log/actions.py:511`: "the id of what kept or rejected it, which another row's `decision` gives with its reason"
- Run B, fit 32: `kept` False, `decision` `value-ols-searched-1:kept`, reason "Fitted value-ols-searched-1, on 5 Predictors, ... Of its fits of ols, the search took this one, so it has a Model card."
- I expected why fit 32 lost. "This one" reads as fit 32, but it means fit 29, and fit 32 reads 3 Predictors, not 5. The id ends in "kept" on a row marked not kept. Fits 30, 33 and 34 do the same.
- A reason such as "Passed over for model 29, which the search took" would have answered it.

**2. Two models have the same full name, and the replaced one looks as if nothing happened to it. Stuck.**
- Run A register, 15 and 49: both "OLS for order_value on every Predictor offered". 15 reads 12 Predictors and 49 reads 15. 16 and 50 repeat this, as do the other Targets.
- 15 has `kept` False, no scores, no decision, and the reason "Fitted OLS for order_value on every Predictor offered."
- I had to compare the Predictor lists to work out that a Decision added Predictors and the step ran again. Nothing in the register says 15 was replaced.
- The log did hold a kept row for 15, since replaced. Its life on "How this run decided" still lists `models/order_value/model-15.npz`, which is no longer in the folder.
- `run.build_scripts("15")` answers only "has no recipe of '15'".

**3. Most of the register can't be told apart by name. Stuck, then I skipped it.**
- `eda_helper/model_cards.py:161`: "{count} to check a feature"
- 38 of Run A's 57 rows are of this kind. Ten rows read exactly "OLS for order_value on 13 Predictors to check a feature".
- I expected to see which feature. Those rows have no scores and no decision, and `reason` only repeats the name after "Fitted".
- "tried by the search" (line 159) is milder: Run B has "OLS for value on 3 Predictors tried by the search" three times (18, 25, 32).

**4. The baseline's full name. Reread twice.**
- `eda_helper/model_cards.py:181`: "The baseline for order_value, which reads no Predictor, beside the models on every Predictor offered"
- I couldn't parse "beside the models on". It sounds as if the baseline were fitted alongside something. It is also the longest cell in the leaderboard and the title line of `model-14.py`.
- "The baseline for order_value, which reads no Predictor" would do.

**5. The printed Model card has no number. Reread.**
- `CHANGES.md`, from line 37: "The Model card, the leaderboard and the page "How this run decided" show the number beside the full name."
- `eda_helper/predictions.py:90` prints "Model card: ols (full) for order_value", with neither the number nor the full name. I had just loaded the model and wanted its number for `build_scripts`, so I went back to the Report.

**6. `run.model()` doesn't take the number. Reread.**
- `CONTEXT.md:686`: "what takes a Model number takes it too"
- `CHANGES.md:41`: "`run.model()` takes the model and its Predictors as before"
- I expected `run.model("49")` to work, since its file is `model-49.pkl`. Nothing says plainly that it doesn't. I now have three names for one model: `ols (full)`, `order_value-ols-full` and 49.

**7. "Kept" isn't defined where I meet it. Reread.**
- `CHANGES.md:35` and `CONTEXT.md:679`: "whether the run kept it"
- I read it as "the winner". It means "has a Model card", which only the `register_of` docstring says. The baseline is "kept" too.
- The reason given is no help (`eda_helper/steps_explore_run_log.py:756`): "The run gives each model fitted on its own lists a Model card." I couldn't tell whose lists "its own" are.

**8. The register's columns have no key beside the file. Reread.**
- `branch` is `order_value-branch-1`, `sets` is always `[]`, and `segment_rule` is always "all rows". I looked for a second branch and for what a set is.
- `run-log-actions.csv` explains the log's parameters, but the register renames some: `rows` for `rows_read`, `model` for `row`, `number` for `fit`. `sets` and `kept` aren't in it at all.

**9. One score under two names. Reread.**
- Run B, fit 34 has "validation loss" 5.268143705337449. Fit 35 has "validation median_error" 5.268143705337449.
- I guessed they are the same measure. The action dictionary says "its loss" without saying which.

**10. "The search's list 1". A moment.**
- Run B, fit 29: "OLS for value on the search's list 1". I expected the list's name or how many Predictors it holds. The log's reason does say: 5 Predictors, "full without rote features".

**11. "By its own". A moment.**
- `eda_helper/report_explore_cards.py:158`: "lists every model the run tried by its own"
- By its own what? Its own number. This repeats on every card.

**12. "Fitted The shallow tree for ...". A moment.**
- `eda_helper/steps_explore_run_log_search.py:141`: a capital in mid-sentence, in the log and the register.

**13. Numbers start high and skip. A moment.**
- The Run A leaderboard for order_value shows Models 49, 50 and 14. I wondered where 1 to 13 went and whether a higher number is better. The card's pointer to the register answers the first. The leaderboard's guide entry could say that the number is only the order the fits began in.

**14. A Copilot file is now behind. A moment.**
- `copilot/28-the-run-log.md:12`: "**Identifier**: a model's one name in the log"
- The log now also holds a number, a full name and `model-15`. This file doesn't mention `model_tried` or the register. `copilot/25-a-report-s-views.md:46` still works, but shows only the identifier.

## What read well
- The `build_scripts` refusal lists each file with its identifier: "model-49 (order_value-ols-full)".
- The scripts' openings, apart from the baseline's.
- "How this run decided", with the identifier followed by "(Model 49: OLS for ...)".
- The README's sentence on what a script's name means.

## Sentences that claim more than their numbers show

From this ticket:
- `CONTEXT.md:680`: "a hash of what was fitted, the same in two runs that made the same fit". `CHANGES.md:35` and `actions.py:505` add "with the same version". The glossary leaves that condition out.
- `CONTEXT.md` (Model number) and `CHANGES.md`: "A run that stops and goes on gives the numbers one sitting would have." The ticket's own comments say a run that goes on after a Decision takes new numbers, as Run A did. A reader would take "stops and goes on" to cover that too.
- `CHANGES.md`, from line 29, and the card's "every model the run tried": the ticket lists fits with no number (a prediction interval's two quantile ends, a Predictor screen's halves, the Target gate's shuffled copies). No user text says so.

Older wording, seen in Run A's Report:
- "so the first is 5.643 lower, which is better." It gives a size but doesn't say here what shows the gap is more than chance. The `late` pick beside it does this well: "Their intervals overlap, so this doesn't show that the first is the better model."

I found no causal claim and no bare "significant" in the changed text.

## The three costliest stops
1. **Stop 1:** a rejected fit whose decision and reason are about another model being kept.
2. **Stop 2:** replaced fits that share a full name with their replacement, with nothing saying they were replaced.
3. **Stop 3:** dozens of identically named "to check a feature" rows that don't name the feature.
