# Identify possible exposure across a Study

Type: task
Status: claimed
Blocked by: -

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q13, 16, 66–68

Define a Study-local record of held-out findings made available by a generated Report. Resolve overlap using existing dataset identity, row identities where available, Split, Target and Lineage. Retain evidence of past exposure across replacement. Record availability without monitoring readers.

## Files

- `eda_helper/report_exposure.py` (new)
- `tests/toolbox/test_report_exposure.py` (new)

## Done when

Test same version, changed versions with partial overlap, related and unrelated Targets, ambiguous Lineage, missing history and independent Studies. Distinguish possible exposure, known disjoint observations and unknown history. Never infer who read a page.

## Comments
