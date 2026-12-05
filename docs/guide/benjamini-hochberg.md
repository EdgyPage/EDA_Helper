# The Benjamini-Hochberg adjustment

Level: Beyond
Kind: Method
Runs as: `intervals.benjamini_hochberg_adjusted`
Source checked: yes

## What it is

A way to screen many findings while keeping the expected share of false alarms among those kept
low. Holm's adjustment keeps the chance of even one false alarm under 5%, which over hundreds of
Predictor and Segment comparisons flags very few findings. Benjamini-Hochberg instead keeps the
expected share of false alarms among the findings kept under 5%: of 20 findings kept, about one
may be a false alarm.

## When the Toolbox runs or proposes it

Over every finding of a run that answers no declared hypothesis: each Target's Predictors in
explore's test grid, Segments' gaps, and the differences between Periods. The effects Workflow
also uses it on each Node's estimates across the groups of a Grouping column or of Periods. The
family is one Objective's findings. It always runs.

## What it assumes, and how the Toolbox checks

That the tests are independent, or that they rise and fall together (positive dependence). The
Toolbox doesn't check this; Benjamini and Yekutieli (2001) show the procedure keeps its promise
under positive dependence, though not under every kind of dependence. The Toolbox refuses a
p-value outside 0 to 1.

## Its effect size, and how to read it

It leaves every effect size and interval as it was. The Report shows the raw and the adjusted
p-value beside each effect: "...p = 0.003, 0.04 after Benjamini-Hochberg over 40 findings."

## What it can't tell you

Which of the findings kept are the false alarms. A finding kept by a screen is exploratory:
confirm it on the Confirmation part (the rows kept back from every model until the last step),
or declare it in the next Objective.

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
