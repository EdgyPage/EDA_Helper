# 42: Models pick their scaling, and features are made from scaled columns

Type: task
Status: resolved
Blocked by: 25, 33, 43

## What to build

Added 2026-12-25 by [D27](../decisions.md#d27---models-pick-their-scaling-and-features-are-made-from-scaled-columns).

**Today** (read on `dev` at `77b3d870`): elastic net, the linear SVM and SVR, the kernel SVM and kNN scale every column by
its mean and spread, always. Nothing else is tried. The search turns the rote features on or off together, by two
stand-ins: a boosted tree for the trees, and a plain regression, which scaling can't change, for the rest. A skewed
column is normalized only by prepare's Proposal, once accepted, and no stage compares it with the raw one.

**1. Each model picks its own preparation.** A stage of the search tries, for each model whose fit depends on scale:

- **standard:** mean and spread, as today, and the plain fit's;
- **robust:** median and interquartile range, for columns with extreme values;
- **normalized:** each skewed number column straightened first (Box-Cox, or Yeo-Johnson where it holds zeros or negatives,
  its setting learned from Training), then scaled.

A model whose predictions can't change with scale is told so and tries only what can change it: a plain regression can
gain from **normalized**, and a tree from none of them. No fit is spent on an option that gives the same predictions.

**2. Features are made from scaled and normalized columns in the sweep.** For each engineered feature that its inputs' scale
can change, the sweep offers it made from the raw columns and from the prepared ones: products, splines, distances and
clusters, components, and group aggregates of a skewed column. One that can't change (a date part, a count, a bin by
rank) is offered once. Only
features the sweep makes today: no new kind is added here, and the rest of the transform funnel is
0.7's ([D29](../decisions.md#d29---the-transform-funnel-waits-for-07)). A ratio stays as 43 leaves it.

**3. Each model that depends on scale chooses for itself** whether to read the rote features, and which form, in place of
taking the regression stand-in's answer.

**Rules that hold.** Everything is learned from Training rows alone, and inside a fold where a setting is chosen by folds.
Each option is judged on Validation with today's rule for that stage, and Confirmation chooses nothing. A pin in the Run
file still fixes any of them. The Model card and the Report say which preparation each model took, what the others scored,
and give effects in the column's own units.

**Measure while building.** On 43's generator, with skewed columns, extreme values, very different scales, products of
skewed columns, and none of these: what each part gains on Confirmation, what it costs in fits and time, and how often it
picks other than **standard** where nothing is planted. If picking by the smallest loss does harm on noise, use the rule
for Predictor lists: today's preparation stays unless another is shown better.

## Files

`search.py`, `steps_explore_search_candidates.py`, `steps_explore_search_lists.py`, `steps_explore_search_fits.py`,
`steps_explore_features.py`, `features.py`, `interactions.py`, `suite_models.py`, `suite_transforms.py`, `reduction.py`,
`rules.json`, `run_file.py`, `dashboard.py`, `model_cards.py`, `model_weights.py`, the Replay script's functions, the
Report's explore pages, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a skewed column that helps only when normalized is found and used by a scale-sensitive model; a planted product
  of two skewed columns is found from its prepared form; extreme values make a model take **robust**; a tree spends no fit
  on scaling; nothing is learned from Validation or Confirmation rows.
- The measurement is here, with counts and intervals, and the rule that follows.
- Every new preparation has a function in the Replay script and in the weights, or 25's test fails.
- Its cost in fits, time and memory is bounded by a scaling test. The beginner reader has read the change.

## Comments

- 2026-12-26, measuring, **the rules, written before the main run.** Nothing in the Toolbox is changed: each way is
  put in memory. A gain is in points: the drop in mean loss on 4,000 fresh rows (average miss, or log loss for
  yes/no), in percent of the baseline's own. Intervals are 95% bootstrap over Studies. **(b)** is the gain of the
  best model the whole search picks from every model it is given, trees included. It decides. The same for a
  default run's models alone (OLS or Logit, the median regression, boosting, one tree), and **(a)**, each model's
  own gain, are shown beside it.
  - **Planted:** a curve straight once its skewed column is normalized; a line in a column with 1% extreme values;
    a product of two skewed columns; a bend; a slope that differs by site, or a column less its site's mean. 24
    Studies each for a number and for a yes/no Target. **Nothing for scaling to find:** three ordinary lines, or
    nothing, 60 Studies each for each Target type; and three lines in columns on scales 10^-5 to 10^6, 24 each.
  - **Harm limit,** as in 18: where there is nothing for scaling to find, the average gain isn't shown below 0, and
    its interval stays above -0.5.
  - **Part 1, each model's own preparation.** A way of choosing (the smallest Validation loss, or today's kept
    unless another is shown better) is worth building if its (b) over always **standard** lies wholly above 0 over
    the curve and the extreme values together, within the harm limit. If both pass, the one with the larger gain;
    if neither is shown better than the other, the one that keeps today's. **Normalized** alone, or **robust**
    alone, replaces the three options if its (b) isn't shown lower than theirs.
  - **Part 2, features from prepared columns.** For the pairs the interaction stage makes (product, slope by level,
    deviation from group), over the product and the by-site Studies; for the features a person accepts (spline,
    clipped copy, group mean and deviation), over the bend and the by-site ones. Prepared alone, or both, is worth
    building if its (b) over raw lies wholly above 0, within the harm limit. If both pass and neither is shown
    better, prepared alone, as it is the cheaper.
  - **Part 3, each scale-dependent model choosing its own rote features,** and their form where there are two:
    worth building if its (b) over the stand-in's answer lies wholly above 0 over the planted Studies, within the
    harm limit. By the smallest loss, or kept unless shown better, chosen as in part 1.
  - A part that helps only a model that another one beats, so (a) and not (b), is not built.
  - The kernel SVM is fitted alone, at its defaults, on the first 8 Studies of each kind: a fit takes 12 seconds on
    a number Target. It is in no search here.

