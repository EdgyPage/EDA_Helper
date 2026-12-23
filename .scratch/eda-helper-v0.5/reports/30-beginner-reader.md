# Beginner reader: ticket 30, kNN's reduced Predictor list

**What I read**
- The whole diff's user-facing text: docstrings, refusals and skip messages, Report sentences, the Run summary note, `CHANGES.md`, and the changed or new guide entries.
- The unchanged guide entries those lead to: `guided-search` and `principal-component-analysis`.
- The Model cards from a real models step, run on the tests' `mixed_study` data with the interval resamples cut down.

**What I did not read**
- I did not run a whole explore Workflow or see its finished Report page. The text around the stage tables and the Run summary caption is read from source.
- `sheet_study` did not finish in my time limit, so the "was not shown better" wording is also from source.
- The ticket changes no Copilot file and no `>>>` example.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-30/`.

## Stops

**1. Stuck. `docs/guide/guided-search.md` lines 36-38 and 59-60 (not changed by the ticket)**
> "For models such as nearest neighbors, the stand-in is the explanatory model for the Target type, such as OLS"
> "The Report says which list each stand-in kept and why."
- `docs/guide/k-nearest-neighbours.md:21` now says "the guided search compares kNN's Predictor lists by kNN's own Validation scores".
- I read both entries, since the card and the search text send me to them, and could not tell which was true. The guided-search entry never mentions kNN's own comparison or the reduced list.

**2. Stuck. Report's search section, `eda_helper/report_explore_leaderboards.py:126-128`, with the kNN reason from `eda_helper/search.py:253`**
> "The loss is the Validation score the stage's table shows."
> "For knn, the reduced list (the principal components of every Predictor) was shown better than the full list (every Predictor), so the search took it."
- The kNN reason prints under the predictors stage's table, but that table leaves kNN out. It has rows only for the two stand-ins, and no "reduced" option.
- I looked for kNN's two losses, could not find them, and wondered if the table was broken. Nothing says kNN's comparison is separate and has no table.
- The lists kNN compared (`full`, `elastic_net`, `reduced`) are saved in the search profile. I found no page code that prints them.

**3. Stuck. The two kNN cards side by side, `eda_helper/report_explore_cards.py:133-137`**
> knn (full): "This model reads its 31 columns as is"
> knn (searched 1): "This model reads 3 principal components (combined scores that hold the rows' main patterns) in place of 30 columns"
- I expected the same count, since both are called every Predictor. The numbers beside them differ too: intrinsic dimension 2.789 against 2.899, contrast 8.901 against 8.85.
- By comparing the Predictor lists I found that the searched model lacks `site_frequency`: the search had turned rote features off. The card does not say so.
- So "full" means two different lists on one page.

**4. A reread. Same card, opening rule from `eda_helper/steps_explore_models.py:1807`**
> "At the predictors stage, the search keeps every Predictor unless another list is shown better... The search compares k-nearest neighbours' Predictor lists by that model's own Validation scores... A later check of runner-up choices can change its list. For knn, the reduced list ... was shown better"
- The answer (which list, by how much) comes after five sentences of rule and version history. I had to reach the end, then go back.
- "At the predictors stage" is also not where kNN's comparison happens.
- "A later check of runner-up choices" does not say whether that check changed this model.

**5. A reread. `eda_helper/search.py:248`**
> "The reduced list lowers the Validation loss by 0.1152, with a paired Validation interval from 0.09154 to 0.1541"
- 0.1152 of what? The leaderboard shows a median miss of 0.4929 for knn (full) and 0.3837 for the searched one, a difference of 0.109. I guessed the loss was the median miss.
- Neither the measure nor the starting loss is given, so I can't tell whether 0.1152 is large.

**6. A reread. `docs/guide/principal-component-analysis.md:17` and `:32` (not changed)**
> "A guided search that uses PCA can try it for k-nearest neighbours, naive Bayes..."
> "The Toolbox keeps the fewest components that capture at least 90% of Training variance."
- The kNN entry says the count is the intrinsic dimension rounded up, or the 90% count if fewer. That is a different rule for the same model.
- The PCA entry also says it is for number Predictors and that FAMD handles mixed ones, but this card's components include a category's columns.
- The card links three guide entries and PCA is not one of them, although "principal component" is its hardest word.

**7. A reread. `eda_helper/report_explore_cards.py:137`**
> "in place of 30 columns: one for each number Predictor and one for each level of a category but its first, all scaled to the same spread."
- At first I read "one for each" as describing the components.
- "each level of a category but its first" also took a second pass. The guide's "one 0/1 column for each level after the first" is clearer.

**8. A reread. `docs/guide/k-nearest-neighbours.md:22` and `docs/guide/intrinsic-dimension.md:20`**
> "Where its scaled design has more than 15 columns"
- "Scaled design" is used before it is explained; the kNN entry describes the design's columns only at line 39.
- No reason is given for 15.

**9. A reread. `eda_helper/report_explore_cards.py:149-151`, the relative contrast sentence**
> "The relative contrast is 8.85 on the columns, and 21.57 on the components: how much farther a row's farthest row is than its nearest, as a multiple of the nearest."
- "A row's farthest row" took two passes. The guide's example (a contrast of 4 means five times as far) settled it.
- The card does not say the number is a median over 200 rows, or whether 8.85 is high or low. It explains only "near 0".

**10. A reread. `docs/guide/intrinsic-dimension.md:29-30`**
> "With many true directions and few rows the estimate reads low: 40 independent columns can read as about 28."
- This is useful, but the entry then says the number caps the components kept. I wondered whether a low reading makes kNN keep too few, and nothing answers that.

**11. A moment. Run summary note, `eda_helper/run_summary.py:546`**
- The caption gives the general list rule and "This rule is new in version 0.5: version 0.4 took...", then adds the kNN paragraph with "This is new in version 0.5, so its scores...".
- Two "new in 0.5" notes run together, and "its scores" needed a look back to see it meant kNN's.

**12. A moment. `eda_helper/report_explore_cards.py:154`**
> "(its Training rows, with any that class balancing added)"
- This appears on a number Target, where there are no classes to balance. I wondered if I had missed a setting.

**13. A moment. `CHANGES.md:85-87`**
> "On wide data, kNN is offered that many principal components"
- "Wide" has no number here (it is more than 15 columns), and "that many" leaves out the 90% cap.

**14. A moment. `eda_helper/steps_explore_models.py:2039`**
> "The search didn't try the principal components of the ... columns k-nearest neighbours reads, since working them out would pass the fit memory limit."
- This is clear, and it says the model is still fitted. I only wondered what the limit is and whether I can change it.

**15. A moment. `docs/guide/k-nearest-neighbours.md:45`**
- One line runs far past the file's usual width. This only affects the source, not the page.

## Sentences that claim more than their numbers show

- `CHANGES.md:86`: "explore measures how many dimensions the rows **really span**." It is an estimate, and the guide itself says it can read 28 for 40.
- `docs/guide/intrinsic-dimension.md:34-36`: "so three components **can hold most of what tells one row from another**." The number does not show this. The share of variance the components hold would, and the card does not give it.
- `docs/guide/intrinsic-dimension.md:36`: "A number close to the count of columns says **each column adds something of its own**." An overall count does not show this for each column.
- `eda_helper/report_explore_cards.py:150-152`: "Near 0, every row is about equally far away, **so the nearest rows say little**." This is a verdict on prediction. The next sentence and the guide say the contrast does not decide that.
- `eda_helper/report_explore_cards.py:135`: "combined scores **that hold the rows' main patterns**". It is stated as fact, with no share of variance beside it.
- `CHANGES.md:87-88`: "only where its Validation score is **clearly better**." The rule is that the paired interval lies wholly above 0, which could be a very small gain. The Report's "shown better", with its size and interval, is the better wording.

I found no claim of cause and no bare "significant".

## The three costliest stops

1. **Stop 1:** the guided-search entry still says a stand-in picks kNN's list, against the kNN entry and the card.
2. **Stop 2:** the Report gives kNN's reason under a table that has no kNN row, and says the loss is in that table.
3. **Stop 3:** the two kNN cards count 31 and 30 columns for "every Predictor", with no word on the dropped `site_frequency`.

**What worked:** the ten-sensors example, the "five times as far" example, and "neither rules the model out" each answered my question at once.
