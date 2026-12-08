# A claim's test and p-value

Type: task
Status: resolved
Blocked by: 02, 03

## What to build

D47 Q9 to Q13: each tested claim names its Test ledger row, and the Report writes its p-value
last.

- **Which claims carry a `ledger_id`** (D47 Q10): every claim from a hypothesis test: the
  grid's, the declared hypotheses' and their Confirmation checks, Segments' found p-values and
  period tests. (Interaction gains carry theirs in 28.) A measure with only an interval and
  effects' graph check carry none.
- **The sentence** (D47 Q11), in `report.claim_html`: after the interval and n, "(95% interval
  $9.50 to $26.50, n = 1,200; p = 0.004, 0.012 after Holm's adjustment over 3 declared
  hypotheses)"; an exploratory claim "after Benjamini-Hochberg over 140 tests"; below 0.001
  "p < 0.001"; the level the run's (v02b-20); numbers through the one function (v02b-51). The
  size in business units leads; no word judges the p-value ("significant" stays banned). The
  claim links its Test ledger row.
- **Source lines** (D47 Q12): a graph drawn for a claim names the claim's test and its Test
  ledger row (02's `SourceLine`), with no p-value on the graph.
- **Checkpoints** keep `ledger_id`; a 0.2 Checkpoint reads with none.
- **The guide** (D47 Q13): the Holm and Benjamini-Hochberg entries regain the claim sentence.

## Files

- `eda_helper/suite_tests.py`, `segments.py`, `period_tests.py`, `checkpoints.py`,
  `steps_explore.py`, `steps_periods.py`, `steps_effects.py`, `report.py`
- `eda_helper/report_explore.py`, `report_periods.py`, `report_effects.py`, only where one
  writes a claim's sentence itself
- `docs/guide/holm.md`, `docs/guide/benjamini-hochberg.md`
- each changed file's tests

## Implements

D47 Q9, Q10, Q11, Q12, Q13.

## Done when

- On the example, every tested claim's `ledger_id` names a row that exists, with the same
  p-value the sentence writes (a test reads each Report's claims against its ledger).
- An interval-only measure and a graph-check claim show no p-value.
- The sentences match D47 Q11's forms, including "p < 0.001".
- `--full` (Report wording end to end). The changed sentences and guide entries: the beginner
  reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: the existing synthetic Explore, Periods and Effects Reports exercise links from
  tested claims to their Test ledger rows, reading the p-values from both. The cases cover grid
  rows and their IDs when Predictors are reordered, declared and named tests, missingness,
  tested effects, the timeline and held-out Period tests, and a found Segment's comparison
  for one model. A tested figure's Source line and SVG description name its test and row
  without a p-value. Interval-only Confirmation scores and graph checks have no p-value. The
  Checkpoint test covers a linked Claim and a 0.2 Claim without that field. The Statistics
  guide examples are read from their Markdown sources because ticket 48 regenerates the page.
- The shared `LedgerEntry` has `artifact_id` but no separate ID field, and `records.py` is
  read-only after 02. The tests check the stable identity through `Claim.ledger_id` and the
  rendered ledger link without prescribing a new shared record field or an ID format.
- The existing Explore Confirmation step scores models and Segments. There is no separate
  declared-hypothesis re-test producer there to link. A Lead combines checks across models;
  the Segment test checks a p-value that belongs to one tested comparison.
- Focused red: the grid returned `None` for the three tested Claims, and the
  Benjamini-Hochberg guide example did not give the claim sentence. The Holm guide and both
  Checkpoint reads passed. The tests-phase diff is saved in the worktree's ignored
  `.pytest_cache/v03-tests-phase.diff`.
- Implement phase: a tested Claim refers to the test Artifact's ledger row or, for a
  shared table, to the row identified within that table. The Report reads the p-values
  from the ledger and counts adjusted tests within the same family used by the test.
  Explore adds the existing large-miss tests to its ledger and makes a Claim for a
  tested comparison of a found Segment. The Confirmation scores remain interval-only.
- Outside Files: `page.data_table` accepts optional escaped row anchors, and
  `charts_distributions.DrawnFor` supplies the test and ledger row to the existing Source
  line writer. Both keep the previous rendering when called without this information.
- The Tests-phase helper `_tested_predictor_claims` starts with an underscore so pytest
  does not collect it as a test. Its assertions and callers' expectations are unchanged.
- The ledger index takes linear work and space in the number of ledger rows and Claims.
  Lookup per Claim is constant on average. Segment evidence only reads the model's existing
  result rows. The change adds no pass over dataset rows, fit, or hypothesis test. With
  synthetic Claims and ledger entries built before timing, the median of five index builds
  was 0.0415 seconds at 10,000 tests and 0.0947 seconds at 20,000 tests (2.28 times).
- Rows for the one-function table

  | Task | The one function |
  |---|---|
  | Naming a Test ledger row within a shared Artifact | `suite_tests.ledger_id_of` |

- For CHANGES.md: Tested Claims in a Report link to their Test ledger rows and show the
  original and, where adjusted, adjusted p-values after the effect, interval and row count.
- Implement checks: 696 fast tests passed and one optional SciPy comparison skipped.
  Four focused `--full` Report tests passed for Effects and Periods, including the
  held-out-year case. All 12 intended tests passed in the wider focused `--full` selection.
  Its only failure came from collecting the helper before the rename. The clean Explore
  rerun was still active at handoff and had passed its first case.
- Review findings and their fixes
  - Named tests and missingness use the same collision handling. IDs are unique even on a
    case-insensitive disk. A named-test request and its term position distinguish the two
    terms within one ANOVA when their Predictor names normalize to the same text. Reordering
    requests or missingness findings keeps the IDs. Tests exercise both collision shapes.
  - Effects ledger notes quote each field that contains a delimiter, quote or line break.
    The existing text fields in the Checkpoint still carry the identity. The Report finds
    tested Claims by that identity, and can read earlier notes joined without quoting.
  - The opening Causal graph and an Effects graph drawn on request name the tests and ledger
    rows for the estimates they draw. A requested plot uses the last row for each graph,
    Node and exposure, as its existing dot plot does. The fixed Effects graph and the opening
    Causal graph draw the every-Unit estimates. The Source line and its SVG description give
    the test name and row ID. The Source line starts with the existing writer and appends
    further tests where present, since the shared record holds one test and is frozen by 02.
  - Explore ranking disclosure and its graph caption use the run's test cutoff. The table
    in the Data packet keeps its p-values. The displayed Claim and Test ledger give the
    p-values that used to be repeated in the disclosure and in the displayed ranking table.
    The guide keeps both worked Claim examples and describes each adjustment's actual family.
  - The Segment Claim and its ledger note say that the shifted interval treats the observed
    overall share as fixed. The interval uses the bounds already computed for the Segment
    share and adds no resamples.
  - Explore indexes Claims by citation once for Validation and once for Confirmation. Each
    view looks up its tables in that index. A deterministic check routes 400 Claims across
    40 views, with one read per citation list. The Summary links to the tested Segment
    comparisons by Target and part. Each Claim is printed once in the detailed section.
    Each model's comparisons share their method, context and table Citation. The linked
    numbers still include the effect, interval, n and both p-values where available.
    Short HTML anchors make the Claim and ledger table smaller and keep the same logical
    ledger IDs for Checkpoints and Source lines.
  - The legacy disclosure check still requires disagreeing tests to be named and agreeing
    tests to have no disagreement warning. It now checks the run's cutoff and the absence
    of duplicated p-values. The Effects Segment check now requires the Claim's adjustment
    sentence to give the size of the same Target's full family. Period selection's raw p-value
    and the grid Claim's row count and one-sided p-values are checked through their ledger and
    Claim rendering paths after the earlier move out of the producer's text. The ledger
    direction check reads anchored table rows. Score checks examine the score Claims now that
    the same Confirmation result can also hold tested Segment Claims.
- The example Report measured 7,424,759 bytes with Segment Claims repeated in the Summary.
  Removing those copies brought it to 6,214,680 bytes. Compact groups and short ledger anchors
  brought it to 5,100,383 bytes, under the existing 5 MiB budget. The same example workload
  rendered all 752 tested Segment Claims once, each linked to its own ledger row, and kept all
  2,643 Segment ledger rows. The measurement used the existing Explore Report fixture with
  its 20 resamples and the default models.

  | Section | Bytes after Summary deduplication | Bytes with compact groups and anchors |
  |---|---:|---:|
  | Summary | 79,516 | 78,538 |
  | `order_value` | 2,258,006 | 1,805,805 |
  | `late` | 690,541 | 576,568 |
  | `priority` | 1,543,715 | 1,173,993 |
  | Test ledger | 1,273,443 | 1,096,020 |

- Review-fix checks passed with pytest's cache provider disabled. Six focused Explore tests
  under `--full` checked the size, Claim and ledger coverage, one-sided direction and
  Confirmation score wording, Report checks and graph contract. Four focused Effects and
  Periods tests under `--full` checked tested Claim and graph links. The repository style
  and One Way checks, collision cases and Segment citation routing also passed.
- The [beginner reader report](../reports/05-beginner-reader.md) identified how readers
  interpret the Segment baseline, the Validation search, disagreeing tests and the shuffle
  count. The Report states what each comparison tests, how it relates to the interval and
  original p-values, and where to find the detailed Segment comparisons. The guides give
  family examples and preserve the decided p-value format. Effects figures name logical
  ledger IDs in their Source lines and SVG descriptions. These IDs are plain text in the
  captions. Tested Claims provide the direct links to the ledger rows.
- Wording checks passed with pytest's cache provider disabled. The synthetic Explore Report
  stayed below 5 MiB, showed the run's rank-test cutoff, and rendered each tested Segment
  Claim once with its own ledger link. The planted and flat Periods Reports passed the
  tested-Claim ledger checks. The focused guide, Segment, cutoff, 99% Effects Report, Ruff,
  and One Way checks passed.
- The Benjamini-Hochberg guide now states that its cutoff controls the expected share of
  false alarms across repeated runs. The guide's banned-wording check and both Effects
  Report checks that caught the wording passed together under `--full` with pytest's cache
  provider disabled.
- Finish checks: Ruff and the whitespace check passed. The ordinary pytest run passed
  5,634 tests with one optional SciPy comparison skipped.
