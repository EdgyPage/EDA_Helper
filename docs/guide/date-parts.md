# Date parts

Level: Green Belt
Kind: Method
Runs as: `features.apply_feature`
Source checked: yes

## What it is

A date supplies its calendar month (1 to 12), quarter (1 to 4), ISO week of the year
(1 to 53), and whether the day is a Saturday or Sunday (1 for yes, 0 for no).
A timestamp also supplies its hour of the day (0 to 23).

## When the Toolbox runs or proposes it

These are default date Predictors for Analysis after the Split. A date with no time of
day supplies the four calendar Predictors. Only a timestamp supplies the hour.

## What it assumes, and how the Toolbox checks

ISO weeks start on Monday. Week 1 contains the year's first Thursday, so an early January
date can belong to the preceding year's last ISO week. A missing date leaves each part
missing. Timestamps use the clock in which the Clean dataset stores them.

To avoid leakage, use a date or timestamp already known when the prediction is made. Each
row supplies its own parts. There is nothing to estimate from other rows or from the Target.

## Its effect size, and how to read it

The transformation has no effect size. For a timestamp of 2021-01-01 17:15, the values
are month 1, quarter 1, ISO week 53, weekend 0 and hour 17.

## What it can't tell you

A calendar pattern may reflect staffing, demand or other changes that follow the same
calendar. A model's calendar terms alone cannot establish which of those explains the pattern.

## Sources

- Python documentation, `datetime.date.isocalendar` and `date.weekday`,
  docs.python.org/3/library/datetime.html#datetime.date.isocalendar. ISO week numbering
  and the days of the week.
