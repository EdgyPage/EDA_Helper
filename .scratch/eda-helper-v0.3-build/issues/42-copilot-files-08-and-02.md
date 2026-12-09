# Copilot files 08 and 02

Type: task
Status: open
Blocked by: 31, 39, G16

## What to build

The Run file's 0.3 keys taught, as G16 lays them out, tasks written before each file is tuned
(D43's way).

- **08, choosing models**: `suite.search`, `suite.pin`, `suite.budget`, `suite.interactions`,
  `suite.fit_weights`, `suite.coverage`, the names for what runs only when named (G2), and
  reading the leaderboard and the search's path.
- **02, writing a Run file**: `objective.costs`, `effects.what_if` and the feature requests
  (G2).
- Each file under 9,000 characters; each new task in its file's task set.

## Files

- `copilot/08-choosing-models.md`, `copilot/02-writing-a-run-file.md`
- `tools/copilot_tasks/08-choosing-models.toml`, `tools/copilot_tasks/02-writing-a-run-file.toml`

## Implements

D23 Q21, Q22; D25 Q1, Q5, Q8; D26 Q4; D33 Q17; D34 Q19; D21 Q7; G2, G16.

## Done when

- The Copilot files' checks pass; each file under 9,000 characters.
- The changed text: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).

- **Simulated Copilot rounds** (the user, 2026-12-08): "the Copilot files' checks pass" is not enough on its own. Write each new task before tuning its file. Run arm C rounds on the dev tasks while tuning (`tools/copilot_eval.py`, with the copilot-proxy on Haiku, as `docs/copilot-eval.md` describes). Then run and score a held-out round of arms C and R for each file this ticket changes, record each round, and write its pass rate here. Each rate must be no lower than the file's rate at the last export.
