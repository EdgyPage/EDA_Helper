# Beginner reader: ticket 56, each Family keeps one Predictor list

**What I read**
- The diff against d920f2a: the changed docstrings, printed warnings, Report sentences, Model card text and `CHANGES.md`.
- The Statistics guide entries `guided-search.md` and `leaderboard.md`. The ticket changes neither.
- An explore Report I made from the worktree on the small synthetic example, with the guided search on. The models were baseline, ols, robust_regression, elastic_net, logit, knn, gradient_boosting and random_forest, plus the ones explore added.

**What I did not read:** the full cheat sheet, or every public docstring. No public docstring changed.

**What the example didn't show:** the "no paired Validation interval" and "no fit had a score" wordings did not appear, so I read those in the code only.

The Report is under `<scratchpad>/reader56/study/run-explore-searched-1/`. "Report" below means its `model_selection.html`. Code paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-56/`.

## Stops

**1. Two opposite verdicts on the same model and list. Stuck.**
- Where: Report, "order_value — The search's path", under the predictors stage table. The text comes from `eda_helper/search.py:299-314`.
- Quotes:
  - "For gradient_boosting, the mutual_information list was shown better than the full list (every Predictor): it lowers the Validation loss (the median miss) by 4.157, from 47.7 to 43.54 ... So the predictors stage took it."
  - Two paragraphs later: "For the boosted trees Family, the mutual_information list has the smallest loss but was not shown better: it lowers the Validation loss (the median miss) by 1.987, from 45.53 (gradient_boosting's fit) to 43.54 (gradient_boosting's fit) ... So the search kept the full list".
- Expected: one answer for gradient_boosting, the only boosted-trees model here.
- Confusion:
  - The same model on the full list scores 47.7 in one sentence and 45.53 in the other, and nothing says why. I had to find 45.53 on the leaderboard to guess that it is the plain fit, while 47.7 is the stand-in's smaller fit.
  - Nothing says the second paragraph overrules the first.
  - The `late` Target does the same with `grid`: "shown better" from −0.5848, then "not shown better" from −0.6036.

**2. "(frozen)" and "took" now describe a choice that is not used. Stuck, with stop 1.**
- Where: the predictors stage table caption (`eda_helper/report_explore_leaderboards.py:155`) and the best-of-lists sentence (`:254`).
- Quotes:
  - "the option each chose is marked (frozen) and kept for the stages after it"
  - "The list gradient_boosting took was chosen from 7 different lists"
- Expected: the frozen list is the one the models go on to read.
- Confusion: `mutual_information (frozen)` is marked, but the leaderboard says the boosted trees' list is `full`. In this stage the mark no longer means "kept".

**3. The leaderboard points to a column that isn't there. Stuck.**
- Where: Report, leaderboard of `late`. The sentence is at `report_explore_leaderboards.py:539-544`; the column is added only when the board has a search row (`_board_as_shown`).
- Quote: "The search gave each Family one Predictor list, shown as the family's list."
- Expected: a column headed "family's list".
- Confusion: `late`'s table stops at "Confirmation". It has no "family's list", "fit" or "predictors" column and no row marked "search". The paragraph describes models the table doesn't hold, and I reread the table twice looking for them.

**4. The Family's reason credits the list with a difference between two models. Reread, then stuck.**
- Where: Report, order_value's search path, and the cards of ols, log_ols, robust_regression and elastic_net (searched 1). Text from `search.py:305-314`.
- Quote: "For the linear Family, the pruned list has the smallest loss but was not shown better: it lowers the Validation loss (the median miss) by 0.3958, from 54.47 (log_ols's fit) to 54.07 (robust_regression's fit)".
- Expected: the same model on two lists, as in every earlier comparison.
- Confusion: both the model and the list change, so I can't tell whether the 0.3958 comes from the list. The sentence says "it" (the list) lowers the loss. No sentence says that two models can have made the two fits, or why comparing them is fair.

**5. The card's "every Predictor" is not the list that was compared. Stuck.**
- Where: Model card of robust_regression (searched 1) and the other linear cards. Text from `eda_helper/steps_explore_models.py:2015-2017`, joined at `:2030`.
- Quote: "So the search kept the full list (every Predictor). The search turned the rote features ... off for this model, so here every Predictor means every one but those."
- Expected: "here" covers the comparison just described.
- Confusion: the 54.47 and 54.07 come from plain fits, which the leaderboard shows with rote features "on". Their full list has 35 Predictors. The searched model reads 8 (the path's ols `full` row). The evidence is about one set of columns and the model reads another, and the card implies they are the same.

**6. A list that beats the winner appears in no table row. Reread.**
- Where: Report, the leaderboard paragraph for order_value.
- Quote: "boosted trees, the full list (decided by gradient_boosting on the full list, against gradient_boosting on the mutual_information list)".
- Expected: to find both fits on the board.
- Confusion:
  - The mutual_information fit scored 43.54, better than the winner's 45.33, but it has no slot.
  - The paragraph gives no scores and doesn't say where they are. I found them in "The search's path", much further down.

**7. "decided by X, against Y" gives names but no outcome. Reread.**
- Where: `report_explore_leaderboards.py:535-544`.
- Quote: "To choose, the search compared the Family's best fit on the full list (every Predictor) with its best fit on any other list."
- Expected: the rule. Does the lower score win, or must it be shown better?
- Confusion:
  - The paragraph never says the full list is kept unless the other is shown better. I took it as "lowest score wins", which is wrong for the linear and boosted trees Families. The rule is only in the search path section.
  - "forests, the full list (decided by random_forest on the full list)" (`late`) has one fit and no "against", so nothing was decided.

**8. The 50,000-row note on a run of about 2,000 rows. Reread.**
- Where: the leaderboard paragraph, from `search.py:86-89`.
- Quote: "Past 50,000 Training rows, the search's fits on each list read a sample of 50,000 rows, and the plain fits read them all. A Family's comparison can read one of each, which favours the full list."
- Expected: a note about my run.
- Confusion: `late` has 2,009 Training rows, so it doesn't apply. The Model card shows this note only past 50,000 rows; the leaderboard always does. "one of each" also took a second read: one sampled fit and one full fit.

**9. "predictors" and "family's list" sit side by side and disagree. Reread.**
- Where: leaderboard of order_value, slot 1: `gradient_boosting (pruned) | ... | predictors: pruned | family's list: full`.
- Expected: a model reads its family's list.
- Confusion: "A plain fit keeps the list it was fitted on" does explain it, but only below the table. The winner is the first row a reader meets, and its two cells conflict. The baseline's cell is blank with no reason given.

