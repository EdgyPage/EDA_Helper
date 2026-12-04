# GVIF, the generalized VIF

Level: Beyond
Kind: Method
Runs as: `collinearity.vif_table`
Source checked: yes

## What it is

The VIF of a category Predictor. A model takes a category as one 0/1 column for each level but
the first, and each of those columns' own VIF changes with which level is left out, so it means
nothing alone. Fox and Monette's generalized VIF measures the whole category's overlap with the
other Predictors at once, the same whichever level is left out. For a number, or a yes/no column,
it is the ordinary VIF.

## When the Toolbox runs or proposes it

explore's collinearity step gives it for every category Predictor, beside the numbers' VIFs, from
the Predictors alone, never a Target. It always runs. Yes/no and ordered categories are taken as
categories here. Its value on a VIF's scale is what the flag at 5 and the pruning at 10 read.

## What it assumes, and how the Toolbox checks

The same as the VIF. A level with no rows among the rows every Predictor has takes no column; a
category left with one level is refused, since it holds one value.

## Its effect size, and how to read it

The VIF table gives three numbers: the GVIF; the GVIF raised to 1 / (2 df), df being the
category's 0/1 columns, as Fox and Monette suggest for comparing Predictors of different sizes,
on the scale of the square root of a VIF; and its square, the GVIF raised to 1 / df, on a VIF's
own scale. "site (3 levels, df 2) has a GVIF of 4.4": 4.4 raised to 1 / 4 is 1.45, and raised to
1 / 2 is 2.1, below the flag. Read the last as you would a number's VIF.

## What it can't tell you

Which of the category's levels overlap with what. Putting the GVIF on a VIF's scale and holding
it to 5 and 10 is a convention borrowed from the VIF, not something Fox and Monette derived.

## Going further

With R the correlation matrix of every Predictor's columns, R11 the category's block and R22 the
rest's, `GVIF = det(R11) det(R22) / det(R)`. The Toolbox works it out as `det(R11)` times the
determinant of the category's block of R's inverse, which is the same number and, for a single
column, is the VIF on the inverse's diagonal. Where some Predictors are an exact copy or sum of
others, R has no inverse; those Predictors get an endless GVIF, and the others' come from R's
pseudo-inverse, which leaves the exact dependency out.

## Sources

- R's car manual page for `vif`, search.r-project.org/CRAN/refmans/car/html/vif.html.
  Generalized VIFs (Fox and Monette 1992) for terms of more than one df, read as the inflation in
  size of the confidence region for the term's coefficients, and GVIF^(1/(2 df)) to adjust for
  the number of coefficients in the term.
- The car package's source, R/vif.R, as CRAN's read-only mirror on GitHub holds it,
  raw.githubusercontent.com/cran/car/master/R/vif.R. The GVIF computed as
  `det(R[subs, subs]) det(R[-subs, -subs]) / det(R)`, from the correlations of the coefficients,
  which gives the same number as the formula below from the Predictors' correlations.
- R's glmtoolbox manual page for `gvif.lm`,
  search.r-project.org/CRAN/refmans/glmtoolbox/html/gvif.lm.html. That the GVIF of a term of
  one df is the VIF.
- The Statistics guide's VIF entry, for the thresholds and their source.
