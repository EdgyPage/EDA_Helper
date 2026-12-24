# 89: The personas read 0.5's Reports

Type: task
Status: open
Blocked by: 66

## What to build

The user, 2026-12-23 (see [87](87-the-copilot-files-for-0.5.md)). The persona sweep of the
[report readability](../../report-readability/issues/02-persona-sweep.md) work last ran before 0.5 added
to the Report: what explore ruled out, the lists the search tried, the leaderboard's sizes, how the run
ran, and effects' new columns and warnings. Run it again on the Reports the current Toolbox makes, with
the `report-reader` agent on Haiku and `tools/review_output.py`, page by page as its
[08](../../report-readability/issues/08-page-by-page.md) settled.

- The Reports: the example Study's full explore run at the default rounds, an effects run and an
  experiment run.
- Compare with the last round's answers where a question is the same. Write new questions, before any
  reading, for each new section: what was ruled out and why, which model to use when a shorter one is
  about as good, and what a warning asks for.
- Read every wrong or missing answer. Mend a sentence, a heading or an order where the page is at
  fault, and read that page once more. A change to what the Report shows is the user's call.

## Done when

- The rates by persona and question, beside the last round's, are in `../reports/89-persona-sweep.md`.
- Each fault mended is listed, before and after, and joins 66's table for the user's review.

## Comments

- 2026-12-23, maintainer. The earlier rounds' replies, 0 to 4, are in the main checkout's
  `.eval-local/report-readability-rounds/`, untracked, one folder for each worktree they were run in
  (`rr04`, `rr05`, `rr12`), copied there before those worktrees were removed.

- 2026-12-24, maintainer. Start from what 66's own reader left
  ([its report](../reports/66-beginner-reader.md)): the Predictor record's rows repeat comparisons
  given above the table (stop 1); a dropped kNN card links the Target gate and shuffle test entries
  even when another check dropped it, and says "the search dropped" where the search had stopped (2);
  why a grid result is missing (6); and the seven over-claiming sentences it lists. Mend these before
  the first reading, so the personas read the mended pages.
- The table for the user, `../reports/changed-sentences.md`, still wants 90's rows, from 90's ticket,
  and this ticket's. When it is whole, put a short list at its top: the changes that alter what a
  reader would conclude, at most 25, the rest below by page.
- Built beside 87, which owns `copilot/` and `tools/copilot_tasks/`. Leave those alone.

- 2026-12-24, mend phase, before any reading: 66's reader's stops 1, 2 and 6 and its seven over-claims.
  These rows are still to join `../reports/changed-sentences.md`.

| Where | Before | After | Stop |
|---|---|---|---|
| Predictor record, contribution | "Its own part was not isolated in ols, for the whole Target: the list with this Predictor and the list without it also differed in 5 other Predictors. Using the first left open whether the Validation score improved: the gain was −0.5738 (95% interval −6.074 to 1.991).", once for each comparison | "Its own part was not isolated: each comparison of two lists that added or removed it changed other Predictors too (cycle 1, ols: relief over full)." The numbers are above the table alone | 1 |
| Above the record | "It belongs to the whole change of list, so the table says "not isolated" for each of those Predictors. Where a row repeats one of these comparisons, it puts the list that holds the row's Predictor first, so the gain's sign there can be the opposite." | "It belongs to the whole change of list, not to any one Predictor, so a row that rests on these comparisons names them and says "not isolated", without a number." | 1 |
| A dropped model's card, and its leaderboard reason | "The search dropped knn: its best fit, ..." | "This run dropped knn: its best fit, ...", true where the search stopped too | 2 |
| kNN's card | Links to Target gate and The shuffle test on every kNN fit not saved | Those links only where kNN's own check refused it. The card's JSON marks that with `refused_by_neighbour_check` | 2 |
| Record, why: a check is missing | "Too little was measured to class it as noise. Some evidence was unavailable: the result of the test grid." | "No check that ran showed a relation. It isn't classed as noise, since that needs every check. Some evidence was unavailable: the result of the test grid (this column was made after the test grid ran)." | 6 |
| Record, association | "the result of the test grid was unavailable" | The same, then the reason: "(this column was made after the test grid ran)", "(it gave no p-value for this Predictor)" or "(this run has none for this Target)" | 6 |
| Record, why: a shared fall | "That model leaned on at least one of the Predictors shuffled together, and it may be this one." | "That suggests the model leaned on at least one of the Predictors shuffled together, which may be this one." | claim |
| Search's path, lists that tie | "the lists full and relief score the same but hold different Predictors, so on these rows those they don't share didn't change its score." | "the lists full and relief score the same, to the digits shown, but hold different Predictors. On these rows, those they don't share didn't change those digits." | claim |
| Smallest lists | "in trials on made-up data, some models' smallest lists did worse on new rows than one standard error allows." | "in trials on 160 made-up samples, a smallest list shorter than the best one did worse on new rows than one standard error allows about 1 time in 4 for gradient boosting and 1 in 3 for k-nearest neighbours." | claim |
| `one-se-rule.md` | "about 1 time in 4 for gradient boosting and 1 in 3 for k-nearest neighbours. The logistic model's (Logit's) held each time." | "about 1 time in 4 for gradient boosting (14 of 55) and 1 in 3 for k-nearest neighbours (11 of 31). The logistic model's (Logit's) was shorter only 10 times. It held in all 10, too few to show that it always would." Counts from 27's research | claim |
| `robust-regression.md`, a fit that didn't converge | "Compare its coefficients with OLS's before you use them: where they differ, some rows pull the straight line, so look at those rows first." | "Compare its coefficients with OLS's before you use them. Where one lies outside OLS's interval, it is a sign that some rows pull the straight line, so look at the rows with large misses first." | claim |
| `robust-regression.md`, its effect size | "A gap means that some rows, those with large misses, pull OLS's straight line. It doesn't say which of the two is right. Look at those rows before you rest a conclusion on either." | "A coefficient outside OLS's interval is a sign that a few rows with large misses, or misses spread more on one side, pull OLS's straight line. A smaller gap can be chance. Neither says which of the two is right. Look at the rows with large misses before you rest a conclusion on either." | claim |
| `relieff.md` | "More noise helped because it changed which rows were nearest: they no longer all came from the order's own site, so site could differ between them. The trouble here is too few Predictors, not too many." | "A likely reason is that more Predictors change which rows are nearest: they need not all come from the order's own site, so site can differ between them. In these trials the trouble came with too few Predictors, not too many." | claim |

