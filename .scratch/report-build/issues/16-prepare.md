# Publish the four Prepare Topics

Type: task
Status: claimed
Blocked by: 05, 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q7, 11, 15, 31–32

Move Prepare to the shared publisher. Separate Data quality, Data preparation, Population and sampling, and Preparation impact. Cite the original population, recorded decisions and retained population. Retire superseded Prepare rendering.

## Files

- `eda_helper/report_prepare.py`
- `tests/toolbox/test_report_prepare.py`

## Done when

Walk a synthetic source with duplicates, a failed quality rule, exclusions and an uneven Split. Trace counts and warnings to saved evidence. Check missing-history explanations and reusable quality findings.

## Comments
