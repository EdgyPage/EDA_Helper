# 30: the personas read 0.6's Reports

Thirty-five readers read round 10, and fifteen more read again the pages that were mended (rounds 11 to 13). Each was the
`report-reader` agent on Haiku: one persona, on one Report, in one view.

- **Round 10**: 275 of 290 answers right, 1 wrong and 14 not found.
- **On the 199 answers whose question 0.5 also asked**: 184 right, against 188 and 179 in 0.5's two rounds. So the old
  parts read about as well as before.
- **On the 91 answers to a question that is new or reworded**: all 91 right. They ask about every part that 0.6 added.
- **12 of the 15 misses are the operations manager's,** who has five minutes, on the two Reports with the longest pages. It is
  the same reader and the same pages as in 0.5.

## How few readers a rate rests on

Each operations manager's or director's answer is **one reader**. A question put to the analyst has three, one a view. The
readers are a small model that plays a person, on one example Study and one made-up bakery. Read a rate as a place to
look, not as a measure of people. All 91 right doesn't show that the new parts are clear to everyone: the bakery's Reports
are short, and each question names the thing to look for.

## What was read

The example Study's Reports at the default settings, as 0.5's round 8 made them, and the forecast's for the first time. The
example doesn't show several datasets in explore, a model with poor chances, an effect that depends on another column, or
a graph that the data contradict. `tests/toolbox/bakery_runs.py` adds a small bakery with those: 1,200 deliveries and 5,000
batches. Its explore models have no Replay script, since its data skip prepare, so the questions on scripts are asked of the
example.

## By persona

| Persona | Readers | 0.5's round 8, same questions | 0.5's round 9, same | Round 10, same | Round 10, every question |
|---|---|---|---|---|---|
| Operations manager | 7 | 31 of 37 | 22 of 37 | 25 of 37 | 38 of 50 |
| Logistics director | 7 | 39 of 42 | 39 of 42 | 40 of 42 | 55 of 57 |
| Analyst | 21 | 118 of 120 | 118 of 120 | 119 of 120 | 182 of 183 |
| All | 35 | 188 of 199 | 179 of 199 | 184 of 199 | 275 of 290 |

## By Report

| Report | Operations manager | Logistics director | Analyst |
|---|---|---|---|
| Describe | 7 of 11 | 9 of 10 | 32 of 33 |
| Effects, staffing | 9 of 9 | 14 of 14 | 36 of 36 |
| Effects, the bakery's oven | 4 of 4 | 4 of 4 | 18 of 18 |
| Experiment | 4 of 4 | 4 of 4 | 12 of 12 |
| Explore, orders | 6 of 14 | 15 of 16 | 54 of 54 |
| Explore, the bakery's refunds | 5 of 5 | 5 of 5 | 18 of 18 |
| Forecast | 3 of 3 | 4 of 4 | 12 of 12 |

## Round 10's 15 misses

| Question | Cause | Why |
|---|---|---|
| Eight on explore: `ops-priority-value`, `ops-late-site`, `ops-high-median`, `ops-models-ruled-out`, `ops-fewer-columns-model`, `ops-late-coverage-warning`, `ops-harbour-typical-miss`, `ops-across-harbour-smallest` | Reader, and the pages' length | It stopped after five page files and never opened Model selection (about 44,000 words). `ops-priority-value` was on the overview, as "High less Low: 96.48" |
| `ops-supplier-inside-other` | Reader | Named the file that holds the answer and didn't open it, as in both of 0.5's rounds |
| `ops-site-most-late` | Reader | Said that no page gives it, which is the answer, but wrote "not found" and not "no" |
| `ops-worst-late-week` | Reader, and the page's length | Late's chart is far down a page of about 37,000 words |
| `ops-across-site-most-late` | Reader | Opened explore's overview alone |
| `director-across-late-share-set-aside` | Reader | Read the first part of explore's Confirmation page, not late's |
| `director-harbour-cause` | Reader | Never reached the Leads |
| `analyst-missing-patterns-cover` | Question | Found 421 of 422, which is right, and said "Not confirmed" where the key is "no". Asked more plainly since, and answered right |

## What was mended

Before the reading, two faults seen while the answers were worked out:

