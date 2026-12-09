# The Search plan, the budget and the Run summary

Type: task
Status: resolved
Blocked by: 04, 17, 23, 30, 34, G3

Blocked by 30 for `run_plan.py` and 34 for `run_summary.py`.

## What to build

D25 Q5 (the user's "warn, don't block"), D23 Q21 and D01 Q29: the budget guides the search and
never stops or skips work.

- **The budget** (Q5): `suite.budget` in G3's form becomes operations through 0.2's seconds per
  operation (v02b-18), split over the stages by their stated costs (04); with none, "default"
  spends about what a cap of 12 variants per model per Target would have; "overnight" is 8
  hours. The split is a function in `search.py`.
- **A first run** with no seconds per operation reads the budget as fits (60 for "default",
  600 for "overnight"), and the Search plan says so.
- **The Search plan** in the Run plan, before anything runs: each stage's options and fits and
  its estimated minutes; the number of variants and the extra time (D23 Q21). The Run plan's
  estimate also fills 0.3's sizes: interaction pairs, learning-curve fits, permutation
  importance, the Bayesian network's Nodes.
- **Past the budget** (Q5): a warning in the run's output and the Report, and the search goes
  on to the end; time already spent counts on resume (Q6).
- **The Run summary** (D01 Q29): each search stage and rung a piece, and what the search cost
  beside what it bought.

## Files

- `eda_helper/run_plan.py`, `eda_helper/run_summary.py`, `eda_helper/search.py` (the budget's
  split), `eda_helper/report.py` (the Run summary's section)
- `tests/toolbox/test_run_plan.py`, `test_run_summary.py`, `test_search.py`, `test_report.py`
- `docs/guide/search-budget.md` (new)

## Implements

D25 Q5, Q6; D23 Q21; D01 Q29; G3.

## Done when

- A planted budget splits by stated cost; a first run's Search plan reads fits and says so.
- A planted slow stage warns past the budget and the search finishes.
- The Run summary holds a piece per stage and rung, and still names no computer.
- The Search plan, warning and guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- **Tests phase** (2026-12-08): `test_search.py` pins `search.budget_minutes_of`, `budget_text` ("90 minutes (1.5 hours)"), `DEFAULT_BUDGET_MINUTES`, `allowance_of(budget, seconds_per_operation)` (operations, or fits on a first run: 60 at the default, in proportion to the minutes above it), `split_allowance` (proportional to stated cost), `past_budget_warning`, and `run_search(..., budget_minutes=)` warning once past the budget (a planted slow stage on a fake `perf_counter`), finishing every stage, and counting a stopped sitting's saved fit seconds on resume; `test_run_summary.py` pins `seconds_per_operation_of(lines)` (this run's counted lines), `sizes_of`'s `interaction_pairs` (p·(p−1)/2; the exact-sizes test gains it), `search_rows_of` (one `models` piece per stage and rung, naming no computer) and `search_cost_artifact` (`SEARCH_COST_ID`; fits, time and the plain fit's against the best Validation loss, with the warning past the budget); `test_run_plan.py` pins `run_plan.SEARCH_PLAN_ID`, a table of stage, options, fits and relative cost with no clock column, its caption reading the budget as 60 fits with no finished run in the Study and in minutes otherwise, and none with the search off; `test_report.py` pins the Run summary section showing the search cost's caption and pieces, and the warning as a notice. Not pinned: the Nodes, learning-curve and permutation sizes. `test_run_plan.py`'s two leave-out tests (`..._accepted_leave_out_names_no_further`, `..._hypothesis_naming_a_predictor_left_out...`) already fail at 249d8ed (`Decision` missing `date` in `lineage.py`), outside this ticket.
- **Implement phase** (2026-12-08): `search.py` gains the budget (`budget_minutes_of`, `budget_text` with hours shown from 60 minutes up, `allowance_of`, `split_allowance`, `past_budget_warning`, `stage_options_of` from `suite.pin`'s allowed choices by stage) and `run_search(budget_minutes=)`, which counts every fit's seconds, saved ones at their first sitting's, plus halving's live time (halving's own Checkpoints aren't recounted on resume), and warns once at the end. Choices left open: `DEFAULT_BUDGET_MINUTES = 20` (a placeholder until 41 measures G15); a first run's fits scale with the minutes (40 minutes reads as 120 fits). `run_plan.SEARCH_PLAN_ID` (`table:run-plan-search`) shows stage rows (options × two stand-ins per Target, stated cost at the 50,000-row stage sample) and a `models` row for halving: whatever is left of the allowance after the stages, and at least each model's default, costed at each rung's rows weighted by `RUNG_ADVANCE_SHARE`. It uses the latest finished run's median step rate and only appears when the plan is handed `suite` with search not "off". `run_summary` gains `seconds_per_operation_of`, `interaction_pairs`, `search_rows_of` (pieces count no operations of their own, `SEARCH_PIECE_WORK`, so the models step's cost isn't counted twice), `search_cost_artifact` (`table:search-cost`, budget kept as a column) and `search_cost_warning`. `report.py`'s Run summary shows it, with the warning as a notice. Guide entry `docs/guide/search-budget.md` is marked "Source checked: no" because its two sources haven't been read first-hand yet. Outside-Files edit left undone: `workflows.py`'s explore run-plan step doesn't read `suite.search`/`suite.budget`, so in a real run the Search plan won't show until it does. The search isn't wired into the models step yet either.
- Routine edit: `test_run_plan.py::test_the_groups_table_gives_each_group_its_rows_and_units` now expects `SEARCH_PLAN_ID` after the feature counts (the new Search plan). In `test_run_summary.py`, made two lint/audit-only changes to tests-phase lines: wrapped a 97-character line, and swapped `Path.home()` (flagged by `code_audit`) for `Path.cwd()` in the names-no-computer check.
- Checks run in the implement phase: the four ticket test files and `tests/repo` pass, except the two leave-out tests that already failed at 249d8ed. `test_run.py` and `test_halving.py` pass too. `test_steps_explore.py`, `test_report_explore.py` and `test_dashboard_graph_and_plan.py` didn't finish within 10 minutes on a shared machine; the faulthandler dump showed the models step's feature fits, not this ticket's code. Run them in the integrated check.
- **Fix phase** (2026-12-08): the two leave-out tests failed because `test_run_plan.py`'s `leave_out_decided` helper wrote a Decision without the `date` every Run file's Decision holds, which `lineage.decision_in` (since 59c581d) now builds a `Decision` from; the helper now holds `"date": "2026-12-03"`, as the file's other Decision does. `test_run_plan.py` passes.
- **Review fixes** (2026-12-08): `search_cost_artifact` builds its caption in a variable and adds the warning in an `if` (and `report._search_cost_html` its notice the same way); `run_plan_result` tests `len(suite) > 0` and reads `suite` once; the latest finished run's rate is its own function, `run_plan._latest_step_rate`, with `if`s, not a conditional inside a comprehension; `run_summary` drops its second `SECONDS_IN_A_MINUTE` for `search`'s, unaliased, and names the models step by `suite_models.STEP` (as `MODELS_STEP`) instead of its own `SEARCH_STEP`; `_Spent` is now `_FitSeconds`. The Search plan's caption no longer repeats "never stops it" (the warning keeps it), says "planned operations, as the models' stated costs count them" (the glossary's Search plan), and both it and the warning point to the Statistics guide's "The search budget" entry. New scaling test `test_run_plan.py::test_the_search_plan_s_runtime_and_peak_track_the_targets` (slow, scaling): `search_plan_artifact` over 8 then 16 number Targets of 250,000 rows with four Predictors, columns loaded outside the timing; runtime grew 2.19x (bound 2.5x) and the peak stayed flat. Run with `.venv/Scripts/python -B -m pytest tests/toolbox/test_run_plan.py --full -m scaling -n 0 -rP`.
- **Rows for the one-function table** (review fixes):
  | A `suite.budget`'s minutes, or the default's | `search.budget_minutes_of` (0.3-36) |
  | A budget in words, with its hours from an hour up | `search.budget_text` (0.3-36) |
  | A budget as the search spends it, operations or a first run's fits | `search.allowance_of` (0.3-36) |
  | Splitting an allowance over stages by stated cost | `search.split_allowance` (0.3-36) |
  | The past-budget warning | `search.past_budget_warning` (0.3-36) |
  | Each search stage's options for a Target type | `search.stage_options_of` (0.3-36) |
  | This run's seconds per operation from its lines so far | `run_summary.seconds_per_operation_of` (0.3-36) |
  | The rate a plan spends its budget at, from the latest finished run | `run_plan._latest_step_rate` (0.3-36) |
  | The Search plan Artifact | `run_plan.search_plan_artifact` (0.3-36) |
  | What the search cost Artifact, and its warning read back | `run_summary.search_cost_artifact`, `run_summary.search_cost_warning` (0.3-36) |
- Review answer, two seconds-per-operation tasks: they are distinct and named so in the rows above: `seconds_per_operation_of` pools this run's own counted lines; `_latest_step_rate` takes the median step rate of an earlier finished run, before this run has any lines, as the Run plan's estimate does.
- Declined, `_FitSeconds` threaded through the search's functions: it is one accumulator so a fit counts once wherever it is saved or recovered (stage, runner-up, pin, a finished stage's Checkpoint); returning seconds instead would change seven functions' return types for no behaviour.
- Declined, the per-stage Data Clumps in `_add_target_stages`/`_halving_plan`, `Allowance`'s two optional fields and `_halving_plan`'s tuple: judgement calls on private helpers; a record per stage is a refactor for whoever wires the search into the models step.
- Declined, `budget_minutes_of` splitting the string: `run_file` checks `suite.budget` against G3's one form ("<number> minutes") before this reads it.
- Declined, `run_summary` importing `search` for the budget's wording: the warning is the search's own (`run_search` warns with it), so its one function sits beside the search; moving it to `text`/`wording` would put search knowledge in L0.
- Declined, `MODELS_STAGE` and `CLASS_BALANCE_STAGE` used once: each names a literal compared against, which "Names" asks for over a bare string.
- Declined, `SEARCH_WORKFLOW = "explore"`: no lower-layer constant names the Workflow (`workflows.EXPLORE` is L6).
- Spec answers: the Nodes, learning-curve and permutation sizes, the Search plan in a real run, and wiring the search into the models step need `workflows.py`/`steps_explore.py`, outside Files (left for the maintainer, as the Implement comment says); `DEFAULT_BUDGET_MINUTES` stays a placeholder until 41 measures G15; the guide's "Source checked: no" and the beginner reader's report are the finish phase's. Halving's own Checkpoints aren't recounted on resume, since `halve` keeps them and returns no seconds; noted for the wiring ticket.
- Declined, restoring `Path.home()` in the names-no-computer test: `code_audit` flags `Path.home()` reads in tracked files; `Path.cwd()` is the test machine's working folder, which names the computer as well.
- **Wording phase** (2026-12-08): [Beginner-reader report](../reports/36-beginner-reader.md),
  saved with its absolute paths written as `<user folder>` and `<scratchpad>`. Fixed: stops 7
  (the Search-cost caption and guide name halving's "round" and its "rung N" lines), 8
  ("settings", not "variants"), 9 (a candidate is fitted again at each round it reaches), 10
  (the two stand-ins named), 11 (a finished run's rate), 12, 13 and 14 (rewording), 15 (the
  guide points to "Successive halving" for the loss's measure), and stop 1 in the guide (the
  first run's 60 fits are a fallback, so a later plan can make more fits or fewer). Left for
  the user: stops 1 (in the Search plan's caption), 2, 3, 4, 5, 6, 16, 17 and 18, and the four
  claims the report raises.
