# Exploring without a Target

Type: grilling
Status: open
Release: 0.2
Blocked by: -

## Question

The user, 2026-12-05: "Something I may have value for is to use the existing code to do purely
exploratory analysis of a dataset WITHOUT predicting a target variable."

v1 needs a Target for everything past prepare: explore's Objective names Targets, and its steps
test Predictors against them, fit models, find Leads and confirm. prepare profiles the Raw data
and proposes types, columns, transforms and the Split, but measures no relationship between
columns. Much of what a Target-free look needs already exists: `associations.association_matrix`
(Spearman, correlation ratio, Cramér's V, with intervals), `collinearity` (VIFs, clusters),
`suite_distributions` (fitted distributions), `suite_control_charts` (weekly charts),
`segments.cluster_segments_of` (rows alike in their columns), and effects' PC-stable search.

Settle where it lives (explore with Targets optional, or a Workflow of its own), what it shows,
how it stays honest across hundreds of column pairs at a million rows, what it hands onward (a
suggested Target or declared hypothesis for a later explore run), its cost at size, and its
release.
