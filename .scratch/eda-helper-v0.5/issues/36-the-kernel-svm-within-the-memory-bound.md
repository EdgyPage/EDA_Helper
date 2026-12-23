# 36: The kernel SVM's drawn settings within the memory bound

Type: task
Status: resolved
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

- Tests phase on `18ebc06`. Three seams. **The planner** (`test_halving.py`):
  `candidates_of(..., fit_memory=...)` takes the stated bytes of one fit on every Training
  row it may read, and `halving.FIT_MEMORY_LIMIT` is `2**30`. The four tests named
  `memory_limit` hold the draw and its default within it, a fit exactly at it, the plan
  unchanged where every pair fits, and a model left out alone where its smallest fit is over.
  `test_a_supplied_range_narrows_any_setting_and_clamps_its_numeric_default` and
  `test_narrowing_any_model_preserves_the_other_models_settings` pin the first commit's
  general `setting_ranges`. Older kernel tests there now pass both ranges (`kernel_ranges`).
  **The models step and its path** (`test_steps_explore_search.py`):
  `test_the_kernel_draw_keeps_a_full_fit_within_the_memory_limit_and_its_path_says_so`,
  `test_the_memory_limit_counts_the_rows_class_balancing_adds` and
  `test_a_pinned_kernel_fit_keeps_its_run_file_settings_over_the_memory_limit` scale
  `model_cost_of` so 1,500 rows meet the limit. The search profile's `memory_limit` holds the
  sentence, absent or None where every pair fits: it names the model and the memory, and
  gives the most `rows` times `components` offered. The path shows it as written.
  **The fit** (`test_suite_models.py`):
  `.venv/Scripts/python tools/run_tests.py scaling -n 0 -rP tests/toolbox/test_suite_models.py::test_the_largest_kernel_pair_the_search_may_draw_fits_within_its_memory_limit`.
  From about 2,400 to 4,800 Training rows at 200 columns, the traced peak grew 15.5 bytes a
  cell, 26.1 with liblinear's copy worked out (tracemalloc can't see it). At 17's largest
  pair that gives 3,094 MB traced and 5,227 MB in all, against its 3,079 and 5,393 measured.
  Then it failed for want of `fit_memory`. The process peak is an estimate: reading it on
  Windows needs `ctypes`, which the offline policy refuses.

- Implement phase. `halving.py` narrows any setting `setting_ranges` names and fills any
  narrowed model's reserved turns, then holds the draw and its default within
  `FIT_MEMORY_LIMIT` through `fit_memory`. The planner is general, but the models step states
  memory for the kernel SVM alone, so no other model's draw changes. Choices the ticket left
  open: a default over the limit lowers `components` first and `rows` only if the fewest
  columns are still over; a model left out reserves no turns, so its allowance goes to the
  others; the memory counts the full Training part with the rows class balance adds. The
  scaling test gives 26,619,208 cells at the largest pair drawn, 664 MiB by its measure. The
  first commit's general planner alone, before the limit, was tested apart: every planner
  test passed but those that need `fit_memory`. `CHANGES.md` has its line. The byte check
  needs a commit, so it is left for the finish phase.

- Review fixes. Fixed: `_candidates_bought` takes `model_count`; the sentence is in shorter
  sentences and glosses components as kernel columns; `candidates_of` reports the models its
  limit held in `memory_limited`, so the sentence no longer works that out again; `CHANGES.md`
  says a left-out model's share goes to the others. The largest-pair scaling test now doubles
  the columns as well as the rows, for a number, a yes/no Target and eight classes, with the
  solver held to five iterations (its memory is the same at each). Traced bytes a cell, by
  rows and by columns: 7.5 and 12.3 for a number, 16.4 and 17.0 for yes/no, 16.6 and 17.0 for
  eight classes. With liblinear's copy the largest drawn pairs come to 898, 703 and 322 MiB,
  estimates from fits of about 4,800 Training rows at most and 400 columns. This replaces the
  664 MiB above, and the test runs by the same command.
- Declined, `memory_limit: str | None` on `_SearchRows`: the class is frozen, so its running
  notes are lists, as `skipped` is. It is now `memory_notes`, read by its first item.
- Declined, renaming `narrowed`: the maintainer's Comment above names it, and the memory limit
  does leave fewer settings to draw. The class's docstring now says both causes.
- Left for the finish phase: the general planner's own first commit, and the byte check.

- Wording phase: the beginner reader's report is
  [reports/36-beginner-reader.md](../reports/36-beginner-reader.md) (its one absolute path
  written as `<user folder>`, as git holds none). Fixed its small stops: the path's sentence
  says which rows it multiplies, the `rows` setting or all the Training rows, whichever is
  fewer (stop 2); the "no settings" version says the limit does not apply to the plain fit
  (stop 4); `CHANGES.md` titles its line "The approximate kernel SVM's memory" (stop 8) and
  says the limit does not apply to Run file settings, in place of "used as before" (stop 7);
  the `candidates_of` docstring (stop 10). Stop 9 stays: the code name is the Run file's.
- Left for the user, as each changes what a sentence claims: the limit as columns at a row
  count, with its dependence on the number of classes (stop 1); the plain fit named in the
  longer sentence (stop 5); "would need" as an estimate, and the paragraph above it that says
  halving tried settings for each model (stop 4); `CHANGES.md`'s "only where a Study is large
  enough", with sizes and classes (stop 6). The guide's three passages (stop 3) are outside
  Files.

- Finish phase: the general planner is its own commit, `bda74df`, whose planner tests pass
  without the limit, and the limit is `c25f778`. The byte check of `18ebc06` against `c25f778`
  passes, 1,930 files the same
  ([18ebc06-c25f778.md](../../byte-check/18ebc06-c25f778.md)).
