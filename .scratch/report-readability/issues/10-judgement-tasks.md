# Tasks that need judgement

Type: task
Status: resolved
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
- Tests phase: `tests/repo/test_review_output.py` pins the judge set through `review_output`'s task reader (`read_tasks`, `_tasks_of`, `render`, `_verdict_of`): `test_every_baseline_task_grades_right_against_its_frozen_run` now reads both sets (judge file required, ids unique across sets); `test_each_baseline_report_has_judge_tasks_of_four_kinds_for_every_persona` (3-4 per persona per Report, the comment line right above each `[[task]]` reads `# <kind>: <why>` with kind one of `JUDGE_KINDS`, switch_to given exactly on a switch task and deeper than the persona's own view but for the analyst, one switch per persona per Report, four kinds per persona across Reports); `test_every_judge_answer_stays_reachable_in_the_round_two_views` (round 2 beside the baseline, `views/r2/practice/`; number and name answers in the switch_to view, else the persona's own).
- Implement phase: wrote the three `tools/report_tasks/<report>.judge.toml` files, 31 tasks: 3 for the ops manager and 4 for the analyst on each Report, and 3 or 4 for the logistics director. Each persona has one switch per Report. The ops manager and director switch one view deeper (Brief to Decide, Decide to Evidence), and the analyst switches from Evidence to the Brief with a yes-no claim check. Choices the ticket left open: describe has no Confirmation part, so its set has no held-or-not task. The contradictions are three that r0 names (missing patterns cover 421 of 422, the collinearity caption against its flag, Effect estimation against Graph checks' blanket) and one found in the baseline: the overview says gradient_boosting (full) comes first on Confirmation, but that table shows gradient_boosting (pruned) at 49.17. Two describe tasks ask for a share from 0 to 1, tolerance 0.0005, because the baseline prints shares (0.1888) where round 2 prints percents (18.9%), and one answer has to grade right on both.
- Review fixes: one `_judge_file(report)` now finds and checks the judge file for all three tests. One `_answer_text` builds the text a reader finds an answer in, for both the frozen grading test and the round-two test. `_kinds_named` keeps only the first comment line. `_round_two` is renamed `_round_two_pages`. The judge files say "round 0's scorecard" in place of "(r0)". The fourth contradiction is checked against the frozen `confirmation.html`: gradient_boosting (pruned) 49.17 against (full) 49.78. No assertion was changed.
- Declined (Standards 3): the tasks and kinds are paired by position. tomllib keeps the file's `[[task]]` order, and the length assert fails on any mismatch, so keying by id would only parse each id a second time.
- Declined (Standards 5): `review_output` has no name for the judge set, since it takes any set's name from the filename. `JUDGE` is the only spelling the tests need, not a second one.
- Declined (Standards 6, skip half): `_baseline_folder()` returns a path and never raises, so an absent round 2 skips the test and does not fail collection.
- Declined (Standards 8, 9): the header comments are each file's own notes for its reader. Giving `Task` a `kind` field would change `tools/review_output.py`, which is outside this ticket's Files, and D32 puts the kind in the comment line.
