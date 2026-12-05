# Exploring without a Target

Type: grilling
Status: resolved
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

## Answer

Resolved 2026-12-05 by grilling: the user took every recommendation ("all as you said").

- **Where (Q1):** a Workflow of its own, built from explore's step functions, so nothing is
  written twice and no public name is added. Its name: `describe`. The glossary holds none of
  the candidates; "survey" is avoided (it reads as survey data), and "profile" is prepare's Raw
  data profile. The build adds a glossary entry.
- **What it shows (Q2):** each column's distribution with its fitted family; the missingness
  profile and patterns (28); the association matrix over every pair of columns; collinear
  clusters and VIFs; groups of rows alike, each described by how it differs from the rest;
  weekly control charts per column when there is a date. Outliers and drift join with 0.3's
  ticket 31.
- **Honesty (Q3):** pairs ranked by effect size, never by p-value; the top 30 shown with
  intervals; every finding exploratory, worded as association. The Split still applies: the
  top pairs are found on Training and measured once on the Confirmation part, marked "Checked
  on Confirmation" (as v1 build ticket 62 labels model scores).
- **Handing onward (Q4):** the Report ends with "Questions worth asking": each strong pair or
  group worded as a declared hypothesis or a suggested Target, ready to copy into an explore Run
  file. Nothing runs from it on its own.
- **Cost (Q5):** estimates on every Training row; intervals only for the top 30 pairs, on a
  200,000-row sample; row groups from the existing sampled clustering.
- **Release (Q6):** 0.2, built after the standards and the Run summary.
