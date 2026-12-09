# Interaction fits for the top models only

Type: task
Status: open
Blocked by: 03, 0.3's 38

## What to build

The user's decision (2026-12-09): explore fits the "with interactions" Predictor set only for
the top models, and how many is a Run file setting, not a constant.

- **The setting:** `suite.interaction_models`, a whole number, 3 by default, in the Run file's
  `suite` section with its range, its warning outside it and its Run file guide entry, as the
  other `suite` keys. A number at or past the count of compared models fits every one (today's
  behaviour).
- **The ranking:** the models step fits the plain Predictor sets first, ranks the compared
  models (no baseline, nothing in `NOT_COMPARED_ROWS`) on Validation with the leaderboard's own
  ranking measures, and fits the accepted interactions only for the top `interaction_models`.
  The keep rule (an interaction fit stays only if it outranks its plain fit on Validation) is
  unchanged.
- **Saying so:** the Report's interaction section and the Run plan name how many models got
  interaction fits and which, and the leaderboard's caption says the others were not tried with
  interactions. The Run summary's operations count only the fits made.
- **Restart:** editing the key restarts at the models step (`workflows.py`'s restart reads).

## Files

- `eda_helper/rules.json` (the key, its range, its wording), `eda_helper/run_file.py`
- `eda_helper/steps_explore_interactions.py`, `steps_explore_models.py`, `steps_explore_model_rows.py`
- `eda_helper/report_explore_models.py` (or the module holding the interaction section)
- `eda_helper/workflows.py` (the restart read), `eda_helper/run_plan.py` (the plan's line)
- `docs/guide/` (the Run file guide entry for the key), `CHANGES.md`
- tests for each: `test_run_file.py`, `test_steps_explore.py`, `test_report_explore.py`,
  `test_workflows.py`

## Implements

The user's 2026-12-09 decision in the 0.4 build session.

## Done when

- A run with `interaction_models: 1` fits the interaction set for the best plain model alone,
  and the Report says which; with a number past the model count every model gets one, as before.
- An out-of-range value warns and the run uses it as written (screens warn, never refuse).
- The Definition of done; nothing that ships names a planning record.

## Comments

- 2026-12-09, the user: apply it to the tests too ("we're being redundant"). Set
  `suite.interaction_models` to 1 in every explore test walk (the shared walks in
  `tests/toolbox/walked_runs.py` and the fixtures that make their own runs), except the tests
  that check the setting itself (1, a middle value, and past the model count). No other
  assertion changes; a test that read every model's interaction fit moves to the setting's own
  tests. Built first in wave 2, as soon as 03 and 38 merge.
