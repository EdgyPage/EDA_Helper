# 65: Convergence is a fit's stop condition

Type: task
Status: open
Blocked by: 28, 35

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
A fit stops when it converges. An iteration limit stays only for the edge case where it doesn't,
and then the Model card says the fit stopped at the limit without converging. From 17: LinearSVR
(the SVM for number Targets) reaches liblinear's 1,000-iteration limit at every ratio. Find
every suite model with an iteration limit, set each so a converging fit always ends by
converging (its tolerance, or a limit far above what converging fits use, measured on the
example Study and 14's planted data), and record non-convergence on the card. A result change
(D07).

## Files

- `eda_helper/suite_models.py` (each model's limit and the convergence record), the Model card
  writer's sentence.
- `tests/toolbox/test_suite_models.py`: a converging fit ends below its limit; a fit that can't
  converge stops at it and says so.
- `CHANGES.md` (0.5.0), this ticket.

## Done when

- No model's fit on the example Study stops at its limit unless it can't converge, and each
  such card says so.
- The byte check lists every difference; the scaling test for the SVMs runs.

## Comments
