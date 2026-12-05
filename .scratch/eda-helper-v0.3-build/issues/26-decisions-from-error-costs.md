# Decisions from error costs

Type: task
Status: open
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
