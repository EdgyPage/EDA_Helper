# The block permutation test of Periods

Level: Beyond
Kind: Method
Runs as: `period_tests.timeline_test`
Source checked: yes

## What it is

The test that decides whether the Periods the search found along the timeline are more than
chance. The search always finds boundaries, even in weeks drawn alike from start to end, so the
Periods it finds can't be judged on the same weeks by an ordinary test. Instead, the test
shuffles the weeks into a new order, keeping runs of neighbouring weeks together, and runs the
whole search again on the shuffled weeks. It does that 199 times. If shuffled weeks often show
Periods as clear as the ones found, the found Periods are not kept, and the data are taken as
one Period. This is the step that makes "by default a dataset is one Period" hold.

## When the Toolbox runs or proposes it

The periods Workflow always runs it on the Periods found along the timeline, in its step that
tests the Periods. It reads the distances between weeks that the search used,
which come from the Predictors alone: no Target. When the search found one Period, there is
nothing to test. When no Predictor has at least 10 weeks of values, the length of the blocks
can't be chosen, so the Periods can't be tested, and the data are taken as one Period.

## What it assumes, and how the Toolbox checks

- **How clear Periods are, measured the search's own way.** The search's cost is how far apart
  the weeks within the Periods still are. The test measures the share of one Period's cost the
  found Periods take off, such as 80%, and the same for each shuffle, after the shuffle's own
  search picks its own number of Periods at its own bend. The sentence shows both: the found
  Periods' share, and the median share the shuffles took off.
- **The whole search is in the test.** Because each shuffle is searched again from scratch, the
  test includes the search's freedom to put boundaries where the weeks differ most. A test that
  only compared the weeks on either side of the found boundaries would leave that out, and would
  find differences in nearly any data.