| Where | Before | After |
|---|---|---|
| Effects, "Where an effect depends on another column" | The heading alone, where the graph gives no pair to try | It says that no pair was tried, and why |
| Explore, "What each Node adds", for a value that has only a date | "clean-checks-1 0 hours before it" | "clean-checks-1 was typically dated the day of the outcome, with no hour to say how long before it" |

After it, from the readers' comments and round 11's misses. No answer in round 10 was wrong because of a page, so most of these
come from comments on questions that were answered right:

| Where | Before | After | Read again |
|---|---|---|---|
| Explore, coverage on Confirmation, for a skewed Target | Nine models with the same 90.8%, and no word on why. A reader took it for one value copied down the table. It isn't an error: they share one interval | A sentence says so, and that it doesn't show which model is better | Right in 3 of 4. The miss never reached the page |
| Explore, the search's winner beside the plain fit | "0.4845 higher ... (−1.316 to 0.4517)", a size outside its own interval | "from 1.316 higher to 0.4517 lower" | By the director, with no comment on it |
| Explore, the fold on coverage by Segment | "6 of 54 rows carry a warning" | "... (site = harbour and site = west)" | Not reached by the one persona who is asked |
| Explore, the table of what each Node adds | "changes_predictions is no where every ..." Four readers called it garbled | "says "no" where the Node changed no Validation row's prediction" | No one called it garbled since. One floor reader still asked what it is for |
| How this run decided, how a dataset was read | "rows dated the cutoff's own day where either has no hour, since the order can't be told", before the cutoff was named | The cutoff first, then which rows are read, and that a same-day row may have come after it | No comment on it since |
| Overview, the Replay script | Nothing on what a match shows | A match doesn't show that the run's choices were good ones | Written after round 11, where 1 of 2 missed it. Then right in 2 of 2 |
| Overview and the predicting script | No page named the column that marks a row not to trust | `outside_training`, and what it means | Written after round 11, where both missed it. Then right in 2 of 2 |
| Forecast, Confirmation | A graph of the Validation weeks' misses under the Confirmation number, with only its caption to say so | A sentence above it says so | 8 of 8, with no comment on it |
| Experiment, the design and the checks | 50,183 rows read, a table that adds up to 49,765, and "No row was left out" | "418 of the 50,183 rows are in no combination, since they have no value of channel or priority" | Missed when only the design's page said it, then right once the checks' page did too |

Rounds 11 to 13 had 83 of 103, 43 of 43 and 22 of 30 answers right. They aren't rates to compare: only some readers were asked, and
most of their 28 misses are on explore's longest pages. In two readings of the same Report by the same persona, the analyst had
18 of 18 in round 10, 14 and 15 of 19 in round 11, and 19 of 19 in round 12. That is how much one reader differs from the next.

`director-shortest-list-tried` was missed in rounds 11 and 13, and right in round 10. Its reader took the "smallest list" for the
shortest one tried, as in 0.5's round 8, though the page says that the two differ.

## For the user to decide

Changes to what a Report shows. None is made. The first four are new.

1. **The overview's top.** The warnings on the chosen models, the claims checked and the scripts sit in the fold "About this run", above the
   findings. A model whose chances aren't to be read as chances is a finding with no warning beside it. Put each warning with
   its finding, and give the fold a link of its own.
2. **Links inside a page.** Several headings can't be linked to: "What each Node adds in turn", "Where an effect depends on another
   column", the questions about a graph. Three of explore's tables share one id. Many readers asked for this.
3. **The question about a missing arrow.** Say which way the arrow would run, from the two Nodes' times. Three readers asked.
4. **Forecast's overview.** The warning that STL was left out is the same under every site. Say it once.
5. **Page length,** as in 0.5: Model selection, Process performance, Segments and Confirmation. It is behind 9 of round 10's 15 misses.
6. **0.5's list still stands** for the rest: each whole site's scores under a Segment graph, each site's late share in describe, a
   group's planned rows in the experiment, the penalty of describe's adjusted graph, and the E-value on the rows set aside.

## By question

"New" is a question that 0.5 didn't ask, and "reworded" one whose model is no longer fitted. A right answer can differ from 0.5's, since
0.6's search changed some results. The last column adds up rounds 11 to 13, where only some readers were asked.

