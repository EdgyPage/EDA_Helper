# One hook dispatcher

Type: task
Status: open
Blocked by: -

## What to build

From [T09](../../testing/issues/09-hooks-agents-md-and-the-build-workflow.md).

Claude Code registers one PreToolUse hook, `.claude/hooks/dispatch.py`, which reads the call once
and runs each check that applies to its tool: protect-main, local paths, the drift gate, the
offline check. It shares its routing with `codex_hook.py`, so each check is registered in one
place for both clients. Every refusal and message stays as it is.

## Files

- `.claude/hooks/dispatch.py` (new), `.claude/hooks/codex_hook.py`, `.claude/settings.json`
- `tests/repo/test_codex_hooks.py`, `tests/repo/test_offline_hook.py`,
  `tests/repo/test_local_paths_hook.py` (not the duplicate 09 removes), and any repo test of the
  hooks' registration

## Done when

- A Bash call and an Edit each start one Python process for the hooks; the time of each, before
  and after, in the Answer.
- Every hook test passes, and each refusal is still made, through the dispatcher, with a test.
- The `code-review` skill has run with this ticket as its spec.
