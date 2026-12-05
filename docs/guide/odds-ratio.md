# Odds ratio

Level: Black Belt
Kind: Method
Runs as: `effect_sizes.odds_ratio`
Source checked: yes

## What it is

For a yes/no Target, the odds of yes in one group over the odds of yes in another. The odds are
yes against no: 20% yes is odds of 1 to 4, or 0.25. An odds ratio of 2 means the odds of yes are
twice as high in the first group; 1 means the same.

## When the Toolbox runs or proposes it

explore's test grid gives it second, after the difference in shares, for a yes/no Target against
a Predictor with two levels. It is also the scale a logistic model's coefficients are read on.

## What it assumes, and how the Toolbox checks

Each group's rows are independent of each other. Each value must be yes or no, or the Toolbox
refuses. Which estimate and interval the Toolbox gives depends on the smallest of four counts:
each group's count of yes and its count of no (the four cells of the two-by-two table). The
claim names the interval it used.

- **A group with under 10 yes or under 10 no: the exact interval.** The Toolbox gives the
  conditional maximum likelihood estimate with Fisher's exact interval. "Conditional" means it
  treats each group's size and the total count of yes as they were seen, as Fisher's exact test
  does. The interval keeps at least its stated confidence for small groups, by being wider
  where it must, and still works for a group where every value is yes, or every one no.
- **Each group with 10 or more yes and 10 or more no: Woolf's log interval.** The Toolbox gives
  the sample odds ratio with Woolf's interval, worked out on the log of the odds ratio, which is
  close to normal once every count is this large. The two estimates and intervals come close
  there, and closer as the counts grow. The exact interval is a numerical search that grows
  slow as the counts grow, so on a large table it can take minutes, while Woolf's takes a
  moment at any size. The cut-off of 10 is the Toolbox's own rule of thumb: the sources say only
  that Woolf's interval fails when a count is very small.

The Toolbox's rule for small or skewed groups, which makes some other intervals by resampling
the rows (a bootstrap) when a group is under 30 rows or skewed, doesn't apply here: the odds
ratio's interval is always one of these two.

## Its effect size, and how to read it

"Returns run 4 percentage points higher at the north site (12% against 8%, n = 2,400); the odds
of a return are 1.6 times as high there (95% interval 1.2 to 2.1, Woolf's log interval)." Read
the shares and points first: an odds ratio always reads further from 1 than the ratio of the two
shares (12% over 8% is 1.5), and the more common yes is, the larger that gap grows.

## What it can't tell you

How many more yeses to expect: that is the difference in shares.

## Going further

With a and b the first group's yes and no, and c and d the second's, the sample odds ratio is
`(a d) / (b c)`. Woolf's interval is `exp(ln(a d / (b c)) ± z × sqrt(1/a + 1/b + 1/c + 1/d))`,
with z the normal quantile for the confidence level (1.96 at 95%). For 56 and 14 against 48 and
32, the sample odds ratio is 2.67 and its 95% interval 1.28 to 5.57; the same table's exact
interval is 1.21 to 6.04, around a conditional estimate of 2.65. With small counts the log of
the odds ratio is far from normal and Woolf's interval can mislead, which is why the Toolbox
keeps the exact interval for small counts.

The conditional estimate is a little closer to 1 in small tables, and its exact interval comes
from Fisher's exact test. The Toolbox's own software checks hold it to Fisher's tea-tasting
table, 3 and 1 against 1 and 3, the example on R's `fisher.test` page: the conditional estimate
is 6.408, against a sample odds ratio of 9.

## Sources

- Wikipedia, "Odds ratio", en.wikipedia.org/wiki/Odds_ratio. The measure, the sample odds ratio
  `(a d) / (b c)`, the conditional maximum likelihood estimate that conditions on the table's
  margins as Fisher's exact test does, and that the odds ratio reads larger than the ratio of
  shares when yes is common; and, under "Statistical inference", the standard error of the log
  odds ratio, `sqrt(1/a + 1/b + 1/c + 1/d)`, the interval worked out on the log scale, and that
  it gives no meaningful result when a cell count is very small.
- R's manual page for `fisher.test`, search.r-project.org/R/refmans/stats/html/fisher.test.html.
  The conditional maximum likelihood estimate in place of the sample odds ratio, its interval,
  and the tea-tasting table, 3 and 1 against 1 and 3.
- SciPy's documentation of `scipy.stats.contingency.odds_ratio`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.contingency.odds_ratio.html. The
  conditional estimate and its exact interval, and the sample odds ratio's interval from the
  log odds ratio taken as normal with standard error `sqrt(1/a + 1/b + 1/c + 1/d)`, both of
  which the Toolbox calls.
