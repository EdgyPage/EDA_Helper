# Rote features in explore's models step

Type: task
Status: resolved
Blocked by: 05, 07, 08, 09, G1, G2, G5

## What to build

The catalog (07, 08, 09) at work in explore: the features a person no longer codes by hand.

- **On by default** (D27 Q1): date parts, missing indicators, missing as its own level,
  frequency encoding and a group's count, made after the Split on Training rows (G1) and joined
  to each model's Predictors.
- **Proposed by a check** (D27 Q1 to Q6): clipping, quantile bins, splines, threshold
  indicators, length and prefix, group aggregates, and target encoding past 50 levels, each a
  Proposal in the models step's Decision with its evidence; what the search does with them is
  G5's (38 wires it).
- **Named** (D27 Q2, Q7, G2): days between two dates, holidays, lags and rolling windows.
- **Lineage**: each made feature's entry names the step, its fitted values and its leakage
  rule.
- **The Report** names the features each model used; every n counts real rows.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`, `eda_helper/suite_models.py`
  (the design reads the made features)
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_suite_models.py`

## Implements

D27 Q1 to Q7; D01 Q34.

## Done when

- On the example, the default features are in each model's design and in Lineage, and the
  proposed ones are Proposals with evidence.
- A level seen only in Validation leaves every fitted value unchanged.
- Scaling along columns; memory flat as columns double.
- `--full` (a whole Workflow's run). The Proposals and Report sentences: the beginner reader
  reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: the Explore read and models steps use disk-backed synthetic Clean data with
  known Split parts. The tests cover default features in the OLS design and Lineage, a
  Validation-only level that leaves the fit unchanged, named date and history features,
  clipping and group Proposals with evidence, a paired Validation bin choice and an unbinned
  winner, and the Training level threshold and Split Unit identity for target encoding.
  The example Workflow's written Report checks each fitted model's group count and Lineage
  link. The `rote-models-5d8a6f9` width workload measures the models step at 2 and 4 numeric
  Predictors with 416 rows per part, four rows per Unit and `suite.only` set to OLS. On the
  baseline without the catalog wired in, the width check reported 0.97 times the runtime
  and passed the 1.5 times traced peak limit. The focused pre-implementation Explore cases
  are red at the missing behavior. The test-only diff is frozen as `v03-tests-phase.diff`
  in the worktree's pytest cache.

- Explore adds Training counts, missing indicators, ordered codes and
  calendar parts to the offered design. Calendar inputs come from configured Split and
  date-valued Period roles, or a named pair. Raw dates still cannot be offered as
  Predictors. The existing after-outcome check screens calendar inputs when the outcome
  time is supplied. Named history reuses the original forward cuts, and legacy forward
  datasets need separate date ranges or a new Prepare export. The Report links the
  generated names to Lineage and cites the saved settings and feature checks.
- The numeric check fits one explanatory model on the offered, default and named terms
  and compares one additional shape at a time on the same Validation rows. It tries
  supported counts 2, 3, 4, 6 and 8, with no default count. It retains the smallest count
  among improved fits tied with the leading candidate's score interval. A numeric
  improvement at floating-point roundoff is treated as a tie. Splines need a positive
  paired improvement interval. The checked terms enter the fitted design after a Decision
  accepts them. The ordered-category check offers the middle observed Training level as a
  threshold. The prefix check offers one character where Training has several repeated
  prefixes at that length.
- Prepare atomically saves the Split's exact row-aligned
  integer Unit codes in the Clean dataset's internal `.split-units.npy` file. It records
  forward cut dates in the Clean profile. Unit codes stay out of the column index, CSV,
  Lineage and Data packet. For older datasets that kept copies, Explore can recover the
  codes from a matching Prepare run's complete typed cache. When that cache is unavailable,
  Explore warns that target encoding needs an export with saved Units. Appended tests
  cover shared, missing and unnamed Unit keys, old and new Clean datasets, malformed
  alignment, and replay of the saved category means and unseen-level fallback.
- Catalog additions can be constant or repeat an existing
  term. The sample and streamed explanatory fits share a Training rank check that keeps
  the supplied terms and uses independent generated terms. The fit retains the generated
  names and reports where separate coefficients and intervals could not be estimated.
  The targeted OLS and Logit tests hold fitted results and inference on identifiable
  terms to those of the original fit and still require a refusal for supplied aliases.
- The authorized bridge to ticket 44 in `predictions.py` reconstructs pointwise catalog
  terms from the models step's saved settings and the existing Prepare replay. The
  established table and reason columns are used. Raw-file prediction requiring group
  ranks or earlier rows gives a refusal that names the missing reference data. Ticket 44
  owns new prediction-table behavior and replay requiring reference rows or history.
  The saved target encoding map is for new Units. Raw prediction for a Unit previously
  seen in Training needs the Unit exclusion implemented for aligned Clean rows.
- Thirty existing prediction cases passed, including numerical parity
  on actual Raw Validation rows for OLS and Logit. The 13-case targeted `--full` run
  passed. The frozen width check measured 1.57 times the runtime. A separate replay of
  its traced allocations measured 1,157,932 bytes at two and 1,053,056 bytes at four
  Predictors, with the prepared synthetic inputs outside the trace. Each part holds 416
  rows, with four rows per Unit and `suite.only` set to OLS. The original frozen diff
  still applies in reverse and its recorded SHA-256 is unchanged.
- A separate growth check held one numeric Predictor and the same OLS settings. At 416
  rows per part, two and four bin candidates used 915,023 and 931,890 traced bytes.
  With four candidates, doubling the rows per part to 832 took 1.48 times the
  elapsed time and 947,318 traced bytes. The varied candidate counts took 0.286 and
  0.215 seconds under shared load. That timing difference does not establish a speedup.
  The comparison retains one active candidate design and saves only its scores,
  settings and interval before fitting the next.
- The final ordinary combined gate for model, storage, standards, row-loop, offline and
  registry checks passed. A separate regression confirmed that a legacy kept-copy
  dataset can recover its exact Units from the matching Prepare cache and has no recovered
  codes without that provenance.
- The normal runner gives a step only its declared Run file keys. Explore's models step
  now declares the Grouping, Period and outcome-time roles the catalog reads. The
  regenerated Workflow overview agrees with these declarations. The runner scope and
  Checkpoint test changes each role and checks the models, Segments and Confirmation
  fingerprints.
- The held-out level regression puts Validation first in the physical column order and
  changes its category. It holds the Training reference levels and each fitted coefficient
  equal. The nine-case feature and nominal-order rerun passed, with width taking 1.74 times
  the runtime and passing its peak bound.
- The normal Prepare-to-Explore Example passed the written Report honesty check and the
  frozen check that each fitted model of order value links the group count to Lineage.
  The focused `--full` run took 579.17 seconds. The Workflow and notebook guards, the
  three-role runner and Checkpoint test, Ruff and the diff whitespace check also passed.

### Review fixes

- A Target's accepted Run-plan exclusion now applies to the sources of default and named
  catalog features, their Proposals and Lineage. The regression uses configured Grouping,
  date-pair and history requests. Named non-offered transforms resolve their Raw columns
  from Lineage before the model step records the derived Predictor.
- Archived Split Proposals supply the original Unit role. Older Prepare records reuse the
  same qualifying Decisions as Prepare, including changes. If the role or canonical codes
  cannot be recovered, target encoding is unavailable. Bin feasibility separately requires
  the original key to be present on a Training row where one was supplied. A regression
  holds the canonical Units while removing support for the candidate bins.
- Numeric Grouping columns are supported as declared in the Run plan. Exact level/value
  vectors live in the models profile. The feature table summarizes the settings, and the
  Report and Lineage open the exact artifact. A shared decoder reads the earlier records
  and the current vectors, keeping a known missing value distinct from an unseen level.
- HC3 keeps the supplied-design singleton refusal, including when every generated term
  aliases a supplied term and when an independent generated term is retained. The generated
  singleton case still gives predictions with inference marked unavailable.
- A separate measurement ran the models step with 1,600 rows per Split part, four rows per
  Unit, one number and one categorical Predictor, and `suite.only = ["gradient_boosting"]`
  with eight iterations. It accepted the categorical Predictor's target encoding and kept
  each requested Grouping column's default count. The category and each numeric Grouping
  column had the indicated number of distinct Training levels. Data and source caches were
  allocated before tracing. The last column measures just the compact JSON feature settings,
  separately from the Python allocation trace.

  | Levels | Grouping columns | Seconds while tracing | Peak bytes | Bytes live on return | Peak minus live bytes | Settings JSON bytes |
  |---:|---:|---:|---:|---:|---:|---:|
  | 350 | 2 | 0.704 | 1,612,510 | 358,709 | 1,253,801 | 16,898 |
  | 1,300 | 2 | 0.651 | 1,831,322 | 591,197 | 1,240,125 | 65,157 |
  | 1,300 | 4 | 0.746 | 2,077,894 | 707,888 | 1,370,006 | 86,493 |

  Peak minus live bytes is the observed difference from the returned result, not a
  standalone allocation peak. The two grouping widths at 1,300 levels had a 1.13 times peak
  ratio. The relative times include tracing and shared load.
- Targeted replay, feasibility and HC3 tests passed. The latest focused width run took
  1.82 times the runtime and passed its traced peak bound. Three Raw prediction parity
  and uncertainty cases passed after the compact replay change. The ordinary feature,
  storage and streamed-fit run passed 107 cases and skipped two Windows symlink cases.
- The generated Dashboard matches the generator after the workflow read declarations
  changed. Its only generated change is the addition of `effects` to Explore's read
  sections, for the outcome-time role.
- The full Example run passed Report honesty and the `site_count` direct Lineage
  links, and initially wrote 5,371,001 bytes. The shared table writer now applies
  numeric alignment at the table level when the actual cell markup saves at least
  128 bytes. It keeps every cell, header, text alignment and link. The Model card
  explains empty intervals. The Example has finite Logit intervals on the retained
  estimable terms and empty intervals for the aliased generated terms.
- Explore's normal runner rebuilt the Example Report from its completed Checkpoints.
  The same rebuilt file passed honesty, direct feature links, the 5 MiB limit, packet
  links, the chart contract, the closed-form formula and interval check, the transform
  parameter check and true-minus formatting. It is 5,094,369 bytes. Rendering those
  same inputs with ordinary cell markup produced 5,371,456 bytes, so the writer saved
  277,087 bytes across 165 tables. The shared table writer and its mixed-cell regression
  can go in their own commit in Finish.

### Beginner reader

- [Reader report](../reports/15-beginner-reader.md). The Workflow overview names the default,
  requested and approved features and where to find each fitted setting. The quantile-bin
  Proposal names the Validation ranking measures, explains the shared rows and whole-Unit
  intervals, and treats numerical roundoff as a tie on number Targets. The target-encoding
  Proposal and Guide identify which rows its support range covers. The Guide describes the
  current plain fit. The Model card explains the zero placeholder for a generated term named
  in a fit warning. Public prediction help describes saved refits, new Units and features
  that need reference rows.
- Finish rebuilt the normal Example Report from all nine Checkpoints. The same file passed
  all eight Report checks listed above and showed the new Model card wording. It measured
  5,095,426 bytes, leaving 147,454 bytes below the 5 MiB cap. Ordinary cell markup would
  have taken 5,372,513 bytes for the same content. The original frozen tests still apply in
  reverse and their recorded SHA-256 matches. The focused `--full` run passed all 22 Rote
  cases, including the width growth and traced peak checks.

### Ordinary-suite findings

- The first completed ordinary suite reported 6,407 passed, three skipped and ten failures.
  The record check now names the optional Split Unit codes. Two text joins follow the
  existing steps and Report rule. The pruning check still holds the original Predictor order
  and exclusions, and checks that additions derived from pruned sources stay out of the fit.
- Legacy Derived sets without Raw Lineage remain available as supplied Predictors. A catalog
  addition requires traceable sources, so the models step leaves that addition out and gives
  the reason. With saved Derived Lineage, the new feature follows the actual Raw columns. The
  targeted regression checks the feature, warning, supplied Predictor and Training row count.
  Both the original legacy Derived-only Workflow and a matching Workflow with recorded
  `order_date` provenance passed their Validation and Confirmation Segment checks.
- Group deviations and ranks now evaluate the model's accepted fill against the same observed
  Training values used to fit the reference. Pointwise numeric features use the saved fill
  before their transformation, and the original missing indicator still marks the row. The
  unchanged accepted-fill checks measure 16,212 complete Training rows before the fill and
  20,401 after it. The written Example with a named fill passes the original Report honesty,
  sample-count, fill Lineage and wording checks at 5,121,000 bytes.
- The final focused `--full` check passed 44 Rote and group feature cases, including the
  Predictor-width and group scaling checks. The focused wording, record, Lineage and
  saved-feature replay check passed 57 cases. The same Checkpoint-backed Example passed
  all 59 checked Report cases that take only the original Example fixture.
- Each of the ten ordinary-suite failures passed its targeted recheck. The combined
  Stage 3 gate checks the integrated dev tree.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Compare an additional numeric shape with its original model on matched Validation rows | `suite_models.feature_validation_of` and `suite_models.compare_feature_on_validation` |
| Select independent generated terms for an explanatory model | `streamed_fits.independent_generated_terms` |
| Replay a saved pointwise feature on row-aligned source columns | `steps_explore._pointwise_feature_columns` |

### For CHANGES.md

- Explore adds Training-fitted catalog features, shows check-backed Proposals, and links
  each fitted model's feature names to their settings and Lineage.
