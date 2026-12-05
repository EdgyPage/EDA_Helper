# A claim's test and p-value

Type: task
Status: open
Blocked by: 02, 03

## What to build

D47 Q9 to Q13: each tested claim names its Test ledger row, and the Report writes its p-value
last.

- **Which claims carry a `ledger_id`** (D47 Q10): every claim from a hypothesis test: the
  grid's, the declared hypotheses' and their Confirmation checks, Segments' found p-values and
  period tests. (Interaction gains carry theirs in 28.) A measure with only an interval and
  effects' graph check carry none.
- **The sentence** (D47 Q11), in `report.claim_html`: after the interval and n, "(95% interval
  $9.50 to $26.50, n = 1,200; p = 0.004, 0.012 after Holm's adjustment over 3 declared
  hypotheses)"; an exploratory claim "after Benjamini-Hochberg over 140 tests"; below 0.001
  "p < 0.001"; the level the run's (v02b-20); numbers through the one function (v02b-51). The
  size in business units leads; no word judges the p-value ("significant" stays banned). The
  claim links its Test ledger row.
- **Source lines** (D47 Q12): a graph drawn for a claim names the claim's test and its Test
  ledger row (02's `SourceLine`), with no p-value on the graph.
- **Checkpoints** keep `ledger_id`; a 0.2 Checkpoint reads with none.
- **The guide** (D47 Q13): the Holm and Benjamini-Hochberg entries regain the claim sentence.

## Files

- `eda_helper/suite_tests.py`, `segments.py`, `period_tests.py`, `checkpoints.py`,
  `steps_explore.py`, `steps_periods.py`, `steps_effects.py`, `report.py`
- `eda_helper/report_explore.py`, `report_periods.py`, `report_effects.py`, only where one
  writes a claim's sentence itself
- `docs/guide/holm.md`, `docs/guide/benjamini-hochberg.md`
- each changed file's tests

## Implements

D47 Q9, Q10, Q11, Q12, Q13.

## Done when

- On the example, every tested claim's `ledger_id` names a row that exists, with the same
  p-value the sentence writes (a test reads each Report's claims against its ledger).
- An interval-only measure and a graph-check claim show no p-value.
- The sentences match D47 Q11's forms, including "p < 0.001".
- `--full` (Report wording end to end). The changed sentences and guide entries: the beginner
  reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
