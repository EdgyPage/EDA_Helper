# Finding Periods by dynamic programming

Level: Beyond
Kind: Method
Runs as: `period_search.timeline_periods`
Source checked: yes

## What it is

The search that cuts a run of weeks into Periods: spans of weeks whose Predictors are distributed
alike within each span and differently from the spans beside it. For each number of Periods from
1 to 8 it finds the best place to put the boundaries, the one that leaves the weeks within each
Period closest to one another. It is exact: dynamic programming tries every possible set of
boundaries, so a boundary isn't missed because an earlier one was put in the wrong place. Then
it proposes how many Periods, keeps the runner-up, and checks the boundaries a second way.

## When the Toolbox runs or proposes it

The periods Workflow always runs it, from the week-by-week Wasserstein distances (see that
entry), on the Predictors alone: a Target is never read, so a Target's values never shape the
Periods it is later compared across. It runs
in three ways:

- **Along the timeline.** Every week from the first whole week to the last, such as "Period 2
  (2024-02-05 to 2024-02-25)". At day grain, when the Run file asks, each day stands alone.
- **Recurring each year.** Each full year is searched on its own, by ISO week number (weeks start
  on Monday, week 1 holds the year's first Thursday, and a week 53 joins the year's last Period).
  Periods are proposed to recur only when at least two full years find the same number of them,
  with every boundary within 2 weeks across the years, such as "Period 2 (weeks 13 to 22)". With
  two years the Report says "seen in both years, not tested on a held-out year", and the Period is
  always exploratory, never a primary finding.
- **Day-of-week groups.** At day grain, the days of the week are grouped by the same distance,
  measured between days of the same week, so a Period isn't mistaken for a difference between
  days. The groups need not be neighbours, so clustering groups them, such as "Sat, Sun" against
  "Mon, Tue, Wed, Thu, Fri".

An accepted Period becomes a column of a Derived set. A timeline Period labels only the dates
searched; every other row is "outside". A recurring Period or a day-of-week group labels any date.

## What it assumes, and how the Toolbox checks

- **A Period is at least 3 weeks long, and there are at most 8.** Shorter spans, such as one
  holiday week, are left inside a longer Period. A search needs at least 9 weeks (three of the
  shortest Period), and is refused below that. Short Periods are hard to tell apart: a 3-week
  Period has only 3 weeks behind it, so the tests often show which way it differs without
  being able to say the difference is more than chance. A Period's length counts weeks that
  have rows, so a Period may span a week with none.
- **How many Periods: the bend in the cost curve.** The search's cost (how far apart the weeks
  within the Periods still are) falls as Periods are added. The Toolbox proposes the number at the
  bend, where adding a Period stops buying much, and always keeps the runner-up, the next-best
  number, so the Report can show both. When the curve never bends, it proposes one Period.
- **A modified BIC as a marker, never the choice.** BIC (the Bayesian information criterion)
  weighs how well a model fits against how many parts it has. The Report marks the number a
  modified BIC would pick, as a second opinion. BIC assumes the errors are independent, and
  neighbouring weeks of a business are not (a busy week is usually followed by another), so it
  isn't trusted alone. Where it picks a different number than the bend, look at both cuts in
  the Report; the bend's number stays the proposal.
- **A cross-check.** Ward's clustering cuts the weeks into the same number of Periods a second
  way: it starts with each week alone and, again and again, joins the two neighbouring spans
  whose joining adds least to the spread within them. A boundary the two put more than a week
  apart is flagged as fragile: read its week as uncertain, and don't plan on its exact week.
- **The trend stays in.** Nothing is removed before the search: a growing business may show an
  early and a late Period, and each week's median beside the Periods lets the reader see that.

## Its effect size, and how to read it

The search gives boundaries, not effect sizes. Each Period's effect size is measured afterwards,
for each Predictor in business units: "Weekly volume's median is 28% higher in Period 3 (weeks 47
to 49) than in Period 2." The cost curve shows how much each added Period buys: "Cutting the year
into 4 Periods brings the cost down to 31% of one Period's; 5 Periods, to 29%."

## What it can't tell you

Whether the Periods are real. The search always finds the best boundaries, even in data with no
Periods at all, and the bend in a cost curve shows even in random data. A Period found here is a
candidate until the periods Workflow's own tests, on held-out time and by a block permutation that re-runs this
search, say it is more than chance; by default a dataset is one Period. It also can't tell you why
the Predictors changed: a Period says when, not what made it change.

## Going further

Number the weeks 1 to T and let D hold every two weeks' distance. The cost of one Period of n
weeks is the sum of its weeks' distances to one another over 2n. With squared distances this
would be the familiar within-group sum of squares; the Toolbox's distances aren't squared, which
makes it the within-group part of the energy distance, the same idea for whole distributions. Dynamic programming builds, for each number of Periods
k and each week t, the cheapest way to cut weeks 1 to t into k Periods of at least 3 weeks, from
the cheapest ways to cut shorter runs into k − 1, so the best cut for every k comes out of one
pass, in time proportional to k × T² (Truong, Oudre and Vayatis 2020, section 5.1.1). A table of
running sums gives each Period's cost in one step.

The bend is found on the cost curve scaled to run from 1 down to 0: the number of Periods
furthest below the straight line from its first point to its last. The modified BIC marker is
`T log(cost / cost of one Period) + 3 (k − 1) log T + the sum of log(length / T)` over the k
Periods: the Gaussian form of BIC with the search's cost in place of the residual sum of squares,
and Zhang and Siegmund's penalty as Truong, Oudre and Vayatis give it (section 6.3), where it was
derived for a shift in the mean with squared costs. That form is borrowed here, one more reason
it is only a marker.

## Sources

- Truong, C., Oudre, L., & Vayatis, N. (2020). Selective review of offline change point detection
  methods. Signal Processing, 167. Freely readable at arxiv.org/abs/1801.00718. The exact
  search and its cost in time, of the order of k × T² (section 5.1.1), and the modified BIC
  penalty, 3 times the boundaries times log T plus the sum of log(length / T), derived for a
  shift in the mean with squared costs (section 6.3).
- Wikipedia, "Energy distance", en.wikipedia.org/wiki/Energy_distance: the energy statistic,
  built from the mean distances between and within two samples, whose within part the Period
  search's cost uses.
- Wikipedia, "Elbow method (clustering)", en.wikipedia.org/wiki/Elbow_method_(clustering): the
  bend in the cost curve, and its criticism: it is subjective, and the curve takes its shape even
  on random data with no groups in it.
- Wikipedia, "Bayesian information criterion",
  en.wikipedia.org/wiki/Bayesian_information_criterion: BIC, its form in terms of the residual
  sum of squares, and its assumption of independent errors drawn from a normal distribution
  ("Gaussian special case").
- scikit-learn's documentation, "AgglomerativeClustering",
  scikit-learn.org/stable/modules/generated/sklearn.cluster.AgglomerativeClustering.html: Ward's
  linkage with a connectivity that joins only neighbouring weeks, for the cross-check, and
  mean-distance (UPGMA) linkage on the distances for the day-of-week groups.
