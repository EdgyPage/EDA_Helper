# A resumed explore search keeps the fits made before its stop

Type: task
Status: resolved
Blocked by: 40

## What to build

The user, 2026-12-11: "Yes, fix it".

Found while shortening 0.3's 48 stop-and-resume test (commit `438d2e4`):
- **What happens:** an explore run stopped mid-search and resumed makes every stage fit again. The narrow test run made 28 stage fits after its resume, as many as the run that never stopped.
- **Why:**
  - `eda_helper/steps_explore_models.py`'s `_searched_with_budget` (about line 1495) calls `search.run_search` without `run_folder`, `input_fingerprint` or a per-Target `checkpoint_scope`.
  - So the search's own fit-by-fit Checkpoints are never written or read in explore.
  - `run_search`'s docstring (`eda_helper/search.py:166`) describes reusing them.
- **What it costs:** the resumed Report is right, but the time spent before the stop is lost. 0.3's 48 promised a stopped run carries on.

Pass the run's folder, an input fingerprint and a distinct scope per Target through to `run_search`, as its docstring asks, so a resumed search reads the fits it already made and makes only the rest.
- **The fingerprint:** it must change whenever anything the search's fits depend on changes, including:
  - the Clean dataset;
  - the Target and its Predictors;
  - the suite;
  - the budget;
  - the seed;
  - the split;
  - the Decisions that change the design.

  Then a changed input never reuses a stale fit. Read how other steps build theirs and reuse that one way; don't invent a second.
- **Checkpoint folders:** check how Checkpoint folders are cleared when a step reruns. A rerun with changed inputs must not leave old fits that a later run could read.

## Files

- `eda_helper/steps_explore_models.py`
- `eda_helper/search.py`, only if its Checkpoint interface needs a change
- `tests/toolbox/test_search.py` or `tests/toolbox/test_steps_explore_models.py`: the unit tests near the change
- `tests/toolbox/test_end_to_end.py`: give `test_explore_stopped_mid_search_carries_on_and_writes_the_same_report` back the assertion the builder had to drop. The resumed run makes only the stage fits not made before the stop. Count them as that builder did; read `438d2e4`.

## Done when

- A unit test, written first, shows a resumed search reading the fits from before its stop and making only the rest.
- A unit test shows that a changed input makes no fit reused.
- The end-to-end assertion holds.
- The Report of a resumed run still matches an unstopped run's.
- The tests near the change pass, along with `test_end_to_end.py` with `--full`.
- The code review has run with this ticket as its spec.
- Nothing a user sees changes, so no beginner reader is needed unless a message does change.

## Comments
- 2026-12-11, tests phase: in `tests/toolbox/test_steps_explore_search.py` (the models step's search tests; the Files' `test_steps_explore_models.py` does not exist), `test_a_resumed_search_makes_only_the_stage_fits_not_made_before_its_stop` and `test_a_changed_input_reuses_no_stage_fit_even_once_changed_back`, through the runner's seam (`Run.go()` on a Study whose explore Workflow is the real read step, a no-op pruning step and the real models step, on `interaction_study`'s Clean dataset), counting stage fits with the new `stage_fits_counted` (which can also stop the search, `StoppedSearch`). The first fails now (12 fits after the resume, 10 wanted); the second passes now (every fit is made again) and guards the fix: a budget change, then the budget changed back, must each make every stage fit again, so a rerun leaves no old fits a later run reads. The models step learns its run folder and fingerprint however the implementer chooses (the runner's step fingerprint is the one way). `test_end_to_end.py`'s stop-and-resume test now uses `stage_fits_counted` in place of its own `stopped_mid_search` (removed) and asserts the resumed run makes `whole - STAGE_FITS_BEFORE_THE_STOP` stage fits; not run here (slow).
- 2026-12-11, implement phase: the runner hands explore's models step a `SearchCheckpoints` (run folder and the runner's own step fingerprint, the one way fingerprints are made, which covers the Clean dataset, Objective, suite with its budget, split, Decisions and the Toolbox version); `_searched_with_budget` passes it to `search.run_search` with the Target's name as `checkpoint_scope`. Clearing: Checkpoint folders were never cleared on a rerun (same-named fits were only overwritten), so `_keep_search_fits_of` deletes `checkpoints/models/` whenever a marker there was saved under another step fingerprint. Choice left open: a fit read from its Checkpoint calls no `fit_stage`, so the search path's stage losses now come from the stage results (new `search.stage_fit_losses`, stand-in order in one `_stand_ins_of`), and only the halving's go on `found.path_losses` live; a stage fit with a non-finite loss is now None in the path rather than its NaN. The halving is still not checkpointed: its fits are made again after a resume. Outside Files: `eda_helper/run.py`'s `_take_piece_result` and `_fit_and_write_models` updated as callers, to pass the step fingerprint to `_model_results_of`'s new `saved` argument.
- 2026-12-11, review fixes: `SearchCheckpoints.run_folder` may be None (the step called with no runner saves nothing), so `saved` is required down the chain, with no `None` branches or sentinel conditionals; `_keep_search_fits_of` renamed `_delete_search_fits_unless_unchanged`; `change_budget` given a docstring.
- Outside Files: `tests/toolbox/test_run.py`'s `model_pieces` stand-in for `_model_results_of` takes the new `saved` argument (a caller of the changed signature; it failed without it).
- Declined (Standards 3): moving the clearing into `checkpoints.py`, which owns the `models` folder name, is right but outside Files; left for the maintainer.
- Declined (Standards 5): the `[:0]` prepend is in run order: `run_search` makes every stage fit before the halving, and only the halving's `_settings_loss` writes `path_losses` before it.
- Answered (Spec, other users of `checkpoints/models/`): only `search.run_search` and `halving` write there, and explore's halving is given no run folder, so the clearing touches the search's fits alone.
- Answered (Spec, `_score_on_validation`): its only callers are `_stage_loss` and `_settings_loss`, so no other path entries were dropped.
- For the user (Spec, NaN to None): a stage fit with a non-finite loss is now skipped in the search path rather than entering it as NaN. Before, a NaN first fit froze the path's best-so-far at NaN, since no loss compares below it; otherwise the path Artifact is unchanged.
- Not run here: `test_end_to_end.py` with `--full`; the workflow runs the files near the change.
- **Accepted** (the user, 2026-12-11: "Yes, accept"): a stage fit with no finite loss is left
  out of the search path rather than entered as NaN.
