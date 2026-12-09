# The guided search in explore's models step

Type: task
Status: open
Blocked by: 10, 11, 12, 16, 17, 23, 24, 29, 36, G4, G5 (37 dropped by the user, 2026-12-09: after explore's split it shared only the models step's module; built beside 35 and 37, merged by hand)

Blocked by 37 for `steps_explore.py` and `report_explore.py`.

## What to build

D25, D23, D22 and D24 wired: `suite.search` runs 17's engine over every variant 0.3 built.

- **The setting** (D25 Q1, G4): "off" is the plain fit only; "default" the guided search at the
  default budget; "overnight" at the overnight budget, with G4's additions. `suite.pin` fixes a
  model's choices and that model skips every stage.
- **The stages' options**, handed to 17's engine (D25 Q2):
  1. fills (29);
  2. rote features, on or off as a block per column type (07 to 09, as G5 settles);
  3. interactions: none, the top 10 or the top 25 (28's kept ones, as G5 settles);
  4. Predictor lists: full, pruned, elastic net's or the Markov blanket (12), each with or
     without its reduction (24), and target encoding at 50 levels or at 10 (08);
  5. class balance, for a class Target whose smallest class is under 20% (11): none, balanced
     weights with the prior shift, or the rare-class sample; SMOTE only when named;
  6. every model the run may fit, over its settings' ranges, by 23's halving.
- **The plain fit** is always fitted beside; the coefficients the Report reads come from it
  (D23 Q22, D01 Q30). Chances are repaired after reweighting and checked, the calibration
  chart showing both curves (10). `suite.fit_weights` and row selection when named (11, with
  34's unusual rows).
- **The leaderboard** (D25 Q8, v02b-48) over the search's candidates: the top
  `suite.leaderboard`, each with its Validation score and interval, family and stage choices;
  each family's best; candidates tied with the winner and "the top 6 are within each other's
  intervals; the Validation part can't rank them"; the lone-winner sentence; every candidate in
  a Data packet table.
- **Confirmation** (D25 Q8, reading R7): scored once for the winner, the best of each other
  family in the top 10 and the plain fit, all "Checked on Confirmation", on the same Unit
  resamples, so differences have paired intervals; where the winner's gain over the plain fit
  has an interval that includes 0, "the search's gain wasn't confirmed: the plain fit does
  about as well on the Confirmation part". The winner stays the one chosen on Validation.
- **Real rows only** (D23 Q22): every n, test and interval counts real rows.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`, `eda_helper/suite_models.py`,
  `eda_helper/segments.py` (`best_models_of`, if the choice lives there)
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_suite_models.py`,
  `test_segments.py`
- `docs/guide/leaderboard.md` (the plain fit and the stage choices)

## Implements

D25 Q1, Q2, Q8; D23 Q20, Q21, Q22; D22; D24; D10's Comments (the leaderboard rule); D01 Q27,
Q30; G4, G5.

## Done when

- On the example at "off" and at "default", the Report passes `report_checks`.
- A planted variant that helps wins and is confirmed; a planted lone winner gets its sentence.
- A planted SMOTE run counts real rows only in every n.
- Confirmation scores exactly the winner, each other family's best in the top 10 and the plain
  fit, on one set of resamples (a test counts the resampling calls).
- Scaling along candidates; memory flat as candidates double.
- `--full` (run time, memory and Report size). The sentences and the guide entry: the beginner
  reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **Cluster mean candidates (handoff from 24).** The fit averages Training groups with at
  least two number Predictors. Mixed, categorical and singleton groups keep their columns.
  A cluster-mean fit with empty `components` is the original Predictor list and adds no
  distinct search candidate.

- **Named oversampling decisions (2026-12-07).** Let Validation choose the
  oversampling ratio and the SMOTE same-class neighbor count within the search's
  stated-cost budget. Restrict neighbor counts to the support available in the
  real Training rows. The Validation choice supersedes the earlier selection of
  up to five neighbors. For a categorical SMOTE-NC vote tied for first, keep the
  source row's category if it is among the tied categories. Otherwise break the
  tie using the seed. Ticket 11's helpers take these choices explicitly. Ticket
  38 owns the candidate settings and selection.

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).

- 2026-12-08, maintainer: 36 built the Search plan in `run_plan.py`, but explore's Run plan step
  doesn't read `suite.search` or `suite.budget` (workflows.py), so a real run never shows it.
  Adding them there means editing the budget reopens the Run plan Decision, which
  `test_each_new_key_restarts_at_the_first_step_that_needs_it` pins to the models step today.
  Decide which when wiring the search: let the plan read them and update that test, or pass
  the plan the settings another way.

- 2026-12-09, maintainer: the explore split (0.4's 01) moved these files' code to
  `steps_explore_<step>.py` and `report_explore_<group>.py`; the search lives in the models
  step's modules. The Run plan's reads of `suite.search` and `suite.budget` (the note above) go to
  0.4's 03, which owns `workflows.py` and runs beside this ticket: don't edit `workflows.py`.
