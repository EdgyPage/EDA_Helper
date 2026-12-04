# Effect sizes, intervals and multiplicity

Type: task
Status: resolved
Blocked by: 01

Gap G7 (the rank tests' effect size) must be answered before that function is written; the
rest of this ticket doesn't wait on it.

## What to build

`eda_helper/effect_sizes.py`: the effect sizes the libraries lack, each with a 95% interval,
analytic by default and bootstrap when the data are skewed or groups small: Cohen's d and
Hedges' g, η² and ω², the rank tests' effect size as G7 decides, the odds ratio and risk
difference, and the 25th-to-75th-percentile contrast for a continuous exposure. Effects are
given in business units first and standardized second, never labelled small, medium or large.
(Cramér's V is ticket 13's, as an association measure.)

`eda_helper/intervals.py`: the one bootstrap interval; the block bootstrap with the block
length chosen from the data's autocorrelation and stated; the interval that resamples whole
Units (or locations); Holm over declared hypotheses and Benjamini–Hochberg over the rest, each
over one family, the run's Objective.

## Files

- `eda_helper/effect_sizes.py`, `eda_helper/intervals.py`
- `tests/toolbox/test_effect_sizes.py`, `tests/toolbox/test_intervals.py`
- `docs/guide/` one entry per effect size and for Holm, Benjamini–Hochberg, the bootstrap,
  the block bootstrap and the Unit-resampled interval (their place in the guide's coverage
  waits on G5)

## Implements

v1-06 (effect sizes that must be written: d, η², ω², the rank tests'); v1-10 (effect sizes
with intervals); v1-13 Accept B and Q49 (Holm for declared hypotheses, BH for the rest, a
family is one Objective's findings; effects in business units first, no size labels; 95%
intervals, analytic by default, bootstrap when skewed or small); v1-12 and v1-20 Accept B
(block bootstrap, block length from the autocorrelation, stated); v1-24 and v1-25 Q76
(intervals resampling whole Units); v1-21 Accept B (25th to 75th percentile contrast).

## Done when

- Tests hold each function against a worked value from its source or a library where one
  exists (statsmodels' `multipletests` for Holm and BH, SciPy's interval for a mean difference),
  and the block bootstrap's coverage on a synthetic autocorrelated series.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries are what a
  user sees: the beginner reader reads them; each records whether its source was checked.

## Answer

Done, 2026-12-03, with `tdd` (each slice red, then green), on synthetic data each test makes.
51 tests in `tests/toolbox/test_effect_sizes.py` and `test_intervals.py`.

- **`intervals.py`**, the five functions of the standards' table. `bootstrap_interval` and
  `block_bootstrap_interval` now take a list of groups (or series), each resampled within
  itself at its own size, one group being the list of one, so a two-group statistic resamples
  each group apart; `unit_resampled_interval` takes one array (1-D or rows of a 2-D array) and
  each row's Unit. All three: percentile intervals from `RESAMPLES` = 2,000 resamples, seeded,
  one resample in memory at a time, `(nan, nan)` when the statistic fails on some resample.
  The block bootstrap is the moving-block bootstrap (Kunsch 1989), its block length chosen by
  `block_length_of`, Politis and White's (2004) rule with the 2009 correction, the longest of
  its series' lengths, and returned for the Report. Holm and Benjamini-Hochberg wrap
  statsmodels' `multipletests`, refusing a p-value outside 0 to 1. Shown by: Benjamini and
  Hochberg's (1995) 15 p-values (Holm keeps 3, BH keeps 4) and hand-worked three-value
  families; the block length within 30% of Politis and White's AR(1) optimum (37.6 at
  phi 0.5, n 20,000); coverage on synthetic data: the bootstrap 91 in 100 on skewed samples
  of 40, the block bootstrap 88 in 100 on AR(1) series where the plain one gives 75, and the
  Unit-resampled interval 92 in 100 on clustered rows where resampling rows gives 47.
