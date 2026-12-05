# Copilot file 00 and the pointers

Type: task
Status: open
Blocked by: 14, 20, 22, 24, 41, 43

## What to build

D43 Q1, Q2 and Q4:

- **00 rewritten for 0.2.0** (D43 Q2): "the twelve files"; index lines P8 to P11, one per new
  file (P10 names file 10, which ticket 46 writes); rules R10 to R13 as D43 Q2 words them; the
  Terms gain the 0.2 words (`CONTEXT.md`). Ids already given never change meaning.
- **The old files' pointers** (D43 Q1): each old file trimmed to make room for its one-line
  pointer; the Run summary taught in 05; the take-away Dashboard in 01.
- **07 and warnings** (D43 Q4): 07 keeps "Fixing a refusal" and gains a short "A warning in the
  run's output" step; its examples cut to the refusals that stay (reading R5); its tasks
  rewritten.
- **Tasks** (D43 Q3): 3 `routing` tasks in 00's set (for R10, R11 and R13); a
  `report_explanation` task in 05's set for the Run summary; 07's tasks rewritten.
  `docs/copilot-eval.md` gives the new counts.

## Files

- `copilot/00-start-here.md`, `01-studies-and-runs.md`, `02-writing-a-run-file.md` (its pointer
  only), `03-a-cleaning-script.md`, `04-answering-proposals.md`, `05-reading-a-report.md`,
  `06-the-causal-graph.md`, `07-fixing-a-refusal.md` (pointers and trims, each under 9,000
  characters)
- `tools/copilot_tasks/00-start-here.toml`, `05-reading-a-report.toml`, `07-fixing-a-refusal.toml`
- `docs/copilot-eval.md`
- `tools/copilot_eval.py` and `tests/repo/test_copilot_eval.py` (`run.model` among the taught
  calls; Comments)

## Implements

D43 Q1 (pointers, 05 and 01), Q2 (00, P8 to P11, R10 to R13), Q3 (routing and Run summary
tasks), Q4 (07's warning step).

## Done when

- The Copilot files' checks pass; a proxy round on 00, 05 and 07's tasks, the scores in the
  Comments.
- The changed files: the beginner reader reads them.
- The Definition of done.

## Comments

**From the stage 2 merge** (2026-12-05): `run.model` is a public name from 03, but the Copilot
evaluation's `PUBLIC_CALLS` leaves it out until `copilot/01-studies-and-runs.md` teaches it:
`tests/repo/test_copilot_eval.py` holds `NOT_TAUGHT_YET = ("model",)`. With 01's rewrite, add
`"model": Run.model` to `PUBLIC_CALLS` and `PUBLIC_METHODS` in `tools/copilot_eval.py`, write its
signature in 01 (the Copilot files test reads it there), and empty `NOT_TAUGHT_YET`.
