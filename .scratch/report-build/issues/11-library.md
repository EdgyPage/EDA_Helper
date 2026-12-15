# Assemble the Evidence library and Model cards

Type: task
Status: claimed
Blocked by: 06, 07

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q20, 28, 53, 64

Provide shared destinations for the Test ledger, methods, Lineage, inputs, Model cards and Run summary. Link from the relevant Topics and retain local interpretive context. Index all tests, including undisplayed results in the full Report.

## Files

- `eda_helper/report_library.py` (new)
- `eda_helper/report_explore_cards.py`
- `tests/toolbox/test_report_library.py` (new)

## Done when

Cross-check ledger counts, methods and card identities against saved evidence. Navigate from model selection and evaluation to one card. Test repeated names across Targets, empty sections and paginated ledgers.

## Comments
