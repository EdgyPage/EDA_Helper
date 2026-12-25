# Why a skewed measure is summed up by its median, not its mean

Level: Green Belt
Kind: Idea
Runs as: an Idea
Source checked: yes

## What it is

Most business measures are skewed: many small orders and a few very large ones, many quick
deliveries and a few that take weeks. In a skewed measure the mean is pulled toward the long
tail, so it can describe few actual rows. Order values with a median of $42 can have a mean of
$61 because a few orders run to thousands. The median, the middle value, and the quantiles
around it (the 10th, 25th, 75th and 90th percentiles) show the measure as it is: where most rows
sit, and how far the tail runs.

So a Report sums up a skewed measure by its median and quantiles, shows its whole distribution
(a histogram, a box plot, its fits), and judges a model by the spread of its errors (the median
and the 90th-percentile error), never by one mean score alone. For the same reason no Report
writes the word "average": a sentence can't show whether the measure behind it is skewed, so
the Report says "median" or "mean", whichever it means.

## When the Toolbox runs or proposes it

Everywhere a measure is summed up. explore measures each column's skew on a stated sample and
shows its distribution whole. For a number Target, explore gives the difference in medians between
two groups beside the difference in means. Among three or more, it gives the largest gap between
two groups' means, since the test it rests on, Welch's ANOVA, compares means. A few very large
values can sway those, so a rank test (Kruskal-Wallis) runs beside it. The rank test says whether
the groups differ, but gives no size in the Target's units. A yes/no Target has no median to give:
explore compares the groups' shares of yes. Segments and Leads are ranked by their median and
90th-percentile errors, never by a mean error.

## What it assumes, and how the Toolbox checks

That skew is common in the data, which the Toolbox measures rather than assumes: each column's
skew is in the Report, with its Q-Q plot (see the entry "Skew and the Q-Q correlation"). A mean is
still given where it does a job of its own: a total is the mean times the count, so planning
that adds up rows needs it, and a model fitted by least squares estimates means.

## Its effect size, and how to read it

Read the median as the typical row and the quantiles as the spread. "Order value: median $42
(25th to 75th percentile $21 to $70, 90th percentile $140, n = 1,250,000); mean $61." The gap
between the median and the mean is itself a sign of a long right tail.

## What it can't tell you

How the total moves. A change that leaves the median where it was can still move the mean, and
the total with it, if it changes the largest rows: read the mean and the upper quantiles when
the total is what matters.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.5.1 Measures of Location,
  www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm. The mean, the median and the mode,
  and how they part in skewed data: the mean pulled in the direction of the skew, the median
  the better estimate of location when the tails hold extreme values.
- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.5.11 Measures of Skewness and Kurtosis,
  www.itl.nist.gov/div898/handbook/eda/section3/eda35b.htm. Skew and what it says: positive
  for a long right tail, negative for a long left one, near zero for symmetric data.
- Gneiting, T. (2011). Making and evaluating point forecasts. Journal of the American
  Statistical Association, 106(494), 746-762. Freely readable at arxiv.org/abs/0912.0902. Each
  score rewards one summary: the squared error is consistent for the mean, the absolute error
  for the median, so the score must be chosen with the summary it rewards.
