# 14: The verification harness

Research for [14](../issues/14-the-verification-harness.md), on
`research/14-verification-harness` from `fb93904`. The harness is `research/verification/` on
that branch, which 15 to 18 branch from. It changes nothing in `eda_helper/` and calls the
Toolbox's own functions. Its checks ran at 2,000, 5,000 and 20,000 rows, single-threaded,
with 20 seeds unless stated. They are judged by counts and scores, since other work shared
the machine and its seconds are only rough. Every trial is in the record,
`research/verification/trials.csv` (2,052 trials, ticket "14"). Each rate below is a Wilson
95% interval from it (`checks --summary`).

## In short

The reduction procedure and the stop rules can be judged against answers known in advance.
Every planted answer is confirmed except two, which the checks show to be estimator limits:

- **Dimension.** TwoNN recovers (a)'s 3 (3.06 to 3.54, 60/60 within ±20%) and the swiss
  roll's 2 (1.86 to 2.10, 60/60). Levina-Bickel does too (2.83 to 2.94; 1.76 to 1.84).
- **The clear winner.** The reference search picks (e)'s clear winner in **20 of 20 seeds**
  at each row count (rate 1.00, interval 0.84 to 1.00). Its margin over the runner-up is at
  least 1.8 Validation standard errors (median 5.0) at 2,000 rows, and 10.4 (median 13.5) at
  20,000.
- **Cost.** Today's halving on scenario (a) at 20,000 rows, with 23 candidates over four
  models, takes 29 seconds and 23 fits. The reference search over (e)'s spaces takes 11
  seconds. A rule on a scenario runs well within a few minutes.

Two things in the plan changed, and three findings bear on 15 and 16:

1. **(e) carries its own small grid.** A clear winner can't be planted in advance inside the
   halving's random plan, because its draws put several near-equal settings side by side. So
   each (e) scenario states its candidate space: kNN at 5, 25, 100 and 200 neighbours for the
   clear winner, and eight tree settings for the tie. The halving's own plan
   (`planned_space`) stays available for every scenario.
2. **The known dimension of pure noise and of 12 columns is out of the estimators' reach.**
   On (c), whose true dimension is 40, TwoNN reads 26 to 30 and Levina-Bickel 22 to 24, both
   well short. That is these estimators' known bias in high dimension. It still lands above
   the procedure's "d̂ > ~20" refusal line, so the refusal step works. On (b), whose true
   dimension is 12, TwoNN is within ±20% in 60/60 seeds. Levina-Bickel misses in 6 of 20 at
   2,000 rows (9.4 to 9.8).
3. **Levina-Bickel misreads (d) above 2,000 rows (2.25 to 2.33, 0/40 within ±20%), and TwoNN
   does not (2.44 to 2.98, 60/60).** With more rows, a row's 10 to 20 nearest neighbours
   start to cross the one-hot steps of the categories. For 15: use TwoNN, as §3 proposes.
4. **Parallel analysis over-counts on one-hot designs.** On (d) it keeps 5 components at
   2,000 rows and 13 at 20,000 (planted: 3). The standardized one-hot columns of the 10-level
   noise category clear the random threshold once n is large. The Toolbox's 90% variance
   count keeps 12. On (a) both give exactly 3. On (b) parallel analysis gives 0 (every
   eigenvalue is about 1): to step 4, that has to mean "don't reduce", not "keep 0".
5. **For 16: under 25,000 Training rows the explore search already fits each halving
   candidate once.** On (a), today's halving asked for 35 scores but made 24 fits. The
   search's own cache (`steps_explore_models._score_on_validation`, keyed by the Training and
   Validation rows) answers rungs 2 and 3, since `_nested_samples` gives every rung the same
   rows. So S1's "31% fewer fits" is already true of fits and seconds. What S1 would change
   is the charge: the allowance is spent and the search's path is counted as if they were
   fits. The halving's pick equalled the reference's in 11 of 11 runs, by construction.

## The scenarios and their known answers

Each scenario has a fixed world, drawn once from its own seed (the embedding and the
weights). Each seed draws a sample of that world, so the answer is the same for all 20 seeds.
Every Target is a number, and the search ranks by the median absolute error
(`segments.ranking_measures_of`), so a scenario's noise floor is 0.6745 times its noise's
spread. Rows are split 60/20/20 (Training, Validation, Confirmation) with no Unit key.
`truth_rows` adds rows from the same world that no model reads (left out through the `truth`
column), on which a candidate's population loss is measured. `Known` holds each answer.

