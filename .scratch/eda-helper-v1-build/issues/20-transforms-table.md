# The transforms table

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/suite_transforms.py`, an ADR 0001 table, a row per transform and its functions, all
of one shape, each returning a new column beside its raw one with a `records.ChangeRecord`:

- Box–Cox: the maximum-likelihood λ and its interval from `scipy.stats.boxcox(x, alpha=)`,
  rounded to the simplest standard value inside the interval (log, square root, none,
  reciprocal);
- Yeo–Johnson with a λ interval (written here), used where a column has zeros or negatives:
  never `log1p` by default;
- the residual-based Box–Cox and the smearing estimate for a logged Target, the helpers ticket
  35's log-OLS model uses (R4);
- the dates' two Predictors: day of week and days since the first date;
- the combination Predictors the user writes in the Run file: ratio, product, difference, sum;
- stripping `$`, `,` and `%` from currency and percentages.

Proposals are Target-blind: a Predictor transform is proposed for non-linearity or leverage
read from the Predictor alone, judged by skew and Q–Q correlation, never a normality p-value.

## Files

- `eda_helper/suite_transforms.py`
- `tests/toolbox/test_suite_transforms.py`
- `docs/guide/` one entry per row

## Implements

v1-10 (when a transform is proposed; λ by ML with its interval rounded to a standard value; the
three helpers to write; no `log1p` default with zeros); v1-17 Accept B (rounded λ; Yeo–Johnson
instead of `log1p`) and Q85 (user-named combinations made in prepare with their Lineage); v1-23
Q43 (transforms proposed in prepare, Target-blind, each a new column beside its raw one); v1-30
Q121 (day of week and days since the first date, nothing more); v1-15 Q53 (currency and
percentages).

## Done when

- Tests hold: λ rounding on samples drawn from log-normal and square-root-normal data; the
  Yeo–Johnson interval's coverage; smearing recovers a mean on the raw scale; the date
  Predictors; every transform returns its change record; nothing reads a Target.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them.

## Answer

Done, 2026-12-04, with `tdd` (each slice red, then green).

- **`eda_helper/suite_transforms.py`.** `TRANSFORMS`, one `TransformRow` per transform (name,
  function, column types, tier, guide entry): `box_cox`, `yeo_johnson`, `day_of_week`,
  `days_since_first_date`, `combination` (run when named) and `strip_currency`. Every row's
  function takes `(columns, proposal, change, artifact_id)` and returns a `NewColumn`: a new
  Series beside its raw one (`revenue_log`, `revenue_yeo_johnson`, `order_date_day_of_week`,
  ...) and its `ChangeRecord`; a name already taken is refused. `transform_row(name)` finds a
  row.
- **λ.** `box_cox_lambda` (ML λ and its interval from `scipy.stats.boxcox(alpha=)`, rounded to
  the first of none, log, square root, reciprocal inside it); `yeo_johnson_lambda` (ML λ with a
  profile-likelihood interval written here, proposed unrounded, never log1p);
  `residual_box_cox_lambda` (Box and Cox's profile likelihood on a model's design, read a slice
  of rows at a time) and `smeared_means` (Duan) for ticket 35's log-OLS.
- **Proposals, Target-blind.** `power_transform_table` (the Artifact: skew, Q-Q correlation,
  λ, interval, after-values, reason, on a stated seeded sample of at most 200,000 values) and
  `power_transform_proposals` (`transform:<column>`); `date_proposals` (`day_of_week:` and
  `days_since_first_date:`, the first date fixed in the change); `combination_proposals`
  (`combination:<name>` from the Run file's `combinations`, unknown columns, operations and
  column counts refused).
- **Guide:** nine entries in `docs/guide/` (`box-cox`, `yeo-johnson`, `day-of-week`,
  `days-since-first-date`, `combination-predictors`, `currency-and-percentages`, and by
  function (G5) `skew-and-qq-correlation`, `residual-box-cox`, `smearing`), all
  "Source checked: no" for ticket 53.
- **Shown by** `tests/toolbox/test_suite_transforms.py`, 29 tests: λ rounding on log-normal and
  square-root-normal samples, and the nearest value when none is inside; Yeo-Johnson interval
  coverage (180 to 198 of 200); residual Box-Cox finds the log and the square root of a Target
  through a model; smearing recovers the raw-scale mean on non-normal errors where exp alone
  falls short; the date Predictors; every row returns its change record; every row has an
  example and a guide entry; proposals made with a Target that fails if read.

### Readings this ticket took (confirm or correct)

- **When a power transform is proposed** (v1-10's open question 1): skew beyond ±1 (Bulmer's
  rule of thumb, cited second-hand), the λ proposed changes something, and the Q-Q correlation
  rises. A left-skewed positive column (best λ above 1) gets no Proposal, since no standard λ is
  above 1; its reason says so.
- **No standard λ inside the interval** (open question 2): at many rows the interval is narrow;
  the nearest standard value is proposed, the evidence says so and names the best λ, which the
  Decision may use. No `warn`, so `accept_all` takes it.
- **Rounding order** "none, log, square root, reciprocal": simplest first, so a column whose
  interval holds both 1 and 0 gets no Proposal.
- **λ on a sample** of at most 200,000 values, stated with its seed, as ticket 18's fits are.
- **Currency** is a row, but its Proposal is ticket 03's type Proposal (`strip`) and ticket 04's
  cache applies it as the cast; the row's function reads through the cache's own reader.
- **Residual Box-Cox and smearing** are helpers with entries and no row: they read a Target.

## Comments

**For other tickets, and things this ticket couldn't change itself:**
- **40 (prepare's steps, may change `cache.py`):** `suite_transforms` imports the private
  `cache._measure_values` so stripping `$ , %` reads numbers exactly as the cast does. Make it
  public (such as `cache.measure_values`) and change the import; no second reader was written.
- **A recurring task with no row (R5):** "names as a sentence lists them" (`_listed`) now exists
  in `collinearity.py`, `run_file.py`, `study.py` and here, and "a dtype that holds numbers"
  (`_is_number`) in `collinearity.py` and here. The next ticket that owns two of those files
  should add the rows and the one function each.
- **53:** nine entries start at "Source checked: no".
- **40:** a Decision that changes a power λ to 1 is refused by `box_cox` (it makes nothing);
  treat it as a reject.

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, fixed point
`a91cf4e`, the change uncommitted). Spec: nothing missing. Fixed: `combination` sent any
unknown operation to "sum" and gave an IndexError for a wrong column count, now refused in both
the Proposal and the function (a test holds it); the Run file's `notes` now reach the evidence;
the comment's pointer to these Comments, now written; "choice" (a glossary word to avoid, for
Decision) renamed: `PowerLambda`, `box_cox_lambda`, `yeo_johnson_lambda`,
`residual_box_cox_lambda`; refusals and evidence say what λ is in plain words and name the
guide entries; "" as "proposed" replaced by None; `day_of_week` via `day_name()`; the grid's
ends a constant; the currency guide's "64-bit decimals" and its count, untrue, corrected; the
strip row's tier explained (03 proposes it). Answered: the private import and the duplicated
helpers (above); `Runs as` naming a function is G5's rule; the Yeo-Johnson coverage bound is
about 3 standard deviations of 200 draws at 95%, seeded.

**Beginner reader** (2026-12-04, on the nine entries, sample evidence, docstrings and
refusals). Ten stops; done: Yeo-Johnson against log(1 + x), both unit-dependent (the entry and
evidence now say log1p's added 1 is fixed and arbitrary, where Yeo-Johnson fits λ); currency
"every value fits" against "lists failures", and recast against new column (clarified: the
column itself is cast in prepare); Box-Cox's bell curve only the yardstick (one sentence); the
left-skew reason; "Gamma model" and "the bell-curve correction" defined; a timestamp's day in
UTC; "λ 0, the log" in the evidence; "on all 5,000 of its values" when nothing is sampled;
"revenue divided by refunds", and no "0 rows" sentence; percentage reading of a log coefficient
only for small ones; the residual entry's memory claim; the Target refusal no longer advises
Yeo-Johnson; a Yeo-Johnson interval that can't be found now gives the table a reason instead
of stopping it. Left: "Level: Beyond" and "shallow tree" are words ticket 25's guide and 41's
models define.
