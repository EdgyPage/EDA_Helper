# 89: The personas read 0.5's Reports

Type: task
Status: resolved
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
| Smallest lists | "in trials on made-up data, some models' smallest lists did worse on new rows than one standard error allows." | "it is never the pick. In trials on 160 made-up samples, some smallest lists were shorter than the best one. Those did worse on new rows than one standard error allows about 1 time in 4 for gradient boosting and 1 in 3 for k-nearest neighbours." | claim |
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

- 2026-12-24, round 8 scored. All 20 readers wrote their answers file. 194 of 205 right (3 wrong, 8 not
  found): describe 49 of 54, effects 58 of 59, experiment 20 of 20, explore 67 of 72. By persona: ops
  manager 31 of 37, director 39 of 42, analyst 124 of 126. The scorecard is
  `../../report-readability/reports/8.md`. Its "Against round 7" table sets it beside all of round 7, where
  each persona read every view, so compare the same cells for the report. Each wrong or missing answer,
  read beside its page:

| Task, view | Answer | Cause | Why |
|---|---|---|---|
| explore `ops-late-site`, Brief | not found | page | Only the graph's file holds a whole site's AUC. The note under the graph said "the graph's linked CSV", where the caption links two files of one name. Mended: the note names the file and what it holds. Whether the page should show those rows is the user's |
| explore `ops-harbour-typical-miss`, Brief | not found | page | The same note, for the median miss |
| explore `ops-late-coverage-warning`, Brief | not found | page | The site's warning is in a fold whose line said only "in each Segment: open to read". Mended: the line counts the rows that warn |
| explore `director-shortest-list-tried`, Decide | 14, not 2 | page | "Smallest list" read as the shortest tried, and nothing there pointed to the table of lists. Mended: a sentence and a link |
| explore `director-harbour-cause`, Decide | not found | reader | Never opened the Leads page, which says that no column checked explains the gap |
| describe `ops-supplier-inside-other`, Brief | not found | reader | Named `levels.csv`, the file that holds the answer, and didn't open it |
| describe `ops-worst-late-week`, Brief | not found | reader | Named the chart's file and didn't open it. The page is about 39,000 words, and late's chart is far down it |
| describe `ops-across-site-most-late`, Brief | not found | reader | Opened explore's overview alone. The answer is on its Patterns page |
| describe `director-across-late-share-set-aside`, Decide | not found | reader | Read order_value's part of Confirmation and not late's. The share has to be worked out from the confusion matrix |
| describe `analyst-missing-patterns-cover`, Evidence | "Cannot confirm" | question | Found 421 of 422 and the 3 rows in rarer sets, which is right. The key wants "no" |
| effects `analyst-switch-brief-claim`, Evidence | "No" | question | Its reason is the right answer. "The same finding without a stronger claim, such as" can be answered either way round |

- Mended after round 8, some from comments on tasks answered right. These rows are still to join
  `../reports/changed-sentences.md`.