- **Neighbouring weeks stay together.** In business data a busy week is usually followed by
  another. Shuffling single weeks would break that up, make shuffled data look calmer than real
  data with no Periods, and keep Periods too often. So the weeks are shuffled in blocks: shifted
  round, as on a circle, by a random number of weeks fewer than a block, cut into blocks of
  neighbouring weeks, and the blocks put in a random order. The block length comes from how
  alike neighbouring weeks are (the autocorrelation of each Predictor's weekly median, or of
  each level's weekly share), chosen by the same rule as the block bootstrap (see that entry),
  the longest over the Predictors, and stated. Real Periods make neighbouring weeks more alike
  too, which can lengthen the blocks and make real Periods harder to show: the test leans
  towards keeping one Period.
- **The p-value and the rule.** The p-value is (1 + the shuffles showing Periods at least as
  clear) / (1 + 199), so it is never zero, and its smallest value is 1 in 200. The Periods are
  kept when it is at most 1 in 20; otherwise the data are taken as one Period.
- **How often it keeps Periods that aren't there.** The Toolbox's own software checks held
  this on synthetic weeks with no Periods, each week drawn alike: the search still found 3 to 6
  Periods, and the test kept them in 21 of 460 such series, about 1 in 20, as the rule intends.
  When neighbouring weeks are strongly alike (a correlation of 0.6 from one week to the next, in
  104 weeks), the blocks keep less of that likeness than the data have, and it kept Periods in
  23 of 200 such series, about 1 in 9. On weeks with five planted Periods of 3 and 5 weeks, it
  kept them in 20 of 20.

## Its effect size, and how to read it

The test answers one question: is there more Period structure than shuffled weeks show by
chance? Its sentence reads: "With the 5 Periods found, the weeks' mean distance to the weeks of
their own Period is 80% less than to all the weeks (distance: how differently their Predictors
are distributed). Shuffled in blocks of 2 weeks (how long neighbouring weeks stay alike in these
rows, so the length can differ from one search or Segment to another) and searched again, 0 of
199 shuffles did as well (the shuffles' median: 39% less; p = 0.005, seed 7), so the 5 Periods
are kept." Read it in three parts:

- **80% less:** each week sits that much closer to the weeks of its own Period than to all the
  weeks. It is the search's own measure: the weeks are 80% less spread out within the 5 Periods
  than with all the weeks as one Period.
- **Blocks of 2 weeks:** how the weeks were shuffled, in runs of 2 neighbouring weeks, a length
  read from these rows.
- **0 of 199 shuffles did as well:** no shuffle's own Periods took off as much (half of them
  took off less than 39%), so p = (1 + 0) / (1 + 199) = 0.005, at most 1 in 20, and the 5
  Periods are kept.

The size of each change between neighbouring Periods is measured separately, for each Predictor
in its own units, as the difference in the median of its weekly medians (for a category, of a
level's weekly share): "Volume's weekly median sits 1.9 orders higher in Period 2 than in Period
1 (95% interval 1.8 to 2.2, block bootstrap of 12 and 14 weeks (each Period resampled within
itself), blocks of 1 week, 2,000 resamples, seed 4, n = 910 rows)". The interval rests on the 26 weeks, not the 910 rows.
A Period under 10 weeks gets no interval, since no block length can be chosen from it. These
changes are found and measured on the same weeks, so the Report marks each one in-sample and
optimistic: likely further from zero, and its interval narrower, than on new data.

## What it can't tell you

Whether any one boundary is in the right week. The test asks whether the data hold Periods at
all; a boundary's exact week is judged by the search's cross-check (see the entry on finding
Periods by dynamic programming). A kept result also doesn't say why the Predictors changed. And
Periods that aren't kept are only taken as one Period: they may still be real but too short or
too faint for this many weeks to show, since a 3-week Period has only 3 weeks behind it.

## Going further

Number the weeks 1 to T, with D holding every two weeks' Wasserstein distance. The statistic is
G = 1 − cost(k) / cost(1), where k is the number of Periods the search's bend picks and cost(k)
the best cost with k Periods. A shuffle reorders the rows and columns of D alike, so each
shuffle's search runs on the same distances in a new order, and cost(1), which doesn't depend on
the order, stays the same. The p-value is (1 + the number of shuffles with G at least as large)
/ (1 + the number of shuffles), Phipson and Smyth's form for shuffles drawn at random.

The idea of re-running the search on each shuffle is Matteson and James's test for change points
(section 2.4), where each shuffle re-estimates the change points; they note it isn't suitable for
values that depend on their neighbours, which is why the weeks are shuffled here in blocks, as the
block bootstrap resamples them. Exact tests that allow for where the boundaries fell exist for a
change in the mean of independent values drawn from a normal distribution; weekly business data
are neither, so the Toolbox doesn't use them.

## Sources

- Wikipedia, "Permutation test", en.wikipedia.org/wiki/Permutation_test: the p-value as the
  share of rearrangements whose statistic is greater than the one observed, counting the data
  as one of them so it is never zero ("Method"), and the test's reliance on the values being
  exchangeable when nothing is there ("Limitations").
- Matteson, D. S., & James, N. A. (2014). A nonparametric approach for multiple change point
  analysis of multivariate data. Journal of the American Statistical Association, 109(505).
  Freely readable at arxiv.org/abs/1306.4933. The permutation test that re-runs the estimation
  on each shuffle, and its warning that it doesn't suit values that depend on their neighbours
  (section 2.4).
- Phipson, B., & Smyth, G. K. (2010). Permutation p-values should never be zero: calculating
  exact p-values when permutations are randomly drawn. Statistical Applications in Genetics and
  Molecular Biology, 9(1). Freely readable at arxiv.org/abs/1603.05766. The (b + 1) / (m + 1)
  form of the p-value, exact without replacement and valid, a little conservative, for shuffles
  drawn at random (sections 5 and 6.2).
- Wikipedia, "Bootstrapping (statistics)", en.wikipedia.org/wiki/Bootstrapping_(statistics):
  resampling values in time order in blocks of neighbours ("Block bootstrap"), the idea the
  shuffle borrows.