| Scenario | How it is planted | Dimension | Best components | kNN meaningful | Best model, settings | Floor |
|---|---|---|---|---|---|---|
| (a) `a` | 3 latent normals times a fixed 3x40 normal matrix, noise 0.02 in each column; Target sin(1.5 z1) + 0.5 z2² - 0.5 z2 z3 + N(0, 0.3²) | 3 | 3 | yes | - | 0.20 |
| (b) `b` | 12 independent normals; Target Σ w_j x_j (even j) or w_j sin(2 x_j) (odd j), w from U(0.6, 1), + N(0, 0.5²) | 12 | 12 (no reduction) | yes | - | 0.34 |
| (c) `c` | 40 independent normals; Target an independent N(0, 1) | 40 | 0 | no | the baseline | 0.67 |
| (d) `d` | (a)'s z through 20 columns at scales 10^U(-3, 4) with offsets; categories z1's quartile (4 levels), z2's tercile (3) and 10 levels of noise; (a)'s Target | 3 (scaled, one-hot) | 3 | yes | - | 0.20 |
| (e) `e_clear` | x1..x4 normal; Target 2 sin(3 x1) cos(3 x2) + N(0, 0.1²); space kNN at 5, 25 (default), 100, 200 neighbours | - | - | yes | kNN, 5 neighbours | 0.07 |
| (e) `e_tie` | x1..x3 normal; Target 3·[x1 > 0] + N(0, 2²); space the shallow tree at depths 2-5 and gradient boosting at 4 held-back settings | - | - | - | none: all 8 tie | 1.35 |

Why the answers hold. In (a) and (d) the rows lie on a 3-dimensional linear sheet, with column
noise below the nearest-neighbour spacing. In (d) a row's nearest neighbours share its noise
level, so within a level it is (a) again. In (b) every direction carries equal variance and
its own term of the Target. In (c) nothing carries the Target. In `e_clear` the noise is
small, so a prediction's error is the bias of averaging over the neighbourhood, which grows
with its size: 5 neighbours is best and the default 25 is not. In `e_tie` each candidate
finds the one split. Gradient boosting at its defaults overfits the two noise columns by
about one Validation standard error at 2,000 rows, so the tie's boosting settings hold it
back (`min_leaf_rows` 200 or `leaves` 8). At 2,000 rows, two of them fit identically, since
the setting that differs doesn't bind there.

The other sources, none downloaded (`sources.py`):

- **The wide orders.** `orders(rows, seed, target)` gives the example Study's orders
  (`example._orders_table`, its seed), widened by the Runtime profile's 26 columns
  (`wide_columns` from `tests/toolbox/test_memory_budget.py`, its seed). They come as typed
  columns, as prepare would make them: 35 Predictors with 76 design columns, and the Target
  `order_value` (a number) or `late` (yes/no). Columns with gaps are filled with the Training
  median. There are about 50,000 orders.
- **Bundled.** `bundled(name, seed)` gives `digits`, `wine`, `breast_cancer`, `diabetes`,
  and `swiss_roll` (its Target the position along the roll, its dimension 2), all from
  scikit-learn with no download.

On one seed at 5,000 orders, TwoNN reads 19.7 for the orders' design, with a relative contrast
of 5.2 and parallel analysis keeping 43. kNN trails gradient boosting there: a median error of
79.5 against 24.7 for `order_value`, and an AUC of 0.61 against 0.81 for `late`. These are
values for 15 to explain, not answers.

## The checks and their results

`.venv/Scripts/python -m research.verification.checks [check ...] [--seeds N] [--record]`

| Check | What it confirms | Result (passed of trials, by rows 2k / 5k / 20k) |
|---|---|---|
| `mirror` | `reference.loss_of` equals `steps_explore_models._loss_of`, loss and interval | exact |
| `dimension`, TwoNN | ±20% of the known dimension | (a) 20/20/20; swiss roll 20/20/20; (d) 20/20/20; (b) 20/20/20; (c) 0/0/0 (reads 26-30) |
| `dimension`, Levina-Bickel | the same | (a) 20/20/20; swiss roll 20/20/20; (d) 20/0/0 (2.3); (b) 14/20/20; (c) 0/0/0 (22-24) |
| `knn` | kNN against the baseline on Confirmation, paired, gives the known answer | 20/20/20 on each of (a) to (d) |
| `components` | kNN on k principal components: the best k by Validation within ±1 of the planted number | (a) and (d) 20/20/20, always exactly 3; (b) 17/19/20 |
| `e`, clear winner | the reference picks kNN at 5 neighbours | **20/20/20** |
| `e`, tie | the pick's population loss within one Validation SE of the best candidate's | 20/20/20; picks spread over 6 to 8 of the 8 candidates, none in more than 8 of 20 seeds |
| `halving` | today's halving's pick within one Confirmation SE of the reference's | 5/5 at 2k and 5k, 1/1 at 20k |

Recorded beside them for 15, as values with no pass:

