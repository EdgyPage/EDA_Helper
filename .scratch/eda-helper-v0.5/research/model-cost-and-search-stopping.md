# Model cost at scale and when to stop fitting variants

Research for the maintainer of EDA Helper. Nothing here goes into the Toolbox. Code is cited by
repo-relative path at the dev tip the 0.5 build branches from (`a59ebe2`); the measured
baseline is `runtime-history/2026-12-19-a559956.md`. Bracketed numbers point to the references
at the end. "Not verified" marks a claim I couldn't check against the primary text.

## Summary and recommendations

1. **Small-row runs find waste. They can't predict cost.** At 2.5k to 10k Raw rows every
   sample cap in explore is still open: kNN's 20,000 kept rows, the kernel SVM's 50,000, the
   first halving rung's 25,000, importance's 20,000, and HistGradientBoosting's early stopping,
   which only switches on above 10,000 rows [8]. At 500k rows all of them bind, so it is a
   different program. Iterate on small data for *counts* (fits, predict calls, solver
   iterations). Measure growth with single-model micro-benchmarks on each side of every cap.
   Then confirm once with one larger run (§1).
2. **The kernel SVM's 20x jump is a solver regime, not an n² cost.** The approximate kernel SVM
   is already linear in rows: Nystroem columns, then liblinear [2][3]. A probe on the floor
   scikit-learn 1.5.2 shows liblinear hitting its 1,000-iteration cap when a fold's rows are
   near the number of kernel columns. The search draws that number from 100 to 1,000. At
   2,000 rows by 1,000 columns one fit took 23 s and 1,000 iterations. At 4,000 rows it took
   1.2 s and 7 iterations (§2). The fix is a rule that keeps rows at least about 4x the
   components, plus logging `n_iter_`.
3. **kNN at 500k is bounded by its caps but is about 20 min per Target**, almost all of it in
   permutation importance's ~480 predict calls (each 20k queries x 20k kept rows). An exact
   rank-one distance update cuts importance's distance work by about the number of design
   columns (§2).
4. **kNN and the RBF kernel need a reduced, relevant feature space, and the choice can be an
   algorithm.** The procedure: estimate intrinsic dimension (TwoNN [17] or Levina-Bickel
   [16]), measure relative distance contrast [14], reduce by parallel analysis [18] or the
   Toolbox's existing 90% variance rule, then let the existing `predictors` stage keep the
   reduction only if Validation agrees (§3).
5. **Halving refits identical candidates on identical rows below 25k Training rows.** Each
   rung then gets the same sample (`eda_helper/halving.py`, `_nested_samples`). Rungs 2 and 3
   add no information and cost about 31% of halving's fits (§5, rule S1). This is proven waste.
6. **Stop on noise, not on count.** The proven or principled rules: random over grid [9];
   successive halving and Hyperband for allocation [10][11][12]; racing for discarding
   candidates on Validation chunks [20][21]; Makarova et al.'s termination when the plausible
   remaining gain falls below the Validation estimate's standard error [13]; and the
   one-standard-error rule for the final pick [22]. Selecting among many variants overfits
   Validation [23][24][25]. The search's stages pick the smaller loss "even when the intervals
   overlap" (`eda_helper/search.py`), so they are exposed to this.
7. **Recommended order:** S1 (drop duplicate rungs), S2 (models' own early stopping: HistGB
   `early_stopping=True`, the SVM row-to-component rule), S3 (stage choices by paired interval,
   as the runner-up check already does), S4 (racing on Validation chunks for costly predictors),
   S5 (a noise-based cap on candidates). Makarova-style GP termination and Hyperband brackets
   come later, if at all (§5).

---

## 1. Is it enough to iterate on low-row data first?

### What the code says will change between 10k and 500k rows

Each cap below is a point where a step's growth curve changes slope, usually to flat:

| Cap | Where | Effect on growth |
|---|---|---|
| HistGradientBoosting early stopping on above 10,000 rows | scikit-learn default `early_stopping="auto"` [8], used by `fit_gradient_boosting` in `eda_helper/suite_models.py` | Below 10k, every one of `max_iter` trees is grown on all rows. Above it, 10% is held out and fitting stops after 10 iterations without gain. Per-fit time can *drop* when crossing 10k. |
| kNN keeps `min(n_tr, 20,000)` rows | `knn_rows` in `eda_helper/rules.json` | Predict cost is linear in kept rows below the cap and flat above it. |
| Kernel SVM reads `min(n_tr, 50,000)` rows; components drawn 100-1,000 | `kernel_rows`, `kernel_components`, `fit_approximate_kernel_svm` | Linear in rows until the cap. The solver's iteration count depends on the rows/components ratio (§2). |
| Halving rungs at 25k / 75k / 200k Training rows | `RUNG_TRAINING_ROWS`, `eda_helper/halving.py` | At or below 25k every rung uses the same rows (S1). Above it the rungs differ. |
| Stage fits capped at 50,000 Training rows | `STAGE_TRAINING_ROWS`, `eda_helper/search.py` | Flat above 50k. |
| Importance on at most 20,000 Validation rows, 5 repeats | `IMPORTANCE_ROWS`, `IMPORTANCE_REPEATS`, `eda_helper/understanding.py` | Linear in Validation rows until 20k, then flat. |
| `sample_rows` 200,000 | `rules.json` | Every sampled fit is flat above it. |
| liblinear's `dual="auto"` switch | scikit-learn: dual when `n_samples < n_features` [1] | Changes the solver itself with rows. |

