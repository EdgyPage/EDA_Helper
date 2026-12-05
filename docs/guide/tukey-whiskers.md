# Tukey's whiskers on a box plot

Level: Green Belt
Kind: Method
Runs as: `charts_distributions.box_plot_chart`
Source checked: yes

## What it is

A box plot sums up a number column in one row: its box runs from the lower to the upper
quartile, so it holds the middle half of the values, with a line at the median. Whiskers reach
out from the box to show how far the rest of the values run. Tukey's whiskers, the ones the
Toolbox draws, reach the furthest value within 1.5 times the box's length (the interquartile
range) of the box on each side. Beyond them the Toolbox circles only the furthest value on each
side, since a large column can have thousands of values there, and its tooltip counts them all.
Each whisker ends on a real value, so the two can differ in length even though 1.5 box lengths
is the same on both sides.

## When the Toolbox runs or proposes it

The Toolbox's box plot, `box_plot_chart`, draws one box for each level of a category: its 10
levels with the most rows, and the rest together as Other. In v1 no Report draws it yet:
explore's distributions step gives each level's box plot as a table of five numbers (minimum,
quartiles, median and maximum), with no whiskers, since a Report draws only from what its Data
packet holds, and that holds the five numbers, not the rows the whiskers need. This entry
explains the drawn box plot for when a Report shows one.

## What it assumes, and how the Toolbox checks

- **Exact quartiles.** Each level's quartiles are found from every one of its values, not a
  sample.
- **1.5, the Toolbox's choice, is a convention, not a test.** A value beyond the whiskers is not
  wrong, and not a row to drop: in a column with a long tail, such as order value, many rows lie
  beyond. Each tooltip counts all the rows beyond the whiskers, on both sides together.
- **Rows lacking a value are left out.** A row with no value for the measure or the category is
  in no box, and the caption says how many there were.

## Its effect size, and how to read it

None: a box plot shows the spread. Compare the medians and the boxes' lengths across levels,
then the whiskers and how many rows lie beyond them. "Order value by site: harbour's box runs
from $42 to $88, median $61; west's from $38 to $70, median $52. Harbour's upper whisker reaches
$157, and 1,240 of its rows lie beyond its whiskers, on both sides together." The gap between
two levels' medians, with its interval, is among explore's effect sizes.

## What it can't tell you

Whether two levels' medians are further apart than chance alone would put them: the Report's
tests and intervals say that. Nor does a box show a column with two peaks, which looks like a
column with one; a histogram shows it. And a row beyond the whiskers is not, by being there, a
mistake in the data.

## Sources

- Wikipedia, "Box plot", en.wikipedia.org/wiki/Box_plot. Tukey's whiskers, drawn to the
  furthest value within 1.5 interquartile ranges of the box, the values beyond marked one by
  one, the whiskers' unequal lengths, the other conventions for where a whisker ends, and that
  a box plot can't show whether a distribution has several peaks.
- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.3.7 Box Plot,
  www.itl.nist.gov/div898/handbook/eda/section3/boxplot.htm. The box from the lower to the
  upper quartile with the median, and the whiskers stopping at the most extreme values within
  1.5 interquartile ranges of it.
