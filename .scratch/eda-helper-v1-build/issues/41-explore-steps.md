# explore's steps

Type: task
Status: resolved
Blocked by: 13, 18, 19, 26, 27, 28, 31, 36, 37

## What to build

The step functions ticket 01 stubbed in `eda_helper/steps_explore.py`, in ticket 09's order,
without renaming or adding steps:

1. the Run plan ◆ (ticket 31); no later step runs before its Decision;
2. read the Clean dataset and the Objective, every Target with its Predictors, each a list;
3. each Predictor's whole distribution: quantiles, box plots per level with Brown–Forsythe,
   distribution fits before and after its transform (ticket 18), control charts for every Target
   with a date and a Predictor when named (ticket 19), medians and quantiles for skewed data;
4. each Predictor against each Target: the test grid (ticket 26), ranked by effect size, the
   association matrix (ticket 13);
5. collinearity and the VIF pruning Proposal ◆ (ticket 13);
6. naive and pruned models (tickets 27, 35), full and pruned both shown, scored on the
   Validation part;
7. Segments (ticket 28) and Leads (ticket 36), the best model per Segment and overall;
8. confirm: the chosen models scored once on the Confirmation part;
the Report step is ticket 45's. explore proposes no transform of its own (R4). Each Target is
checkpointed on its own; claims answering the Objective or a declared hypothesis are primary,
Holm over declared hypotheses, Benjamini–Hochberg over the rest.

## Files

- `eda_helper/steps_explore.py`
- `tests/toolbox/test_steps_explore.py`

## Implements

