# 36: The kernel SVM's drawn settings within the memory bound

Type: task
Status: open
Blocked by: 35

## What to build

From [17](17-verifying-models-that-stop-themselves.md) ([findings](../research/17-models-stop-themselves.md)):
the kernel SVM's largest drawn setting, 200,000 rows read at 1,000 kernel columns, peaked at
5.4 GB of working set (3.1 GB traced in Python), 2.7 times the work computer's 2 GB peak. No
search cap reaches it. Bound the search's draw so `rows` × `components` stays within the memory
bound the scaling tests hold (`tests/toolbox/performance.md`), the same way 35 narrows the
draw by the fold's rows. A drawn pair over the bound is never offered; the search's path says
which pairs the bound left out. This is a result change only where a Study is large enough for
the dropped pairs to have been drawn (D07): state it in `CHANGES.md` beside 35's line.

## Files

- `eda_helper/halving.py` (the draw), `steps_explore_models.py` (the Training
  counts and costs) and `suite_models.py` or `costs.py` as needed. The search
  record and its path in `report_explore_leaderboards.py`, if needed.
- Tests for the planner, real search and its path. Measure the largest allowed
  pair by peak memory on a small multiple in the model's own scaling test.
- `CHANGES.md`, this ticket.

## Done when

- No drawn pair's peak memory, by the scaling tests' measure, passes the bound.
- The byte check against the base: the example Study's Workflows are the same (its sizes never
  draw such a pair), or each difference is listed.
- The scaling test for the kernel SVM runs (`tools/run_tests.py scaling`, that test only).

## Comments

- Maintainer. Limit the draw, including its default, for all Target types.
  Preserve explicit Run file pins and the existing plain fits. Use the
  number of rows a fit can actually read, the lesser of all its Training
  rows and the setting. A cheap first round may grow into an expensive
  full fit. Keep the draw unchanged where all pairs fit.
- Use the Model library's existing memory estimate (`model_cost_of`), which
  includes class count and the solver's copy. Apply the 1 GiB per-step
  ceiling, leaving room below the process limit of 2 GiB. Keep the check
  monotone in each setting so the current search for the largest affordable
  value applies. Avoid a table of all possible pairs, redraws or charging
  for rejected pairs. If even the minimum is too large, skip the draw for
  this model alone with a reason. Show the restriction only where relevant.
  An explanation of the memory limit is independent of a fit failing.
  Reusing the Report's skipped-fit list to hold an ordinary limit would
  change the rest of the Report's explanation. Avoid that side effect.
- Test the upper and lower boundaries and a full fit growing beyond its
  first round with counts. On small samples (no more than the example
  Study) measure growth of actual fits, distinguish traced memory from the
  process peak and compare the extrapolation with 17's measured peak. No
  large fit is needed. D30 has already set the version to 0.5.0.
- Maintainer. Make the planner general in a first commit of its own that changes no
  result. In `halving.py`, let `_draw_settings` narrow any setting `setting_ranges` names
  and clamp a numeric default into the range (the default of `gamma` is the word "scale",
  which stays). Have `_halve` pass both ranges when the kernel's column cap binds:
  `components` from its low to the cap, and `rows` from its default to its default.
  `capped_kernel` then becomes `narrowed`, true only where a supplied range shrinks a
  setting, so a range equal to the setting's own still gives today's plan. The
  reserved-turn code then compares models instead of testing for the kernel SVM.

- 2026-12-22, maintainer. Built beside 65, so leave `suite_models.py`, `model_cards.py`,
  `streamed_fits.py` and `report_explore_cards.py` alone: read the memory estimate through
  `costs.model_cost_of` and today's functions. If the bound can't be met without them, say so
  here and stop at that point.
