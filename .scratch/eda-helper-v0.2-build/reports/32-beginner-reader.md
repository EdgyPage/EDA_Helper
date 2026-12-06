# Beginner reader: ticket 32, model settings

Read on the newest Opus (`.claude/agents/beginner-reader.md`) before the commit. Advisory only.
Saved verbatim but for its absolute paths, written `<scratchpad>` and "the b32 worktree". Line
numbers are the uncommitted tree's.

Beginner-reader report on build ticket 32 (model settings), worktree the b32 worktree, diff against 7e4d202.

**What I read and ran.** I read every changed docstring, the eight changed guide entries and the new sentences in `run_file.py`, `run_plan.py`, `report_explore.py` and `suite_models.py`. I ran three things, all writing only to the scratchpad:
- Planted settings through `run_file.problems_in_run_file` and `warnings_in_run_file`.
- Called `run_plan.memory_warnings_of` at the ticket test's million-row sizes.
- Ran the ticket's Report tests (`with_settings`) with `--basetemp` set to the scratchpad. The Report is at `<scratchpad>/b32/popen-gw0/example0/study/run-explore-first-look-explore-1/with-settings.html`.

None of the six new public functions has a `>>>` example.

## Stops

1. **`docs/guide/gradient-boosting.md:35`** — "`sample_rows` (200,000, from 50,000 to 500,000) sets the stated sample for every sampled model."
   - Expected: the setting to be one of gradient boosting's, since it sits in that entry.
   - Confusion: it is shared by every model. "Sampled model" is in neither CONTEXT.md nor the guide, and no page lists which models are sampled. Only the memory warnings showed me that the Logits, the quantile and robust regressions and the shallow tree read it.
   - It also appears only here. The linear SVM, linear SVR and forest entries each say "the stated, seeded sample of at most 200,000 Training rows" and never say it can be changed.
   - Cost: stuck. (Also a CONTEXT.md stop: "stated sample" is not defined there.)

2. **`docs/guide/gradient-boosting.md:27-29`** — "`iterations` 100 (from 20 to 1,000), the most trees it grows: more follow the Training rows more closely and take longer, in step with their number".
   - Lines 40-41 of the same entry say that on more than 10,000 rows scikit-learn "holds out a tenth of them to stop adding trees once they stop helping".
   - Confusion: if it stops early, does raising `iterations` change anything? Then "300 iterations (default 100)" in the Report may name trees that were never grown.
   - Cost: stuck.

3. **`eda_helper/run_file.py:1270`, l1_ratio 2** — "suite.settings.elastic_net.l1_ratio: 2 is outside 0.05 to 1, the range it runs best in: ... The run uses it as written."
   - The run does not use it. `suite_models.py:704` leaves the fit out with "its library can't fit it with the settings the Run file's suite.settings gives it (...). Proposed instead: read the pruned list's OLS, ..."
   - Confusion 1: 1 is a hard limit, not a "best" range.
   - Confusion 2: I had to work out why an OLS Proposal was made when the cause is my own setting. I expected "lower l1_ratio to 1 or less".
   - Cost: stuck.

4. **`docs/guide/random-forest.md:36`**, and the same promise in `k-nearest-neighbours.md:26` and `approximate-kernel-svm.md:36` — "the Run plan warns when the forest would pass 600 MB or 1 GB."
   - I looked for where that happens. `run_plan.py:265` runs it only `if ... "suite" in inputs.run_file`. But `workflows.py:93` `RUN_PLAN_READS` hands step 1 no `suite`, and the module docstring at `run_plan.py:53` says so: "a run hands step 1 no `suite`".
   - So in a real Workflow run I could not find any path where this warning shows.
   - Cost: stuck.

5. **`eda_helper/run_plan.py:310-312`** — "The size-capped random forest would hold about 1,556 MB at this run's sizes, past 1 GB, the memory the Toolbox is built to stay within: lower suite.settings.random_forest.trees or suite.settings.random_forest.leaves in the Run file to fit it in less. The run fits it as the Run file sets it."
   - "to fit it in less" needed a reread.
   - MB here means 2^20 bytes and 1 GB means 1,024 of them. So an estimate of 1,010 MB is warned only as "past 600 MB", which I had to work out.
   - With q=800, the warnings also named `suite.settings.sample_rows` for models whose settings I never touched.
   - Cost: a reread.

6. **`with-settings.html`, top of each Models part** — "Gradient boosting: 300 iterations (default 100), set in the Run file."
   - It comes before the part's opening paragraph ("Every model is fitted on the Training part..."), with no lead-in such as "Settings changed from their defaults".
   - It doesn't say whether the value was inside its range.
   - Cost: a moment.

7. **`report_explore.py` `_name_linked_to_setting`, the † mark in the tables** — "gradient_boosting (full) †".
   - Its meaning is only in a hover `title` ("A setting changed in the Run file, said at the top of this part"). No visible text explains †, so a printed or skimmed Report gives no clue.
   - Cost: a moment.

8. **`eda_helper/run_file.py:64-68`** — "`settings` holds each model's vetted settings by model, such as {"gradient_boosting": {"iterations": 300}}, and `sample_rows`, the most Training rows ..."
   - Confusion 1: I couldn't tell whether `sample_rows` is a key inside `settings` or beside it under `suite`. An example `{"sample_rows": 100000}` would settle it.
   - Confusion 2: "vetted" by whom? "the models table" — which table?
   - Cost: a reread.

9. **`run_file.py:1270`, iterations 5000** — "5,000 is outside 20 to 1,000, the range it runs best in: more trees follow the Training rows more closely and take longer, ...; fewer can stop before the trees find the data's shape."
   - Confusion: the warning gives both directions, and I had to pick out which half applies to a value above the range.
   - Same for `sample_rows` 1,000: "fewer save memory and time but loosen every sampled fit". What does "loosen" mean: wider intervals? worse scores?
   - Cost: a moment each.

