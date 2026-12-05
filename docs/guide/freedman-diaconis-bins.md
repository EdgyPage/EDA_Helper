# Freedman–Diaconis bins

Level: Green Belt
Kind: Method
Runs as: `cache.histogram_of`
Source checked: yes

## What it is

How wide a histogram's bins are. A histogram counts how many values fall in each of a run of
bins of equal width, from a column's smallest value to its largest, and the width decides what
you see: bins too wide hide a second peak, bins too narrow turn the shape into noise. The
Freedman–Diaconis rule sets the width from the data: twice the interquartile range (the spread
of the middle half of the values, from the 25th to the 75th percentile) divided by the cube root
of the number of values. More values give narrower bins, so a column of many rows shows more
detail; a wider middle half gives wider bins.

## When the Toolbox runs or proposes it

prepare's Report draws a histogram for every number and date column (a date as days since its
first day), from the bins counted over every row by its transform step, the step that proposes
transforms for number columns. Each graph's caption names the rule and the width, such as
"Freedman–Diaconis, 61 bins, each 0.65 wide". It always runs, and changes nothing in the data.

## What it assumes, and how the Toolbox checks

- **Some spread in the middle half.** Where the middle half of the values is one value, the
  interquartile range is 0 and the rule would ask for endless narrow bins. The Toolbox draws
  100, and the caption says the rule asked for more.
- **At most 100 bins, the Toolbox's choice.** A long tail beside a narrow middle can ask for
  more than 100; the Toolbox stops at 100, each then wider than the rule asked, and the caption
  says so.
- **Every row counted.** The edges are fixed from the exact smallest value, largest value and
  quartiles, then the rows are counted a slice at a time, so a million rows take little memory.
  A row with no value is in no bin, and the caption says how many there were. A column holding
  one value gets one bin.

## Its effect size, and how to read it

None: the rule only sets the width. Read the shape it shows: where the peak is, whether there
is one peak or two, and how far each tail runs. "Distance, Freedman–Diaconis, 61 bins, each
0.65 km wide: one peak near 3 km, and a long tail to the right reaching 40 km." Each bar's
height is rows. Before comparing two histograms, compare their widths.

## What it can't tell you

Whether the shape it shows is the only one. No number of bins is best: a narrower width can show
what the rule's width smooths away, such as values piling up on whole dollars. Nor does a
column's shape say whether a model's assumptions hold, since those are about the model's errors;
and to judge a distribution explore fits to a column, read its Q–Q plot (its own entry).

## Sources

- Wikipedia, "Freedman–Diaconis rule",
  en.wikipedia.org/wiki/Freedman%E2%80%93Diaconis_rule. The bin width, twice the interquartile
  range over the cube root of n, from Freedman and Diaconis (1981), and how it compares with
  Scott's and Sturges' rules.
- Wikipedia, "Histogram", en.wikipedia.org/wiki/Histogram. That no number of bins is best and
  different widths show different things (its example: tips piling up on whole dollars), and
  that the rule's interquartile range is less sensitive to outliers than Scott's standard
  deviation.
- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.3.14 Histogram,
  www.itl.nist.gov/div898/handbook/eda/section3/histogra.htm. What a histogram shows: its
  centre, spread, skew, outliers and several peaks.
