# The weekly line

Level: Green Belt
Kind: Method
Runs as: `charts_findings.weekly_line_chart`
Source checked: no

## What it is

A line graph of a measure over time, one point a week. The Toolbox cuts the dates into weeks
that run from Monday to Sunday, takes the mean of the measure over each week's rows, and draws
each week's mean as a point at the middle of its week, joined to its neighbours by a line. Read
it as a run chart of weekly means: it answers "how did this measure move from week to week?".
With a group, such as a site, it draws one line for each level of the group, so the levels'
weeks can be read side by side.

## When the Toolbox runs or proposes it

Only when you ask for it: a Graph request in the Run file's `graphs` list with `kind:
weekly_line`, a number column as its `y` and a date column as its `x`, and, if you like, a
category column as its `group`. The run's Report draws it with the other graphs you asked for.

## What it assumes, and how the Toolbox checks

- **Weeks start on Monday, the Toolbox's choice.** The calendar your business keeps isn't
  known, so every week runs Monday to Sunday. A first or last week cut short by the data's
  dates holds fewer rows; each point's tooltip and the table under the graph give its rows.
- **Every row with all its values.** A row missing the measure, the date or the group is left
  out, and the caption and Source line say how many.
- **A week with no rows breaks the line.** No line is drawn across an empty week, so a gap is
  never painted over.
- **At most 8 lines.** A group of more than 8 levels draws its 7 levels with the most rows and
  the rest together as "Other". Each line has its own colour, every second line is dashed, and
  the legend and each point's tooltip name its level, so colour is never the only cue.

## Its effect size, and how to read it

None: it shows how the weekly mean moved. Read the level and the drift of each line, and where
lines part or cross. "Mean delivery time at the north site rose from 31 minutes in the week of
6 January to 38 minutes in the week of 24 February; the south site's stayed near 30." Whether a
change is more than week-to-week noise is a question for a control chart or the periods
Workflow, not for the line alone.

## What it can't tell you

Why a line moves: it shows the weekly mean, never what made it change. Nor how widely the rows
spread inside a week: two weeks with the same mean may hold very different rows. And a week
with few rows has a mean that moves more by chance, so read a lone spike next to its rows.

## Sources

- William S. Cleveland, The Elements of Graphing Data, revised edition (Hobart Press, 1994).
  Graphing a measure against time with points joined by lines, and keeping each point
  visible.
- Douglas C. Montgomery, Introduction to Statistical Quality Control, 8th edition (Wiley,
  2019). The run chart: a measure plotted in time order to show its level and drift.
- ISO 8601-1:2019, Date and time, part 1. A calendar week that starts on Monday.
