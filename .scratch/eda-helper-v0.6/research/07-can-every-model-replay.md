# 07: Can every model be replayed, and how closely?

Findings for [ticket 07](../issues/07-can-every-model-replay.md), 2026-12-23. The code read is this
branch's, from `d36d705`. Each claim is marked **read** (in this repo's code), **measured** (here, by
the scripts in 07/, with their output in 07/results/) or **inferred**. Measured
with the oldest supported libraries (numpy 2.1.3, pandas 2.2.3, scipy 1.14.1, statsmodels 0.14.6,
scikit-learn 1.5.2) on Windows, Python 3.13, one thread, at most 6,000 rows.

## In short

**On the computer that made the run: yes, all of them. On another processor: not yet.**

- **Same computer.** All 25 models explore can fit, all 30 kinds of feature in its catalog, its
  interactions, its fills and its made-up rows for class balance matched within 1 part in 1,000,000
  without the Toolbox (measured). So did the scores and their intervals. Over 180 fits the worst gap
  was 2 in 100 million, and most were near 1 in 1 trillion.
- **Five complete scripts** ran from the Raw data file to Confirmation and passed every check. Two of
  them hold lags, group aggregates, a Target encoding, words, TF-IDF and SMOTE rows.
- **Another processor's matrix code** (OpenBLAS told to act as an older Intel processor) broke four
  things. All miss the tolerance, three of them by 100 times or more:

| What broke | How far | Cause | Mend, tried here |
|---|---|---|---|
| **Quantile regression**, median and 90th percentile | 9% of a prediction | statsmodels' solver stops short of the answer, at a place set by the last digit | Solve it exactly, with a rule for ties: 2 in 100 billion |
| **Prediction intervals of a skewed Target**, for every model | 2 in 1 million, and 2 rows changed side | They use two quantile fits | The same |
| **Approximate kernel SVM for classes** | 6 in 10,000 | Its solver's stopping rule is loose | A tighter rule: 5 in 100 million of a chance |
| **Trees, or SMOTE, reading TF-IDF** | A chance moved by 0.38 | One TF-IDF component was pure rounding noise | Leave such a component out: no change at all |

**Two more things a script can't be right without:**

- **The last digit of a made feature matters to a tree.** My first script added a rolling mean's
  values in another order. No feature moved by more than 1 in 1,000 trillion, yet a chance moved by
  0.05. Rounding each made number to 10 digits made the two identical.
- **A script must know which rows the models read.** That depends on every Predictor list, not only
  its own. Without a recorded row list, one script had to build four columns its model never reads.

**What must change:** three fits and one feature in the Toolbox, rounding, and about ten things recorded.
The first group moves published numbers once. **Nothing here ran on the newest libraries:** the repo
holds no environment with them.

## How it was tested

1. **The rule came first.** `|replayed - published| <= 1e-6 x |published| + 1e-9 x scale`, and exact for
   counts, classes, rows and Split parts. It was committed before any replay ran
   (rule.py) and never changed. `scale` is the Target's spread, or 1 for a chance or ratio.
2. **Two sides that never meet.** One script runs the Toolbox. The other imports only the allowed
   libraries, stops if it can find `eda_helper`, and saves its answer before the published file is read.
3. **A planted table** of 6,000 rows and 1,800 Units, with stratum weights, rows left out, missing values,
   rare levels and a skewed Target. Cox and the Bayesian network had a second table, with one Target each. Every other
   model ran on every Target type it takes: once in full, once
   on small samples with no weights, and, for models with coefficients, once with a repeated Predictor.
4. **Two real explore runs:** the example Study's cached small walk (5,010 orders), and a new one of
   6,000 orders with a forward Split, a Unit key that repeats and 2,000 resamples.
5. **A control.** The Gamma script with the wrong seed failed all four of its interval checks.

"Matched" with a library's own model shows that the script rebuilt its inputs and settings. It is weak
evidence about other versions, since both sides called the same library.

## Every model

Largest gap of any prediction, score, interval, percentile, calibration or histogram edge. The limit is
1e-6. "Other processor" is the same script under OpenBLAS's Nehalem code, against the same published
numbers. "Lines" is the fit and its prediction only.

