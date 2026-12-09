# The forecast Workflow

Type: task
Status: open
Blocked by: 03, 10, 18

## What to build

D38 as a Workflow: its steps read the Clean dataset, build the series, cut the weeks,
compare the methods, score the kept one and forecast forward; its Report shows each series'
forecast, intervals, coverage and the methods compared, and says when seasonal naive was
kept.

## Files

- eda_helper/steps_forecast.py
- eda_helper/report_forecast.py
- tests for each

## Implements

D38 Q13 to Q16.

## Done when

- A forecast run of the Example Study reads end to end within the Workflow's time allowance at size.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

