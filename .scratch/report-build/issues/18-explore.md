# Publish the eight core Explore Topics

Type: task
Status: resolved
Blocked by: 05, 10, 15

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q3–11, 14, 26–30, 32, 35, 42–43

Migrate all eight core Topics in the ADR and reuse applicable cross-Workflow Topics. Move generated features and pruning out of model details. Preserve search comparisons, diagnostic context, declared tests, Confirmation qualifications, special Target types and links to Model cards. Remove superseded assembly.

## Files

- `eda_helper/report_explore*.py`
- `tests/toolbox/test_report_explore*.py`

## Done when

Walk EDA-only and full multi-Target cases. Check one shared distribution where populations match, separate evidence where they differ, one comparison across candidates, preserved Segment caveats and no unsupported primary claim. Verify selected Derived sets and an optional Raw comparison.

## Comments

- [Beginner reader](../reports/18-beginner-reader.md) reviewed the migration wording.
- Walk fixes in `end_to_end.py` and `test_end_to_end_explore.py` check prior exposure separately from unchanged results and check for an absent overview during interruption.

- Tests phase. Reused the small three-Target walk and its saved StepInputs.
  `tests/toolbox/test_report_explore.py -n 0 -k publishes_the_multi` failed
  because `workflows.EXPLORE.report(inputs)` returned ReportPage. Return
  ReportPlan and register the contributions in workflows.py at integration.
  The runner's overview must reach the Training distribution once for site,
  the candidate boards, library cards, generated Predictor and Confirmation.
  Use the shared Written adapter with the overview as report_file. Migrate
  written_again through publish and adapt the old article and fragment checks
  to the new destinations. Verify EDA-only, differing populations, Derived sets,
  optional Raw comparison and the full walk separately.
- Implementation. Updated Explore bindings in `workflows.py`. A Contribution
  with `uses_links=True` receives StepInputs and a ReportLinks with a fresh
  drawing registry. The publisher writes those graphs per Topic and checks
  their hashes before reuse. Shared helpers in `report.py` supply requested
  graphs and per-dataset exposure scopes. Unit keys can repeat, so cross-version
  overlap remains uncertain without row identities.
- The focused three-Target walk published. Its site assertion counted both the
  SVG title and the caption of the same graph. The fixes phase should count
  matching figure captions. A report-only rebuild from saved Checkpoints
  verified one such caption, all boards, direct card links on both pages,
  library files, generated Predictor and Confirmation. Three exposure scopes
  and twelve overview findings were present. No tests were edited in this phase.
  EDA-only, differing populations, optional comparison, special Targets and
  the full walk remain for integrated verification.
- Repeated the saved checks on a fresh publication without page reuse. All
  passed, including publication verification with winner warnings in the overview.
- Near fixes. Time-to-event Targets link both source columns in Lineage. Saved
  profiles without an eligible Training count say so and keep distributions
  separate. A replay from the churn Checkpoints passed all 15 time-to-event
  checks, then rendered the overview and EDA without the count.
- Updated the Feature engineering binding in `workflows.py` to allow pruning
  evidence without model details. Regenerated `dashboard.html` and
  `docs/workflows.md` for the new preparation comparison setting.
- Updated Report expectations in `test_steps_explore*.py` and
  `test_bayesian_network.py` for the overview, Topic and library destinations.
- Reader stops 2 and 3. Explain the lack of a recorded result and Holm's
  control of false alarms for each Target. Ticket 16 owns the notebook path.
- Shared API integration. Explore includes the overview notices and registers
  each requested preparation snapshot before the publisher checks page reuse.
  Rebuilding the churn Report with the Raw comparison enabled showed the Raw
  counts. The blanket and step checks, generated pages and tree rules passed.
- Review fixes. Data quality cites each dataset's saved Prepare counts or says
  they are unavailable. It does not rerun checks on held-out rows. The optional
  comparison test checks a saved type, rule and Decision. Two dataset versions
  now have a publication test with distinct site levels and source citations.
  Unknown eligible counts keep distributions separate. The overview uses
  count_of, Holm links to the guide and Test ledger follows the glossary.
  Updated the caller in explore_walks.py for the _add_winner_graphs rename.
- Standard fixes. The shared publisher in `report_publish.py` passes the
  existing cross-run comparison to `report_overview.py` so the contents link
  and paired Validation results appear on the overview. Updated
  `test_comparing.py` to locate both Report formats through `report_checks`.
  The paired comparisons, tree rules and focused Ruff checks passed.
  Both notebook checks and the two-run example passed with `--full -n 0`.
- Shared edits for integration. `report_topics.py`, `report_pages.py` and
  `report_library.py` pass page assets and links to contributions.
  `report_prepare.py` reads saved preparation evidence. `notebooks.py` and
  `test_workflow_notebooks.py` use the printed Report path. `report_checks.py`
  and `test_report.py` follow the published pages.

## Answer

Explore publishes its eight core Topics from saved evidence. Matching Training
populations share a distribution. Different populations and unknown eligible
counts keep separate evidence. Search comparisons link to Model cards, and
Feature engineering carries generated Predictors and pruning. The overview
keeps Confirmation qualifications and links to the requested preparation comparison.

The near run passed 7,705 checks and skipped three. Targeted reruns covered
the failures and fixture errors, including time-to-event, charts, growth,
small examples, fills and narrowed searches. The ranking check now compares
the published result with saved evidence. Both failing full walk cases passed
on rerun, including an interrupted search. After fixes for seven standard
failures, 45 targeted checks, three full checks and Ruff passed. These were
targeted reruns. The coordinator will verify the combined changes at integration.
