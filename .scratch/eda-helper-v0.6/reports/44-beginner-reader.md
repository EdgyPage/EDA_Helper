# Beginner reader: ticket 44, the run log

**What I read.** The diff, plus real logs from this branch. I ran `tests/toolbox/test_run_log.py` (58 passed) with its output in a scratch folder, and opened the `run-log.csv` files it wrote. "Row N" means row N of the explore log: Targets `order_value` and `weight_kg`, 159 rows. It is a small test Study, not the full example.

**What I did not read.** The diff changes no public `eh.` docstring, `>>>` example, notebook text, Statistics guide entry or Copilot file. So I skipped the full cheat-sheet, notebook and guide walk. No repository file was changed.

## Stops

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-44/`.

### Stuck

1. **"full" means two different lists.** `eda_helper/steps_explore_run_log.py:426`, and rows 44, 49 and 51.
   - Row 44: `predictor_list_chosen`, answer `full`. Row 49: "Fitted ols on its full set of 13 Predictors." Row 51: "Fitted ols on its searched 1 set of 5 Predictors."
   - I expected the model that used the chosen "full" list to be `order_value-ols-full`. It is `order_value-ols-searched-1`, with 5 Predictors.
   - `table/search-stages-order_value.csv` shows why: the search's "full" list has 5 Predictors, because the made ones were already switched off. Nothing in the log says so, or says how many Predictors the chosen list has.

2. **The reason for a search choice gives no reason.** `steps_explore_run_log.py:426`: "ols was fitted with each option and scored on Validation, and the search's rule for this stage took this one."
   - I expected the scores, or the rule. I opened the table: `grid` has the lower (better) median error, 8.761 against 8.958 for the chosen `full`. So the row looks like a mistake until you know the rule.
   - Row 53, nine rows later, gives a real reason (an interval that includes 0).

3. **A row replaces another and says the same thing.** Row 121 replaces row 55, and row 139 replaces row 87, with identical sentences.
   - I compared them cell by cell looking for the change. In both, the numbers in `parameters` differ only around the 14th digit (`3.787835108046086` against `3.7878351080460844`). Rows 125 and 141 replace score rows that are equal to 8 digits.
   - `docs/adr/0004-run-log.md` says "A choice made again the same adds nothing." That is not what I saw.

4. **"answer" is `yes` for a leakage check.** `steps_explore_run_log.py:69`, and rows 1, 2, 4 and 5: `leakage_checked`, answer `yes`.
   - I read it as "yes, leakage was found". It means "yes, the check ran". Neither the row nor the dictionary (`eda_helper/run_log/actions.py:92`, "ran, or didn't") says what was found.

### A reread

5. **A Proposal's reason is always the same sentence.** `eda_helper/run_log/log.py:172`: "The Run file gives what would change and the evidence for it."
   - I expected why it was proposed. All 7 explore Proposals and all the prepare ones say this. To learn why, I must find the id in `run.json`.

6. **Rows aren't in the order things happened.** `CONTEXT.md:608`: "in the order it happened".
   - Rows 54 and 55 keep models by their Validation gain. Rows 56 to 60 then say those models were scored. Row 39 (interactions tried) and rows 46 and 47 (settings chosen) come before any fit. Within a step, rows are grouped by kind.

7. **The gain has no measure, unit or confidence level.** `steps_explore_run_log.py:487`: "its best fit's gain over the baseline is 11.62, with an interval from 10.17 to 13.89."
   - 11.62 of what, and a 95% interval? Row 88 says it properly: "gain in mean absolute miss (the mean absolute error) ... (95% interval ...)".

8. **The rule for keeping or dropping is missing from its own row.** The same line, and row 87: "dropped shallow_tree ... −0.01428, with an interval from −0.06261 to 0.02487."
   - The rule, "a model stays only where the whole interval is above 0", appears only two rows later, under `model_unranked`.

9. **The gate's p isn't in its sentence, and changes without a word.** `steps_explore_run_log.py:382`. Row 41: "0 of 99 shuffles of order_value did at least as well as its real values", with `"p": 0.01`.
   - I expected 0. The (0 + 1) / (99 + 1) rule isn't given. Row 136 then replaces row 78, and p goes from 0.42 to 0.85 with no reason for the second test. I guess it is the Predictor accepted in between.
   - `p_within: null` is also unexplained.

10. **"A model of order_value reads it" is untrue of some columns.** `steps_explore_run_log.py:285`. Rows 20 and 21 say it of `order_value` itself and of `order_id`, the Unit key.
    - I stopped to wonder whether the Target or the id was leaking into the model.

11. **"The best of 1 candidate of ols the search tried on Validation."** `steps_explore_run_log.py:410`, and all six `settings_chosen` rows. Best of one is no choice. For `ols`, `settings` is also `{}`.

12. **"Its missing values are filled in 0 rows the models read."** `steps_explore_run_log.py:326`, and rows 112 and 135. I couldn't tell whether anything was filled. The answer, `missing_level`, isn't explained.

13. **The budget row withholds the number.** `steps_explore_run_log.py:82`: "The search has 2 minutes for each Target, which it reads as a number of fits." What number? `planned_fits` gives four counts by stage and no total.

14. **"What each Node adds" isn't there.** `steps_explore_run_log.py:611`: "The chosen model was fitted with the columns of the first 1 Node of 3, in the order set by time."
    - "First 1 Node" needed a reread. The row doesn't name its own dataset in the sentence or say what it added. `order_set_by: time` is unclear.

15. **A column's reason describes the column.** The split's rows in the prepare log (31 and 32): "Whether no model is fitted or scored on the row, though it keeps its part: ..." I expected why it was added. The double negative cost a second read.

16. **The dictionary doesn't explain its own headers or the parameters.** `run_log/log.py:236`: `action, meaning, by, columns, parameters`.
    - Nothing says that `columns` and `parameters` list what a row must fill. No file explains `row` (it holds the model's name), `run_made_predictors`, `fills_its_source`, `is_one_of_several`, `svr_epsilon` or `nearest_bytes`.
    - `run_made_predictors` is `true` on row 51, whose 5 Predictors include none that explore made.

17. **The older-run message sends me two ways.** `eda_helper/report_publish.py:76`: "A new run writes a log. To get a Replay script, run prepare again and then explore again."
    - Is a new explore run enough, or not? I think a new explore run gives a log and only a new prepare gives a script, but I had to work that out. "Run prepare again" also doesn't say "start a new prepare run".

### A moment

18. **`rote_features`, `on`, `off`, `grid`, `relief` and `stand_in` appear bare** in rows 42 to 45. I opened `CONTEXT.md` for "Stand-in model" (one stop). `rote_features` stayed a guess.
19. **`model_kept` names a fit, but its sentence names a model.** Row 54 has `order_value-ols-searched-1` and "The search kept ols". `order_value-ols-full` then has no kept or dropped row.
20. **"Model identifier: The one name of a fitted model".** `CONTEXT.md:619`. The leaderboard table also has a `model` column (`ols (searched 1)`), and the functions file is `order_value__ols__searched__1_functions.py`. That is three spellings.
21. **Nothing where I'd look points to the log.** The packet's `README.md` names `trace.json` but not `run-log.csv`, and `docs/main-readme.md` lists the packet's files without it. Only `CHANGES.md` told me it exists. The ticket gives the page and the Copilot file to 45.
22. **Following a model is undocumented for a user.** `follow_model`, `follow_column` and `follow_file` have no `>>>` example, and don't say how to import them or get `rows`. If they are for maintainers only, ignore this.
23. **A refusal written for a maintainer.** `run_log/log.py:49`: "Add it to run_log/actions.py first." A user should never see it.

## Sentences that claim more than is shown

- `CONTEXT.md:608`: "one row for each thing a run decided, in the order it happened, with who decided it, why, and what a script needs to do it again."
  - The ticket says choices inside the steps of prepare, periods, effects, describe, forecast and experiment aren't logged. Order is by kind within a step (stop 6). A Proposal's row gives neither why nor its change.
- `CHANGES.md`, "A log of what a run decided": "one row for each thing decided, in order, by you or by the Toolbox, with why." The same three gaps. The next sentence, on what it holds in explore, is accurate.
- `docs/adr/0004-run-log.md`: "A choice made again the same adds nothing." Rows 121, 125, 139 and 141 say otherwise.
- `report_publish.py:76`: "because it began before EDA Helper 0.6". The code knows only that the log file isn't there. A deleted log gives the same sentence.
- `steps_explore_run_log.py:285`: "A model of order_value reads it, or a Predictor is made from it." Not so for the Target or the Unit key.
- `steps_explore_run_log.py:410`: "The best of 1 candidate". There was no comparison.
- `steps_explore_run_log.py:487`: "gain over the baseline is 11.62, with an interval from ...". A size with no measure, unit or level.
- `steps_explore_run_log.py:587`, row 95: "baseline (full) ranks first on Validation, the part that chooses the model." True, but the action is `model_picked`, and nothing says that no real model was shown to beat the baseline.

I found no causal claim and no bare "significant". "Isn't shown better than", with its interval (row 53), is a good model for the other reasons.

## The three costliest stops

1. **"full" means two lists (stop 1).** I matched the wrong model to the search's choice, and only another table put me right.
2. **"The search's rule for this stage took this one" (stop 2).** It is the row I most wanted a reason from, and the table seems to contradict it.
3. **Rows that replace a row and say the same (stop 3).** I hunted for a change that was only rounding noise, and then trusted `replaces` less.
