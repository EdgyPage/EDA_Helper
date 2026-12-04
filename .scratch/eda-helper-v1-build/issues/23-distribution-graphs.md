# Graphs of distributions

Type: task
Status: open
Blocked by: 08

## What to build

`eda_helper/charts_distributions.py`: SVG drawn in Python, so a Report reads with scripts off,
for the graphs of a distribution, each with its CSS piece for `page.py` and its accessible name
(`role="img"`, `aria-labelledby`, a data table in `<details>`), native tooltips on bars and
dots, and the data behind it returned for its Data packet CSV:

- histograms on fixed edges summed across chunks (Freedman–Diaconis, capped at 100 bins), bars
  from zero;
- an all-rows hexbin drawn as one `<path>` per colour, with about 2,000 seeded sampled points
  over it labelled "n of N";
- quantile bands (p5 to p95 with the median), with n;
- box plots per level of a category, top levels plus "Other";
- the Q–Q plot;
- the raw view beside the transformed one, only for a transformed Predictor;
- the association heatmap, shaded by size, each cell labelled with its measure and the sign in
  its text.

## Files

- `eda_helper/charts_distributions.py`
- `tests/toolbox/test_charts_distributions.py`

## Implements

v1-11 (own SVG; fixed-edge histograms, hexbins as one path per colour, quantile bands, ~2,000
sampled points labelled n of N, top-k plus "Other"; accessibility); v1-18 Accept B (SVG drawn in
Python; ~2,000 points over an all-rows hexbin; FD capped at 100; raw and transformed views only
for transformed Predictors) and its build note (the association grid shaded by size, sign in
text); v1-13 Accept B and Q52 (bars and areas from zero; lie factor within 0.95-1.05); v1-08
(captions state bin width, sampling and n); v1-17 Q25 comment and Q82 (box plots, fits before and
after).

## Done when

- Tests hold, for each kind: drawn bar heights against the data give a lie factor within
  0.95-1.05; bars start at zero; the hexbin is one path per colour; the sample label states n and
  N; every text from data is escaped; no `style=`; no colour outside the tokens.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Captions and accessible names
  are what a user sees: the beginner reader reads them.
