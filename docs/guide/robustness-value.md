# The robustness value

Level: Beyond
Kind: Method
Runs as: `effects_models.robustness_value_of`, `effects_models.interval_robustness_value_of`
Source checked: yes

## What it is

A share, from 0% to 100%, that says how strong something left out of the Causal graph would
have to be to bring an estimate to zero, if it went equally strongly with the exposure (the
Node's column being moved) and the Target. Of the variation the model leaves unexplained, it
would have to explain at least this share in the exposure, and as much in the Target. A
robustness value of 38% means something unmeasured would need to account for 38% of what is
left in each; a value of 2% means very little would do.

## When the Toolbox runs or proposes it

effects gives it with each estimate on a numeric Target whose exposure is a number or yes/no, not
a category. It is read from the OLS total-effect model's
t-statistic for the exposure and its residual degrees of freedom. The Data packet's effects
table also holds a second one, for the interval at the run's confidence level to reach zero.

## What it assumes, and how the Toolbox checks

- It is worked out for something unmeasured that goes with the exposure and the Target equally
  strongly. One much stronger on one side and weaker on the other may also bring the estimate
  to zero, below the robustness value on its weaker side.
- It reads the model's plain standard errors, as its authors define it, not the HC3 or
  clustered ones the estimate's interval uses. Where the spread is uneven or the rows of a day
  move together, the robustness value can look sturdier than the interval shown. The Toolbox
  doesn't adjust for this, and where the standard errors are clustered by day, its Report
  sentence says so.

## Its effect size, and how to read it

It sits beside its estimate: "To bring this estimate to zero, something not measured, beyond
distance and site, would have to explain at least 37.6% of what the model leaves unexplained in
pick hours, and as much in delivery days (its robustness value)."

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
freedom gives 13.9%, and 7.6% for the interval (the Darfur example of Cinelli and Hazlett,
2020, as their sensemakr package's vignette prints it).

## Sources

- The sensemakr package for R, by Cinelli, Ferwerda and Hazlett, which carries out Cinelli and
  Hazlett's (2020) method: its vignette, freely readable at
  cran.r-project.org/web/packages/sensemakr/vignettes/sensemakr.html, for what the robustness
  value means (the share of the residual variation of both the exposure and the Target that
  something unmeasured would need to explain) and the Darfur example's t of 4.18 on 783
  degrees of freedom, 13.9% and 7.6%; and its source,
  github.com/carloscinelli/sensemakr/blob/master/R/sensitivity_stats.R, for the formula in its
  stable form, the interval's critical f on df - 1, the 0 below it and the extreme value.
