# 35: Forecast, periods and describe get Replay scripts

Type: task
Status: resolved
Blocked by: 34

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

The rest of the published numbers, on the same parts.

- **Forecast:** the chosen model, its accuracy on the held-out dates, and the forecast with its intervals. As a
  predicting script, it also forecasts on from newer data.
- **Periods:** each Period set's edges and the tests between Periods.
- **Describe:** the Headlines' and tables' numbers, by section. One script a Report, not one a table.
- **Prepare** publishes the cleaning, which every other script already replays.
- What a script can't cover is named in it.

## Files

24's modules and functions, `steps_forecast.py`, `steps_periods.py`, `steps_describe.py`, their Reports, tests, the
guide, `CHANGES.md`.

## Done when

- Tests run each script without `eda_helper` on the example Study: every number covered matches.
- The same on synthetic Studies that vary what 25's do.

## Comments

- 2026-12-25, maintainer. A script is two files, a short one to read and its functions beside it:
  [D30](../decisions.md#d30---a-replay-script-is-two-files).
- 2026-12-26, from 44, by the maintainer's answer. **The run log waits for this ticket's choices.** Today the logs of describe, periods and forecast hold
  Proposals, answers, changed columns, Cleaning scripts and the opening of Confirmation, and not the
  choices inside their steps, such as the distributions fitted, the Periods kept or the forecasting method kept.
  Record each with `run_log.record_action(result.log_rows, "<action>", ...)` in the step that makes it, with a new action in
  `run_log/actions.py` where none fits. A script's recipe is then made from those rows. Take what is logged out of `_NOT_LOGGED`
  there, which the packet's README prints, and out of **Run log** in `CONTEXT.md` and "A log of decisions" in `CHANGES.md`.

- 2026-12-26, maintainer. **Built in two parts, each through every phase,** as 34 is.
  - **Part 1, the log, is the build now under way.** 34's part 1 is the pattern: `steps_effects_run_log.py`, its tests, and its answers to the
    beginner reader in 34's Comments, which hold here too.
    - **Forecast:** the series and its dates, what was held out, each method tried with its score, the one kept and by what rule, the
      interval's way, and what was refused or warned of.
    - **Periods:** the changes looked for and by which test, the Periods kept or merged with the rule, the Leads offered and left out, and
      the Period column's Proposal.
    - **Describe:** the columns and the sample read, each distribution fitted with the one kept, the tests and associations run with their
      corrections, the Headlines chosen and by what rule, and what was left out.
    - Where a step tries many of one kind, one row holds the choice and names the table that holds the tries. A row holds what a script
      needs to do the same again, and `by` follows the rule in the docstring of `run_log/actions.py`.
    - The packet's `README.md`, the glossary, 45's page and `copilot/29-what-a-log-holds.md` say what these logs now hold. You may edit
      `copilot/29`. If it passes 9,000 characters, split it by Workflow: teaching is never cut to fit.
    - **Then say in the Comments, as a table, which published numbers of each Workflow a script can cover from the log,** which it can't
      and why. That is part 2's plan.
    - No number, Report sentence or Artifact of the three changes but for the page of the log. If reading a step shows a fault in a
      published number, as 34 did, say so in the Comments with a small Study that shows it, and don't mend it unasked.
  - **Part 1 finishes with the Status still `open`.** Part 2, the scripts, waits for 27 and 34.
- Keep out of `replay_*.py` and `predict_*.py`, where 25 and 26 are at work, and make edits to `run_log/actions.py` additions only.
- 2026-12-26. **Tests phase, part 1.** `test_forecast_run_log.py`, `test_periods_run_log.py` and `test_describe_run_log.py` (new, with `run_log_checks.py`, what every log is held to)
  test the seam `packet/run-log.csv` and `StepResult.log_rows`, held to the Artifacts the same steps publish; each docstring names the actions and parameters it sets.
  `test_run_log.py` (the README's words) and `test_copilot_run_log_file.py` (`copilot/29` or the files it is split into, `CONTEXT.md`, `CHANGES.md`, a dev and a held-out task for each of the three) no longer
  count any Workflow among those that don't log their steps.
  - For the builder: `log._WHICH_CHOICE` and the page's `report_decided._TOLD_APART_BY` can't yet tell apart two series, searches, kinds of test, changes between Periods (a category has one for each level, told by `measure`) or Headline pairs. Tests hold both.
  - `report_decided` reads a parameter named `groups` as the two groups of a dependence, so the rows of alike rows and of days are `group_rows` and `day_groups`.
  - A forecast's measure stands in the log's `target`. `forecasting.Forecast` doesn't yet give the shape, the Fourier pairs, the pattern's p-value or the intervals' multiples that a row needs.
  - The Report chooses describe's Headlines (`report_describe_relationships.leading_pairs`), after the step has run: the rule must move where the step can read it, with the Report's findings as they are.
  - No test asks for rows of describe's missing values, levels or quantiles, nor of each distance or band of periods: they are counts and not choices, and the README should name what isn't logged.
  - Outside Files: `tests/repo/test_copilot_run_log_file.py`, as part 1's entry asks. The three new files need their time measured for CI's shards once they pass.
- 2026-12-26. **Implement phase, part 1.** describe's rows are written by `steps_describe_run_log.py` and periods' by `steps_periods_run_log.py` (both new, as effects' are), and forecast's by
  `steps_forecast.py`; each action and parameter is in `run_log/actions.py`, where `_NOT_LOGGED` and the text for Workflows that log only part are gone, since none does. Choices the ticket left open:
  - The rule for describe's Headline pairs moved from the Report to `steps_describe._headline_pairs`, which both read. A pair is `headline_left_out` only where it is stronger than one that leads, or where none leads.
  - `Forecast.choice` holds what the row needs of the method; it is None for a forecast the Report reads back. `refits_failed` says where the published forecast rests on an earlier fit.
  - `row_groups_found` has a row with no group where too few rows are complete. A column too short to chart, and a dataset with no Grouping column to find Leads by, have none.
  - `copilot/29` is split: `30-more-on-what-a-log-holds.md` holds forecast, periods and describe, with 6 tasks and 2 routing tasks. `00` and `24` were at 9,000 characters, so their bullets are on one line each and a few words of `00` are tighter; no rule is cut.
  - Outside Files, each needed by the above: `forecasting.py`, `leads.py` (`is_measurably_worse` is public, for a group's reason), `steps_explore.py` (`add_unusual_row_findings` returns what it found), `run_log/log.py` (`_WHICH_CHOICE`),
    `report_decided.py` (the details), `tools/toolbox_registry.py`, `tools/test_registry.py`, `CONTEXT.md`, `copilot/`, `tools/copilot_tasks/`, `docs/copilot-eval.md` (counts), `tests/repo/test_copilot_content_complete.py` (it counts up to thirty-one files), `tests/file_seconds.json` (the three new files' times).
- **Two faults in describe's published numbers, found by reading its steps and not mended.**
  - *The stratum weight is described as if it were a column of the data.* Where the Split drew strata unevenly, the Clean dataset has `split_stratum_weight`. `distributions`, `associations`, `collinearity`, `row_groups` and `weekly_charts` read it; only `unusual_rows_and_drift` leaves it out.
    A small Study: 600 rows, `size` about 20 at north and 10 at south, `cost` unrelated, weight 0.5 at north and 1.5 at south. Without the weight, site's VIF is 23.8 and the strongest pair is size and site. With it, site's VIF is infinite, and the strongest pair, so the first Headline, is size and `split_stratum_weight` (Pearson r -0.979).
  - *A perfect association never leads.* Two categories that name the same places have a bias-corrected Cramér's V of 1.0000000000000002 with an interval of 1.0000000000000002 to 1.0, so rounding leaves the estimate outside its interval and the Report doesn't lead with the pair. `site` and `area` of `test_describe_run_log.py`'s orders show it; the row's reason names rounding as a cause.
- **What a script can cover from the log, part 2's plan.** "Yes" means the log holds the choices and the published value to check against.

  | Published | From the log | Why |
  |---|---|---|
  | forecast: the kept method's weeks ahead and its intervals | Yes, the first week checked | `series_built`, and `shape`, `fourier_pairs` and `interval_multiples`; the later weeks are made again with no value to check against. Not where `refits_failed` isn't empty, unless the script repeats the earlier fit |
  | forecast: its score on the Confirmation weeks, and the weeks inside each interval | Yes | `forecast_scored` |
  | forecast: each method's Validation score | Yes for the kept one | a method not kept has its score logged and not its shape, so the search by AIC would have to be copied |
  | forecast: the test for a pattern | Yes | `pattern_p_value`; the test itself is copied |
  | forecast: each week's value | Made again, not checked | only the dates and counts of the parts are logged |
  | periods: where each Period begins, and a Period column | Yes | `first_steps`, `first_weeks` and `day_groups`; the script labels the dates and doesn't search again |
  | periods: each change between Periods, with its interval | Yes | `period_change_measured`; `interval_method` gives the blocks, resamples and seed in words, which part 2 may want as numbers |
  | periods: how clear the Periods are | Yes | `share_removed`, once the distances are copied |
  | periods: the tests' p-values | Partly | the seed, shuffles and block length are logged, but the timeline's test re-runs the whole search 199 times, which would have to be copied |
  | periods: the control charts | Made again, not checked | the row names the chart and not its limits |
  | periods: the Leads | No | they rest on six models whose fits aren't logged |
  | describe: each distribution kept, its parameters, AIC and skew | Yes | `distribution_chosen` |
  | describe: each Headline pair with its interval | Yes | `headline_chosen`, with `interval_rows` and `seed` of `pairs_ranked` |
  | describe: the other pairs | Made again, not checked | only their count is logged |
  | describe: capability | Yes | `capability_read` holds every reading |
  | describe: the clusters that overlap | Yes, once the grouping is copied | the VIFs themselves aren't logged |
  | describe: the adjusted graph, groups of rows, unusual rows | Partly | the penalty and the counts are logged, not each link, median or row |
  | describe: quantiles, levels, missing values, drift, weekly charts, top terms | No value to check | no row holds their numbers, and a term is a word of the data |

- Fix phase: `test_copilot_run_log_file.py`'s two tests of the rows a file teaches had one body
  once both read every file 29 is split into, which `test_no_copied_tests.py` refuses. They are
  one parametrized test now, with every case of both.

- **Review fixes, part 1.** Every finding is fixed but the ones answered here.
  - `drift_compared` now holds `confidence`, its meaning names PSI and adversarial validation, and its test asks for the seed and the level.
  - `steps_describe_run_log.log_chart` owns the `column_charted` row and its I-MR sentence, which now says "many weeks" in both logs;
    periods' `log_search_chart` only adds why the chart suits the column's type.
  - `log_test` still looks up by `kind` the name its Artifact gives to "kept": the three Artifacts are published under three names, and no Artifact changes here. Its two `if`s on `kind` are gone.
  - `run_log/actions.py` isn't additions only. With `_NOT_LOGGED` empty, `_HELD_BY_OTHERS` and the `strong` parameter had no reader left, and `warning_given` needs `may_fill` for what only a
    forecast's warnings hold. Whoever merges this with 25 and 26 checks that file by hand.

- 2026-12-26. **Wording phase, part 1.** The beginner reader's report is [reports/35-beginner-reader.md](../reports/35-beginner-reader.md), verbatim but for its
  absolute path, written as `<user folder>`.
  - Fixed in the dictionary and the README: stops 1, 4 to 6, 9, 13 to 15, 19, 21, 22 and 27, and why a change's p-values are empty (part of 17).
  - Fixed in a row's reason: 3 (such a pair "isn't led with", rather than "states no finding"), 7 (the penalty's value) and 12, with task T3003's copy of it.
  - Fixed in `copilot/30`: 1, 9 to 11, 15 and 19, "Headline pair" for the pair (2), and an interval's confidence level. In `copilot/28`: 29.
  - Fixed elsewhere: 8 (`report_decided.py` names the chart in words), 25 (`CHANGES.md` lists the logs by Workflow), and 2 in `CONTEXT.md`.
  - Left: 16, 20, 23 and 24 quote sentences the Report or its tables publish, which part 1 doesn't change. 17's repeated label is the published one. 18's search name
    tells two searches apart. 26 and 28 are the glossary's and the Copilot files' own forms.
  - Left for the user, since each changes what a sentence claims: the report's list of sentences that claim too much, but for the two of `copilot/30` fixed above
    ("the rows are one Period", and the interval's level).

- 2026-12-26. **Finish phase, part 1.** The suite passed and every review finding is fixed or answered above. The Status stays `open`, as the
  maintainer's entry on the two parts asks: part 2, the scripts, waits for 27 and 34.

- 2026-12-27. **Part 1's faults and wording mended, by the maintainer's answers.** The Status stays `open` for part 2.
  - **The Split's own columns are no data.** `clean_dataset.SPLIT_COLUMNS` names `part`, `split_left_out` and `split_stratum_weight`, and `data_columns_of` leaves
    all three out: the one rule. The small Study (600 rows, `size` about 20 at north and 10 at south, `cost` unrelated, weight 0.5 and 1.5), before and after:

    | | 0.5 and before | now |
    |---|---|---|
    | first pair | `size` and `split_stratum_weight`, Pearson r -0.979 | `size` and `site`, bias-corrected eta 0.979 |
    | `site`'s VIF | infinite | 23.8 |
    | `size`'s VIF | 23.8 | 23.8 |
    | columns with a VIF | 4 | 3 |

    The example Study's Clean dataset holds the weight too, so describe's numbers on it change: it now describes 23 columns, not 24.

    | Where | Verdict |
    |---|---|
    | describe: distributions, missing values, pairs, overlap, groups of rows, weekly charts, count of columns, log | Read the weight as data. Mended |
    | describe: adjusted graph, unusual rows, drift | Left it out by a rule of its own. Now by the shared one |
    | Run summary: a dataset's columns, "except the Split's" | Counted the mark and the weight. Mended, for every Workflow |
    | forecast: its first step's count of columns | Counted all three. Mended. Its series are of columns the Run file names |
    | explore: drift and unusual rows; the evidence for a link | Left all three out already. Now by the shared rule |
    | explore: distributions, collinearity, the test grid, screens | Read only the Target and the Predictors a person offers. Nothing to mend |
    | periods | Reads the Predictors, dates and Grouping columns the Run file names. Nothing to mend |
    | effects | Reads the columns a drawn Node attaches. Nothing to mend |
    | experiment: `c` in four steps' sizes, `len(columns)` | Mended by 34, on dev |
    | a column a person offers by name | Refused or warned of as before. A `capability:` request for the weight is now refused, as one for the mark was |

  - **A perfect association can lead.** `effect_sizes.bias_corrected_v_of` and epsilon squared are held to 0 to 1, and their bootstrap intervals hold the estimate. In
    `test_describe_run_log.py`'s orders, `site` and `area` were 1.0000000000000002 with an interval of 1.0000000000000002 to 1, and left out; they are now 1, 1 to 1, and first.
    Each other measure, on up to 60 synthetic Studies of 8 to 3,000 rows with a perfect or near-perfect pattern:

    | Measure | Verdict |
    |---|---|
    | Pearson r, Spearman rho, point-biserial r | In range and inside their intervals, each time |
    | correlation ratio eta, omega squared | The same, where the number varies within a level |
    | epsilon squared | Over 1 in 8 of 25, outside its interval in 15. Mended |
    | Mood's median V | Outside its interval in 8 of 27. Mended |
    | rank-biserial r | In range. A perfect one has no interval, as its guide entry says |
    | partial correlations (graph checks) | Already held to 1 |

    `steps_describe._headline_pairs` compares to within 1e-12, since over 200,000 rows the interval is made on a sample and rounds in its own way.
  - **Two faults found here and not mended, for the maintainer.**
    - *A number that never varies within a category's levels*, such as a site's code, has no eta: the guide says "eta would be 1 but no interval can be made". So that perfect pair is not
      measured and can't lead. Giving it 1 with an interval of 1 to 1 would also let a pair lead on very few rows.
    - *Eta's interval all but stops where the number is made from the category to within about 1 part in 10,000,000*: SciPy's noncentral F takes time in line with the ratio. A gap of 10
      with noise of 0.001 took 0.1 to 0.3 s, and with 0.000001 it hadn't finished in 12 s.
  - **Not of this ticket.** `test_report_forecast.py::test_each_topic_draws_its_essential_graph` fails at 7e5b6254 too: it asks the page of the log, which 44 added, for a figure.
  - **For the merge of `run_log/actions.py`,** what this ticket took out and what took its place:

    | Taken out | In its place |
    |---|---|
    | `_NOT_LOGGED`, three texts on what describe, periods and forecast don't log | `_HELD_BY_DESCRIBE`, `_HELD_BY_PERIODS` and `_HELD_BY_FORECAST`, each saying what is held and what isn't |
    | `_HELD_BY_OTHERS`, the README's text for a Workflow that logs only part | nothing: no Workflow is left that it is true of |
    | the parameter `strong` of `log_contents_text`, which made that text bold | nothing: `about_the_log` calls it with the Workflow alone |
    | `log_contents_text`'s four `if`s | the dict `_HELD_BY`, by Workflow |
    | `warning_given` with no `may_fill` | `may_fill` holds `series` |

    A trial merge with dev conflicts in one place: dev put `CUTOFF_RULE` right under `_NOT_LOGGED`. Keep `CUTOFF_RULE` and drop `_NOT_LOGGED`. dev's `link_used` and `column_read` aren't touched here.
    34 and 26 may still call `log_contents_text(..., strong=...)` or add to `_NOT_LOGGED`: neither exists after this.
  - **`copilot/28`, `29` and `30`, line by line against 1616af67.**

    | File | Verdict |
    |---|---|
    | 28, Objective | Had lost that file 29 explains an effects or an experiment run's rows. Put back, with what 30 explains |
    | 28, R10 | Only added to |
    | 29, R1 | The one line changed. Its "the log doesn't hold what their steps chose" is no longer true; what those logs still leave out is in 30's R1, R11 and R15 |
    | 30, R1, R11, R15 | Lacked three things the README says a log leaves out: the numbers fitted inside a method, the Leads' models and the adjusted graph's links. Added |

    They are 8,619, 8,655 and 8,458 characters, so none is split.
  - **Growth of the log's rows,** a `scaling` test each, timed in turn (`turns=20`, bound 2.5 times): describe 1.44 and 1.54 times, in two runs, for 40 to 80 columns (780 to 3,160 pairs, which share their rows),
    forecast 1.96 and 1.97 times for 8 to 16 series, periods 0.97 and 0.94 times for 104 to 208 weeks.
  - **Each sentence a reader sees that changed.**

    | Where | Before | After |
    |---|---|---|
    | describe, each of the strongest pairs, its finding and its log row | (nothing on how strong) | "It is strong: all of its interval is 0.5 or more from 0.", or "It is among the strongest found, though weak: all of its interval is within 0.3 of 0.", or "It is among the strongest found, and isn't shown to be strong: its interval comes within 0.5 of 0." Then, where so, "Its interval reaches 0, so the two may not go together at all." |
    | the same, for a perfect pair | left out of the first findings | "The two go together perfectly, which often means that one column is made from the other or says the same thing." |
    | describe, above the pairs | (no rule) | "A pair is called strong only where all of its interval is 0.5 or more from 0, and weak where all of it is within 0.3 of 0." |
    | describe, the pairs left out | "Among the pairs strong enough to lead" | "Among the pairs ranked high enough to lead" |
    | log, a pair left out for its interval | "however strong it is ... or where the measure is at its largest and the two differ by rounding" | "however large it is. That can happen where the interval is made on a sample of the rows and the estimate on all of them." |
    | forecast, the first week ahead | "... (80% interval)." | "... (80% interval). The interval rests on 4 Validation weeks, so it can be far off." The last words only under 20 weeks |
    | forecast, seasonal naive kept | "The weeks show no sign of a pattern to carry forward beyond their level (Ljung-Box and known inputs, p = 0.365)" | "The test for a pattern to carry forward beyond the weeks' level didn't show one (p = 0.365, by Ljung-Box's test of whether the weeks follow one another and, where they cover two years, a test of the year's shape). That doesn't show that there is none, but seasonal naive ... is kept" |
    | log, a forecast's score | the 80% count alone | adds "The 95% interval held 3 of them. With only 4 weeks, these counts can't show whether either interval holds its share." |
    | log, a weekly chart | "limits from the spread within weeks would be so narrow that many weeks fall outside them" | "Limits from the spread within weeks get narrower the more rows a week has. For minutes, they would leave 0 of its 60 weeks (0.0%) outside.", by the column's own count. So on that Study the old words were untrue: the other columns had 0 to 4 of 60 |
    | periods, a chart's caption | "weeks that differ from one another would fall outside them" | "... can fall outside them" |
    | periods, a Lead | "every model misses by more", with two errors | adds "By the model shown, 28.3% of its rows are missed by more than that overall error (95% interval 22.1% to 34.5%), against 10.0% of all rows. The largest of the models' adjusted p-values for that is 0.012." |
    | log, a group too small (stop 16) | "... under the floor of 100 rows, so it uses the model chosen best overall." | "... under the floor of 100 rows." |
    | log, a change between Periods (17) | the label, again on each row | "Period 2 is compared with the one before it, Period 1. Its label says which weeks the change was measured on, and so whether it was tested." |
    | page of the log, a Segment's search (18) | "for site = north, in the search ..., by site" | without "by site" |
    | dictionary, `left_out` of a forecast (23) | (nothing) | "The Report warns of each too, so a warning_given row says it again" |
    | `CONTEXT.md`, Run log (26) | one paragraph | a list by Workflow |

    Stop 28 stays: a rule of `copilot/30` opens with the action's name, which is what a pasted row shows. explore's Leads give no interval yet: their sentence is explore's own.
  - Routine edits outside Files: `test_steps_describe.py` (the columns it expects described), `test_forecasting.py`, `test_steps_periods.py`, the Copilot tasks and files 13 and 30 that quote the sentences,
    `docs/guide/ljung-box.md` with `guide.html`, `run_summary.py`, `suite_control_charts.py`, `effect_sizes.py`, `associations.py`, explore's three step files and `report_publish.py`
    (the shared rule for the Split's columns), and `segments.py` (the start of its sentence on the floors, now also the log's).

### Rows for the one-function table

| Task | The one function |
|---|---|
| The pairs describe leads with, and the stronger ones it leaves out | `steps_describe._headline_pairs` (0.6's 35) |
| A run log's row for a weekly control chart | `steps_describe_run_log.log_chart` (0.6's 35) |
| Whether the models miss a group measurably more than overall | `leads.is_measurably_worse` (0.6's 35) |
| A measure's weekly series with the levels merged into "Other" | `forecasting.weekly_series_and_merged_levels` (0.6's 35) |
| A Clean dataset's columns that hold the data | `clean_dataset.data_columns_of` (0.6's 35) |
| How strong a pair is, in words | `associations.strength_sentence_of` (0.6's 35) |

- 2026-12-27, maintainer. The cut-offs for a pair's words (0.5, 0.3) and for few weeks (20) are accepted. Of the two faults left: eta's
  interval that all but hung is mended in `effect_sizes.py`, by the normal limit of the noncentral F above a noncentrality of a
  million, and agrees with SciPy to 8 digits where both run. A number that never varies within a category's levels keeps no
  eta, as the guide says. `test_report_forecast.py`'s check of each Topic's graph passes over a Topic that says it draws none.
  34 has since mended `steps_experiment.py`'s four counts of the Split's own columns.

- 2026-12-27, maintainer. The [byte check](../../byte-check/1616af67-41741793.md) of part 1 finds 130 of 3,457 files different: the logs and their
  page, counts of columns, words, and describe without `split_stratum_weight`. Its 141 other pairs are the same; the overlap, the
  row groups and the condition indices read one column fewer. No forecast, Period or estimate moved.

- 2026-12-27, maintainer. **Part 2, the scripts, is the build now under way, and the last.** 34's part 2 is the pattern: read its Comments, above all its
  list of what 35 can reuse and has to add, then `replay_estimates.py`, `replay_experiment.py` and `made_estimates.py`.
  - One script a run for each of forecast, periods and describe, two files (D30) in `packet/replay`, from a recipe made from the log alone.
    The table in part 1's Comments of what a script can cover is the plan.
  - **Forecast:** the held-out scores of the method kept, the forecast and its intervals for each series; and the same script forecasts on from
    newer weeks in a file the person names, as 26's scripts take a new file, saying how many weeks came in and warning of a gap.
  - **Periods:** the kept Periods' edges, the tests between them and the Leads' figures. A search that would have to be copied whole is
    named as not covered.
  - **Describe:** the Headlines and the tables' numbers, by section: distributions and quantiles, missing values, the pairs with their
    corrections, overlap, row groups, drift and control charts. If the script would pass about 400 lines, it takes the sections it
    makes from a list at its top.
  - `column_read` and `constants_used` rows are logged in the three as 34 does in effects, by its functions. `steps_describe_run_log`
    has another function named `log_columns_read`: rename that one.
  - What a script doesn't cover it names beside what it does. A script that can't be made never stops the Report.
  - 20 made Studies for each Workflow that vary what 25's do, with few weeks, gaps in the weeks, constant columns and perfect pairs among
    them. A kept set goes in the nightly: check that each full walk still has a shard of its own (`test_run_tests.py`), and add a shard
    if it doesn't.
  - Costs are told as growth for twice the size.
  - Finish with the Status `resolved`.
- 26 is being finished beside this and 27 comes after it: leave `predict_*.py` and `report_publish.py`'s part on predicting scripts alone.
- 2026-12-27. **Tests phase, part 2.** `test_replay_workflows.py` (6 runs) and `test_replay_made_workflows.py` (`made_workflows.py`'s 60 made Studies, 20 for each Workflow, 19 of them kept for the nightly)
  test the seam `packet/replay/<forecast|periods|describe>.py`, run without the Toolbox, its `-result.json`, and the `column_read` and `constants_used` rows. `replayed_estimates.py` lists each number of the log a script compares, and `replayed_workflows.py` each table.
  - **A choice of the tests' for the builder:** the log holds few of the tables' numbers, so a script also writes each table it makes again to `<name>-tables` beside itself, compares it with the packet's own file, and names that file in `differences` where a cell differs. A packet with no such file is said to have none.
  - **Newer weeks:** `python replay/forecast.py <newer>.csv`, an argument in any place beside the Study's folder. It writes `forecast-from-newer-weeks.csv`. The kept method keeps its shape and is fitted again to every week.
  - A run with no number to make again (periods with too few weeks) has no script, and its README says why.
  - May be named as not covered: the timeline test's p-value, periods' control charts, the adjusted graph, adversarial validation, unusual rows and top terms. The Leads' figures are asked for, by the maintainer's entry, though part 1's table said no.
  - A numeric parameter the log gains fails until a list in `replayed_estimates.py` names it. `resamples`, `blocks`, `block_length` and `block_lengths` already are.
  - Constant columns: prepare leaves a column of one value out, so the Studies have one that nearly is, and a count of rows that never changes from week to week.
  - Renaming `steps_describe_run_log.log_columns_read` needs the import in `test_describe_run_log.py` changed with it.
  - Outside Files: `tools/test_registry.py` leaves the made Studies' file to the nightly. Both new test files need their time measured for CI's shards once they pass, and then the nightly's count of shards checked.
- 2026-12-27. **Implement phase, part 2.** `replay_workflows.py` makes each recipe from the log, as `replay_estimates.py` does; `replay_forecast.py`, `replay_periods.py` and `replay_describe.py` hold the steps, and
  `replay_tables.py` writes the tables and compares them. All 60 made Studies match, run once outside pytest, and the 19 kept ones in it. Choices the ticket left open:
  - A table that differs makes the verdict "doesn't match". A table the packet lacks is only said to be missing.
  - The timeline's Periods are given and its search isn't made again. The tests of recurring Periods and of day groups are, whole. The Leads' models are fitted again only where a Lead was offered.
  - Newer rows go through the run's own Cleaning script and what prepare made. Where several Raw data sources had one, the script says it can't tell which to use and forecasts nothing from them.
  - describe's script is about 200 lines, one step a section, so it lists no sections at its top.
  - A column of a Derived set, or one a script can't make, leaves the whole run with no script, and the reason is said.
  - The log gained `has_split_units` (`capability_read`), and `unit_key` and `seed` (`lead_offered`). `column_read` and `constants_used` no longer need a Target, since describe has none.
  - To be copied, `period_tests.py` imports names and not the module, tables of functions are copied as written, and a name two copied modules shared was changed in one: `_row_chunks` and `_terms_in`
    (`streamed_fits`), `MISSING_GROUP` (`segments`), `FITTED_ROWS` (`suite_distributions`), `FEWEST_PAIRED_ROWS` and `_values_by_code_of` (`associations`), `_groups_in` (`capability`). No number moves.
  - Outside Files, each needed by the above: `report_publish.py` (`rows.csv` gets `split_units` where describe read a capability, whose interval draws whole Units), `run_log/actions.py`,
    `steps_explore_run_log.py` (docstrings), `segments.py` (`measured_segment_tables_of`), `graph_menu.py`, `suite_tests.py`, `interactions.py`, `report_experiment.py` (`replay_recipe.script_parts`, now shared),
    `tools/toolbox_registry.py`, `CONTEXT.md`, `docs/main-readme.md`, `guide.html`, `tests/file_seconds.json`, and `.github/workflows/nightly.yml` (10 shards, since the made Studies took one from a full walk).
  - Expectations changed in other tests: `test_report_describe.py` (the new section), `test_period_tests.py`, `test_describe_run_log.py` and `test_costs.py` (renamed names). `replayed_estimates.py` names `column_read`'s
    `settings`, a number prepare was given, among those taken as given.
  - Growth of a script's time for twice the size, the best of 3 runs on one made Study each: describe 1.45 times (20,000 to 40,000 rows), periods 1.79 times (60 to 120 weeks, with no Lead). forecast has no
    fair figure: with twice the weeks the run kept another method, whose fit costs more or less.
- 2026-12-27. **Fix phase, part 2.** The functions of `steps_describe.py` and `steps_periods.py` a script copies are named with an underscore, since a steps file's public functions are its steps.
  Two more shared names were changed in one module: `_design_block` in `collinearity.py` (now `_complete_rows`) and `_counts_of` in `suite_models.py` (now `_part_counts_of`), both outside Files, since a script couldn't hold both.
  - Expectation changed: `test_any_steps_can_share_one_functions_file` put the steps of every Workflow but one in one file. A script is one Workflow's, so it now takes the shared steps with those of each Workflow in turn, all five. Names that only two Workflows' steps share, such as `_model_of`, may stay.
- 2026-12-27. **Review fixes, part 2.** Every finding of both reviewers is fixed, the smells too; none is declined.
  - The steps are named `measure_timeline`, `find_recurring`, `group_days` and `measure_capability`. The models that look for Leads are the table `replay_periods.LEADS_MODELS`, which a test holds to `suite_models`' rows:
    reading `MODEL_CODE` itself would copy every model into the script.
  - **Edges are compared.** The log's `first_weeks` are scores, one a Period, for a set seen in only two years and never tested too. A set of another count fails, since each score's name says "Period 2 of 3". `day_groups` are
    scores, one a day: the number of its group. Only groups that were tested have a step, since otherwise the days are one group. The timeline's edges stay given.
  - `replayed_estimates.py`, of the tests phase, is stricter for it: `first_weeks` and `day_groups` moved from the numbers taken as given to those compared.
  - A series with no newer value in a week the file has rows in is named with that week.
  - **The example Study:** `test_replay_small_example_workflows.py` runs the three on the small example, a tenth of the orders, as 34's test does, and all three match. describe's run draws every resample, since its script does.
  - **Growth of forecast's steps for twice the weeks** (200 to 400), the method and shape held, the best of 3 by processor time: ETS 1.30 times, ARIMA 1.02, seasonal naive 1.67. This replaces "no fair figure" above. It times
    `build_weekly_series` and `forecast_series` in one process, on a busy machine, not the reading of the data.
  - Outside Files: `forecasting.py` (`_week_values_of`, shared with newer weeks), `explore_walks.py` (the small example prepared without the walk cache), `suite_models.py` (one line was too long), `tools/test_registry.py` (the new test
    file is the nightly's), `nightly.yml` (11 shards), `file_seconds.json` and `guide.html`. The new file's time, 932 s, was measured on a busy machine, so CI's is likely less. `test_replay_workflows.py` has three more tests and wasn't measured again.

- 2026-12-27. **Wording phase, part 2.** The beginner reader's report is the second half of [reports/35-beginner-reader.md](../reports/35-beginner-reader.md), verbatim, after part 1's.
  - Fixed in the printout: stop 1 (the column of parts is 16 wide, in explore's scripts too), 2 (it says how many Periods the run didn't keep) and 11.
  - Fixed in a script's comments and opening: 2 to 7 and 12 to 17. 9 and 10 are said there and in the packet's README, 8, 12 and 15 in the README.
  - Fixed elsewhere: 5 and 20 in the guide (`guide.html` built again), 19 in `report_decided.py`, 21 in `docs/main-readme.md` and `CHANGES.md`, and 22's next step.
  - The line on "doesn't match" now reads "at least one of them differs by more" in every script.
  - Left: 9's and 10's printout, since a count of the rows left out and a last line that covers the newer weeks are new behaviour. 8's verdict is every script's.
  - Left for the user, since each changes what a sentence claims: 18, and the report's list of sentences that claim too much.
  - Routine edits outside Files: `report_decided.py`'s heading, `docs/main-readme.md` and `guide.html`.
- 2026-12-27. **Finish phase, part 2.** The suite passed and every review finding is fixed or answered above. The Status is `resolved`.

- 2026-12-27. **The maintainer's answers to part 2's reader are built.**
  - **A run that ended midweek (stop 9).** forecast's script makes that week again from the Study's rows and the newer ones where they make it whole, and forecasts on
    from it. Otherwise the week is left out, and named first, with the rows left out and the first week forecast. The file's newest week is treated the same, and its
    first one where the file starts midweek. A week left out with weeks after it is filled in from those on each side. If the Study can't be read at all, there is no
    forecast, and the last line says that the newer weeks weren't used.
  - **Whole** is a rule of this ticket's: a week is whole where at least 1 in 10 of the run's own weeks (`replay_forecast.OFTEN_WITHOUT`) also have no row on the days it
    lacks. So a shop closed at weekends has whole weeks that end on a Friday, and a stray empty day doesn't cost a week. The script prints it where it reads such a week as
    whole. A last day that is only part over can't be told from the dates.
  - **A row in both counts once.** Rows are the same where every column read is, the Unit key among them. For this forecast's log has the key's `column_read` row and
    `unit_key` in `series_built`, and the script reads that column too. A newer file must hold it. Without a Unit key, two different rows with the same values look alike.
  - **The last line** goes on after the verdict: "The newer weeks in X were used, ..." or "weren't used", with why. The result file has the same in `newer_weeks`.
  - 9 of the answers, the Split's own columns in `steps_experiment.py`, is done by 34. Nothing is left of it here.
  - Expectations changed: `test_a_level_the_run_never_saw...` gave rows of a Monday alone, which is no longer a whole week, so its three rows now fall on three days up to
    Sunday. `printed_with` also checks the last line. `forecast_study` takes the weekday a Study ends on.
  - Outside Files: `docs/guide/replay-script.md` with `guide.html`, and `run_log/actions.py`. No Workflow or Dashboard text changed, so those two files stay.

  Sentences changed for a reader:

  | Where | Before | After |
  |---|---|---|
  | forecast's opening and the README | Rows in weeks the run already read aren't read again. So if the run's last week wasn't over, the rest of that week is left out | If the run's last week wasn't over, it is made again from the Study's rows and the newer ones, and a row that is in both counts once. A week whose rows don't make it whole is left out: the script names it first |
  | forecast's opening and the README | The last line is about the run's numbers alone. Whether there is a forecast from newer weeks is printed above it | After the verdict, the last line says whether the newer weeks were used, and if not, why |
  | forecast, last line with newer weeks | matches | matches. The newer weeks in X were used, up to the week of ... / weren't used. (why) |
  | forecast, a week with no row | If the rows are only missing, the forecast is wrong | If there were rows and the file lacks them, that moves the forecast. By how much isn't known. (The weeks are named just before) |
  | forecast, the newest week | The last is read as a whole week, so leave out a week that isn't over | (said only of a week that lacks days) The week of ... is read as whole, though no row is known for ...: at least 1 in 10 of the run's own weeks have none on those days of the week either |
  | forecast, the intervals on newer weeks | Each interval reaches as many standard errors as in the run | Its intervals reach as many standard errors as in the run. Those widths rest on 4 Validation weeks, so they can be far off |
  | Every script's verdict | matches, but not everything is as it was in the run | matches, but not everything could be checked or is as it was in the run |
  | The Report, effects' and experiment's too | To check these numbers, run ... | To check the numbers it covers, run ... It doesn't make every number of this Report: it opens by listing those it makes and those it doesn't |
  | The packet's README | It makes each number and table listed below again, and compares it with the Report's | It makes the numbers and tables listed below again, and compares each with the Report's. It doesn't make every number of the Report: what it leaves out is listed after them |
  | periods' script, the Leads | every one of them misses measurably more than overall | In the run, 20.2% of the rows of site = south were large misses (95% interval 16.2% to 23.9%), and 10.1% of all rows. ... every one of them misses by more than overall, and by more than chance alone often brings |
  | describe's script, distributions | Of the distributions, the one with the lowest AIC fits best | The distribution kept is the one of those tried with the lowest AIC, which can still fit badly. A measure of whole numbers can keep two, since the AIC of a continuous distribution and that of one for counts can't be compared, so the best of each kind is kept |

  **Growth for twice the size**, by processor time, the best of 3. The run is the script's without Python's start and imports. Writing is the recipe, the two files and
  the README.

  | Script | Twice the | Its run | Writing it |
  |---|---|---|---|
  | forecast, seasonal naive kept | weeks (and rows) | 1.65 times | 1.0 times |
  | forecast, seasonal naive kept | series (and rows) | 1.53 times | 1.3 times |
  | periods, no Lead | weeks (and rows) | 2.0 times | no more |
  | periods, no Lead | Predictors, 4 to 8 | 1.7 times | no more |
  | describe | weeks (and rows) | 1.25 times | no more |
  | describe | columns, 8 to 16 | 1.8 times | 1.2 times |

  Where the method kept changes with the weeks, forecast's run costs what the new method does. A pair is measured for each two columns, so describe's run comes to grow
  faster than its columns once they are many. The machine was busy, so these are near figures.

- 2026-12-27. **For the merge with 46.** Its `forecasting.py`, read on `build/v06-46`, changes what forecast's script must do. By function of `replay_forecast.py`:

  | Function | What must follow | A logged value it needs that isn't there |
  |---|---|---|
  | `fitted_in_shape` | **Must be changed by hand.** It fits ARIMA to the weeks as they are. It must take `centre` and `scale`, the mean and standard deviation of the Training weeks (a scale of 0 is 1), fit `_model_of` to `_standard_weeks_of(weeks, centre, scale)`, and give both to `_Fitted`. ETS keeps 0 and 1. Else ARIMA's numbers can differ | None: both are worked out from the Training weeks, which the function is given. They are worked out inside `_chosen` now, so take them out into a function both call |
  | `forecast_series` | Its scores, refit and weeks ahead follow by themselves, through `_Fitted.ahead` and `refit`, once `fitted_in_shape` gives the two. `pattern_p_value` follows `_pattern_p`, which is copied with `_residuals_of`, `_ljung_box_p`, `_ljung_box_statistics` and the constants for the noise and its seed | None: ARIMA's d is in `shape`, and the seed is a constant that is copied |
  | `weeks_ahead_of` | Nothing. `refit` keeps the run's `centre` and `scale`, not those of the newer weeks, as the run does for its own refits | None |
  | `newer_weeks_of`, `newer_values_of`, `build_weekly_series` | Nothing: they make weeks, and fit none | None |

  - `_differences_of` (the unit root test) is not copied, since the search for a shape isn't made again. forecast's "how each method's shape was chosen" already names it as left out.
  - `_residuals_of` is in `interactions.py` too, and `_differences_of` in `screens.py`. No script holds both of either, as only forecast's script copies from `forecasting.py`. If one ever does,
    `test_any_steps_can_share_one_functions_file` fails. `_standard_weeks_of` and `_pair_counts_of` (`survival.py`) have no double.
  - Tests that fit ARIMA with statsmodels alone must standardize too: `forecast_again` in `test_forecast_run_log.py`, which `expected_ahead` in `test_replay_workflows.py` calls.
  - After the merge, run `test_replay_workflows.py` and `test_replay_made_workflows.py` with `--full`: several of their Studies keep ARIMA.

- 2026-12-27. **For ticket 30**, what the Copilot files should say:
  - `python replay/forecast.py newer.csv` forecasts on from newer weeks. The file needs the columns the script's `types` lists, the Unit key among them, written as the Raw data has them. It can repeat the Study's own rows.
  - If the run ended midweek, give the rest of that week in the file. A week left out is named at the top of the printout, and the first week forecast with it.
  - Read the last line to its end: "matches" is about the run's numbers, and what follows says whether the newer weeks were used, and if not, why.
  - Intervals on newer weeks rest on the run's Validation weeks. Say their number, and that with few they can be far off.
  - A script makes the numbers it lists, never every number of the Report. "matches, but not everything could be checked" is no fault by itself: the line says what it is.
  - `28-the-run-log.md` to `30-more-on-what-a-log-holds.md`, if they list `series_built`: it now holds `unit_key`.

### Rows for the one-function table, part 2

| Task | The one function |
|---|---|
| The tables a Replay script made again, beside the packet's | `replay_tables.table_differences_of` (0.6's 35) |
| Every pair of columns measured and ranked | `steps_describe._ranked_pairs_of` (0.6's 35) |
| A week's sum, mean or count, from its rows' total and count | `forecasting._week_values_of` (0.6's 35) |
| The Report's section on checking its numbers by a script | `replay_recipe.script_parts` (0.6's 35) |
| Which days of the week the run's weeks have rows on, and whether a week is whole | `replay_forecast.weekdays_with_rows_of` and `is_often_without` (0.6's 35) |

- 2026-12-27, maintainer. The builder stopped on a usage limit before committing; the maintainer finished it: the log's rows moved to a function of
  their own in `steps_forecast.py`, and a test given the new argument. `near` was cut off at 76% by its own time limit, with no failure before that.
  The files the change touches, and both script files with `--full`, passed. The standard tests run whole on the merged code.

- 2026-12-27, maintainer. The [byte check](../../byte-check/f26758b3-70892943.md) finds 320 of 3,485 files different: the three new scripts, the run logs'
  new rows and dictionary, and wording. No table, graph, test, model or prediction file differs. After the merge with 46, forecast's script fits
  ARIMA as the run does, through `forecasting._centre_and_scale_of`. **The ticket is done.**
