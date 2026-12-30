# Individuals and moving range (I-MR) chart

Level: Green Belt
Kind: Method
Runs as: `suite_control_charts: i_mr`, `suite_control_charts.i_mr_chart_of_means`
Source checked: yes

## What it is

A pair of control charts for one value per week, in time order: a measure recorded once a week,
or each week's mean (for a yes-or-no column, its share of yes) when a week holds more than one
row. The individuals chart plots each value against a centre line at their mean, with limits 3
sigma either side; the moving range chart plots each value's distance from the week before's.
Sigma, the measure's own week-to-week spread, is estimated from the moving ranges: their mean
over 1.128 (the constant d2 for two values). It answers "does any week stand apart from the
spread the measure usually shows?" A point beyond its limits is unusual against this process's
own spread: a week worth looking at, not a verdict on the work.

## When the Toolbox runs or proposes it

The explore Workflow draws it for every numeric, integer or yes-or-no Target with a date, and
for a Predictor the Run file (the one file that holds a run's settings) names with
`control_chart:<name>` in `suite.add`: each week's mean, or a yes-or-no column's share of yes,
is one value. The describe Workflow draws it the same way for every numeric, integer or yes-or-no
column, by the date the Run file's `period_columns` names. The periods Workflow draws it for each numeric or integer Predictor it searches:
each week's mean as one value (the value itself, where a week holds one), in place of the X-bar
and R or X-bar and S chart, however many rows a week holds. A week is a subgroup, the control
charts' word for the rows one point stands for (never a Segment).

Why a week's mean on this chart, and not an X-bar chart: an X-bar chart takes its limits from
the spread within weeks, divided by the square root of each week's rows, so with hundreds of
rows a week its limits are so narrow that, wherever the weeks differ at all, most weeks fall
beyond them. This chart takes its limits from how far the weekly means move from one week to
the next, so a week is judged against how much weeks usually differ. Where you know weeks
should not differ beyond their rows' own spread, these limits are wider than that alone would
give, and the chart flags fewer weeks. It always runs; rule 1 of the Western Electric run rules
always reads it, and the other rules only when named.

## What it assumes, and how the Toolbox checks

The limits come from the data in hand only, never from a target or a past standard, and there
are no spec limits. They assume the values are independent from week to week and roughly
bell-shaped; a strong trend or seasonal swing widens the moving ranges and so the limits. With
fewer than 25 weeks the Report calls the limits provisional. A week's mean of many rows is
close to bell-shaped even where the rows are not. Rows with no value are left out and counted.
The Toolbox refuses a week of more than one value unless it charts the week's mean, as explore
and periods do, and refuses a measure with no spread.

Weeks can be missing: describe and explore read only Training rows, and the Split can put whole weeks
in its Validation and Confirmation parts, or the data can hold no row with a value for a week, as
periods can find. A moving range is taken only between two weeks next to
each other, so the first week after a gap has none, and no run rule reads across a gap. The page
says how many weeks the chart holds of those in its span and why the others are missing, and the
line breaks where they are. Where gaps leave fewer than 8 moving ranges the chart has no limits and
flags no week, since sigma from so few is often a third or more out.

A column that counts the days since a first date isn't charted: it rises with the calendar,
whatever the process does.

## Its effect size, and how to read it

A chart has no effect size; read each flagged week in the measure's own units against the
limits: "The week of 3 March, 56.4 hours of overtime, is above the upper limit of 55.8 hours
(centre line 50.8 hours, 10 weeks, so the limits are provisional): unusual against this
process's own spread."

A flagged moving range is a jump: that week and the week before differ by more than neighbouring
weeks usually do, even where neither week's mean is outside its own limits.

## What it can't tell you

Why a week stands apart, or whether the process is good: a chart compares the data with its
own spread, not with what the business wants. Every point inside the limits does not mean
nothing changed; the optional run rules look for smaller, longer shifts.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, section 6.3.2.2, "Individuals Control
  Charts", www.itl.nist.gov/div898/handbook/pmc/section3/pmc322.htm: the moving range of two
  values in a row; the limits, mean plus or minus 3 times the mean moving range over 1.128, the
  d2 for two values; and the 10-batch flow-rate example the Toolbox's tests reproduce (centre
  line 50.81, mean moving range 1.8778, limits 45.82 and 55.80, no point outside).
- NIST/SEMATECH e-Handbook, section 6.3.2.1, "Shewhart X-bar and R and S Control Charts",
  www.itl.nist.gov/div898/handbook/pmc/section3/pmc321.htm: a range chart's upper limit D4
  times the mean range, with D4 = 3.267 for two values, which the moving range chart uses.
- NIST/SEMATECH e-Handbook, section 6.3.2, "What are Variables Control Charts?",
  www.itl.nist.gov/div898/handbook/pmc/section3/pmc32.htm: Shewhart's advice of not fewer than
  25 subgroups in control before a process is judged in control.
