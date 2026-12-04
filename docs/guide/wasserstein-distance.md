# The Wasserstein distance between weeks

Level: Beyond
Kind: Method
Runs as: `period_search.distances_of`
Source checked: yes

## What it is

A measure of how differently a Predictor is distributed in two weeks, looking at the whole
distribution, not only its mean. Picture each week's values as a pile of sand along a number
line: the Wasserstein distance is the least work it takes to move one week's pile into the shape
of the other's, each grain carried the distance it moves. Two weeks with the same mean but
different spreads are apart; two weeks alike in every quantile are not. It is also called the
earth mover's distance. For a category, whose levels have no order, every two different levels
count as one apart, so the work is the share of rows that would have to change level.

## When the Toolbox runs or proposes it

The periods Workflow always runs it, Target-blind: on the Predictors the run names, never on a Target. Each
Predictor's values are grouped by week (weeks start on Monday), or by day when the Run file asks.
For every two weeks the Toolbox measures each Predictor's distance and adds them up, one search
across all the Predictors at once. The table of these distances, one row and one column per week,
is what the Period search reads, and the Report shows it as a heatmap. The same distance, measured
between days of the week, finds day-of-week groups such as the weekend against the weekdays.

## What it assumes, and how the Toolbox checks

- **The Predictors are put on one scale.** A measure's distance is divided by its standard
  deviation over every row, so a distance of 1 means the week's values sit about one standard
  deviation away from the other week's. A category's distance is half the summed differences in
  each level's share of the week's rows: 0 when the mix is the same, 1 when the two weeks share no
  level. A yes/no Predictor is read as a category, so its distance is the difference in its
  share of yes.
- **Each week has values.** Where a week has no value of a Predictor, the two weeks' distance
  is the mean over the Predictors both have, times the number of Predictors. Two weeks that share no
  Predictor with values are refused, since they can't be compared.
- **Whole weeks.** A week cut short by the data's first or last date is dropped and named, so a
  half week isn't read as a different week.
- **The trend stays in.** Nothing is removed first: a Predictor that grows all year makes early
  and late weeks far apart. Each week's median is kept beside the distances so the Report can show
  the trend, and a reader can tell a Period from growth.

## Its effect size, and how to read it

The distance is in standard deviations for a measure and in shares for a category. "The weeks of
3 June and 10 June are 0.2 apart; the weeks of 3 June and 2 December are 2.4 apart (summed over 4
Predictors)." Read it as the size of the change in the whole distribution. The sum grows with
the number of Predictors, so compare distances within one run, not across runs. For the size of a
change in business units, read the Period's effect sizes, such as its median against the Period
beside it.

## What it can't tell you

Which Predictor moved, or in which direction: the distances are summed. The Report's quantile
bands for each Predictor by Period show that. It also can't tell you whether a difference between
weeks is more than chance: that is for the periods Workflow's own tests on held-out time.

## Going further

For distributions on a number line the Wasserstein-1 distance is the area between the two
quantile functions, the integral from 0 to 1 of `|F1⁻¹(q) − F2⁻¹(q)|`, which equals the area
between the two cumulative distribution functions. The Toolbox keeps each week's 100 quantiles
at the middles of 100 equal slices (the 0.5th, 1.5th, ... 99.5th percentiles), and takes the
mean of their absolute differences: the area, read at 100 points. Its own checks hold it within
3% of SciPy's exact `wasserstein_distance` on weeks of 560 values. Keeping 100 quantiles per
week, not every row, is what lets a search over millions of rows fit in memory. The exact
distance is a metric: it is zero only for the same distribution, symmetric, and obeys the
triangle inequality, and read from 100 quantiles it stays close to that. A category's distance,
half the summed differences in level shares, is the total variation distance, which is the cost
of the cheapest move when every two different levels are one apart: the Wasserstein distance
with that distance between levels.

## Sources

- Wikipedia, "Wasserstein metric", en.wikipedia.org/wiki/Wasserstein_metric. The earth mover's
  picture (the lead), the one-dimensional formulas by quantile and by cumulative distribution
  functions ("One-dimensional distributions"), and that it is a metric ("Metric structure").
- Wikipedia, "Total variation distance of probability measures",
  en.wikipedia.org/wiki/Total_variation_distance_of_probability_measures. That it is half the
  summed differences between two sets of shares ("Relation to other distances"), and that it is
  the cost of the cheapest move when two different values are one apart ("Connection to
  transportation theory").
- SciPy's documentation of `scipy.stats.wasserstein_distance`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wasserstein_distance.html. The exact
  one-dimensional distance, the area between the two cumulative distribution functions, which
  the Toolbox's own checks compare against.
