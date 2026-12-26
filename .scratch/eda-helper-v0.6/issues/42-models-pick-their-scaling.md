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
