# Data quality rules and duplicates

Type: task
Status: resolved
Blocked by: 11, 13, 17, 52, G5

## What to build

D30, in the place and form G5 settles:

- **Duplicates** (D30 Q17): exact duplicate rows get a Proposal to remove them, with a count; a
  repeated Unit key where one row per Unit is expected gets a warning and a Proposal.
- **Rules** read from the Run file by a small fixed grammar, never `eval`: such as
  `"end_date >= start_date"` and `"0 <= discount <= 1"`; each evaluated as a whole-column
  operation.
- **Failures**: by default a rule's failing rows are left out with a count, or the run refuses
  for a rule marked so.
- **The Report**: prepare's Report gains a "Data quality" section: each rule, its failing
  rows, what was done; the duplicates found.

## Files

- `eda_helper/data_quality.py`, `eda_helper/steps_prepare.py`, `eda_helper/report_prepare.py`
- `eda_helper/workflows.py` (prepare's `data_quality` step and the keys it reads; from 11)
- `docs/guide/data-quality-rules.md` (new)
- `tests/toolbox/test_data_quality.py` (new), `test_steps_prepare.py`, `test_report_prepare.py`

## Implements

D30 Q17; D01 Q35 (data quality rules and duplicates).

## Done when

- The grammar reads every form G5 allows and refuses anything else, naming the rule and what it
  allows; a test shows no rule reaches `eval`, `exec` or an attribute.
- Scaling: rules doubling the rows (250,000 to 500,000), and doubling the number of rules, each
  at most 2.5 times as long; memory flat as rules double.
- prepare's Report on the example, with a planted duplicate and a planted failing rule, shows
  the section and passes `report_checks`.
- The section, Proposals, refusals and guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

**From 11** (2026-12-05): the `data_quality` step joins prepare in `workflows.py`, which 11 left
outside this ticket's Files; it is in them now, as no other open ticket lists it. `quality_rules`
is read by prepare's Report only until this step reads it.

**Tests phase** (2026-12-05): `tests/toolbox/test_data_quality.py` pins `data_quality.read_rule` (grammar, `.columns`, refusals naming the rule and every operator; no `eval`/`exec`), `rule_failures(rules, columns)` (`.counts` per rule, `.rows` failing any; missing never fails), `duplicate_rows`, `repeated_keys`, and slow scaling (rows, rules, flat memory); `test_steps_prepare.py` pins prepare's ◆ `data_quality` step 5 of 8 through `go` (`duplicate_rows` and `repeated_unit_key:<column>` Proposals, failing rows and accepted duplicates left out of the Clean dataset, `refuse` and bad rules refused, reads `quality_rules`); `test_report_prepare.py` pins the "data-quality" section on the example and on it with a planted duplicate and failing rule, and Rows dropped's counts.

**Implement phase** (2026-12-05): `data_quality.py` reads a rule by a tokenizer and a fixed shape check (no `eval`), checks each comparison as one numpy operation (a missing side holds, per comparison; a date only against a date column), finds duplicates by folding each column's `pd.factorize` codes into one code per row, and repeats by `duplicated` on non-missing keys. prepare's ◆ step 5 `data_quality` reads `quality_rules` and `decisions`; `quality_rules` left `report_reads`. Choices the ticket left open: a Unit key is a column whose `unit_key:` Proposal went ahead, and it repeats only on rows that aren't duplicate rows; `repeated_unit_key:<column>` accepted leaves out each later row of a Unit (each Unit's first kept), rejected keeps every row. Rows are left out through a second column cache, `<typed columns>-kept-<digits>`, written once every Proposal of the step has a Decision; the later steps read the cache `profile:data-quality` names. The Report's "Data quality" section shows `table:quality-rules`, the duplicates and repeats, the rows left out and the step's Proposals; Rows dropped gains the step's line, and the opening says the rows kept. It doesn't link the new guide entry, `data-quality-rules`, since `guide.html` isn't regenerated until 47; link it then. Routine edits outside Files: `docs/workflows.md` regenerated; `test_workflows.py` (prepare's Decision steps; quality_rules now read by the data_quality step, not the Report, the test renamed), `test_study.py` and `test_example_study.py` (8 steps) expectations updated. Left undone (outside Files): `rules.json` needs prepare's `data_quality` step cost (`test_costs.py` x2, `test_steps_prepare.py::test_each_prepare_step_leaves_no_size_of_its_stated_cost_not_known` fail until it does); `docs/main-readme.md`, `copilot/04-answering-proposals.md` and `tests/repo/test_readme.py` still say "Step 3 of 7" / "Step 5 of 7: transforms"; `run.py`'s `_delete_superseded_caches` doesn't delete stale `typed-columns-<dataset>-<digits>` caches when the export reads a `-kept-` cache.