| Where | Before | After | What a reader missed |
|---|---|---|---|
| Experiment: a Factor's claim and Headline | "moving priority from Low to High changed order_value by 102.4"; "order_value, priority High less Low" | "moving priority from Low to High, with channel at phone, changed ..."; "order_value, priority High less Low, with channel at phone". Only where another Factor has more than 2 levels | The number is phone's own difference, not every channel's: checked against the Clean dataset (303.0 less 200.6) |
| Experiment: effects table, caption | "... with its interval at the run's confidence level." | The same, then "Where another Factor has more than 2 levels, the effect is read at that Factor's first level." | The same. `factorial-designs.md` says it too |
| Experiment: each level against a reference | Nothing on why 42.03 there is 42.63 in the effects table | "Each difference is between two plain means of the rows, over every level of the other Factors. The table of each term's effect reads its differences from the fit of all the Factors, so the two can differ." | Two numbers for one contrast, called "wrong" |
| Describe: the strongest pairs | "The 30 strongest pairs are shown in rank order", over a list opening at 0.999, a Headline of 0.9913 and a graph without the first pair | "... are listed below in rank order", then "The Headline and the graph leave out each pair whose columns go together by how they were made, such as two dates of one row or two columns made from one, since its strength says little new. Here that is ..." | The Headline looked false: "wrong" in all three of the analyst's views |
| Explore: rows missing a Predictor | "1.744 lower (−15.21 to 17.69)" | "1.744 lower (from 17.69 lower to 15.21 higher)", where the interval reaches both ways | It looked at odds with "−17.69 to 15.21" for the same test |
| Explore: selection warnings, overview and Model selection | "gradient_boosting (searched 1) ranks first by the leaderboard in 47.0% ..." | "For order_value, gradient_boosting (searched 1) ranks first ..." | With two Targets won by one model's name, which one is meant |
| Explore: a model of one prediction | "gives only 1 distinct predictions" | "gives only 1 distinct prediction" | Grammar |
| Explore: coverage by Segment, the fold's line | "Prediction set coverage in each Segment: open to read" | "Prediction set coverage in each Segment: 4 of 36 rows carry a warning, open to read" | That anything inside warns |
| Explore: smallest lists | Nothing on shorter lists | "It need not be the shortest list the search tried, since a shorter one can score worse: What explore left out gives every list with how many Predictors it holds." | See the task above |
| Explore: under a Segment graph | "The graph's linked CSV gives the scores, intervals and full notes for every Segment." | "This table shows the overall row alone. Every Segment's scores, intervals and full notes are in packet/graph/<file>.csv, one row for each Segment." | See the tasks above |
| Effects: how each estimate is made | "a model of its own, The total-effect model: ..., holding fixed" | "a model of its own (The total-effect model: ...), holding fixed" | Reads as a broken sentence |

- Changes to what a Report shows, for the user. None is made:
  1. Experiment: read a Factor's effect as a mean over the other Factors' levels, not at their first level.
     It changes the numbers. The words above only say what the number is.
  2. Experiment: "Since priority was assigned at random" opens an effect even where the Sample ratio
     mismatch warning stands, and the page says the rows can't establish it. `CONTEXT.md` sets the phrase.
  3. Explore: show each whole level of a Grouping column (each site) in the table under a Segment graph.
  4. Describe: each site's late share, or the yes/no columns' control charts first.
  5. Explore: no "distinct prediction" warning for the baseline, which gives one value by design.
  6. Experiment: each group's planned rows, or its gap from them, in the sample ratio table.
  7. Describe: the penalty the adjusted graph chose, which only the packet holds.
  8. Effects: the E-value on the rows set aside in a sentence, not only in the graph's data.
  9. Explore: one name for "median miss", "median error" and the column `median_error`.
- Older expectations changed: `test_a_winner_warning_is_written_once_in_its_targets_model_section` (the
  warning names its Target) and `test_segment_reference_preview_keeps_the_plot_and_packet` (the note
  names its file). `guide.html` regenerated; `CHANGES.md` has the experiment's row.
- 2026-12-24, round 9 prepared. `study --every-workflow` made every Report again at `010e1674`, the mends'
  commit. All four Reports with tasks have a mended page, so `brief` covers all four, each persona in its
  own views as in round 8: 20 readers. The 121 tasks and their answers are round 8's but one:
  `analyst-fit-minutes` is 30, since the fit step took 30 minutes in this Study and 36 in round 8's.
- The Study to put in the main checkout's `Prototype/report-readability/baseline/` at the merge is this
  one, round 9's, not round 8's.
- Checks for the mends: `tests/repo`, and the test files of the guide, describe, experiment, effects and
  explore Reports, the experiment's steps, the charts, missing data and the selection warnings pass, with
  the search's test file whole before the last wording. `standard` was not run in this phase.
- Routine edit outside the ticket's files: the baseline's four rows in the report-readability
  `decisions.md` name `010e1674`.

- 2026-12-24, finish phase. Round 9 is scored: 185 of 205 right, 2 wrong and 18 not found. Eleven of its 20
  misses are one reader's, the operations manager on explore, who said it ran out of time. The rates, each miss
  of both rounds with its cause, the mends and the user's list are in
  [89-persona-sweep.md](../reports/89-persona-sweep.md). The scorecard is `../../report-readability/reports/9.md`.
  No round 9 miss led to a mend. Three of round 8's four page faults weren't tested again, since that reader
  never reached the pages.
- Finish phase: [changed-sentences.md](../reports/changed-sentences.md) is whole. It has 90's 34 rows and this
  ticket's 24, all sorted by page, and 23 changes at its top that alter what a reader would conclude.
