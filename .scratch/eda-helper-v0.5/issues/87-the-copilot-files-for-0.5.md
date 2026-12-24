# 87: The Copilot files for 0.5, and the tasks that measure them

Type: task
Status: open
Blocked by: 66, 90

## What to build

The user, 2026-12-23: "readd any copilot testing, etc. as new tickets or reorient old ones, whichever
works". No Copilot ticket was open, so this follows 0.4's [32](../../eda-helper-v0.4-build/issues/32-copilot-files-02-05-and-08.md),
[34](../../eda-helper-v0.4-build/issues/34-copilot-file-00-and-pointers.md) and
[39](../../eda-helper-v0.4-build/issues/39-copilot-content-complete.md).

0.5's tickets changed single lines of the Copilot files. Bring every file up to what 0.5 does, from
`CHANGES.md`'s 0.5.0 section, line by line: for each line, which file should know it, what that file
says now, and what it should say. List that table in the Comments. On 2026-12-23 a search of the files
and tasks found these gaps, and there will be others:

- **The search's rounds:** `suite.rounds` and its four values, what each rules out, and a Target whose
  search stopped (08, 20 and 16). No task asks about it.
- **"What explore ruled out"** in the Report, and the record's classes: no relation found, redundant,
  interaction-only, uncertain (05, 18 or a new file). No file names it.
- **The new Predictor lists:** each screen's list, kNN's `reduced`, a Family's one list, how to pin one,
  and when a list is taken (20). No task asks about one.
- **The leaderboard's size columns,** the size groups and each model's smallest list (18 or 25).
- **A Model card** with importance not measured, a fit that didn't converge, or kNN's space (19).
- **Effects:** a Node's count, happened and hours; ids written two ways; what is left out for time; a
  Segment with no estimate (06, and the file that reads an effects Report).
- **The Run plan** and where a changed run goes on from (01, 02 and 08).

Write to `docs/agents/instruction-rules.md`. A file over its 9,000 characters is split, never cut.

**Tasks first.** For each file whose teaching changes, write its new `held_out` tasks before the file is
edited, then its `dev` tasks. Each thing in the list above has at least one of each. A Report task reads
a Report the current Toolbox makes: make the evaluation's Reports again where they are older. Drop or
correct a task that asks for something 0.5 no longer does, and say why.

## Files

- `copilot/`, `tools/copilot_tasks/`, `docs/copilot-eval.md`'s counts, file 00's Index and Terms, file 24,
  and the tests in `tests/repo/test_copilot_files*.py` and the evaluation's own.
- Not the Toolbox. A fault found in it goes in the Comments for the maintainer.

## Done when

- Every line of 0.5.0 in `CHANGES.md` has its row in the table, taught or marked as needing nothing.
- Each public name, Run file key and value the files give exists: the tests that hold that pass.
- The beginner reader has read the changed files, and its report is linked here.

## Comments

- 2026-12-24, maintainer. Built beside 89, which may still reword a Report page: teach what a section
  is for and how to read it, and quote its words only where a task's answer needs them. From 66: 73's
  stop 15 and 51's stop 14 are about Copilot files, and are this ticket's.
