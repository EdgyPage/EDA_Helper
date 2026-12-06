# Beginner reader: ticket 38, Model cards

Read on the newest Opus (`.claude/agents/beginner-reader.md`) before the commit. Saved as the
reader wrote it, except that the worktree's absolute path is written relative to the repo and
the scratchpad's as `<scratchpad>`.

Beginner reader report for ticket 38 (Model cards), worktree .claude/worktrees/b38, diff against c724d92.

What I read: the changed docstrings in eda_helper/model_cards.py, suite_models.py, steps_explore.py and report_explore.py; the new guide entry docs/guide/permutation-importance.md; and the Model cards part of explore's Report on the example data. I made that Report by running two tests from tests/toolbox/test_report_explore.py with --basetemp in the scratchpad. Both passed. The Report is <scratchpad>/b38run/example0/study/run-explore-first-look-explore-1/report.html, and the narrowed run's Report is the same path under narrowed0. None of the new functions is in `eda_helper.__all__`, so the cheat sheet and the `>>>` examples don't change. I edited nothing.

## Stops

1. **report_explore.py:1484, which renders as** "Fitted on a stated sample, n = 19,929 rows (every row, no sample drawn); the run's seed is 41."
   - Expected: either "a sample" or "every row".
   - Confusion: the sentence says both. Right beside it, OLS, gamma and log-OLS say "Fitted on every complete Training row", with no n. So I couldn't tell whether gradient boosting, the tree, quantile and robust regression, elastic net and random forest saw fewer rows than OLS. The run's own numbers suggest the 19,929 is every complete Training row.
   - Held me: stuck.

2. **docs/guide/permutation-importance.md:11** "for a model with no formula to read, such as gradient boosting or kNN" and **:20** "every fitted model that has neither a formula (OLS, Logit, Poisson, quantile regression, the Gamma and negative binomial models, log-OLS) nor rules".
   - Expected: robust regression, elastic net and the ordered Logit to be cards with formulas. All three fit coefficients: rules.json calls elastic net "A straight line ... shrinking weak coefficients", and their guide entries talk about coefficients.
   - Confusion: in the Report, robust_regression, elastic_net and ordered_logit cards show library versions and permutation importances, with no formula. Nothing on the card or in the guide says why.
   - Held me: stuck.

