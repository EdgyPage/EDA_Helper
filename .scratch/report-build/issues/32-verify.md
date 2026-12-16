# Verify the integrated Report architecture

Type: task
Status: claimed
Blocked by: 31

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q1–70, 75

Audit all seven synthetic walks against 01. Verify local links, independent reading, publication rollback, cross-run exposure, notes, selection, deduplication and obsolete code removal. Check growth per the ADR, including graph count with ledger size and Targets with models. Reuse earlier measurements where inputs match.

## Files

- tests/toolbox/ Report and Workflow integration and scaling tests
- tests/repo/ contract checks
- this map

## Done when

Document parity or an approved reason for each difference. Record reproducible workloads, growth ratios and peak bounds. Confirm the current Copilot sweep still stands after any fixes. All prerequisites, required reviews and checks pass. No version, release, push or main export.

## Comments

- Integrated growth evidence at runner cutover (5b58f2d), before documentation
  edits. Reproduce with `.venv/Scripts/python tools/run_tests.py scaling -n 0 -rP`.
  208 passed and one expected failure. Three timing checks initially exceeded
  their bounds with other tests running. At the same sizes and limits, the
  blanket and missing-data reruns passed. Unit history still measured 2.63×.
  With no other suites running the same test measured 2.35×. Seven independent
  repeats with the Toolbox imported first measured 2.11–2.43×, median 2.31×,
  for 250,000 to 500,000 rows at 25,000 Units. Each repeat used the existing
  _unit_history_job_at and _fastest_seconds_of helpers. Sorting and searching
  make a linear extrapolation unsafe. Do not hide the variability.
- test_publication_scales_with_topic_count, 8 to 16 Topics, measured 1.81×
  median elapsed and peak traced bytes 4,948,595 to 4,959,585.
  test_estimate_scales_with_comparable_history, 24,576 to 49,152 records,
  measured 2.23× median elapsed and peak 1,863,912 to 3,641,128 bytes.
  Operations doubled from 98,304 to 196,608. These are component workloads.
- Review the repeat Windows file lock in test_comparing when removing
  part.npy. The test retained an unused list of StepInputs through cleanup.
  Isolated reruns passed. Preserve the check that comparison works after
  the Clean datasets and caches are unavailable.
