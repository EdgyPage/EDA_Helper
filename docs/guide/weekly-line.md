# The weekly line

Level: Green Belt
Kind: Method
Runs as: `charts_findings.weekly_line_chart`
Source checked: yes

## What it is

A line graph of a measure over time, one point a week. The Toolbox cuts the dates into weeks
that run from Monday to Sunday and draws each week's one value as a point at the middle of its
week, joined to its neighbours by a line. Where you ask for it, a week's value is the mean of
the measure over the week's rows. Where forecast draws it, each week's value is already made:
the sum, mean or count of the week's rows, as each measure's `how` in the Run file's forecast
section asks, and the graph's heading and the words up its left side say which, such as "Sum
of orders by week of order_date". Read it as a run chart of weekly values: it answers "how did
this measure move from week to week?". With a group, such as a site, it draws one line for
each level of the group, so the levels' weeks can be read side by side.

## When the Toolbox runs or proposes it

Two ways. You can ask for it: a Graph request in the Run file's `graphs` list with `kind:
weekly_line`, a number column as its `y` and a date column as its `x`, and, if you like, a
category column as its `group`. The run's Report draws it with the other graphs you asked for.
And forecast draws it on its own: its Report's Patterns over time page draws the weekly
sums, means or counts of each measure it forecasts, the weeks its forecast is made from.

## What it assumes, and how the Toolbox checks

- **Weeks start on Monday, the Toolbox's choice.** The calendar your business keeps isn't
  known, so every week runs Monday to Sunday. A first or last week cut short by the data's
  dates holds fewer rows; where you asked for the graph, each point's tooltip and the table
  under it give its rows. Forecast's weekly line gives no week's number of rows: each of its
  points is already a week's value, so a cut-short week's sum or count is simply low, with
  nothing beside it to show why. Check the first and last dates before reading its first or
  last week.
- **Every row with all its values.** Where you asked for it, a row missing the measure, the
  date or the group is left out, and the caption and Source line say how many. Forecast's line
  leaves out a row missing its date, and for a sum or mean one missing its measure, without
  saying how many; its count counts every row with a date, measure or not, and a row with no
  group is kept as a level of its own, "missing".
- **A week with no rows breaks the line, except on a forecast's sum or count.** No line is
  drawn across an empty week, so a gap is never painted over. On forecast's line, an empty
  week's sum or count is 0 and is drawn as a point at 0; its mean is missing and breaks the
  line.
- **At most 8 lines.** A group of more than 8 levels draws its 7 levels with the most rows and
  the rest together as "Other". Each line has its own colour, every second line is dashed, and
  the legend and each point's tooltip name its level, so colour is never the only cue.

## Its effect size, and how to read it

None: it shows how the weekly value moved. Read the level and the drift of each line, and where
lines part or cross. "Mean delivery time at the north site rose from 31 minutes in the week of
6 January to 38 minutes in the week of 24 February; the south site's stayed near 30." Whether a
change is more than week-to-week noise is a question for a control chart or the periods
Workflow, not for the line alone.

## What it can't tell you

Why a line moves: it shows the weekly value, never what made it change. Nor how widely the rows
spread inside a week: two weeks with the same mean may hold very different rows. And a week
with few rows has a mean that moves more by chance, so read a lone spike next to its rows,
and on forecast's line, where no rows are counted, next to the dates the data covers.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, "Run-Sequence Plot",
  itl.nist.gov/div898/handbook/eda/section3/runseqpl.htm. Plotting a measure in observation order
  shows shifts in its level.
- ISO 8601-1:2019, Date and time, part 1. Python's `datetime.date.isocalendar` documentation
  describes the ISO week, which starts on Monday.
