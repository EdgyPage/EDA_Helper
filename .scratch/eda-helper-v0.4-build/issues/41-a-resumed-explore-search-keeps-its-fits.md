# A resumed explore search keeps the fits made before its stop

Type: task
Status: open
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
