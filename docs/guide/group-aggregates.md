# Group aggregates

Level: Green Belt
Kind: Method
Runs as: `group_features.group_aggregates`
Source checked: yes

## What it is

A group aggregate describes rows that share a Grouping column value, such as the same site.
The group count is the number of Training rows at that site. For a numeric Predictor, the
Toolbox can also give the site's Training mean, the row's difference from that mean and the
row's percentile rank within the site.

## When the Toolbox runs or proposes it

Explore adds the count by default when given a Grouping column. It proposes the mean,
deviation and percentile rank for numeric Predictors with observed Training values in those
groups. Accept the Proposal to include these columns in the fit.

## What it assumes, and how the Toolbox checks

The Toolbox calculates each group's count, mean and rank reference from Training rows only.
Validation and Confirmation rows receive results using that same Training reference. Their
own numeric values determine their deviations and percentile ranks. A group's count includes
Training rows whose numeric Predictor is missing. The mean and rank reference use only
observed numeric values. A group absent from Training has a count of zero and missing mean,
deviation and rank. A missing Grouping column value leaves all four measures missing.
A missing numeric value leaves the deviation and rank missing unless the model fills that
Predictor. A filled value is compared with the observed Training values at that row's level.

## Its effect size, and how to read it

Suppose the three Training delivery times at a site are 10, 20 and 30 minutes. A delivery of
25 minutes has a group count of 3, a group mean of 20 minutes and a deviation of 5 minutes.
Its percentile rank is about 0.67 because two of the three Training values are lower.
Percentile ranks range from 0 to 1. The calculation counts every lower Training value and
half of each equal Training value, then divides by the number of observed Training values in
that group. With Training values of 10, 20, 20 and 30 minutes, a value of 20 has a rank of
0.50 because one value is lower and two are equal. A value below all four ranks at 0, and
a value above all four ranks at 1.

## What it can't tell you

A group difference describes a comparison to Training. The difference alone cannot establish
why the delivery took longer. A group with few Training rows can have an unrepresentative mean
and few distinct ranks.

## Sources

- SciPy documentation, percentileofscore, docs.scipy.org/doc/scipy/reference/generated/scipy.stats.percentileofscore.html, for the definition that gives half weight to ties. The Toolbox expresses its result from 0 to 1.
