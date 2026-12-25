# 31: The Search plan reads its budget as the search does

Type: task
Status: resolved
Blocked by: 15, 17

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

Today the search reads 20 minutes as 60 fits on every computer. After a first finished run, the Search plan instead
turns the minutes into work at the Study's measured speed, so it can promise more candidates or fewer than the search
tries.

- The plan counts fits as the search does, always. The search doesn't change: the same rows and settings go on trying
  the same candidates on any computer, which a Replay script relies on.
- The measured speed is still used, for one thing: how long those fits should take here, beside the minutes asked
  for. Where the two are far apart, the plan says so and names the setting to change.
- No limit on run time is added. The budget stays a plan.

## Files

`run_plan.py`, `search.py`, `costs.py`, `halving.py` where the plan reads them, their tests,
`docs/guide/search-budget.md`, `CHANGES.md`.

## Done when

- Tests: with and without an earlier run in the Study, the plan's candidates and fits equal what the search then does.
- The byte check shows no changed model, pick or score. The beginner reader has read the change.

## Comments

- 2026-12-25, maintainer. 19 is being built beside this one and adds one line to `run_plan.py` that counts its
  fits. Leave that part of the plan alone.
- 2026-12-25, tests phase. The tests, through `search.allowance_of(budget)` (minutes to fits, no rate), the Run plan's
  Search plan (`run_plan_result`, `search_plan_artifact`) and the models step: `test_search.py`'s
  `test_the_default_budget_reads_as_60_fits` and `test_a_budget_reads_as_fits_in_proportion_to_its_minutes`;
  `test_run_plan.py`'s Search plan section (same table at any measured speed, each Target's search with the whole
  budget, the time expected at that speed beside the minutes asked for); and `test_steps_explore_search.py`'s
  `test_the_run_plan_counts_the_halving_fits_the_search_makes_whatever_ran_before`, plan against search.
  `test_a_first_run_s_search_plan_gives_no_time_but_the_minutes_asked_for` passes already, as a guard.
  - The plan is wrong on a first run too. It spends one budget over every Target, where each Target's search has the
    whole budget. It takes kNN's own list fits off, where the search doesn't. It counts fits bought, where the search
    has fewer candidates once settings run out or cost more than a default. Checked in a scratch probe: calling
    `halving.candidates_of` at the plan's own sizes gives the search's count in every case tested.
  - `test_the_search_plan_counts_no_fit_for_a_halving_round_that_repeats_its_rows` now expects 18 and 27 fits, not 10
    and 13: each Target's halving sends at least one candidate on, so the shares 1/3 and 1/9 don't pool over Targets.
  - Lists that come out the same are found only by the run. The search then gives the stage fits saved to the halving,
    so the plan can match it exactly only where every list differs, as in the tests' study.
  - `tests/toolbox/end_to_end.py`'s `SEARCH_ALLOWANCE` masks the old sentence. The new one also differs between runs,
    so the build phase changes that pattern with it.
- 2026-12-25, implement phase. The search and the plan now draw candidates through one function,
  `halving.search_candidates_of`, and share `search.candidates_bought`; the search's arithmetic is only moved. The plan
  counts per Target, on the rows that hold it. Choices left open: the two times are far apart past 2 times
  (`FAR_FROM_BUDGET`); the time expected is for every Target's search together; where halving tries only defaults, the
  plan says that a smaller budget changes nothing and names `suite.only`. The plan can't know the rows class balancing
  adds, a kNN refusal or fits that fail, so those can still part it from the search.
  - Outside Files: `steps_explore_search_halving.py`, a caller of `allowance_of`, now uses the shared functions;
    `end_to_end.py`'s pattern masks the new time sentences; `guide.html` is rebuilt.
  - `test_the_plan_a_run_makes_counts_the_models_suite_only_and_suite_add_name` no longer expects "at most" of the
    total: fits the stages save go to halving, where cheap settings can buy more than one each.
- 2026-12-25, review fixes. Fixed: Standards 1 to 6 and Spec (c) 1. `FIRST_RUN_FITS` is now `DEFAULT_BUDGET_FITS`
  (its name in the tests too), and halving's draw and rounds share `halving.HALVING_SEED`. The plan offers a larger
  budget only where a model has settings to vary, and names `suite.pin` where every model is pinned.
  - Standards 4, in part: `steps_explore.SEED` stays, the seed of explore's other work. The Run plan can't import it,
    since `steps_explore` imports `run_plan`.
  - Declined, Standards 7: the three row counts differ between search and plan (balanced and sampled rows against
    planned ones), so a shared type would add a name and remove no derivation.
  - Spec (a) 1: the byte check and the beginner reader are the finish phase's, and not run here.
- 2026-12-25, wording phase. The beginner reader's report is
  [reports/31-beginner-reader.md](../reports/31-beginner-reader.md), verbatim but for the worktree's path, written
  relative to the repo since git holds no local path. Fixed: stops 5 and 6, and stop 7's "it". `guide.html` is
  rebuilt. Left for the user, since a fix would change what a sentence claims or what the plan compares: stops 1 to 4,
  the rest of 7, and the claims in `CHANGES.md`, the guide and the time sentence. Stops 8 to 10 are left as they are:
  the caption's length, the kNN sentence's place, and a Copilot file this ticket doesn't change.
- 2026-12-25, finish phase. Every review finding is answered above. The suite passed, as the workflow ran it.
  - Not done here: the byte check, which compares commits, so it runs on this ticket's commit. "No changed model, pick
    or score" is unchecked until its result is added here.
  - Left undone, outside Files: `CONTEXT.md`'s **Budget** entry (the reader's stop 4) still says the run turns the
    minutes into operations at its measured speed, which this ticket made untrue.
