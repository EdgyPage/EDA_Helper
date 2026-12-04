# Day of the week

Level: Green Belt
Kind: Method
Runs as: `suite_transforms: day_of_week`
Source checked: yes

## What it is

A new category column made from a date column: the day of the week each date falls on, Monday
to Sunday. It lets the tests and models tell a busy Saturday from a quiet Tuesday, which a date
read as a number can't.

## When the Toolbox runs or proposes it

prepare's transform step proposes it for every date Predictor, as one of exactly two Predictors
it makes from a date (the other is the days since the first date; see that entry). Accepted, it
makes `<column>_day_of_week` beside the date column, which stays. Month and holiday effects are
not made: they come from Periods (the periods Workflow), or from a column you name yourself.

## What it assumes, and how the Toolbox checks

That the column is a date or a timestamp; any other is refused. A timestamp counts by the day
its date falls on as the Clean dataset holds it. One written with a time zone is held in UTC,
so a late-evening local time may fall on the next day; if that matters, convert it to local
time in a Cleaning script. A missing date gives a missing day.

## Its effect size, and how to read it

It is a category, so its effects are read as differences between days, against Monday, its first
level: "Saturdays take $42 more a day than Mondays (95% interval $35 to $49, n = 1,460)".

## What it can't tell you

Why the days differ. A day-of-the-week pattern often stands for staffing, opening hours or what
customers do, which the data may not hold.

## Going further

The levels are kept in calendar order, Monday first, so a table or plot of them reads in order;
the category is not ordered for the tests, since Sunday is no "more" than Monday.

## Sources

- pandas' documentation, "pandas.Series.dt.day_name",
  pandas.pydata.org/docs/reference/api/pandas.Series.dt.day_name.html: each date's day name,
  "Monday" to "Sunday", which the Toolbox makes the levels from.
- pandas' documentation, "pandas.Series.dt.day_of_week",
  pandas.pydata.org/docs/reference/api/pandas.Series.dt.day_of_week.html: the week starts on
  Monday (0) and ends on Sunday (6), the order the levels keep.
- Wikipedia, "Dummy variable (statistics)", en.wikipedia.org/wiki/Dummy_variable_(statistics):
  section "Function and use", a model reads a category as 0/1 columns with one level left out as
  the base category.
