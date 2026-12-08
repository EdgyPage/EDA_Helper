# Category encodings

Type: task
Status: resolved
Blocked by: 01, 02, G1

## What to build

The catalog's category, ordered and identifier features, in `encodings.py`.

- **Frequency encoding** always (D27 Q4), counted on Training rows.
- **Target encoding** leaves out the row's entire Unit, as approved below. Use only eligible
  Training Targets, keep all other Training Units available, and report distinct Unit support
  and how often an encoding falls back. The Proposal thresholds are unchanged: past 50 levels
  for every model (D27 Q4, D23 Q20), and from 10 levels for kNN, naive Bayes and the linear SVM
  inside the search (D23 Q20, D25 Q2's stage 4).
- **Ordered categories** (D27 Q4): integer codes; threshold indicators by proposal.
- **Identifiers and text-like columns** (D27 Q5): length and prefix, by proposal only; an
  identifier itself is never a Predictor.
- One-hot encoding up to 50 levels with rare levels pooled, and missing as its own level, stay
  as v1 and 0.2 make them: read, not copied.

## Files

- `eda_helper/encodings.py`
- `tests/toolbox/test_encodings.py` (new)
- `docs/guide/`: new entries for frequency encoding, target encoding, ordered codes and
  threshold indicators, and identifier length and prefix

## Implements

D27 Q4, Q5; D24 (target encoding, amended by the decision below); D23 Q20.

## Done when

- A row's target encoding never reads its own Unit's Target (a planted Unit with one extreme
  value). This holds whether the Unit occurs in one part or across parts, or has several
  category levels. A held-out Target never changes an encoding.
- The encoder exposes distinct outside Unit counts and fallback evidence for the model wiring
  to use. A level without outside support falls back to the mean across the other eligible
  Training Units. With none available, its encoding is missing.
- Frequency counts come from Training rows only.
- Scaling along rows and along levels; memory flat as levels double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- The user approved reusing up to five Unit-grouped folds on 2026-12-07. Training sets with
  fewer than five distinct Units would have used fewer folds. The later decision below
  replaces that fold policy.

- **Decision, 2026-12-07:** use leave-one-Unit-out target encoding with support and fallback
  evidence. This replaces the up-to-five-fold policy for target encoding. Compute eligible
  Training totals by level and by observed Unit and level pair. Exclude an existing Unit
  from its own level's totals, and from the overall Training mean when falling back. A new
  Unit can use all eligible Training. Keep the existing fit sample policy. Coverage-aware
  sampling remains a separate experiment.

### Synthetic comparison requested while the ticket is held

Five seeds each for balanced levels and a sparse tail. Each run used 2,400 Training Units,
800 Validation Units and 800 independent synthetic audit Units, four rows per Unit, with one
category and stratum per Unit. The same linear model and numeric and frequency Predictors were
used throughout. The fold comparison picked from 2, 3 and 5 by Validation median absolute
error and scored the selected fit on the separate audit rows. Confirmation data from a real run
were not opened. The leave-one-Unit-out check perturbed the Unit's own Target and held-out
Targets and verified that the Unit's Training encoding stayed the same.

| Audit median absolute error | Balanced levels | Sparse tail |
| --- | ---: | ---: |
| Frequency and numeric Predictors without target encoding | 1.619 | 1.400 |
| Fixed five Unit-grouped folds | 0.920 | 0.892 |
| Fold count picked on Validation | 0.920 | 0.892 |
| Leave one Unit out | 0.918 | 0.889 |

The typical share of Training rows with no remaining category support in the sparse fixture
was 0.58% with five folds, 0.75% with the selected fold count and 0.38% when leaving out one
Unit. Selection tried three encoding/model fits. Leaving out a Unit used aggregated totals
and one model fit. A general implementation needs totals for observed Unit and level pairs as
well as for levels, since one Unit can contain several levels.

The cap trial used the same full-Training encoding totals and fitted on 320 whole Units.
In the sparse fixture, quota-based coverage sampling represented 93 categories and 208
category-by-stratum combinations, versus 41 and 73 for the uniform Unit sample. Median audit
error rose from 0.893 to 0.953. Reweighting the coverage sample by its inverse inclusion
probabilities brought it to 0.910. With balanced levels, uniform and coverage sampling gave
0.923 and 0.920. Coverage, proportional representation and model score are separate checks.
Uniform Unit sampling was a comparison policy for this experiment. The existing capped
Toolbox fit uses seeded uniform rows.

Local synthetic evidence: `v03-08-encoding-experiment.py` and
`v03-08-encoding-experiment.json` in the pytest cache. JSON SHA-256
`8a9c2d9ef7d0b43bd280cd9279087598bd6f52343d764adeb098d544150a16b6`.
The user selected leave-one-Unit-out encoding after reviewing these results.

A separate exact-rational reference checked every scored row in 20 synthetic cases with
40 rows per case, overlapping Units, mixed signs and binary exponents from -1,000 through
999. The 800 numerically defined means matched the reference after conversion to float.
The comparison also checked the distinct support and fallback flag on every row.

- Tests phase: `tests/toolbox/test_encodings.py` covers Training-only counts, target encoding with 2 and 8 Units, held-out Target isolation, model thresholds, ordered codes and proposed features at the encoding seams. The existing one-hot preparation regression passes. The 15 new cases fail on missing encoding functions. Grouped target encoding scales at 250,000 and 500,000 rows and at 2,048 and 4,096 levels, using 1,024 Units and checking peak at the two level counts.
- Leave-one-Unit-out tests amendment: the new numeric example replaces the five-fold count
  assertion and keeps the reversed-row-order check. The evidence tests cover Units spanning
  levels and Split parts, held-out Target poisoning, distinct eligible level support, fallback
  means and a missing result when no eligible outside Unit remains. The evidence function
  returns `values`, `support` and `used_fallback` together. A missing value has no fallback.
  The evidence scaling workload replaces the 1,024-Unit fixture with 8,192 Units and eight
  observed levels per Unit, of which 6,144 Units and 49,152 Unit-level pairs are in Training.
  It keeps the 250,000 and 500,000 row sizes and 2,048 and 4,096 level sizes, including the
  flat-peak check. The existing one-Unit-per-row time check remains. The amended test-only
  diff is frozen in `v03-tests-phase-loo.diff` in the worktree's pytest cache.
  With `-m pytest tests/toolbox/test_encodings.py --full -n 0 -q --tb=short -p no:cacheprovider`
  the prototype passes 18 tests and fails five. Two of six rows differ from the exact
  leave-one-Unit-out means, and four checks lack the new evidence function.
- Leave-one-Unit-out implementation: one compact code per observed Unit and level pair.
  Distinct outside support and row counts come from eligible Training counts. Forward and
  reverse sums leave the scored Unit out of the arithmetic for both level and fallback means.
  A separate regression changed a finite Target to `1e30`. Subtracting the Unit's floating-point
  sum from the total gave four zeros. The outside-only sums give the expected two level and two
  fallback means. Sums still use floating-point arithmetic on the included Targets.
  The numeric Target signal can be a 0/1 indicator to obtain a class share.
- Leave-one-Unit-out performance evidence:
  `-m pytest tests/toolbox/test_encodings.py --full -n 0 -rP -p no:cacheprovider` passed all
  24 tests. At 2,048 levels, doubling 250,000 rows to 500,000 took 1.93× as long. At 250,000
  rows, doubling 2,048 levels to 4,096 took 1.04× as long. These workloads hold 8,192 Units
  and 65,536 observed pairs, with 6,144 Units and 49,152 observed pairs in Training. Traced
  allocation peaks at the two level counts were 17.625 and 17.658 MiB (1.002×, bound 1.5×).
  At 500,000 rows and 2,048 levels, doubling 250,000 Units to 500,000 took 1.03× as long.
  The time bound for each doubling was 2.5×. The Unit and level pair storage grows with
  observed pairs rather than with the product of Unit and level counts.
- Spec review fix: a finite outside mean can survive a sum that overflows. A retry sums exact
  integer digits in binary bands, then divides the normalized result before restoring its
  scale. The band width comes from the row count. Only outside totals can trigger the retry
  for a row, and each band leaves out the scored Unit. The regressions exercise level and
  fallback means of `1e308` and keep outside support and fallback flags intact.
- Standards review fix: the same retry handles severe cancellation. The case
  `[1e16, 1, -1e16]` produced zero before the fix. It now gives `1/3` in both tested row
  orders, with the contributing rows in separate Units or the same Unit. Another case
  recovers a tiny residual after `1e308` and `-1e308` cancel, with level and fallback results
  unchanged when the scored Unit's Targets or eligibility change. Well-conditioned sums
  keep the ordinary path and can still differ in the last digits when rows are reordered.
  The retry also rounds when combining bands and dividing, so it does not promise correctly
  rounded means across all finite inputs.
- Guide and handoff review fixes: the guide describes a mean for an event coded 1 when it
  occurs and 0 when it does not. The 38 handoff states the two threshold boundaries below.
- Review-fix checks: `-m pytest tests/toolbox/test_encodings.py tests/repo/test_row_loops.py
  tests/repo/test_toolbox_registry.py tests/repo/test_no_planning_references.py --full -n 0
  -rP -p no:cacheprovider` passed all 184 tests. The unchanged scaling tests measured
  row, level and Unit time growth of 1.41×, 0.93× and 0.90×, and passed the flat-peak check.
  On the same sparse-pair workload with continuous uniform positive or centered normal
  Targets (seed 8), patched means matched prior ordinary arithmetic exactly at each size.
  The patched-to-prior elapsed ratios ranged from 0.74× to 1.07× across those six runs
  using the shared fastest-run timing method. With all Targets at `1e308` to force the
  retry, doubling rows took 2.15× as long and doubling levels took 1.03× as long. Traced
  allocation peaks were 25.102 and 25.184 MiB across the level counts. Each band reuses
  one weight buffer, and no array has both a band and a pair axis.
- Wiring for 15 and 38: pass category values before rare-level pooling, plus the aligned Training mask and canonical Unit codes that Split used for row placement. The Split builds these codes internally from Unit keys and kept-duplicate groups. Its current public result does not expose the codes, so expose or reuse that same result when wiring. Keep the Split's equivalence for kept copies where the Unit key is missing or no Unit key is named. Row IDs in those cases would separate copies and let one copy's Target train another copy's encoding. Require an integration test in 15/38 for kept copies with a shared Unit key, with missing Unit keys and with no Unit key. In each case, changing the Target on one copy must leave every encoding for its Unit unchanged.
- Wiring for 15 and 38: use the Training level count for the threshold. Keep the existing one-hot path for pooled levels and missing values. Ordered codes mark missing as `-1`. Threshold indicators and identifier features preserve missing values. The caller owns the Proposals, the numeric signals for multiclass Targets and the candidate settings. Persist the full-Training category-to-mean mapping for each fitted Target signal, including the missing-category level when fitted, and the overall Training Target mean as the unknown-level fallback. Require a replay test that reloads the fitted mapping and fallback, then scores a known, missing and unseen level on new Units without refitting.
- Threshold handoff for 38: offer target encoding above 50 Training levels for every model.
  Within guided search, kNN, naive Bayes and linear SVM may also try it from 10 Training
  levels inclusive. Every other model in guided search keeps the above-50 threshold.
- [Beginner reader report](../reports/08-beginner-reader.md). The wording fixes use the delivery
  example to explain which Training rows contribute, define the threshold and evidence fields,
  gloss the plain fit and identify the prefix's string result. All six guide entries describe
  model use as planned during this module stage. After 15 and 38 wire the catalog, 48 can
  describe the integrated behavior when it regenerates the guide.
- Suite fix: made the evidence record keyword-only and wrapped three overlong lines.
  `-m ruff check --no-cache` passed repo-wide.
  `-m pytest tests/repo/test_standard.py tests/repo/test_one_way.py
  tests/toolbox/test_encodings.py --full -n 0 -q --tb=short -p no:cacheprovider` passed all
  71 focused tests, including 28 encoding tests with their scaling checks.
- Finish check: `-m pytest -p no:cacheprovider` passed with 5,533 tests and one
  SciPy-version skip.

### Rows for the one-function table

| Task | The one function |
|---|---|
| A category level's Training count at each row | `encodings.frequency_encoding_of` |
| Whether a model tries target encoding at a given level count | `encodings.uses_target_encoding` |
| A category level's Training Target mean at each row, outside that row's Unit | `encodings.target_encoding_of` |
| Those means together with distinct outside Unit support and fallback use | `encodings.target_encoding_evidence_of` |
| A decided category order as integer codes, or as an indicator at or above a threshold | `encodings.ordered_codes_of`, `encodings.threshold_indicator_of` |
| The character count or the first characters of an identifier or text value | `encodings.identifier_length_of`, `encodings.identifier_prefix_of` |

### For CHANGES.md

- Explore's category catalog adds Training frequencies, leave-one-Unit-out target encoding,
  ordered codes and proposed threshold, length and prefix Predictors.
