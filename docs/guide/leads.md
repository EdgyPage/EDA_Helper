# Leads: where every model does worse

Level: Black Belt
Kind: Idea
Runs as: an Idea
Source checked: no

## What it is

A model that misses at one site, on one kind of order or in one stretch of weeks is rarely
broken. More often the data doesn't hold what makes those rows different: a local road closure,
a competitor opening, a manager's practice. A Lead is a Segment, a group of Units the Toolbox
analyses apart from the rest, where every model does measurably worse than elsewhere. The
Report gives it as a pointer for qualitative research (visit the site, ask the team), never as
a finding and never as a broken model. What the research finds may come back as new Predictors,
and the gap shrinks.

Every Lead is worded the same way: "Lead for qualitative research, not a finding: at the
harbour site, every model misses by more (90th-percentile error 3.4 days here, against 1.9
overall). No column we have explains the gap, it persisted into later data, and the data checks
are clean. Something here may not be measured."

## When the Toolbox runs or proposes it

explore's Segments and Leads step, after the models are fitted on the Training part. It forms
Segments three ways: each Grouping column's values crossed with time (naive Segments, each with
its size); a shallow tree fitted to the models' errors, with a scan of single columns and
pairs; and clusters of Units on the Predictors, which only describe and never find a Lead. Each
Segment's errors are measured on the Validation part, and only a Segment with at least 100
Validation rows and 5 Units is ranked.

## What it assumes, and how the Toolbox checks

A Segment becomes a Lead only when four checks pass:

- **every model shares the gap**, so it isn't one model's weakness;
- **no column we have explains it**: no column predicts the errors there;
- **it persisted**: the gap holds in later data than the data it was found on;
- **the data checks are clean**: nothing wrong with the data there, such as a run of missing
  values, accounts for the gap instead.

A Segment that passes some checks is a partial Lead, and its sentence names the checks it
didn't pass. A gap persists when it holds later in time, which only a forward Split shows:
with three or more years, its Confirmation part is the latest year. With under three years of
data, the parts share the same months, so whether a gap persisted can't be tested, so every
Lead there is partial and says so. Many Segments are looked at, so the Toolbox adjusts across
them (Benjamini-Hochberg) and warns that the worst-looking one is likely to look a little better
on new data.

## Its effect size, and how to read it

For a measured Target, for each Segment, beside the whole data's: the median error and the
90th-percentile error (each error's size, its sign dropped), the bias (the median of the errors
with their signs, so a model that runs high shows above zero) and the skill (how much smaller
the model's errors are than always guessing the Segment's own median), each with an interval that resamples whole
Units. They are drawn as dots with intervals, sorted by the gap in 90th-percentile error, never
as bars and never as a mean error alone. Read the gap's interval: one that stays clear of zero
says the gap is more than noise among Units. For a yes-or-no Target, each Segment gets its AUC
and its calibration instead, never its accuracy alone. A Segment too small to rank is scored with
the overall model, and the Report says so.

## What it can't tell you

What is missing. A Lead says where to look, not what you will find; and a gap that no column
explains today is relative to today's Predictors.

## Going further

Segments found and scored on the same rows look worse than they are, so they are found on the
Validation part and confirmed only on the Confirmation part, once. The intervals resample whole
Units, not rows, since a site's rows are not independent of each other. Clusters of Units are
kept to description: a test of a difference on the columns that made the clusters finds one
every time, even on new data.

## Sources

- Athey, S., & Imbens, G. (2016). Recursive partitioning for heterogeneous causal effects.
  Proceedings of the National Academy of Sciences, 113(27), 7353-7360. Freely readable at
  www.pnas.org/doi/10.1073/pnas.1510489113. Finding groups on one sample and measuring them on
  another.
- Efron, B. (2011). Tweedie's formula and selection bias. Journal of the American Statistical
  Association, 106(496), 1602-1614. The worst-looking of many groups looks worse than it is.
- Gao, L. L., Bien, J., & Witten, D. (2022). Selective inference for hierarchical clustering.
  Journal of the American Statistical Association. Freely readable at arxiv.org/abs/2012.02936.
  Why a difference on the clustering columns is no evidence.
- Hüllermeier, E., & Waegeman, W. (2021). Aleatoric and epistemic uncertainty in machine
  learning: an introduction to concepts and methods. Machine Learning, 110, 457-506. Freely
  readable at link.springer.com/article/10.1007/s10994-021-05946-3. Error that can't be removed
  is so only relative to the Predictors at hand.
