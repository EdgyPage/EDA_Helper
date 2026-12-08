# Conformal prediction intervals

Type: task
Status: resolved
Blocked by: 01, 02, G10, G11

## What to build

D33 Q16 to Q18's methods, in `conformal.py`: an honest prediction interval for every model.

- **Calibrated on the Validation part's errors** (Q16).
- **A number Target** (Q17): the prediction plus or minus the coverage quantile of Validation's
  absolute errors; a skewed Target uses CQR as G11 settles, so the interval can be lopsided.
- **A class Target** (Q17): a prediction set holding every class whose chance is at least the
  threshold found on Validation for the coverage.
- **Mondrian by Grouping column** (Q17): one quantile per level with at least 500 Validation
  rows; smaller levels use the pooled quantile and say so; a row with levels in several
  Grouping columns as G10 settles.
- **The level** is `suite.coverage` (0.9 by default), not the confidence level (D49 left
  conformal coverage alone).
- **The coverage check** (Q18), for 35 to run on Confirmation: the coverage achieved per
  Segment with its interval, "covered 88.7% (88.3 to 89.1) against 90% promised"; a warning for
  any Segment under the promise by more than its interval allows; with a time-blocked Split,
  the warning says the data may have drifted (D31).
- **A level never seen** gets the pooled interval and an `uncertain_because` reason (Q18).

## Files

- `eda_helper/conformal.py`
- `tests/toolbox/test_conformal.py` (new)
- `docs/guide/`: new entries for conformal prediction intervals (with CQR and Mondrian) and
  prediction sets

## Implements

D33 Q16, Q17, Q18; G10, G11.

## Done when

- On synthetic data with known noise, intervals cover about 90% of fresh rows, and a skewed
  Target's are lopsided.
- A level with fewer than 500 Validation rows takes the pooled quantile and says so.
- Scaling along rows and along levels; memory flat as levels double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

### Independent review and verification

- **Standards.** The CQR fits reuse the existing Training sample and quantile model design.
  Review added a width-adjusted Training sample with a 128 MiB working estimate and a
  refusal when that allowance cannot fit enough rows. Replay bounds the two temporary
  design arrays with a 32 MiB working estimate and preserves row order. Grouping lookup
  normalizes missing values across dtypes. The tests exercise both design allowances and
  distinguish a previously observed missing level from an unseen level.
- **Spec.** Each entry point accepts finite coverage shares strictly between 0 and 1.
  The Run file retains its warnings outside the recommended range. Confirmation uses an
  exact binomial interval when each row is its own Unit. For clustered rows it resamples
  whole Units and reports the observed share alone for fewer than 10 distinct Units or a
  zero-width resampled interval. Signed CQR calibration can return an empty interval, shown
  by a lower end above the upper end. The frozen tests and their helpers match the
  tests-phase patch. Added cases cover the review findings.
- **Scoped checks.** The serial full run passed 28 conformal cases. The focused Guide,
  registry, row loop, one-way, standards, planning wording, offline, code audit and
  scaling-mark checks passed 840 cases.
- **Performance reproduction.** Run `.venv/Scripts/python -B -m pytest --full -n 0 -rP
  tests/toolbox/test_conformal.py`. The Mondrian calibration-and-replay test grew 2.22×
  from 250,000 to 500,000 rows at 40 levels. At 250,000 rows it grew 0.96× from 40 to
  80 levels, with traced peaks of 17.659 and 17.655 MiB.
- **Confirmation growth.** On 250,000 pooled rows, 10 and 20 overlapping Segments each
  hold 125,000 rows and 80 Units. The workload increases from 1.50 to 2.75 million row
  memberships and from 1.76 to 3.36 million Unit draws across 2,000 resamples per pooled or
  Segment interval. Runtime grew 1.91× and both traced peaks were 9.777 MiB. The timed
  workloads exclude fixture creation. The peak measurements use Python allocation tracing
  and the same fixture sizes.
- **Beginner reader.** The [reader report](../reports/25-beginner-reader.md) covers both
  Guide entries, the public docstrings and the generated coverage sentences. The Guide
  now explains the row-specific intervals from shared CQR fits, whole-Unit resampling with
  a shipment example, and how to read sparse or empty results. It states exactly what
  the widest interval contains and defines a level and the pooled cutoff. The Report
  wording handoff is in [ticket 35](35-conformal-intervals-in-explore.md#comments).
- **Finish checks.** The combined serial `--full` conformal and Guide run passed 500 cases.
  The same growth checks measured 2.09× for rows, 0.96× for levels and 1.83× for Segments,
  and both flat-peak assertions passed. Ruff and the staged whitespace check passed.

### Rows for the one-function table

| Choice | The one way |
| --- | --- |
| Calibrate numeric prediction intervals and class prediction sets using the Validation part | `conformal.calibrate_intervals`, `conformal.calibrate_sets` |
| Fit and replay both Training quantile ends for a skewed Target | `conformal.quantile_ends_of`, `conformal.QuantileEnds.predict` |
| Measure prediction coverage overall and by Segment on Confirmation | `conformal.coverage_by_segment` |

### For CHANGES.md

Prediction intervals and class prediction sets use Validation to calibrate their width or
class cutoff. Grouping levels with enough Validation rows get their own cutoffs.
Confirmation checks how often intervals and sets contain the observed outcome.
