# Publish Describe for discovery and population research

Type: task
Status: resolved
Blocked by: 05, 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q5, 12–15, 29, 32–35

Use shared EDA, applicable Data quality, Data stability and Process performance. Publish Population structure and Research opportunities separately. Route unusual observations, similar groups and candidate questions with supporting evidence. Remove the replaced assembly.

## Files

- `eda_helper/report_describe.py`
- `tests/toolbox/test_report_describe.py`

## Done when

Compare default Training with explicit whole-population runs. Verify no Target requirement or hidden Confirmation check. Show where candidate questions came from. Check missing dates, no applicable groups and a capability request without a weekly chart.

## Comments

- [Beginner reader](../reports/17-beginner-reader.md) reviewed the migration wording.

- Tests phase. Both cases failed at the expected ReportPage return with
  `-m pytest tests/toolbox/test_report_describe.py -n 0 -q -k "training_without_groups or whole_population_routes"`.
  Return ReportPlan from describe_report. Publish the six applicable Topics via
  Workflow.topics and report_publish.publish. Include a dataset-wide preview
  for whole population. Keep Training free of previews and show why capability
  alone cannot establish stability. The whole-population example exercises
  the runner. Migrate Written and its page helpers to the new output, retaining
  checks for copyable questions, evidence, charts and Confirmation openings.
- Coordinator approved updating Describe's contribution bindings in
  eda_helper/workflows.py. workflow_of already adds analysis.describe.
- Implementation phase updated Describe's bindings in eda_helper/workflows.py
  and replaced the single page with a ReportPlan. Data quality uses warnings.
  EDA uses distributions, relationships, overlap, gaussian-graphical-model
  and optional preparation_comparison. Data stability uses drift. Process
  performance uses control_charts, with capability beside each measure.
  Population structure uses similar_rows and unusual_rows. Research
  opportunities uses candidate_targets with a Citation beside each question.
  Ruff and the Training case passed. The whole-population run finished but
  the test fixture still opened report.html. Migrate it and its helpers in fixes.
- Fixes updated Describe fixtures and shared Report callers in tests/toolbox/end_to_end.py,
  tests/toolbox/explore_walks.py and tests/toolbox/report_checks.py for published Topics.
- Research opportunities lists distributions as optional in eda_helper/workflows.py.
  Quantiles help select a numeric Target when available. The renderer uses the
  shared not_drawn_html and now distinguishes the observed fraction outside
  specification from predictions that depend on stability. The heading names
  capability even without a date. Notebook and guide stops remain with integration.
- All 31 Describe tests passed after fixture updates. Following the shared fixes,
  all 37 focused checks passed together, including those 31, Describe's evidence
  check, the one-way check and tests/repo/test_standard.py including Ruff.
  The earlier near run reported 7,738 passes and 3 skips before these fixes.
- Review fixes. The overview names the population, warns about held-out rows,
  links the strongest association and group count to their evidence, and retains
  shared notices. Describe registers the optional preparation history before
  rendering. The comparison test checks the published types, Decisions, quality
  rules, scripts and Training summaries against the saved profile.
- Coordinator approved adding analysis.compare_preparation to Describe's
  report_reads in eda_helper/workflows.py and regenerating eda_helper/dashboard.html
  and docs/workflows.md. The workflow overview check caught the stale generated page.
- Shared the synthetic publication helper and used explicit formatted strings.
  All 32 Describe tests, 75 workflow tests and two targeted Dashboard checks passed
  after regeneration, with Ruff passing on the three edited Python files.
- The coordinator supplied shared Report changes from ticket 16 for integration.
- Spec and Standards findings were addressed in the review fixes above. Ticket 16
  corrected the notebook entry point. Ticket 29 records the guide's split wording.

## Answer

Describe publishes separate Population structure and Research opportunities
Topics alongside the applicable shared Topics. Each candidate question links
to its evidence. Training remains the default without a Target or Confirmation
check. Explicit whole-population runs warn that they include held-out rows.
Without dates, readers can still see the observed fraction outside specification
and why predictions need evidence of stability.

Near had 7,738 passes and three skips. All four failures passed on rerun.
The sole standard failure passed after regeneration alongside all 32 Describe
tests. All six full Describe checks passed.