- Finish phase, the Standards review. Done: 1, the row below; 2, the suffix is set in an `if`; 3, the card's
  field is set in an `if`; 4, `why_no_p_value` and `why_no_p_value_here`; 5, `_tied_check_of`; 6, the trials have
  sentences of their own.
- Finish phase, the Spec review:
  - The note under a Segment graph lost "such as those of one level of a Grouping column over the whole time",
    which echoed `ops-late-site`. No reader has read it since.
  - "It need not be the shortest list the search tried" stays. It corrects the very misreading, "smallest" for
    "shortest tried", and holds for any Study. The link alone wouldn't say that the two differ.
  - `director-winner-held` and `analyst-late-model-default-cut` stay as they were read in both rounds. Neither is
    compared with round 7: the report compares only questions worded the same. "Reworded, the same answer" above
    is right about the key alone. The second is a plainer question than round 7's.
  - The report and the table were missing. Both are written.
  - No new question asks **why** something was left out. That is a gap. A question written now, after the
    reading, would need another round, so the report says so.
  - The byte check runs on this phase's commit, and its result follows here.
  - Describe's list of left-out pairs and the coverage folds' count add content. The report puts both to the
    user.
- Owed: the beginner reader hasn't read this ticket's changes, the guide's five sentences among them. The personas
  read the Reports alone.
- Finish phase, checks. `standard` ran once, with 11,325 passed and 3 failed. Two failures are fixed: the link to
  what explore left out was written by hand (from the round 8 mends, now `page.link_html`), and ruff found four
  long lines and one function too complex, from this phase's own edits. `_not_saved_json` now holds what a card
  says of a fit not saved. The third, `test_the_report_shows_how_this_run_ran`, looked for a step's time of 5.9
  seconds and didn't find it. It passed when `test_report_explore.py` ran again whole. The page and the test
  each add up the same times and round them, so a sum on a rounding edge could differ, but that run's files
  were gone before this was checked. After the fixes, the five test files near them and
  `test_report_explore.py` pass, and so do the slow tests of `test_report_explore_full.py`,
  `test_end_to_end_explore.py` and `test_workflow_notebooks.py` (19). `standard` wasn't run a second time.
- Finish phase: the [byte check](../../byte-check/a1cc7c4d-faa0e08e.md) of faa0e08e against a1cc7c4d finds 40 of
  2,962 files that differ: 1 of describe's, 1 of effects', 5 of the experiment's and 33 of explore's. The
  difference it shows for each is this ticket's wording. It shows one difference a file, so a later one in those 40
  isn't ruled out. Every other file is the same, the experiment's effects tables among them.
- The ticket stays open for one thing, the beginner reader, which AGENTS.md's definition of done asks for. Its own
  "Done when" holds.

- The [beginner reader](../reports/89-beginner-reader.md), 2026-12-24: 5 serious stops and 13 minor. Fixed:
  S1 to S5, M1 to M6 and M8 to M13, and each over-claim. S2 was the code's: an undecided coverage row was counted
  as a warning, and a test now holds the two apart. S3 names the pairs strong enough to lead and says that a
  weaker one can be listed. M1's answer is in the effects table's caption and the guide, not in the claim, which
  is long enough. The shallow tree's trials aren't in the guide, since 55 records how often its list was shorter
  and not how often it held; both texts now say that a model not named isn't shown to be safer. Left: M7, the
  baseline's one prediction, and "Since priority was assigned at random" beside a sample ratio mismatch, both
  among the user's decisions.
- The test that failed once, `test_the_report_shows_how_this_run_ran`: a step's pieces summed to a rounding edge
  (such as 5.85 seconds) round either way by the order they are added in. About 1 random sum of 3 in 360 does. The
  test now reads both.

- After the beginner reader's fixes, 35c38d57: `standard` passes whole (11,437 passed, 5 skipped), and the
  [byte check](../../byte-check/49bab3cc-35c38d57.md) against 49bab3cc finds 20 of 2,962 files that differ, the
  difference shown for each one of those fixes' wording. This run is the whole suite's second.

### Rows for the one-function table

| Task | The one function |
|---|---|
| The level of the other Factors at which a Factor's effect is read, in words | `designs.read_at_text` (0.5's 89) |
