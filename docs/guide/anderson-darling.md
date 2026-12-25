# Anderson-Darling statistic, read as a size

Level: Black Belt
Kind: Method
Runs as: `suite_distributions.fits_of`
Source checked: yes

## What it is

A number that says how far a column's values are from a fitted distribution, paying most
attention to the tails. It compares two curves: the share of values at or below each point
(the values' own cumulative curve) and the fitted distribution's chance of a value at or below
that point. The statistic, written A², adds up the squared gaps between the two curves, with
the gaps in the tails weighted most. A² of 0 would mean the two curves match exactly; the larger
A², the worse the fit. The Toolbox reads it as a size of the misfit and never turns it into a
p-value.

## When the Toolbox runs or proposes it

explore's distributions step gives A² for every distribution it fits to a numeric or integer
column, before and, if prepare transformed it, after its transform, on the same stated, seeded
sample of at most 200,000 rows. It always runs, beside the Q-Q plot and the AIC rank. It changes
nothing and proposes nothing. A transform can move values to zero or below (the log of a value
under 1 is negative), and then the distributions that take only values above zero aren't fitted
after it.

## What it assumes, and how the Toolbox checks

It compares the values with a distribution whose parameters were fitted to those same values,
which makes A² smaller than it would be against a distribution fixed in advance. A test would
have to correct its critical values for that, differently for each distribution, which is one
reason the Toolbox shows no p-value. Read as a size, the shrinking matters little: even a
correct fit with its parameters known in advance gives an A² above about 2.5 only 1 time in
20, so the shrinking is a matter of a unit or two, small beside the hundreds or thousands a
poor fit on many rows gives. It matters only between fits that are close anyway, where the
Q-Q plot and AIC decide. The rows
are taken as independent of one another, which the Toolbox can't check.

## Its effect size, and how to read it

The Report gives two numbers for each fit:

- **A²**, the statistic. It grows with the rows for the same misfit: the same gap between the
  curves gives about four times the A² on four times the rows. So compare it only between the
  fits of one column on one sample, where the rows are the same: the lower, the closer.
- **A² per row**, A² divided by n. It doesn't grow with the rows, so it can be set beside the
  same measure on another column, or before and after a transform, once both have thousands of
  rows: even a correct fit gives an A² of a unit or two, so a short column's A² per row looks a
  little worse.

Read A² with the other two judges, never alone:

- **The Q-Q plot**: the fitted distribution's quantiles across, the values' quantiles up, at
  100 points from the 0.5th to the 99.5th percentile. A straight line is a close fit; a bend at
  one end shows a tail longer or shorter than the fit's. The Q-Q correlation, the correlation
  of those 100 pairs, is 1 for a straight line. For counts, the fitted quantiles step from one
  whole number to the next, so the correlation runs a little lower than a continuous fit as
  close would give.
- **The AIC rank**: each fit's Akaike information criterion, twice its parameters less twice its
  log likelihood. The likelihood is the chance the fitted curve gives the values seen (for a
  continuous column, its density), so the closer the fit, the higher it is; its log is
  used since the chance itself is too small to hold. AIC is a score for fit that charges for
  each parameter. Lower is better; only the difference between two fits of the same values means
  anything. A difference of a few points is close to a tie. Continuous fits and count fits are
  ranked apart: a count fit's likelihood is a chance between 0 and 1, while a continuous fit's
  is a density, whose size depends on the column's units, so the two can't be compared.

Beside the fits, the Report gives the column's skew on the same sample: 0 for a symmetric
column, above 0 for a long right tail, below 0 for a long left one.

For example: "Order value, 200,000 of 1,250,000 rows (seed 7): the lognormal fits best by AIC,
the gamma 41 behind; the lognormal's A² is 12 (0.00006 per row) against the normal fit's 9,800
(0.049 per row), and its Q-Q correlation is 0.999."

## What it can't tell you

Whether the values came from the distribution. Real columns rarely follow a textbook curve
exactly, and with 200,000 rows a test can reject a curve for a gap too small to matter, which is
one reason the Toolbox shows no p-value. A² can't say which tail misfits either: the Q-Q plot
shows that. And a column's own shape says little about whether a model is sound, since a model's
assumptions are about its errors, not the raw column.

## Going further

The statistic is n times a weighted squared distance between the two curves:
`A² = n ∫ (S(x) - F(x))² / (F(x) (1 - F(x))) dF(x)`, where S is the values' cumulative share and
F the fitted one. Dividing by n leaves the distance itself, which is A² per row. For continuous
values, with the values sorted y_1 to y_n, it is worked out as
`A² = -n - Σ (2i - 1) / n × [ln F(y_i) + ln(1 - F(y_(n+1-i)))]`, the formula NIST gives, each
log taken straight from the distribution's own log functions so the far tails keep their
precision. A value so far out that its chance is too small to hold counts as the smallest chance
a computer holds, about e^-708, so a far-off value gives a large A² rather than an endless one.

For counts (Poisson, negative binomial), the integral becomes a sum over the counts 0 to the
largest value, each weighted by its fitted chance p_j:
`A² = n Σ (S_j - F_j)² p_j / (F_j (1 - F_j))`. A count whose F_j (1 - F_j) is too small to hold
adds nothing. The sum stops at the largest value seen: the counts beyond it would add a little
more, about n q² / 2 for q the fitted chance above the largest value, which is small wherever
the fit reaches that far (a few hundredths of a percent of A² on 200,000 rows in the Toolbox's
own trials, about 1.5% on 50 values). Choulakian, Lockhart and Stephens (1994) carried this
family of statistics to counts, with the same integral.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.5.14 Anderson-Darling Test,
  www.itl.nist.gov/div898/handbook/eda/section3/eda35e.htm. The formula from the sorted
  values, that its critical values depend on the distribution tested, and its weight on the
  tails.
- Wikipedia, "Anderson-Darling test", en.wikipedia.org/wiki/Anderson%E2%80%93Darling_test. The
  definition as n times a distance between the curves weighted by 1 / (F (1 - F)), that a
  family with fitted parameters needs its own critical values, and the 5% critical value of
  about 2.5 with nothing fitted.
- Arnold, T. B., & Emerson, J. W. (2011). Nonparametric goodness-of-fit tests for discrete null
  distributions. The R Journal, 3(2), 34-39. Freely readable at
  journal.r-project.org/articles/RJ-2011-016. The same integral form of A² for counts, after
  Choulakian, Lockhart and Stephens (1994).
- Wikipedia, "Akaike information criterion",
  en.wikipedia.org/wiki/Akaike_information_criterion. AIC = 2k - 2 ln L, compared only between
  fits of the same data, and how a difference is read.
- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.3.24 Quantile-Quantile Plot,
  www.itl.nist.gov/div898/handbook/eda/section3/qqplot.htm. Reading a Q-Q plot.