- 2026-12-26, **the measuring.** Nothing in the Toolbox was changed. **In short: two small parts earn their place.
  Products and slopes by level made from straightened columns: +1.20 points where such a pair is planted. Each
  model may normalize its skewed columns where that is shown better: +0.20. Neither is shown to cost anything where
  there is nothing to find. Robust scaling, two forms of the accepted features, and a rote-feature choice for each
  model do not earn theirs.**

  **What ran.** 453 Studies drawn from the 14 kinds of number column of 43's generator, 5 in each, 1,200 Training
  and 400 Validation rows, 4,000 fresh. Explore's own search ran once for each way. On the first Studies a
  straightened OLS matched one made by hand from Training alone, and the new features reached the searched models.
  Every planted kind has its 48 Studies, the three scales too.
  - **Cut.** I planned 528 Studies but had worked out the time for 408. At 2.5 hours, the limit set beforehand, I
    stopped the run by the clock. The ordinary lines have 84 Studies and nothing planted 81, not 120 each: 40 to 42
    for each Target type, not the 60 that the rules say.
  - **An early look.** I read the tables once at 409 Studies, taking the run for finished. No rule or way was
    changed after it. One verdict differed then: the smallest loss with normalized alone was past the harm limit
    (-0.11, -0.21 to -0.01), and it ended just inside.

  **1. What changes no prediction** (3 Studies a model, 1,000 fresh rows). Robust scaling changes none for any
  plain regression, LDA, QDA, naive Bayes or tree. Normalizing changes none for boosting and the shallow tree. In a
  random forest it moves a prediction by 0.01 to 0.08 of the predictions' spread, from where a split falls between
  two values: no reason to try it. It changes every plain regression. All three options matter to elastic net, the
  linear SVM and SVR, the kernel SVM and kNN. No fit was spent on the rest.

  **2. (b), the best model the search picks**, in points over today's. "Default" is a default run's models alone.

  | Way | Where it should help | Nothing for scaling to find (213) | Rule |
  |---|---|---|---|
  | **Own preparation**, over the curve and the extreme values (96) | | | |
  | Smallest loss | +0.71 (+0.30 to +1.15); default +0.69 | -0.09 (-0.18 to -0.01); default -0.03 (-0.10 to +0.04) | harm |
  | **Kept unless shown better** | **+0.20 (+0.06 to +0.36); default +0.20** | -0.02 (-0.05 to 0.00); default 0.00 | **passes** |
  | Smallest loss, normalized alone | +0.53 (+0.19 to +0.87) | -0.07 (-0.16 to +0.01) | just inside the limit, see below |
  | Smallest loss, robust alone | -0.01 (-0.36 to +0.38) | -0.05 (-0.13 to 0.00) | no gain |
  | **Pairs**, over the product and the by-site truths (96) | | | |
  | **From prepared columns alone** | **+1.20 (+0.69 to +1.73); default +1.39** | 0.00 (-0.02 to 0.00) | **passes** |
  | From both | +1.24 (+0.77 to +1.72); default +1.35 | 0.00 | passes |
  | **Accepted features**, over raw, the bend and the by-site truths (96) | | of 83 | |
  | From prepared columns alone | -0.83 (-2.98 to +0.64) | -0.10 (-0.27 to +0.07) | no gain |
  | Both, the stand-in choosing | -0.44 (-1.76 to +0.43) | -0.12 (-0.34 to +0.06) | no gain |
  | **Own rote choice**, over all planted (240) | | | |
  | Smallest loss | -0.01 (-0.04 to +0.01) | -0.07 (-0.18 to 0.00) | no gain |
  | Kept unless shown better | 0.00: it changed no choice | 0.00 | no gain |
  | Smallest loss, two forms of the accepted features, over the stand-in's (96) | +0.17 (-0.06 to +0.40) | 0.00, of 83 | no gain |

  - By truth, own preparation kept unless shown better: the curve +0.44 (+0.18 to +0.74), a column less its site's
    mean and slopes by site +0.43 (+0.12 to +0.78), extreme values -0.03 (-0.10 to 0.00). So **it does nothing for
    extreme values.** The smallest loss gave +1.35 on the curve: it finds three times as much, and picks wrongly
    too often elsewhere.
  - **Normalized alone, by the rule, replaces the three options:** it isn't shown lower than all three (-0.18,
    -0.51 to +0.02), where robust alone is (-0.71, -1.13 to -0.32). That was measured with the smallest loss only.
  - **The smallest loss with normalized alone is a close call.** It gives +0.53 where the rule gives +0.20, and its
    harm isn't shown over all 213. It is shown on the ordinary lines (-0.16, -0.33 to -0.02), and at 409 Studies it
    was shown over all. So I keep the rule for Predictor lists, as this ticket asks where the smallest loss does
    harm.
  - Pairs, prepared alone against both: +0.04 for both (-0.16 to +0.26), so the rule takes the cheaper. By form of
    the truth: a product or a slope on the straightened scale +2.66 (+1.86 to +3.47) prepared, +2.55 both; a
    product of the raw columns -0.57 (-1.26 to -0.02) prepared, -0.19 (-0.63 to +0.07) both.
  - The accepted features' averages rest on two yes/no Studies whose picked model gave very poor chances (53 and 69
    points worse). Without the worst one: -0.10 (-1.46 to +0.81). A spline of the raw column was kept in 31 of the
    48 bends and one of the prepared column in 32: its knots are at the same rows either way.
  - By Target type, pairs prepared: numbers +1.99 (+1.09 to +2.92), yes/no +0.40 (+0.03 to +0.83; AUC times 100
    +0.31). Own preparation: numbers +0.35 (+0.09 to +0.65), yes/no +0.05 (0.00 to +0.14).

  **3. How often another preparation than today's is taken**, by any model, and the pick's own change:

  | | Curve | Extreme values | Three scales | Ordinary lines | Nothing |
  |---|---|---|---|---|---|
  | Smallest loss | 47 of 48 | 44 of 48 | 41 of 48 | 72 of 84 | 78 of 81 |
  | the pick changed | 30 | 16 | 22 | 30 | 0 |
  | Kept unless shown better | 16 of 48 | 13 of 48 | 1 of 48 | 0 of 84 | 6 of 81 |
  | the pick changed | 9 | 1 | 1 | 0 | 0 |

  With nothing planted the search picks the baseline in 80 of 81, so no way cost anything there. The cost is on
  ordinary lines: -0.17 (-0.34 to -0.02) by the smallest loss, 0.00 by the rule. A pair was kept with nothing
  planted in 2 of 81 raw, 1 prepared, 2 both.

  **4. (a), each model itself**, points over today's, its settings searched:

  | Model | Curve and extremes: smallest loss | Kept unless shown better | Nothing to find: smallest loss | Kept unless shown better |
  |---|---|---|---|---|
  | OLS | +1.17 (+0.64 to +1.79) | +0.38 (0.00 to +0.94) | -0.16 (-0.29 to -0.06) | 0.00 |
  | Logit | +0.77 (+0.31 to +1.38) | +0.51 (+0.10 to +1.09) | -0.11 (-0.19 to -0.04) | 0.00 |
  | Median regression | +1.62 (+0.86 to +2.49) | +0.82 (+0.21 to +1.63) | -0.22 (-0.36 to -0.09) | 0.00 |
  | Elastic net | +1.14 (+0.38 to +1.91) | +0.40 (0.00 to +0.96) | -0.23 (-0.40 to -0.09) | 0.00 |
  | Linear SVR | +1.55 (+0.77 to +2.42) | +0.87 (+0.26 to +1.69) | -0.20 (-0.33 to -0.08) | 0.00 |
  | Linear SVM | +0.96 (+0.39 to +1.65) | +0.74 (+0.20 to +1.44) | -0.17 (-0.26 to -0.08) | 0.00 |
  | kNN | +2.39 (-0.33 to +6.43) | +0.10 (-0.21 to +0.39) | +0.20 (-0.21 to +0.53) | 0.00 |

  Always robust against always standard, at the default settings on every Predictor:

  | Model | Curve | Extreme values | Nothing to find |
  |---|---|---|---|
  | kNN | +0.93 (+0.53 to +1.32) | +3.29 (+2.40 to +4.18) | +0.59 (+0.40 to +0.78) |
  | Kernel SVM (16, 16, 48 Studies) | +0.81 (+0.11 to +1.71) | +4.27 (+2.31 to +6.38) | +1.12 (+0.53 to +1.83) |
  | Elastic net | +0.06 (+0.02 to +0.12) | -0.34 (-1.00 to +0.08) | +0.02 (0.00 to +0.05) |
  | Linear SVR, linear SVM | 0.00 | -0.01, 0.00 | 0.00 |

  - **Robust is better for kNN and the kernel SVM themselves, and worth little:** of the three tree models, the
    best on those same fresh rows beat kNN in 160 of 209 planted Studies, and in 155 with robust offered. The
    kernel SVM as it stands was, by kind of truth, 1.2 points worse than the baseline to 3.8 better on average.
  - **Always normalizing is wrong:** it costs OLS 2.24 points (1.82 to 2.68) where there is nothing to
    find.

  **5. What it costs**, a Study of 1,600 rows. Fits are the search's, in number and yes/no Studies.

  | | Fits | Seconds of fitting |
  |---|---|---|
  | Today | 50, 49 | 10.2, 4.1 |
  | Own preparation, three options | 59, 54 | 11.4, 4.3 |
  | Own preparation, normalized alone (smallest loss) | 56, 52 | 10.6, 4.4 |
  | Pairs prepared | the same; no more tests | +0.04 in the pair stage |
  | Pairs from both | the same; 7 to 9 more tests | +0.2 in the pair stage |

  Memory: one more copy of each skewed column, 8 bytes a value. Learning how to straighten a column takes 7 ms at
  1,200 rows and 34 ms at 10,000. Robust scaling made the linear SVR's fit slower: 0.9 seconds in place of 0.1, up
  to 6.8.

  **6. Recommended: the smallest build that gives the user both things asked for.**
  - **Build: a preparation stage with two options, standard and normalized,** for the plain regressions, elastic
    net, the linear SVM and SVR, and kNN, after the Predictor lists and before the settings. Today's stays unless
    normalized is shown better by the paired interval. Trees get no such stage, nor does a model whose list has no
    column with a skew past 1. Only columns of the dataset are straightened: by Box-Cox at the power that fits
    best, or Yeo-Johnson where there is a zero or a negative value.
  - **Build: the pairs the interaction stage makes from a skewed number column (product, slope by level, deviation
    from group) made from the straightened column in place of the raw one.** One more step in how a pair is made,
    saved with the feature.
  - **Don't build: robust scaling.** By the rule it goes. The user did ask for models to pick a scaling, and D27
    and the first test of "Done when" name this one, so **the maintainer has to settle that.** If it is kept, keep
    it for kNN and the kernel SVM alone.
  - **Don't build: accepted features in two forms, or a rote choice for each model.** Splines, clipped copies and
    group means stay raw. Date parts, counts, bins and ranks can't change. Location clusters read degrees, and
    kNN's components follow its own preparation.
  - **To 0.7's notes, with these figures:** robust for kNN and the kernel SVM; pairs from both forms; the
    preparation for the kernel SVM, which no search here held; and a rule that finds more than 9 of 48 curves
    without the smallest loss's harm.

  **What weakens this.**
  - **The gains are small** beside the 11.3 points the search already has over the baseline, and own preparation's
    rests on 10 Studies of 96 whose pick changed.
  - **The exact build wasn't run.** Normalized alone was measured with the smallest loss, not with the rule. Own
    preparation with the rule was joined only to pairs from both (+0.80, +0.57 to +1.05, over all planted; -0.02
    where there is nothing to find).
  - **Prepared alone or both is a close call.** The rule takes prepared alone, and it can lose a product that works
    on the raw scale. Both cost 0.2 seconds more. Seen after the results, both looks the safer.
  - Seen after the results: with the rule, the pick turned to a robust model once in 453 Studies, and lost 3.6
    points there. It is the whole harm in the table above.
  - Half of the curves and products and all of the slopes by site are planted on the scale that normalizing aims
    at, so they favour it.
  - The accepted features left out bins, and took a person to accept every spline, clipped copy and group column
    that was proposed.
  - Not measured: Poisson, Gamma, robust regression, LDA, QDA and naive Bayes; Targets of several classes; columns
    with missing values; more than 1,200 Training rows. More Validation rows would let the rule show more.

