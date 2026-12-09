Beginner-reader report for ticket 38, the guided search in explore. Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b338, diff against 76abdcc.

What I read: everything a user sees that the diff changes. That is the new docstrings in suite_models.py (`fitting_rows_of`, `search_gain_of`, `quantile_model_of` made public), the leaderboard's new sentence, caption and columns, the Confirmation part's new "search's gain" sentence and its Artifact caption, the pin and class-balance warnings, docs/guide/leaderboard.md (lines 25-35 and 65-70), and the glossary entries these use. I did not run the Workflow on the example data. The ticket's own notes say the example fixture took about 55 minutes on this machine, so I read the Report sentences from the code that writes them, not from a Report.

## Stops

1. docs/guide/leaderboard.md:26-27, "The **plain fit** is each model fitted on the Run file's choices ... The guided search's **candidates** are the same models". Also eda_helper/report_explore_models.py:247, "Beside the plain fit, fitted on the Run file's choices and the Proposals accepted, the board ranks the guided search's candidates".
   - I expected one plain fit, since both lines use the singular. In fact there is one per model, and later text says "the best plain fit".
   - CONTEXT.md calls these "Variant" ("A fit made with a different choice from the plain fit"), but the Report and guide say "candidate", and the table's `fit` column says "search". That is three words for one thing.
   - Held me: a reread, plus a glossary lookup.

2. eda_helper/report_explore_models.py:234-237, the new table columns: `fit` = "plain fit"/"search", then "missing values", "rote features", "interactions", "predictors", "class balance".
   - The guide (line 29-30) describes the second one as "the columns the plain fit made from its Predictors, such as a category's counts (on or off)" and never uses the heading "rote features". I had to work out that they are the same thing.
   - The values are raw codes: "elastic_net", "full", "per column", "10".
   - Held me: a reread.

3. The candidate model names, "<model> (searched N)", built at eda_helper/steps_explore_models.py:1145 (`f"{SEARCHED_SET} {len(lists) + 1}"`).
   - I read "ols (searched 1)" as "ols's first search candidate". In fact N numbers a Predictor list that several models can share, the same way "(full)" or "(pruned)" does.
   - Nothing on the page or in the guide explains this.
   - Held me: stuck. I only resolved it from code.

4. Settings are tuned but never shown. guide:28 says candidates are "the same models with choices the search made", and the ticket notes say halving also tunes each model's settings within `suite.budget`.
   - The board shows stage choices only, no settings. A candidate can have every stage column equal to its plain fit's and still be a different row with a different score.
   - Neither the guide nor the Report mentions halving, settings or `suite.budget`.
   - Held me: stuck. I could not explain why two rows that look identical differ.

5. eda_helper/report_explore_confirmation.py:164-169: "the winner, {winner}, a candidate of the guided search, scored {gain} {lower|higher} in {median error|AUC} than the best plain fit ... (95.0% interval {low} to {high}, from the paired difference on the same Unit resamples)".
   - When the gain is negative, the sentence reads "scored -0.4 lower in median error", which is a double negative I had to untangle.
   - The median-error gain is given with no units, unlike guide:74-75 ("10 minutes").
   - Held me: a reread.

6. eda_helper/steps_explore_confirmation.py:353-358, caption: "the gain is the winner's lower median error, above 0 where the winner does better".
   - I first read "the winner's lower median error" as the winner's own median error, not the difference from the plain fit.
   - Held me: a reread.

7. guide:69-70: "The coefficients the Report shows always come from the plain fit."
   - If the winner is a searched ols, the coefficients shown belong to a model that isn't the winner.
   - I expected to be told what to do with that: where the winner's terms are, and whether its model card has them. Nothing says.
   - Held me: stuck on what to read.

8. guide:34-35: "A model pinned with `suite.pin` skips the stages and is fitted at its pinned choices."
   - The code (steps_explore_models.py:843-845) warns and falls back to the plain fit's choice for many pins: reduction, encoding, "blanket", "balanced", "rare_class_sample", and any fill outside the options.
   - The guide never says that.
   - The warning names the pin key, not the column: "... pinned to smote at weights, which this run's search can't fit, so it keeps the plain fit's choice there." "weights" and "features" don't match the board's "class balance" and "rote features".
   - Held me: a reread, then checked the code.

9. guide:31: "the top 10 or the top 25 the screen kept and you didn't reject".
   - "The screen" is not explained on this page. I guessed it means the interaction screen.
   - Held me: a moment.

10. guide:33: "for a Target with a class under 20% of the rows, the class balance (none, or the oversampling `suite.add` names)".
    - It doesn't say that "smote" runs as SMOTE-NC when the list holds a category, yet the column still shows "smote".
    - It doesn't say that "balanced" and "rare_class_sample", which `suite.pin` allows, are never offered.
    - Held me: a moment.

11. No gain sentence for a Target of several classes.
    - steps_explore_confirmation.py:332 returns nothing for it, and neither the Report nor the guide says why the sentence is missing.
    - Held me: a moment.

12. New public docstrings, suite_models.py:1261 (`fitting_rows_of`) and 1333 (`search_gain_of`), have no `>>>` example.
    - The docstring of `fitting_rows_of` is one dense paragraph ("row for row with their Target's numbers, `target` (as `values` holds them)").
    - Held me: a reread.

## Sentences claiming more than their numbers show

- eda_helper/report_explore_confirmation.py:171-172 (Report): "Its interval includes 0, so the search's gain wasn't confirmed: the plain fit does about as well on the Confirmation part." An interval that holds 0 shows a gain wasn't shown. It does not show equivalence, and a wide interval can include large differences either way.
- docs/guide/leaderboard.md:67-68 quotes the same sentence, and line 69 adds: "The plain fit is then just as good a choice". That is a certainty the interval doesn't give.
- The opposite case is silent. When the whole interval is below 0 (the plain fit is clearly better on Confirmation), report_explore_confirmation.py:170 adds nothing, and the sentence still opens "the winner ... scored -x lower", with no plain statement that the search's choice did worse.
- report_explore_models.py:250-251: "so the search's gain over it is measured there". The gain is only written when a candidate wins and the Target is a number or yes/no. Otherwise nothing is measured.

## The three costliest stops

1. Stop 4: candidates differ by settings the board never shows, and nothing a user reads mentions halving or `suite.budget`.
2. Stop 3: "(searched N)" numbers a shared Predictor list, not a candidate, and it is explained nowhere.
3. Stop 7: coefficients always come from the plain fit even when a searched model wins, with no pointer to the winner's own terms.
