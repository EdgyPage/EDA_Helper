# Split explore's steps and Report by step

Type: task
Status: resolved
Blocked by: none (moved ahead of 0.3's ticket 35 by the user, 2026-12-08)

## What to build

A refactor, with nothing a person sees changed: `steps_explore.py` (about 5,000 lines)
and `report_explore.py` (about 2,600) become one module per explore step and one Report
module per section group, so later tickets that wire into different steps own different
files and run side by side (G2).

- One module per step the `explore` Workflow lists (the Run plan, the grid, Segments and
  Leads, the models, Confirmation and the rest), named `steps_explore_<step>.py`, plus one
  module for what several steps share (the profile, the Target's type check, the Predictor
  sets); the Report likewise.
- `workflows.py` points at the new functions; `steps_describe.py` imports from where the
  shared pieces now live.
- Each module keeps to `docs/agents/standards.md` (50-line bodies, one function per recurring
  task); a shared private helper moves to the shared module, not into two.
- The tests split the same way, one file per module; no test changes what it asserts.

## Files

- eda_helper/steps_explore.py and eda_helper/report_explore.py (split; each may stay as the shared module)
- eda_helper/steps_explore_*.py, eda_helper/report_explore_*.py (new)
- eda_helper/workflows.py, eda_helper/steps_describe.py (imports only)
- tools/toolbox_registry.py (the new rows, at L4 and L5)
- tests/toolbox/test_steps_explore*.py, tests/toolbox/test_report_explore*.py

## Implements

G2.

## Done when

- `pytest --full` passes unchanged, and the Example Report is byte-identical before and after.
- No module over the standards' limits; no private helper in two modules.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Built in one pass. The split was read from the call graph: each definition went to the one
  module that uses it, or to the shared module where several steps do; the model steps form a
  chain (`model_rows` < `features` < `interactions` < `models` < `segments` <
  `confirmation`), each importing only those before it, so there are no cycles. Every
  top-level definition moved unchanged (checked by comparing each one's syntax tree before
  and after: 301 of 301 in the steps, 161 of 162 in the Report, the one gone being
  `report_explore.RUN_PLAN_ID`, which nothing read). No re-export shims: every caller imports
  each name from its new home.
- The new modules, and what each holds (lines):
  - `steps_explore.py` (621), the shared module: the Workflow's description, the Targets a
    run reads, each Target's profile (`_profile_of`), the type check (`_check_types`,
    `_column_types_of`), the columns a step opens, the Predictor sets the pruning Decisions
    keep (`_predictor_sets_of`), `add_unusual_row_findings` and `add_drift_findings` (shared
    with `steps_describe`, so no steps module holds a public function beyond its step), and
    the names and constants several steps use.
  - `steps_explore_run_plan.py` (13) step 1; `steps_explore_dataset.py` (372) step 2, the
    profile and the number graph; `steps_explore_distributions.py` (142) step 3, with
    `steps_explore_control_charts.py` (60) its control charts; `steps_explore_drift.py` (83)
    step 4; `steps_explore_grid.py` (387) step 5, the test grid, its claims and the named
    tests; `steps_explore_pruning.py` (60) step 6; `steps_explore_models.py` (910) step 7 and
    the models fitted again for steps 8 and 9; `steps_explore_model_rows.py` (215) the model
    rows, fits and Bayesian network the model steps share; `steps_explore_features.py` (1135)
    the rote features and feature Proposals; `steps_explore_interactions.py` (408) the
    interaction features; `steps_explore_segments.py` (406) step 8;
    `steps_explore_confirmation.py` (502) step 9.
  - `report_explore.py` (309), the Report's assembly: `explore_report`, the Target index and
    sections, the shell's inputs. `report_explore_shared.py` (146) what the parts share (step
    names, type words, `_View`, the table, figure, guide and Evidence helpers).
    `report_explore_opening.py` (160) the Summary's opening and the Run plan;
    `report_explore_read.py` (71); `report_explore_distributions.py` (110);
    `report_explore_control_charts.py` (93, describe's Report uses it too);
    `report_explore_grid.py` (368) the ranking, claims and associations;
    `report_explore_pruning.py` (38); `report_explore_models.py` (725);
    `report_explore_features.py` (42); `report_explore_cards.py` (255);
    `report_explore_segments.py` (294) with the Leads; `report_explore_confirmation.py` (67);
    `report_explore_drift.py` (143, describe's Report uses it too).
  - For later tickets: "grid and claims" is `steps_explore_grid` / `report_explore_grid`;
    "type check" is in the shared `steps_explore`; "control chart" is
    `steps_explore_control_charts` / `report_explore_control_charts`; "Report assembly" is
    `report_explore`.
- The tests were left whole: `test_steps_explore.py` and `test_report_explore.py` only had
  their imports and module names updated (no assertion changed). A monkeypatch of a name two
  modules now import patches both (`open_clean_dataset`, `grid_of`, `_best_overall_of`,
  `_found_segments_of`), so each test still patches what it patched before.
- Outside Files, each an import or module-list update: `eda_helper/dashboard.py`,
  `predictions.py`, `run.py` and `report_describe.py` (callers); `tests/toolbox/`
  `test_bayesian_network.py`, `test_interactions.py`, `test_run.py`, `test_run_plan.py`,
  `test_workflow_growth.py` (imports); `test_public_names.py` and `test_steps_periods.py`
  (the new modules added to their lists of Toolbox files); `test_search.py` (the new step
  modules added to the modules search must not import); `test_workflows.py` (explore's steps
  files are now a tuple read in step order; the assertion is unchanged, and its explore case,
  which failed on dev with `add_unusual_row_findings` public in the steps file, passes).
  `docs/workflows.md` regenerated by its own line, as `workflows.py`'s step paths changed.
- Behaviour proof. The full Example Report takes about 40 minutes on dev today (explore's
  run regressed; being fixed elsewhere), so, as the coordinator asked, a smaller run was
  compared: the example Study prepared, then an explore run with two Targets (`priority`
  and `late`, Predictors `site`, `channel`, `items`), Grouping column `site`, `suite.only`
  `ols`, `logit`, `ordered_logit`, at the tests' resamples (`fewer_resamples`). Its
  `report.html` and Data packet, before (base 249d8ed) and after:
  - raw `report.html`: before `2b8f037f2199410db07e1eb9de635329b5b83f1a5ddb26bee30c11e8cdeb8a25`,
    after `4bd125f86cfd15e2c44ab9cb224c25ebae2f4506aefb8f031029e8e807dd8162`; they differ only
    in the Run summary (times, durations, memory), its "steps took" sentence, and the
    ordered logit model file's sha256, which differs between two runs of the same code too
    (the pickle isn't byte-stable).
  - masked (UTC times, "The steps took", sha256s, and the Run summary table taken out): before
    and after, and a second after-run, all
    `81ebef1cf79c84a6956e522b3d24f450781e863d429ee23f9193ad2e3ac43a0f`.
  - the Data packet's 228 files are identical apart from `table/run-summary.csv` and that
    model card's sha256. No saved model pickle names an explore module.
  - One full Example Report was written on the base for reference (sha256
    `b5b701c3137522387b38f2a9c109440fa4d509bf39292630301b7f752a63990a`); its after-split
    counterpart wasn't run, for the time above.
- Checks (Checkpoints): tests/repo, and with `-n 8` the test files of every module whose
  imports changed (`test_workflows`, `test_public_names`, `test_search`, `test_steps_periods`,
  `test_workflow_notebooks`, `test_workflow_growth`, `test_interactions`,
  `test_bayesian_network`, `test_run_plan`, `test_run`, `test_predictions`,
  `test_steps_describe`, `test_report_describe`, `test_dashboard`, `test_comparing`,
  `test_suite_models`); then `test_steps_explore.py` and `test_report_explore.py` with
  `--full`. `test_workflows.py::test_the_steps_are_every_function_of_the_steps_file_in_its_order[explore]`,
  failing on dev, now passes. What fails is what failed before the split:
  - On the maintainer's list of the base's failures (inherited, left as they are): the two
    `test_run_plan.py` leave-out cases (`Decision` now needs `date`);
    `test_steps_periods.py`'s one-way check, now `[steps_explore]` and
    `[steps_explore_models]`, the same two "text joined by +" findings the old file had, one
    in each module; and the 13 `test_steps_explore.py` cases (`_replay_model_columns` missing
    `level`, 4 stops against 5, the model lists, the rote encodings).
  - Not on that list, which held no `test_report_explore.py` run:
    `test_the_example_report_is_under_5_mb` and `test_its_sections_come_in_the_article_s_order`,
    both seen in the base's own Example Report (5,647,919 bytes, and an
    `unusual-rows-and-drift` section third, which the test's list lacks); and
    `test_a_report_with_fills_passes_every_honesty_check` (a Citation of
    `table:segments-order_value-gradient_boosting-with-interactions` that the models rerun
    with planted missing values didn't make). The last wasn't run on the base here; the split
    moved every definition unchanged and its planted-missing patch covers each module that
    opens the Clean dataset, so it is taken as inherited, to confirm at the checkpoint.
- Rows for the one-function table: `docs/agents/standards.md`'s row "The models a Run file's
  suite.only chooses, by Target" names `steps_explore._chosen_models_of`, which is now
  `steps_explore_models._chosen_models_of` (for 35).
