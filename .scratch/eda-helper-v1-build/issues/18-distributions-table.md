# The distributions table

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/suite_distributions.py`, one of ADR 0001's plain tables, a row per distribution
(name, function, the column types it applies to, tier) and its fit functions, all of one shape:
normal, lognormal, gamma, Weibull, exponential (positive), beta (0 to 1), Poisson and negative
binomial (counts). Each fit is judged by its Q–Q points, its AIC rank and the Anderson–Darling
statistic read as a size, never a normality p-value at scale; it runs on a stated, seeded
sample of at most 200,000 rows, before and after each transform. (Brown–Forsythe, which the box
plots show for equal variances, is a test: ticket 26's table holds it.)

## Files

- `eda_helper/suite_distributions.py`
- `tests/toolbox/test_suite_distributions.py`
- `docs/guide/` one entry per row, and for Anderson–Darling read as a size

## Implements

v1-17 Q82 (the distributions, the judges, the sample, before and after each transform) and Accept B (Anderson–Darling is the normality test shown);
v1-10 (skew and Q–Q, not normality p-values, at scale); v1-16 Q103 and ADR 0001 (one table,
one shape; a method is a function, a row, an entry and a test).

## Done when

- Tests hold: each fit recovers a synthetic sample's parameters; the AIC rank picks the
  generating distribution; a row applies only to its column types; the sample is seeded and
  stated; every row has its guide entry file.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them.

## Answer

Done, 2026-12-03, with `tdd` (the test file written first and seen failing, each later slice
red then green); 50 tests in `tests/toolbox/test_suite_distributions.py`.

- **The table:** `DISTRIBUTIONS`, eight `DistributionRow`s (name, function, column types, the
  values it fits, tier, guide entry): `normal`, `lognormal`, `gamma`, `weibull`, `exponential`
  (above zero), `beta` (strictly between 0 and 1), `poisson`, `negative_binomial` (counts).
  Every tier is "always". The continuous rows fit numeric and integer columns; the count rows
  fit integer columns only, whole numbers from 0 to 1,000,000. Every fit function takes the
  present values and returns a `Fit` of one shape: parameters by plain names, n, log
  likelihood, AIC, A², A² per row, 100 Q–Q points with their correlation, and whether it is a
  count fit. Fits are maximum likelihood with the positive distributions' start fixed at zero
  (two parameters each) and beta's range fixed at 0 to 1; the negative binomial's size is
  searched on a profile likelihood (scipy has no discrete fit at the floor).
- **The entrance:** `fits_of(values, column_type, seed)` draws `cache.stated_sample` (at most
  200,000 rows, seeded, its N, n, method and seed stated), reads only those rows (a memmap is
  fine), drops missing values, fits every row whose column types and range the column meets,
  and gives the sample's skew (v1-10), each fit's AIC rank and difference from the best of its
  kind, and in `not_fitted` a plain sentence for every row not fitted. Before and after a
  transform is two calls with one seed, which read the same rows (a test holds it); ticket 41
  makes the two calls.
- **The judges:** no normality p-value anywhere (and none from scipy at the floor). A² for
  continuous fits is NIST's formula on log-CDF and log-SF; for counts it is the definition's
  integral as a sum over the counts 0 to the largest value, each weighted by its fitted chance.
  A² per row (A² / n) is the n-free size. AIC is ranked within continuous fits and within count
  fits apart, since a density and a chance aren't on one scale.
- **Shown by:** each fit recovering the parameters that drew a 20,000-row sample within 5%; AIC
  rank 1 for the generating distribution (for the exponential and the Poisson, special cases of
  the gamma, Weibull and negative binomial, 14 or more of 20 seeds, never more than 6 behind);
  exponential A² equal to `scipy.stats.anderson(x, "expon")`; the count A² equal to a
  hand sum; A² growing about fourfold on four times the rows while A² per row holds; rows
  refused by column type and range with their sentences; the 200,000-row cap, seed and same
  rows for a column and its log; every row's guide entry naming its row.
- **Guide entries:** `docs/guide/anderson-darling.md` (A² read as a size, with the Q–Q plot,
  AIC and skew explained beside it) and one `*-distribution.md` per row, each "Source checked:
  no" until ticket 53, citing NIST's handbook, Wikipedia and scipy's docs, all freely readable.

Thresholds this ticket chose (confirm or correct): at least 20 present values to fit;
one-value columns not fitted; counts up to 1,000,000 (the count A² sums over every count up to
the largest); Q–Q at the 100 probabilities 0.005 to 0.995, its correlation over those points;
the negative binomial's size searched from 0.001 to 100,000,000.

## Comments

**Code review** (2026-12-03, `code-review`, fixed point `54b0abc`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Standards axis: no hard violation. Fixed: `_fit_of`'s `arguments` and `parameters` read alike,
now `scipy_arguments` beside `parameters`; `times` now `occurrences`; the two A² helpers now
`_continuous_anderson_darling` and `_count_anderson_darling`; the gamma entry named the
exponential before introducing it. Answered and left: each `fit_*` ending in a `_fit_of` call
(the plain repetition the standard prefers; `_fit_of` holds the shared task); strings for the
values a row fits and its tier (plain types, as the standard asks); "Its effect size" holding
the fit's judges rather than an effect in business units (a fit has no effect size; the
template's heading is kept for the guide build); the entries' hyphen in "Anderson-Darling"
(as the other entries write it).

Spec axis: no defect. Fixed: v1-10's skew was missing, now `DistributionFits.skew` with a test
and a line in the Anderson–Darling entry; the Q–Q correlation of count fits runs a little low,
now said in that entry. Answered and left: the thresholds, recorded above; `aic_differences`
beyond the ticket, kept as a near tie must be readable; the count A²'s exact sum is this
ticket's reading of the definition (Choulakian, Lockhart and Stephens's own papers are
paywalled, and the freely readable Arnold and Emerson article credits them without giving the
sum), so its entry says "Source checked: no" for 53. The reviewer's "date and coded columns get
no `not_fitted` entry" is not so: every row gets one, and a test holds it.

**Gap for the user (G5 and the coverage test):** AIC ranking and the Q–Q correlation have no
guide entry of their own; the ticket's Files list only the rows' entries and Anderson–Darling,
so both are explained inside `anderson-darling.md`, whose "Runs as" names
`suite_distributions.fits_of`. If ticket 25's coverage test wants an entry per measure, AIC and
the Q–Q plot each need one, and an owner (perhaps 23 for the Q–Q plot, 27 for AIC).

**Beginner reader** (2026-12-03, Opus, on the nine entries):
[report](../reports/18-beginner-reader.md). Eleven stops and six claims; done:
- stop 1, costliest: the two Green Belt entries (normal, Poisson) now say in one plain sentence
  what AIC and A² are; the Anderson–Darling entry now says what a likelihood is and why counts
  and continuous fits are ranked apart;
- stop 2: the "needs no correction" sentence now says how much fitting shrinks A² and why that
  matters only between close fits;
- stops 3, 4, 7, 9, 10, 11: the gamma's double negative said directly; why the exponential
  refuses zeros (one rule for the four positive distributions); beta fits numeric columns;
  "dividing by n"; the Weibull's chance among those not yet finished; "overdispersed" glossed;
- stops 5 and 6: "a column typed numeric (numbers with decimals)" and "infinite"; "before and,
  if prepare transformed it, after its transform", and the Anderson–Darling entry says a log can
  drop the positive fits after it;
- stop 8: "tests of means, such as Welch's t-test" (its entry is ticket 26's);
- every claim: the lognormal's cause now "which happens when"; prepare's transforms "on their
  own evidence" (ticket 20 is still being built); a log transform matches the parameters only;
  the Weibull's 63% is the fitted curve's; A² per row compares across columns only with
  thousands of rows each; "almost any test".
Left: "Source checked: no" on all nine is ticket 53's to settle.

**Other tickets' files** broke the full suite while this ran (ruff on
`eda_helper/period_search.py` and `tests/toolbox/test_suite_transforms.py`, failures in
`tests/toolbox/test_suite_control_charts.py`); this ticket's tests and `tests/repo/` otherwise
pass.
