# The Copilot evaluation

Type: task
Status: open
Blocked by: 05, 21, 33

## What to build

The copilot-proxy evaluation, ported lean from SQL-Composer (`../SQL-Composer/tools/copilot_eval.py`,
`copilot_eval_tasks.py`, `../SQL-Composer/docs/copilot-eval.md`) and adapted to EDA Helper: tasks
per Copilot file, split dev and held-out, answered by the `copilot-proxy` agent on Haiku, with
SQL-Composer's memo and ledger. Three arms: C (the task's file loaded), R (routing from file 00)
and A0 (nothing loaded, a baseline). Scoring by kind: a Run file edit passes ticket 05's Run file
check; a Cleaning script runs on synthetic Raw data in a sandbox and returns its Lineage record
(ticket 33); notebook code calls public names only; a Report explanation passes when every number
it gives is in the Report, it uses no banned wording (ticket 21) and it cites an Artifact id. It
reaches no network. Required before an export when `copilot/`, a public name or the Run file's
shape changed since the last export; otherwise on demand; it passes when the held-out pass rate
doesn't fall below the last export's. The drift kind `copilot` is added to the drift reviewer.
Tasks are kept one task file per Copilot file (so tickets 50 and 51, which write them beside
their Copilot files, never share one); this ticket writes the harness, the scoring, the layout
and a sample task per kind.

## Files

- `tools/copilot_eval.py` (the harness and scoring), and the task folder with its sample tasks
- `docs/copilot-eval.md`
- `.claude/hooks/drift-reviewer.md` (the `copilot` drift kind only; if this session is refused
  edits under `.claude/`, write the change to the ticket's Comments for the user to copy)
- `tests/repo/test_copilot_eval.py`

## Implements

v1-28 Q115 (the lean port: tasks, dev and held-out, Haiku, memo and ledger, arms C, R, A0,
scoring by kind), Q116 (when it is required, what passing is, the `copilot` drift kind); the v1
map's ported rules (the copilot-proxy simulation); `CLAUDE.md` (the Copilot proxy agent).

## Done when

- Tests hold each scorer on a passing and a failing planted answer per kind, that the harness
  makes no network call (the test-run trap), and that the export check fires when `copilot/`
  changed since the last export.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`.
