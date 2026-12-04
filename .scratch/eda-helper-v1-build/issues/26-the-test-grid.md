# The test grid

Type: task
Status: resolved
Blocked by: 11, 13

Gaps G7 (the rank tests' effect size) and G8 (when a rank test is used) must be answered first.

## What to build

`eda_helper/suite_tests.py`, an ADR 0001 table, a row per test, applied over the Target-type by
Predictor-type grid of research v1-06, every Target × Predictor pair, every test written to the
test ledger:

- Welch's t-test and Welch's ANOVA always, never chosen by a pre-test; Games–Howell follow-ups;
  Type II sums of squares for unbalanced data; interactions not tested by default;
- the rank tests (Mann–Whitney, Wilcoxon, Kruskal–Wallis, Mood's median where outliers are
  present) by G8's rule, worded "differences in distribution", never "in medians";
- paired t where the data are paired; chi-square and Fisher's exact; one and two proportions;
  Levene, Brown–Forsythe and F for variances; correlation with its interval; F for two variances
  and chi-square for one written on SciPy's distributions;
- each result: estimate, effect size in business units then standardized, 95% interval, exact
  p, df and n; each assumption checked and whether it held; where it failed, which test ran
  instead ("variances differ, Levene p = …, so Welch's t"); where none hold, the claim greyed
  with its reason;
- per Target, the Predictors ranked by effect size in business units, Benjamini–Hochberg across
  them.

## Files

- `eda_helper/suite_tests.py`
- `tests/toolbox/test_suite_tests.py`
- `docs/guide/` one entry per row

## Implements

v1-06 (the grid, the tests, the functions and what must be written); v1-17 Accept B (Welch
always; rank tests' wording; Anderson–Darling shown, Ryan–Joiner dropped; Games–Howell; Type
II; no interactions by default) and Q81 (every pair, every test in the ledger, ranked by effect
size in business units, BH across them); v1-17 Q82 (Brown–Forsythe for the box plots' equal variances); v1-13 Q49 (what every claim carries), Q51 (a failed
assumption shown, a claim greyed, never dropped).

## Done when

- Tests hold each test against SciPy or statsmodels at the pinned floor and newest; the grid
  picks the right row for each Target and Predictor type; a failed assumption's note names the
  test that ran instead; every run test appears in the ledger entries; ranking is by effect size.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries and claim
  wording are what a user sees: the beginner reader reads them.

## Answer

Done, 2026-12-04. Tests were written first from "Done when", each statistic held to SciPy or
statsmodels or to a value worked by hand; 63 tests in `tests/toolbox/test_suite_tests.py`, one
skipped at the floor (SciPy's own Games-Howell, from 1.16).

- **`eda_helper/suite_tests.py`.** `GRID` names a pair's shape from its Target and Predictor
  kinds (`associations.kind_of`); `TESTS` holds 16 `TestRow`s (name, title, function, shapes,
  `runs_when`, role, statistic, tier, guide entry), every function `(Pair, seed) -> Outcome`.
  `pair_of` reads one pair, `outcomes_of` runs every row that fits, and `grid_of(columns,
  predictors_of, seed, unit_key=None)` returns a `StepResult`: a ranking table per Target, an
  Artifact per test, a Test ledger entry per test (one per Games-Howell pair, one "not tested"
  where a pair can't be), and one claim per pair.
- **G8.** Welch's t-test and Welch's ANOVA always run, never picked by a check of the spreads,
  with Mann-Whitney's or Kruskal-Wallis's test beside them (Mood's median too where a group has
  values beyond its outer fences, 3 times the IQR). The rank test is counted once with the main
  test: only the main test carries Benjamini-Hochberg's adjusted p across a Target's Predictors.
  Where the two disagree at 5% the claim says so; the ranking table has "tests agree". Paired
  rows (every Unit one row in each of two levels) run the paired t-test and Wilcoxon's in their
  place. Pearson's always has Spearman's beside it.
- **G7.** Effects in the Target's units first, then standardized, each with its 95% interval:
  the difference in means and Hedges' g; the difference in medians and the rank-biserial
  correlation; the largest Games-Howell gap and omega squared; epsilon squared; Cramér's V of
  Mood's table; the difference in shares and the odds ratio; the change across the Predictor's
  25th to 75th percentile (HC3) and Pearson's r; Spearman's rho; Cramér's V (13's).
- **Written by hand** on SciPy's distributions, as the floor lacks them: Games-Howell
  (`games_howell_table`, studentized range), Fisher's exact beyond 2 by 2 (10,000 tables drawn
  with the same margins, seeded, as R's simulated `fisher.test`; within 0.01 of R's 0.7827 on
  its job satisfaction table, and of a full enumeration of a 2-by-3 table), the F-test of two
  variances, the chi-square test of one standard deviation, and the two-way ANOVA (Type II by
  nested least squares, held to `anova_lm(typ=2)`, interaction only when asked). Welch's ANOVA
  is statsmodels' `anova_oneway`.
- **Assumptions** are checked and named in each outcome (Cochran's rule for means, expected
  counts of 5, groups of 5 for Kruskal-Wallis); a failed one's note names the test to read
  instead, and the claim carries it. A claim is greyed with its reason only where every test it
  rests on failed one (Welch's ANOVA and Kruskal-Wallis's); a pair that can't be tested says
  why. Brown-Forsythe's p is quoted beside each Welch test (Q82).
- **`STANDARD_TESTS`** (tier "named"): `one_proportion` (exact binomial) and `one_variance`.
  `two_way_anova` is a function, for the Run file's named Predictor pairs.
- **Ranking**: per Target, Predictors by the size of the effect in the Target's units, else the
  standardized one, with BH across them.
- **19 guide entries**, each "Source checked: no", citing NIST, Wikipedia, SciPy, statsmodels,
  R's and Minitab's pages.

## Comments

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, against this
ticket and `docs/agents/standards.md`, over the uncommitted work).

