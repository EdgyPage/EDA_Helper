# The KS statistic between the Split's parts

Level: Black Belt
Kind: Method
Runs as: `split.split_of`
Source checked: yes

## What it is

One of the checks that the parts of the Split match, for a number column. Draw each part's
cumulative curve: for every value, the share of the part's rows at or below it. The two-sample
Kolmogorov-Smirnov (KS) statistic is the widest vertical gap between the two curves, a share
from 0 to 1. 0 means the parts are spread exactly alike; 0.05 means that at no value do the
shares below it differ by more than 5 points. Unlike the standardized mean difference, it sees
a difference anywhere in the distribution: in the centre, the spread or one tail.

## When the Toolbox runs or proposes it

Whenever the Split is made, in prepare, for each number column the Split checks (never a
Target): the Training part against the Validation part, and against the Confirmation part. It
always runs, beside the standardized mean difference, and changes nothing by itself.

## What it assumes, and how the Toolbox checks

Only the rows with a value count; a part with none gives no value, shown as missing. The
Toolbox gives the statistic as a size and never its p-value: with tens of thousands of rows in
each part, a gap far too small to matter would give a tiny p-value. A column with many tied
values, such as a count, steps its curves in jumps, and the gap is read at those steps.

## Its effect size, and how to read it

It is itself the effect size, as a share of rows: "Order value: KS 0.02, Training against
Validation (60,000 and 20,000 rows)." Read it beside the standardized mean difference: a small
mean difference with a larger KS says the parts differ in spread or a tail, not in their centre.
There is no fixed flag for it in the Toolbox: compare it across columns and between the two
held-out parts. In a forward Split, a large value is drift over time, a finding.

## What it can't tell you

Where the gap is, or whether it matters for a model: a gap in a tail few rows reach can be as
wide as one in the centre. Look at the two parts' quantiles to see where it lies.

## Going further

With F1 and F2 the two parts' cumulative curves, the statistic is the largest |F1(x) - F2(x)|
over every value x. The Toolbox takes it from SciPy's `ks_2samp`, keeping only the statistic.
The test behind it compares two samples with no assumption about their distribution, which is
why it suits a check across every kind of number column.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 1.3.5.16 Kolmogorov-Smirnov Goodness-of-Fit
  Test, www.itl.nist.gov/div898/handbook/eda/section3/eda35g.htm. The statistic as the largest
  gap between two cumulative curves, there in its one-sample form, a sample against a stated
  distribution.
- Wikipedia, "Kolmogorov-Smirnov test", en.wikipedia.org/wiki/Kolmogorov%E2%80%93Smirnov_test.
  The two-sample statistic, the largest gap between the two samples' cumulative curves, each the
  share of rows at or below a value; that the two-sample test is a general nonparametric method,
  sensitive to differences in both the centre and the shape; that larger samples make it more
  sensitive; and that it applies with tied values.
- SciPy's documentation of `scipy.stats.ks_2samp`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html. The function the
  Toolbox calls, whose statistic is the largest absolute gap between the two samples' cumulative
  curves.
