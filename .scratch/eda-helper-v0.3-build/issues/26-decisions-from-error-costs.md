# Decisions from error costs

Type: task
Status: resolved
Blocked by: 01, 02, G6, G7, G14

## What to build

D34 Q19 to Q22's methods, in G6's module: turning a yes/no or class model into a decision.

- **The costs** (Q19): `objective.costs` per Target in 03's shape, actual class by decided
  class, correct decisions 0 by default, a gain negative, in business units; a cost column as
  G14 settles.
- **A yes/no Target** (Q20): the threshold that minimizes the expected cost per row on
  Validation, searched over the Validation chances' 1st to 99th percentiles; its interval, the
  minimizing threshold in each Unit resample (the count follows the level, reading R10); the
  cost at the threshold with its interval. It runs only for a model whose calibration passes
  (G7); otherwise a warning, and the threshold is greyed.
- **Several classes, and ordered Targets** (Q21): no threshold search; each row decided by the
  class with the least expected cost given the calibrated chances; the cost per row against the
  most likely class's, each with its interval.
- **The cost curve** (Q22) as 02's record, for 06's graph.
- **The sentence** (Q22): "At a threshold of 0.23, chosen on Validation from your costs, the
  expected cost is $41 per order (36 to 47), against $58 when deciding by the most likely
  class; checked on Confirmation: $43 (38 to 49)."

## Files

- G6's module (`eda_helper/error_costs.py` as recommended)
- its test (`tests/toolbox/test_error_costs.py`, new)
- `docs/guide/`: new entries for the threshold from costs, the cost-weighted rule and the cost
  curve

## Implements

D34 Q19, Q20, Q21, Q22; G6, G7, G14.

## Done when

- On a planted cost matrix, the threshold matches the worked one; a planted poorly calibrated
  model is greyed with its warning.
- The cost-weighted rule decides a planted three-class row by its least expected cost.
- Scaling along rows and along resamples; memory flat as resamples double (drawn in batches).
- The guide entries and the sentence: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- Tests first. Eight cases exercise `decisions_from_costs` through `DecisionRows` and
  initially fail on missing behavior. Timing doubles 250,000 rows at 64 resamples and
  64 resamples at 25,000 rows. Peak allocation doubles 512 resamples at 25,000 rows.
  All growth jobs use 2,048 Units.
- Implementation. The threshold search sorts Validation chances once, considers every
  observed cutoff in the 1st–99th percentile range and its endpoints, and breaks ties
  toward the lowest cutoff. The curve keeps at most 101 plotted points. Class and ordered
  Targets use the least-expected-cost rule, with ties going to the first class. The
  Confirmation function reuses the saved Validation rule and settings.
- Standards review. Renamed the Confirmation function for its return value, carried the
  decision settings together, reused the binary Validation curve's cost intervals, and
  withheld the threshold when fewer than two Validation Units prevent an interval. Added
  seeded result parity across Unit batch sizes. The guide limits comparisons to plotted
  cutoffs, and the planted result was rendered with the existing chart.
- Spec review. All omitted cells warn and default to zero, and unknown matrix class names
  are refused against the fitted class list. Added a planted threshold interval that can
  only pass when resamples select different cutoffs. The growth tests patch
  `intervals.resamples_of` at the shared draw-count seam. The original red assertions
  were preserved.
- [Beginner reader](../reports/26-beginner-reader.md). Clarified the calibration input,
  the Validation and Confirmation parts, the Run file matrix and units, and what the
  Unit resamples and parenthesized limits show. The curve entry now describes the estimated
  difference on Validation and the results at the cutoffs it displays.
- For CHANGES.md. Added decisions from stated business costs for yes/no, class and
  ordered Targets, with Validation intervals and a separate Confirmation check.
- Rows for the one-function table. Select and assess decisions from business costs with
  `error_costs.decisions_from_costs`. Apply a saved Validation rule to Confirmation with
  `error_costs.decision_with_confirmation`.
- Growth checks. All three passed on Windows and Python 3.13 using the root repository venv
  with `PYTHONDONTWRITEBYTECODE=1`:
  `.venv/Scripts/python -B -m pytest --full -n 0 -q -rP -p no:cacheprovider tests/toolbox/test_error_costs.py -m scaling`.
  At 2,048 Units, doubling rows from 250,000 to 500,000 with 64 draws took 2.05 times as
  long. Doubling draws from 64 to 128 at 25,000 rows took 1.60 times as long. At 25,000
  rows, doubling draws from 512 to 1,024 moved the Python-traced peak from 26.19 to
  26.70 MiB (1.02 times). The expected work is O(N log N) to sort N rows and
  O(N × draws) to scan the resamples. Working batches are bounded. Scalar resample
  results are retained for exact quantiles.
- Focused verification. 1,144 passed and six slow cases were deselected across the
  decision, interval, calibration, Run file, chart, guide and repository standards checks.
  The three ticket-specific slow checks passed separately as recorded above. The wave's
  coordinating chat runs the integrated full suite and hosted CI.
- Handoff to 37. Pass the Calibration check for yes/no Targets and keep the
  `CostDecision` returned for Validation. Call
  `decision_with_confirmation(validation_decision, confirmation_rows)` to apply its
  frozen rule, which carries the class order, costs, confidence level and seed.