**Review fixes** (2026-12-05): fixed: `_refuse_rule -> NoReturn`; `_refuse_failing_rules` renamed `_check_failing_rules`; `_comparisons_of`'s shape check is a plain loop; `_typed_columns_of` finds the Artifact by a loop; the `operator` module is no longer imported whole (its six functions are), so `Comparison.operator` shadows nothing; the four refusals' tail is one constant, `CHANGE_THE_RULE`; `_side_text` and its `:g` are gone, the date refusal naming the date column instead (quoting a number through `number_text` would round it, misquoting the rule); `_split_options` now reads the Unit keys by `_unit_keys_of`, so a prepare run has one reader of them. Declined, each with why:
- `run_plan.unit_keys_of` as the one reader: it answers another question (the Unit keys of a Clean dataset's copied Run file, the Split's Unit key among them, which names many rows per Unit, so wrong for repeats), and `run_plan` is outside Files; the `"unit_key:"` prefix as one constant shared with `column_types.py` and `run_plan.py` is the maintainer's refactor.
- Guide link from the Report: deferred to 47, which regenerates `guide.html` (as the Implement comment says).
- `(kind, text)` pieces and `str | float` sides: private to the reader, two kinds each; a record adds a type for no new rule. The `found` dict: it is the Artifact's JSON data, which `report_prepare` reads as JSON, as every Artifact is read.
- The step's name `data_quality`: prepare's steps are named for what they make (`raw_data_profile`, `type_proposals`), and the name is the ticket's (Comments, from 11); the `quality` alias follows.
- Long function: under the cap, each line one step of the order the docstring gives; no piece is reused.
- Memory of `open_clean_dataset` for `duplicate_rows`: the column cache opens columns memory-mapped and `duplicate_rows` reads one at a time; the slow flat-memory test holds it.
- Beginner reader and the slow scaling run: Definition-of-done steps after this phase. `rules.json` cost, the README/Copilot "Step N of 7" text and `run.py`'s stale cache deletion: outside Files, left for the maintainer (Implement comment).

**Beginner reader** (2026-12-05): [21-beginner-reader.md](../reports/21-beginner-reader.md)
(its scratchpad paths written as `<scratchpad>`, since no tracked file holds one). Fixed from it:
stops 5-8 (refusals: an operand pair with no operator between names both and says `and` is the
only joining word; "is not a column, a number, an operator or "and""; `"and" stands only between
two comparisons`; a date compared with a number column names it), 13 ("not counting duplicate
rows" in the Report, the Artifact caption and the guide), 14 (the `profile:data-quality` caption
says the folder in the Study, not "typed columns"), 15, 16, 17, 18, and the guide's
`DataFrame.duplicated` source line. Left for the user, each changing what a sentence claims or
outside Files: stops 1-4, 9-12, 19, 21, and the guide's "every column matches" (rows are
compared as read as their types); 20 is 47's.

**Maintainer** (2026-12-05): the edit outside Files the fix phase was blocked on: prepare's
`data_quality` step gets its stated cost in `rules.json` (method `data_quality`,
O(n·(c + rule_comparisons)), with the new size `rule_comparisons`, the comparisons in the Run
file's rules), and the step reports that size.
Routine: `eda_helper/dashboard.html` regenerated for the new stated cost.
