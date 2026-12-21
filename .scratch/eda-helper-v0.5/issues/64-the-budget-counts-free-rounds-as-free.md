# 64: The search's budget counts free rounds as free

Type: task
Status: open
Blocked by: 28

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
`halving._halve` divides the budget by 1.44 to pay for rounds 2 and 3, which cost no fits where
the loss cache holds their scores (16: every rung's rows coincide below 25,000 Training rows).
Price those rounds at what they cost: the budget then buys about 44% more candidates. A result
change (D07): more candidates, so picks and the search's path move.

## Files

- `eda_helper/halving.py` (the shared round cost), `steps_explore_models.py` (the
  division in `_halve`), `run_plan.py` (the Search plan's matching estimate) and
  `report_explore_leaderboards.py` (what the path counts).
- `tests/toolbox/test_halving.py`, `test_run_plan.py`, `test_steps_explore_search.py`
  and `test_report_explore.py` as needed.
- `CHANGES.md` (0.5.0), this ticket.

## Done when

- Where rungs coincide, the budget pays for rung 1's fits only; past 25,000 Training rows,
  as today.
- The byte check lists every difference.

## Comments

- Maintainer. The division is in `steps_explore_models._halve`, repeated in
  `run_plan._halving_plan`. Give the fit charge one home in `halving.py`, and
  keep `_candidate_cost` in step. Share this calculation in a separate refactor
  commit before the behaviour change. Use the same Training and Validation caps
  as the rounds. With up to 25,000 Training rows, round two repeats the first
  score. Round three only repeats it if Validation also fits its early sample
  (50,000 rows). Charge any genuinely different rows. Above 25,000 Training
  rows retain the present allowance, as specified. Test large boundaries with
  counts or reduced caps on tiny data. Keep defaults, pins and eligibility.
  The path's existing count of scores requested still includes repeats. Say
  how this differs from fits the budget pays for. Keep the count of actual
  candidates tried and the warning about choosing among many candidates.