10. **Refusal for gamma "auto"** — "needs "scale" or a number, not "auto". Its default is "scale"; its range is set from the data: about 1 over the number of design columns, since each is scaled."
    - "design columns" is not in CONTEXT.md. I guessed it means the 0/1-coded columns.
    - The guide's "A value outside its range runs as written, with a warning" (`approximate-kernel-svm.md:36`) can never fire for gamma, which has no fixed range. A gamma of 1000 gets no warning.
    - Cost: a reread.

11. **`docs/guide/elastic-net.md:24-29`** — "`l1_ratio` 0.5 (from 0.05 to 1), the share of its penalty that sets coefficients to 0: nearer 1 it keeps fewer Predictors, one of two that repeat each other".
    - Confusion 1: "penalty" (regularization) is beyond Green Belt.
    - Confusion 2: "one of two that repeat each other" needed a reread to see it means "of two correlated Predictors it keeps one".
    - Confusion 3: the guide says "each strength tried", while the warning text (`run_file.py` SETTING_WORDS) says "each penalty tried" for the same thing.
    - Cost: a reread.

12. **`docs/guide/linear-svm.md:24-27`, `linear-svr.md:24-27`** — "how much the misses weigh against keeping the coefficients small".
    - Confusion: why small coefficients matter is never said.
    - The linear SVM's guide says "boundary steadier", but its warning (shared `SVM_C_WORDS`) says "line steadier".
    - `linear-svr.md:27` says "A C outside its range runs as written, with a warning", which made me check whether epsilon is ever checked. It isn't: its range comes from the data.
    - Cost: a moment.

13. **`docs/guide/gradient-boosting.md:29-31`** — "`leaves` ... more find finer mixes of Predictors" and "`learning_rate` ... a larger rate gets as far with fewer trees but can overshoot".
    - Confusion: "mixes" means interactions; "overshoot" is never said in terms of a score.
    - Cost: a moment.

14. **Cheat-sheet first lines.**
    - `costs.py:107` `model_cost_of`: "...and the model's own settings each fill the size they stand for, its `leaves` its trees' depth too." The `sizes` keys (n_tr, q, K) are not named anywhere a user reads.
    - `costs.py:117` `settings_to_lower`: "those read by its largest term of memory that reads any".
    - `run_plan.py:282` `memory_warnings_of`: a first sentence five lines long.
    - `run_file.py:1224` `models_fitted_by`: "adds `add` and narrows to `only`".
    - None has a `>>>` example.
    - Cost: a reread each; stuck on what to pass as `sizes`.

15. **Refusal for an unknown model** — "suite.settings.gbm: "gbm" isn't a model. The models with settings are "gradient_boosting", ... ; "sample_rows", beside them, sets the stated sample of every sampled model."
    - Clear, apart from "sampled model" again (see stop 1).
    - Cost: a moment.

## Claims bigger than the numbers show

1. **`docs/guide/random-forest.md:34-35`** — "Its trees take about 16 bytes for each leaf of each tree, for each class: about 1.6 MB at the defaults for a number Target."
   - The ticket's own measurement puts a tree's share at about 0.1 MB at 1,000 leaves, about 10 MB for 100 trees.
   - The whole forest measured 93.4 MB against a stated 24.4 MB.

2. **`eda_helper/run_plan.py:310`** — "{model} would hold about N MB at this run's sizes".
   - It is stated with certainty, from a formula the ticket's Comments show reads 2.7 to 4 times low for the forest and the sampled design, and about 7 times high for a kNN fit (68.7 stated against 9.5 measured).
   - No hedge such as "by the stated cost" appears.

3. **`random-forest.md:36`, `k-nearest-neighbours.md:26`, `approximate-kernel-svm.md:36`** — "the Run plan warns when ... would pass 600 MB or 1 GB."
   - Not true of a real Workflow run, which hands the plan no `suite` (stop 4).

4. **`run_file.py:1270`, for l1_ratio > 1** — "The run uses it as written."
   - The fit fails and the model is left out.
   - "the range it runs best in" presents a hard library limit as a matter of taste.

5. **"A value outside its range runs as written, with a warning"**, at `gradient-boosting.md:35-36`, `elastic-net.md:29`, `approximate-kernel-svm.md:36`, `linear-svm.md:27` and `shallow-tree.md:27`.
   - Untrue for elastic net's `l1_ratio` above 1 (no run) and the kernel's `gamma` (no warning).

6. **`docs/guide/gradient-boosting.md:28-29`** — "more follow the Training rows more closely and take longer, in step with their number".
   - The ticket bounds doubling at 2.5 times as long, not proportional, and early stopping (lines 40-41) can make more iterations change nothing.

7. **`docs/guide/random-forest.md:30-31`** — "`trees` ... more give steadier predictions".
   - Stated as a certainty, with no size of the gain.

## The three costliest stops

1. **`gradient-boosting.md:35`**, `sample_rows` and "every sampled model" (stop 1). The setting is undefined, filed under one model, and its models are never listed.
2. **The memory warning chain** (stops 4 and 5, with claims 1-3). The guide promises a Run plan warning that a real run's plan is never handed the `suite` to give. Where it does show, it states "would hold about N MB" from a formula the ticket measured as several times off.
3. **`run_file.py:1270` with `suite_models.py:704`**, l1_ratio 2 (stop 3). The warning says "The run uses it as written", the fit then fails, and the Proposal points to OLS instead of to the setting.

Stop 2 (`iterations` against early stopping) comes very close behind these three.