| Model | Fits | This computer | Other processor | Lines | How it was replayed |
|---|---|---|---|---|---|
| `baseline` | 5 | 2e-12 | 3e-12 | 3 | Median or shares |
| `ols` | 4 | 4e-13 | 5e-13 | 7 | Another method (SVD), not the streamed QR |
| `log_ols` | 4 | 2e-12 | 1e-12 | 9 | The same, with smearing |
| `logit` | 7 | 3e-13 | 4e-13 | 5 to 15 | statsmodels GLM; own steps where classes nearly separate |
| `poisson` | 4 | 3e-12 | 3e-12 | 5 | statsmodels GLM |
| `gamma_regression` | 4 | 8e-10 | 8e-10 | 5 to 15 | statsmodels GLM, and own steps |
| `negative_binomial_regression` | 4 | 2e-8 | 2e-8 | 15 | statsmodels GLM, with a search for its spread |
| `robust_regression` (Huber) | 4 | 7e-13 | 3e-13 | 4 or 28 | statsmodels RLM and a copy; both match |
| `multinomial_logit` | 7 | 5e-13 | 5e-13 | 5 | Same library call |
| `ordered_logit` | 4 | 9e-13 | 1e-10 | 25 | A copy of the Toolbox's gradient. See below |
| `quantile_median` | 8 | 4e-14 | **7e-2** | 3 | Same library call. **7 of 8 fail elsewhere** |
| `quantile_p90` | 8 | 5e-14 | **9e-2** | 3 | Same library call. **6 of 8 fail elsewhere** |
| `gradient_boosting` | 16 | 2e-12 | 2e-12 | 8 | Same library call |
| `random_forest` | 10 | 1e-12 | 1e-12 | 5 | Same library call |
| `shallow_tree` | 21 | 3e-12 | 3e-12 | 18 | Library tree, with the Toolbox's order of levels |
| `elastic_net` | 2 | 1e-14 | 3e-13 | 6 | Same library call, folds by Unit |
| `naive_bayes` | 9 | 2e-12 | 2e-12 | 1 | Same library call |
| `lda` | 6 | 7e-13 | 5e-13 | 1 | Same library call |
| `qda` | 6 | 4e-13 | 7e-13 | 1 | Same library call |
| `knn` | 21 | 1e-12 | 1e-12 | 7, or 21 reduced | Library scaler, and own code for its principal components |
| `linear_svm` | 12 | 2e-12 | 2e-7 | 3 | Same library call. Nearest the limit elsewhere |
| `linear_svr` | 4 | 3e-14 | 4e-14 | 3 | Same library call |
| `approximate_kernel_svm` | 10 | 1e-12 | **6e-4** | 12 | Same calls. **The 6 fits for classes fail elsewhere** |
| `cox` | 2 | 2e-16 | 7e-14 | 30 | statsmodels PHReg. Harrell's C counted pair by pair |
| `bayesian_network` | 1 | 1e-12 | 1e-12 | 7 | The OLS of a number Target on its graph parents |

- **Seven rows are out** and never fitted (read): the exact kernel SVM, uncapped forest, hierarchical
  clustering, deep learning, energy-based models, hidden Markov models and Markov random fields.
- **Coefficients** with their errors, p-values and intervals matched too, except the ordered Logit's by
  the plain library call: up to 2e-4.
- **Cox has no Confirmation score.** Explore never scores a time-to-event Target's models there (read,
  `_confirmation_of`). A Replay script can check only its Validation numbers.
- **Prediction intervals and sets:** 83 calibrations, pooled and by level, matched here to the row.

### The ordered Logit isn't at its best answer

It matches, but only by copying its path. Its search stops early, and the true optimum gives chances up
to 0.1% away (measured). The plain library call is within 9e-7, close to the limit. The copy held under
the other processor, so nothing must change. Newton steps from the same start reach the optimum to 1e-14.

### Quantile regression, in full

The published fit's loss is within 2 in 10 million of the best possible. The coefficients still aren't
settled: many lines fit almost as well. Changing the last digit of the inputs, turning the rows, or even
holding the same table column by column in memory moved predictions by up to 10%. A stricter tolerance
in statsmodels didn't settle them.

Quantile regression is a linear program, and SciPy solves it exactly in five lines. That answer held to
about 1e-12, except in 2 of 16 fits, where several lines tie for best. Asking for a percentile 0.000017 higher
broke the ties, and all 16 held to 2e-11. **This moves the published median and 90th-percentile models.**
Between the published and the exact fit, the row that moved most moved by 0.5% to 20% for the measured
Target, and by up to 1.4 times a small prediction for the count.

## Every feature and preparation step

All matched. The largest gap was 5e-15 here, and 1e-10 under the other processor's code, in a TF-IDF
component.

