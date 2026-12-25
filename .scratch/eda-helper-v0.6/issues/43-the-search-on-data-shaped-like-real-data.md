# 43: The search, measured again on data shaped like real data

Type: task
Status: resolved
Blocked by: -

## What to build

Added 2026-12-25 by [D28](../decisions.md#d28---ratios-and-the-test-data-behind-06).

**What was wrong.** 06's Studies, and those of 14 and 15, drew every number Predictor from one bell curve around 0. A
ratio is made only where every Training value of both columns is above 0 (`interactions._operations_of` and its
`positive_training`), so no ratio was ever tried in them. Skewed columns, counts with zeros, extreme values and columns on very
different scales were never Predictors either; 06 varied the Target's noise alone.

**1. A generator with real shapes,** kept in the repo's tests so that later tickets use it. Its columns are drawn from
different distributions in one Study: long-tailed amounts, counts with zeros, durations, percentages near their ends,
prices on a few values, two-humped mixtures, a column with rare extreme values, and values that go together. The example
Study's own columns are among the shapes. Truths are planted in the forms real processes take: a rate (one amount per
another), a share of a total, a product, a threshold, a pattern in the log, and none.

**2. Forms of a ratio.** For two number columns, compare on it, each made from what Training shows:

- the raw ratio, both ways round (today only the first over the second is made);
- the log of the ratio, which treats twice and half alike and tames a long tail;
- the share of the two, `a / (a + b)`, which stays between 0 and 1 and allows a zero;
- the ratio of the two columns' percentiles, which puts columns from different distributions on one footing;
- the raw ratio scaled or straightened after it is made.

Dividing each column by its own spread first only multiplies the ratio by a constant, so it isn't a form of its own.
Dividing columns centred on 0
isn't tried: the ratio runs off wherever the lower one is near 0.

