# Transforms, collinearity, and pruning Predictors honestly

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/10-transforms-collinearity-pruning` (961b2d7), file `.scratch/eda-helper-v1/research/10-transforms-collinearity-pruning.md`

## Question

AFK. Transforms that make a Predictor or Target fit what a model assumes: log, square root, Box–Cox, Yeo–Johnson, quantile, rank, winsorizing, and how to choose among them (normality tests, skew, λ by maximum likelihood) and report them. Association measures across types: Pearson, Spearman, Kendall, point-biserial, Cramér's V, Theil's U, correlation ratio η, and mutual information. Collinearity diagnostics: VIF and generalized VIF for categoricals, condition number, variance decomposition. Pruning: VIF or correlation thresholds and their sources, keeping the Predictor with the stronger association with the Target, lasso, elastic net, recursive feature elimination, and why stepwise p-value selection breaks inference. Effect sizes for each test and model (Cohen's d, Hedges' g, η², ω², Cramér's V, odds ratios, standardized coefficients, partial R²) with confidence intervals. Cite primary sources and the libraries' docs.

## Answer

Resolved by research, 2026-12-03. Library facts checked against SciPy 1.18.0, scikit-learn 1.9.1
and statsmodels 0.15.0; re-check against ticket 01's versions.

- **Transforms:** OLS assumes nothing of a Predictor's distribution. Propose a Predictor
  transform for non-linearity or leverage, and a Target transform only for skewed or uneven
  residuals. At a million rows every normality test rejects: report skew and Q–Q correlation,
  not p-values.
- **λ:** `scipy.stats.boxcox(x, alpha=)` gives the ML λ and its CI; propose the simplest
  standard λ inside it (log, sqrt, none, reciprocal). Three short helpers must be written: a
  Yeo–Johnson λ CI, a residual-based Box–Cox for the Target, and smearing for a logged Target.
  `log1p` is not a default with zeros: results depend on the units (Chen & Roth 2024).
- **Associations:** every measure has a library function or a short numpy snippet; measures
  aren't on one scale, so a mixed-type heatmap labels each cell with its measure.
- **Collinearity:** VIF is the inverse correlation matrix's diagonal; GVIF (Fox & Monette)
  and Belsley condition indices must be written. Don't use statsmodels' condition-number
  warning as the verdict: it is computed on unscaled columns.
- **Pruning:** collinearity widens CIs but doesn't bias. Target-blind pruning (VIF,
  correlation among Predictors) keeps inference valid; any Target-aware selection (lasso, RFE,
  "keep the stronger one", stepwise) breaks it unless inference is on a held-out split.
  Recommendation: no p-value stepwise at all.
- **Version traps:** `LogisticRegression(penalty=)` deprecated in 1.8 and removed in 1.10;
  `boxcox_normmax` defaults to `pearsonr`, not ML; `QuantileTransformer` subsamples 10,000
  rows by default.
- **Unchecked:** Bergsma's (2013) Cramér's V bias correction formula needs checking against
  the paper before it ships.
- The findings end with 12 open questions for tickets 13 and 17.
