# The export reads a CI record

Type: task
Status: resolved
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

## Comments

- Tests phase: `tests/repo/test_export_main.py`'s "The CI record" section (14 tests: no record, failed or running push run, failed, missing, latest-failed and stale nightly, another commit, an earlier commit with and without a Toolbox change since, a commit dev doesn't hold, a good record, the record git-ignored, the command in the docstring and refusal) test the seam `export_main.export(repo, when)` reading `repo / export_main.CI_RECORD`, the JSON array `gh run list --json workflowName,event,headSha,status,conclusion,createdAt` prints (workflows "dev"/push and "nightly"), and `export_main.CI_RECORD_COMMAND`, the command, which the docstring and each refusal quote. Nightly freshness is judged against the date of dev's last commit touching `eda_helper/`. The `repo` fixture now writes a passing record (git-excluded in the synthetic repo), and `test_a_refused_build_leaves_main_as_it_was` rewrites it for its new commit.
- Implement phase: `tools/export_main.py` gains `check_ci_record` (split into `check_push_run` and `check_nightly_run`), run in `export()` after the drift check, reading `.ci.json` (git-ignored in `.gitignore`), written by `CI_RECORD_COMMAND`, `gh run list -L 200 --json workflowName,event,headSha,status,conclusion,createdAt > .ci.json` (the short name keeps the docstring's line within 96). Choices left open: the newest dev push run on dev's history counts (so a failed or running run for dev's commit refuses even when an earlier one passed); the latest nightly by `createdAt` counts, of any event, and must be completed and successful; a nightly is fresh when it started no earlier than the committer date of dev's last `eda_helper/` commit; the record may be UTF-16, as PowerShell's `>` writes it; a malformed record refuses with the command.
- Review fixes: the record's runs are now a frozen `CiRun`, built once by `read_ci_record` (via `ci_run_from`), which refuses with the command a run missing a field the command asks for, one not text, or a start that isn't a zoned time (Standards #5, Primitive Obsession); `holds`/`passed`/`latest`/`outcome` became `is_ancestor`, `CiRun.has_passed`, `latest_run_of` and `CiRun.outcome` (written with an `if`), the two filters share `runs_of`, and the decode and JSON refusals no longer pass a sentinel (Standards #1-4). Spec (c): a push run for dev's own commit is now preferred, so a newer failed run of an older ancestor no longer blocks it. Declined: the committer-date freshness rule (Spec, noted only) stays, since dev is never rebased once pushed and `%cI` is what git keeps; the offline policy finds only the file's existing `subprocess` sites, no network code.
