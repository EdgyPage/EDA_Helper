# Factor analysis of mixed data (FAMD)

Level: Black Belt
Kind: Method
Runs as: `reduction.fit_reduction`
Source checked: yes

## What it is

FAMD is a way to create components from number and category Predictors together. A delivery
model might represent travel time and the delivery site in the same component. Each
component assigns one score per row, just as in principal component analysis (PCA).

## When the Toolbox runs or proposes it

A guided search that tries PCA for number Predictors can try FAMD under the same rules
for mixed Predictors. Compare a model fitted on the FAMD scores with the plain fit on
Validation.

## What it assumes, and how the Toolbox checks

The fitting rows need complete Predictor values and some variation among the Predictors.
FAMD learns the number centers and scales and the category levels and their shares from the
fitting rows. A later row with a missing value, an infinite number or an unfamiliar level
receives missing component scores.

## Its effect size, and how to read it

The Toolbox keeps the fewest components that capture at least 90% of the spread in the
weighted fitting data. The loadings give the score weight for each standardized number and
each weighted level indicator. For example, delivery site can have a different weight for
east and west on the same component.

## What it can't tell you

How much switching a delivery's site would change its Target. FAMD describes variation
among the Predictors, including contrasts between levels.

## Going further

For a site with east on one quarter of the fitting rows, the east indicator is 1 for east and
0 otherwise. Subtract its Training share of 0.25 and divide by the square root of 0.25.
Each number Predictor is centered and scaled to unit variance. The Toolbox uses the same
decomposition and variance rule as PCA on these weighted inputs.
Each category level observed in the fitting rows adds a term to the fit's matrix. If the
fit would exceed its memory limit, use fewer Predictors or Predictor category levels, or
leave FAMD out.

## Sources

- Pagès (2004), "Analyse factorielle de données mixtes", Revue de Statistique Appliquée
  52(4), pp. 93–111, numdam.org/article/RSA_2004__52_4_93_0.pdf, explains the
  standardized number and weighted category representation.
