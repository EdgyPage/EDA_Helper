# Switch the runner and retire the single-page path

Type: task
Status: resolved
Blocked by: 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q46–50, 61–70, 75

Connect all seven Workflows to the shared publisher. Wire scope controls, sharing, snapshots,
historical rebuilds and cost records through public entry points. Replace old notebook and
Study destinations with the new overview. Remove remaining transition machinery, single-file
assumptions and obsolete helpers once replacements pass.

If an asserted Copilot contract must change in this commit, update its paired instruction
and task here under the session opened by 27. Define held-out cases before tuning and run
changed-input dev checks. Record the affected files for 30 to include in its full inventory.

## Files

- `eda_helper/run.py`
- `eda_helper/report.py`
- `eda_helper/study.py`
- `eda_helper/workflows.py`
- `eda_helper/notebooks.py`
- integration and public API tests
- paired Copilot instructions, tasks and checks only for contracts that must move together

## Done when

Every Workflow opens the correct overview offline. Test pause, resume, missing evidence, changed notes and stale runs. No new run needs report.html or legacy redirects. Preserve unrelated Dashboard and workflow overview paths. Existing artifacts remain readable where compatible.

## Comments

- The seven full walks exposed five rebuild and interruption differences.
  Both comparisons now verify the HTML total against disk before removing
  the variable count and padding. Effects checks the earlier run named in
  its estimate and verifies that the interrupted run lacks an overview.
  All five cases passed again with prior exposure checks intact.
- Standard found five failures. The two notebook assertions now check
  the Prepare and Experiment openings and Topic links. Historical guidance
  can still mention report.html. All four notebook walks passed. The other
  three cases passed along with the related full checks. Stub checks passed
  355 cases. The two changed-input Luna dev arms scored all file 01 tasks
  successfully. Routing cited an undefined instruction ID for T0113.
  Ticket 30 should review routing references.

- Periods reads the recurring test JSON from the run packet because the
  Proposal stop precedes publication. Prepare checks the histogram guide
  entry inside the published Methods article using the shared section ID.
  File 01 restores the Workflow notebook wording required by the glossary check.
  All 450 checks passed with --full -n0 across test_steps_periods.py,
  test_report_prepare.py, test_copilot_content_complete.py and test_copilot_files.py.
  Ruff passed on both changed test modules.

- Removed the obsolete renderer and its graph, note and summary helpers.
  The replacement publishes each Topic independently. The size checks now
  include the overview and shared copies after link resolution. Total HTML
  size includes the overview itself. Warning tests check both sides of the
  configured threshold. Growth fixtures retain separate published generations
  and check each verification callback after setup. Five affected files passed
  with --full apart from one Windows symlink skip. Eight targeted cases passed
  after resolving the final page-size boundary.
- The near suite passed 5,582 with one skip and twelve initial failures.
  Reruns covered Windows CRLF length, task counts, seven first-use definitions,
  the Effects Methods section, Training-only graphs and tree rules. The graph
  test selects Describe or Explore explicitly and still fails if a saved model
  opens. Both affected test modules passed all 54 checks.
- The Forecast test helpers inline the callback. All seven Workflows share
  report_checks.stub_report. Explore still accepts optional chart links.
- Reader and instruction fixes define Topic, explain list keys and null, keep
  the pending Dashboard edit before sharing, and take historical runs out of
  the retry loop. A rebuild leaves the original run unchanged. The new T0114
  dev case checks pending edits. T0112 stayed frozen. Instruction, evaluation,
  notebook and history checks passed after correcting the task inventory.

- [Beginner reader](../reports/28-beginner-reader.md) reviewed the migration wording.

- Page tests now use published generations. They retain gallery breaks,
  navigation, graph counts, notes and draw, render and verification costs.
  Eight targeted cases passed after fixture fixes. The remaining failing
  case showed a Topic above the configured size had no visible MiB warning.
  The saved tests-phase diff includes the Effects graph request migration.

- 24 uses Workflow.publishes_overview to protect historical Reports while
  adapters migrate. Remove this flag and make the guard unconditional.
- Runner tests at 3a78d49. Run.go must refuse a historical report.html before
  any step, even for a synthetic Workflow. Run.export_topics(destination) uses
  the current report.export_topics against the published generation. Null shares
  all generated Topics, a list restricts the copy and an empty list refuses.
  The source stays intact and no analysis runs. Focused test_run.py checks
  passed five existing cases and failed these four as expected. The guard let
  the run proceed and Run lacked export_topics.
- Migrated synthetic Workflow, comparison, graph, note and step fixtures to
  ReportPlan. The memory walk checks the published pages for step timing links.
  Keep historical single-file inputs in run-plan and exposure tests.
- Runner implementation removed the Workflow flag and single-page branch.
  All seven Workflows publish ReportPlan. Run.export_topics reads the current
  Run file and report_share.py resolves null against the published manifest.
  The Study and Workflow notebooks point to the run's overview.
- Paired updates for 30 include copilot/01-studies-and-runs.md, its task file
  (T0112 held out before instruction edits, T0113 dev), tools/copilot_eval.py
  and the asserted task counts in docs/copilot-eval.md. Changed-input proxy
  checks covered both dev arms as recorded above.
- Focused runner, public names, sharing, Study, notebook and Copilot checks
  passed 729 cases with one symbolic link skip and one Windows length failure.
  After shortening file 01 all 273 Copilot file checks passed. Ruff passed
  for the runner changes.

## Answer

All seven Workflows publish through the same Report plan. The Study and
Workflow notebooks direct readers to `overview.html`. A historical
`report.html` stops the run before any step. An explicit rebuild opens
a separate copy and preserves the original. Sharing uses the current Run
file selection against the published Topics without repeating analysis.

The near and standard checks and all seven full walks cleared their failures
on targeted reruns. The Spec and Standards reviews and the beginner reader
led to the fixes recorded above. Ticket 30 carries forward the T0113 routing
reference and the file 01 changes, including the new T0114 pending edit case.
