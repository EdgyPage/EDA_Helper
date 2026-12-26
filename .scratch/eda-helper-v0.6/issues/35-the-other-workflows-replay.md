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
