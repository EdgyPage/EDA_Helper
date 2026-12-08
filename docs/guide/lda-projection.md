# LDA projection for class Targets

Level: Black Belt
Kind: Method
Runs as: `reduction.reduction_folds_of`, `reduction.fit_reduction`
Source checked: yes

## What it is

Linear discriminant analysis (LDA) can combine Predictors into scores that separate classes.
For example, it can use staffing and distance to place early, on-time and late deliveries
farther apart. These scores can become the inputs to a model.

## When the Toolbox runs or proposes it

A guided search that uses this projection can try it for a Target with at least three
classes.

## What it assumes, and how the Toolbox checks

The method measures distances using the spread shared across classes. Its scores may help
less when classes have very different spreads. Each fit needs complete rows and at least
three observed classes with differences in their Predictor means. When it scores Training
rows, the fitting rows leave out the entire Unit being scored, using the Split's Unit
grouping. If a Unit is a customer, the projection for one customer's deliveries learns
from other customers' Training rows. A missing value, an infinite number or an unfamiliar
category level in scored rows gives missing component scores.

## Its effect size, and how to read it

For three classes the projection can give up to two scores per row. Loadings are the weights
on standardized numbers or weighted level indicators that produce each score. Compare
the prediction performance of the model using those scores with the plain fit on Validation.

## What it can't tell you

A component position alone cannot give a class chance or tell what would happen if a
Predictor changed. Classes well separated in Training can overlap on new rows.

## Going further

The Toolbox finds directions with the largest share of total variation between the class
centers, weighting the centers by their Training shares. Directions can separate the
classes even when they show no spread within a class. The fit keeps up to one fewer
directions than classes. The class centers and fit matrix both use memory. If the fit would
exceed its memory limit, use fewer Predictors or Predictor category levels, or leave the
projection out.

## Sources

- scikit-learn, "Linear and Quadratic Discriminant Analysis", sections 1.2.3 and 1.2.5,
  scikit-learn.org/1.5/modules/lda_qda.html, describes the projection onto class centers
  after scaling by the spread within classes.
