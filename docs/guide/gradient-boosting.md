# Gradient boosting

Level: Beyond
Kind: Method
Runs as: `suite_models: gradient_boosting`
Source checked: no

## What it is

A model that predicts by adding up many small trees, each fitted to what the trees before it
still missed. It finds bends, thresholds and Predictors that matter only together, which a
straight-line model can't, so on business data it often predicts better than they do. It gives
no coefficients: it predicts, and the explanatory model beside it (OLS, Logit, Poisson, or the
multinomial or ordered Logit, by the Target's type, each giving coefficients) explains.

## When the Toolbox runs or proposes it

explore always fits it for every Target, on the full and the pruned lists of Predictors (the
pruned list is what is left once the collinearity step has dropped Predictors that repeat each
other; see the entry on VIF pruning), with scikit-learn's HistGradientBoosting on a seeded
sample of at most 200,000 Training rows, stated with the fit. For a number Target it is fitted
on the absolute error, so it predicts the median, the value the misses are measured from; for a
count, on the Poisson loss; for yes/no and classes, it gives each class's chance. A category is
read as a category.

## What it assumes, and how the Toolbox checks

Little about the data's shape. It can fit the Training rows too closely; scikit-learn holds out
a tenth of them to stop adding trees once they stop helping, and the Toolbox judges it only on
the Validation part, which it never saw.

## Its effect size, and how to read it

None of its own: it is read by how far it misses on the Validation part, beside the other
models, and by its skill against the baseline. When its misses are clearly smaller than the
explanatory model's, with intervals apart, a bend or a pair of Predictors working together is
worth looking for. Its median miss has a small head start over OLS's, since it is fitted on the
absolute error the median miss measures, and OLS on the squared error.

## What it can't tell you

Which Predictor matters, or in which direction: it has no coefficients, and nothing here is
explained by it. Never read its Validation scores as its quality on new data once it has been
chosen on them; the chosen model is scored once on the Confirmation part for that.

## Going further

Each new tree is fitted to the gradient of the loss at the current predictions, and added with a
small weight (the learning rate). The histogram version bins each Predictor into at most 255
values first, which keeps memory at about a byte per value.

## Sources

- Wikipedia, "Gradient boosting": the method.
- scikit-learn's user guide, "Histogram-Based Gradient Boosting": the fit the Toolbox runs, its
  losses, categories and early stopping.
