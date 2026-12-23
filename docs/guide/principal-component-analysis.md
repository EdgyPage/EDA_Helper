# Principal component analysis (PCA)

Level: Black Belt
Kind: Method
Runs as: `reduction.fit_reduction`
Source checked: yes

## What it is

PCA replaces number Predictors with combined scores called components. The first component
captures the most spread across Training rows. Each following component captures as much of
the remaining spread as possible. For example, when temperature and pressure usually rise
together, a component can capture that shared pattern.

## When the Toolbox runs or proposes it

A guided search that uses PCA can try it for k-nearest neighbours, naive Bayes, the linear
SVM, LDA and QDA. Generalized linear models qualify when a Training variance inflation
factor (VIF) exceeds 10 or the number of model terms exceeds 100. VIF measures how much
a Predictor overlaps with the other Predictors. Compare the variant with the plain fit
on Validation. For mixed Predictors, FAMD uses the same eligibility rules.

The guided search's `reduced` list for k-nearest neighbours has a rule of its own. It is
offered where that model's design has more than 15 columns, a category's 0/1 columns among
them. The count of components is the rows' intrinsic dimension rounded up (see "Intrinsic
dimension (TwoNN)"), or the count that captures 90% of the variance if that is fewer.

## What it assumes, and how the Toolbox checks

PCA needs complete numeric fitting rows and some variation among the Predictors. It centers
and scales each Predictor on the fitting rows, so a change from degrees Fahrenheit to degrees
Celsius leaves its contribution on the same scale. Later rows use the same centers, scales,
and weights. A missing or infinite number in a later row gives missing component scores.

## Its effect size, and how to read it

Outside the `reduced` list, the Toolbox keeps the fewest components that capture
at least 90% of Training variance.
For example, if the first component accounts for 92% of the variance in standardized
temperature and pressure, the fit keeps one component. Its loading for each Predictor is
the weight on one Training standard deviation of that Predictor in the component score.

## What it can't tell you

The retained variance describes Predictor spread. The Target plays no part, so a component
capturing little Predictor spread can still help predict the Target.

## Going further

The Toolbox accumulates the products of standardized Predictor values in batches. Singular
value decomposition of the accumulated matrix gives the score directions without holding
all standardized rows in a second table. If the fit would exceed its memory limit, use
fewer Predictors or leave PCA out.

## Sources

- Jolliffe and Cadima (2016), "Principal component analysis: a review and recent
  developments", doi:10.1098/rsta.2015.0202, sections 2(a) and 2(c)(i), describes the
  decomposition, variance captured and PCA on standardized data.
