**Beginner reader, ticket 65**

**What I read**
- The changed text: `CHANGES.md`, four Statistics guide entries, the Model card sentences, and the changed docstrings in `suite_models.py`, `model_cards.py` and `report_explore_cards.py`.
- No Workflow run. The ticket says every fit on the example Study converged, so its Report should show none of the new sentences.
- Instead I called `_unconverged_html` on six made-up convergence records and read the paragraphs it wrote. I did not see them inside a whole Report.
- I checked that `CONTEXT.md` has no entry for "converge", "solver", "calibration fold" or "tuning fold".

All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-65/`.

## Stops

**1. `eda_helper/report_explore_cards.py:167-169` (Model card): stuck**
> "A fit converges when more iterations would barely change it. One that stops before then could still have changed, so read this model's scores and any coefficients with care."

- I expected to learn what to do. "With care" gives me no action: ignore the model, change a setting, or use another one?
- The library warning for the same event does say "Proposed instead: ...", but it is a separate sentence and the card doesn't point to it.
- The card also doesn't say whether the scores are wrong, or are right for a fit that is unfinished.

**2. `eda_helper/report_explore_cards.py:201` (Model card): stuck**
> "The final fit was stopped early by its solver, before its iteration limit, without converging."

- I expected a reason. "Its solver" is not explained on the card or in `CONTEXT.md`, and I can't tell why it would give up.
- For robust regression, the docstring gives a clear cause: the fit misses over half the rows by nothing, so standard errors are missing. The card leaves that out.
- The guide entries for robust regression, ordered Logit and quantile regression, the models that can show this sentence, say nothing about converging. I had nowhere to look it up.

**3. `docs/guide/linear-svm.md:37-39`: a reread**
> "One that reaches the limit of 1,000,000 passes first gives scikit-learn's warning, shown with the model, and its Model card says it stopped without converging."

- The card will say "The fits in calibration folds 1 and 3 stopped at the limit...". This entry never says the card names folds.
- The approximate kernel SVM's entry does (line 73). Here I had to connect it to "three folds" at line 13 myself.

**4. `eda_helper/report_explore_cards.py:189` with `:164-165` (elastic net's card): a reread**
> "At least one fit on the tuning folds, which choose the penalty, stopped at the limit of 100,000 iterations without converging. The final fit, which its predictions come from, converged, but another penalty might have been chosen."

- "Tuning folds" and "penalty" are new here. The elastic net entry says "its strength chosen on five folds" (line 21), so I had to guess that strength and penalty are the same thing.
- The second sentence helped: it told me the predictions come from a fit that finished.
- The elastic net entry doesn't mention converging or this message.

**5. `CHANGES.md:26-28`: a reread**
> "Prediction intervals for a skewed Target can also change. They widen two quantile regressions, and where one stopped at the limit, 0.4 gave rows one shared interval width instead."

- "They widen two quantile regressions" read as if the intervals change the regressions. I think it means the interval runs between two quantile regression lines, moved outwards.
- It also never says what a user sees now: a width that differs from row to row.

**6. `CHANGES.md:29-30`: a reread**
> "The card tells a stop at the limit from one the solver made itself, and the fits that choose a penalty from the final fit."

- I first read "tells" as "reports", and "choose a penalty from the final fit" as one phrase. It means "distinguishes A from B, and C from D".

**7. Passes, iterations and steps: a moment**
- `docs/guide/linear-svr.md:36` says "the limit of 1,000,000 passes". The card says "the limit of 1,000,000 iterations". `docs/guide/multinomial-logit.md:33` says "more steps".
- The matching number let me connect the first two. Nothing says they are the same thing.

**8. `docs/guide/approximate-kernel-svm.md:29`, `CHANGES.md:17` and the library warning (`eda_helper/suite_models.py:1210`): a moment**
> "the solver can take many iterations to settle"

- The new text says "converge" and the older text still says "settle". The warning says "stopped before it settled" and the card says "without converging", about the same fit. I wondered if they were two problems.

**9. `eda_helper/suite_models.py:351-357`, `SolverStop` docstring: a reread**
> "`stop` is CONVERGED, AT_LIMIT or BY_SOLVER, for the tuning folds AT_LIMIT where any of their fits reached it"

- Two rules share one clause, and "it" is the limit. I needed the constants' comments above to follow it.

## Sentences that claim more than they show

- `CHANGES.md:22`: "A fit now stops when it converges". This is stated for every fit, but the same item later says a fit may still not converge. "Now" also suggests no fit did so in 0.4.
- `docs/guide/approximate-kernel-svm.md:70`, `linear-svm.md:37`, `linear-svr.md:35` and `multinomial-logit.md:33`: "A fit stops when it converges". The next sentence gives the exception, so this is mild.
- `eda_helper/report_explore_cards.py:168-169`: "read this model's scores ... with care". This casts doubt on the scores without a reason. As I understand it, they were measured on Validation rows for the model exactly as it was fitted.

I found no claim of cause and no bare "significant" in the changed text.

## What read easily
- The one-line meaning of "converges" is clear, and it is repeated where I needed it.
- "The fits in calibration folds 1 and 3 stopped at the limit of 1,000,000 iterations" is exact.
- A card whose fits all converged adds nothing, which is right.

## The three costliest stops
1. Stop 1: "with care" gives no action and doesn't say what is wrong with the scores.
2. Stop 2: "stopped early by its solver" gives no reason, and no guide entry covers it.
3. Stop 5: the prediction interval sentence in `CHANGES.md`.