- 2026-12-26, maintainer. **What is built** ([D34](../decisions.md#d34---what-42-builds-of-scaling)). This replaces parts 1 to 3 above where they differ.
  - **1. A preparation stage with two options, standard and normalized,** for the plain regressions (OLS, Logit, median), elastic
    net, the linear SVM and SVR, and kNN. Today's stays unless normalized is shown better by the paired Validation interval,
    the rule for Predictor lists. A tree spends no fit on it, and a run with no skewed number column spends none at all.
  - **2. Pairs offered in both forms:** product, slope by level and deviation from group, from the raw column and from the
    straightened one. The search chooses as it does among pairs today. Both forms passed the rule. The straightened form
    alone is cheaper, but lost 0.57 points where the raw product was true, against 0.19 for both. That was read after the results.
  - **Not built:** robust scaling, accepted features in two forms, and each model's own choice of rote features. None gained.
    They are in 0.7's notes, with what the kernel SVM and kNN gain by themselves.
  - **"Done when" follows:** the test that extreme values make a model take robust goes. A test takes its place: where nothing
    is planted, today's preparation stays.
  - Models not measured (Poisson, Gamma, robust regression, LDA, QDA, naive Bayes) keep today's preparation.
  - The build itself was never run as one. Run it on 24 fresh Studies of each planted kind it should help and 60 of ordinary
    lines, and record the gain, before the ticket closes.
  - Build after 25's second half: each preparation and each new pair needs its step in a Replay script and its log row.

- 2026-12-26, maintainer. **The build starts now,** as set out in the entry on what is built: the two-option preparation stage, and pairs in
  both forms. 25's parts 1 and 2a are merged, and its Comments say under "For 42" how a new scaling and a feature of a
  scaled column get their step in a Replay script. 44's log takes a row for the stage's choice, with what the other option
  scored, and 45's page and `copilot/20` name the stage. You may edit `copilot/20` for this. Teaching is never cut to fit its
  9,000 characters: split a file or move a part.
- 25's 2b is being built beside this and changes prepare's steps, `replay_recipe.py`'s tables of columns and
  `steps_explore_run_log.py`'s rows on columns. Keep to the search's rows (`steps_explore_run_log_search.py`), the fits and the pairs.
- A Model card gives effects in the column's own units, and says in one sentence when a column was straightened first.
- The gain is measured once more by the maintainer on fresh Studies when the build is done: don't run that here.
- 2026-12-26, tests phase. The tests are at the end of `test_steps_explore_search.py` (the models step: the stage, its rule, pins, resuming,
  cards, weights files, the Report), `test_interactions.py` (`interaction_features_of` and `replay_interaction_of`), `test_run_file.py`
  (`problems_in_run_file`), `test_run_log.py` (the stage's row) and `test_replay_models.py` (a small run of its own, `straightened`: every
  script replays). They fix these names: a search stage and `suite.pin` key `preparation`, `"standard"` or `"normalized"`, held in
  `stage_choices` and a card's `choices`, its trials and comparisons by model; a pair's `change["straightened"]`, by column the power as
  prepare writes it, saved in a combination's `parameters`; and a card's `straightened` entries (`predictor`, `low`, `high`, `effect`).
  A 0/1 number is never straightened. Scaling: `test_a_fit_on_straightened_columns_scales_with_the_rows` and
  `test_making_a_pair_in_both_forms_scales_with_rows`, each at `scaling.ROWS`, not run yet. The stage is held to one more fit a model.
- 2026-12-26, implement phase. **Built:** the stage `preparation` (`search.PreparationFits`, after every list and before the halving), and
  both forms of the three pairs (`interactions.TrainingPowers`). Choices the ticket left open:
  - A power is learned once for each column, on every Training row (at most 200,000, seeded), and every fit reuses it. It never reads the
    Target. Elastic net's folds share it, as they share today's scaling.
  - The power is the one that fits best, not rounded to a standard one. A column has one where its skew is beyond 1 or -1, the power
    brings that nearer 0, and it holds three different values or more. A later value at or below zero is read by Box-Cox as the
    smallest Training value.
  - Both fits of a comparison read every Training row at the Run file's settings, so a model on its full list spends one more fit. A model
    whose list is shorter can spend two. The halving's budget doesn't count them, as it doesn't kNN's list fits. Where the two can't be compared, standard stays.
  - A pair's two forms are each tested beside the raw columns alone. So a plain curve in a skewed column can also be kept as a slope or a deviation.
  - A class balance's added rows are made from the straightened columns.
- **Two tests can't pass as written, and I left them.** (1) `test_a_skewed_column_that_helps_only_when_straightened_is_found_and_used[knn]`:
  on this Study kNN's own list drops `pressure`, and with `amount` alone a power hardly changes which rows are nearest (loss 0.667 standard,
  0.689 normalized). With `value` also rising by 5 times `pressure`, kNN takes normalized (interval 0.22 to 0.40). (2) The slow
  `test_making_a_pair_in_both_forms_scales_with_rows` allows 2.5 bytes a row, but the three columns made hold 24. I measured 42
  bytes a row, 1.36 times the peak for twice the rows, and its time passes. `test_a_fit_on_straightened_columns_scales_with_the_rows` passes, called directly.
- Outside Files: `steps_explore_search.py`, `_neighbours`, `_families`, `_path` and `_rounds`, `steps_explore_model_rows.py`, `_model_replay.py`,
  `_node_gains.py`, `_model_sizes.py` and `_model_cards.py` (each reads or refits a searched model, or reads its stages, so each must know the
  preparation); four `counted` stand-ins in `test_steps_explore_search.py` take `fitted_on_list`'s new keyword; `dashboard.html` and `guide.html` made again.
- `copilot/20` was at its limit: some wording was shortened to fit R9, and its line on `"gate"` now says that it only warns, as 0.6 does.
- 2026-12-26, fix phase. `run_log/actions.py` (outside Files) now explains the log's new `straightened` and `preparation`, without which the packet's dictionary lacks them.
- `judged_by_name`'s stand-in fits in `test_steps_explore_search.py` hold `straightened=None`, a field every fit now has.
- **A tests-phase test's data was wrong, and I changed it, no assertion with it:** the `knn` case of `test_a_skewed_column_that_helps_only_when_straightened_is_found_and_used`.
  kNN's own list kept `amount` alone, and on one column a power hardly changes which rows are nearest (loss 0.667 standard, 0.689 normalized), so
  standard was the right answer. Its Study, "curve and line", now rises with `pressure` too: 1.172 standard, 0.857 normalized, interval 0.22 to 0.40.
- 2026-12-26, review fixes. Fixed: the guide's Box–Cox and Yeo–Johnson entries say when explore straightens; a Model card's average effect states its n,
  how it was drawn and its seed; a card says when an interaction it reads was made from straightened columns; names, the type alias, `value or default` and hard
  expressions. **Both "can't pass as written" tests above are settled:** the kNN one by its Study, and the pair's memory bound is now 48 bytes a row, not 2.5: the three
  columns made hold 24 and the two straightened ones they read hold 16. Measured: 42 a row, time 1.12 times for twice the rows.
- `test_straightening_more_columns_adds_one_copy_of_each_and_no_more` holds the loops over Predictors: finding the powers takes 2.05 times as long for
  8 columns as for 4, its peak flat from 2 to 8, and a fit's rows hold 8 bytes a value for each straightened column. **Declined:** no copy at all. A streamed
  OLS or Logit reads whole columns, and that copy is the cost measured above, on which D34 was decided. It is let go after the fit.
- `copilot/20`: every teaching line cut to fit is back, and R9 is an if/then rule for a pin. Nothing had to be split or moved: each paragraph and bullet is now one line, as in 00,
  which saves the line breaks the limit counts, and a few words said twice in the file are said once. The `"gate"` line keeps its correction, since the gate only warns in 0.6 (`target_gate.py`).
- **Declined, the maintainer's to settle:** a power learned again inside each of elastic net's penalty folds. The folds choose the penalty alone, their scaling is learned on the
  whole sample today, and a power never reads the Target. But this ticket's rule says "inside a fold where a setting is chosen by folds", so it is not met to the letter.
- Declined: one place for the `stage == PREPARATION_STAGE` branches. Each says a different thing (a sentence, a caption, which rows to skip), so a shared table would hide more than it saves.
- **Wording phase.** The beginner reader's report is [reports/42-beginner-reader.md](../reports/42-beginner-reader.md) (its absolute path
  written as `<user folder>`). Fixed: 1 (the card's effect says its unit: the Target's own, or a chance of a yes from 0 to 1), 5 (an interaction
  made from the column is held too), 6 (a pinned model skips the search), 8, 9 (a power "draws in its long tail"), 11 (the rule no longer repeats
  the definitions; the search path's caption now gives them), 12 and 14. Outside Files: `run_log/actions.py` (8), `steps_explore_search_path.py` (11) and
  `copilot/20` (6, 14); `guide.html` made again. Left for the user, since each changes what a text claims or adds to it: 2, 3, 4, 7, 10, 13, 15 and
  the four sentences that claim too much.
- **Fix phase.** Outside Files: none in the Toolbox. Tests updated to this ticket's own changes: `test_report_run_log.py`'s made-up `model_fitted` rows fill
  `straightened` and `preparation`, and `test_steps_explore_search.py` calls `_add_choice_reasons`, the new name of `_add_list_choices`. The card's
  "Each average is over Training rows" says "Each of these changes is a mean over Training rows", since the wording check refuses a bare "average".

### Rows for the one-function table

| Task | The one function |
|---|---|
| The power that straightens a skewed column, or none | `suite_transforms.straightening_power_of` (0.6's 42) |
| Numbers read through such a power, in a fit, a pair, the weights and a Replay script | `suite_transforms.straightened_values_of` (0.6's 42) |
| Whether a model has a preparation to choose | `search.can_straighten` (0.6's 42) |

- 2026-12-26, **the maintainer's answers, built.** The reader's stops 2, 3, 4, 7, 10, 13 and 15, and the four sentences that claimed too much, are
  fixed. How a choice is made is unchanged, and so is every value a pair holds. Elastic net's folds share one power (accepted).
  - **Names:** `standard` is now `as_is`, and `normalized` is `straightened`, in the Run file, the log, the cards, the weights files and the
    Replay scripts. A card or log written at d04abdfa holds the old names, and no release has them.
  - **Outside Files:** `eda_helper/search_comparisons.py` is new, with its row in `tools/toolbox_registry.py`. `search.py` had 1,113 lines, so the
    words on why an option was taken moved there. It has 994 now. `copilot/17` takes two parts moved from `copilot/20`.
  - **Tests changed:** the renamed options, and in `test_only_a_model_that_scaling_can_change_spends_a_fit_on_it` the sorted order that follows
    from them. No check was loosened. The page's refusal of a pin was run in Node 22, and its words are held in `test_dashboard.py`.
  - **Not run:** the beginner reader, on these new sentences.
  - **Not done:** a card says how to work the power of a pair's column by hand, but not that column's smallest Training value. A pair
    doesn't save it, and saving it would change what a pair holds.

  **Sentences a reader sees**

  | Where | Before | After |
  |---|---|---|
  | Report, stages | standard reads each number column as it is, scaled in a model that scales, and normalized first straightens each skewed one | as_is reads each number column as it is, which a model that scales then scales by its mean and spread. straightened first puts each skewed one through a power |
  | Report, stages | a tree splits a column at the same rows either way | a single or boosted tree splits a column at the same rows either way, and a forest at almost the same |
  | Card, column | by Box–Cox with λ -0.01725, and when it goes from ... | by Box–Cox with λ -0.01725. By hand, raise any amount below 1.234, its smallest Training value, to 1.234, then work out (amount^-0.01725 - 1) / -0.01725. When amount goes from ... |
  | Card, effect | Each of these changes is a mean over Training rows, n = ... | the same, then: It is how the model's predictions differ, not what changing the column would do to the Target (named) |
  | Card, pair | straightened first: load (by Box–Cox with λ 0.02). | the same, then how to work each power by hand |
  | Proposal | (load and staff straightened first, by a power such as a log) | (straightened first: load by Box–Cox with λ 0.02 and staff by Box–Cox with λ -0.03) |
  | Proposal | nothing on the raw pair | The same pair made from the columns as they are lowered it by 0.6285 on the same rows (95% paired interval for the drop 0.4633 to 0.8099), and is proposed too, as (name). Accept one of the two, not both: they say nearly the same thing ... Or: and didn't pass, so there is only this form to accept |
  | Refusal of a pin | choose one of "standard". Found "normalized". | random_forest has no preparation to choose, so leave it out, or give "as_is". Found "straightened". The models that have one are (seven). A tree has none: (why). The other models haven't been measured with it |
  | Replay script | (nothing on low values) | Where it is a Box-Cox one, any value below the smallest Training value is raised to that first |
  | Guide, Box–Cox | A later value at or below zero is read as the smallest Training value above zero | Any later value below the smallest Training value is raised to it first, a positive one too: where the smallest is 1, a later 0.5 is read as 1 |
  | Guide, Yeo–Johnson | (nothing on low values) | A later value below every Training one is read as it is, since Yeo–Johnson takes any number |
  | Guide, search | In every stage but the Predictor list's, the smaller estimate wins | The Predictor list and the preparation need more: another option replaces today's only where a paired interval shows it better. In every other stage, the smaller estimate wins |
  | Guide, search | (nothing on the folds) | Elastic net's folds, which choose its penalty, all share that one power, learned on the Training rows without the Target, as they share its scaling |
  | Guide, search | taking the smaller loss without an interval made ordinary straight-line Targets worse | in 84 made-up Studies of ordinary straight lines, it made the search's predictions worse by 0.16 points on average, each point 1% of the baseline's own loss (95% interval 0.02 to 0.33) |
  | Guide, search | A tree has no such stage, since it splits a column at the same rows either way | on 3 made-up Studies for each model, straightening changed none of a single tree's or boosted trees' predictions; a forest's moved by 0.01 to 0.08 of their spread |
  | `CHANGES.md` | A straight line fits such a column badly | A straight line can fit such a column badly |

  Yeo–Johnson's entry held no wrong sentence on low values, and the code raises none there. The card held none either, and `fitted_power_of`'s
  docstring, which a Replay script copies, was wrong as Box–Cox's entry was.

  **`copilot/20` against its base, line by line.** Lines not listed are the same but for line breaks: each paragraph is on one line now.

  | Line | What changed | Verdict |
  |---|---|---|
  | Objective | "how much its rounds take out" is "its rounds", "the choices it may not change" is "its pins", files 08 and 26 by number | nothing lost: R5 and the Term Pin say both |
  | P2 | R9 added | new |
  | R1, "as in W1" | was cut | back |
  | R2 | `preparation` and its options added | new |
  | R3 | files 08 and 18 by number, not by whole name | nothing lost: 00 lists the names |
  | R5, `"off"` | was reworded | back |
  | R5, `"gate"` | "stops the search" is "only warns" | corrected |
  | R6 | wording back; "each with its Artifact id" still out | nothing lost: Output and C3 ask for it |
  | "What each list holds." | out | nothing lost: it repeats its heading |
  | `"relief"`'s example | moved to 17, under Predictor screen, with a pointer | moved |
  | The five summaries of a linked dataset | five bullets are one sentence | nothing lost |
  | R9 | what each option does, who takes it, when to pin. Why a tree has none is in 17, under Preparation | new, part of it in 17 |
  | W1 to W3 | the JSON blocks are indented less | nothing lost |
  | W3 | "the search stopped for returned; search it anyway" is "the gate warned of returned; rank every model anyway" | corrected |
  | C4 | "is the reply's last fenced block" is "is last" | nothing lost: Output asks for one block, last |

  **The pair's memory.** The 42 bytes a row were not what the last entry says. They were the difference between two peaks of different kinds:
  at 250,000 rows, learning a power (29.5 MB), and at 500,000, making the pair (40.1 MB, 80 bytes a row). Making it held 80: the
  raw product 8, the straightened columns twice 32, them centred 16, stacked 16, and the product 8. The second straightened copy, the
  stack, and each straightened column once centred weren't needed, and are let go now. It takes 40 a row: the raw product, one straightened
  column, and three numbers while the other is worked out. The test holds that at 41, with the powers known. With the powers learned
  too, 36.3 a row is measured at these sizes, all of it from learning a power. That bound went from 48 to 37, and the test says how it is made up.

  **Scaling.** Each test run three times by itself, though other sessions kept the machine busy. Each limit is 2.5 times.

  | Test | What doubles | Times as long | Peak memory |
  |---|---|---|---|
  | `test_a_fit_on_straightened_columns_scales_with_the_rows` | rows, 250,000 to 500,000 | 1.97, 1.99, 1.90 | |
  | `test_straightening_more_columns_adds_one_copy_of_each_and_no_more` | skewed columns, 4 to 8 | 1.98, 1.92, 2.02 | 8 bytes a value for each column |
  | `test_the_search_at_most_2_5_times_as_long_doubling_its_candidates` | fits, 8 to 16 | 0.87, 0.91, 0.93 | |
  | `test_the_search_holds_memory_flat_as_its_candidates_double` | fits, 8 to 16 | | flat, as it asserts, three times |
  | `test_making_a_pair_in_both_forms_scales_with_rows` | rows, 250,000 to 500,000 | 1.14, 1.13, 1.21 | 40.0 bytes a row with the powers known, 36.3 with them learned |
  | `test_validation_interaction_work_scales_with_rows` | rows, 250,000 to 500,000 | 2.14, 2.19, 2.05 | |
  | `test_validation_work_scales_with_candidates_and_keeps_scratch_memory_flat` | pairs, 10 to 20 | 1.98, 2.15, 2.12 | flat, as it asserts |
  | `test_controlled_search_scales_with_training_and_full_validation_rows` | rows, 250,000 to 500,000 | 1.43, 1.31, 1.48 | |
  | `test_controlled_search_scales_with_options_and_keeps_peak_nearly_flat` | options, 8 to 16 | 1.25, 1.39, 1.23 | nearly flat, as it asserts |
  | `test_the_families_lists_scale_with_families_and_keep_the_peak_nearly_flat` | Families, 8 to 16 | 1.73, 2.16, 1.65 | nearly flat, as it asserts |

  **One small searched run**, 1,800 rows, a third of them Training, with OLS, the median regression, elastic net, the linear SVR, kNN, boosting and a
  shallow tree. The models step alone, the middle of three runs, on the same busy machine. "Off" is this code with that part switched off.

  | Skewed column | Stage | Straightened pairs | Fits of the search | Pair tests | Seconds |
  |---|---|---|---|---|---|
  | yes | off | off | 15 | 10 | 4.66 |
  | yes | on | off | 19 | 10 | 3.75 |
  | yes | on | on | 19 | 11 | 3.79 |
  | none | off | off | 6 | 10 | 2.95 |
  | none | on | off | 6 | 10 | 3.17 |
  | none | on | on | 6 | 10 | 2.76 |

  So 4 more fits and 1 more pair test with a skewed column, and none without. The seconds show no cost that stands out from the spread of the three
  runs (0.2 to 0.6 seconds). The fits differ by less than one a model, since what the stage chose also changed which models had a later check.

### For ticket 30

- `copilot/20` is at 8,996 of its 9,000 characters. Its next addition needs a split: writing the search (P1, P2, P4) from reading its choices (P3, P5, R6,
  R7 and the lists).
- The gate only warns in 0.6, and these still say that a search stopped: 16's P7 and R11, 17's Term Target gate, 26's Objective, P1, R1, R2, W1
  and C2, the routing in 00 (P25) and 05 (P12), 08's line on a stopped search, and the tasks T2006 and T2008 with 26's.
- 19: a card's `straightened` (its power, its effect between two quartiles, which isn't what changing the column would do), its
  `preparation_choice`, and a formula's term such as `(amount by Box–Cox with λ 0.2)`, with how to work it by hand.
- 18: the Report's table "Each model's preparation of its number columns", and what `as_is` and `straightened` are.
- 04: a straightened pair's Proposal: read what the raw pair did, and accept one of the two, not both.
- 14: a combination's `parameters.straightened`, such as `{"price": {"transform": "box_cox", "lambda": 0}}`.
- 07: the refusal of a preparation pinned for a model that has none.
- 28: the log's `straightened` and `preparation`.
- Tasks for 20: one in dev and one held out that pin `preparation`, and one where the person asks it of a forest.

| Task | The one function |
|---|---|
| A power in words, and how to work it by hand | `suite_transforms.power_text_of`, `suite_transforms.power_by_hand_text_of` (0.6's 42) |
| An interval's end that must show which side of 0 it is on | `search_comparisons.interval_end_text` (0.6's 42) |

- 2026-12-26, **the closing measurement, on the finished build (`d04abdfa`). It passes.** The best model gains 0.95
  points (+0.64 to +1.28) where something is planted that straightening should help. On the 100 Studies with
  nothing for it to find, the model picked was the same in every one. Nearly all of the gain is from the pairs, and
  more of it is on numbers.
  - **The rule, written before any run.** A gain is in points: how much lower the pick's mean loss is on 4,000
    fresh rows than with the new parts off, in percent of the baseline's own loss. The build passes if (1) over the
    planted Studies the 95% bootstrap interval is wholly above 0, and (2) over ordinary lines and nothing planted
    the mean harm is under 0.25 and the interval doesn't reach below -0.5.
  - **What ran.** 244 new Studies, none failed and none cut: 24 of each planted kind for each Target type, 60 of
    ordinary lines, 40 of nothing. 1,200 Training and 400 Validation rows. Each was searched four times: as the
    build ships, with both parts off, and with each part alone. "Off" gives the search no preparation stage and the
    pairs no power. On 3 Studies it matched the code at `e229acea` exactly: the picks, every model's columns and
    loss, and the number of fits.

  | Gain over both parts off, in points | Studies | As it ships | Preparation alone | Pairs alone |
  |---|---|---|---|---|
  | **All planted** | 144 | **+0.95 (+0.64 to +1.28)** | +0.14 (+0.02 to +0.27) | +0.82 (+0.52 to +1.14) |
  | number Targets | 72 | +1.44 (+0.97 to +1.93) | +0.27 (+0.08 to +0.51) | +1.21 (+0.75 to +1.70) |
  | yes/no Targets | 72 | +0.46 (+0.13 to +0.86) | 0.00 (-0.10 to +0.09) | +0.42 (+0.09 to +0.83) |
  | A curve | 48 | +0.18 (-0.07 to +0.44) | +0.17 (0.00 to +0.39) | +0.01 (-0.17 to +0.17) |
  | A product of two skewed columns | 48 | +1.55 (+0.86 to +2.29) | +0.06 (0.00 to +0.18) | +1.55 (+0.86 to +2.29) |
  | the straightened product is the truth | 24 | +3.13 (+2.04 to +4.23) | +0.12 (0.00 to +0.35) | +3.13 (+2.04 to +4.23) |
  | the raw product is the truth | 24 | -0.04 (-0.10 to 0.00) | 0.00 | -0.04 (-0.10 to 0.00) |
  | By site | 48 | +1.13 (+0.66 to +1.67) | +0.18 (-0.08 to +0.49) | +0.89 (+0.44 to +1.41) |
  | a slope for each site | 24 | +1.47 (+0.75 to +2.37) | -0.12 (-0.35 to 0.00) | +1.47 (+0.75 to +2.37) |
  | a column less its site's mean | 24 | +0.79 (+0.23 to +1.44) | +0.48 (+0.05 to +1.02) | +0.31 (-0.01 to +0.82) |
  | **Ordinary lines and nothing** | 100 | **0.00, no pick changed** | 0.00 | 0.00 |

  - With a default run's models alone: +1.13 (+0.70 to +1.64) planted, 0.00 where there is nothing to find.
  - **How often each is taken,** as it ships. The pick changed in 53 of 144 planted Studies: 41 gained more than
    half a point, 3 lost more than that, and the worst lost 3.05.

  | Studies in which | Curve (48) | Product (48) | By site (48) | Lines (60) | Nothing (40) |
  |---|---|---|---|---|---|
  | some model took normalized | 5 | 1 | 4 | 2 | 2 |
  | the pick had taken it | 3 | 0 | 4 | 0 | 0 |
  | a straightened pair was offered | 5 | 23 | 18 | 0 | 0 |
  | a raw product, slope or deviation was offered | 2 | 21 | 17 | 0 | 0 |
  | the pick read a straightened pair | 3 | 23 | 11 | 0 | 0 |

  - **Cost, a Study.** Number Targets: 6.6 more fits on 80, and 1.3 more seconds of processor time on 22.8. Yes/no:
    4.8 more on 79, and 0.8 more on 20.2. Peak memory, on 4 Studies: at most 0.7 MB more, on 105 to 139 MB.
  - **Replay scripts and weights files.** I made 15 whole explore runs of 2,000 rows each. In 7 of them, 3 on a
    number and 4 on yes/no, 11 models had taken what this ticket adds: 7 took the straightened preparation (kNN
    twice, linear SVM, Logit, elastic net, linear SVR, median regression) and 4 a straightened pair (a random
    forest, boosting three times). Every script says "matches", on 54 to 60 scores each, to 13 digits. Every
    weights file, read with numpy alone, gives the run's own predictions and losses on the Validation and
    Confirmation rows. One more script, a shallow tree's, matches too: the run dropped that model, so it has no
    weights file.
  - **What weakens this.**
    - **The preparation stage earns little.** Its +0.14 rests on 9 changed picks of 144, one of them 2.83 points
      worse, and it is all on number Targets. It took normalized for some model in 5 of 48 curves, and the curve's
      own interval as the build ships reaches below 0. It costs most of the extra fits.
    - The typical planted Study gains nothing (the median is 0). Without the 10 largest gains of the 144 the mean
      is +0.54 (+0.34 to +0.77).
    - No harm in 100 Studies doesn't mean none ever: a change of pick in up to about 3 in 100 such Studies would
      fit it. Any harm shows on planted Studies: the two worst were yes/no Targets where a straightened pair led
      from Logit to kNN or boosting.
    - Where the raw product is the truth, one Study of 24 lost the raw pair once both forms were offered (-0.68).
    - Half of the curves and products and all of the slopes by site are planted on the scale that straightening
      aims at.
    - A weights file is given a pair's column ready made. No linear model with a straightened pair, and no
      straightened deviation from group, was among the replayed models here; the ticket's tests cover their
      scripts.
    - Not measured: more rows, missing values, extreme values, Targets of several classes.

- 2026-12-26, maintainer. The measurement above names the options as they were then: `standard` is now `as_is` and `normalized`
  is `straightened`. Both parts stay: the preparation stage earns little by itself, but does no harm shown and costs about a
  second. The [byte check](../../byte-check/e197777f-393c09a7.md) finds 204 of 3,403 files different: the stage's records, the cards'
  preparation, the log and the pages. Every Leaderboard's order and scores are the same, plain and searched.
