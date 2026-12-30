# The E-value

Level: Black Belt
Kind: Method
Runs as: `effects_models.e_value_of`, `effects_models.interval_e_value_of`
Source checked: yes

## What it is

A number that says how strong something left out of the Causal graph would have to be to
explain an estimate away. It answers: for the estimate to be all down to something unmeasured,
how strongly would that thing have to go with both the exposure (the Node's column being moved)
and the Target, beyond the columns already held fixed?

It is a risk ratio, 1 or more, worked out for something unmeasured that goes equally strongly
with both. An E-value of 2.4 means it would have to make the Target's yes at least 2.4 times as
likely, and go with the exposure at least 2.4 times as strongly, both at once. An E-value near
1 means very little would do.

## When the Toolbox runs or proposes it

effects gives it with each estimate on a yes/no Target whose exposure is a number or yes/no, not
a category. It is read from the total-effect model's standardized
shares: the share of yes with the exposure at the contrast's high end over the share at its low end.
The Report shows that ratio with its interval at the run's confidence level, then the E-value, then
a second E-value: what it would take for the ratio's interval, at its end nearer 1, to reach 1,
where the two shares are equal.

## What it assumes, and how the Toolbox checks

- It is worked out for something unmeasured that goes with the exposure and the Target
  equally strongly. One much stronger on one side and weaker on the other may also explain the
  estimate away, below the E-value on its weaker side.
- That the risk ratio is read on the share of yes. The Toolbox computes it straight from the
  model's standardized shares, so no conversion from an odds ratio is needed.

## Its effect size, and how to read it

It sits beside its estimate: "To explain this estimate away, something not measured, beyond
distance and site, would have to make on time yes at least 2.422 times as likely, and go with
pick hours at least 2.422 times as strongly, both at once (its E-value). For the ratio's
interval to reach 1, no change, 2.198 times would do."

Read it against what you know of the process: an E-value near 1 means something small left out
could undo the estimate, and a larger one means only something strong could. Where the ratio's
interval already reaches 1, its second E-value is 1, and the Report says so.

## What it can't tell you

Whether something unmeasured exists, or how strong it is. It measures how much it would take,
not how much there is. A large E-value doesn't make the drawn graph right.

## Going further

For a risk ratio RR above 1, the E-value is RR + √(RR × (RR − 1)). A ratio below 1 is
turned over first (1/RR), since a factor that lowers the share is read the same way. For the
interval, the same formula takes the interval's end nearer 1; where the interval holds 1, the
E-value is 1, since nothing unmeasured is needed to bring it there. Example: RR = 3.9 gives
3.9 + √(3.9 × 2.9) = 7.26, and an interval's nearer end of 1.8 gives 1.8 + √(1.8 × 0.8) = 3.0.
The E-value is VanderWeele and Ding's (2017); its authors' later paper, below, restates it.

## Sources

- Mathur, M. B., Ding, P., Riddell, C. A., & VanderWeele, T. J. (2018). Website and R package
  for computing E-values. Epidemiology, 29(5), e45-e47. Freely readable at
  pmc.ncbi.nlm.nih.gov/articles/PMC6066405. The E-value's definition (the least risk ratio
  something unmeasured would need with both the exposure and the outcome, beyond the measured
  columns, to explain the estimate away), its formula, a ratio below 1 inverted first, the
  E-value of the interval's limit nearer the null, and that two strengths, one with each side,
  together set how much bias there could be.
