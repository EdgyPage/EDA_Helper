# Holm's adjustment

Level: Black Belt
Kind: Method
Runs as: `intervals.holm_adjusted`
Source checked: yes

## What it is

A way to keep the chance of even one false alarm low when several hypotheses are tested
together. With ten independent tests whose null hypotheses are all true, a 5% false-alarm
chance per test gives about a 40% chance of at least one false alarm. At a 5% cutoff, Holm's
adjustment keeps that chance at or below 5% for the whole family. It flags at least as many
findings as Bonferroni's adjustment.

## When the Toolbox runs or proposes it

Explore uses it for tests of hypotheses written into the Objective before the run saw its
results. Each Target has its own family. The family includes the main test of each Predictor
named in a declared hypothesis for that Target. For example, three hypotheses declared for
Revenue make one family of three main tests. A rank test run beside one of them is a check.

## What it assumes, and how the Toolbox checks

Nothing about how the tests depend on each other. The Toolbox refuses a p-value outside 0 to 1.

## Its effect size, and how to read it

The Report gives the original p-value first and the adjusted p-value second, after the
effect, interval and row count. For example, "Revenue at
the south site is $18 higher a day (95% interval $9.50 to $26.50, n = 1,200; p = 0.004, 0.012
after Holm's adjustment over 3 declared hypotheses)."

## What it can't tell you

Whether an effect is large enough to matter: read the effect and its interval for that.

## Going further

Sort the m p-values from smallest to largest. Multiply the smallest by m, the next by m - 1, and
so on, and never let one fall below the one before it (Holm 1979). Given 0.04, 0.01 and 0.02,
the sorted 0.01, 0.02, 0.04 become 0.03, 0.04, 0.04. In Benjamini and Hochberg's (1995) example
of 15 p-values, Holm's adjustment keeps the three smallest under 0.05.

## Sources

- Wikipedia, "Holm-Bonferroni method", en.wikipedia.org/wiki/Holm%E2%80%93Bonferroni_method.
  Holm's (1979) procedure, its adjusted p-values, its control of the chance of any false alarm
  with no assumption about how the tests depend, and that it is always at least as powerful as
  Bonferroni's.
- Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: a practical and
  powerful approach to multiple testing. Journal of the Royal Statistical Society B, 57(1),
  289-300. Freely readable from the first author's university page at
  www.math.tau.ac.il/~ybenja/MyPapers/benjamini_hochberg1995.pdf, section 3.2. The example of 15
  p-values.
- statsmodels' documentation of `statsmodels.stats.multitest.multipletests`,
  www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html. The
  `method="holm"` the Toolbox calls.
