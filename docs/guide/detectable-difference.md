# The detectable difference, power and equivalence (TOST)

Level: Black Belt
Kind: Method
Runs as: `intervals.detectable_difference_of`, `intervals.power_to_find`,
`intervals.means_are_alike`, `intervals.is_alike`
Source checked: yes

## What it is

When a test does not detect a difference, its rows may simply have been too few to see one.
The detectable difference says how large a difference those rows would have found: the
difference, in the Target's own units, that the test finds 80% of the time. A claim's figure
is read from the claim's own interval, so it needs nothing the Report doesn't already show.
The Run plan and the Segment table read it in their own ways, below.

When you state, before the run, the smallest difference that matters to the business, the
Report also gives each test's power to find that difference, and checks whether the groups
are alike: whether the data show, at 5%, that any difference between them is smaller than
the one you stated. That
check, the two one-sided tests (TOST), is the only way a Report says groups are alike. A
difference not detected never says so on its own.

The questions it answers: how large a difference could these rows have missed, and, with a
difference you said matters, are the groups alike within it?

## When the Toolbox runs or proposes it

Every claim the Report says was not detected gives its detectable difference beside its
interval, in every Workflow. It is figured at the level the claim is judged at: 1 minus the
run's confidence level (5% at 95%) for an exploratory finding, and Holm's level for a
declared hypothesis: the bar Holm's adjustment sets for the hypothesis's rank, such as 5% / 3
for the smallest p-value of three declared hypotheses. That is stricter, so its detectable
difference is larger: about 0.99 instead of 0.86 for the same 95% interval with a 0.6 half-width.

The Run plan gives, before anything is fitted, a figure for each Target that is a number or a
yes/no: the shift in the Target's mean from a fixed value that a two-sided test at the run's
confidence level would find 80% of the time, on its Validation rows (where models are ranked
and Segments read), and on the fewest Validation rows any group of a Grouping column holds,
the smallest Segment. It has no interval to read yet, so it reads the Target's standard
deviation on the Training rows, never the rows it will judge.

The Segment table gives each Segment's detectable difference in its `detectable_difference` column:
the shift in its 90th-percentile error that its rows would find 80% of the time in a two-sided test
at the run's level (5% at 95% confidence), read from that error's interval. A Segment whose figure
is more than twice the one on every row, or more than the Target's `smallest_difference` where the
Run file states one, is marked in the `few_rows` column, such as "wide interval: could only detect
12.5 or more", with what marked it in `few_rows_why`, and named in the Report's Segments section.
The two columns keep the names they had when the mark said "few rows".
The mark measures how wide that interval is, not how many rows the Segment has: few rows make one
wide, and so do errors that vary a lot, and a small `smallest_difference` can mark a Segment of
thousands of rows. It is kept in the table and the Report, never hidden. A yes/no Target's Segment
table has no such error, so it gets no figure and no mark.

The power and the TOST check run only where the Run file states, in its
`smallest_difference` key, a smallest difference that matters. For two means, TOST is
Welch's version, as statsmodels runs it; for any other measure, the groups are alike when the
whole 90% interval of the difference sits inside plus or minus the stated difference.

## What it assumes, and how the Toolbox checks

- **The interval is close to normal.** The detectable difference treats the interval's
  half-width as a fixed number of standard errors (1.96 at 95%). For a bootstrap interval
  that isn't symmetric, the half-width is half the distance between its ends, so the figure is a
  guide, not an exact bar. The Toolbox doesn't check or flag this. The Segment table reads
  each 90th-percentile error's interval the same way, at the run's level.
