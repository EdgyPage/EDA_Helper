# The leakage audit

Type: task
Status: resolved
Blocked by: 11, 18, 21, G6, G7

## What to build

D29's table, where G6 and G7 put each check:

| Problem | What happens |
|---|---|
| A single column almost predicts the Target alone (AUC over 0.95, or R² over 0.9) | A Proposal to leave it out, with a warning |
| A column recorded after the outcome (from the Run file's times, G6) | Refused |
| A child of the Target in the drawn Causal graph | Refused as a Predictor |
| An identifier that predicts (G7) | A Proposal to leave it out |
| Duplicate rows across the Split's parts | Counted and warned; the Split keeps duplicates in one part |

## Files

- `eda_helper/leakage.py`, `eda_helper/run_plan.py` (the checks at the Run plan, G7),
  `eda_helper/split.py` (duplicates kept in one part), `eda_helper/report_prepare.py` (the
  duplicates' warning)
- `docs/guide/leakage-audit.md` (new)
- `tests/toolbox/test_leakage.py` (new), `test_run_plan.py`, `test_split.py`,
  `test_report_prepare.py`

## Implements

D29; D01 Q35 (a leakage audit); D01 Q25's "a child of the Target flagged as possible leakage"
as D29 settles it.

## Done when

- Each row of the table, on a planted column, gives what it says; the refusals name the column
  and why.
- Scaling: the one-column checks doubling the rows and doubling the Predictors, each at most 2.5
  times as long; memory flat as Predictors double, one column held at a time.
- The Proposals, refusals, warning and guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `tests/toolbox/test_leakage.py` (new) pins `leakage.one_column_findings`, `after_outcome_findings`, `child_of_target_findings`, the `Finding` record (column, target, problem, sentence) and `TOO_GOOD`/`IDENTIFIER`/`AFTER_OUTCOME`/`CHILD_OF_TARGET`, with the one-column checks' scaling and flat-memory tests (slow); `test_run_plan.py` pins explore's Run plan proposing a too-good Predictor out (with a warning) and a predicting identifier out (no warning), and effects' plan refusing a date after `effects.outcome_time_column` on a Training row and a child of the Target's Node in `inputs.causal_graphs`; `test_split.py` pins `split_of(..., duplicate_groups=...)` keeping each duplicate group in one part; `test_report_prepare.py` pins the Split section's warning when duplicates were kept (count, "one part") and none when they were left out. Wiring `duplicate_groups` into `steps_prepare.py` is a caller update; each row's duplicate group comes from the same folding as `data_quality.duplicate_rows` (outside Files).
- Implement phase: `leakage.py` fits each Predictor alone (a category's or identifier's level means, a number's or date's 20 Training-quantile bins) on the Training part, scored on Validation: too good past AUC 0.95 / R² 0.9; an identifier predicts when its squared-error skill over the Training-mean baseline has a Unit-resampled interval (run's level) above 0; after-outcome compares a date Predictor with `effects.outcome_time_column` on Training rows; "child" is read as a direct child (an edge out of the Target's Node), not every descendant. `run_plan.py`: explore appends one `leave_out:<Target>:<column>` Proposal per finding (change `{"target", "leave_out"}`, warn only when too good), in the first dataset holding the Target; effects adds the two refusals to the Run plan's `refuse`. A multi-level category Target is not checked. `split_of(duplicate_groups=)` makes a row with no Unit key (every row, with none) one Unit with its copies. `report_prepare` warns in the Split section from the data quality artifact's count when `duplicate_rows` wasn't accepted. Left for the maintainer (outside Files): wiring `steps_explore` to drop an accepted `leave_out:` Predictor, and `steps_prepare` to pass `duplicate_groups` (needs a `data_quality.duplicate_groups` from the same folding); until then the Proposal's and the Split warning's "kept in one part"/"leaves it out" don't yet hold. For CHANGES.md: explore's Run plan proposes leaving out a Predictor too good to be true or an identifier that predicts; effects' Run plan refuses a date recorded after the outcome and a child of the Target in the drawn Causal graph; kept duplicate rows are warned at the Split.
- Caller update: `eda_helper/workflows.py`, effects' Run plan step now reads `effects.outcome_time_column` (the plan reads it for the after-outcome refusal).
- Regenerated `docs/workflows.md` for that read.
- Review fixes: renamed `leakage._scored`/`_too_good`/`_predicting_identifier`/`_units_of` to `_one_column_fit_of`/`_too_good_finding_of`/`_identifier_finding_of`/`_unit_keys_of` (the last makes keys that `unit_codes_of` turns into codes, so it is not a second Unit-code maker); the NaN-passing `not x > y` tests are now `math.isnan(x) or x <= y`; `run_plan._predictors_held` is the one filter both leakage checks use; `split._unit_keys_of`'s `own` is `keys_alone`, with a comment.
- Declined: `_numbers_of`/`_numbers_of_target` duplicating `cache.measure_values` (that reads text as numbers; these read the Clean dataset's typed columns and dates); `_skill_of`/`_auc_of` as second copies (no R² or AUC function exists elsewhere in `eda_helper/`); Lineage (a rejected `leave_out:` Proposal names its column, so `lineage.run_lineage_of` already writes its "left as it was" entry; only the run plan's own Proposal is in `changing_no_column`); passing `_Dataset` to `leakage.py` (it is run_plan's private record, and leakage reads plain columns, as the tests pin); a `Finding.problem` type (the four constants follow the Toolbox's string-constant convention); one-name Workflow tuples (`TEST_GRID_WORKFLOWS = ("explore",)` is the file's existing form); `SEED = 25` (every module's seed is an arbitrary fixed number); `_leakage_refusals` reading `_Dataset` fields (a record of plain fields).
- Spec review: the duplicate wiring in `steps_prepare`, and explore acting on an accepted `leave_out:`, remain outside Files for the maintainer (above); until the wiring lands, the Split warning's "in one part" is untrue in a real run, so it should land with this ticket's merge. "Child" as a direct child, a multi-level category Target left unchecked, the identifier's interval rule and the Workflows each check runs in are this ticket's readings, recorded above. CHANGES.md and the beginner reader are the Definition of done's later steps.
- Beginner reader (opus): [25-beginner-reader.md](../reports/25-beginner-reader.md), saved as given but for its opening path, written relative (no tracked file holds a user path). Fixed from it: the module docstring's contradiction on a row missing the column, its 20 bins and skill written as 1 - (fit's squared misses / baseline's), `one_column_findings`' type strings, part masks and Unit codes, "Empty" for `child_of_target_findings`, "identifier Predictors", a Predictor that *measures* a child Node (direct children only, said in the guide and docstring), the child refusal and guide attributing cause to the drawn graph, the too-good sentence's "would" and the after-outcome refusal's "can't" softened to their own hedge, the identifier sentence reading its skill as the share of the baseline's squared misses cut, the guide's reason rule (any Decision on a warned `leave_out:` needs a reason, as `run.py` refuses) and the warning's double negative, a multi-level category Target unchecked whole, the bootstrap named, an identifier other than the Unit key crossing parts, "as well as" for "beside", "a real signal" for "a finding", the duplicates warning split in two, and `split.py`'s two senses of "no Unit key". Left for the user: listed in the wording phase's reply.
- Fix phase: both `--full` failures (`test_end_to_end.py`'s resume test, in the Run plan's time estimate, and `test_readme.py`'s `Step 3 of 7`) fail the same way on the base 0841809 without this ticket's change; dev fixes them in 8e67772 and fd4a272, which this branch lacks, so they clear when dev is merged in. Nothing changed for them here.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| Predictors that, alone, predict their Target too well, or identifiers that predict it | `leakage.one_column_findings` (25) |
| Date Predictors recorded after the outcome | `leakage.after_outcome_findings` (25) |
| Predictors measured by a child of the Target's Node | `leakage.child_of_target_findings` (25) |
- Maintainer, the wiring left outside Files: `data_quality.duplicate_groups` is each row's group of exact duplicates (`duplicate_rows` is now built on it), and prepare's Split reads it where the data quality step proposed leaving duplicates out and no Decision accepted it (`steps_prepare._kept_duplicate_groups`), so the Split warning's "in one part" holds; `test_the_split_keeps_each_kept_copy_in_one_part_with_its_row` fails without it. explore's reading step reads `decisions.leave_out:`, a new prefix read in `workflows.run_file_sections` (the Decisions whose ids start with it), so an accepted `leave_out:` drops its Predictor while a later Decision, such as on pruning, keeps every step before; a declared hypothesis naming a Predictor left out is refused, naming it and the Proposal to reject. Declined: the one-function table rows, since each leakage check has one caller (the Run plan) and the table holds recurring tasks. CHANGES.md waits for the 0.2 release check.
