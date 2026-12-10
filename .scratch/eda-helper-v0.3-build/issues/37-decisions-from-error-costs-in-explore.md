# Decisions from error costs in explore

Type: task
Status: resolved
Blocked by: 06, 26, G7 (built beside 35, the user, 2026-12-08: they share files, not results)

Blocked by 35 for `steps_explore.py` and `report_explore.py`.

## What to build

26's decisions in explore, for each yes/no or class Target with `objective.costs`.

- **In the models step** (D34 Q20, Q21): the threshold or the cost-weighted rule from
  Validation, with its intervals; greyed with a warning where calibration fails (G7).
- **In the Confirmation step** (D34 Q20): checked once, beside the cost at the most likely
  class; the confusion matrix (v1 build 62's) redrawn at the chosen threshold or rule; marked
  "Checked on Confirmation".
- **The Report** (D34 Q22): the cost curve (06) and the sentence, exploratory.
- 38's calibration repair runs before this reads the chances; this ticket reads what the models
  step gives it.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`
- `tests/toolbox/test_steps_explore.py`, `tests/toolbox/test_report_explore.py`

## Implements

D34 Q20, Q21, Q22.

## Done when

- On the example with planted costs, the threshold, its interval, the Confirmation check and
  the curve show, and the Report passes `report_checks`.
- A three-class Target gets the rule's cost against the most likely class's.
- `--full` (Report size). The sentence: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests first. The example run in both test files now states `COSTS` (late: a miss 400, a
  false alarm 50; priority: under-calling High dear), through `new_explore_run(costs=...)`.
  `test_steps_explore.py` pins, through the steps' results: the models step's
  `table:cost-decision-<target>` (one row: `model`, `rule` "threshold" or "cost-weighted",
  `threshold`, `threshold_low`/`_high`, `cost`, `cost_low`/`_high`, `most_likely_cost`,
  `most_likely_low`/`_high`, `warning`; caption in the units), `table:cost-curve-late`
  (`threshold`, `expected_cost`, `low`, `high`, at most 101 rows), an exploratory Claim citing
  the decision (estimate and interval the cost, `units`, greyed with the calibration warning
  when the Validation check fails, planted by wrapping `augmentation.validation_calibration_of`
  on every Toolbox module holding it); the Confirmation step's
  `table:confirmation-cost-decision-<target>` and `table:confirmation-cost-confusion-<target>`
  (the winner's confusion columns, captions "Checked on Confirmation") and a
  `checked_on_confirmation` Claim; no decision for order_value. `test_report_explore.py` pins
  the sentences, the cost curve chart in late's models part only, and the Confirmation check
  in each Target's section; the existing honesty, chart-contract and size tests now read the
  run with costs.
- Implement. Built in the step modules the explore split made (map Notes): `steps_explore_models.py`
  makes the decision (`_cost_decision_result`), `steps_explore_confirmation.py` checks it
  (`_cost_check_of`), `report_explore_models.py` shows the Claim, table and cost curve, and
  `report_explore_confirmation.py` the check and redrawn confusion matrix. Choices left open:
  the decision reads the best model the Confirmation part checks (yes/no: leaderboard order;
  classes: whole-Target log loss), and a yes/no Target takes the first of those whose chances
  pass `validation_calibration_of` (before = after until 38's repair), greying the winner's
  only where none passes, since the example's gradient boosting fails the check; the
  Confirmation step re-chooses on Validation (same seed, so the same rule) because
  `error_costs` saves no rule between steps; the confusion caption no longer says costs
  "come in a later version". Open for the tests phase or fixer: the two Report sentence
  tests' `[^.]*` can't match a cost with decimals ("35.75 dollars"), so they fail on the
  right sentence. `test_the_example_report_is_under_5_mb` fails at 5.70 MB, of which this
  ticket adds about 55 KB (the rest, about 5.65 MB, is over the 5 MB bound without it: the
  test ledger is 1.1 MB and order_value's section 2.3 MB). Two more failures come from
  code this ticket doesn't touch: `test_its_sections_come_in_the_article_s_order` (the
  drift section) and `test_a_report_with_fills_passes_every_honesty_check` (two segments
  citations).
- Fixer (the `explored` hang): not a hang and not this ticket. The fixture runs about 28
  minutes on this machine; the base commit 51b9031 is just as slow (its models step alone
  runs past 590 s), and the ticket's cost code takes under a second of it
  (`_cost_decision_result`, `_cost_decision_of`). Run to the end with `-n 0`: all seven of
  the ticket's steps tests pass. Failing, all outside the ticket's change and matching fixes
  already on dev after 51b9031: the go test's 5 stops for 4, both `top_slots` confirmation
  tests and `a_best_run_fits_each_family_s_best` (7985089), the quantile fits test
  (e21eb44), period Segments' IndexError (08992d9), the Report's sections order (b89e35b),
  the 5 MB bound (f4b4150, now 8 MB); the slowness itself is what 64e0486/ce2a51c fix. The
  worktree needs dev merged in before these can pass; a fixer may not merge. Still the
  ticket's: the two Report sentence tests' `[^.]*` (above).
- Review fixes. Fixed: the model choice is `_cost_decision_chosen_of`, an explicit loop with a
  `best` fallback; the cost units are read by one `cost_units_of(run_file)` and named in
  captions by `_cost_units_text`; the cost curve's graph id is
  `artifact_id_of(COST_CURVE_GRAPH, target)`; the Confirmation
  Claim's text is `decision_with_confirmation`'s whole sentence (the Validation decision,
  then its check), with no prefix stripping; `_cost_check_of` takes `rows` and `held_out`
  apart, reads the rule from `_cost_rule_of` rather than back from the table, and its
  `checked`/`redrawn` are `confirmed`/`confusion`; `_cost_decision_of` takes `inputs`, not
  `study_folder` and `run_file`. The two Report sentence tests' `[^.]*` is now
  `IN_SENTENCE`, which lets a decimal point through (a test defect: the right sentence
  failed them).
- Rows for the one-function table: | The units the Objective states its costs in |
  `steps_explore_models.cost_units_of(run_file)` | Reviewer |
- Declined, with why: (1) the Units at positions: its one home is beside `ModelRows` in
  `suite_models.py`, where `_scores_of` already writes it, and four copies outside Files
  (`suite_models`, `understanding`, `steps_explore_interactions`, `steps_explore_segments`)
  would move to it; `_units_at` stays this ticket's one site until that refactor, which the
  maintainer is asked for. (2) The `replace("table:", "graph:")` copies in four other files
  are not this ticket's; the one it added is gone. (3) A separate cost module: a new file is
  outside Files; the cost logic stays in the models step, which the Confirmation step reads
  as it reads the step's other helpers. (4) The `dict[str, dict[str, float | str]]` cost
  matrix is what `error_costs.decisions_from_costs` takes; a record for it belongs in
  `error_costs`, outside Files. (5) Spec: a yes/no Target reading the best calibrated
  Confirmation-checked model, rather than greying the best, is a choice left for the user to
  confirm (greying only where none passes). (6) Spec: the Confirmation step re-chooses on
  Validation (a second bootstrap, under a second) because `error_costs` saves no rule
  between steps. (7) The guide entries: 26 wrote `threshold-from-costs`, `cost-weighted-rule`,
  `cost-curve` and `calibration-curve` (whose Runs as name `error_costs`, `cost_curve_chart`
  and `validation_calibration_of`), but the Report's guide is `guide.html`, which only 48
  regenerates; citing them now fails every honesty check ("A guide link the page holds no
  entry for"), tried and reverted. For 48: once it regenerates the guide, `COST_ENTRIES`
  should cite threshold-from-costs, cost-curve and calibration-curve for a yes/no Target and
  cost-weighted-rule for classes, beside unit-resampled-interval. (8) Spec: the beginner reader's report, `--full` and a green
  `report_checks` run are the finish phase's, after dev is merged in (the 8 MB bound and the
  sections-order and segments-citation fixes are on dev).
- Review fixes, run: the ticket's cost tests in both files (`-k "cost or costs or decision or honesty or without_costs"`, `-n 0`) pass, the two Report sentence tests included; of the honesty tests only `test_a_report_with_fills_passes_every_honesty_check` fails, on the two segments citations already noted.
- **Wording phase** (2026-12-09): [Beginner-reader report](../reports/37-beginner-reader.md),
  saved with its absolute path written as `<user folder>`. Fixed: stops 2 (the cost table's
  caption says a yes/no decision reads the first model in the leaderboard's order whose chances
  pass the calibration check, the best where none does), 5 (the threshold's interval is from
  choosing it again in each resample of whole Units), 6 (the cost curve's rows are at the 1st
  to 99th percentiles of the Validation chances, the threshold chosen and 0.5), 7 ("Each row
  counts once, with no weights"), 8 (the decision "is shown in its own table"), 9 (the redrawn
  confusion caption says each predicted column counts the rows decided as that class) and 10
  (the caption glosses the most_likely, _low/_high and warning columns). Left, outside Files:
  stop 1 (the cost guide entries, for 48), stops 3, 4 and 11's "since … because" (the Claim
  text and warning are `error_costs.py`'s), 11's greyed framing (`report.py`), 12
  (`charts_models.py`), and the four claims-more-than-numbers points, for the user.
- **Finish** (2026-12-09): committed the build (1eb3a64), merged dev (28c0a7f; conflicts kept
  both sides: the cost decision beside the search's gain and plain fits, the walks' costs
  beside the search turned off; the Report tests read costs through `example_explore_run`, and
  the 5 MB size test went as dev removed it). The cost guide entries were already in
  `docs/guide/` and `guide.html` (regenerating changed nothing), so `COST_ENTRIES` now cites
  them by rule (c4c1cd8): threshold-from-costs, cost-curve and calibration-curve for a yes/no
  Target, cost-weighted-rule for classes, each beside unit-resampled-interval, pinned in
  `test_the_validation_decision_is_an_exploratory_claim_in_the_targets_units`. The merge left
  `_confirmation_of` one line over the standard's body length (the search gain and the cost
  check each added one), so its Segments set-up moved into `_segment_parts_of`. Run by node
  id (`-n 4`): the ticket's seven steps tests and two Report sentence tests, the honesty,
  chart-contract, search-off and fills honesty tests, the go stops, both `top_slots` tests,
  the quantile fits, both period Segments tests and the sections order: 23 passed; after the
  refactor, the Confirmation check, Segments-wait, honesty and period-outside-level tests
  again; `tests/repo` passes. Left: `--full`, for the stage's checkpoint.
