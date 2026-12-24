# Beginner reader: ticket 66

**What I read**
- The diff of `eda_helper/`, `docs/guide/` and `CHANGES.md` against 689c9e47, and `changed-sentences.md`. I did not re-read the whole cheat sheet or the docstrings the diff leaves alone.
- One explore Report built from this worktree on the synthetic example (guided search on, Targets order_value, late and priority). It ran on the shrunken example with 20 resamples, so its numbers are only illustrative.
- kNN's refusal, printed from made-up noise, and `open_run`'s printout after a changed `suite.budget`.
- The Target gate, guided search, one-standard-error, kNN and leaderboard entries: the first in full, the others mainly where changed.

**Not seen in a real run:** the memory-limit sentence, the convergence paragraph, the overruled gate, "noise" and "interaction-only" rows, the preparation sentences and the Dashboard message. I read those in source only.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-66/`. I did not open `CONTEXT.md`.

## Stops

### Stuck

**1. `eda_helper/report_explore_pruning.py:268` (above the record) against `eda_helper/predictor_record.py:382` (in its rows)**
- Above the table: "ols's gain on the relief list over the full list was 0.5738 (paired 95% interval −1.991 to 6.074)".
- In site's row: "Using the first left open whether the Validation score improved: the gain was −0.5738 (95% interval −6.074 to 1.991)."
- It is one comparison printed with opposite signs. I took it for two results until I saw that the row always puts the list holding the Predictor first.
- I also expected the summary above the table to replace the repeats. The rows still carry up to three such comparisons each, so the same three appear over and over.

**2. `eda_helper/report_explore_cards.py:145`, on priority's knn card**
- "The search dropped knn: its best fit, knn (full), wasn't shown to beat the baseline ... The run did not save this fit for prediction. The Statistics guide explains: Target gate, The shuffle test."
- The reason given is the paired gain over the baseline, not a shuffle check. Both links explain a different check from the one that dropped it. The code adds them to any unsaved knn card.
- The same card says "The search dropped", yet the page says the search stopped for priority before trying any list. I could not tell what had dropped it.

**3. `eda_helper/report_explore_models.py:152` and `:162`, with `docs/guide/one-se-rule.md:61`**
- "The last column names those choices too, to copy into the Run file's suite.pin."
- random_forest's cell is only `"random_forest": {"predictors": "pruned"}`, and ols's has two keys where others have four. The guide warns that "a pin that leaves one out takes the plain fit's choice", so I could not tell whether a short cell was complete. (In the source it is: that fit is a plain fit.)
- The pin's keys are `features` and `fills`. The leaderboard calls the same things "rote features" and "missing values". I had to guess the match.

### Reread

**4. `eda_helper/report_explore_pruning.py:145`**
- "the search stopped before any list was tried. The plain fits are still made and scored. The search's path gives its scores."
- For priority there is no "The search's path" any more. This ticket renamed that heading "The check before the search". I looked for a section that does not exist.

**5. `eda_helper/report_explore_leaderboards.py:315`**
- "Where no such interval can be made, the search takes the list with the smallest loss. It is a 95% interval for the difference between the two lists ..."
- "It" follows a sentence about having no interval. The new sentence split "It" from what it names.

**6. `eda_helper/predictor_record.py:534`**
- "Too little was measured to class it as noise. Some evidence was unavailable: the result of the test grid."
- The Report never says why the grid result is missing for distance_km_quantile_bins and most made columns. I wondered whether the run had failed.
- For priority's site, both tests ran (adjusted p = 0.984 and 0.996), so "too little was measured" read oddly.

**7. `eda_helper/predictor_record.py:532`**
- "It isn't classed as noise, since a model's result speaks against that."
- For travel_minutes, three models relied on it (ols's score fell by 15.75), yet the class is "uncertain". The sentence says why it isn't noise, not why it is uncertain. What is missing is that it showed no relation on its own.

**8. Smallest lists table, `eda_helper/report_explore_models.py`**
- ols's "best list" is relief, with loss 59.71. The search's path says "So the predictors stage kept the full list" for ols.
- "Best" here means the smallest loss, not the list the search kept. The caption defines it, but nothing links the two.

**9. `eda_helper/target_gate.py:366-367`, kNN's refusal**
- "About 1 Target in 20 with no relation to its Predictors passes this check by chance ...; that isn't the chance that this refusal misses a weak relation."
- This is a refusal, so I expected the chance of a wrong refusal. I got the chance of a wrong pass, then a denial, and no figure for the one I wanted.

**10. `eda_helper/report_explore_leaderboards.py:72`**
- "The last pair of size columns name the best ranked model ..."
- In the searched table six more columns follow, so they are not the last pair. The new headers are clear, and naming them would be enough.

**11. `eda_helper/steps_explore_search_families.py:170`**
- "The comparison can have used a plain fit, which has the rote features on, so it is weaker evidence for this model."
- "Can have" left me unsure whether it did. The same card says nothing on that.

**12. `docs/guide/guided-search.md:109`**
- "A plain fit still competes on the leaderboard ... can rank first there. That list serves only the stand-in's later stages."
- "That list" now follows a sentence about the list the search did not keep, but it means the kept one. The new sentence was put between them.

**13. `docs/guide/guided-search.md:97-98`**
- "A list of those alone then has nothing left to try" helped me, and the Report's matching sentence made sense because of it. "Those" still needed a look back to "Predictors made by standard transformations", which the Report calls "rote features".

### A moment

**14. `eda_helper/target_gate.py`, kNN's refusal**
- "Its median absolute error (the median miss) (lower is better) was 0.6671": two brackets in a row.
- "74 did as well" should be "at least as well", as the gate's own text says.

**15. `eda_helper/run_plan.py:1533`**
- "For the 3 of this run's 9 steps it can count ... In all, this counts 3 of 9 steps; the model steps aren't estimated yet". It is clear, but said twice.
- "How this run ran" then says "The Run plan estimated under a minute ... The steps took 4.5 minutes", with only "for the work it could count" as a clue that the models step, 84% of the time, was left out.

**16. `eda_helper/steps_explore_search_halving.py:148`**
- "The limit falls as the Target has more classes." The limit was just given as 1 GB. What falls is the number of kernel columns allowed.

**17. `CHANGES.md:34`**
- "Some still may not." May not what? I had to go back to "run until they converge".

**18. `docs/guide/guided-search.md:124`**
- "The Report shows how many components. The Report shows this comparison in a table of its own." This reads like a leftover repeat.

### What now reads easily
- `open_run`: "because the Run file's suite.budget changed since it ran".
- "Scores asked for" on the graph, and "This Target has 2,045 Training rows, no more than the 25,000 ...".
- "In the top 4, each model's interval overlaps the winner's".
- The two-models sentence in a Family's comparison.
- The list-emptied note.
- "shown worse on these rows".

## Sentences that claim more than their numbers show

- `docs/guide/robust-regression.md:45`: "A gap means that some rows, those with large misses, pull OLS's straight line." This gives a cause as certain, for a gap of any size.
- `docs/guide/robust-regression.md:38`: "where they differ, some rows pull the straight line". Same claim, with no size for "differ".
- `docs/guide/relieff.md`: "More noise helped because it changed which rows were nearest". A cause, stated from three made-up datasets at each size.
- `docs/guide/one-se-rule.md`: "The logistic model's (Logit's) held each time." There is no count of how many times its list was shorter, so I can't weigh "each time".
- `eda_helper/report_explore_leaderboards.py`: "so on these rows those they don't share didn't change its score." The code matches scores as printed, so this shows only that they agree to the digits shown.
- `eda_helper/predictor_record.py`: "That model leaned on at least one of the Predictors shuffled together". Stated as certain, from a score that fell when they were shuffled.
- Smallest list text, `eda_helper/report_explore_models.py`: "some models' smallest lists did worse on new rows than one standard error allows." No size or share in the Report. The guide has them (1 in 4, 1 in 3).

## The three stops that cost the most

1. **Stop 1:** the same list comparison shown with opposite signs above the record and in its rows, and repeated in nearly every row.
2. **Stop 2:** the dropped knn card links the Target gate and shuffle test when another check dropped it, under a search the page says had stopped.
3. **Stop 3:** the `suite.pin` column, where short cells look incomplete and the key names differ from the leaderboard's.
