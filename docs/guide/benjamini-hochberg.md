# The Benjamini-Hochberg adjustment

Level: Beyond
Kind: Method
Runs as: `intervals.benjamini_hochberg_adjusted`
Source checked: yes

## What it is

A way to screen many findings at once. Under the assumptions below, a 5% cutoff keeps the
expected share of false alarms among the findings kept at or below 5% across repeated runs.
The share can vary from run to run.

## When the Toolbox runs or proposes it

Explore uses one family per Target for the main tests of Predictors outside the declared
hypotheses and the tests of how the Target differs where a Predictor is missing. The tests
named in the Run file's suite are separate and have raw p-values. Tests of large misses form
one family per Segment table, which also counts every other group the scan scored. For
example, the large-miss tests for one Revenue model on Validation belong to one family. Tests
of held-out Period effects form one family per search.
In effects, the estimates for a Target form a family across graphs, Nodes, exposures and
Segments, with a separate family for estimates made on the Confirmation part.

## What it assumes, and how the Toolbox checks

That the tests are independent, or that they rise and fall together (positive dependence). The
Toolbox doesn't check this; Benjamini and Yekutieli (2001) show the procedure keeps its promise
under positive dependence, though not under every kind of dependence. The Toolbox refuses a
p-value outside 0 to 1.

## Its effect size, and how to read it

The Report gives the original p-value first and the adjusted p-value second, after the
effect, interval and row count. For example, "The mean order value for returning
customers was $12.50 higher (95% interval $4.40 to $20.60, n = 2,400; p = 0.003, 0.040 after
Benjamini-Hochberg over 40 tests)."

## What it can't tell you

Which of the findings kept are the false alarms. A finding kept by a screen is exploratory.
Declare it in the next Objective and check it on independent observations. If findings
from Confirmation guided the screen, use fresh data.

## Going further

Sort the m p-values from smallest to largest, multiply the one ranked k by m / k, and never let
one rise above the one ranked after it. Given 0.04, 0.01 and 0.02, the sorted 0.01, 0.02, 0.04
become 0.03, 0.03, 0.04. In Benjamini and Hochberg's (1995) own example of 15 p-values, it keeps
four under 0.05 where Holm's adjustment keeps three.

## Sources

- Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: a practical and
  powerful approach to multiple testing. Journal of the Royal Statistical Society B, 57(1),
  289-300. Freely readable from the first author's university page at
  www.math.tau.ac.il/~ybenja/MyPapers/benjamini_hochberg1995.pdf. The procedure (section
  3.1), and the example of 15 p-values the tests hold (section 3.2: four kept at 0.05, three
  by Bonferroni's).
- Wikipedia, "False discovery rate", en.wikipedia.org/wiki/False_discovery_rate. The false
  discovery rate, the procedure, and its control under positive dependence (Benjamini and
  Yekutieli 2001) but not under every dependence.
- statsmodels' documentation of `statsmodels.stats.multitest.multipletests`,
  www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html. The
  `method="fdr_bh"` the Toolbox calls.