- **Each row is independent (the Run plan's figure).** The Run plan's standard error is
  Training's standard deviation over the square root of the rows, as if no two rows shared a
  Unit. Where rows of one customer, order or site move together, the rows hold less
  information than their count, and the true detectable difference is larger than the plan's.
  The Toolbox doesn't check this in the plan; the figures the Report gives later read the
  run's own intervals.
- **The difference was stated before the run.** Power to find a difference picked after
  seeing the data says nothing new. The Toolbox gives power only for the difference in the
  Run file, never for the estimate itself.

## Its effect size, and how to read it

Both figures are in the Target's units. For example: "Not detected: a difference in delivery
days between north and south. The estimate is 0.4 days (95% interval -0.2 to 1.0 days, n =
12,400), and the data are consistent with any value in that interval. With these rows, a
difference of 0.9 days or more would have been found 80% of the time; a smaller one could
be missed."

With a stated smallest difference of 1.5 days, the Report adds that a difference of 1.5 days
would have been found 99.8% of the time, and, if the 90% interval sits inside -1.5 to
1.5 days, that any difference is smaller than 1.5 days. The Report doesn't print that 90%
interval: TOST reads it, at 5% whatever the run's level, as Going further explains.

## What it can't tell you

A difference smaller than the detectable one may still be there: not detected is not the
same as none. Nor is the detectable difference a ceiling on the true one: the interval says which
values the data are consistent with, and it can hold values past the detectable difference. Of two
claims not detected, the one with the smaller detectable difference isn't the stronger evidence
that the groups are alike. Use it to judge whether the rows were too few, and the interval or TOST
for everything else. And alike means alike within the difference you stated, not identical; a
smaller stated difference may not be met by the same rows.

## Going further

A two-sided test at level alpha finds a true difference d with power about
`Phi(d / SE - z(1 - alpha / 2))`, where SE is the claim's standard error and Phi the normal
distribution's cumulative share. Setting the power to 80% gives the detectable difference
`SE x (z(1 - alpha / 2) + z(0.80))`, which is `SE x (1.96 + 0.84) = SE x 2.80` at 5%. The
half-width of a 95% interval is `1.96 x SE`, so the detectable difference is the half-width
times 2.80 / 1.96, about 1.43 times it.

Observed power, power worked out at the estimate itself, is never given: it is fixed by the
p-value and adds nothing to it (Hoenig and Heisey 2001). The same paper warns against reading a
detectable difference as evidence that groups are alike, which is why the Report gives it beside
the interval and leaves "alike" to TOST.

TOST runs two one-sided tests: that the difference is above minus the stated difference, and
that it is below plus it. Both passing at 5% is the same as the 90% interval sitting inside
the two bounds (Schuirmann's 1987 result), which is why a 90% interval, not a 95% one, decides it.

## Sources

- Hoenig, J. M. and Heisey, D. M. (2001), "The Abuse of Power: The Pervasive Fallacy of Power
  Calculations for Data Analysis", The American Statistician 55(1), 19-24,
  doi:10.1198/000313001300339897. That observed power is fixed by the p-value, that a detectable
  difference isn't evidence of likeness or a ceiling, and Schuirmann's (1987) result that a 90%
  interval inside the bounds is TOST at 5%.
- Lakens, D., Improving Your Statistical Inferences, chapter 9, "Equivalence Testing and Interval
  Hypotheses", lakens.github.io/statistical_inferences/09-equivalencetest.html. TOST, its 90%
  interval, and what "alike" does and doesn't say.
- The same book, chapter 8, "Sample Size Justification",
  lakens.github.io/statistical_inferences/08-samplesizejustification.html. Cohen's (1988) 80% power
  as a convention, and finding the difference given rows can detect.
- NIST/SEMATECH e-Handbook of Statistical Methods, 7.2.2.2 Sample sizes required,
  www.itl.nist.gov/div898/handbook/prc/section2/prc222.htm. The sum of the two z values that ties
  the rows, the spread and the shift a two-sided test finds; solved for the shift, it gives the
  formula above.
- statsmodels' documentation of `ttost_ind`,
  www.statsmodels.org/stable/generated/statsmodels.stats.weightstats.ttost_ind.html. The Welch
  version of TOST for two means, and its match with the 90% interval.