- **Relative contrast** (median). It is 22 to 44 on (a), 2.4 to 3.4 on (b), 0.89 to 1.10 on
  (c), 9.5 to 22 on (d) and 40 to 96 on the swiss roll. It grows with the rows, so step 5's
  threshold has to be read at a fixed sample size (the report's s = 5,000).
- **Parallel analysis.** It gives 3 on (a), 0 to 3 on (b), 0 to 1 on (c), and 5 to 13 on (d).
- **The 90% variance count.** It gives 3 on (a), 11 on (b), 35 to 36 on (c), and 12 on (d).

The kNN check's meaning is the planted one. The baseline's loss less kNN's is 0.40 to 0.83 on
(a), (b) and (d), with the interval above 0 every time. On (c) it is -0.05 to 0.03, with the
interval never above 0. On (b) at 2,000 rows, kNN's Validation favours 10 or 11 components in
9 of 20 seeds, not 12: at 1,200 Training rows kNN can't use all 12 directions. "The best
number" in D23's components criterion is the Validation optimum at the sample's size, which
can sit below the planted structure.

## The harness's interface, for 15 to 18

Run every script from the repo's top folder as a module (`-m research.verification.<name>`)
with the venv's Python. Import `eda_helper` before numpy.

- `scenarios.planted(name, rows, seed, truth_rows=0) -> Planted` takes a name from
  `SCENARIOS` (`a`, `b`, `c`, `d`, `e_clear`, `e_tie`). `ROW_COUNTS` and `SEEDS` are D21's.
  `Planted` has `.columns`, `.target`, `.target_type`, `.predictors`, `.known` (`Known`:
  `intrinsic_dimension`, `best_components`, `knn_meaningful`, `best_model`,
  `best_settings`, `tied`, `noise_floor`, `space`, `how`), `.model_rows(extra_sets)`
  (`suite_models.model_rows_of`), and `.with_columns(added)` (for example, reduced scores, then
  `model_rows({"reduced": [...]})`). `truth_positions(planted)` gives the truth rows.
  `candidate(model, settings)` gives a `HalvingCandidate` at the defaults otherwise.
- `sources.orders(rows, seed, target, truth_rows=0)` and `sources.bundled(name, seed, rows)`
  give `Planted` samples too.
- `geometry.design(rows, positions, set_name, scaled, fitted_on)` gives the design kNN and the
  kernel SVM read. The other functions in `geometry` are `two_nn`, `levina_bickel`,
  `relative_contrast`, `parallel_analysis` and `eigenvalues`, each on a seeded sample of at
  most 5,000 rows, and `variance_count` (`reduction.fit_reduction`'s 90%).
- `reference.Scorer(rows)` fits and scores as the search does. A candidate's
  `stage_choices["predictors"]` names its Predictor list. `.score(candidate, positions,
  training)` gives the loss and interval, and `.predictions(...)` the predictions. The scorer
  is also `run_halving`'s `fit`. It counts `fits` (distinct fits), `asked` (scores asked
  for), `failed`, `refits` and `seconds`.
- `reference.planned_space(rows, models, seed, fits, stage_fits)` gives the halving's plan, as
  explore's `_halve` makes it. Explore's seed is fixed, so the plan is the same at every data
  seed.
- `reference.reference_search(rows, candidates, truth=, scorer=) -> Reference` gives a
  `.table` (Validation, Confirmation and population loss, intervals, SEs), a `.winner`,
  `.fits` and `.seconds`. `.paired(i, j, part)` gives the paired difference with its interval,
  for S3. `.judge(pick)` says whether a pick is the same as the winner and whether it is within
  one Confirmation SE, with the scores to record.
- `reference.todays_halving(candidates, scorer) -> Halving` gives `.searched`, `.pick`
  (explore's rule: last rung, then smallest loss), `.per_model`, `.fits` and `.asked`. A stop
  rule is any function from a space and a scorer to a pick: give it a fresh `Scorer` to count
  its fits, then `reference_search` with the same scorer to judge it at no extra fits.
- `reference.loss_of(rows, positions, [predicted, other])` is the search's loss, or the
  paired difference, on stored predictions. `point_loss_of` gives the same with no interval.
- `record.append(trials)` and `record.read(**equal)` work on one CSV, `trials.csv`, whose
  columns are `record.COLUMNS`: ticket, scenario, rows, seed, rule, pick, pick_settings,
  fits, asked, seconds, the Confirmation loss and its interval, the reference's pick and loss,
  same_as_reference, within_one_se, passed, value, population and notes. `record.rate(hits,
  n)` and `record.rates(table, by, column)` give Wilson intervals. Each ticket appends on its
  own branch under its own `ticket`, and its findings quote its rows.

## Limits

- Every scenario's Target is a number. For yes/no and classes, the orders' `late` and the
  bundled `breast_cancer`, `wine` and `digits` are there, with no planted answer.
- (e)'s answers hold on their own grids, not on the halving's random plan. A rule judged on
  `planned_space` is judged against the reference search over that plan, as D23 says.
- The orders loader imports the memory test's module (`wide_columns`), so it puts
  `tests/toolbox` and `tools` on the path.
