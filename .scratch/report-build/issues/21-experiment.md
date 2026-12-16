# Publish Experiment and declared tests

Type: task
Status: resolved
Blocked by: 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q41–43

Publish all six Experiment Topics in the ADR. Share Hypothesis testing, Effect estimation and Diagnostics. Preserve design limitations, assignment, compliance and multiple-testing evidence. Remove old assembly.

## Files

- `eda_helper/report_experiment.py`
- `tests/toolbox/test_report_experiment.py`

## Done when

Test aliased factors, unequal groups, a declared effect and an exploratory interaction. Verify adjustment families, warnings at affected estimates, no artificial Split or Confirmation Topic and no conversion of best level into a declared win.

## Comments

- Integration uses the common requested graph timer. An overview that
  presents declared results in its opening no longer contradicts them
  with an empty principal findings message. Experiment, overview, Topics,
  publisher, full walk and standards checks passed together.

- [Beginner reader](../reports/21-beginner-reader.md) reviewed the migration wording.

Tests at fe09ba9 exercise `experiment_report(StepInputs) -> ReportPlan` and the
published overview and six registered Topic pages. The three module fixtures
keep each run's evidence for the checks. The half fraction deliberately aliases
temperature by pressure with speed by catalyst. Keep Holm with the declared
tests and Benjamini-Hochberg with the exploratory interaction. Repeat the
assignment warnings on both affected pages.

The first focused run of test_report_experiment.py passed 12 and failed six
on the old ReportPage and missing Topic files. The order assertion then moved
to overview links so it tests the reader's order independently of filenames.

Routine caller update outside Files in tests/toolbox/test_steps_experiment.py
types the real renderer as returning ReportPlan and retains the steps-only stub.

Implementation at fe09ba9 returns a ReportPlan. The overview and each Topic
carry the assignment checks and saved fit warnings. The effects page keeps
the best levels exploratory. Only the numeric residual plots need the fit
repeated. Each chart Topic opens the Clean dataset independently.

Routine caller update outside Files in eda_helper/workflows.py binds the six
Section renderers with links and phrases the Interactions question to keep
causal wording inside the random assignment condition.

Focused test_report_experiment.py and test_steps_experiment.py passed all 30
tests. Ruff passed on both changed Toolbox modules.

### Review fixes

- Spec. The overview now shows the declared main effects and interaction
  tests with evidence links. The half fraction declares temperature by
  pressure, so the overview and declared tests must carry the alias warning
  as well as the effects, design and interaction pages.
- Spec. The shared Claim renderer puts status, adjusted tests and Test
  ledger links beside main effects. The mixed family includes exploratory
  speed and catalyst. Interaction links point to the term's row and skip
  the separate sample ratio check. Best levels stay exploratory.
- Spec. One Factor makes Interactions inapplicable. No declared hypothesis
  makes Hypothesis testing inapplicable. Tests check both overview reasons
  and absence of the corresponding files.
- Maintainer-authorized change outside Files in eda_helper/report_topics.py
  moves the question from eda_helper/workflows.py to the shared definition
  because the overview uses that question even for omitted Topics.
- Standards. Use the recorded Factor count, explicit empty handling,
  formatted opening and wrapped test signature. A lazy read belongs to
  one ReportPlan and survives the publisher's separate Topic copies.
  On the 480-row factorial, all six Topics went from three dataset reads
  to one with one numeric refit. Effect estimation plus Interactions went
  from two reads to one and no fits. Design plus declared tests used zero
  reads and fits. On the 1,000-row A/B run, yes/no Diagnostics went from
  one read to zero with no fits. Design integrity uses the shared read
  when the Run file names a compliance column.
- Reader. Give each Target's fitted row count, distinguish exploratory
  adjustment within Target, count missing compliance records and describe
  plotted differences without attributing cause. Explain that a level
  called tied could perform worse. The guide's sample ratio wording is
  for ticket 29.

All 60 focused checks passed across test_report_experiment.py,
test_steps_experiment.py, test_report_topics.py and the repo Ruff check.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Show terms the experiment cannot distinguish | `report_experiment._aliases_html` (21) |
| Report interaction tests with their adjustment family | `report_experiment._interaction_tests` (21) |
| Show conditional Factor sentences beside an experiment table | `report_experiment._claims_html` (21) |

## Answer

Experiment publishes an overview and up to six Topics. The overview links
declared results to their evidence and explains when there are no declared
tests or no Factor pairs. Aliases and assignment warnings follow the estimates
they limit. Readers can see which tests share an adjustment and why a best
level remains exploratory.

The near run found one Ruff failure. After the fix, all 60 focused checks,
the full Experiment walk and the standard suite passed.