The baseline's largest size, 9,941 Raw rows (about 6,000 Training rows at a 60/20/20 Split),
sits below *every* cap. Its growth ratios (for example 1.45x to 2.4x per doubling for the
search) describe the uncapped regime. At 500k the capped regime applies: many steps go flat,
a few stay linear (predicting on the whole Validation and Confirmation parts, streamed fits),
and some fall into another regime (early stopping on, halving rungs differing). Extrapolating
the baseline's exponents to 500k would overstate the capped steps and say nothing about the
regime switches. Small timings are also noisy: the baseline shows ratios such as 0.31x and
0.68x for the same fit between sizes, which are noise or differing candidate draws, not
complexity.

### A method that predicts

This is empirical complexity analysis: fit `log t = a + b log n` (a power law) to measurements
spanning a range of sizes, as trend-prof does for basic-block counts [26]. Pushak and Hoos
fit models on small "support" sizes and challenge them with larger held-out sizes, with
bootstrap intervals [27] (not verified: I could not read the full text).

1. **Count before timing.** For each costly call, record size-independent counts: fits,
   predict calls, solver iterations (`n_iter_` on LinearSVC and HistGB), and rows x kept rows
   for kNN. Small-row runs find most waste here: duplicate fits, calls that scale with
   predictors x repeats, and iteration caps hit. This matches the repo's own rule in
   `tests/toolbox/performance.md`: keep stated operations distinct from measured counts and
   times.
2. **Benchmark one model at a time, not the Workflow.** Time a single fit and a single predict
   at fixed settings. Fixed settings matter: the halving draws different candidates at
   different sizes, so the baseline's "fit" rows mix sizes with different settings.
3. **Pick sizes from the caps.** For each model, measure at least three Training sizes spaced
   2x to 4x apart *inside* each regime the target size will touch. That means at least one
   size above the largest cap that applies: for example 5k, 20k, 60k and 250k Training rows
   for kNN and the kernel SVM. A single fit at 250k rows is seconds to minutes and fits in
   memory at default settings.
4. **Fit the exponent per regime and check it is stable.** Fit `b` on each consecutive pair
   and on all points in the regime. If the local exponents disagree by more than their
   bootstrap spread, the curve is not one power law. Then find the breakpoint (a cap, a
   solver switch, a cache boundary) before extrapolating. Repeat each timing 3 to 5 times
   and use the median.
5. **Extrapolate only inside the last regime measured, and confirm once.** Predict the target
   size from the top regime's fit. Run one confirming measurement at about half the target,
   for example 250k Raw rows. If it lands outside the bootstrap interval, the model is wrong:
   look for a regime you missed. The repo's memory notes say not to run 1M-row Workflows
   unasked. A model-level micro-benchmark at 250k is cheap and is not a Workflow run.
6. **Memory has its own breakpoints.** Cache effects appear when a working block leaves L2/L3
   (kNN distance blocks are bounded by `KNN_WORKING_MEGABYTES = 64`). A dense matrix that
   crosses the 1 GB budget changes everything. Check peak bytes at the top size, not only time.

**Answer:** yes for finding waste, which is most of today's cost. No for predicting 500k
runtime. For that, measure on both sides of the caps and confirm once above them.

---

## 2. Kernel SVM and kNN at 500k rows

### Asymptotic costs

| Method | Fit | Predict (per query row) | Notes |
|---|---|---|---|
| Exact kernel SVC (libsvm) | between O(q n²) and O(q n³) [2] | O(q · support vectors) | Out of the Toolbox already (`kernel_svm` refuses). Not feasible past about 50k rows. |
| Nystroem with c components | O(c² n) to transform the training rows, plus O(c³) to fit the basis [3] | O(c q + c) | Accuracy at a given c is usually better than random Fourier features; RBFSampler is cheaper per component [3][4][5]. |
| liblinear linear SVM on c columns | "almost linearly" in n [2]; per iteration O(n c) | O(c) | One-vs-rest: K classifiers for K classes [1]. Wrapped in 3-fold calibration it is 3 x K fits [7]. |
| SGD linear SVM | O(k n p̄), k epochs [6] | O(c) | Converges after about 10⁶ samples seen, so epochs ≈ 10⁶/n [6]. It is the docs' large-n path for kernel maps [3]. |
| kNN, brute force | O(q n) to store | O(q m) for m kept rows [19] | Unaffected by data structure and by k [19]. |
| kNN, KD or ball tree | O(q m log m) build | about O(q log m) when the intrinsic dimension is low; near O(q m) when it is high [19] | `auto` picks brute force when D > 15 [19]. |

