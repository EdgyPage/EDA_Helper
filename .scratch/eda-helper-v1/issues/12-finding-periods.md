# Finding Periods in seasonal business data

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/12-finding-periods` (143a112), file `.scratch/eda-helper-v1/research/12-finding-periods.md`

## Question

AFK. Methods to split a dated series of weeks into Periods whose Predictors are distributed differently, using numpy, scipy, statsmodels and scikit-learn only (ruptures isn't available): change-point detection (binary segmentation, PELT, CUSUM) that can be written in a short numpy function; clustering of weekly windows on distribution summaries or distances (Wasserstein, energy distance, Kolmogorov–Smirnov) with k-means, Gaussian mixtures or hierarchical clustering; how to choose the number of Periods (penalties, BIC, silhouette); and how to test honestly that two Periods differ, given autocorrelation and that the Periods were found from the same data (sample splitting, permutation tests). Cite primary papers and docs.

## Answer

Resolved by research, 2026-12-03. The DP and permutation code in the findings is an untested
sketch (no numpy where it ran): the build ticket tests it.

- **Method:** offline change-point detection on a weekly feature table: an exact
  dynamic-programming split over a week-by-week distance matrix with a minimum Period length,
  ~30 lines of numpy, seconds at 100–300 weeks (Truong et al. 2020). Squared Euclidean on
  weekly summaries finds level shifts; summed 1-D Wasserstein or energy distance finds whole
  distribution shifts.
- **Not needed at this size:** PELT, binary segmentation (weak on close 3- vs 5-week changes),
  WBS, CUSUM. Markov switching (statsmodels) is a v2 candidate.
- **Cross-check:** `AgglomerativeClustering` with chain connectivity gives contiguous Periods;
  unconstrained k-means or GMM shows recurring regime weeks.
- **How many:** BIC over-splits autocorrelated weeks (Romano et al. 2022). Use the cost-vs-K
  elbow, modified BIC as a marker, held-out-season replication, and always show the runner-up.
- **Honest tests:** naive tests after detection are invalid (Jewell, Fearnhead & Witten
  2022); exact selective tests don't fit. v1: find on some years, test frozen boundaries on a
  held-out year; and a block permutation test that re-runs the whole search. Per-Predictor
  effect sizes get block-bootstrap intervals (hand-written), in-sample ones labelled
  optimistic, with multiplicity control across Predictors.
- **STL/MSTL** is context only: it shows trend against season, and isn't removed first.
- Open for ticket 20: timeline spans or recurring calendar spans (calendar needs 2+ years),
  week alignment (ISO, week 53, moving holidays), minimum length and maximum count, raw grain,
  joint or per-Predictor search, trend, block length.
