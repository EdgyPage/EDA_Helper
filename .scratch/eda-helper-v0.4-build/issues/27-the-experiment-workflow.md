# The experiment Workflow

Type: task
Status: open
Blocked by: 03, 06, 15, 20, 22

## What to build

D37 as a Workflow, made from explore's and effects' functions as describe was: no
Split (G6); every declared hypothesis answered once, with Holm's adjustment; everything else
marked exploratory; each Factor's levels by `best_level.py`, adjusted by the Factors and
blocks; the checks first; the Factor clause ("Since <factor> was assigned at random, ...")
allowed in `wording.py` for a Factor only, and the intent-to-treat wording.

## Files

- eda_helper/steps_experiment.py
- eda_helper/report_experiment.py
- eda_helper/wording.py
- tests for each

## Implements

D37 Q8 to Q12; D48.

## Done when

- A synthetic factorial run reads end to end; causal words appear only inside the Factor clause.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