| Kind | Steps, all matched |
|---|---|
| Dates | month, quarter, week of year, weekend, hour, days between dates, holidays |
| Numbers | missing indicator, clipping, quantile bins, splines |
| Categories | frequency encoding, target encoding, ordered codes, threshold indicators, length, prefix |
| Text | characters, words, empty or missing, bag of words, TF-IDF |
| Places | distance between locations, nearest site, sites within radius, grid cell, clusters |
| Groups and history | group count, group aggregates (mean, deviation, rank), lag, rolling means and counts |
| Interactions | product, ratio, slope by level, deviation from group, combined category, tree rule |
| Fills | mean, median, mode, a category's own missing level |
| Rows and levels | the shared row mask, rare levels pooled, each fill's indicator, repeated terms dropped |
| Class balance | random oversampling, SMOTE, SMOTE-NC, on 5 or 6 models and 2 Targets |
| From prepare | power transforms, day of week, days since first, top levels, `$` and `,` removed |

**What each costs a script:** 2 to 10 lines, but for lags and rolling means (48), SMOTE (43), pooling with
the row mask (71) and group aggregates (15).

**Can't be reached by any run today** (read, so not tried): PCA, FAMD, PLS, LDA and cluster-mean reductions;
iterative fills; "balanced" and "rare class sample" weights; and the out-of-fold repair. The Run file
accepts some of these names, and the search then warns that it can't fit them.

## The five complete scripts

Each reads the Raw data file, checks its hash, cleans, makes its features, fits, predicts, scores both
parts, and stops on any mismatch. Each stands alone. build_scripts.py puts them
together, much as a generator would.

| Script | Run | Rows trained on | Worst gap | Other processors | Lines (code) |
|---|---|---|---|---|---|
| Shallow tree, plain | Example walk | 2,045 | 3e-15 | Match | 508 (419) |
| Gamma model, own IRLS | Example walk | 2,045 | 9e-13 | Match | 499 (414) |
| Huber regression, own steps | Example walk | 2,045 | 3e-14 | Match | 519 (431) |
| Gradient boosting with SMOTE | Hard run | 1,613 and 1,329 made up | 4e-15 | **8 of 8 checks fail** | 708 (603) |
| Logit with SMOTE | Hard run | The same | 1e-11 | **Fails, or doesn't settle** | 752 (643) |

The example walk draws 20 resamples, not 2,000, since the tests set it so. The hard run draws 2,000.

### Why the hard scripts fail elsewhere

- The notes held few distinct words, so TF-IDF's 20th component had nothing left to describe. Its spread
  was 1e-16. The Toolbox still published it as a Predictor (measured).
- SMOTE scales every number to the same spread before it looks for neighbours. The noise then counted as
  much as a real column, and 499 of 1,329 made-up rows had other parents.
- With that component left out, both other processors gave the same chances, bit for bit. This was tried
  on gradient boosting's chances. The whole script, and the Logit, weren't run again with the mend.
- Leaving it out moved this model's own chances by up to 0.46. It had been learning from noise. Real text
  with more than 20 useful words won't usually meet this (inferred).

## What a script needed that the run doesn't record

| Needed | Where it is today | Without it |
|---|---|---|
| Raw data hash | Nowhere | A script can't tell another file from its own |
| Each row's Split part, left-out mark and weight | The Study only | No replay (D05 already adds the part) |
| **Which rows the models read** | Nowhere | A script must make every list's features to find its rows |
| Each scored row's prediction | Nowhere | Only scores can be checked |
| Resamples drawn | A caption's words | Every interval moves |
| **How Units are numbered** for the draws | Nowhere. By first appearance in the data; for Cox, by text | Every interval moves |
| SMOTE's parents, partners and mixing shares | Nowhere, only the seed | Depends on numpy's generator and near ties |
| Boosting's bin numbers | Nowhere | Other library versions refit another model (ticket 05) |
| TF-IDF's word weights | Nowhere. The card has the loadings | Can't check the weights, only refit them |

| Threads, and library versions on every card | Versions on some cards only | Can't tell why a refit differs |

A feature's recipe, the fills, the lists in order, the settings, the seed and an interval's two quantile
fits are on the Model card already (read), and they were enough.

## What the Toolbox must change

**These move published numbers, once:**

1. **Solve quantile regression exactly**, with a stated rule for ties. It moves the median and 90th-percentile
   models, and the prediction intervals of every skewed Target.
2. **Leave out a TF-IDF component with no spread**, such as under one billionth of the first's. It moves only
   runs whose text has few words. I'd check the kernel SVM's columns and kNN's components for the same.
3. **Tighten the linear SVM solver's stopping rule**, which the kernel SVM shares. It took about three more
   steps. Chances should move by about 1 in 10,000
   (inferred). Test it at 1e-10 rather than the 1e-8 tried here, which
   leaves small chances near the limit.
