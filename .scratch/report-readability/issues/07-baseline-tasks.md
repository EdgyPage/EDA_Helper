# The baseline's tasks

Type: task
Status: resolved
Blocked by: 03, and the maintainer's run of `study` into the main checkout's
`Prototype/report-readability/baseline/`

## What to build

The persona tasks every round grades ([D08](../decisions.md#d08---the-baseline-reports),
[D11](../decisions.md#d11---personas-do-tasks-not-open-review)), written against the frozen
baseline 03's `study` made ([D25](../decisions.md#d25---the-baseline-is-made-between-two-tickets)).

- **The tasks.** In `tools/report_tasks/`, one file per baseline Report (describe, explore,
  effects), in 02's format: three or four for each persona on each Report, written for the
  role (ops manager on effects: "Does more staff on shift mean fewer late orders, and by about
  how much?"), each graded from the frozen run's `publication.json` or packet. Some answers are
  on the Report overview, some deep in a Topic; at least one per Report sits on a page that
  draws no figure today. A task has one right answer a reader could reach from the page; one
  that needs the packet's files is the analyst's alone.
- **Frozen.** Add a `baseline` row per Report to the log's Prototype pages table, with the
  commit `made.json` records.

## Files

- `tools/report_tasks/` (describe, explore, effects)
- `.scratch/report-readability/decisions.md` (the Prototype pages rows)

## Done when

- Every task grades right against its own frozen run: a check run on this computer, since the
  frozen runs are git-ignored; its output is quoted in the Answer.
- A repo test reads every task file in 02's format.
- The `code-review` skill has run with this ticket as its spec.

## Answer

The three task files are in `tools/report_tasks/` (`run-describe-orders-1.toml`,
`run-explore-order-value-1.toml`, `run-effects-staffing-1.toml`: 10 tasks each, 3 or 4 a
persona), and decisions.md's Prototype pages table has one `baseline` row per Report, frozen at
commit d3762c5, the commit `made.json` records. The check, run on this computer against the
frozen baseline the worktree's `Prototype/BASELINE.txt` names (2026-12-17, after the review
fixes): each task's `from` resolves on a reader's page, and each number or name answer is on
the pages its `from` sits on, graded by `review_output`'s own grader:

```
$ .venv/Scripts/python -m pytest -n 0 -p no:cacheprovider \
    tests/repo/test_review_output.py::test_every_baseline_task_grades_right_against_its_frozen_run \
    tests/repo/test_review_output.py::test_the_prototype_pages_table_freezes_each_baseline_report_at_a_commit \
    tests/repo/test_review_output.py::test_each_baseline_report_has_its_tasks_for_every_persona
collected 3 items

tests\repo\test_review_output.py ...                                     [100%]

============================== 3 passed in 2.37s ==============================
```

## Comments
- Maintainer, before the build (2026-12-17): the baseline is made. `study` ran at `d3762c5`
  (the tutorial's Split, seed 2024, D26) into the main checkout's git-ignored
  `Prototype/report-readability/baseline/`, whose full path is in this worktree's
  `Prototype/BASELINE.txt`: `practice/` holds the Study's five runs (prepare orders and
  staffing, describe, explore `run-explore-order-value-1` on order_value and late, effects),
  `review/` the marked copy, `made.json` the record. The task files are named for the run
  folders `mark` groups pages under (`run-describe-orders-1`, `run-explore-order-value-1`,
  `run-effects-staffing-1`). Read the frozen runs; never write into that folder or run
  `study` again.
- Tests phase (2026-12-17): `tests/repo/test_review_output.py` gains
  `test_each_baseline_report_has_its_tasks_for_every_persona` (the three files, 3 or 4 tasks a
  persona, through `read_tasks`), `test_the_prototype_pages_table_freezes_each_baseline_report_at_a_commit`
  (one `baseline` row per Report in decisions.md, naming a commit) and
  `test_every_baseline_task_grades_right_against_its_frozen_run` (skipped where the git-ignored
  baseline is absent: the row's commit is `made.json`'s; each `from` resolves on a reader page;
  each number or name answer is on the rendered pages, or for the analyst also the packet; one
  task per Report on a page with no `<figure>`); the existing format test still reads every file.
- Implement (2026-12-17): wrote `tools/report_tasks/run-describe-orders-1.toml`,
  `run-explore-order-value-1.toml` and `run-effects-staffing-1.toml` (10 tasks each: 3 or 4 a
  persona, read off the frozen pages; the figureless ones on Data quality, Groups of rows
  alike, Hypothesis testing, Robustness, Confirmation and the overviews) and three `baseline`
  rows, round 0, view evidence, commit d3762c5, in decisions.md's Prototype pages table; the
  three tests pass against the frozen baseline (not skipped). Choices: every answer is on a
  page, so no task needs the packet; number answers are kept positive ("give the fall"),
  since `review_output.py`'s `NUMBER` (and the test's) reads the pages' U+2212 minus `−0.9`
  as 0.9, a grading gap left for the maintainer, outside this ticket's Files.
- Review fixes (2026-12-17), each finding fixed or answered:
  - Standards 1 (a second `NUMBER`, a second grader): fixed; the grading test drops its
    `NUMBER` and `_holds` and grades with `review_output._verdict_of`, the grader a round uses.
  - Standards 2 (`_holds` returns True on yes-no): fixed; the call site skips a yes-no task's
    answer after checking its `from`, and the test's docstring says why.
  - Standards 3 (`_pages_of` and the bare `publication["topics"]`): fixed; the `from` is parsed
    once (`_publication_key`), the frozen run's `topics` and `overview` are checked to be there,
    and the page lookup is one method. A key under neither already gives no page, which fails.
  - Standards 4 (`_baseline_rows` drops a malformed row): fixed; it checks the table's header
    and separator and fails on a row of the wrong cell count, and returns rows by column.
  - Standards 5 (paths): nothing to fix, as the reviewer found.
  - Smells: `_baseline` is now `_baseline_folder`; `COMMIT` is now `FROZEN_AT`, matching
    "commit <hash>" in the Why cell only; the three `published_folder` calls and the inline
    orchestration are one `_FrozenRun` holder. Declined: `BASELINE_REPORTS` stays, since the
    test names the Reports it expects rather than reading them from the files it checks.
  - Data, and Spec (c) on `ops-staff-late`: the request keeps the ticket's question verbatim
    ("Does more staff on shift mean fewer late orders, and by about how much?") and adds the
    contrast it is graded on; the effects page says "changes the share ... by −0.9 percentage
    points", so the fall 0.9 is on the page. The U+2212 gap in `review_output.NUMBER` stays the
    maintainer's (outside Files).
  - Spec (a), the empty Answer: fixed; the check's output is quoted in the Answer. Status stays
    `open` for the finish phase. No analyst-only task: every answer is on a page, as allowed.
  - Spec (a), presence anywhere on the pages: tightened; a number or name answer must now be on
    the pages its `from` sits on (plus the packet for the analyst), not anywhere in the Report.
- Maintainer, after the build (2026-12-17): `review_output.NUMBER` now reads the Report's
  U+2212 minus as a minus, so `ops-staff-late` asks for the change (negative for a fall) and
  its answer is -0.9, as the effects page writes it; the grader no longer reads a fall as a rise.
