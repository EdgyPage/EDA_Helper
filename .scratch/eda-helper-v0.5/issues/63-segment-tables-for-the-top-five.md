# 63: Segment tables for the Leaderboard's top 5 models

Type: task
Status: resolved
Blocked by: 25

## What to build

[D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence).
`segments_and_leads` makes Segment tables for the Leaderboard's top 5 models, not every compared
model; the Report says which models have tables. 05: the tables are most of the step's time. A
result change (D07): fewer tables, and Leads from fewer models.

## Files

- `eda_helper/steps_explore_segments.py` and `steps_explore_confirmation.py` for the
  models with tables and the same models' persistence checks.
- `eda_helper/report_explore_segments.py`, `report_explore.py`, `leads.py`, `wording.py`
  and `notebooks.py` where they tell the reader which models a Lead covers.
- `eda_helper/report_topics.py`, `workflows.py` and `steps_explore.py` for the same
  correction in the Topic question and step descriptions, with `docs/workflows.md`
  regenerated from the Workflow definitions.
- `tests/toolbox/test_segments.py`, `test_steps_explore.py`, `test_leads.py` and
  `test_wording.py` where those claims are held.
- `CHANGES.md`, `eda_helper/version.txt`, `copilot/` (0.5.0 headings and Lead wording),
  `CONTEXT.md` and this ticket.

## Done when

- Tables exist for exactly the top 5 (fewer where fewer are compared), stated in the Report.
- The byte check lists every difference; the scaling test for the step runs.

## Comments

- Maintainer, D29. Use ranked slots on each Validation Leaderboard, separately for each
  class. Keep each complete Leaderboard and its choice of models for Confirmation.
  Discovery can still use the best interaction model outside those slots. Read the saved
  names of models with tables when checking the Lead on later data. A Lead must say which
  models it covers. Correct the Statistics guide's descriptions of Leads and Segment
  error measures with its next rebuild after 28 releases the generated page.
- D30 puts the version change in this ticket. The version at the top of every Copilot
  file follows the same choice.
- Tests in `test_steps_explore.py` for the Report's model names, a sixth model, each
  class and an interaction below fifth failed in six cases. They check the Segments
  and Confirmation steps and the rendered Report on 240 or 480 rows per part with
  20 resamples, plus the interaction study's 320 rows per part.
- Implementation. Each view saves the first five ranked fits with predictions, or all
  if fewer. Confirmation reuses those names for persistence and keeps its own scoring
  choices. One fit gets a table and an explanation of why it cannot show a shared gap.
  A short Leaderboard with a refused fit from 28 reproduced a missing-prediction error.
  Skipping rows without a slot fixed it. All seven focused cases pass.
- Fix round 1. Explore step 8 now uses the notebook's wording "Validation ranking"
  and says that a Lead needs at least two models. Regenerated `docs/workflows.md`.
  The overview and explore notebook first-use tests both passed on rerun.
- Review fixes, both reviewers. A weighted Split put elastic net first while the
  unweighted Segment scores favoured linear SVR. The Report now uses the saved
  Validation Leaderboard winner for the graph, the Lead, its Principal finding,
  interval, Data packet pointer and Confirmation check. The best-models table
  still uses unweighted scores, which its caption and the Report explain.
- Spec. Each class names its selected models in rank order above its shared Leads.
  The test puts a Lead at north for two classes. The tables use original fit order
  within the selected models for exact score ties and Lead ordering on both parts.
  The baseline again wins a perfect tie at north even when a tree ranks first.
- Standards. Interaction Leads have a separate explanation. An empty shared-gap
  check no longer denies an interaction Lead. Missing Confirmation predictions
  explain an absent Leads table when two or more models were selected.
- Standards. Copilot file 15's W1 and W2 give Validation rows and Units in the
  Report and reply. Both excerpts match `shown_lead_sentence`, including W2's
  opening. The new wording arguments count `models_with_tables`. The existing
  `lead_sentence_of` keyword `models_fit` stays compatible and documents its scope.
- Standards. In `tests/toolbox/test_steps_explore.py`, run
  `test_doubling_candidates_from_four_to_eight_builds_only_one_more_segment_table`
  with `-n 0 -p no:cacheprovider -rP`. At 240 rows per part and 20 resamples,
  the Segments step wrote 4 then 5 tables, saving 3 of 8. The fastest of three
  runs at each size gave 1.36 times the runtime (bound 2.5), excluding fixture
  generation and the models step. All 14 focused checks passed.
- [Beginner reader](../reports/63-beginner-reader.md). Copilot file 15's R2 now
  distinguishes the two comparisons. W4 quotes the same model's median misses with
  and without interactions on the same Validation rows. W1 and W2 use the Report's
  count of models with Segment tables. The notebook and glossary explain how an
  interaction Lead can appear without a shared gap.
- The Report now puts the count beside the models with Segment tables, so the reader
  can tell how many were checked even when the run fit more. Its warning says that
  checking many Segments can turn up an unusually large miss by chance. It leaves
  open how much chance contributed and makes no claim about the Lead's rank.
