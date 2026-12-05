# Choosing models: `suite.only` and "best"

Type: task
Status: open
Blocked by: 18, 48, G4

## What to build

D10, with D01 Q5 and Q6 as D10 changed them, and round 9's Q8 rule (D10's Comments):

- **`suite.only` as a list** (ticket 11's key): the run fits only the named models, every other
  default skipped; a model that fits no Target is skipped, saying why (reading R5).
- **`suite.only: "best"`:** from the earlier run G4 names, the best of each family in that
  run's top `suite.leaderboard` per Target (D10's Comments, widening D10's "top 3"); refused when
  that run's Targets or Predictors differ, naming the differences. The Run plan says which run
  and which models.
- **Reruns:** a change to the choice reruns from the models step on (ticket 11 made the models
  step's fingerprint read it).
- **The Report** opens with "This run fit 3 of 25 models: ...", and every comparison names only
  the models fitted; the leaderboard (ticket 48) ranks only them.
- **Leads** are still found, worded "among the 3 models fit" (reading R6).

## Files

- `eda_helper/steps_explore.py`, `eda_helper/run_plan.py` (the earlier run's lookup and its
  refusal), `eda_helper/report_explore.py`, `eda_helper/leads.py`
- `tests/toolbox/test_steps_explore.py`, `test_run_plan.py`, `test_report_explore.py`,
  `test_leads.py`

## Implements

D10 and its Comments (round 9's Q8); D01 Q5, Q6 as D10 settles them.

## Done when

- A narrowed run fits exactly its list; a "best" run fits each family's best from the earlier
  run's top 10; a "best" run against an earlier run with other Targets is refused, naming them.
- Changing `suite.only` reruns from the models step only (a test reads which steps ran).
- The opening sentence, the Lead wording, the warning and the refusal: the beginner reader
  reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