**A zero below the line** ([D28](../decisions.md#d28---ratios-and-the-test-data-behind-06)): the ratio is still made, with a
number very close to 0 in the zero's place. One guard, in the one function that divides, so no pair is left out for a zero
or a negative value in Training. "Very close" is on the column's own scale: a small part of its smallest size other than
0 in Training, saved with the feature, so new rows and the Replay script divide alike. 0 over 0 is then 0. Such a row's
ratio is very large on purpose. Measure what that does to the models that read size (regressions, kNN, SVMs), beside
trees, and let the log and percentile forms, which tame it, compete.

**3. Measure 0.6's rules again on it,** beside the bell-curve figures: pairs kept with no main effect (14), its false keeps on
at least 40 Studies with nothing planted; models kept or dropped, by Target type (15 and D25), at the sizes 15 used; and
which planted forms explore finds today and which it misses.

**What follows** ([D29](../decisions.md#d29---the-transform-funnel-waits-for-07)). A rule that doesn't hold is brought to the
user with the figures. A form of ratio is built here only if it is a small change that clearly finds more and does no
harm where nothing is planted; the guard for a zero below the line is one if the figures agree. Everything else goes
to [0.7's notes](../../eda-helper-v0.7/handoff-notes.md) with its figures, and this ticket closes.

## Files

A generator module under `tests/toolbox/`, `interactions.py`, `suite_transforms.py`, `rules.json`, `run_file.py`, `dashboard.py`,
the guide's interaction entries, tests, `CONTEXT.md`, `CHANGES.md`.

## Done when

- The measurements are here, with counts and intervals, by shape and by form, and what they change.
- For what is built, tests: a planted rate between two columns of different distributions is found and used by a model; one zero no longer
  hides a pair, and its row gets the guarded ratio, the same on new rows; pure noise keeps no more than 14's bound.
- The added candidates' cost in fits and time is measured. The beginner reader has read the change.

## Comments

- 2026-12-25, the measuring. Nothing in the Toolbox was changed. **In short: the rules of 14 and 15 hold on shaped
  data. Today's ratio is refused for every pair with a zero, and is made one way round only. Offering it guarded
  and both ways round finds more and rarely harms, but adds little to the best model. Most of what a planted
  ratio is worth is lost before any form matters: at the ten places, and at the proof on Validation.**

  **What ran.** The generator is `tests/toolbox/shaped_studies.py`, its tests `test_shaped_studies.py`: 14 number
  shapes, 5 in a Study with 2 categories and a yes/no column. It wasn't changed after any result. 3,850 Studies,
  one row a Unit, on the code at `51882144`, forms put in memory:
  - 1,440 of the interaction stage alone (screen, then its Validation test), 1,200 Training and 400 Validation
    rows.
  - 232 of the whole models step at the same size, its search run again for each form, with 4,000 fresh rows.
  - 288 of eight models fitted with and without one form.
  - 1,890 of the whole models step as merged, for the rules.

  A gain is in points: 100 means a loss of 0, on fresh rows, where the baseline's own loss is 100. The loss is the
  mean absolute miss, or log loss for yes/no. Intervals of counts are 95% Wilson; those of gains are 95% bootstrap
  over Studies. Planted truths hold 20% of the Target's variance (for classes, of the number that was cut), single
  columns 5%.

  **1. What stops a ratio today.** With no low value planted, 558 of the 2,186 number pairs ranked in the ten had
  no ratio: 315 for a zero, 243 for a negative value. With zeros planted below the line, all 72 planted pairs that
  were ranked were refused. Rare tiny values are not refused. Whether a pair is ranked in the ten is another
  matter: 50 of 192 planted pairs were not.

  **2. Which forms the stage keeps** (the planted pair, 80 Studies a truth, a quarter each clean, 1% zeros, 1% tiny
  values and 15% zeros below the line). Nothing planted: any form kept, of 160 Studies.

  | Form | Rate | Reverse rate | Log of the rate | Share | Nothing planted |
  |---|---|---|---|---|---|
  | Today's ratio | 6 | 1 | 0 | 2 | 0, 0% (0 to 2) |
  | Ratio, guarded, one way | 12 | 1 | 1 | 3 | 2, 1% (0 to 4) |
  | Ratio, guarded, both ways | 12 | 22 | 3 | 6 | 4, 2% (1 to 6) |
  | Log ratio | 5 | 15 | 5 | 19 | 2, 1% (0 to 4) |
  | Share, `a / (a + b)` | 1 | 20 | 7 | 23 | 2, 1% (0 to 4) |
  | Percentile ratio, both ways | 11 | 30 | 8 | 16 | 2, 1% (0 to 4) |
  | Ratio straightened (Yeo-Johnson), both ways | 4 | 14 | 7 | 23 | 0, 0% (0 to 2) |
  | All but the straightened | 13 | 34 | 10 | 25 | 6, 4% (2 to 8) |

  No form is best for every truth, nor is a form always the best at finding its own: the log ratio kept 5 of the 80 log
  truths, and the percentile ratio 8.

  **3. What each gives the best searched model** (192 planted Studies, 48 a truth, half number and half yes/no
  Targets), against the same search with no ratio of any kind, which itself gains 8.2 points on the baseline:

  | Offered | Planted pair's form kept | Change in gain | Better, worse by over 0.5 | Against today's |
  |---|---|---|---|---|
  | Today's ratio | 4, 2% (1 to 5) | +0.06 (+0.02 to +0.13) | 7, 0 | |
  | Ratio, guarded, both ways | 38, 20% (15 to 26) | +0.20 (+0.07 to +0.34) | 25, 6 | +0.14 (+0.03 to +0.26) |
  | Log ratio | 38, 20% (15 to 26) | +0.24 (+0.06 to +0.49) | 30, 7 | +0.18 (-0.01 to +0.42) |
  | Share | 45, 23% (18 to 30) | +0.51 (+0.30 to +0.78) | 38, 3 | +0.45 (+0.23 to +0.72) |
  | Percentile ratio, both ways | 50, 26% (20 to 33) | +0.15 (-0.04 to +0.40) | 24, 12 | +0.09 (-0.12 to +0.35) |
  | Straightened, both ways | 41, 21% (16 to 28) | +0.39 (+0.24 to +0.53) | 43, 7 | +0.32 (+0.16 to +0.48) |
  | All but the straightened | 62, 32% (26 to 39) | +0.55 (+0.32 to +0.82) | 52, 9 | +0.48 (+0.27 to +0.75) |
  | The planted form itself, not tested | all | +2.44 (+1.58 to +3.49) | 133, 10 | |

  - By truth (rate, reverse, log, share): ratio +0.06, +0.42, +0.09, +0.25; share -0.01, +0.74, +0.25, +1.07; the
    planted form +1.76, +3.58, +1.89, +2.54.
  - The share beats the guarded ratio by 0.31 (0.09 to 0.58). Every form together is no better than the share alone
    (+0.04, -0.13 to +0.21).
  - On yes/no Targets alone, in AUC times 100: ratio +0.08, share +0.18, the planted form +1.16. Told the form, 3
    Studies' log loss moved by over 30 points, each with boosting on one side, so read the AUC there.
  - Nothing planted (40 Studies): every arm gave the same model as no ratio, the baseline in 39.
  - Being told the form is worth 1.89 points (1.06 to 2.92) more than all the forms together. So the proof, not the
    list of forms, is where a planted ratio is mostly lost.

  **4. What stands in for a zero.** One form added to each model, in points against the same model without it.
  "Linear" is the mean over OLS, elastic net, robust regression and a linear SVR. Number Targets, 32 Studies a row;
  half of the Studies have a high Target where the zero is, half an ordinary one.

  | Truth, zeros, form | Stand-in | Linear | kNN | Trees |
  |---|---|---|---|---|
  | Rate, none, ratio | | +4.14 | +2.87 | +1.40 |
  | Rate, 1%, ratio | half the smallest | +1.22 (+0.68 to +1.82) | +1.17 | +1.25 |
  | | a thousandth | +0.28 (+0.09 to +0.49) | +0.02 | +1.15 |
  | | 1e-9 | +0.28 (+0.09 to +0.49) | +0.01 | +1.15 |
  | Rate, 15%, ratio | half, thousandth, 1e-9 | +1.92, +1.61, +1.61 | +1.70, +1.03, +1.03 | +0.62, +0.66, +0.66 |
  | Log of the rate, none, log ratio | | +4.62 | +4.76 | +1.47 |
  | Log of the rate, 1%, log ratio | half the smallest | +4.19 (+3.36 to +5.00) | +4.57 | +1.31 |
  | | a thousandth | +1.42 (+0.98 to +1.90) | +3.19 | +1.26 |
  | | 1e-9 | +0.14 (+0.04 to +0.26) | +1.05 | +1.26 |
  | Log of the rate, 15%, log ratio | half, thousandth, 1e-9 | +2.73, +0.56, +0.53 | +3.65, +1.05, +0.50 | +0.92, +0.86, +0.86 |

  - **A very large value mostly wastes the feature; it seldom harms.** With 1% zeros, a model that reads size loses
    nearly all that the ratio gave it, and trees lose little. The exception is logit and the linear SVM: 1% zeros
    and a log truth cost them 1.3 points on average with a thousandth (-3.1 to -0.2), 12 in the worst Study, and
    logit failed to fit in 2 Studies with 1e-9. With half, 0.1.
  - A thousandth and 1e-9 can't be told apart for the ratio. **Half the smallest size other than 0 is better for
    models that read size, and the same for trees.** In the stage it kept 26 reverse rates in place of 22, and 2
    false finds of 160 in place of 4.
  - The log mends it only with half. The percentile ratio doesn't: with 1% zeros it gave linear models +0.54 on a
    rate and +0.04 on a log truth. Straightening does on a log truth (+3.53 with a thousandth, +3.99 with half) and
    not on a rate (+0.81, +0.73).
  - The approximate kernel SVM was fitted on 8 Studies a cell only (12 seconds a fit). It showed nothing different.

  **5. The rules again.**

  *Pairs with no main effect (14).* All 480 planted pairs were ranked, half on shaped columns and half on bell
  curves, so the rule does its work. The proof keeps fewer on shaped columns: 80 of 120, 67% (58 to 74) against
  109, 91% (84 to 95) at a 20% share, and 17 of 120, 14% (9 to 22) against 39, 32% (25 to 41) at 6%. The product of
  raw skewed columns is a poorer picture of a pair that works by rank. False keeps by the stage alone, 14's test
  design:

  | | Shaped | Bell curves, same code | 14's figure |
  |---|---|---|---|
  | Nothing planted | 1/120, 1% (0 to 5) | 1/120, 1% (0 to 5) | 1/40, 2.5% (0.4 to 12.9) |
  | One main effect | 1/120, 1% (0 to 5) | 2/120, 2% (0 to 6) | in the same 40 |

  In whole runs with nothing planted, 15 of 720 number and yes/no Studies kept one, 2.1% (1.3 to 3.4).

  *Models kept where nothing is planted (15 and D25).* A model picked, by Training and Validation rows:

  | Target | Rows | Shaped | Bell curves (15) |
  |---|---|---|---|
  | Number | 400, 400 | 1/150, 0.7% (0.1 to 3.7) | 3/300, 1.0% (0.3 to 2.9) |
  | Number | 1,200, 400 | 0/60, 0.0% (0.0 to 6.0) | 1/120, 0.8% (0.1 to 4.6) |
  | Number | 400, 133 | 5/150, 3.3% (1.4 to 7.6) | 1/90, 1.1% (0.2 to 6.0) |
  | Yes/no | 400, 400 | 8/150, 5.3% (2.7 to 10.2) | 8/300, 2.7% (1.4 to 5.2) |
  | Yes/no | 1,200, 400 | 3/60, 5.0% (1.7 to 13.7) | 6/120, 5.0% (2.3 to 10.5) |
  | Yes/no | 400, 133 | 4/150, 2.7% (1.0 to 6.7) | 15/390, 3.8% (2.3 to 6.2) |
  | Yes/no | all | 15/360, 4.2% (2.5 to 6.8) | 29/810, 3.6% (2.5 to 5.1) |
  | Three classes | all | 0/360, 0.0% (0.0 to 1.1) | 0/510, 0.0% (0.0 to 0.7) |

  No low end is above 5%, 15's own test, so **no rule changes**. Yes/no at 400, 400 is the one to watch.

  *Models kept where something is planted*, of 30 shaped Studies, with 15's nearest bell-curve cell in brackets.
  15's main effects were three columns sharing 5%, and here it is one skewed column, so only the pair compares
  closely.

  | Target | Rows | One skewed column, 5% | Rate, 20% | Pair with no main effect, 20% |
  |---|---|---|---|---|
  | Number | 400, 400 | 21 (22/30) | 27 | 28 (22/30) |
  | Number | 1,200, 400 | 24 (23/30) | 28 | 29 (27/30) |
  | Number | 400, 133 | 11 | 24 | 23 |
  | Yes/no | 400, 400 | 14 (43/60) | 29 | 29 (58/60) |
  | Yes/no | 1,200, 400 | 20 (50/60) | 30 | 30 (59/60) |
  | Yes/no | 400, 133 | 5 (10/60) | 19 | 23 |
  | Three classes | 400, 400 | 3 (2/30) | 19 | 11 (5/30) |
  | Three classes | 1,200, 400 | 15 (10/30) | 27 | 23 (15/30) |

  A picked yes/no model gave worse chances than the baseline on fresh rows in 37 of 199 planted Studies, 18.6%
  (13.8 to 24.6), as in 15 (21.4%), so D25's warning is still needed.

  **6. What explore finds and misses today**, at 1,200, 400 rows:

  | Planted, number Target | A model is picked | Its pair is kept |
  |---|---|---|
  | Rate, no low values | 28/30 | 15/30 |
  | Product | 25/30 | 4/30 |
  | Pair with no main effect | 29/30 | 26/30 |
  | Threshold | 24/30 | (one column) |
  | Log of a column | 25/30 | (one column) |
  | One skewed column | 24/30 | (one column) |

  So a model is nearly always found. What is missed is the pair itself: any rate the other way round, any with a
  zero below it, most products of skewed columns, and nearly all pairs on yes/no Targets but the ones with no main
  effect (a rate: 2 of 30). A Target of three classes gets no interaction test at all, as the screen reads only
  numbers and two classes.

  **7. What it costs**, a Study of 1,600 rows: today 25 small fits and 0.29 seconds in the stage; ratio guarded and
  both ways, 45 and 0.48; share with no ratio, 32 and 0.35; both, 57 and 0.60. A search that has a new kept pair to
  try took about 15 seconds more. The number of items kept went from 0.22 to 0.62 a Study with the ratio, 0.59 with
  the share, and 2.07 with all.

  **8. Recommended**, sorted as D29 asks.
  - **(a) Small and safe enough for 0.6: the guard, and the ratio both ways round.** It is still the one operation,
    "ratio", with its two columns also given the other way: one line in `_operations_of`; the guard in
    `_arithmetic_combination_of`; the stand-in learned on Training and saved with the feature, as a product's
    centers are; and `positive_training` gone from the stage and from `_potential_tests_of`. My estimate is 30 to
    50 lines of Toolbox code, before the Replay script, the guide and tests. It finds 38 planted pairs in place of
    4, and its gain for the model is real but small (+0.14). **The stand-in should be half the smallest size, not a
    thousandth**: still on the column's own scale, but not "very close to 0", so the user should be told.
  - **(b) For 0.7's notes, with the figures above:**
    - The share first. It gave the most of any one form (+0.45 on today's, 3 Studies worse than with no ratio, 2
      false finds of 160), needs no ratio beside it, and has only a total of 0 to guard. It is left out of (a)
      because it is a new operation for the Run file, the Dashboard, the guide and the replay. If one new operation
      were let into 0.6, this is the one.
    - The log and straightened ratios: good on their own truths, and to be judged with the funnel's logs. Leave out
      the percentile ratio.
    - The proof loses more than the forms do: 1.89 points. So do the ten places, which left out 50 of 192 planted
      pairs.
    - A product of columns first straightened or ranked, for the pairs a raw product misses on skewed columns (67%
      against 91%).
    - Interactions for Targets of several classes.
  - **(c) A rule of 14 or 15 that fails on shaped data: none.** The user decides nothing here but the stand-in.

  **What weakens this.**
  - The stand-in of half was measured in the stage and in single models. The whole searches used a thousandth.
  - The guard one way alone wasn't searched, so the split of +0.14 between the guard and the other way round isn't
    known.
  - What a zero means is my choice: a high rate in the whole searches. Where the Target is ordinary at a zero, no
    stand-in brings much back at 15% zeros (linear models: +0.1 to +0.2 with a ratio).
  - A truth is one line in one form, with no other main effect. Two of the six pairs have a column that hardly
    varies (temperature, pressure), so their rate is almost one column's main effect and leaves little to find: 5
    of 50 kept with the guarded ratio, 33 of 142 for the rest.
  - A share of the variance of a long-tailed rate is held by a few rows, so 20% is less to find than it was on bell
    curves.
  - Cut for time: 24 planted Studies a cell and Target type in the whole searches, not 30; three-class planted
    cells at 400, 133; product, threshold and log on number Targets alone. The runs took 3.9 hours on 5 processes.

- 2026-12-25, maintainer: what is built here, by D29.
  - **The guard and both ways round.** "Ratio" stays one operation, offered first over second and second over first. A
    zero below the line gets a stand-in learned from Training and saved with the feature; 0 over 0 is 0; a negative value
    is divided as it is. No pair is left out for a zero or a negative value, so `positive_training` goes.
  - **The stand-in** is one named constant, a share of the column's smallest size other than 0 in Training. The user said "a
    number very close to 0"; the later entry on the stand-in gives the rule to build, a floor, and so that another
    share is a change of that constant alone.
  - A saved combination from 0.5 with `positive_training` still replays as it did.
  - Everything else goes to 0.7's notes, with the figures above.

- 2026-12-25, maintainer. **The stand-in, tested again,** after the user asked: "how are we sure that half the closest value is
  valid among numbers of different scales?" 40 Studies, 8 for each of five low columns (two amounts, hours, items,
  a pressure, a temperature), a planted rate, 1% zeros, 1,200 Training rows, gains on 4,000 fresh rows in points of the
  baseline's loss, averaged over OLS, elastic net, kNN and the linear SVR:

  | Below the line | Gain | With one stray tiny value in Training |
  |---|---|---|
  | Half the smallest size, for zeros alone | +0.93 | +0.25 |
  | A thousandth of it, or 1e-9, for zeros alone | +0.26 | +0.25 |
  | Half the 1st percentile of the sizes, for zeros alone | +1.26 | 0.00 |
  | Half the 1st percentile, for anything nearer 0 than it | +1.26 | +1.24 |
  | **The 1st percentile, for anything nearer 0 than it** | **+1.74** | **+1.72** |

  - **Units:** every share of a column's own values gives the same gain with the column multiplied by 1,000 or divided by it.
  - **Shape:** half the smallest rests on one value. One stray tiny value takes most of the gain away, and any rule for
    zeros alone fails there, since the stray row's own ratio runs off.
  - The 1st percentile's floor over half the smallest: +0.81 (0.55 to 1.11), and +1.47 (1.20 to 1.74) with the stray value. It
    is best on each of the five columns. Its worst case is no better: -2.8 against -2.6.
  - **Not shown:** columns with many zeros, a low column that crosses 0, yes/no Targets. The floor's share was picked on these
    same runs.
- 2026-12-25, maintainer. **The floor is set by standard deviations,** the user's idea: "instead of percents, can we retrofit
  that using standard deviations from the data? I'm trying to delop some sort of robust rule that doesn't break on edge
  cases of column distributions". 351 made Studies: nine kinds of low column, with none, 1 in 1,000 or 3% of its values
  made a millionth of themselves; a planted rate; 1,200 Training rows, gains on 4,000 fresh rows. For number Targets, the
  mean over OLS, elastic net, kNN and the linear SVR; for yes/no, over Logit, kNN and the linear SVM:

  | Floor | Number: no stray | 0.1% stray | 3% stray | Yes/no: none | 3% stray | Worst Study, number |
  |---|---|---|---|---|---|---|
  | The lowest 1% | 1.57 | 1.52 | 0.43 | 1.10 | 0.16 | -0.34 |
  | 0.1 plain SD | 1.97 | 1.95 | 1.43 | 1.28 | 0.88 | -0.26 |
  | 0.5 plain SD | 1.61 | 1.60 | 1.50 | 0.98 | 0.93 | -0.15 |
  | Log mean less 2.33 SD | 1.87 | 1.66 | 0.42 | 1.23 | 0.16 | -0.30 |
  | **Log median less 2 robust SD** | **2.23** | **2.21** | **1.66** | **1.40** | **0.93** | **0.00** |
  | 1e-9 | 0.47 | -176 | 0.46 | 0.32 | 0.18 | -7,919 |

  - Over the lowest 1%, on number Targets: +0.86 (0.66 to 1.07). It is ahead on 8 of the 9 columns: counts with 25% and 55%
    zeros, two long tails, a column that crosses 0, two humps, one far from 0 and one with outliers.
  - **Where it isn't:** a column of a few values, half of them the smallest (0.68 against 1.50).
  - A plain SD is close behind, but shrinks to nothing useful on a column that is far from 0 or has far outliers.
  - The 2 was picked on these same runs, from 2 and 2.33.
- **So build this, in place of the half and of the lowest 1%.** Take the sizes other than 0 of the column below the line, in
  Training, and their logs. The floor is `exp(median - 2 x s)`, where `s` is 1.4826 times the median distance of the logs from
  their median: a standard deviation that outliers don't move. Where `s` is 0, as when over half the values are one, use the
  logs' plain standard deviation; where that is 0 too, the floor is that one size. A size below the floor is raised to it,
  keeping its sign, and a zero counts as positive. 0 over 0 is 0. The floor is learned from Training and saved with the
  feature; the 2 is one named constant.
- Tests: each of the nine kinds of column above, both fallbacks, the same answer in other units, and new rows floored
  by Training's floor. The guide says in plain words what the floor is and why.

- 2026-12-25, maintainer. **Nothing is built here: the ratio waits for 0.7.** Asked whether the rule had to be settled now,
  and told that it could move, the user said "sure". The guard, both ways round and the floor are in
  [0.7's notes](../../eda-helper-v0.7/handoff-notes.md), ready to build. 0.6 keeps 0.5's ratio: none is made where either
  column holds a zero or a negative value in Training. What stays is the generator, `tests/toolbox/shaped_studies.py`,
  and the finding that 14's and 15's rules hold on shaped data. The tests begun for the build are not kept.
