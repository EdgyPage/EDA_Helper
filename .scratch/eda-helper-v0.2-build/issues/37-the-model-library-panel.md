# The Model library panel

Type: task
Status: resolved
Blocked by: 12, 18, 22, 32

## What to build

D12 Q1 to Q3 with its Comments (the prototype on `prototype/12-16-dashboard-panels`, found usable
by the user) and D01 Q17: the Dashboard's suite panel shows the Model library.

- **What the page embeds** (D12 Q1): the Model library's rows from `rules.json`; when the page is
  written (`new_run`, `apply_edit`, `go()`, ticket 22), Python adds each model's units of work
  and memory at default settings for each Target at this run's sizes, and, where the Study has
  earlier runs, the models step's seconds per unit; the page shows "about 4 minutes" or a share
  of the work, as the Run plan does.
- **The page works out cost and memory** from the shared cost data when settings change (D12
  Comments): one JavaScript evaluator, held to `costs.py` by the parity test (G3).
- **Ticking** (D12 Q2): a three-way switch: "The defaults" (the always-run models plus any you
  tick, writing `suite.add`), "Only the ticked models" (`suite.only` as a list), "The best of
  each family from the latest run" (`suite.only: "best"`, round 9's Q8). Ticking a proposed model
  fits it without waiting for its check, and the panel says so; a model listed under both is a
  warning and written once.
- **Each row** (D12 Q3 as changed): per Target, "fits" or "doesn't fit: Target is a count"; a
  model that fits no Target can be ticked, with a warning that it will be skipped; out rows in a
  closed "Not offered" list with their reasons and what to run instead; a ticked model (and an
  always-run one, through a Settings button) opens its settings with default, range and stated
  effect; a value outside its range is kept with a warning; memory over 600 MB and over 1 GB
  warns, naming the setting to lower.

## Files

- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_dashboard.py`

## Implements

D12 Q1, Q2, Q3 and Comments; D01 Q17; round 9's Q8 (the "best" choice's words).

## Done when

- Each switch writes the Run file the Python check accepts, and the parity test holds the page's
  cost and memory to `costs.py` on every row at two settings.
- The page never refuses (D12 Q3): a test drives every warning the panel names.
- The page passes the page checks and loads nothing from outside its file.
- The panel is what a user sees: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: 11 tests under "The Model library panel" at the end of `tests/toolbox/test_dashboard.py`, at the seam of `dashboard.dashboard_data()` (new key `model_library`: `setting_sizes`, `depth_sizes`, `sample_rows`, `settings` with each setting's default, low, high, whole_number, shown, trades, `memory_warnings`, `sentences` with `fits_no_target`, `proposed_ticked`, `listed_twice`), the suite panel's `only` field (kind `model_library`, choices null/names/best), the page script (`modelCostOf`, `settingsToLower`, `memoryWarnings`, `settingsWarnings`, `settingKindProblems`, "Not offered", `out_reason`), and an explore take-away's run inputs (`model_library`: `targets` [{target, sizes, models {name: {operations, memory_bytes}}}], `seconds_per_operation`). The `PAGE_*` constants are what the page must print in Node 22 (from `costs.py`, `run_plan.memory_warnings_of` and the Run file check today); the builder runs the script in Node and confirms each. The take-away test needs `run.py`'s `_take_away_inputs_of` to add `model_library` (outside Files), and `run_file.warnings_in_run_file`'s docstring says the Dashboard lacks the settings' warnings, which this ticket makes untrue (outside Files).
- Implement phase: `dashboard.py` embeds `model_library` (`model_library_data()`: setting sizes, settings, ranges set by the data, memory limits, type words, tiers, what to run instead of each out row, the panel's sentences) and adds `LIBRARY_SCRIPT`: `modelCostOf`/`settingsToLower`/`memoryWarnings` ported from `costs.py` and `run_plan.py`, and the panel. The check now ports `suite.settings`' problems and warnings (`settingKindProblems`, `settingsWarnings`), with `numberText` ported from `text.number_text`, rounding halves as Python does. Every PAGE_* constant was confirmed by running the built page's script in Node 22. Choices the ticket left open: the Model library field (`only`) edits `suite.only`, the model names in `suite.add` and each model's settings. `add` became "Tests and charts to add", which shows only the names that aren't models. `settings` became the `sample_rows` box plus a list of entries no box edits, each with a "Take it out" button. The JSON box and the old `models` field are gone. Switching to "Only the ticked models" starts from the models fitted now; "best" remembers the ticks for switching back. A take-away's `model_library.targets[].models` is read for its keys (which models fit), and cost is always worked out with `modelCostOf` from `sizes`, so the carried default costs serve only the Python side. Left undone, outside Files: `run.py`'s `_take_away_inputs_of` must add `model_library` (the take-away test fails until it does), and `run_file.warnings_in_run_file`'s docstring still says the Dashboard lacks the settings' warnings.
- Review fixes: renamed `settingOf` to `settingWithRangeOf`, `others` to `testsAndCharts` (`switchedSuite`) and `otherModels` (`costText`), and `named` to `ticked` (`tickedIn`). `ruleSizesOf` now loops `for (const size of sizes)`, as `costs._rule_sizes_of` does. `dashboard.html` is regenerated. The dashboard tests pass except the take-away test, which needs `run.py`.
- Declined (Standards 1, in part): `LIBRARY_SENTENCES`, `fitsText`, `costText`, `sizesNote` and the panel's other words are the panel's own and restate no Python, so they fall outside the rule-data row. The JS sentences that do restate Python inline in `run_file.py` (the "isn't a setting of", kind and range sentences of `_settings_problems`, `_no_settings_problem`, `_setting_kind_problems` and `_setting_range_warnings`) and in `run_plan.py` (the memory warning) belong in `rules.json`, read by both sides. That is a change to `run_file.py`, `run_plan.py` and `rules.json`, which are outside Files, so it is left for the maintainer. `MEMORY_WARNINGS`, the settings and `TYPE_WORDS` are embedded from their one Python source, so neither side copies them.
- Declined (Standards 2): `numberText`, `roundedAsPython`, `fourFigures`, `megabytesText` and `joinedAsList` (`listed`'s join, pulled out for the memory warning's "or") are the Dashboard's rule logic written twice. The one-function table lists Toolbox functions, not script twins. The parity tests hold these through `PAGE_SETTINGS_WARNINGS` (whole numbers with commas, 0.001), `PAGE_SETTINGS_PROBLEMS` and `PAGE_MEMORY_WARNINGS` (whole megabytes, an "or" list).
- Declined (smells): `sample_rows` beside the models is the Run file's own shape of `suite.settings`, and the script branches on it where `run_file.py` does. `settingsProblems`/`settingsWarnings` and `(model, sizes, settings)` match their Python twins (`_settings_problems`/`_settings_warnings`, `model_cost_of`), which the parity tests hold side by side. `library.refreshers` holds the refreshers of the fields drawn now, so each redraw resets it. `library.run` is the take-away's inputs, set once when it opens.
- Spec answers: the Python side of the costs (`run.py`'s `_take_away_inputs_of` adding `model_library`) is outside Files, and the take-away test fails until it is added. The `PAGE_*` constants are confirmed in Node by hand, as the parity tests' existing constants are. The beginner reader and the open choices (the `add`/`settings` fields, switching starting from the models fitted now, "best" remembering the ticks) go to the Definition of done and to the user.
- **Beginner reader:** [report](../reports/37-beginner-reader.md) (its worktree's absolute path written relative to the repo). Fixed in `dashboard.py`: the module docstring names the take-away Dashboard and drops "ported" (1); "best" says what a family is (2); `fits_no_target` says "fits", not "reads" (8); `proposed_ticked` names the Decision and Proposal, not "its check" (7); `listed_twice` says the panel fixes what the check warns of (15); the Model settings help says which models fit on the seeded sample (10); a row's help says what its tier means, with `run_when_named` added to the embedded tiers (6); a settings box whose range the data sets reads "Its range is …", with a semicolon before what it trades (12); the suite intro and `sizesNote` fit the panel (18, 19). `dashboard.html` is regenerated. For the user: stops 3, 4, 5, 13 and 17 and the four claims; outside Files: 9 (`report_explore.TYPE_WORDS`), 11 and 14 (sentences ported from `run_file.py`/`run_plan.py`, held by the parity tests), 16 (`suite_models` alternatives) and a `CHANGES.md` note.
- **Maintainer, unblocking:** `run_plan.model_library_of` works out each Target's sizes (the run's `sizes_of`, with the Target's own `p`, `q` and `K`) and each fitting model's work and memory at its defaults, plus the models step's seconds per operation in the latest finished run; `run.py`'s `_take_away_inputs_of` embeds it for a Workflow that fits models (None otherwise). A Target's sizes come from `_target_model_sizes`, which `_model_sizes_of` (the plan's memory warnings) now takes its most of, and the take-away opens only each Clean dataset's columns and types (`_columns_and_types`, which `_opened_dataset` uses too), not its Run file. `run_file.warnings_in_run_file`'s docstring no longer says the Dashboard lacks the settings' warnings. The rules.json move of the settings sentences (review Standards 1) and the beginner reader's out-of-Files items stay open, listed in `.scratch/open-questions.md`.
