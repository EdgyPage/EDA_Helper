# Two SVM rows

Type: task
Status: open
Blocked by: 26

## What to build

D11's Comments (the user: "Add both"), each run when named:

- **`linear_svr`**: a linear support vector regression for a number Target, on the stated
  sample (the 200,000-row cap), each design column scaled; settings `C` 1.0 (0.01 to 100) and
  `epsilon` 0 (0 to the Target's standard deviation); cost O(n·p) per pass.
- **`approximate_kernel_svm`**: scikit-learn's `Nystroem` features (RBF kernel) fed to the
  linear SVM for a Target of classes, or to `linear_svr` for a number; settings `components`
  300 (100 to 1,000), `rows` 50,000 (10,000 to 200,000), `gamma` "scale"; cost O(n·m·p + m³),
  memory n × m × 8 bytes (120 MB at the defaults). The exact kernel SVM stays out, its reason
  unchanged.
- Each has its row (family, settings, cost) in `rules.json`, its fit and predict, and a guide
  entry; the kernel SVM's entry points to the approximate one.

## Files

- `eda_helper/suite_models.py`, `eda_helper/rules.json` (two rows)
- `docs/guide/linear-svr.md`, `docs/guide/approximate-kernel-svm.md` (new),
  `docs/guide/kernel-svm.md`
- `tests/toolbox/test_suite_models.py`

## Implements

D11's Comments (the two rows); D12's Comments ("Is there no svm model that is runnable?").

## Done when

- Each matches a direct scikit-learn fit on the same sample and seed.
- Scaling: each fit doubling the rows and doubling the Predictors, each at most 2.5 times as
  long; `approximate_kernel_svm`'s memory within its stated n × m × 8 bytes.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
