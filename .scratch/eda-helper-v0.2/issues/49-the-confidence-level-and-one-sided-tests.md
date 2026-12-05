# The confidence level, and one-sided tests

Type: grilling
Status: open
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
