# Leads: where every model does worse

Level: Black Belt
Kind: Method
Runs as: `leads.leads_of`
Source checked: yes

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
overall). No column checked explains the gap, it persisted into later data, and the data checks
are clean. Something here may not be measured." In a run that fits only some models (the Run
file's `suite.only`), "every model" is every model the run fit, and the Lead names them: "at the
harbour site, among the 3 models fit, every model misses by more".

## When the Toolbox runs or proposes it

explore's Segments and Leads step, after the models are fitted on the Training part. It forms
Segments three ways: each Grouping column's values crossed with time (naive Segments, each with
its size); a shallow tree fitted to the models' errors, with a scan of single columns and
pairs; and groups of rows alike in their Predictors, which only describe and never find a
Lead. Each
Segment's errors are measured on the Validation part, and only a Segment with at least 100
Validation rows and 5 Units is ranked.

## What it assumes, and how the Toolbox checks

A Segment can be a Lead only when **every model shares the gap**, so it isn't one model's
weakness. A model's gap counts as measurably worse when the Segment is ranked, misses more than
overall (its 90th-percentile error above the overall one; for a yes-or-no Target, its AUC
below), and its share of large misses (those beyond the overall 90th percentile, so 10% of all
rows) is above that 10% with a p-value under 0.05 once adjusted across the ranked Segments
(Benjamini-Hochberg). For a yes-or-no Target, a row's miss is how far its chance of a yes lies
from its 0 or 1. The p-value's standard error treats each Unit's rows as moving together.
Then three checks, the ones its sentence names:

- **no column checked explains it**: boosted trees try to predict the misses of the model
  chosen best overall from the Predictors, each fifth of the Segment's Units predicted by trees
  fitted on the other fifths. The gap is the Segment's 90th-percentile miss, once its own
  median miss is taken off, less the overall one (a shift of the whole Segment is what being in
  it says, not what a column says); if the trees close at least half of it, a
  column checked may explain it, and a better model might close it. The share closed can
  fall below 0, where the trees' predictions miss by more than the Segment's median miss
  alone: that is read as none of the gap closed;
- **it persisted**: the gap shows again, in every model and by the same rule, in later data
  than the data it was found on;
- **the data checks are clean**: no Predictor's missing values, and no rows that repeat an
  earlier row exactly, are at least 5 percentage points more common in the Segment than in
  the other Validation rows, since either can make a gap that is really how the data were
  recorded.

A Segment that passes some checks is a partial Lead, and its sentence names the checks it
didn't pass. A gap persists when it holds later in time, which only a forward Split shows:
with three or more years, its Confirmation part is the latest year. With under three years of
data, the parts share the same months, so whether a gap persisted can't be tested, so every
Lead there is partial and says so. Many Segments are looked at, so the p-values are adjusted
together, and the Report warns that the worst-looking one is likely to look a little better on
new data.

## Its effect size, and how to read it

For a measured Target, for each Segment, beside the whole data's: the median error and the
90th-percentile error (each error's size, its sign dropped), the bias (the median of the errors
with their signs, so a model that runs high shows above zero) and the skill (how much smaller
the model's errors are than always guessing the Segment's own median), each with an interval that resamples whole
Units. They are drawn as dots with intervals, sorted by the gap in 90th-percentile error, never
as bars and never as a mean error alone. Each interval shows how far that measure could move
with other Units; whether the gap counts as measurable is decided by the adjusted p-value
above, not by an interval. For a yes-or-no Target, each Segment gets its AUC
and its calibration instead, never its accuracy alone. A Segment too small to rank is scored with
the overall model, and the Report says so.

## What it can't tell you

What is missing. A Lead says where to look, not what you will find; and a gap that no column
explains today is relative to today's Predictors.

## Going further

Segments found and scored on the same rows look worse than they are, so they are found on the
Validation part and confirmed only on the Confirmation part, once. The intervals resample whole
Units, not rows, since a site's rows are not independent of each other. Clusters are kept to
description: a test of a difference on the columns that made the clusters finds one far too
often, even when the clusters are tested on a second, separate dataset (Gao, Bien and
Witten), since the clusters are drawn to differ on those very columns. Segments are different:
the tree and the scan pick them by their misses, which fresh rows don't share.

## Sources

- Athey, S., & Imbens, G. (2016). Recursive partitioning for heterogeneous causal effects.
  Proceedings of the National Academy of Sciences, 113(27), 7353-7360. Freely readable at
  arxiv.org/abs/1504.01132. "Honest" estimation: one sample to find the groups and another to
  measure them, for intervals that hold.
- Wikipedia, "Regression toward the mean", en.wikipedia.org/wiki/Regression_toward_the_mean:
  when the most extreme of many groups is picked out, it tends to look less extreme the next
  time.
- Wikipedia, "False discovery rate", en.wikipedia.org/wiki/False_discovery_rate: the share of
  findings expected to be chance, and Benjamini and Hochberg's adjustment.
- Gao, L. L., Bien, J., & Witten, D. (2022). Selective inference for hierarchical clustering.
  Journal of the American Statistical Association. Freely readable at arxiv.org/abs/2012.02936.
  Why a test of a difference between clusters found on the same data falsely finds one far too
  often.
- Hüllermeier, E., & Waegeman, W. (2021). Aleatoric and epistemic uncertainty in machine
  learning: an introduction to concepts and methods. Machine Learning, 110, 457-506. Freely
  readable at arxiv.org/abs/1910.09457. Error that can't be removed is so only relative to the
  Predictors at hand: adding a column can resolve it (section 2, Figure 5).
