# The partial correlation with binned adjustment

Level: Beyond
Kind: Method
Runs as: `graph_data.partial_correlation`
Source checked: yes

## What it is

A measure of how related two columns stay once other columns are held steady. A plain
correlation between staffing and late deliveries may come only from both rising in the busy
season; the partial correlation asks whether they are still related among days of the same
season. It is the test underneath the check of a drawn Causal graph and the search for one.

It answers "how strongly", as a size from 0 (unrelated once the others are held steady) to 1,
never "is it below 0.05": at a million rows a relationship far too weak to matter still gives a
tiny p-value, so the Toolbox shows a strength and compares it with a threshold instead. Unlike a
correlation, which runs from -1 to 1, the strength has no sign: whether the relationship runs up
or down isn't shown, since a category's levels have no up or down.

## When the Toolbox runs or proposes it

effects runs it, always: for the check of each drawn Causal graph, for the search, and wherever
the search can't run, for each drawn link. It isn't proposed and needs no Decision. Every test
reads one table of sums the Toolbox builds in a single pass over the rows of one part of the
Split, so a test takes a fraction of a millisecond however many rows there are.

## What it assumes, and how the Toolbox checks

- **Each column is put on one scale first.** A column being tested enters as its normal scores:
  each value is replaced by the point of the normal curve at its rank, so a skewed measure, an
  ordinal and a yes/no can be compared. A category with no order enters as one yes/no column for
  each of its levels but the most common (its 9 most common levels, and one for the rest).
- **A column held steady is held steady as a straight line and in steps.** It is split into
  its values when it has 10 or fewer, else into 10 bins of a tenth of its rows each (fewer when
  many rows share a value), and the tested columns are adjusted for a straight line in its
  normal scores with a jump at each bin's edge. The jumps remove most of any curve the
  held-steady column has on the tested columns, which a straight line alone would miss; the
  straight line removes what the column still does inside each bin, which jumps alone would
  leave (see "What it can't tell you").
- **Enough rows for the columns held steady.** Each bin costs a row's worth of information. A
  test with fewer than 30 rows left over, beyond the columns it reads, isn't measured, and says
  so.
- **Units and days.** The rows are one per Unit. A test that involves a Node with no Unit key,
  such as staffing per day, runs on one row per day instead, each Unit column's mean taken per day,
  and always holds steady the calendar: the trend over the dates (as a straight line and in 10
  bins), the season (the day of the year, in 10 bins) and the weekday. Otherwise 365 days of
  staffing would count as a million rows. A test that involves a later Node reads only the Units
  that reached it, and says how many.

## Its effect size, and how to read it

The strength is the partial correlation of the two columns' normal scores, or where a category
is tested, the largest correlation any mix of its levels reaches (the largest canonical
correlation). It comes with:

- its **interval** at the run's confidence level, from Fisher's z: about c / sqrt(n - k - 3)
  either side on Fisher's scale, where c is the normal's critical value at that level (1.96 at
  95%) and k counts the columns held steady (each bin's yes/no column and each straight line);
- the **noise floor**, the strength chance alone would reach at this many rows: about (sqrt(a) +
  sqrt(b)) / sqrt(n - k), where a and b count the columns on each side (so about 2 / sqrt(n) for two
  single columns);
- the **threshold** it is judged against: 0.02, or twice the noise floor where that is higher. 0.02
  is a chosen floor, not a law: a correlation of 0.02 shares 0.04% of the variation, and at that
  threshold the synthetic graphs the Toolbox was designed on were found with no false links, where
  0.05 missed a sixth of the real ones.

For example: "Pick and Pack stay related given Order: strength 0.120 (95% interval 0.114 to
0.126), among the 118,000 Units of the Training part that reached Pack, at or above the
threshold 0.02." A strength
of 0.12 means that what Order doesn't explain of the two still moves together, weakly. It is a
measure of how related they are, not of how much one changes the other: effects in business
units come from the effects Workflow's models.

## What it can't tell you

- **Not which one affects the other.** Two columns that stay related may both follow
  something nobody measured.
