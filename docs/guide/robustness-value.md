# The robustness value

Level: Beyond
Kind: Method
Runs as: `effects_models.robustness_value_of`, `effects_models.interval_robustness_value_of`
Source checked: no

## What it is

A share, from 0% to 100%, that says how strong something left out of the Causal graph would
have to be to bring an estimate to zero, if it went equally strongly with the exposure (the
Node's column being moved) and the Target. Of the variation the model leaves unexplained, it
would have to explain at least this share in the exposure, and as much in the Target. A
robustness value of 38% means something unmeasured would need to account for 38% of what is
left in each; a value of 2% means very little would do.

## When the Toolbox runs or proposes it

effects gives it with every estimate on a numeric Target, from the OLS total-effect model's
t-statistic for the exposure and its residual degrees of freedom. The Data packet's effects
table also holds a second one, for the 95% interval to reach zero.

## What it assumes, and how the Toolbox checks

- It is worked out for something unmeasured that goes with the exposure and the Target equally
  strongly. One much stronger on one side and weaker on the other may also bring the estimate
  to zero, below the robustness value on its weaker side.
- It reads the model's plain standard errors, as its authors define it, not the HC3 or
  clustered ones the estimate's interval uses. Where the spread is uneven or the rows of a day
  move together, the robustness value can look sturdier than the interval shown. The Toolbox
  doesn't adjust for this, and where the standard errors are clustered by day, its Report
  sentence says so.

The formula is not yet checked against its published source, and each Report sentence says so
until it is.

## Its effect size, and how to read it

It sits beside its estimate: "Something unmeasured that went equally strongly with both would
have to explain at least 37.6% of the variation left unexplained in pick hours, and as much in
delivery days, beyond distance and site, to bring this estimate to zero (its robustness
value)."

Read it against what you know of the process: a value near 0% means something small left out
could undo the estimate, and a larger one means only something strong could. The Toolbox doesn't
compare it with the columns you measured.

## What it can't tell you

Whether something unmeasured exists, or how strong it is. It measures how much it would take,
not how much there is.

## Going further

With t the exposure's t-statistic and df the residual degrees of freedom, let f = |t| / √df.
The robustness value is 2 / (1 + √(1 + 4 / f²)), the same as (√(f⁴ + 4f²) − f²) / 2. For the
interval, f is first reduced by the critical f, |t*| / √(df − 1), where t* is the t
distribution's 97.5th percentile on df − 1; a result below zero gives 0, and where f is above
1 / f* the "extreme" value (f² − f*²) / (1 + f²) is used. Example: t = 4.18 on 783 degrees of
freedom gives 13.9%, and 7.6% for the interval (Cinelli and Hazlett's Darfur example).

## Sources

- Cinelli, C., & Hazlett, C. (2020). Making sense of sensitivity: extending omitted variable
  bias. Journal of the Royal Statistical Society, Series B, 82(1), 39-67. The robustness value's
  definition, as the package below restates it.
- The sensemakr package for R, by Cinelli, Ferwerda and Hazlett: its vignette, freely readable
  at cran.r-project.org/package=sensemakr, and its source on github.com/carloscinelli/sensemakr.
  The Darfur example's 13.9% and 7.6%, and the formulas for the interval and the extreme
  value.
