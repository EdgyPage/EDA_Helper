# Data quality rules and duplicates

Type: task
Status: open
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
