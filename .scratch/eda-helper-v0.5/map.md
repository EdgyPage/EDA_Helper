# EDA Helper 0.5: runs that can be followed, fast at their size, and Reports that show the whole Toolbox

Label: wayfinder:map
Status: open

Charted 2026-12-19 by /grill-with-docs, from [the 0.5 notes](notes.md) and the full prototype
build of 2026-12-19 (`Prototype/full-build-2026-12-19/`, git-ignored: every Workflow on the
example Study, explore with six Targets and every model named). Every decision is in
[the decision log](decisions.md). Performance is the focus.

The user chose 0.5.0 in D30. Ticket 63 raised the version from 0.4.0 and opened the
change notes.
Nothing is exported to `main`.

## Destination

- **A run can be followed and its record is whole.** The Run summary keeps every sitting and
  a line for each Target, model fit and search stage inside a long step, each written as it
  ends; each Progress line a run prints is one of those lines. A Report shows the record in
  its own Topic, "How this run ran".
- **The Toolbox costs what its work needs.** The models step refits only what its Decision
  changed, and a stopped run keeps its finished fits. The costliest work is measured and
  either made cheaper without moving a number or brought to the user with its options.
  Memory stays within the standard's budget, judged by how each step grows across the scaling
  counts. A first run's Run plan states its time.
- **A Report shows the whole Toolbox.** Every Report's index lists every Topic: filled, or
  with the reason it isn't and what would fill it. Topic wording is shared across Workflows.
- **The dev side measures it.** The Runtime profile is the one benchmark, with a mode that
  names every model and a committed history; a byte check proves a speed-up moved nothing.
- **The 0.5 notes are drained**: each item is a ticket here or is answered in one.

## What the full build showed

As of `03dfe81`, on 50,183 orders; the build's `performance.md` holds the numbers.

- Explore took 412.5 minutes; every other Workflow 7 s to 2 minutes. The models step was 337
  of them: a 131.5-minute first sitting the Run summary lost, then 205.9 minutes again after
  its Decision was accepted (22 features, 9 interactions and a prune).
- The models step printed nothing for hours: it is one piece, `run._fit_and_write_models`
  prints nothing, and the search's own Run summary lines (`run_summary.search_rows_of`,
  `search_cost_artifact`) are called only by tests.
- Prediction cost more than fitting, most of it in each fit's permutation importance for its
  Model card (`steps_explore_models._model_evidence_of`): kNN's 1,795 prediction calls took
  41 minutes; the approximate kernel SVM, gradient boosting and random forest minutes each.
