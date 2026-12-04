# Days since the first date

Level: Green Belt
Kind: Method
Runs as: `suite_transforms: days_since_first_date`
Source checked: yes

## What it is

A new number column made from a date column: the whole days from the column's first date to
each date. It lets the tests and models follow a slow drift over time, such as a business that
grows, as a straight line.

## When the Toolbox runs or proposes it

prepare's transform step proposes it for every date Predictor, as one of exactly two Predictors
it makes from a date (the other is the day of the week; see that entry). The Proposal names the
first date, which stays fixed once your Decision accepts it, so the same date always gives the
same number. Accepted, it makes `<column>_days_since_first` beside the date column, which stays.

## What it assumes, and how the Toolbox checks

That the column is a date or a timestamp; any other is refused. A timestamp counts by the day
its date falls on, so 18:30 on the first date is day 0. A missing date gives a missing number. A
column with no date present gets no Proposal.

## Its effect size, and how to read it

Its coefficient in a model is per day: "revenue is $0.15 a day higher for each day later in the
data (95% interval $0.11 to $0.19, n = 2,190)", or about $55 a year.

## What it can't tell you

Whether the drift is a straight line: a season, a step or a change of Period shows as a bend a
straight line misses, which the periods Workflow looks for. Nor that time itself is behind it:
the days stand for whatever changed over them.

## Going further

A model with both of a date's Predictors reads the day-of-the-week differences after the drift,
and the drift after the days of the week.

## Sources

- pandas' documentation, "pandas.Series.dt.normalize",
  pandas.pydata.org/docs/reference/api/pandas.Series.dt.normalize.html: each timestamp's time
  set to midnight, so it counts by its calendar day.
- pandas' documentation, "pandas.Series.dt.days",
  pandas.pydata.org/docs/reference/api/pandas.Series.dt.days.html: the whole days in each
  span of time, which the Toolbox counts from the first date.
