# Standards for honest statistical reporting and graphs

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/08-honest-reporting` (ddf3137), file `.scratch/eda-helper-v1/research/08-honest-reporting.md`

## Question

AFK. Gather the primary standards a Report should hold to: the ASA Statement on p-values (2016) and its follow-up; APA's reporting standards for quantitative research (JARS-Quant) on effect sizes and confidence intervals; multiple-comparison control (Bonferroni, Holm, Benjamini–Hochberg) and when each fits; post-selection inference (why p-values after stepwise or lasso selection are wrong, and the honest alternatives: sample splitting, cross-fitting, selective inference); the TRIPOD statement for prediction models (held-out reporting); and graph honesty (Cleveland, Tufte's lie factor, zero baselines, binning and sampling disclosure, colour-blind-safe palettes, showing n and uncertainty). Distil each into rules a Report can follow mechanically, quoting the source for each rule.

## Answer

Resolved by research, 2026-12-03. The findings hold 47 numbered rules, each with its source,
and 13 open questions.

- **ASA 2016 (read in full):** disclose every test and every data decision, which becomes a
  required test ledger appendix. Banned phrasings such as "accept the null" or "no effect"
  because p > α. The 2019 editorial and the 2021 Task Force disagree on keeping
  "significant", and agree on showing uncertainty, no single threshold, and handling
  multiplicity.
- **APA JARS-Quant 2018 (read in full):** each test reports estimate, effect size, CI,
  exact p, df and n; each claim is labelled primary, secondary or exploratory (EDA Helper
  defaults to exploratory); show assumption problems, missing data, n after each filter, and
  software versions.
- **Multiplicity:** Holm over Bonferroni for decisions (never less powerful); Bonferroni only
  for simultaneous CIs; Benjamini–Hochberg for screening, Benjamini–Yekutieli under unknown
  dependence. No source defines a "family" for a tool like this.
- **Post-selection:** p-values after stepwise, lasso or plot-picked comparisons are invalid
  on the same data. Sample splitting is the default honest route, the only one that also
  covers the analyst's own exploratory choices. Cross-fitting, selective inference and PoSI
  are later options.
- **TRIPOD+AI 2024 (replaces 2015; read in full):** headline performance only from data not
  used to train, tune or select; n and events per split; discrimination and calibration; CIs;
  the full model published.
- **Graphs:** bars and areas from zero, kept under zoom; lie factor within 0.95–1.05;
  captions state bin width, bandwidth, subsampling, jitter and n; error bars say what they
  show; Okabe–Ito and viridis or cividis, no jet or rainbow; colour never the only cue.
- **For ticket 13:** what counts as a family of tests; whether to split the whole dataset
  before any EDA; how a user declares hypotheses in advance; zoom against zero baselines.
- **Spot-check before citing in the Statistics guide:** the full texts of ASA 2019 and 2021,
  Tufte (including the 0.95–1.05 threshold), Cleveland & McGill 1984 and
  Benjamini–Yekutieli could not be fetched; they're cited by full reference.