**10. The guide describes the old design. Stuck, because I trusted it over the Report.**
- Where: `docs/guide/guided-search.md`, linked from this part of the Report. It has no word on Families sharing a list.
- Quotes:
  - Line 60: "Each stand-in picks options for its own group of models."
  - Lines 106-107: "The Report says which list each stand-in kept and why."
  - Line 110: "One model doesn't take its stand-in's list."
  - Lines 121-122: "For up to three models, the search tries the runner-up for interactions and the runner-up for Predictors."
- Confusion: after this ticket no model takes its stand-in's list just because the stand-in chose it, and the runner-up check for Predictors is gone. `docs/guide/leaderboard.md` lists the board's columns but not "family's list".

**11. "At the predictors stage" on a card about a Family's choice. A moment.**
- Where: every searched card, from `search.py:73-76`.
- Quote: "So the search kept the full list (every Predictor). ... At the predictors stage, the search keeps every Predictor unless another list is shown better".
- Confusion: the Family's choice comes after that stage. I wondered whether this was a second rule.

**12. The card's reason is buried in version history. A reread.**
- Where: searched cards, from `search.py:78-84` plus the screens' note.
- Quote: "This rule is new in version 0.5 ... Also new in version 0.5 ... Version 0.4 gave every tree model one list and every other model another. ... New in version 0.5, the search also tries".
- Confusion: about half the paragraph is about versions I never used. The rule is also stated twice.

**13. A kept list with no numbers. A moment.**
- Where: card of gamma_regression (searched 1), from `steps_explore_models.py:2042-2045`.
- Quote: "The generalized linear Family kept the full list (every Predictor): no fit of its models on another list had a smaller Validation loss."
- Confusion: clear, but the two losses are missing where the linear card gives them. This Family also has no line in the search path section, so I looked for one.

**14. `CHANGES.md:99-100`. A moment.**
- Quote: "A Family switches lists when its best fit on another list clearly beats its best fit on the full list on Validation rows."
- Confusion:
  - "Family" isn't explained, and "clearly" has no test beside it. The bullet above names the paired interval.
  - It doesn't say my scores, or the chosen model, can move. The Model card does.
  - The bullet above still says "the same paired interval the runner-up check uses", though that check no longer covers lists.

**15. Data packet caption, `steps_explore_models.py:383-386`. A moment.**
- Quote: "family_list_decided_by names the Family's best fits on the full list and on another, by Validation loss, the one taken first."
- Confusion: I first read "the one taken first" as earliest in time. It means the winning fit is listed first.

**16. Docstrings in `eda_helper/records.py:480-498`. A moment.**
- Quote: "`stand_in` names the stand-in or the Family."
- Confusion: a field called `stand_in` that can hold a Family, or any model, needs its docstring every time.

## Sentences that claim more than their numbers show

- "For the linear Family, the pruned list ... **it lowers the Validation loss** (the median miss) by 0.3958, from 54.47 (log_ols's fit) to 54.07 (robust_regression's fit)". It gives the list as the cause, but the model changed too. The interval, −1.271 to 3.917, also includes a rise.
- "For the boosted trees Family, the mutual_information list ... **it lowers the Validation loss** (the median miss) by 1.987", with an interval from −1.396 to 4.251. "Scored 1.987 lower on these rows" is what the numbers show.
- "For the forests Family, the pruned list **was shown better** than the full list". The numbers support it on these Validation rows (0.7561 to 3.818), but the sentence doesn't limit it to them. The best-of-several caution covers only the models in the stage tables, never a Family's choice, though a Family picks its best from several models and lists.
- "So a model's list **here every Predictor means every one but those**" (the card sentence in stop 5) presents a comparison made with rote features on as evidence for a model fitted without them.
- "A Family's comparison can read one of each, **which favours the full list**." No number or reason comes with it.
- `CHANGES.md`: "**clearly beats**", with no size or test.

I found no overclaim in the two guide entries beyond being out of date.

## The three costliest stops

1. **Stops 1 and 2:** gradient_boosting's list is "shown better", "took" and "(frozen)", then "not shown better" and dropped, with two different scores for the same model on the full list. One sentence would fix most of it: the stand-in's choice only carries the stages, the Family's choice replaces it, and the Family's full-list score comes from the plain fit.
2. **Stops 4 and 5:** the Family's reason compares two different models, with rote features on, and the card then applies it to a model without them. I couldn't tell what the evidence says about the list.
3. **Stop 3:** on `late`, the leaderboard paragraph describes a "family's list" column and searched models that the table doesn't show.

Stop 10, the outdated guide entry, comes next. It is where I went for help with the first two, and it describes the old design.
