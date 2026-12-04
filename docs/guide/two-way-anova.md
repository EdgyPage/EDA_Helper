# Two-way ANOVA

Level: Black Belt
Kind: Method
Runs as: `suite_tests.two_way_anova`
Source checked: yes

## What it is

The ANOVA of a number Target by two category Predictors at once, such as revenue by site and by
weekend: it asks, for each Predictor, whether its levels' means differ once the other Predictor
is allowed for, and, when asked, whether the two together do something neither does alone (their
interaction).

## When the Toolbox runs or proposes it

Only when the Run file names the two Predictors: the test grid tests each Predictor on its own,
and doesn't run this by default. The interaction is tested only when the Run file asks for it
too.

## What it assumes, and how the Toolbox checks

- **Rows independent**, and the model's leftover spread about alike in every cell and close to
  a normal distribution. Not checked here; read the residuals beside it.
- **Unbalanced data**: business data seldom hold the same number of rows in every pair of
  levels. With unbalanced data the order of the Predictors changes the classic (Type I) sums of
  squares, so the Toolbox uses Type II: each Predictor measured after the other, so their order
  doesn't matter. Type III, which depends on how the levels are coded, isn't used.
- **No interaction by default**: Type II measures each Predictor with the interaction left out.

## Its effect size, and how to read it

Partial eta squared for each term: the share of the spread left after the other terms that the
term takes. No interval is made for it, which the outcome says. "Revenue by site and weekend:
site, partial eta squared 0.028; F = 17.1, df = 2 and 1,196, p = 0.00000005, n = 1,200." For the
size in dollars, read the one-way tests' gaps.

## What it can't tell you

Why the levels differ. An interaction it doesn't test is not "not there".

## Going further

Type II's sum of squares for a Predictor is the drop in the residual sum of squares when it is
added to a model that already holds the other Predictor; the interaction's is the drop when it
is added to the model with both. Each F is the term's mean square over the full model's residual
mean square. The Toolbox fits these by least squares itself, and its own software checks hold F,
df and p to statsmodels' `anova_lm(..., typ=2)`.

## Sources

- statsmodels' documentation of `statsmodels.stats.anova.anova_lm`,
  www.statsmodels.org/stable/generated/statsmodels.stats.anova.anova_lm.html. Types I, II and
  III: Type I's dependence on the terms' order in unbalanced data, Type II for when the
  interaction is absent or not of first interest, and Type III's dependence on the coding.
- NIST/SEMATECH e-Handbook of Statistical Methods, 7.4.3 Are the means equal?,
  www.itl.nist.gov/div898/handbook/prc/section4/prc43.htm. The two-way ANOVA's questions: each
  factor's means, and their interaction.
- Wikipedia, "Two-way analysis of variance",
  en.wikipedia.org/wiki/Two-way_analysis_of_variance. Unbalanced designs, the types of sums of
  squares, and the interaction.