Standards, fixed:
- `outcomes_of`'s docstring said None; it returns an empty list.
- `_has_outliers` is now `_is_unpaired_with_outliers`; `_disagree` is `_is_disagreeing`;
  `_json_number` is `_json_value`, its docstring saying it passes other values through.
- `grid_of` builds the Artifact ids in one if/else.

Standards, answered:
- The in-units-else-standardized fallback is in two places (the ranking and the claim), each
  one line; kept plain.
- `levene` and `brown_forsythe` differ in `center=` only: two rows, each a two-line function,
  as ADR 0001's one-function-per-row wants.
- One file holds the tests, the grid's ranking, ledger entries and claims: ADR 0001's table
  file, as `suite_models.py` is.
- String shapes, roles and tiers: ADR 0001's tables use plain strings.
- `_set_groups` and friends fill a `Pair` as `pair_of` reads it; kept, private.
- `effect_sizes._is_small_or_skewed` and `_skew_of` are imported private; see "For other
  tickets".

Spec, answered:
- "Welch's t-test ... always" with "paired t where the data are paired": on paired rows the
  groups aren't independent, so Welch's would be wrong; the paired t-test and Wilcoxon's run
  in their place, and the guide says so.
- "Type II sums of squares; interactions not tested by default": `two_way_anova`, held to
  statsmodels. The grid runs one Predictor at a time; step 41 runs it on the Run file's named
  pairs.
- "variances differ, Levene p = ..., so Welch's t": Q82 and Accept B have Welch's always run,
  with Brown-Forsythe's p quoted: "Brown-Forsythe's test finds the groups' spreads likely differ
  (p = 0.003), so Welch's t-test, which allows for that, runs as it always does."
- "exact p" is the unrounded p (v1-13 Q49). Fisher's beyond 2 by 2 is drawn, and its note and
  guide entry say how many tables, which seed, and how near it is.
- Ranking across Predictors mixes no units: every in-units effect of a Target is in that
  Target's units. A category or ordered Target has none, so its Predictors rank by the
  standardized effect.

