# One hook dispatcher

Type: task
Status: resolved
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

## Answer

A Bash call and an Edit each start one Python process for the hooks: `.claude/hooks/dispatch.py`.
Time for the hooks of one call (min of 5, sequential processes, the dev Windows machine):

| Call | Before | After |
|---|---|---|
| Bash `git status` | 0.23 s, three processes | 0.09 s, one process |
| Edit | 0.23 s, two processes | 0.16 s, one process |

## Comments
- Tests (tests phase): `tests/repo/test_codex_hooks.py` runs `.claude/hooks/dispatch.py` as Claude Code does (one process, call on stdin, `$CLAUDE_PROJECT_DIR`) and pins one registered command for each of Bash, PowerShell, Edit, Write and NotebookEdit; a harmless call passing; each refusal through it (protect-main Edit and commit on `main`, local path in a commit, open drift item on push, network code in a Write); the offline let-through message (stderr, exit 1); and the same deny from `codex_hook.py` for one shell call. The registration tests in `test_offline_hook.py` and `test_local_paths_hook.py` now require that the check runs through the dispatcher and is not registered directly.
- Implement: `.claude/hooks/dispatch.py` holds the routing: `shell_refusal` (protect-main, local paths, drift gate, first refusal wins), which `codex_hook.py` now imports instead of its own copy, and `edit_refusal` (protect-main, then the offline check, through a new `offline_hook.refusal(hook)` that `offline_hook.main` also uses); `.claude/settings.json` registers only the dispatcher. Choice left open: the dispatcher stops at the first refusal, as Codex's routing already did, rather than joining every check's reasons; input that isn't JSON passes with a stderr line, exit 1. Timing (min of 5, sequential processes, this Windows machine): Bash `git status` 0.23 s over three processes before, 0.09 s in one after; Edit 0.23 s over two before, 0.16 s in one after.
- Fix: `test_codex_hooks.run_hook` now starts the hook through `export_main.run_in_fresh_python` (the reviewed process site; the call goes in as stdin bytes and `$CLAUDE_PROJECT_DIR` is set inside), so the test file adds no new offline-policy `subprocess` site; its sample local path is built from two strings so the tracked file holds none; two lines over 96 characters in `codex_hook.py` and `offline_hook.py` were wrapped. No assertion changed.
- Review fixes: `run_hook`'s generated code imports `sys` itself rather than relying on `run_in_fresh_python`'s prefix; `dispatch.main` catches `offline_hook.NOT_A_CALL`, the one list of what an unreadable call raises; the three registration tests share `registered_commands(tool)` from `test_codex_hooks.py`; the timings moved into `## Answer`.
- Declined (Standards, let-through wording): the dispatcher's message speaks for every hook on any tool, while `offline_hook.let_through` speaks for the offline check on an edit it can't judge; one text for both would misname one of them.
- Declined (Standards, `shell_refusal`/`edit_refusal` shapes): `shell_refusal` takes `(tool_input, cwd)` because Codex calls it with no Claude call to hand; the offline check needs the tool's name, so `edit_refusal` takes the call; one shape would make Codex build a fake call.
- Declined (Standards, routing in the entry module): the ticket puts the routing in `dispatch.py` for both clients; a third module would only hold `shell_refusal` for `dispatch.py` to re-export.
- Declined (Standards, `offline_hook.refusal` name): it matches `protect_main.refusal` and `local_paths_hook.refusal`, each module's one "why is this call refused"; read with its module, the name says which check.
- Declined (Standards, a `test_dispatch.py`): the file's subject is how both clients' hooks route a call, which the dispatcher tests are; a new file would also need a CI shard timing for no gain.
- Left for the maintainer (Spec, dead entry points): `protect_main.main` and `drift_gate.main` are no longer registered or called; `local_paths_hook.main` and `offline_hook.main` are called only by their tests. Those files are outside this ticket's Files.
