# Copilot files 05 and 06

Type: task
Status: open
Blocked by: 31, 33, 39, G16

## What to build

Reading 0.3's Reports taught, as G16 lays it out, tasks written before each file is tuned.

- **05, reading a Report**: the search's path and the leaderboard with the plain fit;
  interactions and their Segment column; permutation importance, model curves and learning
  curves; conformal coverage; decisions from error costs; unusual rows and drift; the Markov
  blanket and the Gaussian graphical model; a p-value written last, after the interval and n.
- **06, the Causal graph**: the data's blanket beside the drawn graph's, and "what if" inside
  "If the drawn graph is right".
- Each file under 9,000 characters; each new task in its file's task set.

## Files

- `copilot/05-reading-a-report.md`, `copilot/06-the-causal-graph.md`
- `tools/copilot_tasks/05-reading-a-report.toml`, `tools/copilot_tasks/06-the-causal-graph.toml`

## Implements

D25 Q7, Q8; D26 Q7, Q8; D32 Q13 to Q15; D33 Q18; D34 Q22; D31 Q10 to Q12; D21 Q5, Q7, Q8;
D47 Q11; G16.

## Done when

- The Copilot files' checks pass; each file under 9,000 characters.
- The changed text: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **Simulated Copilot rounds move to 0.4's release check** (the user, 2026-12-08): this ticket keeps only the Copilot files' structural checks and its tasks (each new task in its file's task set). The simulated rounds for every Copilot file 0.3 and 0.4 change run once, in 0.4's release check (`.scratch/eda-helper-v0.4-build/issues/35-the-0.4-release-check.md`).
