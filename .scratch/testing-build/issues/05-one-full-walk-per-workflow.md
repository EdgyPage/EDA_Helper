# One full walk per Workflow

Type: task
Status: open
Blocked by: 02
Full: yes

## What to build

From [T07](../../testing/issues/07-walks-and-shared-fixtures.md).

The full walks are the seven Workflows `test_end_to_end.py` runs on the example Study, as a
person runs them, each built once through `copied_build`, registered as `full` and cached.
`test_end_to_end.py`'s tests, the full explore Report and steps tests
(`test_report_explore_full.py`, `test_steps_explore_full.py`) read them instead of building their
own. The explore full walk runs with the search at the Run file's default, so
`test_report_explore_searched.py`'s one test reads the shared walk and its own walk goes. The
explore walk built with the search off (`explored-example`) goes once nothing reads it.

Every test keeps its assertion: where a test read a walk with different Run file settings from
end to end's, it reads end to end's if what it proves still holds there, and otherwise stops and
asks the user. The resume and edit runs stay in `test_end_to_end.py` for 07 to move.

## Files

- `tests/toolbox/test_end_to_end.py`, `tests/toolbox/explore_walks.py`
- `tests/toolbox/test_report_explore_full.py`, `tests/toolbox/test_steps_explore_full.py`,
  `tests/toolbox/test_report_explore_searched.py` (folded or removed)
- `tools/test_registry.py`: the full walks' rows

## Done when

- The example Study is walked at full size once per Workflow per test session; the walks'
  builds counted in the Answer, before and after.
- Every test that read a removed walk passes reading a shared one, the list in the Answer.
- `run_tests.py full` passes on the files changed.
- The `code-review` skill has run with this ticket as its spec.
