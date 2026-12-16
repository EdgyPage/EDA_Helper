# Publish Effects with assumptions beside scenarios

Type: task
Status: resolved
Blocked by: 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q36–38

Separate Causal structure, Graph evaluation, Effect estimation, Robustness and sensitivity, What-if analysis and Confirmation. Retain graph versions, adjustment assumptions and uncertainty. Remove superseded assembly.

## Files

- `eda_helper/report_effects.py`
- `tests/toolbox/test_report_effects.py`

## Done when

Exercise competing graphs, a contradicted assumption and a requested scenario. Verify that passing graph checks never proves causation, intervals follow their estimates and absent scenarios are explained.

## Comments

- [Beginner reader](../reports/19-beginner-reader.md) reviewed the migration wording.

- Tests phase on `d92d792`. The live Effects run must return `report.ReportPlan`
  and publish through the registered six Topic contributions. The checks use
  `report_checks.report_path`, `published_text` and `topic_path`. Keep Target
  anchors local to Graph evaluation, Effect estimation, What-if analysis and
  Confirmation. Causal structure opens with the three graphs and their checks.
  Show the contradiction and fixed simulation assumptions alongside scenarios.
  Use the overview to explain when no scenarios were requested.
- The initial Effects run had four expected failures and 36 passes. The old
  ReportPage cannot be published as a plan, the What-if page is missing and
  the empty request has no explanation. After that run the existing evidence
  checks were scoped to their new Topics and library links. Rerun the module
  after implementation. The 99% fixture doubles as the empty request case.
- Implementation replaced the single page with six Topic renderers. The plan
  registers requested graphs, notices and exposure scopes for the saved Targets
  and Clean datasets. Without saved scenario tables the overview explains that
  no scenarios were requested. The report inputs omit the effects settings.
- Updated the six renderer bindings and required steps in `workflows.py`.
- Updated `report_library.py` to cite saved Bayesian network Model cards with
  their captions. The Explore renderer required a Predictor set they lack.
- All 63 Effects report and Topic tests passed together with `-n 0`.
  Ruff passed on all three changed Toolbox files. No tests changed during
  implementation.

- Fixes in `end_to_end.py` and `test_end_to_end_effects.py` check the earlier
  run in Prior exposure before comparing the rest of rebuilt and resumed Reports.
- `report_publish.py` shows identical exposure rows once across scopes. Distinct
  datasets, Targets and overlap results remain visible. Stored history is unchanged.
- `workflows.py` declares the Report's read of `effects.what_if` and
  `docs/workflows.md` reflects that read. Only an empty request explains the
  Topic's absence. Losing requested scenario tables now stops publication of
  that Topic with a message naming the graph and Target. The new regression
  test first failed because publication succeeded without the evidence.
- The 122 Effects Report, Workflow and publisher tests passed with `-n 0`.
  The Dashboard freshness check, Ruff and `git diff --check` passed.
  Both previously failing Effects walks passed with `--full -n 0` after
  the fixes, including the check for duplicate exposure rows.

- Spec review. A mixed run first failed because the Report demanded the missing
  scenario table for a graph found by search. What-if analysis now follows the
  fitting step's rule for drawn graphs. Both drawn graphs retain scenarios, the
  searched graph remains in Causal structure and missing drawn evidence still
  stops publication.
- Standards review. Renamed `_targets` to `_target_sections` to describe the
  sections it returns.
- Reader follow-up. Compare robustness within each method, explain what the
  Markov blanket search seeks and identify Training and Validation as the
  source of the earlier estimate in the Confirmation summary.
- Near reported 5,511 passes and two prediction growth failures. Both passed
  in isolation with unchanged limits. All 42 Effects Report tests passed with
  `-n 0`. After clarifying the Confirmation count, its check and both scenario
  regressions passed again. Ruff passed on the renderer and its tests.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| Plan the Effects Report | `report_effects.effects_report` |
| Show graph versions and assumptions | `report_effects.causal_structure` |
| Check the graphs against the data | `report_effects.graph_evaluation` |
| Compare adjusted estimates | `report_effects.effect_estimation` |
| Show sensitivity to unmeasured factors | `report_effects.robustness_and_sensitivity` |
| Show scenarios with graph checks | `report_effects.what_if_analysis` |
| Compare independent estimates | `report_effects.confirmation` |

## Answer

The Effects Report now separates six Topics. Readers can compare graph
versions, see why passing checks cannot establish causation and read each
estimate with its interval. Requested scenarios show the drawn graph's
assumptions and any contradiction. The overview explains an empty request.
Missing evidence for a requested scenario stops publication.

Standard passed. Both failing full Effects walks passed on rerun after the
fixes. The focused checks and isolated reruns are recorded above, along with
the changes made after both reviews and the beginner reading.
