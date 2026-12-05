# The distribution of a model's errors

Level: Green Belt
Kind: Method
Runs as: `suite_models.error_distribution_of`
Source checked: yes

## What it is

Every error a model makes on a number Target, shown whole rather than summed up in one number.
Each error is the actual value less the predicted value: above 0 where the model predicted too
low, below 0 where it predicted too high. The Toolbox shows them two ways: a table of their 5th,
25th, 50th, 75th and 95th percentiles, and a histogram.

The table shows the spread and the skew a single number hides. A 50th percentile away from 0
says the model leans one way. A 95th percentile far further from 0 than the 5th says the large
misses are mostly too-low predictions, as when a few very large orders are predicted as
ordinary ones.

## When the Toolbox runs or proposes it

explore makes the table for every model of a number Target on the Validation part, and draws
the histogram for each model chosen there (the best overall and the best in each Segment).
It does both again for the chosen models on the Confirmation part.

## What it assumes, and how the Toolbox checks

Nothing about the errors' shape; that is what it shows. The histogram's bins are as wide as
the Freedman–Diaconis rule says (see its entry), at most 100 of them, and count rows as they
are. The percentiles are weighted by the Split's stratum weight (`split_stratum_weight`), as
the scores are, so the 50th percentile is the scores' bias.

## Its effect size, and how to read it

In the Target's units: "OLS's errors run from −$31 at the 5th percentile to $64 at the 95th,
with a 50th percentile of $2". A long right tail says the model predicts the large values too low; read
it beside the Segments, which show where those rows sit.

## What it can't tell you

Which rows the large errors are, or why: the Segments and Leads look for where the model
misses more. The percentiles have no interval; the scores' median and 90th-percentile miss do.

## Sources

- Wikipedia, "Errors and residuals", en.wikipedia.org/wiki/Errors_and_residuals: lead, a
  residual as the observed value less the estimated one, and section on regressions, the
  distance from the fitted function.
