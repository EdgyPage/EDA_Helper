# Which Six Sigma statistical tests, and when each applies

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/06-six-sigma-tests` (f4ba257), file `.scratch/eda-helper-v1/research/06-six-sigma-tests.md`

## Question

AFK. Catalogue the hypothesis tests and analyses a Six Sigma Green Belt and Black Belt body of knowledge uses for existing data (not designed experiments, not capability): one-sample, two-sample and paired t; one- and two-way ANOVA; Welch's; Mann–Whitney, Wilcoxon, Kruskal–Wallis, Mood's median; chi-square and Fisher's exact; one and two proportions; Levene, Bartlett, F for variances; Anderson–Darling, Shapiro–Wilk, Ryan–Joiner for normality; correlation and regression as Six Sigma teaches them; multi-vari; and control charts (I-MR, X̄-R, X̄-S, p, np, c, u), which need time order but no spec limits. For each: the question it answers, the data types of Target and Predictor it takes, its assumptions and how they're checked, the effect size reported with it, the usual decision tree (which test when), and the scipy or statsmodels function at the versions ticket 01 records (or note if none exists). Cite ASQ's Body of Knowledge, NIST/SEMATECH e-Handbook, and the libraries' own docs.

## Answer

Resolved by research, 2026-12-03, against SciPy 1.18 and statsmodels 0.15.

- **What ASQ names:** the 2022 Green and Black Belt bodies of knowledge name paired t, F,
  ANOVA, chi-square, tests of means, variances and proportions, goodness of fit, r with its
  CI, regression with residual analysis, multi-vari (Green Belt) and the control charts (X̄-R,
  X̄-S, I-MR, p, np, c, u, median, short-run, moving average). No nonparametric test, Welch,
  Levene, Bartlett or named normality test: those are NIST and Minitab practice. The 2014/2015
  BoK text couldn't be read.
- **Decision tree:** a grid of Target type by Predictor type; equal variances, pairing,
  outliers and normality pick within a cell, each branch cited (Kruskal–Wallis over Mood's
  median without outliers; Levene over Bartlett off normality; X̄-R to subgroups of ~10, X̄-S
  above).
- **Gaps to write:** Ryan–Joiner (none, and Minitab's p-value method is half-documented); F
  for two variances and chi-square for one (a few lines on SciPy's distributions); every
  control chart (numpy from NIST's formulas, with a cited constants table); multi-vari (a
  chart, drawn by hand).
- **Effect sizes:** statsmodels has Cohen's f², h and probability of superiority; SciPy has
  Cramér's V and CIs for mean differences and correlations. Cohen's d, η², ω² and any effect
  size for Kruskal–Wallis must be written.
- **Version floors:** Welch ANOVA and Games–Howell in SciPy need 1.16; Fisher's exact beyond
  2×2 needs 1.15; Anderson–Darling p-values need 1.17 (old attributes go in 1.19);
  Games–Howell in statsmodels needs 0.15, which also makes `formulaic` a required dependency;
  SciPy 1.18 needs Python 3.12+ and NumPy 2. Ticket 01 decides what's usable.
- **Defaults to set on purpose:** SciPy's t-test and ANOVA assume equal variances, statsmodels'
  ANOVA defaults to Welch. SciPy's Mann–Whitney tests "same distribution"; calling it a test
  of medians needs a same-shape caveat.
- **No plotting library is installed:** consistent with ticket 11's own-SVG recommendation.
- **For ticket 17:** call non-ASQ tests "Six Sigma practice" or not; Welch always or
  Levene-chosen; when to switch to rank tests; Anderson–Darling or Shapiro–Wilk; which effect
  sizes, and small/medium/large labels or not; post-hoc pairwise tests; ANOVA SS type for
  unbalanced data; control-chart run rules and subgroups; minimum versions.
