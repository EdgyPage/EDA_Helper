# Copilot file 00, the pointers and the evaluation's counts

Type: task
Status: open
Blocked by: 42, 43, 46, G16

## What to build

The Copilot files' index for 0.3.0, as G16 lays it out.

- **00 rewritten for 0.3.0**: its index and rules for what 0.3 teaches; the Terms gain 0.3's
  glossary words (02); ids already given never change meaning.
- **The old files' pointers**: a one-line pointer wherever an untouched file's reader now needs
  one of the changed files, each file trimmed to stay under 9,000 characters.
- **The evaluation's counts**: `docs/copilot-eval.md` gives the new task counts; any routing
  task 00's new rules need joins 00's set.

## Files

- `copilot/00-start-here.md`, and `copilot/01-studies-and-runs.md`, `03-a-cleaning-script.md`,
  `04-answering-proposals.md`, `07-fixing-a-refusal.md`, `09-graphs-and-notes.md` (pointers
  only)
- `tools/copilot_tasks/00-start-here.toml`
- `docs/copilot-eval.md`

## Implements

G16 (with D43's layout as the form).

## Done when

- The Copilot files' checks pass; each file under 9,000 characters.
- The changed text: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **Simulated Copilot rounds** (the user, 2026-12-08): "the Copilot files' checks pass" is not enough on its own. Write each new task before tuning its file. Run arm C rounds on the dev tasks while tuning (`tools/copilot_eval.py`, with the copilot-proxy on Haiku, as `docs/copilot-eval.md` describes). Then run and score a held-out round of arms C and R for each file this ticket changes, record each round, and write its pass rate here. Each rate must be no lower than the file's rate at the last export.
