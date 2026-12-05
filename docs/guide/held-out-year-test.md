# The held-out-year test of recurring Periods

Level: Beyond
Kind: Method
Runs as: `period_tests.recurring_test`, `period_tests.day_groups_test`
Source checked: yes

## What it is

The test of Periods that recur each year, such as a quiet start to the year, a busy run from week
13 to week 30 and a middling rest: three recurring Periods. The Periods are found on some years
and their boundaries frozen, by ISO week number; then a year the search never saw is checked in
two ways: whether the frozen boundaries part its weeks more clearly than shuffled weeks, and
whether that year's own search puts its boundaries within 2 weeks of them. Finding and testing on
different years keeps the test honest: the boundaries were not put where this year's weeks happen
to differ. Day-of-week groups, such as the weekend against the weekdays, are tested the same way,
on weeks held out from the search.

## When the Toolbox runs or proposes it

The periods Workflow always runs it, in its step that tests the Periods on held-out time, from
the Predictors alone.

- **Three or more full years.** The recurring Periods are found on every full year but the last
  (they must appear in each of those years, with boundaries within 2 weeks), and tested on the
  last. They are proposed only when they hold there.
- **Two full years.** No year is left to test on. Periods seen in both years are proposed with
  the words "seen in both years, not tested on a held-out year", and are always exploratory
  (never a primary finding, one that answers the run's Objective), whatever the Objective.
- **Fewer than two full years.** No recurring Period is proposed.
- **Day-of-week groups**, when the Run file asks for day grain: found on the earlier half of the
  weeks and tested on the later half (with an odd number of weeks, the earlier half has one more).
  At least 4 weeks are needed.

## What it assumes, and how the Toolbox checks

- **The frozen boundaries against shuffled weeks.** The held-out year's weeks are compared by
  the same Wasserstein distance the search uses. The test measures the share of one Period's cost
  (how far apart the year's weeks are) the frozen Periods take off, then shuffles the year's
  weeks in blocks of neighbouring weeks 199 times, the boundaries left where they are, and counts
  the shuffles they part at least as clearly. The block length comes from how alike neighbouring
  weeks of that year are, by the block bootstrap's rule (see that entry), and is stated. The
  p-value is (1 + those shuffles) / (1 + 199), and must be at most 1 in 20.
- **The year's own boundaries.** Any slow change through the year, such as a steady climb, also
  beats shuffled weeks, wherever the boundaries are. So the held-out year is also searched on its
  own for the same number of Periods, and each of its boundaries must lie within 2 weeks of the
  frozen ones, the same rule that finds recurring Periods in the first place.
- **Day-of-week groups** are tested by shuffling which day is which within each held-out week:
  if the days were alike, any day could stand in for any other. The groups hold when at most 1 in
  20 of the shuffles group the days as clearly, and the held-out weeks' own grouping is the same.
- **One year doesn't simply repeat the next by chance.** Weeks a year apart are taken to be
  close to independent once the recurring pattern is allowed for, so a year agreeing with the
  years before is evidence, not an echo. The Toolbox doesn't check this.
- **How often it passes what isn't there.** The Toolbox's own software checks held this on
  synthetic weeks. A pattern found in 2024 and 2025 against a 2026 with none: proposed in 0 of
  20 such series. Against a 2026 with only a steady climb: proposed in 3 of 20, where its own
  boundaries fell near the frozen ones by chance. Day-of-week groups found on days with no
  weekly pattern: held in 0 of 100 such series. A pattern in all three years: proposed in 20 of
  20.

## Its effect size, and how to read it

For each Predictor, and each two neighbouring Periods, the held-out year gives the change in its
own units, the difference in the median of its weekly medians (for a category, of a level's
weekly share): "On 2026, volume's weekly median sits 2.9 orders higher in weeks 13 to 30 than in
weeks 1 to 12 (95% interval 2.8 to 3.0, block bootstrap of 12 and 18 weeks (each Period
resampled within itself), blocks of 2 weeks, 2,000 resamples, seed 2; p = 0.005, adjusted 0.005; n = 1,050 rows)". A Period under 10
weeks gets no interval. Each change has its own p-value, from shuffling the two Periods' weeks in
blocks, and those p-values are adjusted across every Predictor and pair by Benjamini-Hochberg
(see that entry), since many are tested at once. These changes are measured on a year the
Periods were not found on, so the search's choice of boundaries doesn't make them optimistic, as
it does the in-sample ones. The whole test reads: "Found on 2024 and 2025, the 3 recurring
Periods held on 2026, a year they were not found on: there, the weeks' mean distance to the
weeks of their own Period is 75% less than to all of 2026's weeks (distance: how differently
their Predictors are distributed), and 0 of 199 shuffles of 2026's weeks in blocks of 9 weeks
(how long neighbouring weeks stay alike in these rows, so the length can differ from one search
or Segment to another) did as well (the shuffles' median: 17% less; p = 0.005, seed 2), and
2026's own search put each boundary within 2 weeks of theirs." That is: the frozen Periods take
75% off one Period's cost on 2026; no shuffle of 2026's weeks, in runs of 9 neighbouring weeks,
took off as much, so p = (1 + 0) / (1 + 199) = 0.005; and 2026's own search put each boundary
within 2 weeks of theirs.

## What it can't tell you

Whether the Periods will recur next year: one held-out year is one more year, not a forecast. The
test holds or fails for all the Periods together, not for each boundary; the year's own
boundaries show which ones moved. A held-out 3-week Period has 3 weeks behind it, so its change
often shows a direction without the test being able to tell it from chance: that is a short
Period, not a Period shown absent. With two years, nothing here tests the Periods at all, which
is why they stay exploratory. And, as with every Period, it says when the Predictors changed, not
why.

## Going further

Finding on some data and testing on other data is the plain remedy for testing a hypothesis the
data suggested: the hypothesis is chosen without the data that judge it. The held-out year is the
held-out part of that split, by time, so the test runs forward as the business does. The
statistic is G = 1 − cost(frozen Periods) / cost(one Period) on the held-out year's distances,
each Period's cost being its weeks' distances to one another over twice its length, as the
search costs it. A shuffle reorders that year's weeks in blocks and keeps the frozen positions,
so what it measures against is a year whose weeks fall in no particular order beyond what
neighbouring weeks share; the year's own search adds the check that the boundaries, not only
some order, recur.

## Sources

- Wikipedia, "Testing hypotheses suggested by the data",
  en.wikipedia.org/wiki/Testing_hypotheses_suggested_by_the_data: test a hypothesis on data that
  weren't used to suggest it, such as a confirmation sample.
- Wikipedia, "Cross-validation (statistics)", en.wikipedia.org/wiki/Cross-validation_(statistics):
  judging what was chosen on one part of the data against a part it wasn't chosen on ("Holdout
  method"), and the caution that a single such split can mislead.
- Wikipedia, "Permutation test", en.wikipedia.org/wiki/Permutation_test: the p-value as the
  share of rearrangements whose statistic is greater than the one observed ("Method"), and
  exchangeability ("Limitations").
- Phipson, B., & Smyth, G. K. (2010). Permutation p-values should never be zero: calculating
  exact p-values when permutations are randomly drawn. Statistical Applications in Genetics and
  Molecular Biology, 9(1). Freely readable at arxiv.org/abs/1603.05766. The (b + 1) / (m + 1)
  form of the p-value (sections 5 and 6.2).
- Wikipedia, "Multiple comparisons problem", en.wikipedia.org/wiki/Multiple_comparisons_problem:
  why many p-values tested at once are adjusted together, as Benjamini-Hochberg does.
