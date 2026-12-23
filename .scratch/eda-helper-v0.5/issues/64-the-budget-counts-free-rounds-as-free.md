# 64: The search's budget counts free rounds as free

Type: task
Status: resolved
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
- Tests phase. `test_halving.py` pins a new `halving.round_charges(training_rows,
  validation_rows)`, one candidate's charged fits by round (1, 0 or 1/3, 0 or 1/9), as the one
  home of the fit charge, at the large boundaries by count. `test_run_plan.py` pins the Search
  plan's fits, relative cost and caption through `search_plan_artifact`, with the sizes given as
  counts (`n_tr`, `n_v`). `test_steps_explore_search.py` pins the candidates the models step
  tries, with the row limits lowered on 300 rows, and the path's sentence on fits spent and the
  fits the budget pays for. The cases above the first Training limit pass before the change in
  the plan and the models step: they hold today's allowance.
- Implement phase. `halving.round_charges` is the one home of the fit charge, read by
  `steps_explore_models._candidates_bought` (where `_halve`'s division now lives) and by the
  Search plan's fits, `_candidate_cost` and caption. Choices left open: the plan judges the
  rounds by the run's Training and Validation counts, as it has no count per Target before the
  run; its caption says a repeated round counts no fit wherever at least one round is free; the
  Report's sentence names the 25,000-row limit. The refactor and the behaviour change are
  together in the working tree, uncommitted: the refactor commit is `round_charges` without
  its `if`.
- Fix phase. The Search plan's caption takes its rounds wording from `run_plan._rounds_text`,
  so `search_plan_artifact` is back within the standard's 50 lines. `test_kept_fits.py`'s
  timing test (8 to 16 fits read) needed no change: the ticket touches none of the code it
  times. With pytest's parallel workers on it failed once in three more runs (2.59x); run
  serially (`-n0`) it passed 8 of 8 here (1.60x to 2.28x) and 8 of 8 at the base commit
  (1.59x to 2.26x), against a bound of 2.5x.
- Review-fix phase. Fixed: the Report's sentence names the search's budget and says which scores
  it counts no fit for (Standards 4); the test helper lowers each limit only in the modules that
  read it, without `raising=False` (Standards 6); `test_a_round_the_budget_does_not_pay_for_fits_no_model`
  counts the fits made: rounds two and three ask for 7 scores and make 0 fits (Standards 7,
  Spec a3).
- Answered:
  - Standards 2, Spec a2 (separate commits): this phase doesn't commit. The finish phase commits
    the refactor first (`round_charges` without its `if`), then the behaviour change.
  - Spec a1 (byte check): the finish phase runs it, as it compares commits, and lists the
    differences here.
  - Standards 3 (guide entry): it holds, but `docs/guide/search-budget.md` is outside Files and
    is no routine edit, so it is left for the maintainer.
  - Standards 5 (`_round_charges_at`): kept. Its two callers must price the rounds from the same
    two counts, and it holds that choice once.
  - Spec c (run-wide counts): kept. `target_sizes` replaces only `p`, `q` and `K` for each
    Target; its `n_tr` and `n_v` are the run's, as in every other cost the Run plan states. So
    the fits and the relative cost agree with each other, and the plan can differ from the run
    only where missing values take a Target from above 25,000 Training rows to at or below it.
- Wording phase: the beginner reader's report is
  [reports/64-beginner-reader.md](../reports/64-beginner-reader.md), verbatim but for its local
  path, written `<user folder>`. Fixed: the Report's sentence gives the reason, that later
  rounds use the same Training rows (1); the caption has the plan do the counting, in a
  sentence of its own (4); `CHANGES.md` shows where 44% and 30% come from and says what a
  candidate is (5); the `round_charges` docstring says it is an average and gives the limits
  (6). Left for the user, as each changes what a sentence claims: naming this Target's case
  (1), "refitted on more Training rows" (2), which rounds are free in this run (4), the name
  "Fits spent" (7), and "up to about" for the 44% and 30%. Left for the maintainer, outside
  Files: the two guide entries (3).
- Finish phase. Two commits, as the maintainer asked: the refactor (`round_charges` without
  its `if`, checked against the base's own Search plan and halving tests), then the behaviour
  change. The byte check passes: 0 of 1,930 files
  differ ([8e998b8 against 58cd12d](../../byte-check/8e998b8-58cd12d.md)). Its explore run has
  `suite.search` off, so it shows that nothing outside the search moved, and it can't list what
  moves in a searched run. The tests hold that: the candidates tried, the Search plan's fits
  and the fits made in a repeated round. No searched run was compared before and after.

### Rows for the one-function table

| Task | The one function |
|---|---|
| The fits a budget pays for one successive halving candidate, by round | `halving.round_charges` (0.5's 64) |

- 2026-12-22, maintainer. The byte check now includes an explore run with the guided search on.
  `25eac0b` against `fbf11b7`, before and after this ticket
  ([result](../../byte-check/25eac0b-fbf11b7.md)), finds 208 of 3,039 files different, all in that
  run. The larger number of candidates gave gradient boosting other settings on `late` and
  `priority`, and its scores, its place on the leaderboards, the Segments, the Confirmation
  models and the Report's pages follow from that.
