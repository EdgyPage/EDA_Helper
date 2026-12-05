# The confidence level in words

Type: task
Status: open
Blocked by: 10, 13, 14, 16

## What to build

D49 Q12 (round 9's recommendation, taken by the user): every place a Report, a graph, the
guide or the Copilot files says the level, said from the run's level.

- **One function** in `wording.py` that writes the level ("95% interval", "99% interval",
  "judged at 1%"); its row goes in this ticket's Comments for the one-function table.
- **The Report's opening** states the level once, beside the Split: "Every interval here is a
  99% interval; a claim is judged at 1%."
- **Every "95% interval"** in the Report shell, the Workflow Reports and the charts' captions
  written from the level.
- **The guide and the Copilot files** say "the run's confidence level, 95% unless the
  Objective sets another"; a new guide entry, `confidence-level.md`, explains the level, what
  follows it and how the resample count follows it (D49 Q10, Q11).

## Files

- `eda_helper/wording.py`, `report.py`, `report_explore.py`, `report_effects.py`,
  `charts_distributions.py`, `charts_findings.py`, `notebooks.py`
- `docs/guide/confidence-level.md` (new), and every existing `docs/guide/` entry that names the
  95% level (about 80)
- `copilot/05-reading-a-report.md`, `copilot/06-the-causal-graph.md` (each still under 9,000
  characters)
- `tests/toolbox/test_wording.py`, `test_report.py`, `test_report_explore.py`,
  `test_report_effects.py`, `test_charts_distributions.py`, `test_charts_findings.py`,
  `test_workflow_notebooks.py`

## Implements

D49 Q12 (round 9).

## Done when

- A run at 0.99 writes "99%" everywhere a run at 0.95 writes "95%", and no Report sentence
  writes a level it didn't run at (a test reads each Report for "95%" at 0.99).
- The guide's and Copilot's checks pass.
- The Report's opening, the new entry and the changed Copilot lines: the beginner reader reads
  them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- From the maintainer's question round (Q4, the user, 2026-12-05): a summary graph's "rows
  drawn" and "left out" (`charts_distributions.py`'s Source line) say what they count, such as
  "drawn from 48,210 orders; 312 left out (missing order_value)": the Unit's noun where the run
  has one, else "rows", and the reason rows were left out. This ticket owns
  `charts_distributions.py`, so it carries this change.
- From ticket 13's builder (maintainer, 2026-12-05): `charts_findings.py` still computes its
  Wilson interval at a fixed 0.95, whatever the run's level. This ticket owns that file, so it
  passes the run's level through, as ticket 13 did for every other interval.
