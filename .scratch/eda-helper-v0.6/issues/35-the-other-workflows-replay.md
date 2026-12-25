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

24's module and templates, `steps_forecast.py`, `steps_periods.py`, `steps_describe.py`, their Reports, tests, the
guide, `CHANGES.md`.

## Done when

- Tests run each script without `eda_helper` on the example Study: every number covered matches.
- The proving's cost for each Workflow is in this ticket.

## Comments
