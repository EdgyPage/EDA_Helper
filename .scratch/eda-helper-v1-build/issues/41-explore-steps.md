# explore's steps

Type: task
Status: open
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
