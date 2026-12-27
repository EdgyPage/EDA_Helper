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