**Beginner reader** (2026-12-04, Opus, on the 19 entries, the claims and notes, and the
docstrings): `.scratch/eda-helper-v1-build/reports/26-beginner-reader.md`. Fixed:
- welch-t's policy sentence rewritten, and its false "greyed" line replaced.
- The claim now carries the main test's note where an assumption failed (tested).
- The comparison names its column ("weekend yes less no"), and the change across percentiles
  names the Predictor ("change from staff's 25th to its 75th percentile"; "change in the share
  of yes from ..." for a yes/no Target), each comparison before the effect it applies to.
- Test titles start their sentence with a capital ("The two-proportion z-test").
- Spearman's note no longer reads as a difference in distribution; its p-value's accuracy is
  said plainly.
- "lean" in Wilcoxon's, "finds" in the paired t-test's, Games-Howell's opening, "more rows than
  25 times", "the last two", "disagree", "the Benjamini-Hochberg adjustment across the Target's
  Predictors", Fisher's statistic "not its p-value", and the Monte Carlo accuracy.
- Overclaims: "finds the groups' spreads likely differ", "holds up well whatever the shape",
  the disagreement now "they ask different questions of the same rows, so read both".
- Six example numbers recomputed with SciPy; shares are written as shares ("0.041 is 4.1
  percentage points"), as the claims give them.

Left:
- The negative omega squared with "95% CI 0 to 0" is `effect_sizes.omega_squared` (ticket 11's):
  see "For the user".
- v1 and ADR references in docstrings, as every Toolbox file has them.
- p-values in scientific notation, bare numbers for dollars: how a Report formats numbers is
  ticket 45's.
- "W" for three statistics: each is its source's letter.

**For other tickets**

- **41 (explore's steps):** call `grid_of(columns, predictors_of, seed, unit_key=...)` and add
  its `StepResult`. Run `STANDARD_TESTS` (`one_proportion(values, standard)`,
  `one_variance(values, standard)`) and `two_way_anova(target, first, second,
  interaction=...)` only where the Run file names them, and give declared hypotheses Holm
  (11's `holm_adjusted`); the grid's family is "exploratory".
- **45 (the Report):** claims' sentences come from `_claim_of`; Artifacts `table:tests-ranked-
  <target>` and `test:<target>-<predictor>-<test>` hold the numbers to format (shares as
  points, units, p-values).
- **R5 row for the next ticket that owns `effect_sizes`:** make `_is_small_or_skewed` and
  `_skew_of` public; `suite_tests` imports them.
- **25/54 (the guide page):** 19 new entries; rebuild `guide.html`.
- **53:** 19 entries start at "Source checked: no".
- **54 (cost):** at 20,000 rows a Target over three Predictors takes about 11 s, most of it
  bootstrap intervals (Kruskal-Wallis's epsilon squared about 3.5 s, Mood's median's V about
  1.4 s, Games-Howell about 1.3 s through the studentized range).

**For the user**

- `effect_sizes.omega_squared` gives a negative estimate with a "0 to 0" interval when the
  levels' means barely differ (seen here: -0.0066). Ticket 11's owner should clip it at 0 or
  widen the interval to hold it; this ticket couldn't edit that file.

- Cleanup sweep, commit 0280d7a: `effect_sizes.omega_squared` clips its estimate at 0 (docstring, guide entry and a test say so); `is_small_or_skewed` and `skew_of` are public. The 0 to 0 interval is unchanged: it comes from the noncentral F, and an estimate of 0 sits inside it.

- **From build 41 (explore steps, `c89cb95`):**
  explore writes the named tests' Artifacts itself, since
  `suite_tests._outcome_data` reads a `Pair` and the grid's rows; a public
  `outcome_data_of(outcome)` would serve both.

- **From build 45 (explore Report, `fc08295`):**
  a claim's sentence writes a share as 0.139 where the Report's ranked
  line writes 13.94 percentage points, and three significant figures and a hyphen minus where
  the claim's Effect line writes four and a true minus.

- **Done in cleanup sweep 2 (`21b737f`):** `suite_tests.outcome_data_of` is public; explore keeps its own named-test data, whose shape differs. Build 45's number formats are not done.

- **Done in the fix wave (`600c6f8`):** a claim's sentence and its Effect line write numbers with `page.number_text`, a yes/no Target's share gap in percentage points.