| Question | 0.5, round 8 | 0.5, round 9 | 0.6, round 10 | 0.6, read again |
|---|---|---|---|---|
| **Describe, operations manager** | | | | |
| `ops-late-orders` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-busiest-site` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-busiest-channel` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-blank-field` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-late-share-base` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-late-share-low` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-switch-south-share-high` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-supplier-inside-other` | 0 of 1 | 0 of 1 | 0 of 1 | - |
| `ops-site-most-late` | 1 of 1 | 0 of 1 | 0 of 1 | - |
| `ops-worst-late-week` | 0 of 1 | 1 of 1 | 0 of 1 | - |
| `ops-across-site-most-late` | 0 of 1 | 0 of 1 | 0 of 1 | - |
| **Describe, logistics director** | | | | |
| `director-groups` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-dates-cause` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-drift` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-groups-rows` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-switch-unusual-left-out` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-next-run` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-unusual-count` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-fund-late-entry-fix` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-late-share-vs-centre` | 1 of 1 | 0 of 1 | 1 of 1 | - |
| `director-across-late-share-set-aside` | 0 of 1 | 0 of 1 | 0 of 1 | - |
| **Describe, analyst** | | | | |
| `analyst-pearson` | 3 of 3 | 3 of 3 | 3 of 3 | 1 of 1 |
| `analyst-kmeans-seed` | 3 of 3 | 3 of 3 | 3 of 3 | 1 of 1 |
| `analyst-missing-together` | 3 of 3 | 3 of 3 | 3 of 3 | 1 of 1 |
| `analyst-missing-patterns-cover` | 2 of 3 | 2 of 3 | 2 of 3 | 1 of 1 |
| `analyst-switch-brief-dates` | 3 of 3 | 3 of 3 | 3 of 3 | 1 of 1 |
| `analyst-next-target` | 3 of 3 | 3 of 3 | 3 of 3 | 1 of 1 |
| `analyst-unusual-late-false` | 3 of 3 | 3 of 3 | 3 of 3 | 1 of 1 |
| `analyst-graphical-penalty` | 3 of 3 | 3 of 3 | 3 of 3 | 1 of 1 |
| `analyst-cold-distance-vif` | 3 of 3 | 3 of 3 | 3 of 3 | 1 of 1 |
| `analyst-strongest-pair` | 3 of 3 | 3 of 3 | 3 of 3 | 1 of 1 |
| `analyst-across-items-order-value` | 3 of 3 | 3 of 3 | 3 of 3 | 1 of 1 |
| **Effects, the bakery's oven, operations manager** | | | | |
| `ops-which-grade` | new | new | 1 of 1 | - |
| `ops-grade-a-change` | new | new | 1 of 1 | - |
| `ops-one-figure` | new | new | 1 of 1 | - |
| `ops-switch-change-low` | new | new | 1 of 1 | - |
| **Effects, the bakery's oven, logistics director** | | | | |
| `director-graph-contradicted` | new | new | 1 of 1 | - |
| `director-which-estimate` | new | new | 1 of 1 | - |
| `director-answer-matters` | new | new | 1 of 1 | - |
| `director-switch-grade-difference` | new | new | 1 of 1 | - |
| **Effects, the bakery's oven, analyst** | | | | |
| `analyst-question-column` | new | new | 3 of 3 | - |
| `analyst-graph-changed` | new | new | 3 of 3 | - |
| `analyst-could-be-missed` | new | new | 3 of 3 | - |
| `analyst-why-not-wrap` | new | new | 3 of 3 | - |
| `analyst-script-covers` | new | new | 3 of 3 | - |
| `analyst-switch-brief-question` | new | new | 3 of 3 | - |
| **Effects, staffing, operations manager** | | | | |
| `ops-staff-late` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-site-estimate` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-late-held` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-switch-late-interval` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-late-set-aside` | 1 of 1 | 0 of 1 | 1 of 1 | - |
| `ops-harbour-staffing` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-earlier-report-warning` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-cold-north-late` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-add-staff-harbour` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| **Effects, staffing, logistics director** | | | | |
| `director-value-held` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-staff-value` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-graph-caveat` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-what-if` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-switch-rows-left-out` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-value-set-aside` | 1 of 1 | 0 of 1 | 1 of 1 | - |
| `director-value-check-units` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-graph-complete` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-exposure-run` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-interval-sensitivity` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-set-aside-robustness` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-value-shrink` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-late-business-case` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-across-order-value-driver` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| **Effects, staffing, analyst** | | | | |
| `analyst-evalue` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-late-units` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-no-estimate` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-switch-brief-claim` | 2 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-value-difference-low` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-next-graph` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-late-ratio` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-site-node` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-open-decision` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-set-aside-late-evalue` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-late-rows-left-out` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| `analyst-across-set-aside-rows` | 3 of 3 | 3 of 3 | 3 of 3 | - |
| **Experiment, operations manager** | | | | |
| `ops-switch-priority-rows` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-channel-highest-mean` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-check-before-acting` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `ops-high-against-medium` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| **Experiment, logistics director** | | | | |
| `director-larger-than-planned` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-assignment-shown` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-checked-set-aside` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| `director-switch-rows-left-out` | 1 of 1 | 1 of 1 | 1 of 1 | - |
| **Experiment, analyst** | | | | |
| `analyst-switch-brief-warning` | 3 of 3 | 3 of 3 | 3 of 3 | 2 of 2 |
| `analyst-store-against-web-low` | 3 of 3 | 3 of 3 | 3 of 3 | 2 of 2 |
| `analyst-channel-by-priority` | 3 of 3 | 3 of 3 | 3 of 3 | 2 of 2 |
| `analyst-largest-group-rows` | 3 of 3 | 3 of 3 | 3 of 3 | 2 of 2 |
| `analyst-rows-in-no-group` | new | new | not asked | 1 of 2 |
| **Explore, orders, operations manager** | | | | |
| `ops-priority-value` | 1 of 1 | 0 of 1 | 0 of 1 | 2 of 2 |
| `ops-late-site` | 0 of 1 | 0 of 1 | 0 of 1 | 0 of 2 |
| `ops-value-site` | 1 of 1 | 0 of 1 | 1 of 1 | 2 of 2 |
| `ops-high-median` | 1 of 1 | 0 of 1 | 0 of 1 | 1 of 2 |
| `ops-switch-harbour-rows` | 1 of 1 | 0 of 1 | 1 of 1 | 2 of 2 |
| `ops-interaction-lead-site` | 1 of 1 | 0 of 1 | 1 of 1 | 2 of 2 |
| `ops-models-ruled-out` | 1 of 1 | 0 of 1 | 0 of 1 | 0 of 2 |
| `ops-fewer-columns-model` | 1 of 1 | 0 of 1 | 0 of 1 | 1 of 2 |
| `ops-late-coverage-warning` | 0 of 1 | 0 of 1 | 0 of 1 | 0 of 2 |
| `ops-why-no-supplier` | new | new | 1 of 1 | 1 of 2 |
| `ops-harbour-typical-miss` | 0 of 1 | 0 of 1 | 0 of 1 | 0 of 2 |
| `ops-late-auc-new-orders` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `ops-miss-vs-priority-gap` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `ops-across-harbour-smallest` | 1 of 1 | 0 of 1 | 0 of 1 | 0 of 2 |
| **Explore, orders, logistics director** | | | | |
| `director-priority` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-gap` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-winner-held` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-first-on-confirmation` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-late-model-held` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-late-auc-low` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-switch-large-miss` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-shorter-list-sure` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-shortest-list-tried` | 0 of 1 | 1 of 1 | 1 of 1 | 0 of 2 |
| `director-lead-warning` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-time-estimate` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-why-distance-pruned` | new | new | 1 of 1 | 2 of 2 |
| `director-scripts-run` | new | new | 1 of 1 | 2 of 2 |
| `director-claims-checked` | 1 of 1 | 1 of 1 | 1 of 1 | 2 of 2 |
| `director-cold-set-aside-miss` | 1 of 1 | 1 of 1 | 1 of 1 | 1 of 2 |
| `director-harbour-cause` | 0 of 1 | 1 of 1 | 0 of 1 | 0 of 2 |
| **Explore, orders, analyst** | | | | |
| `analyst-eda-rows` | 3 of 3 | 3 of 3 | 3 of 3 | 4 of 4 |
| `analyst-omega` | 3 of 3 | 3 of 3 | 3 of 3 | 4 of 4 |
| `analyst-confirmation-miss` | reworded | reworded | 3 of 3 | 4 of 4 |
| `analyst-late-winner` | 3 of 3 | 3 of 3 | 3 of 3 | 4 of 4 |
| `analyst-collinearity-threshold` | 3 of 3 | 3 of 3 | 3 of 3 | 4 of 4 |
| `analyst-late-calibration` | 3 of 3 | 3 of 3 | 3 of 3 | 4 of 4 |
| `analyst-validation-miss` | reworded | reworded | 3 of 3 | 4 of 4 |
| `analyst-switch-brief-south` | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 4 |
| `analyst-smallest-list-cost` | 3 of 3 | 3 of 3 | 3 of 3 | 4 of 4 |
| `analyst-pin-key` | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 4 |
| `analyst-late-list-not-kept` | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 4 |
| `analyst-fit-minutes` | 3 of 3 | 3 of 3 | 3 of 3 | 4 of 4 |
| `analyst-ols-straightened` | new | new | 3 of 3 | 3 of 4 |
| `analyst-script-choices` | new | new | 3 of 3 | 3 of 4 |
| `analyst-new-row-warning` | new | new | 3 of 3 | 2 of 4 |
| `analyst-tie-resample-share` | 3 of 3 | 3 of 3 | 3 of 3 | 4 of 4 |
| `analyst-harbour-set-coverage` | 3 of 3 | 2 of 3 | 3 of 3 | 3 of 4 |
| `analyst-late-model-default-cut` | 3 of 3 | 3 of 3 | 3 of 3 | 4 of 4 |
| `analyst-same-coverage` | new | new | not asked | 3 of 4 |
| **Explore, the bakery's refunds, operations manager** | | | | |
| `ops-heat-source` | new | new | 1 of 1 | 1 of 1 |
| `ops-check-in-time` | new | new | 1 of 1 | 1 of 1 |
| `ops-late-chance` | new | new | 1 of 1 | 1 of 1 |
| `ops-why-no-oven-age` | new | new | 1 of 1 | 1 of 1 |
| `ops-switch-bake-gain` | new | new | 1 of 1 | 1 of 1 |
| **Explore, the bakery's refunds, logistics director** | | | | |
| `director-why-no-credit-note` | new | new | 1 of 1 | - |
| `director-mix-adds` | new | new | 1 of 1 | - |
| `director-gain-as-cause` | new | new | 1 of 1 | - |
| `director-why-ols-picked` | new | new | 1 of 1 | - |
| `director-switch-miss-high` | new | new | 1 of 1 | - |
| **Explore, the bakery's refunds, analyst** | | | | |
| `analyst-who-left-out` | new | new | 3 of 3 | 1 of 1 |
| `analyst-line-rows` | new | new | 3 of 3 | 1 of 1 |
| `analyst-same-day-checks` | new | new | 3 of 3 | 1 of 1 |
| `analyst-node-order` | new | new | 3 of 3 | 1 of 1 |
| `analyst-pruned-reason` | new | new | 3 of 3 | 1 of 1 |
| `analyst-switch-brief-chances` | new | new | 3 of 3 | 1 of 1 |
| **Forecast, operations manager** | | | | |
| `ops-south-low` | new | new | 1 of 1 | - |
| `ops-why-no-stl` | new | new | 1 of 1 | - |
| `ops-switch-west-high` | new | new | 1 of 1 | - |
| **Forecast, logistics director** | | | | |
| `director-weeks-behind` | new | new | 1 of 1 | - |
| `director-interval-settled` | new | new | 1 of 1 | - |
| `director-west-inside` | new | new | 1 of 1 | - |
| `director-switch-south-ets` | new | new | 1 of 1 | - |
| **Forecast, analyst** | | | | |
| `analyst-south-confirmation-mae` | new | new | 3 of 3 | 2 of 2 |
| `analyst-east-method` | new | new | 3 of 3 | 2 of 2 |
| `analyst-why-naive` | new | new | 3 of 3 | 2 of 2 |
| `analyst-switch-brief-weeks` | new | new | 3 of 3 | 2 of 2 |
