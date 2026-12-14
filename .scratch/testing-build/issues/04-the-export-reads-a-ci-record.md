# The export reads a CI record

Type: task
Status: open
Blocked by: 03

## What to build

From [T05](../../testing/issues/05-the-memory-and-scaling-jobs.md) and
[T09](../../testing/issues/09-hooks-agents-md-and-the-build-workflow.md).

The export can't read CI (it reaches no network). A command the maintainer runs, not repo code,
writes the record: `gh run list` for the commit's push run and the latest nightly run, as JSON,
into a git-ignored file. `tools/export_main.py` reads it and refuses without a passing push run
for the exact commit, or for a later one whose commits since touch no `eda_helper/` file, and a
passing nightly run no older than the last `eda_helper/` change. The command is written where
11 will point AGENTS.md at it (the export's docstring), and the refusal says it.

## Files

- `tools/export_main.py`, `tests/repo/test_export_main.py`
- `.gitignore`

## Done when

- The export refuses with no record, a failed push run, a failed or stale nightly run, and a
  record for another commit, each with a test; it goes ahead on a good record.
- `tools/offline_policy.py` finds no network code in the change.
- The `code-review` skill has run with this ticket as its spec.
