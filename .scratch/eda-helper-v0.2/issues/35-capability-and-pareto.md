# Capability and Pareto

Type: grilling
Status: resolved
Release: 0.4
Blocked by: -

## Question

Which Six Sigma views join the Toolbox for its Green Belt readers? Settle process capability (Cp, Cpk, Pp, Ppk against spec limits the person states, with intervals, and the normality or transform it needs, beside v1's control charts), Pareto charts (categories by count or cost with the cumulative share), where each shows, their guide entries, and their Report wording.

## Answer

Resolved 2026-12-05 by grilling (round 6, `.scratch/eda-helper-v0.2/round-6.md`, Q1 to Q4): the user answered "all as you said", so every recommendation is the decision.

### Q1 - Where spec limits are stated, and where capability shows

A `suite.add` name, as the standard tests do, one way for every value the person states against
a column: `capability:<column>:<LSL>:<USL>`. Either limit may be empty for a one-sided spec
(`capability:delivery_days::5`); an optional target value is a 4th part. Capability shows in
explore (a Target or any measure) and in describe, as a section beside that column's control
chart, with a guide entry `process-capability`. There is no `columns.specs` section.

### Q2 - Which indices, from which spread, and how they're worded

In this order:
1. **The observed share outside spec**, in percent and parts per million, with a Unit-resampled
   interval. It needs no shape assumption, so it leads.
2. **Pp and Ppk** from the overall standard deviation: what the customer got.
3. **Cp and Cpk** from the spread within weeks (pooled within-week SD over `c4`), the control
   charts' subgroups. With no date, only Pp and Ppk, with one line saying why.

Each index gets an interval from resampling whole weeks, using each week's count, sum and sum of
squares (cheap at size; a row-level formula would be falsely narrow, since rows in a week move
together). Z.bench is shown; no "sigma level" with the 1.5 shift. Where the I-MR chart flags
weeks, the section warns: "the process shifted during these weeks, so these indices describe the
past mix, not a stable process." The wording gives each index with its interval and names 1.33 as
"a benchmark many customers ask for", never "capable" or "not capable".

### Q3 - A measure the normal shape doesn't fit

The percentile method: (USL - LSL) / (P99.865 - P0.135). With at least 10,000 values, the 0.135th
and 99.865th percentiles come from the data (over 13 values beyond each). Below that, they come
from the best-fitting family by AIC among v1's fits. The normal-based indices are shown beside
them only when the normal's Q-Q correlation is at least 0.99, never decided by a normality
p-value. The observed share outside spec (Q2) needs neither. (Box-Cox on values and limits, and
normal indices only with a warning, were not chosen.)

### Q4 - The Pareto chart

A Graph menu kind, `pareto`: a category column's levels by row count, or by the sum of a measure
named as `weight` (cost, minutes lost), sorted largest first, with a cumulative-share line. Up to
20 bars, with the rest as one "Other" bar always last. Each bar's share has its interval in the
table, not on the chart. describe's level counts for each category column are drawn as a Pareto,
so there aren't two bar charts of one thing. For a yes/no Target, explore offers one Pareto per
category Predictor of the rows where the Target is yes. The guide entry is `pareto-chart`, and
the wording is "these 3 of 14 causes make up 81% of the late orders".
