# Date and number features

Type: task
Status: resolved
Blocked by: 01, 02, G1, G2, G12

## What to build

The rote feature catalog itself, and its date and number features, in `features.py`.

- **The catalog** (D27, D01 Q34): per column type, each feature with its default (on, proposed
  by a check, or named), its leakage rule and its guide entry. It is the one table the Types
  form's "will get" column (30), explore's models step (15) and the search's stage 2 (38) read;
  08's and 09's features join it by their names.
- **Dates** (D27 Q2): month, quarter, week of year and weekend on, and hour when the column
  has times; days between two date columns for the pairs the person names (G2); holidays from
  a holiday table the person puts in the Study (G2's form), never from a network.
- **Numbers** (D27 Q3): v1's missing indicator above 1% missing, read, not copied; clipping at
  the 1st and 99th Training percentiles, proposed when outliers are flagged (G12); quantile
  bins, proposed for the linear models; splines, proposed when a linearity check fails (G12).
- **Fitted on Training rows only** (G1), with fitted values (bounds, bin edges, knots) a later
  run and `predict` replay.

## Files

- `eda_helper/features.py`
- `tests/toolbox/test_features.py` (new)
- `docs/guide/`: a new entry per feature (date parts, days between two dates, holidays,
  clipping, quantile bins, splines), each stating its leakage rule

## Implements

D27 Q1, Q2, Q3 (with G12), Q8 (the catalog the Types form reads); D01 Q34.

## Done when

- Each feature matches a worked value on synthetic data.
- A planted extreme in the Validation part leaves clipping's bounds and the bins unchanged.
- A holiday table in the Study is read; none is fetched.
- Scaling along rows and along columns; memory flat as columns double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: added synthetic coverage at the catalog, local holiday read, Training fit,
  proposal and replay boundaries. Worked values cover ISO week 53, leap-day differences,
  a holiday table edited after the fit, Training-only missingness, clipping and explicit
  four-bin cut points, candidate feasibility with tied/constant columns and distinct Training
  Units, and four spline knots unaffected by a Validation extreme. The linearity case supplies
  the explanatory model's Validation gain
  and interval at the proposal boundary. The missing-share input uses Prepare's existing
  value. The scaling jobs fit and replay clipping at 250,000/500,000 rows with four numeric
  columns, and at four/eight columns with 250,000 rows (time and peak in the latter case).
  The pre-implementation run is red at the unimplemented public interfaces.
- Implementation: the catalog supplies display defaults, leakage rules and guide names.
  The fit yields replay records one Predictor at a time, keeping only source names and
  fitted values. A candidate bin count is explicit. Its Training edges must all differ,
  and each bin needs the requested distinct Training Units. The four spline knots are the
  Training endpoints and tertiles. Its six cubic basis columns sum to one. Fit callers
  that include an intercept should use five of those columns.
- Maintainer-approved dependencies outside Files: `paths.py` names the Study's holiday
  folder. The guide glossary check exempts the exact backticked method and Run file
  identifiers and exact Python datetime citations while continuing to check prose.
  The holiday CSV uses the existing local reader. No offline allowlist entry was needed.
- Performance: `pytest tests/toolbox/test_features.py --full -m scaling -n 0 -rP`
  measured clipping fit and replay within the 2.5x bound. The latest combined run
  measured 1.82x for 250,000 to 500,000 rows (four columns) and 1.96x for four to
  eight columns (250,000 rows). Traced working peak was 7.30 MiB
  at both widths with inputs already allocated. Extra fit-and-replay measurements used
  one Normal Predictor, four adjacent rows per Unit, 80% Training rows and a floor of
  ten Training Units per bin. Counts 4 and 8 took 2.01x as long at 500,000 versus
  250,000 rows. At 250,000 rows, adding counts 16 and 32 took 1.89x as long with a peak
  of 15.54 MiB versus 15.24 MiB (Python-traced, inputs already allocated).
- Verification: 742 tests passed under `--full` across the feature, guide builder,
  standards, one-way, row-loop, registry, offline policy and planning-reference files.
  Ruff and the diff whitespace check passed. An in-memory guide build resolved all seven
  entries named in the catalog.
- Review fixes: clipping bounds, bin edges, spline knots and the outlier quartiles use
  `cache.exact_quantiles`. Fitted parameter bytes match the previous NumPy calculation
  on synthetic signed-zero, tied and fractional values. Replay puts an exact edge in
  its higher bin and the preceding representable value in the lower bin. A bin candidate
  requires a count, and absent Unit keys provide no support when a Unit key was supplied.
  Factorizing the Training keys once per fit lets selected Predictors reuse integer codes.
  Holiday dates are parsed and checked in bulk against their canonical spelling.
  The resolved holiday directory and file must stay inside the Study before any CSV read.
- Review measurements: with four adjacent rows per Unit, 80% Training and ten Units
  required per bin, fitting and replaying counts 4 and 8 took 2.06x as long at
  500,000 versus 250,000 rows. At 250,000 rows, adding counts 16 and 32 took 1.83x
  as long and passed the 1.5x flat-peak bound. The 2.5x local runtime bound applies to
  both axes. These are measurement counts. Explore and search own candidate choice
  and allowance.
- Spline replay uses the existing available-memory and chunk-size functions and projects
  137 working bytes per row for the mask, bounded values, sparse weights and indices,
  row pointer, six dense terms and destination index. At 25,000 rows per batch this
  projects 3,425,000 working bytes, plus a fixed sparse row pointer and array overhead.
  Inputs were allocated before tracing. At 250,000 and 500,000 rows, with every seventh
  value missing, the six-column result required exactly 12,000,000 and 24,000,000 bytes.
  The traced peak after subtracting that result was 2,344,357 and 2,344,894 bytes.
  Runtime grew 2.27x under the 2.5x bound. Batch sizes 1, 2 and 3 match default replay
  for missing, interior, endpoint and out-of-range values.
- Review verification: the focused `--full` run passed the feature, public names, guide,
  standards, one-way, row-loop, registry, offline and planning-reference checks.
  Windows skipped the two real symlink cases because this session lacks the required
  privilege. The fixtures run where symlinks can be created.
- [Beginner reader report](../reports/07-beginner-reader.md). The guide and public docstrings
  now give the holiday filename, missing-share threshold, bin support and spline return shape
  with examples. The bin and spline entries explain what callers supply and which rows they
  use to compare models.
- Finish verification: ordinary `pytest -p no:cacheprovider` passed 5,542 tests in 891.22
  seconds. It skipped the two Windows symlink tests and the Games-Howell floor check on the
  installed SciPy version. The final focused `--full` run passed 798 tests and skipped the
  two symlink tests. The clipping-width check exceeded its time limit under shared load,
  with the measured ratio rounded to 2.50x. The subsequent isolated run passed all four
  scaling tests. Clipping took 1.91x as long on each doubling (rows, columns). Quantile
  bins took 2.10x as long when rows doubled and 1.87x when the candidate count doubled.
  Spline replay took 1.69x as long when rows doubled. The staged whitespace check passed.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Look up rote feature defaults, leakage rules and guide entries | `features.FEATURE_CATALOG` |
| Fit and save rote feature parameters | `features.fit_features` |
| Replay a fitted rote feature | `features.apply_feature` |

### For CHANGES.md

- Analysis can make calendar and number Predictors, using a Study's own holiday calendar
  and saving the Training bounds, bin edges and knots for later use.