3. **The guide link never appears.** report_explore.py:1458-1460 adds the link only when "permutation-importance" is in `links.guide_titles`. eda_helper/guide.html has 0 matches for "permutation-importance" (it wasn't rebuilt), so the example Report has no link to the entry.
   - Expected: a link on the cards' importance tables.
   - Confusion: I couldn't reach the explanation from the card, and had to find docs/guide by hand.
   - Held me: stuck.

4. **report_explore.py:1555** "each category's first level is in the constant."
   - Expected: the first level named, since the card claims "rebuilds each prediction by hand".
   - Confusion: the formula lists site = south/east/west/central/harbour and channel = store/web/(missing), but never says the first levels are north and phone. I only learned them from the shallow tree's rules on another card.
   - Held me: a reread, then a search.

5. **report_explore.py:1573-1580 (the importance paragraph) and its bare table** "| predictor | importance |".
   - Confusion, three gaps:
     - The paragraph says "the mean absolute miss for a number Target, the log loss otherwise" instead of naming the loss this card used. I had to work out that late uses log loss and order_value uses the mean absolute miss.
     - The table gives no unit. The guide's example promises "raises ... mean absolute miss by 1.8 days (n = 20,000 of 240,000 ...)", but the card never writes it that way.
     - Negative values (site −0.02285, fuel_cost −0.2907) aren't explained on the card. Only the guide says one can be "slightly below 0 by chance".
   - Held me: a reread.

6. **report_explore.py:1467**, which renders as "ols (full)", "gradient_boosting (pruned)", "quantile_p90 (full)".
   - Expected: the models' titles, which rules.json has, such as "Elastic net" and "The size-capped random forest".
   - Confusion: raw row ids with underscores. "(full)"/"(pruned)" (the predictor set) isn't explained in this part, and CONTEXT.md has no entry for a predictor set.
   - Held me: a moment, plus a CONTEXT.md lookup.

7. **report_explore.py:1516**, which renders as "distance_km_log: transformed with λ 0".
   - Expected: which transform.
   - Confusion: I know Box–Cox λ only by name. The card doesn't say "Box–Cox" or "λ 0 is the log", and doesn't link box-cox.md. The JSON's Lineage has the plain words, "distance_km by Box–Cox with λ 0 (its log)", but the card shows only the λ.
   - Held me: a reread.

8. **report_explore.py:1552** "The prediction is then multiplied by its smearing factor, 1.144, so it estimates the mean."
   - Confusion: "smearing factor" isn't explained and not linked, though docs/guide/smearing.md exists.
   - Held me: a moment.

9. **report_explore.py:1478-1479 (settings)**, which renders as "l1_ratio 0.5 (default 0.5); 50,000 rows (default 50,000)."
   - Confusion: l1_ratio is a raw parameter name. "50,000 rows" doesn't fit next to "n = 19,929 rows" on the same card. I guessed it is a cap on rows, but of what? The value side shows a unit ("100 iterations") and the default side doesn't ("default 100"). That's readable, just uneven.
   - Held me: a reread.

10. **Baseline cards**, which render as "It reads no Predictor. It has no settings to choose. ... Fitted with The Toolbox EDA Helper 0.1.0, ...".
    - Confusion: the card never says what the baseline predicts (the Training median, per baseline-model.md). Its JSON has no value either, so this card can't be "rebuilt". "Fitted with The Toolbox" has a capital "The" mid-sentence (run_summary.py:436 key, shown by report_explore.py:1568). In the narrowed Report the baseline has no "chosen by suite.only" line, and nothing says it is always fitted.
    - Held me: a moment.

11. **Tree rules (report_explore.py:1491)**, which render as "Where items ≤ 2.5 and items > 1.5: 168.6".
    - Confusion: the number after the colon has no verb ("predicts") and no unit. The bounds come upper-first ("≤ 2.5 and > 1.5"), which makes me reread each one.
    - Held me: a moment.

12. **Table term vs formula term**: the formula writes "[site = south]" and the coefficient table writes "site=south".
    - Held me: a moment.

13. **model_cards.py:8 (module docstring)** "every vetted setting of its row with its default beside it".
    - Confusion: "vetted setting" and "its row" (the model's row in the rules) mean nothing to a newcomer.
    - Held me: a reread.

14. **model_cards.py:41 (ClosedForm docstring)** "\"log\" the log of the Target's mean, or of the Target, for log-OLS".
    - Held me: a reread.

15. **suite_models.py:1460 (permutation_importances_of)** "weighted as every overall score is".
    - Confusion: what weights?
    - Held me: a moment.

16. **docs/guide/permutation-importance.md:46** "for a yes/no Target or one of classes, the log loss".
    - Confusion: "one of classes" reads as a typo.
    - Held me: a moment.

17. **docs/guide/permutation-importance.md:35** "a Predictor near 0 may come out slightly below it".
    - Confusion: "it" means 0, but it reads as "below the Predictor".
    - Held me: a reread.

18. **docs/guide/permutation-importance.md:6** "Source checked: no".
    - Confusion: should I trust this entry less?
    - Held me: a moment.

19. **CONTEXT.md:313 (looked up for "Model card")** "so the model can be rebuilt and used on new data after the run".
    - Confusion: model_cards.py:1 now says "read, checked and rebuilt", dropping "used on new data". An importance-only card can be neither rebuilt nor used on new data, so the glossary and the cards disagree.
    - Held me: a reread.

## Sentences that claim more than their numbers show

- **report_explore.py:1451** "Each fitted model's Model card: what it read and how it was fitted, so it can be checked and rebuilt." The same claim is in model_cards.py:108's caption. The baseline cards and every importance-only card (gradient boosting, random forest, naive Bayes, robust regression, elastic net, ordered Logit) hold nothing to rebuild a prediction from.
- **report_explore.py:1576-1578** "...shuffled among those rows, which breaks that Predictor's link to the Target. The larger it is, the more the model leans on that Predictor; near 0, it hardly does."
  - "breaks that Predictor's link" assumes a link exists. random_forest (full) gives distance_km 7.626, travel_minutes 6.02 and fuel_cost 6.912. On the same rows gradient boosting gives 0.077, 0.092 and −0.037, and OLS's distance_km interval is −1.925 to 1.913.
  - A reader will read 7.6 as "distance matters to order_value". The card gives no interval and no warning about near copies, and these three are exactly the overlapping Predictors that the pruned set drops.
  - "near 0" has no scale: is 0.0005545 log loss near 0?
- **docs/guide/permutation-importance.md:34-35** "on thousands of rows one shuffle moves the misses by much more than chance does for a Predictor the model uses". This is a certainty with no number behind it. The Toolbox shuffles once and never measures the chance spread, yet the section is headed "how the Toolbox checks".
- **docs/guide/permutation-importance.md:48-49** "with distance_km's link to the Target broken, the model misses by 1.8 days more on a typical row". A rise in the mean absolute miss is an average over rows, not a typical row's rise, and it again assumes a link.
- **report_explore.py:1558** "Its formula, which rebuilds each prediction by hand". This is true only once you know each category's first level, which the card doesn't name (stop 4).

## The three costliest stops

1. Stop 1: "a stated sample, n = 19,929 rows (every row, no sample drawn)". It contradicts itself on almost every non-formula card, and I couldn't tell which models saw fewer rows.
2. Stop 2: robust regression, elastic net and the ordered Logit get importances instead of formulas, while the guide says importance is "for a model with no formula to read". I couldn't work out why.
3. Stop 3, with stop 5: no link from the cards to the permutation-importance entry (guide.html not rebuilt), and an importance table with no loss named, no unit and unexplained negatives. I couldn't read the numbers from the Report alone.
