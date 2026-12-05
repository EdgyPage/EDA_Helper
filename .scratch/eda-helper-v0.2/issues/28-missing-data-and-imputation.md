# Missing data and imputation

Type: grilling
Status: resolved
Release: 0.2
Blocked by: 06, 23

## Question

v1 fits on complete rows only and imputes nothing. How does 0.2 treat missing values? Settle the missingness profile (per column, the patterns across columns, and whether being missing relates to the Target, which is a finding in itself), the imputation options (median or mode, a missing indicator beside the filled value, iterative imputation through scikit-learn), that each is fitted inside Training's folds and kept only where it beats dropping rows on Validation (a variant in the guided search), how the Report counts imputed values (never as observed), and how Lineage and the Model card record them.

## Answer

Resolved 2026-12-05 by grilling. Round 4 (`.scratch/eda-helper-v0.2/round-4.md`), 2026-12-05: the user took every recommendation ("all else as you said").

### Q13 - 0.2's default, before 23's search exists

(a) and (c), and missing as its own level for every category Predictor by default, since it
is cheap and hides nothing.
- A number Predictor is filled only when named.
- When complete rows would drop more than 10% of the Training part, explore proposes the median
  fill with its indicator for the columns that cause the loss, ranked by rows each one costs.
- In 0.3, 23's search adds keeping a fill only where it beats dropping rows on Validation.

### Q14 - Where fills are set, and in which steps they apply

`columns.fills: {"price": "median", "region": "missing_level"}` in an Analysis Run file,
never in prepare. A fill is fitted after the Split on Training rows only, so the Clean dataset
stays as measured. Fills apply only to model fitting and prediction:
- the test grid, effect sizes, distributions and collinearity read observed values only;
- the effects models stay on complete rows in 0.2, with their dropped count stated, since
  filling a confounder can bias an effect.

A fill change reruns from the models step.

### Q15 - How the Report counts filled values, and what records them

- **The Report:** every n a model's score states reads "n = 196,400 rows (8,210 with a filled
  value)". A filled value is never counted as observed.
- **Lineage:** each filled Predictor gets an entry: "filled with the Training median 12.4 where
  missing (34,100 rows); price_was_missing marks them".
- **The Model card:** it holds the fill value and the indicator, and `predict` replays them.
  New rows missing a value get "price missing, filled with 12.4" in `uncertain_because`.

### Q16 - The missingness profile, and whether missing relates to the Target

- **In prepare:** the column table already counts each column's missing values. Add the 10 most
  common patterns of columns missing together, with row counts.
- **In explore, for each Predictor with 1% missing or more:** the Target's difference between
  rows where it is missing and rows where it isn't, with a Unit-resampled interval. That's a
  mean difference for a number Target and a difference in rate for a yes/no Target. It goes in
  the Test ledger and counts in the run's multiple-testing family.
- **The Report's sentence:** "Rows missing price are late 4.1 points more often (2.8 to 5.3)",
  worded as a finding about the data, never as cause.
- Little's MCAR test is out: none of the five libraries has it, and at a million rows it
  rejects every time.

### Q17 - Iterative imputation

(b). scikit-learn marks `IterativeImputer` experimental at the floor version (it needs an
`enable_iterative_imputer` import), and it costs one regression per column per round: about
10 rounds × 40 columns on the sample. So it isn't in 0.2. In 0.3 it is a variant the
overnight sweep may try on the 200,000-row sample, under 23's guardrails. `KNNImputer` is out,
since its cost grows with rows × rows kept.

## Comments

- 2026-12-05, from ticket 27's Answer (the user): "give options for data replacement eg mean,
  median, mode for numbers and NA/missing for string categories". So the fills a person may
  choose per column are settled: the mean, the median or the mode for a number, and missing as
  its own level for a category, each beside a missing indicator and fitted on Training rows
  only. This ticket still settles the default fill, iterative imputation, keeping a fill only
  where it beats dropping rows, the missingness profile, and how the Report, Lineage and the
  Model card count filled values.
