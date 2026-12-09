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

- **Simulated Copilot rounds move to 0.4's release check** (the user, 2026-12-08): this ticket keeps only the Copilot files' structural checks and its tasks (each new task in its file's task set). The simulated rounds for every Copilot file 0.3 and 0.4 change run once, in 0.4's release check (`.scratch/eda-helper-v0.4-build/issues/35-the-0.4-release-check.md`).
