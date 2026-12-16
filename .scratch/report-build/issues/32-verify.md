# Verify the integrated Report architecture

Type: task
Status: resolved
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
- The comparison test now copies only the two run folders to a new directory
  and checks for identical comparison HTML there. It no longer retains StepInputs
  or deletes potentially mapped files. The affected test passed with
  `.venv/Scripts/python -m pytest tests/toolbox/test_comparing.py -k two_runs_of_the_example --full -n 0`.
  The repository Ruff test passed after splitting the long assertion.
- Tests phase at b590fef. Reproduce with
  `.venv/Scripts/python -m pytest tests/toolbox/test_report_library.py --full -s -n 0 -p no:cacheprovider`.
  All 13 passed. The table gives five paired elapsed ratios (median and range)
  and separate traced peaks in bytes. Each row compares with its group's baseline.
  Graph work builds links, draws histograms of 800 synthetic orders and renders
  the library. Baseline 4 graphs and 512 Test ledger rows, 516 outputs. Their
  counts add. Card work renders the library from generated Model cards with
  prebuilt links. Baseline 32 Targets and 2 models, 64 cards. Their counts
  multiply. Median and peak limits are 2.5× for doubling and 5× for quadrupling.
  Fixed library costs matter at these sizes. These ratios cover neither model
  fitting nor whole Workflow runs and should stay within the measured ranges.

  | Graphs × tests | Outputs | Median (range) | Peak bytes |
  | --- | --- | --- | --- |
  | 8 × 512 | 520 | 1.18 (1.15–1.75) | 5,296,757 → 5,323,815 |
  | 4 × 1,024 | 1,028 | 1.29 (1.28–1.34) | 5,296,842 → 5,537,381 |
  | 8 × 1,024 | 1,032 | 1.46 (1.07–2.23) | 5,278,039 → 5,583,816 |

  | Targets × models | Cards | Median (range) | Peak bytes |
  | --- | --- | --- | --- |
  | 64 × 2 | 128 | 1.06 (0.95–1.08) | 5,039,105 → 5,087,203 |
  | 32 × 4 | 128 | 1.06 (1.02–1.19) | 5,037,830 → 5,078,595 |
  | 64 × 4 | 256 | 1.19 (1.16–1.22) | 5,039,074 → 5,150,401 |

- Spec found no issues. Standards flagged ambiguous names for the two pairs
  of workload dimensions. The loops now use `graph_count` and `ledger_rows`,
  and `target_count` and `model_count`. Workloads and limits stayed the same.
  All 13 Report library tests passed with `--full -n 0`. Ruff passed on the file.

## Answer

All 61 tests across the seven `test_end_to_end_*` files passed with `--full`.
In each Workflow, `test_each_report_rebuilds_from_checkpoints` found no
dangling Citations and matched [01's saved evidence inventory](01-baseline.md)
before and after rebuilding. No step ran and the run record stayed unchanged.
The text comparison allows for prior exposure on reopening and size notices.
The approved [cutover](28-cutover.md) replaced the single page with one
overview, independently readable Topics and shared evidence. The old renderer
is gone. The parity check covers evidence and text across current rebuilds.

The integration checks cover these cases in `tests/toolbox/`.

- **Rollback.** In `test_run.py`,
  `test_publication_preserves_the_last_complete_packet_until_the_switch`
  checks that a failed replacement leaves the complete Report available.
- **Sharing and local links.** In `test_report_share.py`,
  `test_selected_topic_travels_with_only_its_evidence` checks the Topic
  on its own. In `test_report_evidence.py`,
  `test_evidence_cannot_leave_the_report` rejects links outside the Report.
- **Cross-run exposure.** In `test_report_exposure.py`,
  `test_changed_version_compares_held_out_identities_across_the_split`
  checks overlap and `test_missing_publication_metadata_leaves_a_gap`
  checks incomplete history.
- **Notes and selection.** In `test_run.py`,
  `test_publication_rebuilds_only_the_annotated_topic_from_checkpoints`
  limits the effect of editing notes and
  `test_publication_reuses_a_retained_topic_when_only_selection_changes`
  checks reuse after a selection change.
- **Deduplication.** In `test_report_evidence.py`,
  `test_selected_claims_share_a_graph_its_data_and_indirect_evidence`
  checks shared support. In `test_report_library.py`,
  `test_two_topics_share_one_card_per_target_and_require_its_json`
  checks Model cards.

The Comments give the growth bounds, measurements and timing variability.
Near passed 578 tests after the Ruff fix. Standard passed and both reviews
are addressed. Only tests changed, so no beginner reader was needed.
[31's session end](31-copilot-end.md) confirmed the Copilot sweep was
current and these changes left its inputs unchanged.
