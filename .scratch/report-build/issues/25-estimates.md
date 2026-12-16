# Measure and estimate Report costs separately

Type: task
Status: resolved
Blocked by: 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q54–55, 59–60

Record applicable and generated Topics, pages, unique and reused Artifacts, HTML totals, largest page, packet bytes and generation costs. Distinguish analysis, graphs, assembly and verification in estimates. Supply named baseline, workload, measured range and uncertainty where available.

## Files

- `eda_helper/run_summary.py`
- `eda_helper/runtime_growth.py`
- `eda_helper/run_plan.py`
- corresponding tests

## Done when

Check known weighted totals, concurrent overlap, restricted and incremental rebuilds, missing history and mismatched workloads. No invented ratio or unsupported total. Show theoretical costs separately. Keep generation measurements consistent with published files.

## Comments

- Tests phase. Six focused cases failed on 233d5ee. The plan borrowed 750 seconds
  for a step with no rate. Keep supported steps and name the baseline, withhold
  the total and explain gaps across analysis, graphs, assembly and verification.
  Use comparable historical samples for pre-run projections, separate from costs
  inferred from operations. `runtime_growth.compare_components` takes named
  baseline and sample intervals in seconds. Their unions take 10 and 21 seconds
  despite overlap. Give median ratios and observed ranges for like workloads.
- `run_summary.report_metrics(run_folder)` reads the current generation. Check a
  graph shared by two Topics, then just one retained Topic, against the files.
  Generated counts included Topics, rebuilt counts fresh renders. A prepared
  drawing supplies no graph duration. Show metrics in the library Run summary.
  The maintainer approved edits to `report_publish.py` to measure publication.
  Run the focused tests with `-k "report_estimates or prevents_a_total"` on
  `test_report_estimates.py` and `test_run_plan.py`.

- Implementation phase. The publisher stores counts, file sizes and measured
  preparation and verification times with the generation selected by overview.html.
  The library reserves space before pagination so the summary includes its own bytes.
  The cost excludes switching the overview and refreshing the working packet.
- Approved edits to report.py and report_library.py pass requested graph seconds
  and display generation figures. The coordinator will supply ReportPlan.graph_seconds
  from ticket 16. A prepared drawing alone supplies no duration.
- Approved run.py edit compares the current settings when presenting an open Run
  plan. Step read scopes stay unchanged. Historical operation rates stay separate
  from median elapsed time ratios and their observed ranges. Missing rates no
  longer borrow another step's time. The serial runner contributes step durations.
  Interval comparisons count overlap once.
- Ruff passed. Focused pytest with -n 0 over test_run, test_run_plan,
  test_run_summary, test_runtime_growth, test_report_estimates, test_report_publish,
  test_standard and test_toolbox_registry passed 312 checks with six deselections,
  including the two cases below. Rechecked synthetic publications after tightening
  Topic and graph matching. A pair with supplied graph times of one and two seconds
  gave a 0.5 graph ratio against the second run.
- Fixes phase needs two test corrections. The shared histogram produced five
  pages for two Topics and four for one retained Topic, including overview,
  gallery and library both times. test_generation_costs_follow_the_published_selection
  subtracts only two. All other assertions passed in a manual reproduction.
  test_publication_keeps_pages_identical_across_budgets needs to account for
  variable times in the library's generation-metrics paragraph. No test edits
  in this phase. Run scaling at integration.

- Fixes phase. Counted the gallery alongside the overview and library. The
  budget comparison checks the two measured times against the manifest before
  comparing the remaining page text. Eight focused checks and 5,546 near
  checks passed after the gallery correction.
- Spec review. The workload includes analytical Decision answers, changed
  values and stale flags. It excludes plan approval and bookkeeping so a
  pending Run plan can match a finished one. A real `run.go()` at that gate
  compared two measured histories and withheld the comparison when one had
  a different Predictor exclusion. The test reproduced the defect before the fix.
  Generation comparisons store the baseline run, generation identifier and
  seconds. A replacement test checks those measurements and the ratio after
  the previous generation has gone.
- Standards review. Moved the shared folder pattern, RunFolder and runs_of
  to run_file.py beside the Workflow names, preserving the workflows.py
  imports. This lets both callers enumerate runs without a cycle. The Run
  plan identifier lives there too. A pending plan uses dataset_sizes_of
  with dimensions_only to avoid reading Split columns. Used f-strings and
  count_of for workload dimensions.
- [Beginner reader](../reports/25-beginner-reader.md). Added baseline times,
  an estimated elapsed duration when supported, the reason for a missing
  total and an explanation of first-publication rebuilds.
- Doubling comparable histories from 24,576 to 49,152 runs with four
  overlapping or adjacent intervals each gave median growth of 2.01×
  across five pairs (1.96–2.06×). Peak bytes rose from 1,863,912 to 3,641,128.
  Focused `--full` checks across the eight implementation files above passed
  319 checks with one sandbox-denied dataset rename. That check passed on
  retry alongside all eight estimate checks including replacement. Ruff passed.

- Standard flagged the decorator spelling on RunFolder in run_file.py.
  Used the existing dataclass import and kept the record frozen and keyword-only.
  All 146 checks in test_one_way, test_run and test_report_estimates passed.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Read the selected generation's measurements | `run_summary.report_metrics` (25) |
| Compare time intervals against a named baseline | `run_summary.compare_components` (25), exposed through `runtime_growth` |
| Identify matching settings and dataset dimensions | `run_summary.workload_key` (25) |
| Estimate a repeat from comparable finished runs | `run_summary.component_estimate` (25) |

## Answer

The library counts Topics, pages, Artifacts and bytes for the generation the
overview selects. It distinguishes retained pages from fresh renders. A Run
plan estimates analysis, graphs, assembly and verification from comparable
runs, names its baseline and explains gaps. Overlapping intervals count once.
The plan withholds a total when measurements are missing and shows operation
costs separately.

Workflow adapters must keep Report work out of analysis time. Ticket 16 supplies
measured graph time through `ReportPlan.graph_seconds`. Leave it unknown when
only a prepared drawing is available. Publication measures assembly and
verification separately.

Near passed 5,546 checks. The focused full run passed 319 checks and the
Windows rename passed on retry. Standard's sole failure passed with the 146
focused checks after the decorator fix. The growth measurements above cover
history comparison. The integrated scaling run remains with the maintainer.

On dev the shared request processor supplies elapsed time to Prepare,
Describe and Explore. The publisher includes Topic drawings in Artifact
counts. The full Prepare walk passed. The Explore comparison now verifies
durations against the publication and reported byte totals against disk
before comparing the remaining bytes. All eleven affected checks passed.
