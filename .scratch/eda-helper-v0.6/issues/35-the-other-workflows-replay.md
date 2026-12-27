# 35: Forecast, periods and describe get Replay scripts

Type: task
Status: open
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

### Rows for the one-function table

| Task | The one function |
|---|---|
| The pairs describe leads with, and the stronger ones it leaves out | `steps_describe._headline_pairs` (0.6's 35) |
| A run log's row for a weekly control chart | `steps_describe_run_log.log_chart` (0.6's 35) |
| Whether the models miss a group measurably more than overall | `leads.is_measurably_worse` (0.6's 35) |
| A measure's weekly series with the levels merged into "Other" | `forecasting.weekly_series_and_merged_levels` (0.6's 35) |
