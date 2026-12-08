# The Markov blanket beside the drawn graph's, in effects

Type: task
Status: resolved
Blocked by: 05, 12

## What to build

D21 Q5's effects part, with 12's methods: the data's blanket set against the drawn graph's.

- Per Target, the blanket found from the data beside the drawn graph's blanket (parents,
  children and the children's other parents), with the three lists: in both, only in the
  graph, only in the data.
- The sentence: "the data and the drawn graph agree on 5 of 7; the data finds a link the graph
  lacks between X and the Target (0.06, 0.05 to 0.07)".
- A drawn child of the Target stays refused as a Predictor (D29, v02b-25); nothing new is
  refused.

## Files

- `eda_helper/steps_effects.py`, `eda_helper/report_effects.py`
- `tests/toolbox/test_steps_effects.py`, `tests/toolbox/test_report_effects.py`

## Implements

D21 Q5 (effects).

## Done when

- On the example, the comparison shows under each graph version, and the Report passes
  `report_checks`.
- A planted link the graph lacks is listed "only in the data" with its sentence.
- `--full` (Report size). The new sentences: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase uses the existing delivery Study at the runner and Report seams. The saved
  step results must give the distinct held-out staffing intervals for both Targets, using
  each Target's offered Predictors. The Report must give the three lists under each drawn
  graph, the planted staffing disagreement with its Validation interval, the held-out
  measurement for a shared member in the blanket table, and the Guide link. On the base,
  the three new blanket checks fail on the missing saved comparison,
  the missing per-graph Report part, and the missing list of shared columns. The real
  drawn-child Run plan refusal, existing Report honesty checks and size budget pass.
- The effects Run plan records the offered Predictors by Target. The graph search shares its
  existing Training and Validation cross-products with the blanket search and saves one set of
  Validation measurements per Target. The Report links the saved comparison under each drawn
  version and shows the three lists and the measurements with the number of days or Units.
  The Guide link opens the existing Markov blanket entry when it is in the built Guide. The
  Report shows its plain title with the older Guide included in dev until the release rebuild.
- The frozen Report fixture expected the two-graph `items` result (0.4806, 0.3573 to 0.5873).
  Replaying both fixtures confirmed that the Report's third graph draws staffing into orders,
  so the existing shared Unit table takes staffing at orders instead of deliveries. Both
  runs measured 199 Validation days. The Report assertion now expects its actual three-graph
  result (0.4358, 0.3070 to 0.5490). The two-graph step assertion and all other frozen test
  lines stay as written.
- Instrumented the three-graph delivery fixture at the graph-search step. It built one set
  of Training cross-products and one of Validation, as before. The two Target searches made
  nine Training and three Validation partial-correlation calls total, and compared those
  results six times (two Targets by three versions). Running again from the same Checkpoints
  added zero calls. Editing the offered Predictors of the second Target or the confidence
  level changed the graph-search fingerprint. The Report in the count probe was 576,094
  bytes and the new comparison record was 3,216 bytes. The IAMB calls work on cross-products
  without reading more rows. More graph versions add membership comparisons and displays
  without repeating the data's blanket search.
- The two ticket test files passed all 72 tests with `--full -n 0 -p no:cacheprovider`.
  The repo guard suite passed all 1,277 tests. Scoped Ruff and `git diff --check` passed.
  The current tests' diff matches the frozen patch apart from the fixture correction above.
- Standards fixes use the shared Artifact reader and accept older saved Run plans that lack
  the Predictor record. Each graph links to the Target's one Validation table. A Report
  regression checks the single table and every graph's link. A step regression holds the
  Unit rows and cross-products fixed and doubles Targets and graph versions independently.
  It counted five Training and two Validation calls for delivery_days, with four Training
  and one Validation call added for late. Doubling versions adds only comparisons. Within
  one search, peak Python allocations spanned 54,774 to 54,998 bytes across all four cases.
  That trace excludes the shared input tables and the retained comparison results, which
  grow with the requested Target and version pairs. The after-review run passed 74 scoped
  tests and 352 repo guards. Both added tests and their imports were the only additions to
  the frozen tests after the approved fixture correction.
- The [beginner-reader report](../reports/27-beginner-reader.md) led to clearer graph
  membership, Training associations, shared Validation measurements, and the table's
  strength scale and sample counts. The Guide, Report and step tests passed all 540 checks
  with `--full -n 0 -p no:cacheprovider`, including the Report size and growth checks.
- The final ordinary suite passed 6,480 tests with six workers. Three skipped on the
  local SciPy floor and Windows symlink privilege. An optional expanded suite flagged the
  unchanged blanket Predictor-count timing bound. That test passed in isolation on the
  final tree. The fixed cross-product growth regression above passed in the required scope.

### For CHANGES.md

- effects compares each Target's Training Markov blanket with the blanket of each drawn
  Causal graph and shows the strengths and confidence intervals measured on Validation.