- Mend phase, two older expectations changed for stop 1: a record row no longer holds a shared
  comparison's gain (`test_predictor_record.py`), and no row says one after "not isolated" either
  (`test_report_explore.py`). `test_steps_explore_features.py` passes `_measure_model_evidence` its new
  argument. `guide.html` regenerated.
- Mend phase, checks: `tests/repo`, the record's, the cards', the features', the search's, explore's and
  explore's Report's test files pass, with the scaling tests of the features and the record. The three
  failures of the first run were wording (two of the tied lists, one of `robust-regression.md`), fixed
  in the sentences, and their files run again whole. No byte check: only wording and one card field
  change.

- 2026-12-24, round prepared, before any reading. `study --every-workflow` made every Workflow's Report
  at `cb7edef5`, the mend phase's commit, explore at the default rounds (`suite.rounds` "one"). It is
  round 8: the last round is 7, of the [report-readability build](../../report-readability-build/reports/12-sweep.md),
  whose rounds 5 to 7 are in the main checkout's `.eval-local/report-readability/`, not with 0 to 4.
  `brief` ran without `--every-view`, so each persona reads its own views, as a reader does; compare
  with round 7's same cells. It briefs describe too: it has tasks, and explore's
  `ops-across-harbour-smallest` compares with it. Describe holds nothing new, so its answers are a
  control.
- The tasks: 121, each answer worked out again from its Artifact by script and by
  `test_every_baseline_task_grades_right_against_its_frozen_run`. Describe's 32 answers are unchanged.
  - Dropped, all on effects: `ops-site-late`, `ops-site-unclear`, `ops-west-p-value`,
    `analyst-north-evalue` and `analyst-weakest-clear-site`. Each asked for a staffing estimate within a
    site, which 0.5 no longer makes, since staffing comes before site in the drawn graph and may change
    it. `ops-site-estimate` takes the first one's place in the find set.
  - Reworded on effects, the premise gone for the same reason: `ops-cold-north-late` (was 8.4 points,
    now whether the Report gives north's change: no). `ops-add-staff-harbour` keeps its request and its
    answer, no, for a new reason.
  - Explore's chosen order-value model is now gradient_boosting (searched 1), and its worst Segments
    are a site in a month. Reworded, with a new answer: `ops-late-site` (central, now harbour),
    `director-winner-held` (no, now yes, among the models compared for first place),
    `ops-switch-harbour-rows`, `director-switch-large-miss`, `ops-harbour-typical-miss`,
    `ops-late-auc-new-orders`, `analyst-tie-resample-share`. Reworded, the same answer:
    `director-first-on-confirmation`, `analyst-late-model-default-cut`, and
    `analyst-switch-brief-central`, now `analyst-switch-brief-south`. New answer only:
    `director-late-auc-low`, `analyst-late-calibration`, `director-claims-checked`,
    `director-cold-set-aside-miss`, `analyst-harbour-set-coverage`.
  - New, in the judge sets: 11 on explore, 7 on effects and all 12 of the experiment's.
- Routine edits outside the tasks files: `tests/repo/test_review_output.py` (up to eight judge tasks for a
  persona, the experiment's Report, and answers looked for in the frozen Reports' own views, not round
  2's prototype) and the baseline's rows and D47 in the report-readability `decisions.md`.
- For the maintainer, at the merge: the new Study has to replace the main checkout's
  `Prototype/report-readability/baseline/` (git-ignored), or `Prototype/BASELINE.txt` there has to name
  it. Until then the two baseline tests fail there, since the frozen Study is `d3762c5`'s.
- Seen while reading the Artifacts, for the reading phase to weigh: explore's *How this run ran* says the
  Run plan estimated under a minute, and the steps took 40; and no page's text gives late's AUC for a
  whole site, only the packet and the graph.