4. **Round each made number feature** to about 10 digits of its spread before any model reads it. In the hard
   script this alone moved no chance by as much as 0.0005. A tie in a tree could still move one elsewhere.
5. **Draw intervals in a way numpy won't change** (ticket 05). Every interval moves once.

**These move nothing:** record what the table above lists. The row list matters most, since it also keeps
D08's "only its own model's steps" possible.

**Optional:** take the ordered Logit to its optimum. A script then needs no copy of its search.

## How long a real Replay script will be

About **400 lines of code for a plain model, and 600 for the hardest** (measured). For the hardest, roughly, by part:

| Part | Lines |
|---|---|
| Reading, hash, types and Split | 60 |
| Predictor lists, written out | 60 |
| Features, with their functions | 200 |
| Rows, pooling and SMOTE | 130 |
| The fit | 10 |
| Scores, intervals and prediction set | 100 |
| Checks | 45 |

Recording the row list would drop the other models' lists and part of the pooling, perhaps 80 lines
(inferred). The scoring is the same in every script for a Target type.

## Faults found on the way

- **A lag can quietly cost most of the data.** A rolling mean is missing where a Unit has no earlier row in
  its window, and a row missing any list's number is left out of every model. In a first version of the
  hard run, one named lag left **90 of 3,165 Training rows** (measured). The Report says the count.
- **A pooled level's Lineage can name the wrong level.** Where Training never holds the missing level, the
  code reads it as the first level and the Lineage names the last (read, `_pooled_predictors_of`). Every row
  I saw it on was left out anyway.
- **The negative binomial model refused a Target with a few very large counts** after 100 passes, while its
  steps were still shrinking slowly (measured, on the first draft of the planted table).

## What I had to correct, and what I couldn't determine

**My replays weren't right the first time.** I fixed the replay, never the rule, in each case:

- Quantile regression held its table column by column, which is how its weakness was found.
- kNN on a count: 3 rows sat exactly on the interval's end. The script must compare the same expression.
- The Bayesian network's parents come in the order of the graph's Nodes, not of my list.
- The rolling means' order of adding, above.
- The Logit on SMOTE's rows nearly separates the classes. A general least-squares step never settled there,
  and a copy of the Toolbox's own did.
- One plain bug: a data column named `weight` overwrote the Split's weight in my script.
- I changed the planted table twice: once since three fits refused it, once so that one site had enough
  rows for an interval of its own.

**Not determined:**

- **The newest libraries: untested, all of it.** Expect trouble first in gradient boosting, whose bin edges
  changed (ticket 05), then trees, elastic net, LDA and QDA, whose release notes name changes.
- **Real other computers,** Linux and Intel's library. "Another processor" is one library told to act like
  another chip. The five scripts ran under two such settings, the full table under one.
- **More than 10,000 rows.** Above that, boosting stops early by itself on rows drawn by its seed. The
  sampled fits draw rows once there are more than 20,000 to 200,000, by model. Smaller samples did match.
- **Cleaning scripts.** Neither run had one, so cleaning by chunks wasn't tested.
- **Other published numbers:** permutation importance, Segment tables, cost decisions, learning curves,
  Leads, elastic net's Validation intervals and the coverage's own interval. D06 doesn't name them.
- **Not tried:** word pairs, the Study's own stop words, other search settings, a Bayesian network on a Target
  that isn't a number, and how adding one narrows the other models' scored rows. My scripts took two
  choices from the card: which words to keep, and how many quantile bins.

## Decisions for the user

1. **May published numbers move once** for changes 1 to 5? Recommended: yes, all in one version, each named in
   the change notes. Without 1 to 3, those models can't be replayed on another computer.
2. **Does "replays" mean on any computer, or on the one that made it?** Recommended: any computer. The scripts
   already pass on the same one.
3. **May the packet hold each row's prediction and whether the models read it?** Recommended: hold the row mark in
   the packet, and predictions in the Study with their hash, as ticket 05 proposed.
4. **What is said of Cox,** which has no Confirmation score? Recommended: its script says so and checks
   Validation. Scoring it on Confirmation is a change to explore.

## The scripts

- Rule and planted tables: rule.py, cases.py, cases_rest.py.
- The Toolbox's side: toolbox_models.py, toolbox_rest.py,
  run_study.py, study_side.py.
- The replay's side: replay_lib.py, replay_features.py,
  replay_models.py, replay_rest.py, and the five `study_` scripts.
- Comparing and stress: compare.py, stability.py,
  last_digit.py, kernel.py.
- To run it all: run_models.sh, then run_processors.sh.