The theory says the number of Nystroem centres needed for optimal kernel-ridge accuracy grows
more slowly than n and can act as the regularizer [5]. The commonly quoted order is about √n
(times a log); I couldn't verify the exact condition in the paper's theorem. Keeping c fixed
(300 by default) as rows grow is reasonable, but more data can need more components.

### Why the kernel SVM jumped 12 s -> 8 s -> 166 s

The code (`fit_approximate_kernel_svm`, `_calibrated_linear_svm` in
`eda_helper/suite_models.py`) fits, for a Target of classes:
`CalibratedClassifierCV(LinearSVC(C=1), cv=3)` on standardized Nystroem columns. That is 3
folds x K one-vs-rest liblinear problems on (2/3 of the rows) x (components) matrices,
`max_iter=1000`, `dual="auto"` [1][7]. The search draws `components` log-uniformly from 100 to
1,000 (`rules.json` settings; `_SettingsDraw` in `eda_helper/halving.py`), so different sizes
fit different candidates.

A probe I ran (scratchpad only, not in the repo) used scikit-learn 1.5.2, one thread, 40
standard-normal columns and a noisy nonlinear binary Target, with standardized Nystroem
columns as the Toolbox makes them, fitting one LinearSVC:

| rows | components | primal (`dual=False`) | dual (`dual=True`) |
|---|---|---|---|
| 1,000 | 1,000 | 4.0 s, 341 iterations | 0.09 s, 34 |
| 2,000 | 1,000 | **23.0 s, 1,000 (cap)** | 2.9 s, 1,000 (cap) |
| 4,000 | 1,000 | 1.2 s, 7 | 9.4 s, 1,000 (cap) |
| 8,000 | 1,000 | 2.3 s, 6 | 21.2 s, 1,000 (cap) |
| 2,000 | 300 | 0.10 s, 6 | |
| 8,000 | 300 | 0.34 s, 4 | |

With 3-fold calibration and K = 4 classes at 300 components, 12,000 rows took 4.4 s, with 5
to 9 iterations per fit at every size. At 1,000 components and 1,500 rows (folds of 1,000
rows), it took 64 s and hit the 1,000-iteration cap in every fold.

