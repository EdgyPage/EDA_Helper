# Beginner reader: ticket 55, models read by their Predictor count

**What I read**
- The diff against 8b59d26: the Report sentences, headers and captions, the changed docstrings (all private functions) and `CHANGES.md`.
- The Statistics guide entries: all of `one-se-rule.md` and `leaderboard.md`, and the changed parts of `guided-search.md`.
- An explore Report I built from the worktree on the small synthetic example, with the guided search on. The models were baseline, ols, logit, ordered_logit, knn and gradient_boosting, plus the ones explore added. The Targets were order_value, late and priority.

**What I did not read:** the full cheat sheet or every public docstring. The diff changes no public docstring, refusal or Copilot file.

**What the example didn't show:** I read these only in the code:
- the "no interval" and "not shown worse" labels
- the caption for more than 50,000 Training rows
- the size groups of a several-class Target (priority ranked only its baseline)

"Report" below is `<scratchpad>/reader55/study/run-explore-searched-1/report-w380vyut/model_selection.html`. Repo paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-55/`.

## Stops

**1. The size tables say nothing with fewer Predictors does as well, and the next table shows one that does better. Stuck.**
- Where: Report, order_value. Caption at `eda_helper/steps_explore_models.py:485-497`; lists table at `eda_helper/report_explore_models.py:134-153`.
- Quotes:
  - Size groups: "17+ | gradient_boosting (pruned) | 25 | ... | the best", then "5-8 ... worse" and "1-2 ... worse". There is no 9-16 row.
  - Smallest lists, just below: "gradient_boosting | mutual_information | 9 | 43.54".
  - Leaderboard, slot 1: gradient_boosting (pruned), 25 Predictors, 45.33.
- Expected: if a 9-Predictor fit scores 43.54, the 9-16 group shows it and "the best" isn't 45.33.
- Confusion:
  - The caption leaves out "a group with no ranked model", but nothing says the lists table includes fits the leaderboard never ranks.
  - I found the reason only in "The search's path": the list was "not shown better" for the Family, so the search kept the full list.
- `late` does the same. The board says "none used fewer" for gradient_boosting (full), 24 Predictors, AUC 0.6036. The lists table gives gradient_boosting a 2-Predictor list at −0.6267, a higher AUC.
- One sentence above the lists table would have saved me: these fits include ones the search tried and did not rank.

**2. The best list and the smallest list have the same name. Stuck.**
- Where: Report, smallest lists for order_value.
- Quote: "gamma_regression | full | 35 | 53.17 | full | 8 | 54.53" (log_ols is the same).
- Expected: `full` is one list with one length. The guide says "`full` for every one offered".
- Confusion: I couldn't tell which 8 Predictors these are, or how to ask for them. The caption's only hint is "after the search's other choices". I worked out from the leaderboard's "rote features: off" that the 27 missing ones are columns made from the Predictors.
- It also breaks the guide's advice (`docs/guide/one-se-rule.md`): "pin the model to it with `suite.pin`". Pinning `full` alone doesn't say which of the two I get.

**3. Two leaderboard columns differ only by a capital letter. Stuck briefly, then a reread each time.**
- Where: Report, leaderboard of order_value; `eda_helper/report_explore_leaderboards.py:518`.
- Quote: headers "Predictors" (a count) and "predictors" (a list's name). Row 5 reads "Predictors 8 ... predictors full".
- Expected: one meaning per word. A header such as "Predictors read" or "number of Predictors" would do.
- The table now has 18 columns, so the two are far apart and hard to compare.

**4. "best with fewer" sounds like the same model, or a recommendation. Reread.**
- Where: leaderboard columns "best with fewer" and "median_error with fewer"; `report_explore_leaderboards.py:524-527`.
- Quotes:
  - "random_forest (full) ... best with fewer: gradient_boosting (pruned), 45.33"
  - Slot 1: "robust_regression (searched 1), 53"
- Expected: random_forest's own best fit with fewer Predictors.
- Confusion:
  - It is any model on the board. The sentence says so ("names the best ranked model") but not that it can be a different kind of model.
  - Sometimes the named model is better than the row and sometimes worse, and nothing marks which.
  - "median_error with fewer" is a raw column name with words added.

**5. The rule's own number is missing. Reread.**
- Where: sentence above the lists table, `report_explore_models.py:147-151`.
- Quote: "within one standard error of its best list's"
- Expected: a column with the standard error, or the cutoff loss.
- Confusion: for gamma_regression I see 53.17 and 54.53 but can't check that 1.36 is inside one standard error. The guide's example shows the arithmetic (10.0 + 0.4 = 10.4); the table gives nothing to repeat it with. "Standard error" is also not explained on the page, only in the linked entry.

**6. "loss less the best's". Reread, twice.**
- Where: header in both new tables; `report_explore_models.py:129`.
- Expected: "less" to mean "smaller".
- Confusion:
  - It means "minus".
  - "The best" is the best model in the first table and the same model's best list in the second.
  - "Difference from the best (above 0 is worse)" would read at once. Only the first caption says "above 0 is worse".

**7. A score changes sign between tables. Reread.**
- Where: Report, `late`.
- Quote: leaderboard "auc 0.6567"; lists table "best loss −0.6567".
- Expected: the same AUC in both. The caption explains it ("the negative of AUC, so a lower loss is a higher AUC"), but only in the middle of a long paragraph.
- For order_value the same measure is "median_error" on the board and "the median miss" in the captions.

**8. "Side by side" isn't what the board does. A moment.**
- Where: `report_explore_leaderboards.py:68`; `CHANGES.md`.
- Quotes:
  - "The size group puts models that read about as many side by side."
  - "The leaderboard groups models by how many Predictors they use"
- Expected: rows grouped or sorted by size.
- Confusion: the rows stay in score order and the group is only a label. I also had to ask "about as many as what?". The five groups are not listed in this sentence, only in a later caption.

**9. Two tests of "as good as the best" on one page. Reread.**
- Where: leaderboard "tied with the winner" (the intervals overlap), and size groups "against the best: worse / not shown worse" (an interval for the difference).
- Expected: one rule, or a line saying why there are two.
- Confusion: neither the Report nor the guide says which to trust if they disagree. The lists table has the same interval and no verdict column, so I had to judge "−2.979 to 4.44" myself.

**10. Two sentences in the guided search entry. Reread.**
- Where: `docs/guide/guided-search.md`.
- Quotes:
  - "Each stand-in picks options for its own group of models, all but the Predictor list, which each Family ... takes from its own models' fits"
  - "The search compares the Family's best fit on every Predictor with its best fit on any other list, whichever of its models made each."
- Confusion: the exception sits mid-sentence in the first. In the second, "each" could be the fit or the list.

**11. Smaller ones. A moment each.**
- The baseline's "size group" and "best with fewer" cells are blank. The guide says why; the Report sentence doesn't. On priority's three boards the baseline is the only row, so the whole size sentence describes empty cells.
- Priority has no size-group or smallest-list table, and nothing says why. The guide says explore works the lists out "for each Target the guided search ran on, for each model it searched".
- The size groups run 17+, 5-8, 1-2 because the best comes first. I expected 1-2 first.
- `one-se-rule.md` is marked "Level: Black Belt", but it read easily at Green Belt level. Its worked example was the clearest part of everything I read.

## Sentences that claim more than their numbers show

1. Report, above the smallest lists: "It shows how few Predictors could do about as well, and it is never the pick: on rows the search hasn't seen, it is too often worse."
   - It gives no size, no count and no source, and reads as a fact about my data. The guide has the numbers ("about 1 time in 4 for gradient boosting, and 1 in 3 for k-nearest neighbours"). It also breaks off from "about as well" to "worse" in one sentence.
2. Guide, `one-se-rule.md`: "a smallest list scored more than one standard error worse than the best list on the Confirmation part too often to choose by it: about 1 time in 4 ... 1 in 3".
   - It gives no number of trials and names only two models. The ticket's figures have the logistic model's list holding every time, so the general wording is stronger than the evidence.
3. Report, size groups: "worse" in "against the best".
   - It is a flat verdict from one 95% interval on the same Validation rows that chose "the best". "Shown worse on these rows" would match its partner "not shown worse".
4. `CHANGES.md`: "the shortest list that scores about as well as its best on rows it hasn't seen".
   - Those are the Validation rows, which the search did use to choose. The Report uses "rows the search hasn't seen" for Confirmation rows, so the two phrases seem to contradict each other.

## The three costliest stops

1. **Stop 1:** the size groups and "none used fewer" leave out short-list fits that the next table shows scoring better than the winner.
2. **Stop 2:** `full` with 35 Predictors against `full` with 8, so I can't tell what the smallest list is or how to pin it.
3. **Stop 3:** the "Predictors" and "predictors" columns in one 18-column table.