- `segments_and_leads` took 62 minutes, about 6 of them model fits and predictions.
- The Run plan's estimate had no earlier runs to read and gave no time.
- A Report shows only its Workflow's Topics; a Topic it couldn't fill shows only in
  `publication.json` (describe's Data stability: "Describe did not compare Split parts for
  drift").

## Notes

**Read first, every ticket.** `AGENTS.md`; `docs/agents/standards.md`; `CONTEXT.md`'s Run
summary, Progress line, Runtime profile, Operation, Checkpoint, Sitting, Run plan and Topic;
`tests/toolbox/performance.md`; [the decision log](decisions.md).

**The gate.** From 01 on, every ticket that changes Toolbox code runs the byte check before
its finish ([D08](decisions.md#d08---the-byte-check-is-the-gate)). A pass is recorded in the
ticket's Answer. A fail is a result change: the ticket names each changed output and why,
adds its `CHANGES.md` line, and opens a version item for the user. A rounding tolerance is an
exception the user grants in the ticket, never assumed.

**Measure, don't time.** Optimize at the small sizes the scaling tests run, judged by how cost
grows between them; the time follows ([D05](decisions.md#d05---optimize-at-low-row-counts)).
No million-row run, and no parallel processing or threading, in the Toolbox or the tests
([D06](decisions.md#d06---no-threading)). Wall-clock flakes are ignored.

**The decision log.** A ticket that decides something appends a `D..` entry to
`decisions.md` when it resolves and cites it in its Answer. Append only.

**Who owns which file.** Tickets of one stage never share a file.
- `eda_helper/run.py`: 03, then 04. `eda_helper/steps_explore_models.py`: 03, then 04, then
  06's follow-on. `eda_helper/run_summary.py`: 03, then 08.
- `eda_helper/report_topics.py`, `workflows.py`'s `topics`: 09, then 10, then 11.
  `eda_helper/report.py`, `report_describe.py`: 09, 10 and 11 edit them; 12 splits them last.
- `tests/toolbox/test_workflow_growth.py`, `eda_helper/runtime_growth.py`,
  `docs/runtime-growth.md`: 02, then 08 reads them.
- `docs/agents/standards.md`: 01 (the seed rule); later tickets add rows.

**Explore cost.** Tests use the small fixtures and the example Study's walks; only 02's
profile and 05's profiling run explore with every model named.

## Stages

- **Stage 1**: [01 the byte check](issues/01-the-byte-check.md),
  [02 the Runtime profile](issues/02-the-runtime-profile.md).
  Follow-up from 12, [68 the overview's size and padding](issues/68-overview-size-padding.md).
- **Stage 2**: [03 the whole Run summary and Progress lines](issues/03-the-whole-run-summary.md),
  [09 shared Topic wording](issues/09-shared-topic-wording.md),
  [13 the Model card pickle](issues/13-the-model-card-pickle.md).
- **Stage 3**: [04 a fingerprint for each fit](issues/04-a-fingerprint-for-each-fit.md),
  [10 every Topic in the index](issues/10-every-topic-in-the-index.md),
  [07 memory at size](issues/07-memory-at-size.md).
- **Stage 4**: [05 profiling](issues/05-profiling.md),
  [08 the first run's estimate](issues/08-the-first-runs-estimate.md),
  [11 How this run ran](issues/11-how-this-run-ran.md),
  [14 the verification harness](issues/14-the-verification-harness.md),
  [19 weekly charts by day number](issues/19-weekly-charts-by-day-number.md).
- **Stage 5**: [12 splitting report.py and report_describe.py](issues/12-splitting-the-report-modules.md),
  [15 the reduction procedure](issues/15-verifying-the-reduction-procedure.md),
  [16 S1, one rung](issues/16-verifying-one-rung-when-the-rungs-coincide.md),
  [17 S2, models that stop themselves](issues/17-verifying-models-that-stop-themselves.md),
  [20 explore's Unit keys as codes](issues/20-explore-unit-keys-as-codes.md).
- **Stage 6**: [18 S3 and S5](issues/18-verifying-picks-by-interval-and-a-noise-cap.md),
  [06 the cost of permutation importance and kNN](issues/06-permutation-importance-and-knn.md),
  which reads 05's and 15 to 18's findings,
  [21 effects' Unit table by codes](issues/21-effects-unit-table-by-codes.md);
  then the task tickets 05, 06 and 15 to 18 write:
  [35 the kernel SVM's columns capped by its fold's rows](issues/35-kernel-columns-capped-by-the-fold-rows.md) (from 17; a result change),
  [36 the kernel SVM within the memory bound](issues/36-the-kernel-svm-within-the-memory-bound.md) (from 17).
  [28 a search candidate with missing chances](issues/28-a-search-candidate-with-missing-chances.md) (from 16; a bug, if it reproduces).
  [27 verifying the noise funnel](issues/27-verifying-the-noise-funnel.md) (D25), then its task tickets:
  [50 the shuffle-test module](issues/50-the-shuffle-test-module.md), [51 the Target gate](issues/51-the-target-gate.md),
  [52 screens as predictors-stage options](issues/52-screens-as-predictors-stage-options.md),
  [53 the rounds and the record](issues/53-the-rounds-and-the-record.md), [54 kNN refused by the shuffle test](issues/54-knn-refused-by-the-shuffle-test.md),
  [55 models read by their Predictor count](issues/55-models-read-by-their-predictor-count.md),
  [56 each Family keeps one list](issues/56-each-model-keeps-its-own-list.md).
  From 56: [81 measuring the Family's rule](issues/81-measuring-the-family-list-rule.md) (research only).
  Split from 52, 51 and 30 to build beside the search tickets:
  [69 the screens module](issues/69-the-screens-module.md),
  [70 the Target gate module](issues/70-the-target-gate-module.md),
  [71 kNN's reduced space](issues/71-the-reduced-neighbour-space.md).
  From 51: [72 the gate stops only what it can test](issues/72-the-gate-stops-only-what-it-can-test.md).
  From 52: [73 the screens' lists where a user meets them](issues/73-the-screens-lists-where-a-user-meets-them.md).
  From 73: [78 the Run plan made again alone](issues/78-the-run-plan-remade-alone.md).
  From 53: [79 a resampled quantile sorts once](issues/79-resampled-quantiles-sort-once.md);
  then [80 the models step's module, split](issues/80-the-models-step-split.md), before 66.
  From 0.6's research (D39), before 66: [82 a plain fit can overrule the Target gate](issues/82-a-plain-fit-can-overrule-the-target-gate.md), after 80;
  [83 keys written two ways](issues/83-keys-written-two-ways.md), [84 a keyless Node read past the outcome](issues/84-a-keyless-node-read-past-the-outcome.md)
  and [85 events and outcomes with no time](issues/85-events-and-outcomes-with-no-time.md), in that order;
  [86 Segments the exposure affects](issues/86-segments-the-exposure-affects.md).
  Split from 66 and 85: [90 what effects can't count](issues/90-what-effects-cannot-count.md), beside 66.
  Asked for by the user on 2026-12-23, after 66: [87 the Copilot files for 0.5](issues/87-the-copilot-files-for-0.5.md),
  [88 the Copilot testing session](issues/88-the-copilot-testing-session.md) and
  [89 the personas read 0.5's Reports](issues/89-the-personas-read-0.5-s-reports.md).
  From the user's answers of 2026-12-23 (D37, D38): [74 a Node's events in an effects run](issues/74-a-nodes-events-as-exposures.md),
  [75 long histories score fewer models](issues/75-long-histories-score-fewer-models.md).
  Split from 53: [76 the Predictor record module](issues/76-the-predictor-record-module.md).
  Split from 66: [77 the readers' stops outside the search](issues/77-the-readers-stops-outside-the-search.md).
  From 06 (D29, D30): [61](issues/61-importance-intervals-on-500-resamples.md), [62](issues/62-importance-where-it-is-read.md), [63](issues/63-segment-tables-for-the-top-five.md), [64](issues/64-the-budget-counts-free-rounds-as-free.md), [65](issues/65-convergence-is-the-stop.md), [66](issues/66-the-beginner-readers-stops.md).
  [60 stage choices by the paired interval](issues/60-stage-choices-by-the-paired-interval.md) (from 18; a result change, after 27 and the user's call on D26).
  [29 Predictor relevance, discovery and prediction: the design](issues/29-predictor-relevance-design.md)
  (D31 to D36, following the evidence in 18 and 27).
  [67 How well the Run plan finds leakage](issues/67-verifying-the-leakage-audit.md)
  (D32, research only).
  [30 kNN's reduced list](issues/30-knn-reduced-or-refused-by-its-geometry.md)
  (from 15 and 27, after 60. Only 54 can refuse kNN by its shuffle test).

## Decisions so far

- [The decision log](decisions.md): D01-D18, from the charting grill of 2026-12-19; D19-D24,
  from the grill of 2026-12-20 on verifying the reduction procedure and the search's stop rules
  ([the research](research/model-cost-and-search-stopping.md)).
- D25 to D30 settle how the search shrinks, the evidence kept, the paired comparison,
  06's costs and the 0.5.0 transition. D30 uses the benchmark without a runtime limit.
- [29 Predictor relevance](issues/29-predictor-relevance-design.md): D31 to D36 choose
  one list per Family, one cycle by default and a linked table per Target in Model selection.
- [67 The leakage audit](issues/67-verifying-the-leakage-audit.md): timing determined
  whether an identical Predictor helped on fresh rows. Keep the Decision. The
  [findings](research/67-leakage.md) list the cases the existing checks missed.