- **Not "no relationship".** A strength below the threshold means "below the threshold given
  these columns, by this test". The test sees what a straight line through the tested columns'
  normal scores shows; a U-shaped relationship between the two can be missed.
- **Steps alone would leave a little behind, so a straight line goes with them.** Within a
  bin, a column held steady still varies, most in the open-ended top and bottom bins. Where two
  tested columns both follow it strongly, bins alone would leave what it does inside each bin,
  which shows as a weak relationship: in simulated chains of two strong links (correlations
  of 0.7 and 0.8) at 400,000 rows, about 0.05 was left between the two ends given the middle,
  above the threshold, so a true graph would fail its own check. Holding the middle's normal
  scores steady as a straight line as well brings that to 0.0006 to 0.0025, below the noise
  floor at that many rows (about 0.003), and the same held in the Toolbox's test where the
  middle reaches the end through a curve. What a curve does inside one bin, beyond a straight
  line, can still be left behind. And several columns held steady at once are each
  removed on their own, so a pattern in how two of them combine, such as a weekend dip that
  grows with the trend, can be left behind too.
- **No verdict from one strength.** The interval says how precisely the strength is measured
  at this many rows; at a million rows it is narrow, and the doubt is the test's shape and its
  assumptions, not the sampling.

## Going further

The partial correlation of x and y given a set Z is the correlation of what least squares on
Z leaves of each. With Z entered as yes/no columns, one per bin, and its normal scores beside
them, that least squares is a step function plus a straight line in each held-steady column's
normal scores: a straight line with a jump at each bin's edge. The Toolbox reads every test off one
matrix of sums of cross-products of the basis columns (the constant, each column's normal
scores and each bin's yes/no column), built once per part of the Split; holding Z steady is a
Schur complement of that matrix, and the strength is the largest singular value of the
whitened block between the two tested sides. The rows cost one pass; the columns cost the
matrix's size, a few hundred square.

The normal scores are van der Waerden's: the normal quantile of rank / (n + 1). PC's results
carry over to data whose columns are each some monotone transform of normal ones when the
correlations are rank-based (Harris and Drton 2013). The noise floor follows from the largest
singular value of a random a × b matrix, which sits near (sqrt(a) + sqrt(b)) / sqrt(n); that
the formula carries over to canonical correlations after the adjustment is an approximation
made for the Toolbox, checked only against strengths measured on synthetic data where the
columns were truly unrelated.

## Sources

- Wikipedia, "Partial correlation" (en.wikipedia.org/wiki/Partial_correlation): the
  definition through regression residuals, and the test through Fisher's z with standard error
  1 / sqrt(n - |Z| - 3).
- Wikipedia, "Fisher transformation" (en.wikipedia.org/wiki/Fisher_transformation): the
  interval on Fisher's scale.
- Wikipedia, "Van der Waerden test" (en.wikipedia.org/wiki/Van_der_Waerden_test): normal
  scores, the normal quantile of rank / (n + 1).
- Wikipedia, "Canonical correlation" (en.wikipedia.org/wiki/Canonical_correlation): the
  largest correlation between mixes of two sets of columns.
- Harris, N., & Drton, M. (2013). PC algorithm for nonparanormal graphical models. Journal of
  Machine Learning Research, 14, 3365-3383. Freely readable at
  jmlr.org/papers/v14/harris13a.html. That the PC algorithm's consistency carries over to
  Gaussian copula (nonparanormal) data when the correlations are rank-based.
- Kalisch, M., & Bühlmann, P. (2007). Estimating high-dimensional directed acyclic graphs with
  the PC-algorithm. Journal of Machine Learning Research, 8, 613-636. Freely readable at
  jmlr.org/papers/v8/kalisch07a.html. Why a fixed threshold on the strength, not a
  p-value, at this many rows: their assumption (A4) that every partial correlation that isn't
  zero stays above a floor.
- Wikipedia, "Marchenko–Pastur distribution"
  (en.wikipedia.org/wiki/Marchenko%E2%80%93Pastur_distribution): the edge of a random
  matrix's eigenvalues, σ²(1 + √(m / n))², from which the noise floor's form was borrowed. The
  floor itself is an approximation made for the Toolbox, as said above, not a source's
  result.
