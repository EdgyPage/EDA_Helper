# Holiday indicator

Level: Green Belt
Kind: Method
Runs as: `features.read_holidays`, `features.apply_feature`
Source checked: yes

## What it is

A Predictor that marks dates in a calendar you supply. A listed date receives 1 and any
other date receives 0. Each timestamp is matched by its calendar date.

## When the Toolbox runs or proposes it

In the Run file, set `columns.features.holidays` to the CSV's filename. For example,
use `"holidays.csv"` for a file at `holidays/holidays.csv` inside the Study folder.
Give the CSV a `date` column with dates written as YYYY-MM-DD, such as 2024-07-04.

## What it assumes, and how the Toolbox checks

The Toolbox checks the file's location and the dates' form. A missing source date makes
the indicator missing. Supply a calendar that applies to the dates and places in the
Study, using dates you would have known when each prediction was made. A calendar compiled
from outcomes recorded later can leak information. Replay uses the saved calendar, even
if the CSV is edited later.

## Its effect size, and how to read it

The indicator's values tell you whether a day was listed. For a calendar containing
2024-07-04, a timestamp on that date gives 1. If July 5 is absent it gives 0.

## What it can't tell you

A date absent from the calendar may be an ordinary day or a holiday missing from the file.
Check coverage for the years and locations you need.

## Sources

- NumPy documentation, `numpy.isin`, numpy.org/doc/stable/reference/generated/numpy.isin.html.
  Membership is checked independently for each value against the supplied list.
