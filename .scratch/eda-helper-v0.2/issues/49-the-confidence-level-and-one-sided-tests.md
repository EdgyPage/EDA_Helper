# The confidence level, and one-sided tests

Type: grilling
Status: resolved
Release: 0.2
Blocked by: none

## Question

The user, 2026-12-05: "let's make sure the 95% confidence level, etc., is configurable to 99%/
90%, etc", and "one tailed and two tailed tests should be accomodated".

How is the level every interval and test is judged at set, and how does a declared hypothesis
say it is one-sided? Settle where the level is written and which values it takes; what follows
it (intervals, the p-value a claim is judged against, Holm's and Benjamini-Hochberg's levels, the
detectable difference, resample counts); how the Report and guide word it; which tests may be
one-sided and how a one-sided result is shown; and how this meets 33's conformal coverage
(`suite.coverage`), which is a different level.

Facts, 2026-12-05:
- The 95% level is hard-coded across ten Toolbox files: `suite_models.CONFIDENCE = 0.95`,
  `effects_models.INTERVAL_LEVEL = 0.95`, `effect_sizes.Z_975`, and literal 0.025 and 0.975
  quantiles in `intervals`, `associations`, `suite_tests`, `streamed_fits`, `graph_data` and
  `suite_transforms`; `suite_tests.DISAGREEMENT_LEVEL = 0.05`. "95%" appears about 290 times in
  the Toolbox, the guide and the Copilot files.
- Bootstraps draw `intervals.RESAMPLES = 2000`.
- Every test today is two-sided. A declared hypothesis is `target`, `predictors`, a free-text
  `claim` and `notes` (`run_file.HYPOTHESIS_KEYS`), with no direction.

Questions are in `.scratch/eda-helper-v0.2/round-9.md` (Q9 to Q14).

## Answer

Resolved 2026-12-05 by grilling, round 9's Q9 to Q14 (`round-9.md`), the user saying "all else as
you said": every recommendation is the decision.

- **Q9, where the level is written:** one setting per run, `objective.confidence: 0.95`, in the
  Objective, written before the run like a declared hypothesis. Any value from 0.80 to 0.999
  runs (0.90, 0.95 and 0.99 the usual ones); outside 0.80 to 0.999 it warns and runs; a value
  that isn't a number between 0 and 1 stops the check. In the code, one place reads it,
  `intervals.confidence_of(run_file)`, and every interval function takes the level as an
  argument, so the hard-coded 0.025, 0.975, `Z_975`, `CONFIDENCE` and `INTERVAL_LEVEL` all go.
- **Q10, what follows the level:** everything judged, so an interval and its test never
  disagree: every interval (the Unit-resampled and bootstrap ones included); the p-value a claim
  is judged against, 1 minus the level (0.05 at 95%, 0.01 at 99%), so "its interval leaves out 0"
  and "p below that" stay the same statement; Holm's family-wise error and Benjamini-Hochberg's
  false discovery rate, both 1 minus the level; the detectable difference (36, 0.4), read at the
  claim's own level; and the Confirmation part's checks. Left alone: 33's conformal coverage
  (`suite.coverage`), a different question, and the sample sizes, seeds and the Split.
- **Q11, resamples at a high level:** the count follows the level so each end of an interval
  rests on at least 25 resamples: 2,000 up to 97.5%, 5,000 at 99%, 25,000 at 99.9%. The Run
  plan's estimate counts the extra resamples, and the Report states the count.
- **Q12, the wording:** every "95% interval" in a Report is written from the level ("90%
  interval", "99% interval"). The guide and the Copilot files say "the run's confidence level,
  95% unless the Objective sets another". The Report's opening states the level once, beside the
  Split: "Every interval here is a 99% interval; a claim is judged at 1%." `wording.py` gains one
  function that writes the level, and the one-function table gains its row.
- **Q13, which tests may be one-sided:** declared hypotheses only; every exploratory test stays
  two-sided, since a direction chosen after seeing the data halves the p-value for free. A
  declared hypothesis gains an optional `direction`: "two-sided" (the default), "greater" or
  "less", naming which way the Predictor moves the Target ("greater": the first level's mean is
  higher, or the slope is above 0). It runs on every test with a one-sided form: t-tests and
  Welch's, proportions, Mann-Whitney, the correlation tests and a single coefficient. A test with
  no one-sided form (ANOVA, chi-square, Kruskal-Wallis, a Predictor of many levels) warns that
  the hypothesis is tested two-sided and says why.
- **Q14, how a one-sided result is shown:** with a one-sided interval at the run's level:
  "order_value is at least $9.50 higher at the south site (95% lower bound, one-sided as
  declared; n = 1,200)". Its p-value is the one-sided one, judged at 1 minus the level, inside
  Holm's adjustment with the other declared hypotheses. If the estimate goes the other way, the
  claim says so plainly ("the difference went the other way from the one declared: $4 lower"),
  never "not detected" alone. The Test ledger's row names the direction. Guide entries: one for
  the confidence level, and one for one- and two-sided tests.
