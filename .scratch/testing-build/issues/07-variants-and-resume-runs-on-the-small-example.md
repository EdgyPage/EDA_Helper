# Variants and resume runs on the small example

Type: task
Status: resolved
Blocked by: 05
Full: yes

## What to build

From [T07](../../testing/issues/07-walks-and-shared-fixtures.md).

Each moves to the small example, registered as a `variant` rerun from the small walk's models
step (the same code paths, fewer fits), with its reason, as the user approved on 2026-12-13:

- at 0.99 (`test_report_explore_99.py`): the level's wording and the claim's interval;
- narrowed by `suite.only` (`test_report_explore_narrowed.py`);
- fills with planted missing values (`test_report_explore_fills.py`, and
  `test_steps_explore_full.py`'s fill tests): the fills, their lineage and wording.

`test_end_to_end.py`'s resume and edit runs move to the small example: effects resuming inside a
step, explore stopped mid-search and resumed, effects taking a Dashboard edit. The planted Markov
blankets and the compared runs are registered as `planted`, small, each with its reason. A test
whose assertion needs what only the full example plants stops and asks the user.

## Files

- `tests/toolbox/explore_walks.py`, `tests/toolbox/test_end_to_end.py`
- `tests/toolbox/test_report_explore_99.py`, `tests/toolbox/test_report_explore_narrowed.py`,
  `tests/toolbox/test_report_explore_fills.py`, `tests/toolbox/test_steps_explore_full.py`
- `tools/test_registry.py`: the variants' and planted Studies' rows

## Done when

- No full-size variant walk is left; each variant's seconds, before and after, in the Answer.
- Every moved test passes at its old assertion.
- The `code-review` skill has run with this ticket as its spec.

## Answer

No full-size variant or planted walk is left: `narrowed-example`, `explored-example-99`,
`planted-models`, `filled-models` and `report-fills-models` are `small` variants, each a rerun of
the small explore walk from its models step, and the resume and edit runs read the new small
effects walk `estimated-small-example`.

Seconds per variant, before (the walk seconds `tests/file_seconds.json` measured for each file's
full-size walk) and after (setup plus call, from one run of the moved tests by node id on
2026-12-14, the small explore walk they rerun from shared with the small walk's own tests):

| File | Before (s) | After (s) |
| --- | --- | --- |
| `test_report_explore_99.py` (0.99) | 626.5 | 4.1 |
| `test_report_explore_narrowed.py` | 383.7 | 7.7 |
| `test_report_explore_fills.py` | 334.3 | 14.3 |
| `test_steps_explore_full.py` fill tests (`planted-models`) | 519.6 (file's walk) | 2.8 |
| `test_end_to_end.py` resume and edit runs | 1082.1 (whole file) | 3.5 |

Every moved test passed at its old assertion in the workflow's runs after the fix phase: the
suite, then the slow tests near the change.

## Comments

- Tests phase: `tests/repo/test_test_registry.py` pins, through `test_registry.WALKS`, `run_tests.walks_read` and the test files' fixture parameters (read by AST, `fixtures_reached`): the five variants (`narrowed-example`, `explored-example-99`, `planted-models`, `filled-models`, `report-fills-models`) registered `small` and no full-size variant or planted walk left (`TODAY_S_WALKS`; any new row only a Workflow's own small walk, one per Workflow, e.g. for the resume runs); the 0.99, narrowed and fills Report files reading `prepared-small-example` and no full walk; `test_steps_explore_full.py`'s three fill tests reaching no `explored_full` while its Period-level test still does; `test_end_to_end.py`'s three resume and edit tests reaching none of its full-walk fixtures, and the file reading `prepared-small-example`. The moved tests' own assertions are unchanged.
- Outside Files: `tests/repo/test_test_registry.py`'s `TODAY_S_WALKS` sizes and its exact-rows test updated to the small variants (an expectation this ticket's behaviour changes), with the pins above added beside them as 05 did.
- Implement: `explore_walks.small_walk_rerun` copies the small explore walk, changes its Run file and goes to its end again (the runner reruns from the models step); `narrowed_written` and `written_at_99` are built on it (the 0.99 rerun keeps the small walk's own decider, `keep_hypotheses_predictors`, and its four hypotheses and costs, where the old 0.99 walk declared one hypothesis and no costs), and `planted_models_of`/`report_fills_models` take the small walk (`explored_small` in `test_steps_explore_full.py`, `example_small` in the fills file; the narrowed file's unused `example_full` is gone). The resume and edit runs read a new small effects walk, `estimated-small-example` (`estimated_small_example`: the small prepared Study, the staffing prepared, effects' run of `example-effects`), through `small_study`/`small_estimated`; the mid-search test drops its unused `prepared`. Registry rows: the five variants `small` with reasons naming the small example, and the new walk.
- Outside Files: `tests/repo/test_run_tests.py`'s full-example shard test no longer expects the fills and narrowed files among the full explore walk's readers (they read the small one now); `test_report_explore_full.py` stands in beside `test_steps_explore_best_run.py`.
- Review fixes (Standards 1, fixed): `walked_study` and `estimated_small_example` share `explore_walks.orders_run_walked` (an ORDERS_RUNS run's before, new run, hand edit, resamples and `go`); each keeps only its prepared Study and its `go`.
- Review (Standards 2, fixed): `small_estimated` now says in its docstring it is effects' run of `small_study`, the run the resume and edit runs compare with; the names mirror the full fixtures `study`/`estimated`, so they stay.
- Review (Standards 3 and 4, declined): `END_TO_END_FULL_FIXTURES`, the pinned test names and that comment are the tests phase's pins; `fixtures_reached` already fails on a renamed test, and this phase does not loosen or rewrite the tests phase's tests.
- Review (Standards 5, checked): ruff finds no unused import in the touched files. (Standards 6, declined): `small=True` is the existing API, only reused.
- Review (Spec a, seconds, deferred to finish): each variant's seconds before and after come from the workflow's runs after this phase; the finish phase writes them in an Answer. The passing of each moved test at its old assertion is likewise that run's evidence.
- Review (Spec b, narrowed search, answered): the search stays off; the small walk's run is made by `example_explore_run`, whose search defaults to "off", so the rerun inherits it; `narrowed_written`'s docstring now says so.
- Review (Spec b, 0.99 inputs, answered): disclosed in Implement; the 0.99 variant is now a rerun of the small walk, as the ticket asks, so it keeps that walk's hypotheses, costs and decider; its assertions are unchanged and the post-phase run checks they hold.
- Finish: Status resolved; Spec a answered by the Answer above (seconds, and the moved tests passing at their old assertions in the post-phase runs). Every review finding is answered above.
