# Beginner read, 0.7 ticket 30: the search in the Run log

**What I read**
- The user-facing diff against `3e43d29e`: `CHANGES.md`, `CONTEXT.md`, the action dictionary, the packet README, the docstrings of `run_log`, and the wording of the new log rows and the register. This was not the full cheat-sheet and notebook pass.
- `guide.html` changed only by its glossary. No Statistics guide entry changed.
- Two small runs made with the repo's own test helpers, kept in the scratchpad:
  - **Run W:** Targets `value` and `amount`, 56 fits. The tree is set to a depth that fails.
  - **Run C:** one Target, whose Predictors were changed and the run repeated.
- I read their register, log, README and `search_of` output. For the page "How this run decided" I read the code that writes it, not the page.
- I edited nothing in the repo. My runs had no `option_refused` row, no split, no Causal graph and no time-to-event Target, so I read those only as definitions.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-30/`.

## Stops

**1. The branch says a model is left out, then the search fits it. Stuck.**
- `eda_helper/run_log/actions.py:511-512`: "the models it may fit", "why each other model isn't fitted there, by its name"
- Run W, log row 27: `models` is `["baseline", "ols", "shallow_tree"]`, and `models_left_out` has `"gradient_boosting": "The Run file's suite.only doesn't choose it."`
- Rows 33, 34, 41, 42 and 54 to 57 then score `gradient_boosting` on that same branch, and row 59 chooses a list for it.
- I expected no gradient boosting rows and thought the log was wrong. My guess is that it only stands in to try options for other models. `search_option_chosen` mentions stand-ins, but none of the new rows do.
- The left-out reason, or the `models_left_out` definition, needs to say "it can still try options as a stand-in".

**2. An option is offered, then vanishes. Stuck.**
- Run W, log row 48: `option_offered`, stage `predictors`, option `relief`. The same happens at `family_predictors` (row 62).
- `CHANGES.md:56` on promises "each option it offered, couldn't fit, scored or took, and why". `relief` has no scored, refused or chosen row.
- I found the answer only in `search-stages-value.csv`: `mutual_information` has `same_list_as` = `relief`. The log never says that the two lists were the same.

**3. One choice has two rows and two ids. Stuck.**
- `actions.py:470` `search_option_chosen` (old) and `option_chosen` (new) both say a stage of the search chose an option.
- For ols and interactions, the register's `decision` is `value:interactions:ols`. The new row's is `value-branch-1:interactions:17`.
- I searched the new rows for the register's id and found nothing. Neither definition mentions the other action, so I couldn't tell which one to read.

**4. "Smallest" when the two are equal. Reread twice.**
- Row 35: "off had the smallest Validation loss of the options ols tried." The scores for off and on are both 5.260621390890238. Row 36 (gradient boosting) is the same.
- Row 58: "full had the smallest Validation loss of the options ols tried." It has 1.570062624398867 against 1.5700626243988673 for `elastic_net`, a difference in the last digit.
- I went looking for the difference that decided it. Nothing says "they tied, so the search kept ...".

**5. The runner-up rows. Reread.**
- Row 80: `gain` is null, `gain_low` −5.52, `gain_high` −4.27. "How much lower the other option's Validation loss was" (`actions.py:548`) took me a moment to turn into "it was 4.3 to 5.5 higher". Nothing says that a negative gain means worse.
- Row 79 (fit 31) has `low` and `high` null, though the register gives that fit an interval of 4.589 to 5.784. `actions.py:536` doesn't say these can be empty.
- `tolerance` is 0. The definition is clear once read, but the name suggests an allowance.

**6. The same step three times over. Reread.**
- Rows 76 to 78 are identical but for `place`: stage `halving`, option `{}`, fit 29, "The search read again a fit it had."
- I guessed they are three halving rounds on ever more rows, but the round isn't in the row. `{}` means "no settings to try", which I also had to guess.
- The halving's choice (row 81) comes after the runner-up's (row 80), so I doubted the order.

**7. Two rows with one option and different fits. Reread.**
- Rows 65 and 66: `family_predictors`, option `full`, model `ols`, first fit 15 (loss 5.26), then fit 21 (loss 1.57).
- The difference is that fit 21 reads the interaction chosen earlier. I had to look up both fits to see it.

**8. Reasons written as fragments. A moment, on many rows.**
- "the interaction screen kept 1 that no model reads yet." (`eda_helper/steps_explore_search_moves.py:158`). One what?
- "a power would straighten 1 of the dataset's number columns.", "the models of a Family share one list, by their own fits."
- They start in lower case, beside full sentences. They were written to follow other words, and now stand alone in the log.
- Related: the interactions option is `10` where only one interaction exists. I read 10 as a count, not a limit.

**9. `stands`. Reread.**
- `CONTEXT.md:684`: "A fit from before a change of the run no longer **stands**, and the Register says so."
- In Run C, fit 14 (the baseline) is from before the change and has `stands` True, because the second pass read it again. The glossary, `CHANGES.md:61` and the README (`actions.py:162`) all say "from before", so this looked like a mistake.
- Only `actions.py`'s entry for `model_tried` and the `register_of` docstring give the real rule: the models step neither made nor read it when it last ran.
- The column itself does its job. It told fits 15 and 49, which share a full name, apart at once.

**10. An out-of-date fit's reason names a model that isn't that one. Reread.**
- Run C, fit 29: `stands` False, `kept` False, reason "Fitted value-ols-searched-1, on 5 Predictors, ... so that one has a Model card."
- That identifier now belongs to fit 64. Before the change it was fit 29's own. The row reads as if 29 lost to 64, when it was the winner of the earlier pass.

**11. "Set". Reread.**
- `CONTEXT.md:688`: "which fit serves each Branch, by its Model number, and which serves a row no Branch does."
- The first branch is every row, so I couldn't picture a row that no branch serves. `fallback` always equals the one fit.
- The glossary elsewhere uses "set of Predictors", so "set" in a column named `sets` first read as Predictor sets. A line such as "today it is always one model for every row" would have saved the reread.

**12. `search_of` has no example and no hint of how to use it. Reread.**
- `eda_helper/run_log/search_record.py:69`: "The searches that the `rows` of a run's log tell of, from those that still stand."
- It is public and `CHANGES.md` names it, but nothing says where `rows` comes from (`read_log` on the packet folder), what comes back, or that `steps_at` needs a branch id.
- A mistyped branch gives `[]` from `steps_at` and a bare `KeyError('nope')` from `path_to`.

**13. "To check each new feature against". A moment.**
- `eda_helper/model_cards.py:161`: "OLS for value on 5 Predictors to check each new feature against"
- The sentence seems to stop early. "the comparison for each new feature" would be plainer.
- The feature names themselves are a clear gain: "to check 3 quantile bins of staff".

**14. "Place", "cycle", "depth", "parent". A moment.**
- The definitions are fine. I did wonder why a run with one branch needs them. "A split opens others" (`actions.py`, `branch_opened`) made me look for splits my run doesn't have.

**15. Other text that is now behind. A moment each.**
- `eda_helper/report_decided.py:442`: "run-log.csv holds the same rows, with every parameter of each, and a row for each model an explore run tried". The page now also leaves out the search's steps, and doesn't say so.
- `report_decided.py:501`: "Open a model to read every row the log holds of it". The search's steps that name its fit are filtered out first.
- `copilot/28-the-run-log.md:5`: the page "shows the same rows". This file explains none of the new actions.
- `docs/main-readme.md:996`: "The same log is in `packet/run-log.csv`".

## Sentences that claim more than their numbers show

From this ticket:
- `CHANGES.md:60`: "The register shows overfitting". It shows a Training and a Validation loss side by side. Run W's fit 15 has a Training loss of 5.80 and a Validation loss of 5.26, and nothing says what gap is large. "Lets you look for overfitting" is what it does.
- `CHANGES.md:56`: "The run log holds the whole search, step by step." Stop 2 is a step it leaves out.
- `actions.py:512`: "why each other model isn't fitted there". Gradient boosting was fitted there.
- The `set_frozen` reason: "value-ols-searched-1 ranks first on Validation, and the search has one branch, so that model serves every row." It gives no size or interval. For `amount` the pick is the baseline (`amount-baseline-full`), so the "whole answer" is a model that reads nothing, and the row doesn't say so.

Older wording that the new rows now show:
- "off had the smallest Validation loss of the options ols tried." The two were equal.
- "full had the smallest Validation loss ..." The lead is in the last digit.

Done well: row 59 gives the size, both losses and the interval, and limits it to "on these Validation rows".

## What read well
- The left-out reasons, apart from gradient boosting's: "It can't predict a Target typed as numeric."
- The three sentences an older log gets in `unavailable`. They say plainly what is missing and why.
- The definition of the training loss, including the sample.

## The three costliest stops
1. **Stop 1:** gradient boosting is "left out" of a branch that then scores it eight times.
2. **Stop 3:** two rows and two ids for one choice, with the register pointing to the older one.
3. **Stop 2:** `relief` is offered and never heard of again, because it was the same list as another.
