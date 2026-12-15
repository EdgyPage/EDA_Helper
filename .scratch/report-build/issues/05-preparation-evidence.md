# Preserve evidence for Raw and Clean comparisons

Type: task
Status: claimed
Blocked by: 03

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q7, 11, 15, 31–32

Inventory pre-script profiles, row counts, exclusions, type and quality decisions, Split and final population. Save reusable summaries with provenance. Use aggregate counts globally and restrict detailed comparisons to reconstructable Training populations. Keep analysis independent of original source files.

## Files

- `eda_helper/steps_prepare.py`
- `eda_helper/clean_dataset.py`
- `tests/toolbox/test_steps_prepare.py`

## Done when

Use a script that changes rows and a later exclusion. Detect shifted group shares and distributions without claiming bias. Explain missing comparability. Changing a held-out Target cannot change Training summaries. Verify bounded reads.

## Comments
