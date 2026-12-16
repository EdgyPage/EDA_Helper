# Publish the four Prepare Topics

Type: task
Status: resolved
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

- [Beginner reader](../reports/16-beginner-reader.md) reviewed the migration wording.

- Tests phase at `233d5ee`. Return a ReportPlan with Clean lineage. Supply
  Section lists from PREPARE.topics renderers and retain the detailed card,
  quality, transform and Split checks. Use library links for methods and lineage.
  Shared report_checks helpers published_text(folder) and topic_path(folder, key)
  come from the coordinated helper change. Update the Prepare registry bindings
  in workflows.py when changing the renderer signatures.
- Red with test_report_prepare.py -n 0 -k "overview_links or uneven_split".
  Both runs completed but lacked overview.html. The planted profile recorded
  50,185 rows, two exclusions, 50,183 retained and 9,161 left out at the Split.
  Display the saved reason for unavailable Raw Training membership. A separate
  renderer check supplies an older profile without preparation history or Raw files.
- Implementation at `233d5ee` updates the Prepare bindings in `eda_helper/workflows.py`.
  Each renderer returns Sections. Data preparation accepts the publisher's links
  to register its card drawings. `report_prepare.impact_html(folder)` uses only
  the Clean profile for Training counts, summaries and unavailable comparisons.
  Ruff passed on both modules and the diff passed whitespace checks. The focused
  run stopped on the pending shared ReportPlan field `data_names`. Recheck after
  integrating that field, CSS and opening HTML. Check requested graph placement
  separately since the gallery defaults to EDA, outside Prepare's four Topics.
- Fixes phase. Open and stale column Proposals link to their Decision blocks
  inside the same Columns section. The impact table explains incomplete Raw
  Training coverage with the saved row counts and reason. Missing history
  leaves a notice. Requested drawings use Data preparation as their Prepare
  placement. The graph test supplies a named Clean input for column requests.
- With coordinator approval, exposed `report.not_drawn_html` in `eda_helper/report.py`
  for refusals and requests over the limit, and updated its existing caller.
- All 46 focused checks passed in test_report_prepare.py with Explore excluded
  and `-n 0`. After using RAW_FOLDER for the saved Training key, the repository
  one-way check and partial coverage check passed. Ruff passed on all three files.
- Reader fixes clarify what the checks cover and how to find the evidence and
  Decisions for each column. The revised population wording failed against the
  old overview as expected.
- Coordinated edit to `eda_helper/notebooks.py` points to the path printed by
  `run.go()` for either publication format. Full instructions belong to 29.
- Updated `tests/toolbox/test_workflow_notebooks.py` to check the printed file
  and its findings or Summary via report_checks. All 70 notebook cases passed
  with `--full -n 0`, then 24 focused notebook cases passed with the revised
  helper. Both runs exposed a second copy of the old wording in the Prepare
  overview. It now shares the Topic context and the failed summary test passed
  on its own. Ruff and whitespace checks passed.
- Review fixes. The planted run failed the new overview check on the missing
  rule. With only Preparation impact selected, publication now keeps the
  failed rule, the balance warning and the 9,161 rows outside fitting and
  scoring, with packet links. The overview also warns about kept duplicates.
- The saved preparation history now enters the packet before the publisher
  hashes it. This covers source counts, missing values, types, quality rules,
  Cleaning scripts, Decisions and Training summaries. Describe and Explore
  can use register_preparation, preparation_id and impact_html. Updated
  workflows.py to pass the registered links to Preparation impact.
- Coordinated edit in report.py shares the Objective, confidence level and
  notices for open Proposals and repeated Confirmation openings, with links
  to the library. All graph callers now receive the same refusal and limit
  notices. Explicit defaults, path checks, f-strings and formatted JSON
  address the remaining Standards findings.
- Graph placement is only a plan check for Prepare. The Dashboard omits
  graphs from Prepare and the Run file validator refuses them at publication.
  The publication test verifies that refusal. Seven focused checks including
  the graph limit and excluded Topics passed, as did Ruff and whitespace checks.
  All 47 Prepare file checks with Explore excluded passed on the final run.
- Coordinated Standards fixes in report_pages.py and report_publish.py use
  f-strings for the page body and default missing lineage explicitly.
  Ran `-m pytest tests/toolbox/test_report_pages.py tests/toolbox/test_report_publish.py
  -n 0 --full -s` and Ruff on those four files. Both passed. With 20 sections
  citing one graph, one preview grew from 400 to 800 KiB of UTF-8 title text
  and rendering took 1.88 times as long. Publishing 16 then 32 one-row
  drawings with one SVG and CSV each took 1.93 times as long from scratch
  and 1.60 times with reuse. Cached publication skipped the Topic renderer.
  Damaging either file in a two-graph packet caused one fresh render and
  restored all four files byte for byte.
- Preparation impact shares one preview for saved column types, Decisions,
  quality rules and Cleaning scripts. Five focused cases passed before the
  standard run flagged a nested comprehension. The preview now builds one
  row at a time and formats both counts with `number_text`. The tree rules,
  all five focused cases and Ruff passed on recheck.
- Shared publication changes pass page assets through report_library.py and
  report_overview.py. report_topics.py records which renderers need links.
- Shared walk helpers in tests/toolbox/report_checks.py, end_to_end.py and
  explore_walks.py follow published pages and check the saved evidence.
  test_report_pages.py and test_report_publish.py cover growth and reuse.

## Answer

Prepare now publishes Data quality, Data preparation, Population and sampling,
and Preparation impact through the shared publisher. The synthetic walk traced
50,185 rows to 50,183 retained after two exclusions. The overview keeps the
failed rule and the warning about 9,161 rows outside fitting and scoring even
when only Preparation impact is selected. The evidence packet preserves the
quality findings and Decisions for reuse. Older profiles explain missing history.

Near recorded 7,739 passes and three skips. The three failures passed after
fixes. Standard's one failing tree check also passed on rerun. All eight full
Prepare checks passed. The Comments record both reviews and the reader fixes.
