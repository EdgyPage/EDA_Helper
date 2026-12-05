# Copilot file 08, choosing models

Type: task
Status: open
Blocked by: 26, 30, 32, 35

## What to build

D43 Q1 and Q3: `copilot/08-choosing-models.md`, under 9,000 characters, written to
`docs/agents/instruction-rules.md`, teaching `suite.only` (names or "best", and that "best" re-runs
the best of each family in the earlier run's top 10), `suite.settings` and their warnings,
`suite.leaderboard`, `columns.fills`, and reading the Model library page. (`suite.search` and
`suite.pin` are 0.3 and left out.)

- **Its tasks first** (D43 Q3): `tools/copilot_tasks/08-choosing-models.toml`, 6 tasks (3
  `held_out`, 3 `dev`), kind `run_file_edit`, written before the file is tuned.
- **Measured** with `tools/copilot_eval.py` and the Copilot proxy (`docs/copilot-eval.md`).

## Files

- `copilot/08-choosing-models.md` (new)
- `tools/copilot_tasks/08-choosing-models.toml` (new)

## Implements

D43 Q1 (file 08), Q3 (its six tasks); D10, D11, D28 Q14 and round 9's Q8 as taught.

## Done when

- The Copilot files' checks pass (size, instruction rules, glossary words, no planning words).
- A proxy round scores the six tasks with and without the file, the scores in the Comments.
- The file is what a user loads: the beginner reader reads it.
- The Definition of done.

## Comments
