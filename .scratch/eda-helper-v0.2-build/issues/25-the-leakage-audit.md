# The leakage audit

Type: task
Status: open
Blocked by: 11, 18, 21, G6, G7

## What to build

D29's table, where G6 and G7 put each check:

| Problem | What happens |
|---|---|
| A single column almost predicts the Target alone (AUC over 0.95, or R² over 0.9) | A Proposal to leave it out, with a warning |
| A column recorded after the outcome (from the Run file's times, G6) | Refused |
| A child of the Target in the drawn Causal graph | Refused as a Predictor |
| An identifier that predicts (G7) | A Proposal to leave it out |
| Duplicate rows across the Split's parts | Counted and warned; the Split keeps duplicates in one part |

## Files

- `eda_helper/leakage.py`, `eda_helper/run_plan.py` (the checks at the Run plan, G7),
  `eda_helper/split.py` (duplicates kept in one part), `eda_helper/report_prepare.py` (the
  duplicates' warning)
- `docs/guide/leakage-audit.md` (new)
- `tests/toolbox/test_leakage.py` (new), `test_run_plan.py`, `test_split.py`,
  `test_report_prepare.py`

## Implements

D29; D01 Q35 (a leakage audit); D01 Q25's "a child of the Target flagged as possible leakage"
as D29 settles it.

## Done when

- Each row of the table, on a planted column, gives what it says; the refusals name the column
  and why.
- Scaling: the one-column checks doubling the rows and doubling the Predictors, each at most 2.5
  times as long; memory flat as Predictors double, one column held at a time.
- The Proposals, refusals, warning and guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
