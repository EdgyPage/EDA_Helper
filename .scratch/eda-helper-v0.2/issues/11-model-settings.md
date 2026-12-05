# Model settings

Type: grilling
Status: resolved
Release: 0.2
Blocked by: 06, 10

## Question

Which settings does each model offer, and with what default and range? For each `MODELS` row, settle the vetted settings (gradient boosting's trees and depth, and so on), each one's effect on cost from 06 and on the memory limit, how `suite.settings.<model>` is checked and refused, and how the Report states a setting that differs from its default.

## Answer

Resolved 2026-12-05 by grilling (round 3, `.scratch/eda-helper-v0.2/round-3.md`): the user took every recommendation ("all else good").

### Q8 - The vetted settings

These, and no others; models not listed have none:
- **gradient boosting:** `iterations` 100 (20 to 1,000), `leaves` 31 (8 to 127),
  `learning_rate` 0.1 (0.01 to 0.3), `min_leaf_rows` 20 (5 to 1,000). The cost is linear in
  iterations × leaves.
- **random forest:** `trees` 100 (10 to 500), `leaves` 1,000 (100 to 5,000), `rows_per_tree`
  20,000 (5,000 to 100,000). Memory grows as trees × leaves.
- **shallow tree:** `depth` 3 (2 to 5); past 5 it can't be read as rules.
- **kNN:** `neighbours` 25 (5 to 200), `rows` 20,000 (5,000 to 100,000). Prediction costs rows
  predicted × rows kept.
- **elastic net:** `l1_ratio` 0.5 (0.05 to 1), `rows` 50,000 (10,000 to 200,000), at 112 MB at
  200,000.
- **linear SVM:** `C` 1.0 (0.01 to 100).
- **every sampled model:** `sample_rows` 200,000 (50,000 to 500,000).

OLS, the GLMs, quantile regression and the baseline have no settings: their iteration caps are
guards, not choices. Each setting's guide entry says what it trades.

### Q9 - The Run file form and its refusals

`suite.settings: {"gradient_boosting": {"iterations": 300}}`. The settings go under `suite`
next to `only`. The checker refuses each of these, naming the allowed values or range: an
unknown model, an unknown setting, a value of the wrong type, or a value outside its range. A
setting for a model this run doesn't fit gets a warning, not a refusal. The fingerprint reads
`suite.only` and `suite.settings` only for the models step, so a change reruns from the models
step on (as ticket 10 decided for `only`). The distributions and tests steps read only
`suite.add`.

### Q10 - The memory limit

The Run plan works out each fit's memory from research 06's formulas with the settings
filled in (forest nodes = trees × leaves; kNN = rows kept × terms plus the 64 MB of distances;
the sampled design = `sample_rows` × terms × 8 bytes). Over 1 GB, the Run plan refuses and names
the setting to lower. Over 600 MB, it warns. The run never lowers a setting quietly.

### Q11 - How the Report states a changed setting

The models section opens with one line per changed setting: "Gradient boosting: 300
iterations (default 100), set in the Run file." The model's name in each table carries a mark
that links to that line. The Model card lists every setting, changed or not, with its default
beside it.

## Comments

- 2026-12-05, from ticket 12's Q3 (the user: "don't refuse ever"): a setting is never refused
  for its value. Q9 changes: a value outside its range is kept and run, with a warning naming
  the range and what the value trades; an unknown model, an unknown setting or a value of the
  wrong type, which can't run at all, still stops the Run file check. Q10 changes: memory over
  600 MB and over 1 GB are both warnings naming the setting to lower, never a refusal; the run
  never lowers a setting quietly.

- 2026-12-05, the user: "Add both." Two rows join the Model library, each run when named:
  - **`linear_svr`**, a linear support vector regression for a number Target, on the stated
    sample (the 200,000-row cap), each design column scaled; settings `C` 1.0 (0.01 to 100) and
    `epsilon` 0 (0 to the Target's standard deviation). Cost O(n·p) per pass, as the linear SVM.
  - **`approximate_kernel_svm`**, scikit-learn's `Nystroem` features (RBF kernel) fed to the
    linear SVM for a Target of classes, or to `linear_svr` for a number; settings `components`
    300 (100 to 1,000), `rows` 50,000 (10,000 to 200,000), `gamma` "scale". Cost O(n·m·p + m³)
    for n rows and m components; memory n × m × 8 bytes (120 MB at the defaults), warned past
    600 MB and 1 GB like every setting. The exact kernel SVM stays out, its reason unchanged.
  Each gets a Statistics guide entry, and the kernel SVM's entry points to the approximate one.
