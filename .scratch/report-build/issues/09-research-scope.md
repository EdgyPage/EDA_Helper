# Enforce research boundaries in the execution plan

Type: task
Status: resolved
Blocked by: 03, 04

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q5–10, 12–16, 61, 66–68

Route explicit EDA-only Explore through observed-data analysis including collinearity, stopping before pruning proposals, engineered features, predictive fits and Confirmation. Keep full Explore as default. Restrict shared Explore EDA and default Describe to eligible Training observations. Separate drift access and avoid held-out results leaking through cached summaries. Identify selected Derived sets.

## Files

- `eda_helper/run_plan.py`
- `eda_helper/steps_describe.py`
- `eda_helper/steps_explore*.py`
- `eda_helper/checkpoints.py`
- relevant step and Run plan tests

## Done when

Plant distinct outliers in excluded, Validation and Confirmation rows. Prove Training findings unchanged, no hidden held-out reads in discovery, no search or model-fit calls in EDA-only mode and explicit population Describe labeled. Exercise scope changes and cache invalidation, including full Explore scoring.

## Comments

- [Beginner reader](../reports/09-beginner-reader.md). Updated the Workflow generator and regenerated the guide to explain both scope choices. Explore now reports eligible and total Training counts and explains which values contribute to each measure's quantiles.

- Tests phase. All eight cases in `test_steps_explore_scope.py` fail on the base through discovery steps, `step_fingerprints_of` and a real EDA-only run. Whole population means all eligible parts, excluding marked rows. Existing Explore walks check full Validation and Confirmation scoring.
- The maintainer approved `workflows.py` and `run.py` for routing and invalidation, plus minimal `report_explore.py` and `report_describe.py` support to complete scoped Reports before ticket 15.
- Earlier fixes updated 19 Describe expectations and covered guarded reads and nonestimable pairs. All 36 focused tests and the memory growth check passed.
- Near passed 5,465 cases before fixes. Updated `test_run.py` to check the scope passed to steps and Reports and `test_workflows.py` to drop Describe Confirmation.
- Retired the Describe Confirmation cost, method and pair count in `rules.json` and regenerated `docs/workflows.md` from the Workflow definitions.
- Split full Run plan estimates from scope routing and wrapped long lines. The seven affected checks passed on rerun, including all six remaining Describe step cases.
- Scope review. Approved changes in `report.py` refuse requests for Validation and model curves before loading data in EDA-only Explore and default Describe. Column graphs use eligible rows. Both Explore modes report the eligible Training date span. Segments and Confirmation calculate the wider span for persistence.
- On switching to EDA, `run.py` limits summary timings to current steps and retires model and pruning Proposals. The run record and decided evidence remain available. Ticket 15 owns replacement of the packet.
- Standards review. Shared the EDA check through `run_file.py`, used `joined_as_list` for Derived sets and an f-string for plan evidence. Removed the forwarding column wrapper and updated its Explore callers.

- Discovery costs now count eligible rows for each scope. The fixture measures
  120 eligible Training and 200 eligible population rows. Original counts of
  121 Training, 161 through Validation and 201 total remain available.
  Association alone counts category levels. Fixed the saved graph population
  label and the order of drift and closing questions. Passed 1,405 focused tests.
- The weekly chart scaling check without dates read no categories. With one
  measure and 90% Training, doubling rows from 250,000 to 500,000 at four
  categories took 1.06×. Doubling category columns from eight to 16 at 250,000
  rows took 1.37×. Both were within 2.5×. This measures the no-date path only.
- Scope fixes passed 25 focused cases including a full run switched to EDA.
  The two model-curve checks passed outside the sandbox after a temporary
  dataset rename failed inside it.

- Regenerated `eda_helper/dashboard.html` to embed the revised discovery costs.
- `test_workflow_growth.py` doubles eligible rows for Describe missingness. With
  40 columns and only Training counts supplied, 250,000 and 500,000 rows
  forecast 400 and 800 million operations. Selecting 250,000 of 500,000 rows
  brings the forecast back to 400 million.
- `test_steps_explore.py` checks mean and rate differences on eligible Training rows.
  The Gaussian graphical model keeps original row positions and Unit codes.
  Only eligible Training values fill the input arrays. All five failing standard
  cases and the 12 Explore scope cases passed on rerun.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Choosing a run's steps and Report reads for its analysis scope | `workflows.workflow_of` (report 09) |
| Checking whether Explore stops after EDA | `run_file.eda_only` (report 09) |

## Answer

Full Explore remains the default. Both modes use eligible Training rows for
discovery and identify selected Derived sets. EDA alone includes collinearity
and stops before pruning proposals, feature engineering, predictive fits and
Confirmation. Switching scope invalidates affected steps and removes stale
results from the summary. Describe defaults to eligible Training rows and
labels an explicit whole-population run. Drift reads remain separate.

The full Describe and Explore walks passed before review fixes. A focused
full-to-EDA run passed after fixes. Near passed 5,465 cases on its first run.
The seven near failures and five standard failures passed on focused reruns.
Neither suite was repeated in full after fixes. Both reviews are answered
above, along with the scope and growth checks.
