# Copilot files 10 and 11

Type: task
Status: open
Blocked by: 33, 44, 45, G16

## What to build

A run's models afterwards, describe and comparing runs, taught for 0.3 as G16 lays them out,
tasks written before each file is tuned.

- **10, a run's models afterwards**: the prediction table's prediction interval,
  `prediction_set` and `decision` columns, and the new `uncertain_because` reason.
- **11, describe and comparing runs**: describe's Gaussian graphical model, unusual rows and
  drift; the paired difference, and the sentence when it can't be made.
- Each file under 9,000 characters; each new task in its file's task set.

## Files

- `copilot/10-a-run-s-models-afterwards.md`, `copilot/11-describe-and-comparing-runs.md`
- `tools/copilot_tasks/10-a-run-s-models-afterwards.toml`,
  `tools/copilot_tasks/11-describe-and-comparing-runs.toml`

## Implements

D33 Q18; D34 Q22; D46 Q2; D45 Q23, Q24; G16.

## Done when

- The Copilot files' checks pass; each file under 9,000 characters.
- The changed text: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **Simulated Copilot rounds** (the user, 2026-12-08): "the Copilot files' checks pass" is not enough on its own. Write each new task before tuning its file. Run arm C rounds on the dev tasks while tuning (`tools/copilot_eval.py`, with the copilot-proxy on Haiku, as `docs/copilot-eval.md` describes). Then run and score a held-out round of arms C and R for each file this ticket changes, record each round, and write its pass rate here. Each rate must be no lower than the file's rate at the last export.