What this shows: the cost is **not monotone in rows**. When a fold's rows are about 1 to 3
times the component count, the problem is close to separable in kernel space and badly
conditioned. The primal solver then runs to its cap. A few rows more or fewer, or a different
drawn component count, moves a fit into or out of that zone. At 9,941 Raw rows, the folds
hold about 4,000 rows (fewer if the Split's Training share is under 60%). That is at the zone's
edge for components near 1,000. A one-vs-rest problem for a rare class separates more easily
than the probe's balanced binary Target, which widens the zone. A few such fits among the 10,
each with K one-vs-rest problems, would give a 166 s total. I couldn't confirm the exact candidates the baseline drew, since the profile records
no settings or `n_iter_`. The mechanism is reproduced; the attribution is a well-supported
inference.

**What ought to be done:** bound components by the rows (for example
`components <= fold_rows / 4`, which avoids the zone in the probe). Record `n_iter_` and
treat an iteration cap reached as a finding. Optionally replace 3-fold `CalibratedClassifierCV`
(3 x K fits) with one fit plus calibration on held-out rows (`ensemble=False` still refits on
all rows [7]). At 500k the default (50k rows, 300 components) stays in the well-conditioned
regime.

**Memory, the real limit at the top of the range:** the kernel columns are rows x components
x 8 bytes, and liblinear copies dense input into its own sparse format [2]. At the range's
top, 200,000 rows by 1,000 components, the columns alone are 1.6 GB, past the 2 GB peak with
liblinear's copy. The memory budget has to cap the drawn settings, not just the defaults.
SGDClassifier avoids the copy [2].

### kNN

Every kNN prediction in the Toolbox is a brute-force scan of up to 20,000 kept rows
(`fit_knn`; with standardized design columns q ≈ 40-60, `auto` picks brute force since D > 15
[19]). Permutation importance predicts once per Predictor per repeat on up to 20,000
Validation rows (`eda_helper/understanding.py`; the cost is n_features x n_repeats scoring
passes [28]). That is where the 481 calls come from.

The baseline shows 38 s for 481 calls at about 2,000 Validation x 6,000 kept rows, which is
about 6.6 ns per (query, kept-row) pair, overhead included. At 500k rows the caps give 20,000
x 20,000 pairs per importance call: about 2.6 s each and about 21 minutes per Target for the
same call count.

What scales, in order of value:

1. **Make importance cheap for kNN with an exact update.** Squared Euclidean distance is a sum
   over columns, so permuting column j changes each pair's distance by
   `(x'_j - y_j)^2 - (x_j - y_j)^2`. Compute the base distance block once per chunk of query
   rows. Each permutation then costs O(n_q · m) instead of O(n_q · m · q): a q-fold saving
   (about 40x here). Memory stays bounded by chunking the query rows. Neighbour ties could
   reorder at floating-point level, so the byte check has to judge it. This is my own
   derivation from the distance formula, not from a cited source.
2. **Fewer kept rows by design.** Condensing (Hart's rule keeps a subset that classifies the
   training rows the same way [29]) or a stated smaller m. kNN's error falls slowly with m,
   so a 5,000-row keep is often as good as 20,000. Measure this on the learning-curve rows
   the Toolbox already makes (`LEARNING_CURVE_ROWS`).
3. **Trees only after reduction.** KD and ball trees help when the intrinsic dimension is low
   and q ≲ 15-20 [19]; on 40+ raw columns they are no faster than brute force [19][15]. After
   the §3 reduction to about 10 components, a ball tree gives about O(log m) queries.
4. **Approximate nearest neighbours** (HNSW, Annoy, FAISS) are not in numpy, scipy or
   scikit-learn, so they are not allowed on the work computer. Random projection
   (`sklearn.random_projection`) keeps distances only to within (1 ± eps) at
   `4 ln n / (eps²/2 - eps³/3)` dimensions, which is hundreds to thousands [30]. It doesn't
   help at q = 40-60.

### Estimated runtime per Target at 10k / 100k / 500k Raw rows

Assumptions: 40 columns (about 60 design columns), a 60/20/20 Split, default settings and caps
as in `rules.json`, one thread on the baseline's machine. Call counts are as at 9,941 rows.
These are linear extrapolations within the capped regime, worth about ±2-3x. "Fit" is per
fit; "Target" is all of a model's calls in `models` for one Target.

| Model | 10k (measured) | 100k (estimate) | 500k (estimate) | Assumption that matters |
|---|---|---|---|---|
| Approximate kernel SVM, healthy fit | 2-5 s/fit (probe) | ~18 s/fit (50k cap) | ~18 s/fit (cap) | rows >= 4 x components; probe's 4.4 s at 12k, scaled linearly |
| Approximate kernel SVM, in the bad zone | 6-17 s/fit, 166 s/Target | can recur wherever fold rows ≈ 1-3 x components | same | drawn components; iteration cap reached |
| Approximate kernel SVM at 200k rows x 1,000 components | n/a | n/a | ~4 min/fit and over 1.6 GB | drawn settings at the range's top |
| kNN predict (importance-led) | 12-38 s/Target | ~21 min/Target | ~21-25 min/Target | 20k x 20k pairs at 6.6 ns, ~480 calls, plus a few 100k-row Validation scorings |
| kNN with the rank-one update | | ~1 min/Target | ~1-2 min/Target | q-fold cut on importance only |
| Gradient boosting fit | 3-8 s/fit, 47-136 s/Target | 30-85 s/fit (n_tr 60k) | 100-280 s/fit (200k cap): 25-70 min/Target | upper bound without early stopping; early stopping (on above 10k) usually cuts it, by an unmeasured amount |
| Gradient boosting predict (importance) | 12-56 s/Target | ~2-9 min/Target | same (20k cap) | linear in query rows to 20k |
| Random forest fit | 1.5-2.5 s/fit | ~5-8 s/fit | ~5-8 s/fit | trees grow on at most 20k rows each, so roughly flat; an O(n) bootstrap pass is ignored |

The kernel SVM and kNN *can* survive 500k: their caps hold. The kNN's cost is importance, and
the SVM's is a solver regime and a memory edge, both fixable. Gradient boosting is the
largest steady cost at 500k. The baseline doesn't measure HistGB with early stopping on,
which is the first thing to measure.

---

## 3. Do they only work in feature-engineered spaces? Is reduction essential?

**Why distance methods need it.** Beyer et al. show that under broad conditions, as dimension
grows, the farthest neighbour's distance approaches the nearest's (the ratio tends to 1).
"Nearest" then stops meaning anything, unless the data sits on a low-dimensional structure or
in clusters [14]. Aggarwal et al. show the effect is worse for higher-order L_k norms and
milder for L1 or fractional norms [15]. kNN and the RBF kernel both turn Euclidean distance
into a prediction, and neither weights columns by relevance. Every irrelevant or noisy
standardized column adds variance to every distance, and one-hot encoding multiplies the
column count. `gamma="scale"` (1/(q·var)) only rescales; it doesn't remove noise columns.

So it is not that kNN and kernel SVMs "only run" on engineered features. They work on
**relevant, scaled, low-intrinsic-dimension** features. Raw 40-column business data often has
an intrinsic dimension well below 40 but many weak or irrelevant columns. Reduction, or
selection, is close to essential for kNN and helpful for the RBF kernel. Trees and boosting
don't need it, since they choose their own splits.

**Estimators a program can run (all on numpy, scipy and scikit-learn):**

- *Intrinsic dimension:* Levina-Bickel MLE from each point's k nearest-neighbour distances
  [16]. TwoNN uses only the ratio of each point's 2nd to 1st neighbour distance, which makes
  it robust to density changes [17]. Both need neighbours of a sample of a few thousand rows:
  seconds.
- *How many principal components:* Horn's parallel analysis keeps the components whose
  eigenvalues exceed those of random data of the same shape. Modern use takes the 95th
  percentile of the random eigenvalues [18]. The Toolbox already has a 90% explained-variance
  rule (`RETAINED_VARIANCE_SHARE` in `eda_helper/reduction.py`).
- *Distance contrast:* for a sample of query rows, the relative contrast
  `(D_max - D_min) / D_min` [14]. Values near 0 mean nearest neighbours are not meaningful in
  that space.

**A decision procedure** (rules, not a gut check; the thresholds are starting values to
calibrate on the synthetic data):

1. Build the design as the model sees it (standardized, one-hot). Let q be its column count.
2. On a Training sample of s = min(n_tr, 5,000) rows, compute TwoNN's d̂ and the median
   relative contrast RC.
3. If q ≤ 15 and d̂ ≥ 0.7 q: use the design as is; a KD or ball tree is allowed [19].
4. Otherwise, reduce with PCA, fitted on Training only. Keep k = max(parallel-analysis count,
   ceil(d̂)), capped by the 90% variance count. Recompute RC in the reduced space.
5. If RC is still small (the threshold is to be set from data; Beyer's result gives no
   universal number), or d̂ > ~20, mark kNN "not meaningful here." Skip it, or keep it only as
   a comparison. This is a refusal with a reason, not a silent fit.
6. Optionally prune predictors with no importance in the always-run gradient boosting,
   measured on Training folds, never on Validation, to avoid leakage. Then repeat from step 2.
7. Let the existing `predictors` stage of the search compare "reduced" and "full" on
   Validation, and keep the reduction only if the paired interval favours it (rule S3).
8. Use the reduced space for both the kNN and the kernel's `gamma`.

Steps 2-5 cost seconds. Step 7 is the guard against an estimator that misleads.

---

## 4. Stopping the search from producing spurious variants

**What has guarantees:**

- *Random search beats grid search* when few hyperparameters matter, which is the usual case.
  Adding an irrelevant setting doesn't reduce its efficiency [9][31]. The Toolbox's halving
  already draws random settings (`_SettingsDraw`). Probst et al. measure which settings of
  common algorithms are worth tuning at all [32].
- *Successive halving:* in the non-stochastic best-arm setting, it provably beats uniform
  allocation in favourable conditions and is within log factors otherwise, with no
  assumptions on how losses converge [10] (Karnin et al. analyse its stochastic origin [33]).
  scikit-learn's `HalvingGridSearchCV` uses factor 3 by default practice and marks the
  estimators experimental [31]. The guarantee is about allocation. It assumes small-budget
  rankings carry information about large-budget rankings.
- *Hyperband* hedges that assumption by running several halving brackets with different
  starting budgets. The authors prove guarantees relative to the best bracket [11] (details
  not verified in the full text). *BOHB* replaces the random draws with a model of good
  settings and reports better anytime performance [12] (empirical, not proven).
- *Racing* (Hoeffding races [20]; F-race [21]) evaluates candidates on growing blocks of test
  instances and drops one as soon as a statistical test, Hoeffding bounds or Friedman's test,
  shows it is worse. The error control is that of the test.

**What tells you when to stop:**

- *Makarova et al.* stop Bayesian optimization when an upper bound on the simple regret,
  computed from a Gaussian-process model as the smallest upper confidence bound among
  evaluated points minus the smallest lower bound anywhere, falls below the standard
  deviation of the cross-validation estimate at the incumbent. That variance is estimated as
  `(1/k + |D_i|/|D_-i|) s²_cv` from the fold scores. Checks start after 20 iterations. They
  report that HPO overfits the validation estimate and that the rule mitigates it [13]. It
  needs a surrogate model; for random search they used a fixed tolerance instead.
- *Learning-curve extrapolation:* Domhan et al. fit an ensemble of 11 parametric curve
  families to a run's early learning curve and stop the run when it is unlikely to beat the
  best so far. They report about a 2x speed-up for DNN hyperparameter search [34]. I couldn't
  verify the exact threshold. Later work notes it needs long enough curves [35]. It is
  heuristic: the probabilities are only as good as the curve families.
- *The one-standard-error rule:* choose the simplest model whose error is within one
  standard error of the best [22] (Breiman et al.'s CART rule, as used in ESL §7.10; the page
  is from memory). It is a heuristic with a clear rationale: differences inside the noise are
  not evidence.

**Why stopping matters, not only cost.** Cawley and Talbot show that the variance of the
selection criterion lets model selection itself overfit. The resulting bias can be as large as
the differences between algorithms [23]. Ng shows that with noisy validation data and many
hypotheses, taking the lowest-CV-error hypothesis can do worse than a deliberately less
greedy pick [24]. Rao et al. demonstrate the same danger experimentally [25]. Most of this
needs no paper: with N candidates whose true losses are equal, the best observed loss beats
the truth by about the expected maximum of N noise draws, which grows like √(2 ln N) standard
errors. Each extra variant buys selection bias unless the improvement it finds exceeds that
growth.

**Proven against heuristic:** the allocation schemes (SH, Hyperband) and racing have proofs
under stated assumptions. Random search's advantage has a clean argument plus evidence.
Makarova's rule is principled, but its guarantee holds only as far as the GP's calibration.
The one-SE rule and learning-curve extrapolation are heuristics with strong practice behind
them.

---

## 5. Stop rules for this Toolbox

What the search does today: stages pick each option by the smaller Validation loss, "even when
the intervals overlap" (`run_search` docstring). The halving plans candidates up to a budget
read as fits, `FIRST_RUN_FITS = 60` at 20 minutes, with 3 rungs keeping 1/3. The runner-up
check, by contrast, already uses a paired Validation interval and switches only when its lower
bound is above 0. The search never stops early; the budget only warns (`past_budget_warning`).

| Rule | What it does | Basis | Cost and saving |
|---|---|---|---|
| **S1. One rung when the rungs coincide** | When Training rows ≤ the first rung (25k), `_nested_samples` gives every rung the same rows, so rungs 2-3 refit the same candidates on the same data. Pick the survivors from rung 1 and skip the rest, or reuse rung-1 scores. | Deterministic: the same fit gives the same score | Saves (1/3 + 1/9)/(1 + 1/3 + 1/9) ≈ 31% of halving fits on any data under 25k Training rows. Zero risk. |
| **S2. Let each model stop itself** | HistGB: `early_stopping=True` (not "auto") with `n_iter_no_change=10`, so the search needn't draw `iterations` [8]. Kernel SVM: cap `components` at about fold_rows/4 and log `n_iter_` (§2). SGD for kernel columns at large n: early stopping and `max_iter ≈ 10⁶/n` [6]. | Library-documented convergence criteria | Removes one search dimension for HistGB. Ends the kernel SVM's 10-100x outliers. Early stopping holds out 10% of the rows, which changes the fits, so the byte check has to judge it. |
| **S3. Choose by paired interval, then by simplicity** | In each stage and at the end of halving, keep the default or earlier, simpler option unless the paired Validation difference's interval excludes 0. Among candidates within one SE of the best, keep the cheapest. | One-SE rule [22]; selection-bias results [23][24]; same rule as the runner-up check | No extra fits: it re-reads scores already made. Fewer spurious "winners". The Report's choices become more stable between runs. |
| **S4. Race on Validation chunks** | For models with costly predicts (kNN, the kernel SVM, gradient boosting at 100k+ Validation rows), score candidates on Validation blocks of 5-10k rows. After each block, drop candidates whose paired loss difference from the leader is significantly positive (a Hoeffding or paired t bound with a Bonferroni split). | Hoeffding races [20]; F-race [21] | Cuts scoring cost where Validation is large. Error rate set by the test level. Needs block-wise scoring in `_RungFits`. |
| **S5. A noise-based cap on candidates** | Before planning, estimate the Validation loss's standard error (already computed for intervals). Stop adding candidates once the expected selection gain from √(2 ln N) SE exceeds the smallest improvement worth reporting. In practice that is a cap of tens of candidates per model, not a budget-filled count. | Selection-bias argument [23][24]; Makarova's "stop when the remaining gain is below the estimate's noise" [13] | Fewer fits on small or noisy data, where today's budget buys the most spurious variants. Cheap to compute. |
| S6. Makarova-style termination (later) | Fit a GP (scikit-learn's `GaussianProcessRegressor`) to (settings, loss) after about 20 candidates and stop when the regret bound falls below the SE. | [13] | Adds a GP fit per step and only pays with many candidates. The Toolbox's dozens of candidates make S5 the better trade. |
| S7. Hyperband brackets (later) | Run 2-3 halving brackets with different first-rung sizes, so a model that only shines with more rows (kNN, kernel SVM) isn't cut at 25k. | [11][12] | About a log factor more fits. Worth it only if rung-1 rankings prove unstable on real data. |
| S8. Adaptive importance repeats | Stop permuting a Predictor once its interval is clearly away from 0 or clearly tiny (a sequential version of the 5 repeats). | A racing idea applied to importance [20] | Fewer predict calls, the main kNN and gradient-boosting predict cost. Changes the intervals' construction, so it needs a statistics review. |

**Suggested order:** S1, then S2, then S3, then the kNN rank-one update from §2, then S4 or
S5. S1 and S3 need no new fits and remove the most spurious work. S2 removes the outliers
that make small-row profiles misleading. Each changes outputs except S1 (and S1 only if
scores are reused exactly), so each goes through the byte check and a ticket.

---

## References

1. scikit-learn, `LinearSVC` API (dual="auto" rule, max_iter=1000, one-vs-rest). https://scikit-learn.org/stable/modules/generated/sklearn.svm.LinearSVC.html
2. scikit-learn User Guide, Support Vector Machines, §Complexity and §Tips (libsvm O(q n²)-O(q n³); liblinear near-linear; LinearSVC input copy). https://scikit-learn.org/stable/modules/svm.html
3. scikit-learn User Guide, Kernel Approximation (Nystroem vs RBFSampler; O(c² n); use with linear models). https://scikit-learn.org/stable/modules/kernel_approximation.html
4. Williams, C. K. I., Seeger, M. (2001). Using the Nyström method to speed up kernel machines. NIPS 13. https://papers.nips.cc/paper/1866-using-the-nystrom-method-to-speed-up-kernel-machines; Rahimi, A., Recht, B. (2007). Random features for large-scale kernel machines. NIPS 20. https://papers.nips.cc/paper/3182-random-features-for-large-scale-kernel-machines
5. Rudi, A., Camoriano, R., Rosasco, L. (2015). Less is More: Nyström Computational Regularization. NIPS 28. https://proceedings.neurips.cc/paper/2015/hash/03e0704b5690a2dee1861dc3ad3316c9-Abstract.html (the √n subsampling order is not verified)
6. scikit-learn User Guide, Stochastic Gradient Descent, §Complexity, §Stopping criterion, §Tips. https://scikit-learn.org/stable/modules/sgd.html
7. scikit-learn, `CalibratedClassifierCV` API (ensemble=True: one clone per fold; one-vs-rest sigmoid). https://scikit-learn.org/stable/modules/generated/sklearn.calibration.CalibratedClassifierCV.html
8. scikit-learn, `HistGradientBoostingClassifier` API (early_stopping="auto" above 10,000 rows; n_iter_no_change=10; n_classes trees per iteration). https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html
9. Bergstra, J., Bengio, Y. (2012). Random Search for Hyper-Parameter Optimization. JMLR 13:281-305. https://www.jmlr.org/papers/v13/bergstra12a.html
10. Jamieson, K., Talwalkar, A. (2016). Non-stochastic Best Arm Identification and Hyperparameter Optimization. AISTATS, PMLR 51:240-248. https://proceedings.mlr.press/v51/jamieson16.html
11. Li, L., Jamieson, K., DeSalvo, G., Rostamizadeh, A., Talwalkar, A. (2018). Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization. JMLR 18(185):1-52. https://www.jmlr.org/papers/v18/16-558.html
12. Falkner, S., Klein, A., Hutter, F. (2018). BOHB: Robust and Efficient Hyperparameter Optimization at Scale. ICML, PMLR 80:1437-1446. https://proceedings.mlr.press/v80/falkner18a.html
13. Makarova, A., Shen, H., Perrone, V., Klein, A., Faddoul, J. B., Krause, A., Seeger, M., Archambeau, C. (2022). Automatic Termination for Hyperparameter Optimization. AutoML Conference. https://arxiv.org/abs/2104.08166 (rule details from https://arxiv.org/html/2104.08166)
14. Beyer, K., Goldstein, J., Ramakrishnan, R., Shaft, U. (1999). When Is "Nearest Neighbor" Meaningful? ICDT, LNCS 1540:217-235. https://doi.org/10.1007/3-540-49257-7_15
15. Aggarwal, C. C., Hinneburg, A., Keim, D. A. (2001). On the Surprising Behavior of Distance Metrics in High Dimensional Space. ICDT, LNCS 1973:420-434. https://doi.org/10.1007/3-540-44503-X_27 (finding as summarised by secondary sources; full text not read)
16. Levina, E., Bickel, P. J. (2004). Maximum Likelihood Estimation of Intrinsic Dimension. NIPS 17. https://papers.nips.cc/paper/2004/hash/74934548253bcab8490ebd74afed7031-Abstract.html
17. Facco, E., d'Errico, M., Rodriguez, A., Laio, A. (2017). Estimating the intrinsic dimension of datasets by a minimal neighborhood information. Scientific Reports 7:12140. https://doi.org/10.1038/s41598-017-11873-y
18. Horn, J. L. (1965). A rationale and test for the number of factors in factor analysis. Psychometrika 30:179-185. https://doi.org/10.1007/BF02289447; 95th-percentile variant discussed in Dobriban, E., Owen, A. B., Deterministic parallel analysis. https://arxiv.org/abs/1711.04155
19. scikit-learn User Guide, Nearest Neighbors, §Choice of Nearest Neighbors Algorithm. https://scikit-learn.org/stable/modules/neighbors.html
20. Maron, O., Moore, A. W. (1994). Hoeffding Races: Accelerating Model Selection Search for Classification and Function Approximation. NIPS 6. https://papers.nips.cc/paper/1993/hash/02a32ad2669e6fe298e607fe7cc0e1a0-Abstract.html (link not fetched; citation from memory)
21. Birattari, M., Stützle, T., Paquete, L., Varrentrapp, K. (2002). A Racing Algorithm for Configuring Metaheuristics. GECCO, 11-18. https://cs.ubc.ca/labs/algorithms/Courses/CPSC536H-10/Materials/BirEtAl02.pdf
22. Hastie, T., Tibshirani, R., Friedman, J. (2009). The Elements of Statistical Learning, 2nd ed., §7.10 (one-standard-error rule). https://hastie.su.domains/ElemStatLearn/ (section from memory, not re-checked)
23. Cawley, G. C., Talbot, N. L. C. (2010). On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation. JMLR 11:2079-2107. https://www.jmlr.org/papers/v11/cawley10a.html
24. Ng, A. Y. (1997). Preventing "Overfitting" of Cross-Validation Data. ICML, 245-253. https://andrewng.org/publications/preventing-overfitting-of-cross-validation-data
25. Rao, R. B., Fung, G., Rosales, R. (2008). On the Dangers of Cross-Validation. An Experimental Evaluation. SIAM SDM. https://www.dcc.fc.up.pt/~ines/aulas/1516/DM1/Papers/CrossVal_SDM08.pdf
26. Goldsmith, S. F., Aiken, A., Wilkerson, D. S. (2007). Measuring Empirical Computational Complexity. ESEC/FSE. https://doi.org/10.1145/1287624.1287681
27. Pushak, Y., Hoos, H. H. (2020). Empirical scaling analyzer (support/challenge method). https://www.cs.ubc.ca/~w-esa/ESA/Publ/PusHoo20.pdf (not verified: the PDF couldn't be read)
28. scikit-learn User Guide, Permutation feature importance (the per-feature, per-repeat loop). https://scikit-learn.org/stable/modules/permutation_importance.html
29. Hart, P. E. (1968). The condensed nearest neighbor rule. IEEE Trans. Information Theory 14(3):515-516. https://doi.org/10.1109/TIT.1968.1054155
30. scikit-learn User Guide, Random Projection (Johnson-Lindenstrauss bound). https://scikit-learn.org/stable/modules/random_projection.html
31. scikit-learn User Guide, Tuning the hyper-parameters, §Randomized search, §Successive halving. https://scikit-learn.org/stable/modules/grid_search.html
32. Probst, P., Boulesteix, A.-L., Bischl, B. (2019). Tunability: Importance of Hyperparameters of Machine Learning Algorithms. JMLR 20(53):1-32. https://jmlr.org/papers/v20/18-444.html
33. Karnin, Z., Koren, T., Somekh, O. (2013). Almost Optimal Exploration in Multi-Armed Bandits. ICML, PMLR 28(3):1238-1246. https://proceedings.mlr.press/v28/karnin13.html (citation from memory, not fetched)
34. Domhan, T., Springenberg, J. T., Hutter, F. (2015). Speeding Up Automatic Hyperparameter Optimization of Deep Neural Networks by Extrapolation of Learning Curves. IJCAI, 3460-3467. https://ijcai.org/proceedings/2015/487
35. Wistuba, M., Pedapati, T. (2020). Learning to Rank Learning Curves. https://arxiv.org/abs/2006.03361
