# Cox in explore's models

Type: task
Status: open
Blocked by: 07, 11, 21

## What to build

D39 Q18's `cox` row fitted and scored in explore's models step: Harrell's C on Validation
with its interval, calibration at each horizon, Kaplan-Meier overall as the baseline, the
leaderboard reading it.

## Files

- eda_helper/suite_models.py
- explore's models module and its Report section (from 01)
- tests for each

## Implements

D39 Q18.

## Done when

- On synthetic lifetimes with a planted predictor, cox beats the baseline on C.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- From 11 (the maintainer's decision): the Model library's `cox` row moves here from 11, to land with its model code. Add to `eda_helper/rules.json`: the `models.rows` row (`name` `cox`, title "Cox proportional hazards", `target_types` `["time_to_event"]`, tier `always run`, a family whose name is still to settle (11's build used `survival`, which sits beside CONTEXT.md's avoided "survival time"), `guide_entry` `cox`, placed after `quantile_p90`); `cox` in `run_file.allowed_values.models`; its stated cost and sizes. 11's build wrote these, removed before its commit: method `cox`, big O `O(cox_iterations·n_tr·q²) + O(n_tr·log n_tr) + O(survival_horizons·n_v·q)` (stated on all of `n_tr`, PHReg's Newton steps; lower it if the fit samples), sizes `cox_fits` ("times the run fits cox: once for each time-to-event Target it fits, on each list of Predictors", default 0) and `cox_iterations` (statsmodels PHReg's most Newton steps, default 100); explore's `models` step calling `cox` and `harrell_c` each by `{"cox_fits": 1}` (11 keeps `harrell_c` called by `confirmation`). The pieces 11's build found the row needs: `suite_models.MODEL_CODE` `cox` (the Toolbox fails at import without it) and `TARGET_TYPES` `time_to_event`; `docs/guide/cox.md`'s Runs as line naming `suite_models: cox` (test_build_guide) and the `guide.html` rebuild; `tools/copilot_tasks/07-fixing-a-refusal.toml`'s quoted models-list refusal (test_copilot_eval); the expectations in `tests/toolbox/test_dashboard.py` (models-list refusals, `PAGE_MODEL_COSTS`) and `tests/toolbox/test_suite_models.py` (`LIBRARY`, `FAMILIES`); 11's tests for the row (always run for `time_to_event`, a family, guide entry `cox`, only `baseline` and `cox` read a time-to-event Target, `cox` in the Run file's allowed models, the models step calling `cox`/`harrell_c` by `cox_fits`, `cox` stated with a cost). The baseline row reading a time-to-event Target (`time_to_event` in its `target_types`, Kaplan-Meier overall its guess) moved here too: it needs `TARGET_TYPES` `time_to_event`, and 11's purpose ("... or, for a time-to-event Target, one Kaplan-Meier curve over every Training row, ...") ran past the 120-character purpose bound, so its wording needs shortening; 11's test held `time_to_event` in the baseline's `target_types` and "Kaplan-Meier" in its purpose. 11's beginner reader asked for `cox.md` to describe the library's multi-Predictor cox scored by Harrell's C.
- 2026-12-09, the user's answers: the Cox row's family is `time to event` (the glossary's word, not `survival`); rewrite `docs/guide/cox.md` for the library's multi-Predictor Cox scored by Harrell's C, and cover a time-to-event Target in `docs/guide/baseline-model.md`.