- **`effect_sizes.py`**: an `Effect` record (measure, estimate, interval, interval_method,
  standardized, n) and twelve functions. Business units: `mean_difference` (Welch's interval,
  equal to SciPy's), `median_difference`, `risk_difference` (Newcombe's hybrid score; his
  example (a), 0.0524 to 0.3339, held), `percentile_contrast` (v1-21: slope times the 25th to
  75th percentile spread, the percentiles given by the caller from `cache.exact_quantiles`).
  Standardized: `cohens_d` and `hedges_g` (Borenstein et al. 2009's worked example held to four
  decimals), `eta_squared` and `omega_squared` (hand-worked, and against statsmodels'
  `anova_lm`; Steiger's noncentral F interval, its coverage held at 91-99 in 100), G7's
  `epsilon_squared` (H / (n - 1)), `rank_biserial` (Brunner-Munzel interval from statsmodels,
  clipped to -1 to 1, none when the groups don't overlap) and `moods_median_cramers_v` (equal to
  SciPy's `median_test` table's V), and `odds_ratio` (conditional MLE and exact interval; Fisher's
  tea table gives R's 6.408309). No size labels anywhere.
- **The interval rule** (v1-13 Accept B): analytic by default; the percentile bootstrap in
  place of an analytic interval that leans on the mean being close to normal (difference in
  means, d, g, eta and omega squared) when a group has under 30 rows or no more than 25 times
  its squared skew in rows (Cochran 1977, section 2.15); always the bootstrap where no
  analytic interval exists (medians, epsilon squared, Mood's V); never for the rank-biserial,
  risk difference and odds ratio, whose intervals don't lean on normality and are built for
  small groups. `interval_method` states which, with the seed and the reason.
- **17 guide entries** in `docs/guide/`, each `Kind: Method` with `Runs as:` naming its function
  (G5), each with its sources (G7's three cite theirs), each `Source checked: no` for ticket 53:
  mean-difference, median-difference, risk-difference, cohens-d, hedges-g, eta-squared,
  omega-squared, epsilon-squared, rank-biserial, cramers-v-moods-median, odds-ratio,
  percentile-contrast, holm, benjamini-hochberg, bootstrap-interval, block-bootstrap,
  unit-resampled-interval. No URL in any (the built guide page links nowhere off itself).

### Readings this ticket took (confirm or correct)

- **The small-or-skewed rule**: "under 30 rows" is a convention with no primary source;
  Cochran's 25 x skew^2 is a rule for means, borrowed for d, g, eta and omega squared. Both
  are constants at the top of `effect_sizes.py`.
- **Percentile, not BCa**: BCa needs the measure recomputed once per row, too slow on large
  skewed groups; research v1-08's question 11 left it open.
- **A difference in means and in medians** were added as the business-units side of Welch's and
  Mann-Whitney's effects, which the ticket's "business units first" asks for and its list
  didn't name.
- **Ticket 26 shows Hedges' g** as the two-group standardized effect; `cohens-d.md` says so.
  26 may choose otherwise, and changes the entry if it does.

## Comments

**For the next tickets (R5 and interfaces).**
- **A recurring-task row to add** (R5, by the next ticket blocked by 11 that meets it, likely
  29): "A block length from the autocorrelation | `intervals.block_length_of` (11)", which 29's
  block permutation test should call rather than choose its own.
- **`Effect`** lives in `effect_sizes.py` because `records.py` is read-only after 01; it is the
  interface 26 to 30 build claims from (`Claim.effect_in_units` from an `Effect` with
  `standardized` False, `effect_standardized` from one with it True).
- **29 and 28** build their own `Effect` where the interval is a block or Unit-resampled one:
  the effect functions here pick an ordinary or bootstrap interval themselves, and their
  statistics are private. 29 states the block length in `interval_method`.
- **Cramer's V twice**: here only as Mood's median's effect size, uncorrected, on the test's own
  table (G7); 13's `associations.py` has the bias-corrected V between two columns. Different
  jobs, so no shared function; 13's entry should be a different file from
  `cramers-v-moods-median.md`.
- The full suite fails today only in other tickets' files (`tests/repo/test_claude_usage.py`
  can't import, `read.py`'s stale `ALLOWED` entry, ruff on others' lines); this ticket's
  files pass ruff, the tree rules and the offline policy.

**Code review** (2026-12-03, `review-standards` and `review-spec` on Sonnet, fixed point
`648803c`, the change uncommitted).

Standards axis, fixed:
- "exposure", not a glossary word: now "Predictor" in code, the `measure` text, the refusal
  and the entry (which notes the literature's word once);
- "cluster" in `unit-resampled-interval.md`: named once as the literature's term, meaning a
  Unit or location;
- names `one` and `p`: `one_series`, `p_value`;
- bare 30 and 25: `SMALLEST_GROUP`, `ROWS_PER_SQUARED_SKEW`;
- `float(np.float64(x) / ...)` under `errstate`: explicit `if ... == 0: return nan`;
- the "no spread within" refusal written twice: `eta_squared` and `omega_squared` call
  `_check_spread_within`, and the interval's own refusal is gone;
- the analytic interval computed and thrown away when the bootstrap is used: each function now
  decides first.

Standards axis, answered and left:
- `Source checked: no` on all 17: as R7 plans, ticket 53 checks them before the first export;
- `block_length_of` without an underscore: not a public name (those are `eda_helper`'s
  eleven), but a Toolbox function 29 will call; its table row is asked for above;
- the three resample loops in `intervals.py`: each draws differently, one shared
  `_percentile_interval`;
- `_difference_of_means` in the tests repeats a private statistic: a test's own statistic for
  `block_bootstrap_interval`, kept plain.

Spec axis: nothing missing; G5 and G7 met. Answered:
- 29 and 28's intervals: see "For the next tickets" above;
- `rank_biserial`, `risk_difference`, `odds_ratio` take no `seed`, having no bootstrap: an
  unused argument would mislead, so 26 calls them without one;
- analytic intervals kept for those three: now said outright in each entry, with
  Brunner-Munzel rough under about 10 rows a group;
- `(nan, nan)` from a failed resample: kept, documented, for the claim to be shown greyed with
  the reason (v1-13 Q51) rather than an interval from the resamples that happened to work;
- Cochran's rule borrowed for d, g, eta and omega squared: now said in those entries;
- beyond the spec: the two business-units functions (see Readings), `Effect`, `RESAMPLES` and
  `block_length_of` (see above).

**Beginner reader** (2026-12-03, Opus, on the 17 entries and the two docstrings). Followed in
one pass: median-difference, risk-difference, holm, omega-squared, epsilon-squared; every worked
example checked right by hand. Done:
- costliest stop, "a test holds" read as a statistical test (nine entries): now "the Toolbox's
  own software checks";
- percentile-contrast's "exposure", "total-effect model", "drawn graph": Predictor, the model
  effects fits per Node in plain words, and the fixed wording explained;
- which of d and g a claim gives: g, said in both entries;
- unit-resampled's Unit (a customer's visits, a location's shifts), "error measures" and the
  unexplained "skill": reworded, "skill" dropped;
- coverage 91 and "9 in 10" with no aim stated: each now says it aims at 95;
- eta and omega sharing an interval: omega's example says why;
- the Confirmation part glossed; periods' held-out-year and block permutation tests pointed to;
- small rereads: Cochran's double negative, "no yes or no no", "few values move it", which
  Welch's test, "vary differently", "never in medians" beside a median, "first of what",
  "never rejects less", the out-of-order refusal: each reworded or dropped;
- jargon: "noncentral F" and "conditional maximum likelihood" glossed; "ratio of the shares"
  shown;
- overclaims: BH's positive dependence now "the Toolbox doesn't check this" with its source;
  "expected share"; "keeps almost nothing" and "as wide as the number of Units deserves"
  reworded; "the sites hold 12%" now "12% ... goes with the site"; "groups vary about alike"
  now says the Toolbox doesn't check it;
- inconsistent examples: d and g now 0.24 (0.13 to 0.35), matching $18 (9.50 to 26.50) on
  1,200 rows; Mood's V example now 200 and 400 deliveries, V 0.28;
- the block length's cap at 3 times the square root, and the rank-biserial's missing interval
  when groups don't overlap, now in the entries.
Left: "Source checked: no" means nothing to a reader; it is the template's line for ticket 53,
and the built page (25) decides how to show it.