v1-23 Q44 (explore's steps), Q43 (explore proposes no transform), Q45 (primary and exploratory
by the Objective); v1-17 Q81-Q87; v1-25 Q74-Q76; v1-31 Q130, Q131; v1-13 Accept B and Q49
(multiplicity, what claims carry); the v1 map ("Distributions shown whole"; "Where the models
fail is a finding").

## Done when

- Tests hold, through the runner on a synthetic Clean dataset with two Targets: the Run plan
  gates the suite; every Target × Predictor pair is in the ledger; pruning waits on its
  Decision; the Confirmation part is opened once; a planted Lead appears; a stop mid-Target
  resumes there.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Claim and Proposal wording is
  what a user sees: the beginner reader reads it.

## Answer

Done, 2026-12-04. The tests were written first (`tests/toolbox/test_steps_explore.py`), end to
end through the runner on the example Study, prepared to its Clean dataset, then explored with
three Targets (`order_value` a number, `late` yes/no, `priority` an ordered category), and on
three years of small synthetic orders, with the real steps; the bootstraps draw 20 resamples
there (`intervals.RESAMPLES` and `associations.RESAMPLES` patched), and explore's Report is a
stub, being ticket 45's.

- **Flow.** Each step but the Run plan and the pruning Decision runs once per Target (the
  runner's pieces). Step 2 writes `profile:explore-<target>` (the Clean dataset holding the
  Target and every Predictor, each column's type with the transform partners', the Unit key,
  the Split's date, the years of history, the transforms, the top levels kept, the raw
  columns, the rows by part), which every later step reads. Step 6 writes
  `profile:models-<target>` (the Predictor lists and models added) and step 7
  `profile:segments-<target>` (the Grouping columns, since step 8 reads only the Objective);
  steps 7 and 8 fit the models again from those, as step 6 did (same rows, lists, seed).
- **Rows.** Steps 2 to 7 read the Training and Validation parts only; step 8 opens the
  Confirmation part once per Target through `confirmation_scores_of`. The models leave out
  `split_left_out` rows (the Target is blanked there, so `complete_rows_sentence` counts them
  as incomplete). A Predictor with an accepted `top_levels:` Decision is read with its other
  levels as one, with a Lineage entry per Target (step 2). The Target's balance across the
  Training and Validation parts is `table:target-by-part-<target>`.
- **Step 3:** quantiles of every measure, levels of every category, distribution fits of each
  measure and its transform partner on one seeded sample (`fits_of`, seed `SEED` = 41), the
  box plot's five numbers per level, and a weekly control chart of a number or yes/no Target
  with a date and of each `control_chart:<column>` Predictor. `CHART_EACH_WEEK_AS` is one
  constant, set to `WEEK_MEANS` (each week's mean or share on I-MR, as build 19's lead
  recommended); `WEEK_ROWS` charts each week's rows as a subgroup on `charts_for`'s chart.
- **Step 4:** `grid_of` on the Predictors no declared hypothesis names (BH, "exploratory"),
  and on those it names apart (`table:tests-ranked-<target>-declared`: Holm across the
  Target's declared Predictors, ledger family "declared", claims primary with the hypothesis
  quoted); the association matrix; the named tests (`one_proportion:<Target>:<share>`,
  `one_variance:<Target>:<sd>`, `two_way_anova:<a>:<b>[:interaction]` for number Targets
  offered both), exploratory and unadjusted, each with an Artifact, a ledger entry and a claim.
- **Step 5:** VIFs, condition indices and pruning Proposals per Target, ids
  `prune:<target>:<members>`.
- **Step 6:** "full" and, where the Decisions drop any, "pruned" lists (pruning rerun with the
  Decision's kept members); a Lineage entry per group member citing the Decision; added models
  are `suite.add` model names and accepted `model:<target>:<row>` Proposals; scores, rows,
  pooled levels (with `pooling_lineage_of`), `model_checks_of` and `model_proposals_of`,
  warnings, coefficients, trees, combination candidates from `split_pairs` (marked where the
  Run file combines them), calibration, `elastic_net_inference_of`, and each fit's Sample.
- **Step 7:** per view (the Target, or each class against the rest), the best overall model
  from step 6's scores by `best_models_of`'s rule, `quantile_p90` left out; naive, tree, scan
  and cluster Segments (in that order, the date as the time column) on its large misses; each
  compared model's `segment_table_of`; `best_models_of` with `winners_curse_sentence`; and,
  under three years, `leads_of` and `table:leads-<target>[-class]` with `lead_sentence_of`.
- **Step 8:** the chosen models (every best model of step 7) scored once on the Confirmation
  part, a primary claim each; the found (tree and scan, ranked) and worst-looking Segments
  re-formed there and scored with the best overall model; with three years or more, every
  compared model is scored there and the Leads' persistence tested on the re-formable Segments.
- **`suite.add`** is checked against the suite's tables (models, run rules) and the forms with
  arguments; an unknown name is refused listing what it takes.
- **R5:** `segments.p90_miss_of` (from `segments._p90_miss_of` and `leads._p90_miss_of`),
  `intervals.estimate_with_unit_interval_of` (from `suite_models._with_interval` and the inline
  code in `segments.error_measures_of`), and `run_plan.unit_keys_of` made public; three rows
  added to `docs/agents/standards.md`.

Readings the ticket didn't decide: the `suite.add` forms with arguments; Holm's family as one
Target's declared Predictors; the Confirmation part's scores as primary claims; every compared
model scored on the Confirmation part when three years let the Leads' persistence be tested;
re-forming only naive Segments of a Grouping value and tree or scan Segments of categories (by
the same values); a Lead's miss written as "41.2 in order_value's units" (a yes/no Target's
"0.31 in chance of a yes"), since explore doesn't know the Target's units.

Tests: 22 in `tests/toolbox/test_steps_explore.py`, on floor pins; the example explore run
takes about 6 minutes at 20 resamples, and each piece's memory peak stays under 150 MiB. The
ticket's Files grew by `eda_helper/intervals.py`, `segments.py`, `leads.py`,
`suite_models.py` (R5, as the hand-ons said), `eda_helper/run_plan.py` (`unit_keys_of` made
public, since explore reads a Clean dataset's Unit keys the way the Run plan does) and
`docs/agents/standards.md` (three rows).

## Comments

- **From build 19 (the control charts table, `8b97831`):** with hundreds of rows a week, X̄ limits from within-week spread are narrow and many weeks fall outside them. Whether the step charts each week's mean on an I-MR chart instead is open on the whiteboard; the build's lead leans to it.

- **From build 31 (the Run plan, `af03a56`):** call `run_plan_result(inputs, "<workflow>")` as the Workflow's first step.

- **From build 28 (Segments, `b70409c`):** the glue is yours. Find Segments on the large misses of the model chosen best overall; pass `naive_segments_of(...)` first, then the tree's, the scan's and the clusters' Segments, to `segment_table_of` once per model with the same list, then `best_models_of`. Name the time column (a Period column, or the date). State the clusters' `Sample`. `FOUND_NOTE` and `winners_curse_sentence` promise a Confirmation-part score of the found and worst-looking Segments' gaps: score them there once with `segment_table_of`. Also from build 37: checking `suite.add` names against the suite tables (18, 19, 20, 26, 27, 35) is this ticket's.

- **From build 36 (Leads, `636ab67`):** call `leads.leads_of` after `best_models_of`, with every model's Validation tables over one Segment list, the best-overall model's predictions, the Validation rows' table and Predictors, and the Clean dataset's years of history. With 3+ years, re-form the candidate Segments on the Confirmation part and pass every model's `segment_table_of` there as `later_tables` (the same opening that scores the found Segments). Write each Lead with `lead_sentence_of` and show `data_problems` beside it.

- **From build 36, for the lead's R5 routing:** "A 90th-percentile miss" is written twice (`segments._p90_miss_of`, `leads._p90_miss_of`). This ticket, which calls both, makes it one function and adds its recurring-task row to `docs/agents/standards.md` (that row and the two modules' one-line call sites join this ticket's Files).

- **From build 27 (always-run models, `fbe8a6a`):**
  - Call `model_rows_of(columns, target, type, {"full": [...], "pruned": [...]}, unit_key=...,
    seed=...)`, then `fitted_models_of`. Write `fits.warnings` and `pooling_lineage_of(rows,
    <artifact id of rows.pooled>)`.
  - `validation_scores_of` gives `predictions` and `positions` for `segments.segment_table_of`.
  - Leave `quantile_p90` out of `best_models_of`'s tables.
  - For a Target of several classes, `best_models_of` (28) handles number and yes/no only:
    choose from each class's one-against-the-rest table, or extend it.
  - Pass the chosen names to `confirmation_scores_of` once. State
    `rows.confirmation_openings`, each `fit.sample` (the `Sample` for `StepResult.samples`) and
    `complete_rows_sentence`.
  - Show `tree` and `split_pairs` as combination candidates.

- **From build 27, R5 (routed by the lead):** "A statistic with its Unit-resampled interval, the estimate alone with one Unit" is written in `suite_models._with_interval` and inline in `segments.error_measures_of`. Make it one function (in `intervals.py`, which joins this ticket's Files for it) with its row, beside the 90th-percentile miss above.

- **From build 26 (the test grid, `6f7b1d7`):**
  call `grid_of(columns, predictors_of, seed, unit_key=...)` and add
  its `StepResult`. Run `STANDARD_TESTS` (`one_proportion(values, standard)`,
  `one_variance(values, standard)`) and `two_way_anova(target, first, second,
  interaction=...)` only where the Run file names them, and give declared hypotheses Holm
  (11's `holm_adjusted`); the grid's family is "exploratory".

- **From build 40 (prepare steps, `3fc6145`):** fit and score without `split_left_out` rows, weight by `split_stratum_weight`, read the `top_levels:` Decisions, and check the Split's balance again once Targets are known (prepare's checks compare the strata only, Target-blind).

- **From build 35 (proposed and named models, `0281743`):**
  after `validation_scores_of`, call `model_checks_of(rows, fits,
  scores)`, write the table as an Artifact, and record `model_proposals_of(checks,
  artifact_id)`. Pass accepted `add_model` rows and `suite.add` names as `added` to
  `fitted_models_of`, then score them. For an accepted elastic net, call
  `elastic_net_inference_of(fit, rows)` for its intervals. State each fit's `sample`: elastic
  net's and kNN's are their own smaller Samples.

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, the change
uncommitted against `b7fbbcf`).

- Standards, fixed: `or` giving a default (the date refusal, the raw columns: now `if`s and
  `_raw_columns_of`); names said for what they return (`_column_types_of`,
  `_dataset_columns_of`, `_members_kept_of`, `_profile_of_target`, `_rows_and_fits_of`,
  `_rows_and_fits_again_of`, `_reformed_segments_of`, `_found_segments_of`,
  `_arguments_of`, `_table_artifact`; the captions made constants; `scores_six` is
  `validation_scores`); the twice-written "whose" made `_whose_of`.
- Standards, answered: `_mondays_of`, `_json_number`, `_artifact_of` and `_add_result` are
  also in `steps_periods.py` (42's, uncommitted, not mine to change): a hand-on below. The
  profile as a dict and the `(view, later)` and `(validation, confirmation)` tuples: the
  profile crosses a Checkpoint as an Artifact's JSON, which a dataclass wouldn't; the tuples
  stay, two functions deep. The module's size (about 1,650 lines) is the ticket's one file
  for eight steps. `CHART_EACH_WEEK_AS` with its unused `WEEK_ROWS` is what build 19's
  hand-on asked for ("make it one constant and say which").
- Spec, fixed: the scores' caption says when there are no pruned models, and why; the box
  plots' caption points to Brown-Forsythe in the test grid; a test now holds that
  `quantile_p90` is never compared.
- Spec, answered: `split_stratum_weight` isn't applied, since no model or score takes
  weights (a hand-on to 27/35 below); the Target's balance across parts is shown, not judged
  (a table, no Proposal: what a balance check would refuse or warn on is undecided); Holm's
  family per Target, every compared model scored on the Confirmation part with three years,
  and the Leads at three years limited to re-formable Segments are readings, listed above;
  the named tests are exploratory, as build 26 said; `_as_declared` pairs claims with
  Predictors in the grid's order, which `grid_of`'s docstring promises (one claim per
  Predictor, in order) and `zip(strict=True)` holds.

**Beginner reader** (2026-12-04, on Opus):
[reports/41-beginner-reader.md](../reports/41-beginner-reader.md). Changed after it: the
module docstring says why three years (the forward Split's latest year); a Lead's miss reads
"41.2 in order_value's units", whole numbers past 1,000 written out; the VIF and condition
captions say which group and what "over 30" means; the refusals give a next step (no Target,
a hypothesis's Predictors, a pruning Decision's `run.decide`, a date with no Predictor made
from it); the Confirmation claim gives skill's scale; the named tests' claim its interval;
"parts drawn alike should hold it alike"; "tends to shrink". Left: the Lead sentence's fixed
wording (v1-25 Q77, `wording.py`) and the guide's words (HC3, AIC), which the Report's links
explain.

### For other tickets

- **28 (Segments):** `segment_table_of` costs about 0.9 s per Segment per model at 2,000
  resamples (measured: 149 Segments, 120 s a model, on the example's 11,130 Validation rows),
  most of it `np.quantile`'s overhead in each resample of `unit_resampled_interval`, five
  measures a Segment. explore calls it once per compared model (about ten) per view, so a
  Target of three classes takes about an hour. Vectorize the resamples (draw every resample's
  Unit counts at once and weigh), or bound the Segments scored. Also: keep each tree and scan
  Segment's rule as data, so the Confirmation part can re-form a Segment on a measured
  Predictor's range; explore re-forms only category values now (`_reformed`).
- **27 / 35 (models):** `model_rows_of` has no way to leave out rows other than a missing
  Target, so explore blanks the Target on `split_left_out` rows and `complete_rows_sentence`
  counts them as incomplete; a `left_out` argument would say it plainly. Build 40 asked to
  weight by `split_stratum_weight`: no model or score takes weights, so explore doesn't; a
  `weights` argument to `model_rows_of` (and the scores) is needed for it.
- **45 (explore's Report):** the Artifacts to read, by id: `profile:explore-<t>`,
  `table:target-by-part-<t>`, `table:quantiles-<t>`, `table:levels-<t>`,
  `table:fits-<t>-<column>`, `table:box-<t>-<predictor>`, `table:control-chart-<t>[-<column>]`
  (one row a week, each run rule's flag a column, for `unusual_point_sentence`),
  `table:tests-ranked-<t>[-declared]`, `table:associations-<t>`, `test:named-...`,
  `table:collinearity-<t>`, `table:condition-indices-<t>`, `profile:models-<t>`,
  `table:model-scores-<t>`, `table:model-rows-<t>`, `table:pooled-levels-<t>`,
  `table:model-checks-<t>`, `table:model-warnings-<t>`, `table:coefficients-<t>-<model>`,
  `table:tree-<t>-<model>`, `table:combination-candidates-<t>`, `table:calibration-<t>-<curve>`,
  `table:elastic-net-intervals-<t>-<model>`, `table:segments-<t>[-<class>]-<model>`,
  `table:best-models-<t>[-<class>]`, `table:leads-<t>[-<class>]` (in step 7, or in step 8 with
  three years), `table:confirmation-scores-<t>`, `table:confirmation-calibration-<t>-<curve>`,
  `table:segments-confirmation-<t>[-<class>]`. A Lead's miss is written "41.2 in order_value's
  units": the Report, knowing the Target's units, may write them.
- **26 (test grid):** explore writes the named tests' Artifacts itself, since
  `suite_tests._outcome_data` reads a `Pair` and the grid's rows; a public
  `outcome_data_of(outcome)` would serve both.
- **42 (periods' steps):** `_mondays_of`, `_json_number`, `_artifact_of` and
  `_add_result` are written in both `steps_explore.py` and `steps_periods.py`; one of each in a
  shared module (and a row in `docs/agents/standards.md`) once both steps have landed.

- **From build 42 (periods steps, `95910ab`):**
  `_mondays_of`, `_json_number`, `_artifact_of` and
  `_add_result` are written in both `steps_explore.py` and `steps_periods.py`; one of each in a
  shared module (and a row in `docs/agents/standards.md`) once both steps have landed.

- **From build 45 (explore Report, `fc08295`):**
  emit graph data: histogram bins and Q–Q points per measure, box
  whiskers per level, and the calibration curve's bins, so the Report draws the distributions
  whole; make `_id` public, so the Report stops copying it; give the named tests' and
  Confirmation scores' claims their guide entries; a control chart's data the chart takes,
  so `_control_chart_of` needn't rebuild it from the table; and the Confirmation re-scoring
  of the worst-looking Segment the text promises (late's table holds only "overall").

- **From build 52 (README tutorial, `fb9e992`):**
  the models step's Proposals (`model:<target>:<row>`) wait for no
  Decision, so they are still open when the run is done, and answering one runs steps 6 to 8
  again and opens the Confirmation part a second time (the runner warns). `model_proposals_of`
  also ignores `suite.add`, so a model named there is still proposed. Make the models step a
  ◆ step, or skip a model `suite.add` names; the README's step 21 then changes.

- **Done in cleanup sweep 2 (`331eb72`):** `_mondays_of`, `_json_number`, `_artifact_of`, `_add_result` and the id-name helper are one function each.

- **Done in the fix wave (`8e0054e`):** `artifact_id_of` public; named tests' and Confirmation claims carry their guide entries; a model `suite.add` names isn't proposed; found Segments re-formed on the Confirmation part by their rule; `i_mr_chart_of_means`; scores weighted by the stratum weights (`30ed683`). Emitting histogram, Q-Q, box and calibration data is a new feature, listed.

- **From end to end and memory:**
  explore never reads `columns.period_columns`, though its Run plan
  promises models ranked in each Period and each group within each Period. Form naive
  Segments by each Period column, and by Grouping column × Period, in the Segments step and
  in the Confirmation's re-forming. Drawing the calibration chart is still your listed
  feature.
