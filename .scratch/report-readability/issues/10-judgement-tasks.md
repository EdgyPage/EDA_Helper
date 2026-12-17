# Tasks that need judgement

Type: task
Status: claimed
Blocked by: 11

## What to build

Every view answered all 30 tasks right in rounds 0 to 2, so those tasks can no longer separate a
good design from an adequate one ([D32](../decisions.md#d32---designs-compete-on-harder-tasks-read-by-every-persona)).
Write a second set per Report, graded without a model as the first is (a number, a name or yes
or no), in `tools/report_tasks/<report>.judge.toml`. The tasks follow 07's format, plus
`switch_to` (11) on a switch task.

- **For each persona and Report, three or four tasks** a reader gets right only by reading
  with care. Across a persona's tasks, use these kinds:
  - **held or not:** which finding failed to hold on the Confirmation part, or whether a named
    one held (answered from the Confirmation part, not the earlier estimate);
  - **how sure:** an interval's lower or upper bound, or the rows a finding rests on;
  - **contradiction:** whether two pages, or a Headline and its table, agree (yes or no);
  - **two pages:** an answer that needs a number from one page and a fact from another;
  - **trap:** a number where the first one a reader sees is not the answer, such as the earlier
    estimate beside the Confirmation one, or a mean beside a median;
  - **next step:** the next run or Lead the Report points to (a name);
  - **switch:** the persona starts in its own view, and the answer is only in a deeper one
    (`switch_to`, 11). Examples: the ops manager reads a Brief finding, then the interval that
    the Brief folds, in Decide; the logistics director reads a Decide finding, then the
    Artifact behind it, in Evidence; the analyst reads Evidence, then says whether the Brief
    states the same finding without a stronger claim (yes or no). Each persona has at least one
    switch task on each Report ([D33](../decisions.md#d33---switching-views-is-measured)).
- **Each task fits its persona's question and time** (`.claude/agents/report-reader.md`): the
  ops manager's are about the floor and answerable in 5 minutes, and so on for the others.
- **Answers come from the frozen baseline** (`Prototype/report-readability/baseline/`, D25):
  the same pages, the same numbers. A task about a contradiction names one the baseline
  really holds; r0.md lists several.
- **Every answer stays reachable** in the round-2 pages
  (`Prototype/report-readability/views/r2/practice/`), so the views can be graded on them.

## Files

- `tools/report_tasks/run-describe-orders-1.judge.toml`,
  `run-explore-order-value-1.judge.toml`, `run-effects-staffing-1.judge.toml`
- `tests/repo/test_review_output.py`

## Done when

- `test_every_baseline_task_grades_right_against_its_frozen_run` reads both sets: each new task's
  `from` resolves on a reader's page, and each number or name answer is on those pages.
- Each persona has at least three new tasks on each Report, together using at least four of
  the seven kinds, one of them a switch; each task's comment line names its kind.
- The `code-review` skill has run with this ticket as its spec.

## Answer

## Comments

- The frozen baseline is git-ignored; in this worktree `Prototype/BASELINE.txt` (also ignored)
  points the baseline test at it, so `test_every_baseline_task_grades_right_against_its_frozen_run`
  runs here rather than skipping. Round 2's pages, for checking each answer stays reachable, are
  in the main checkout's `Prototype/report-readability/views/r2/practice/`.