- Updated the existing expectation in `tests/toolbox/test_report_explore_narrowed.py`
  to check that count against the saved list of models with Segment tables.
- 66 owns the four Statistics guide entries. `leads`, `segment-error-measures`,
  `tree-on-errors-and-scan` and `segment-clusters` need the scope of the Segment
  tables. The tree and scan can use the best kept fit with interactions even when
  the graph shows another model. The Lead checks in `segment-error-measures` leave
  the reason for a gap open.

### Step scaling

At `a4544e1` with this change, `test_steps_explore.py`'s
`test_each_step_s_memory_grows_by_a_few_column_copies_as_the_rows_double` passed with
`--full -n 0`. At 20,000 and 40,000 rows, `segments_and_leads` grew from 9.4 to
12.4 MiB for `late` (157 bytes per additional row) and 5.6 to 8.4 MiB for `order_value`
(147 bytes). This walk has three models. The four-to-eight test above crosses the cutoff.

### Rows for the one-function table

| Reading a view's Validation Leaderboard without refused fits | `steps_explore_segments._ranked_leaderboard_of` (0.5's 63) |
| Keeping selected models in fit order for Segment ties and Leads | `steps_explore_segments._models_in_fit_order` (0.5's 63) |
| Reading the saved models with Segment tables for a Report view in rank order | `report_explore_segments._segment_models_of` (0.5's 63) |
| Reading the Validation winner and its Segment table for the Report | `report_explore_segments._winner_table_of` (0.5's 63) |

## Answer

Explore now makes Segment tables for the first five ranked models on each
Validation Leaderboard, or all ranked models if fewer. It saves their names
for Confirmation and lists them in the Report. A shared Lead needs at least
two models with tables. Discovery can still use a model with interactions
outside the five. [D29](../decisions.md#d29---06s-choices-importance-segment-tables-the-budget-convergence)
authorizes the result change. The Report and `CHANGES.md` explain the change
under D07. The user's D30 sets the version to 0.5.0.

The nearby checks passed after the two focused reruns. The standard run had
10,146 passes and seven skips. With 21 and 28 integrated at `eed7dd0`, nine
focused checks passed. The nearby slow tests and Explore end-to-end tests
had 39 passes and one skip. Both scaling checks above passed. The review
answers and [beginner reader's report](../reports/63-beginner-reader.md)
are in Comments. [66](66-the-beginner-readers-stops.md) takes the four
Statistics guide corrections listed there.

### Seven-Workflow comparison

`tools/byte_check.py check eed7dd0` compared the integrated base with
`26a45ca`. The [D08 report lists all 111 differences in 1,964 files](../../byte-check/eed7dd0-26a45ca.md).
The check exited 1 as expected for this result change. I checked the complete
outputs behind the excerpts. The run's Data packet and the copy in its Report
matched on each side. Both copies count below.

- **Version and shared wording (45 files).** Only the version changed in
  seven Evidence libraries and 22 Model card files. Ten Prepare and Explore
  profiles name different typed column folders because
  `steps_prepare._typed_columns_name` includes the version in their names.
  Six other overviews changed only the shared question about Segments.
- **Removed files (34).** For `order_value`, 14 models had tables before
  and five have them now. Nine tables dropped from each packet. The two
  models that lost their only Segment win also lost their Validation and
  Confirmation error histograms, each an SVG and a CSV per packet.
- **Selection and Leads (10 files).** All five Leaderboards matched.
  The three Segment profiles now list models in rank order. All four fits
  for `late` and all four for each `priority` class kept their tables.
  All 21 retained tables matched byte for byte. Two of 130 best-model rows
  changed. Full robust regression replaced the full baseline for central
  or harbour with more than 3.5 items. Full gamma regression replaced pruned
  OLS for Thursday, Sunday or Saturday with more than 2.5 and at most 3.5
  items. The shared Leads table gained `site = harbour` and now names the
  five-model scope. The three previous Leads kept their values. Their order
  follows the first remaining fit's table, so the first Lead changed.
- **Confirmation (12 files).** The Leaderboard's choices stayed the same.
  Pruned OLS had reached Confirmation only through its Segment win. The
  baseline still supplies the skill comparison. Dropping pruned OLS removed
  one score, one percentile row, 58 error bins and seven coverage rows.
  Every remaining row matched. The score graph and its CSV show seven models
  instead of eight.
- **Run records and pages (10 files).** Both Run summary copies and the
  run record changed the step title and work estimates. Segment comparisons
  fell from 14 to five and Confirmation selections from eight to six before
  adding the baseline. The notebook explains the step and Leads. The Explore
  overview and Segments page show the new question and first Lead. Its
  90th-percentile miss is 367.34 for central or harbour with more than
  3.5 items, replacing 279.06 for the other sites. Model evaluation and
  Confirmation show the changes above. The Evidence library has 540 Test
  ledger rows instead of 729. Only the 189 large-miss tests from the nine
  dropped tables disappeared. The publication record follows these changes
  in the overview, evidence links, graphs, packet files and artifact count.
