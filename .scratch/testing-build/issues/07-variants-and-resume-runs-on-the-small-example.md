# Variants and resume runs on the small example

Type: task
Status: open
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
