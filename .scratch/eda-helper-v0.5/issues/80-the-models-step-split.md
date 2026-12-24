# 80: The models step's module, split along its parts

Type: task
Status: resolved
Blocked by: 55, 56, 62, 79

## What to build

`eda_helper/steps_explore_models.py` holds more than 3,700 lines: the plain fits, the guided search's
rows and stages, kNN's lists and checks, the rounds and the record, importance and curves, the costs'
decision and the Report tables. Six tickets of this build changed it for unrelated reasons.

Split it along those parts into modules that each change for one reason and show little: the step
itself keeps the order of the work and reads like its docstring. Name each module for what it holds.
Delete what the build left unread, and make one of what it left twice (55 to 73's Comments name
some). **No result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)).

## Files

- `eda_helper/steps_explore_models.py` and the new modules, registered in
  `tools/toolbox_registry.py` with their layer and imports.
- The tests that import its private names, moved beside their module's tests.
- `docs/agents/standards.md`'s one-function table, and this ticket.

## Done when

- The byte check is the same, the searched run included. The Runtime profile's operation counts are
  the same.
- No module of the split holds more than about 1,000 lines, none imports the step, and none is a
  pass-through.
- The standard suite passes with no test's assertion changed.

## Comments

- 2026-12-23, maintainer, from 62. "The slots the Report shows" is worked out in the models step and
  in the leaderboard's writer. Give it one home in `segments.py`.

- 2026-12-23, maintainer. The file is now about 4,200 lines, in six marked sections: the models (400), a
  time-to-event Target (600), decisions from the stated costs (600), the guided search (1,770), the
  search's rounds (420) and prediction intervals (200). The search's section holds several parts of
  its own: the saved fits and rows a search reads, the stages and lists, kNN's lists and check, the
  Family's list, the halving's calls and the tables of its path. Sizes and the smallest lists (55) are
  another. Start from what changes together, not from the marks.
- 81 measures the Family's list rule beside this ticket. Leave that rule in one small function, so a
  change to it is one edit.
- A module name that no longer says what it holds, such as `steps_explore_model_rows.py` once this is
  done, may be renamed here.
- Tests phase. Red until built: `test_each_module_of_the_models_step_holds_about_1_000_lines_at_most` (1,050; every L4 module that isn't another step's counts), `test_only_segments_works_out_the_slots_a_report_shows` (`tests/repo/test_toolbox_registry.py`) and `test_a_report_shows_the_ranked_models_in_the_top_slots_without_the_refused` (`tests/toolbox/test_segments.py`), through `segments.shown_rows_of(board, *, size)`. Guards that pass already and hold the new modules: none imports the step, and none passes another's names or calls through. No result changes, so the existing tests pin the behaviour; those that read or patch private names in `steps_explore_models` must follow each name to the module that reads it, `test_search_does_not_import_feature_modules_or_its_workflow_wiring` must list the new modules, and `test_no_step_between_reads_the_run_plan_s_result` allows only the step itself to read `RUN_PLAN_STEP`.
- Implement phase. `steps_explore_models.py` (about 315 lines) keeps the order of the work. Its parts are `steps_explore_model_{fills,time_to_event,leaderboards,sizes,details,cards,costs,intervals,replay}.py`. The guided search is `steps_explore_search.py` (its order) and `steps_explore_search_{gate,lists,neighbours,fits,families,halving,candidates,rounds,path}.py`; the longest new module has about 465 lines. All but 30 of the moved functions are unchanged, compared by their code trees. `steps_explore_model_rows.py` keeps its name, as it still holds the rows and fits the parts share. The rule in `search.py` for a Family's list is as it was; what it reads is `_family_fits` and `_family_gain` in `steps_explore_search_families.py` (81).
  - Made one of what was there twice: the shown slots (`segments.shown_rows_of`), a part's positions, Units and weights (`_part_positions_of`, `_units_at`, `_weights_at`), the replayed rows (`_plain_rows_again_of`), the warnings' table, and the grid and mutual information screens the record runs (`_screen_lists_of`). A search for functions, constants and class fields nothing reads found none to delete; two arguments the scores' table had in its rows are gone.
  - The step reads the Run plan's blanket and gives it to the search, so no other module reads that step's result.
  - Not run: the byte check, which compares commits, and the Runtime profile's operation counts.
- Outside Files, routine: imports of moved names in `predictions.py`, `report_explore_{confirmation,curves,leaderboards,models}.py` and `steps_explore_{confirmation,segments}.py`; the leaderboard's shown slots in `report_explore_leaderboards.py`; `segments.py`'s new function; where the parts are, in `steps_explore.py`'s docstring; `docs/guide/one-se-rule.md`'s "Runs as" name, with `guide.html` rebuilt. The tests' moved names and patches stay in the files they were in, with no assertion's expectation changed.
- Review-fix phase. Fixed: the four new rows moved from `docs/agents/standards.md` to the table below; its renamed rows stay, as their functions moved. `_clean_types_of` is gone: its three callers read `steps_explore._column_types_of`, with no Derived sets.
  - Left, outside Files: a part's positions written out in `steps_explore_segments.py`, `steps_explore_confirmation.py` and `steps_explore_interactions.py`, and the Units or weights at them in the last two. They can use `_part_positions_of`, `_units_at` and `_weights_at`; none imports a changed signature, so it isn't a routine edit.
  - Declined: `_units_at` in `steps_explore_search_gate.py`. The gate must know when there is no Unit key, and `_units_at` gives each row's position instead of None.
  - Declined: moving the tests that read private names. No new module has a test file of its own; the search's are already in `test_steps_explore_search.py`, and the rest sit with the step's tests, sharing their helpers. The few that call one function directly, such as the coverage hits', could move, but a new file for each would hold one or two tests.
  - Still owed before this resolves: the byte check with the searched run, the Runtime profile's operation counts and the standard suite. The byte check compares commits, so it waits for this one.
- Fix phase. No code changed. Three timing tests had failed: PCA's rows (`test_reduction.py`), the numeric scores at 250,000 rows (`test_suite_models.py`) and importance's width (`test_understanding.py`). All three passed when run again by node id, the scores' whole test in 66 s against a 94.2 s limit. The modules they time import nothing this ticket changed but `segments.py`, which only gained `shown_rows_of`. Other test runs were using the computer (85% load at one reading), the likely cause.
- Finish phase. The suite passed, and so did the slow tests near the change. Every review finding is answered above. Still owed, now that there is a commit to compare: the byte check with the searched run, and the Runtime profile's operation counts. Until both are the same, "no result change" rests on the tests and the code-tree comparison.

### Rows for the one-function table

| Task | The one function |
|---|---|
| The slots of a leaderboard a Report shows | `segments.shown_rows_of` (0.5's 80) |
| The rows of one part a Target's models read, by position | `steps_explore_model_rows._part_positions_of` (0.5's 80) |
| Each row's Unit, or its stratum weight, at some positions | `steps_explore_model_rows._units_at`, `steps_explore_model_rows._weights_at` (0.5's 80) |
| The models step's rows made again for a later step | `steps_explore_model_replay._plain_rows_again_of` (0.5's 80) |

- 2026-12-24, maintainer, the byte check, `33e6155` against `5e9f155`
  ([result](../../byte-check/33e6155-5e9f155.md)): 1 of 2,962 files differs, the Library page, where the
  one-SE entry names its function's new module. Each Run summary's stated operations are among the
  files that are the same.
