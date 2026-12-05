# Markov blankets and the GGM in explore

Type: task
Status: open
Blocked by: 10, 12, 15, G8

## What to build

12's methods in explore's steps and Report.

- **The blanket per Target** (D21 Q5): a table of the Target's Markov blanket found from the
  data, each member's strength and interval measured again on Validation.
- **A found child of the Target** (D21 Q5, G8): a leakage warning and a Proposal to leave it
  out, through `leakage.py` beside 0.2's checks (v02b-25); never a refusal.
- **The Gaussian graphical model** over explore's number columns (D21 Q8), drawn with 10's
  graph; its sentences say "related once every other number column is adjusted for", never a
  direction or a cause.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`, `eda_helper/leakage.py`
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_leakage.py`

## Implements

D21 Q5, Q8; D29 (the leakage audit it joins).

## Done when

- On the example, each Target's blanket table and the GGM's graph show, and the Report passes
  `report_checks`.
- A planted child of the Target gets the warning and the Proposal.
- `--full` (Report size and the run's time). The new sentences: the beginner reader reads
  them.
- The Definition of done; nothing that ships names a planning record.

## Comments
