# Ticket 53: every Statistics guide entry's sources, checked first-hand

2026-12-04. All 126 entries in `docs/guide/` were checked against sources read this session, and
each now says "Source checked: yes". The work ran in six batches (A to E by subagents, M by the
ticket's own session); each block below records, per entry, the sources read, what was checked
(claims, formulas, worked examples recomputed with SciPy or the Toolbox), and what changed.

Policy (the user's, 2026-12-03): every source left in an entry is freely readable on a large,
trusted site and was read; a book or paywalled paper that couldn't be read was replaced by a
free page supporting the same claim, or the claim was trimmed. Original authors may still be
named in an entry's prose.

## Findings in brief

- **No Toolbox formula disagrees with its source.** The E-value and robustness value match
  Mathur et al. (2018) and the sensemakr package's own code line for line; Games-Howell matches
  SciPy's; the count A² is the definition's integral, its sum stopped at the largest value seen
  (an approximation the entry now states, worth at most about 1.5% of A² on 50 values).
- **Worked examples corrected in the entries only:** Mann-Whitney p, one-proportion p, Welch's
  t and p, Wilcoxon signed-rank p, omega squared 0.11 -> 0.12, Games-Howell p, odds-ratio
  digits; the code computes each correctly.
- **Overclaims fixed:** the two build 30 flagged (adjustment-sets' O-set, the drawn-graph
  entry's E-value of 1), build 36's Leads rules, and others in each batch's notes.
- **Dead or unreachable sources replaced:** Hernán and Robins' book address (now a redirect;
  the book's PDF is over the fetch limit), Penn State STAT 506 (certificate error), the
  Elements of Statistical Learning PDF (404), tandfonline, Wiley, Springer, PNAS and cell.com
  (refuse fetches; replaced by arXiv, PMC, author or society copies).

## For the user

- `effects_models.SENSITIVITY_FORMULAS_CHECKED` can be set True: the formulas are checked. It
  was left False because `tests/toolbox/test_effects_models.py`'s
  `test_the_sensitivity_sentence_says_its_formula_is_not_yet_checked` asserts it is False and
  that the sentence says "not yet checked"; the flag and that test change together.
- `leads.md` stays Kind: Idea, as `tests/repo/test_build_guide.py`'s IDEAS list holds it;
  build 36 asked for Kind: Method running as `leads.leads_of`, which needs that list changed.
- Sites outside the usual list (Wikipedia, NIST, library docs, arXiv, PMC, JMLR/PMLR, CRAN,
  university pages) were kept as large and trusted, so nothing waits on you; they are listed
  only so a later pass can see them: Oracle's docs (skew of ±1), Minitab's help (Mood's
  median), MathWorld (Fisher's exact), statspolicy.gov (Qing and Valliant's slides for
  Cochran's rule, eight entries), rips-irsp.com (Delacre et al., Welch's t), hbiostat.org
  (Harrell, stepwise), amstat.org and sites.pitt.edu (the ASA statements), bashtage.github.io
  (the `arch` package's docs, block length), uni-kassel.de and uni-freiburg.de (authors'
  copies), and a November 2026 arXiv paper (Dagdoug and Haziza) for smearing.
- Code notes, not changed: `suite_models` says statsmodels ships no overdispersion check (it
  has a private one); the deep-learning refusal says it needs software beyond the five
  libraries, though scikit-learn has a small neural network; `calibration_curve_of` uses equal
  bins while the chart cuts at quantiles; the VIF pruning Proposal cites ISLR 3.3.3, whose PDF
  was too large to fetch (the entries now cite Wikipedia's VIF page); the risk-difference test
  calls its example Newcombe's, which wasn't readable.
- Two fixed Report sentences say more than their checks (the beginner reader's report,
  53-beginner-reader.md): the Lead's "No column we have explains the gap" (`wording.py`) and
  "Brown-Forsythe's test finds the groups' spreads likely differ" (`suite_tests.py`). The guide
  quotes them as the Report gives them.
- Not entries: build 24's Wilson interval is explained inside calibration-curve and
  risk-difference, not as an entry of its own; Tufte's lie factor (ticket 38's checks) is a
  chart check with no guide entry, so no source of it was owed here.
- Wikipedia's "Multicollinearity" says dropping Predictors by VIF "lacks any logical basis";
  vif-pruning's Sources now note it as a contrary view. Whether the entry should answer it is
  yours to decide.


## Batch A

### aic.md - yes
- Read: en.wikipedia.org/wiki/Akaike_information_criterion (definition, same data, relative likelihood, KL, transformed data); SciPy rv_continuous.fit page.
- Checked: AIC = 2k - 2 ln L and per-kind ranking match the code (`_fit_of`, `_aic_ranks_of`). Wikipedia gives no "within 2" rule.
- Changed: Burnham and Anderson (2004, paywalled) removed; the "close to a tie" reading now rests on Wikipedia's relative likelihood (e^(-1) = 0.37 at 2 points, 0.007 at 10). SciPy source given its address; said which fits call `fit`.

### beta-distribution.md - yes
- Read: NIST eda366h (density, mean p/(p+q), MLE equations); Wikipedia Beta distribution (shapes, mean, variance); SciPy beta (a, b; MLE only with floc/fscale fixed).
- Checked: mean 8.1/(8.1+1.9) = 0.81; code fits `beta.fit(floc=0, fscale=1)`.
- Changed: source descriptions made exact; nothing in the text.

### box-cox.md - yes
- Read: Wikipedia Power transform (Definition, Box-Cox, CI); NIST 1.3.3.6 boxcoxno.htm; NIST 4.6.2.4 pmd624.htm; SciPy boxcox.
- Checked: formula, ML λ and chi-squared 1.92 interval match SciPy and code; rounding order none/log/sqrt/reciprocal matches code; 20 x ln(1.01) = 0.199.
- Changed: "Box and Cox advised rounding λ and treating it as fixed ... would widen every later interval" (unread) replaced by NIST 4.6.2.4's advice to prefer a common transform near the best λ; NIST 4.6.2.4 added; addresses added.

### exponential-distribution.md - yes
- Read: NIST eda3667 (cdf, sd = β, MLE = sample mean); Wikipedia Exponential distribution; SciPy expon.
- Checked: code scale = mean; the Toolbox's A² equals scipy.stats.anderson(x, "expon") on a 5,000-value sample (0.3439 both).
- Changed: source descriptions only.

### gamma-distribution.md - yes
- Read: NIST eda366b (MLE equations, numeric); Wikipedia Gamma distribution (shape/scale form, no closed form, α=1 exponential); SciPy gamma; SciPy rv_continuous.fit (floc).
- Checked: mean 2.5 x 1.2 = 3.0; code `gamma.fit(floc=0)`.
- Changed: "SciPy finds it by solving one equation" (not in SciPy's docs) -> "finds it numerically"; rv_continuous.fit added for the fixed start.

### lognormal-distribution.md - yes
- Read: NIST eda3669 (scale m = median, MLEs divide by N); Wikipedia Log-normal (median e^μ, mean e^(μ+σ²/2), multiplicative product); SciPy lognorm (s = σ, scale = e^μ).
- Checked: e^1.10 = 3.00; code uses log mean and np.std (divide by n).
- Changed: source descriptions only.

### negative-binomial-distribution.md - yes
- Read: Wikipedia Negative binomial (failures form, μ + μ²/r, Poisson limit, p = r/(r+k), r MLE exists only if variance > mean, no closed form); SciPy nbinom (n, p, p = n/(n+μ)).
- Checked: 4.5 + 4.5²/3 = 11.25 -> 11.3; code search bounds 0.001 to 1e8.
- Changed: source descriptions only.

### normal-distribution.md - yes
- Read: NIST eda3661 (density; sample mean and sd, no MLE stated); Wikipedia Normal distribution (MLE σ² divides by n); SciPy norm (loc, scale).
- Checked: code uses np.std (n).
- Changed: NIST no longer credited with the MLEs (it gives none); Wikipedia credited for them.

### poisson-distribution.md - yes
- Read: NIST eda366j (pmf, MLE = sample mean); Wikipedia Poisson distribution; Wikipedia Negative binomial (Poisson limit); SciPy poisson (mu).
- Checked: code mean = sample mean.
- Changed: Wikipedia Negative binomial added for "the Poisson is the negative binomial with an infinite size".

### weibull-distribution.md - yes
- Read: NIST eda3668 (no MLE given there); NIST 8.1.6.2 apr162.htm; Wikipedia Weibull (cdf, hazard by k, F(λ)=0.632, k=1 exponential, k MLE numeric); SciPy weibull_min (c); SciPy rv_continuous.fit.
- Checked: F(λ) = 1 - 1/e = 0.632.
- Changed: "near 3.5 the curve looks like a bell curve" removed (no read source says so); NIST no longer credited with MLEs; rv_continuous.fit added.

### qq-plot.md - yes
- Read: NIST 1.3.3.24 qqplot.htm (two-sample; probability plot is the theoretical form); NIST 1.3.3.23 ppccplot.htm; Wikipedia Q-Q plot.
- Checked: code takes 100 probabilities 0.005 to 0.995.
- Changed: source descriptions made exact; Wikipedia address fixed to the en-dash title.

### skew-and-qq-correlation.md - yes
- Read: NIST 1.3.5.11 eda35b (g1, G1 = sqrt(N(N-1))/(N-2) g1); NIST 1.3.3.21 normprpl.htm; NIST 1.3.3.23 ppccplot.htm; Oracle docs "Skewness"; SciPy skew and probplot.
- Checked: code `stats.skew(bias=False)` equals NIST's G1 (1.3654 on [1,2,3,10,20]); probplot r is the plot's correlation.
- Changed: Bulmer (second-hand) -> Oracle documentation stating the ±1 / 0.5-1 bands; "(Bulmer)" dropped from the prose; G1's factor written out; "Filliben turned into a test" -> NIST's "compared with critical values as a test", Filliben's plotting positions.

### residual-box-cox.md - yes
- Read: Wikipedia Power transform (Definition: log-likelihood with n(λ-1) log GM(y), RSS equivalence, CI).
- Checked: code's `-(n/2) log(RSS/n) + (λ-1) Σ log y` equals Wikipedia's maximised log-likelihood up to a constant.
- Changed: Box and Cox (1964, second-hand) removed; "up to a constant" added; Wikipedia's description made exact.

### yeo-johnson.md - yes
- Read: arxiv.org/abs/2212.06080 and its HTML (abstract, introduction); Wikipedia Power transform (Yeo-Johnson); SciPy yeojohnson, yeojohnson_normmax, yeojohnson_llf.
- Checked: formula's four cases match Wikipedia and SciPy; SciPy gives no interval; proposal rule (λ 1 outside interval) matches code.
- Changed: "with enough zeros its results can come out as almost anything" -> Chen and Roth's actual claim (values moving between zero and above it; units, dollars to cents); Chen and Roth given full reference; SciPy addresses added.

### why-no-mean-for-skewed-data.md - yes
- Read: NIST eda351 (mean pulled toward the skew; median better with extreme tails); NIST eda35b; Gneiting at arxiv.org/abs/0912.0902 and its HTML (section 5); JASA 106(494) 746-762 confirmed by catalog search.
- Checked: claims against the pages.
- Changed: Gneiting's description now says what section 5 says (squared error consistent for the mean, absolute for the median); NIST descriptions made exact.

### c-chart.md - yes
- Read: NIST 6.3.3.1 pmc331.htm (Poisson, mean = variance = c, limits, no LCL below zero, mean ≥ 5, 25-wafer data).
- Checked: recomputed: 400 defects / 25 = 16, limits 4 and 28, wafer 24 = 31 beyond.
- Changed: address and the Poisson mean = variance added; "about 5" -> "at least 5".

### i-mr-chart.md - yes
- Read: NIST 6.3.2.2 pmc322.htm (10 flow rates, MR-bar 1.8778, 50.81, 45.8159, 55.8041); NIST 6.3.2.1 pmc321.htm (D4 = 3.267 at n = 2); NIST 6.3.2 pmc32.htm (Shewhart, 25 samples).
- Checked: recomputed all; MR chart UCL 3.267 x 1.8778 = 6.13 (NIST prints no MR limits; D4 comes from 6.3.2.1's table).
- Changed: addresses and exact descriptions.

### np-chart.md - yes
- Read: NIST 6.3.3.2 pmc332.htm (np, np(1-p), 30 shares of 50); Wikipedia np-chart.
- Checked: recomputed from NIST's shares: p-bar 0.2313, centre 11.57, UCL 20.51, wafer 23 = 24 of 50 beyond; matches the entry's example.
- Changed: addresses; the source now says NIST gives the data and the limits were worked out from it.

### p-chart.md - yes
- Read: NIST 6.3.3.2 pmc332.htm; Wikipedia p-chart (variable limits, binomial assumptions, limits too wide or narrow).
- Checked: p-bar 23.1%, UCL 41.0%, LCL 5.2%; 48% beyond; matches example.
- Changed: noted NIST prints shares but not limits; Wikipedia's assumptions added; addresses.

### u-chart.md - yes
- Read: Wikipedia u-chart; NIST 6.3.3.1 pmc331.htm.
- Checked: 0.21 + 3 sqrt(0.21/412) = 0.278 -> 0.28.
- Changed: addresses and descriptions.

### xbar-r-chart.md - yes
- Read: NIST 6.3.2.1 pmc321.htm (A2/D3/D4 table, A2 = 3/(d2 sqrt n), mean of R = d2 σ, d3, normal data, "up to around 10"); NIST 6.3.2 pmc32.htm.
- Checked: test table equals NIST's printed table for n = 2 to 10; code sigma = mean of R/d2(n).
- Changed: Tippett (1925, paywalled) removed; d2 and d3 now rest on NIST 6.3.2.1.

### xbar-s-chart.md - yes
- Read: NIST 6.3.2.1; Wikipedia Unbiased estimation of standard deviation (c4 formula, table n = 2..10, 100); NIST 6.3.2 (c4 formula, 0.9727 at n = 10).
- Checked: c4 table equals the test's; NIST's factorial form equals the gamma form.
- Changed: addresses; NIST 6.3.2's c4 added.

### western-electric-rules.md - yes
- Read: NIST 6.3.2 pmc32.htm (WECO zone rules, 371, 91.75 from Champ and Woodall); Wikipedia Western Electric rules (four rules, 1956 handbook, 370 and 91.75 under normal data).
- Checked: 1/0.0027 = 370.4; rules match the code's four functions.
- Changed: addresses and descriptions.

## Batch B

### brown-forsythe.md - yes
- Read: NIST 1.3.5.10 (eda35a.htm), centring choices and recommendation; Wikipedia
  "Brown-Forsythe test"; SciPy `scipy.stats.levene` page, `center` and Notes.
- Checked: median centring, ANOVA F on distances, k-1 and n-k df; code calls
  `levene(center="median")`.
- Changed: "holds up whatever the shape" and "NIST recommends it over Bartlett's" trimmed to what
  NIST says; SciPy address given in full.

### chi-square.md - yes
- Read: NIST 7.4.5 (prc45.htm); SciPy `chi2_contingency` page, `correction` and Notes;
  Wikipedia "Pearson's chi-squared test"; Wikipedia "Bonferroni correction" (intervals at
  1 - alpha/m); statsmodels `confint_proportions_2indep` page.
- Checked: statistic, (r-1)(c-1) df, rule of 5; chi-square 19.1 on 2 df gives p = 0.00007;
  uncorrected 2-by-2 chi-square equals the pooled z squared (recomputed); code uses
  `correction=False` and Newcombe with alpha / pairs.
- Changed: NIST section title corrected; SciPy's "rule" worded as its "often quoted guideline";
  added statsmodels' page for Newcombe's interval; full addresses.

### f-two-variances.md - yes
- Read: NIST 1.3.5.9 (eda359.htm); Wikipedia "F-test of equality of variances"; NIST Dataplot
  "Ratio of Standard Deviations Confidence Limits" (ratio_sd.htm); SciPy `scipy.stats.f` page.
- Checked: statistic, df, two-sided rule; example recomputed (sqrt 1.74 = 1.32, interval 1.21 to
  1.44, p about 1.7e-10, consistent with F rounded to 1.74); code matches.
- Changed: added NIST Dataplot page for the ratio's interval (no source held it); SciPy address.

### fisher-exact.md - yes
- Read: NIST 7.3.3 (prc33.htm); Wikipedia "Fisher's exact test"; MathWorld "Fisher's Exact
  Test"; SciPy `fisher_exact` page; SciPy 1.15.0 release notes; R's `fisher.test` manual page (search.r-project.org).
- Checked: R's job satisfaction p-value is 0.7827 (and "close to 0.78" simulated), as the entry
  and the test hold; larger tables in SciPy from 1.15.0 (release notes; dev runs 1.14.1, which
  refuses them); SE at most 0.5/sqrt(10,000) = 0.005; 1/(B+1) form matches R's.
- Changed: added MathWorld for the r-by-c formula (Wikipedia gives 2 by 2 only) and SciPy's
  release notes for the 1.15 claim; full addresses.

### kruskal-wallis.md - yes
- Read: NIST 7.4.1 (prc41.htm); Wikipedia "Kruskal-Wallis test" (medians only with alike
  shapes, H from mean ranks); SciPy `kruskal` page (tie-corrected H, at least 5 a group).
- Checked: example recomputed (34.7 on 2 df gives p = 2.9e-8; epsilon squared 34.7 / 1,199 =
  0.029); code's rule of at least 5 rows matches NIST's n_i > 4.
- Changed: NIST section title corrected; source notes made exact; SciPy address.

### levene.md - yes
- Read: NIST 1.3.5.10 (eda35a.htm); Wikipedia "Levene's test" (W, ANOVA of distances, df);
  SciPy `levene` page (`center` choices and their recommendations).
- Checked: W, k - 1 and n - k df; example's p (W = 4.1 on 2 and 1,197 gives 0.017); code calls
  `center="mean"`; NIST's median recommendation and Levene against Bartlett.
- Changed: source notes made exact; SciPy address. Text unchanged.

### mann-whitney.md - yes
- Read: Wikipedia "Mann-Whitney U test" (U as pair count, U / (n1 n2), rank-biserial, medians
  only under a shift); SciPy `mannwhitneyu` page (null, `method="auto"`, tie correction).
- Checked: example recomputed: U = 412,000 of 1,800 rows with r = 0.18 means U / pairs = 0.59,
  groups of about 566 and 1,234, z = 6.1, p about 9e-10, not 0.0002.
- Changed: example p 0.0002 -> 9e-10; source notes made exact; SciPy address.

### moods-median.md - yes
- Read: SciPy `median_test` page (table, `ties`, `correction`); Wikipedia "Median test"; NIST
  1.3.3.7 Box Plot and 7.1.6 (prc16.htm); Minitab's Mood's median overview and Kruskal-Wallis
  data considerations pages.
- Checked: example (17.2 on 2 df gives p = 0.0002; V = sqrt(17.2 / 1,200) = 0.12); code calls
  `median_test` with SciPy's defaults.
- Changed: NIST box plot page (no fences or "extreme outliers" there) -> NIST 7.1.6; Minitab's
  overview says only "Kruskal-Wallis without outliers", so its Kruskal-Wallis data
  considerations page added for "Mood's with outliers"; full addresses.

### one-proportion.md - yes
- Read: NIST 7.2.4 (prc24.htm, normal approximation); Wikipedia "Binomial test"; SciPy
  `binomtest` and `BinomTestResult.proportion_ci` pages (exact = Clopper-Pearson, default).
- Checked: example recomputed with `binomtest(218, 3400, 0.05)`: gap 1.4 points, interval 0.6 to
  2.3, p = 0.00029.
- Changed: example p 0.0004 -> 0.0003; added SciPy's `proportion_ci` page for Clopper-Pearson;
  NIST note says its test is the large-N approximation; full addresses.

### one-variance.md - yes
- Read: NIST 1.3.5.8 (eda358.htm) and 7.2.3 (prc23.htm); arXiv 0902.0506 abstract (asympTest);
  SciPy `scipy.stats.chi2` page.
- Checked: T, n - 1 df, two-sided rule and interval match NIST and the code; example recomputed
  (s = 2.4, n = 300: T = 430.6, p = 1.8e-6, gap 0.2 to 0.6, ratio 1.11 to 1.30).
- Changed: "leans on it more than a test of a mean does" (no source read says so) -> its error
  depends on the tails' kurtosis even with many rows, with the arXiv paper as its source.

### paired-t.md - yes
- Read: NIST 7.3.1.1 (prc311.htm); Wikipedia "Student's t-test", paired section; SciPy
  `ttest_rel` page (`confidence_interval`).
- Checked: t = mean d / (s_d / sqrt n) on n - 1 df; example recomputed (t = 4.7 on 39 df gives
  p = 0.00003, interval 1.2 to 3.0 from mean 2.1).
- Changed: source notes made exact; SciPy address. Cochran's rule is stated with no source
  listed here (see the report).

### spearman-test.md - yes
- Read: Wikipedia "Spearman's rank correlation coefficient" (definition, ties, t test, Fisher
  z with 1.06); SciPy `spearmanr` page (accuracy note).
- Checked: example recomputed (rho 0.22, n = 1,200: t = 7.8, p = 1.3e-14; Fisher z interval with
  variance 1.06 / (n - 3) gives 0.16 to 0.27 for rho near 0.215 to 0.22).
- Changed: "SciPy's p-value comes from the t distribution, reasonable for about 500 rows" ->
  SciPy's own words: an approximation accurate only for over 500 rows (its page names no t
  distribution); source notes made exact.

### correlation-test.md - yes
- Read: Wikipedia "Pearson correlation coefficient" (t test, Fisher z) and "Student's t-test"
  (slope section); NIST 1.3.3.26 (scatterp.htm) and 4.4.4 (pmd44.htm); Wikipedia
  "Heteroskedasticity-consistent standard errors"; SciPy `pearsonr` page.
- Checked: example recomputed (r = 0.31, n = 1,200: p = 3.8e-28, Fisher z 0.26 to 0.36).
- Changed: added Wikipedia's t-test page for "same p-value as the slope's test" (no listed
  source said so); NIST scatter plot address added; notes made exact. Cochran's rule unsourced
  (see the report).

### two-proportions.md - yes
- Read: NIST 7.3.3 (prc33.htm); Wikipedia "Two-proportion Z-test"; statsmodels
  `proportions_ztest` and `confint_proportions_2indep` pages; SciPy `chi2_contingency`,
  `contingency.odds_ratio` and `OddsRatioResult.confidence_interval` pages.
- Checked: pooled z; z squared equals the uncorrected chi-square (recomputed); z = 2.8 gives
  p = 0.005; gap 0.041 with its interval consistent with n = 3,400.
- Changed: Wikipedia's note no longer claims the rule of 5 (it asks for more than 10 yes and no
  a group, exact tests below 5); SciPy's guideline of 5 added as the rule's source; sources added
  for Newcombe's interval and the exact odds ratio interval; full addresses.

### two-way-anova.md - yes
- Read: statsmodels `anova_lm` page (typ, Notes on Types I to III); NIST 7.4.3 (prc43.htm);
  Wikipedia "Two-way analysis of variance".
- Checked: example recomputed (F = 17.1 on 2 and 1,196 df gives p = 5e-8, partial eta squared
  2F / (2F + 1,196) = 0.028).
- Changed: source notes made exact (NIST's title has no "(two-way)"); statsmodels address.

### welch-anova.md - yes
- Read: Wikipedia "One-way analysis of variance" and "Welch's t-test"; arXiv 2409.10812
  (section 2.3.1, Welch's weights); statsmodels `anova_oneway` page; SciPy `f_oneway` page;
  NIST 1.3.5.4 (eda354.htm).
- Checked: example's p (F = 9.8 on 2 and 640 gives 0.00006); SciPy's `equal_var` added in
  1.16.0; statsmodels' "liberal if strongly skewed"; weights n / s^2.
- Changed: added arXiv paper for the `n / s^2` weights and SciPy's `f_oneway` page for the 1.16
  claim (neither had a source); full addresses. Cochran's rule unsourced (see the report).

### welch-t.md - yes
- Read: NIST 1.3.5.3 (eda353.htm); Wikipedia "Welch's t-test" and "Student's t-test"; Delacre,
  Lakens and Leys (2017) at rips-irsp.com; SciPy `ttest_ind` page.
- Checked: NIST's phrase "robust for unequal sample sizes and/or unequal variances" matches word
  for word; t and Welch-Satterthwaite df match NIST and the code. Example: a gap of $18 with
  interval $9.50 to $26.50 on 1,050 df means t = 4.16, p = 0.00004 (and g 0.24 fits t = 4.2).
- Changed: example t = 3.9, p = 0.0001 -> t = 4.2, p = 0.00004; added Delacre et al. for the
  pooled test's inflated error and the pre-test's harm (no listed source said either).

### wilcoxon-signed-rank.md - yes
- Read: Wikipedia "Wilcoxon signed-rank test"; SciPy `wilcoxon` page (null, `zero_method`,
  `method="auto"`, statistic).
- Checked: example recomputed: 40 pairs, W = 150, no ties: SciPy's exact p = 0.00028 (the normal
  approximation gives 0.00047); 0.0004 matched neither.
- Changed: example p 0.0004 -> 0.0003; "few pairs" made SciPy's "50 or fewer, no ties or zeros";
  W named the smaller sum; source notes made exact; SciPy address.

### cramers-v-moods-median.md - yes
- Read: Wikipedia "Cramer's V" and "Median test"; SciPy `median_test` and
  `contingency.association` pages.
- Checked: formula; worked example recomputed (1, 2, 3, 7 against 4, 5, 6, 8: median 4.5, table
  1 3 / 3 1, chi-square 2, V 0.5); delivery example (140 of 200 and 160 of 400 above: V 0.28).
- Changed: Cramer (1946) and Mood (1950), books -> Wikipedia "Cramer's V" and "Median test";
  SciPy pages given full addresses.

### benjamini-hochberg.md - yes
- Read: Benjamini and Hochberg (1995), the first author's copy at www.math.tau.ac.il (sections
  3.1 and 3.2, read as page images); Wikipedia "False discovery rate"; statsmodels
  `multipletests` page.
- Checked: the 15 p-values match the test's list; BH keeps 4 (paper and statsmodels), Holm 3
  (statsmodels; the paper gives Bonferroni's and Hochberg's 3); 0.04, 0.01, 0.02 -> 0.04, 0.03,
  0.03 recomputed. The example is the paper's section 3.2, not section 4 as the test's comment says.
- Changed: "positive dependence is the usual case when one Target is screened" (unsupported)
  trimmed to "though not under every kind of dependence"; B and Y (2001) -> Wikipedia "False
  discovery rate"; full addresses.

### holm.md - yes
- Read: Wikipedia "Holm-Bonferroni method"; Benjamini and Hochberg (1995), section 3.2 (first
  author's copy); statsmodels `multipletests` page.
- Checked: adjusted p-values (running maximum of (m - j + 1) p); 0.04, 0.01, 0.02 -> 0.04, 0.03,
  0.04 and the 15-value example keeping 3, recomputed with statsmodels; 0.004 x 3 = 0.012;
  1 - 0.95^10 = 0.40.
- Changed: Holm (1979), a paywalled paper -> Wikipedia "Holm-Bonferroni method"; added the BH
  paper for the 15 p-values; statsmodels address.

### why-no-significant.md - yes
- Read: tandfonline refused (403) both ASA papers; read the ASA's 2016 news release listing the
  six principles (www.amstat.org, as text); the 2019 editorial's open-access text from a copy
  on sites.pitt.edu (sections 2 and 3.1); Wikipedia "Statistical significance" and "Effect size".
- Checked: principles 3 and 5; "don't say it" and interval estimates; examples (0.2 days, 0.1 to
  0.3 at n = 240,000 gives p about 0.0001; 0.4 points, -0.9 to 1.7).
- Changed: Wasserstein and Lazar (2016), refused -> the ASA's own release of the statement;
  Wikipedia "Statistical significance" doesn't say large samples pass tiny effects -> added
  Wikipedia "Effect size" for it; 2019 editorial kept at its open-access tandfonline address.

### why-no-stepwise.md - yes
- Read: Wikipedia "Stepwise regression" and "Training, validation, and test data sets"; Harrell's
  Regression Modeling Strategies notes, 4.3 (hbiostat.org); Smith (2018) abstract at
  scholarship.claremont.edu (springeropen redirects to a sign-in); statlearning.com (the book's
  PDF link didn't load, so ISLR was not read).
- Checked: each criticism against the pages read.
- Changed: "coefficients further from zero" -> "biased"; "a fresh sample keeps a different set"
  (no page read says so) -> "fits much worse on fresh data" (Wikipedia); ISLR (unread) ->
  Wikipedia's data sets page; Harrell's notes added; Smith's address -> the author's college.

## Batch C

Shared sources read this session: Lin and Aloe (2021) on PMC7770064, sections 2.1-2.3; Steiger
(2004) from statpower.net, pp. 164-170; Tomczak and Tomczak (2014) from tss.awf.poznan.pl, pp.
22-24; Helwig (2017) bootstrap notes, University of Minnesota; Qing and Valliant (2024) FCSM slides
on statspolicy.gov, slide 5 (Cochran's rule, n > 25 skew squared, 95% interval covering at least
94%).

### bootstrap-interval.md - yes
- Read: Wikipedia "Bootstrapping (statistics)" (case resampling, percentile, block, cluster); Helwig notes (percentile slides 15-16, BCa slides 35-37); Qing and Valliant slide 5.
- Checked: coverage claim recomputed with the test's seed: 0.907 ("about 91 in 100").
- Changed: Efron-Tibshirani and Cochran 1977 -> Wikipedia, Helwig, Qing-Valliant; "BCa better in small samples" -> "more accurate (second order), acceleration by jackknife"; "very small groups it is too narrow" -> "tends to be too narrow"; rule's purpose (at least 94 in 100) added.

### cohens-d.md - yes
- Read: Wikipedia "Effect size" (Cohen's d, pooled SD, variance form); Lin and Aloe sec. 2.2 eq. 6; Qing-Valliant.
- Checked: d = 0.59702, SE = 0.20441 recomputed from 103/100, 5.5/4.5, 50/50; matches tests.
- Changed: Cohen 1988, Hedges-Olkin 1985, Borenstein 2009, Cochran 1977 -> Wikipedia, Lin-Aloe, Qing-Valliant; example now stated as the tests', recomputed from the formulas.

### hedges-g.md - yes
- Read: Wikipedia "Effect size" (Hedges' g, J approx); Lin and Aloe sec. 2.2-2.3 (g = J d, J approx 1-3/(4m-1), Var(g) = J^2 Var(d)).
- Checked: J = 0.99233, g = 0.59244, SE = 0.20284; matches tests.
- Changed: Hedges 1981, Borenstein 2009, Cochran 1977 -> Wikipedia, Lin-Aloe, Qing-Valliant.

### epsilon-squared.md - yes
- Read: Tomczak and Tomczak p. 24 (E2_R = H/((n^2-1)/(n+1)), 0 to 1); Wikipedia "Kruskal-Wallis test" (H as (N-1) SSB/SST of ranks).
- Checked: ranks 1-3 vs 4-6: H = 3.857 = 27/7, epsilon squared 0.771.
- Changed: Kelley 1935 (a different, ANOVA epsilon) and Kruskal-Wallis 1952 removed; Tomczak now with free address; added that epsilon squared is the ranks' between-group share.

### eta-squared.md - yes
- Read: Wikipedia "Effect size" (eta squared, its upward bias); Wikipedia "Correlation ratio"; Steiger 2004 pp. 168-170 (procedure, lower limit 0, eq. 16-17); statsmodels anova_lm docs.
- Checked: example eta2 0.12, n 3,000, 5 groups: Steiger interval 0.098 to 0.141 ("0.10 to 0.14").
- Changed: Cohen 1988 -> Wikipedia x2; Steiger given free address; garbled example sentence fixed; noted Steiger's method is set out for equal group sizes.

### omega-squared.md - yes
- Read: Wikipedia "Effect size" (omega squared formula); Tomczak p. 22 (same formula); Steiger 2004.
- Checked: groups 1-3, 4-6, 7-9: SSB 54, SSW 6, omega2 52/61 = 0.852, eta2 0.9. Example with eta2 0.12, n 3,000, k 5 gives omega2 0.119, not 0.11.
- Changed: example 11%/0.11 -> 12%/0.12 with a line on the tiny correction; "as is conventional" (truncation at 0) trimmed; Hays/Olejnik-Algina sources -> Wikipedia, Tomczak.

### mean-difference.md - yes
- Read: Wikipedia "Welch's t-test"; SciPy ttest_ind docs (equal_var=False, confidence_interval); Qing-Valliant slide 5 (also: rule justifies textbooks' 30 when skew small).
- Checked: rule matches code (ROWS_PER_SQUARED_SKEW = 25, floor 30).
- Changed: Welch 1947, Cochran 1977 -> Wikipedia, Qing-Valliant; SciPy given address.

### median-difference.md - yes
- Read: Wikipedia "Bootstrapping (statistics)"; Helwig notes.
- Checked: nothing numeric beyond the illustrative example.
- Changed: Efron-Tibshirani -> Wikipedia, Helwig.

### odds-ratio.md - yes
- Read: Wikipedia "Odds ratio" (sample OR, conditional MLE, relation to RR); R fisher.test page (stat.ethz.ch and search.r-project.org; conditional MLE, TeaTasting table); SciPy contingency.odds_ratio docs.
- Checked: tea table conditional OR 6.40832 (SciPy), sample OR 9; example 12% vs 8%, 1,200 each: OR 1.568 (1.19 to 2.08), ratio of shares 1.5.
- Changed: Fisher 1935, Agresti 2013 -> Wikipedia, R page; "R's fisher.test gives 6.408309" (R's printed output not on a page read) -> "the conditional estimate is 6.408, against a sample odds ratio of 9".

### rank-biserial.md - yes
- Read: Wikipedia "Mann-Whitney U test", "Rank-biserial correlation" (Wendt 2U1/(n1n2) - 1, Kerby f - u, ties half); statsmodels rank_compare_2indep docs (Brunner-Munzel, P(x1>x2)+0.5P(=), permutation advised under 10).
- Checked: 1,3,5 vs 2,4,6: U = 3, r = -1/3; example 64% -> 0.28.
- Changed: Wendt 1972, Kerby 2014, Brunner-Munzel 2000 -> Wikipedia, statsmodels docs.

### risk-difference.md - yes
- Read: R DescTools BinomDiffCI page (Newcombe via Wilson score, method 10 "Score, no CC", Wald poor, same 56/70 vs 48/80 example); Wikipedia "Binomial proportion confidence interval"; statsmodels confint_proportions_2indep docs.
- Checked: 56/70 vs 48/80: 0.2, interval 0.05243 to 0.33387 (statsmodels newcomb); example 1.5 to 6.6 points fits an uneven split of 2,400 (about 900 against 1,500).
- Changed: Newcombe 1998 (paywalled, no free copy found) -> DescTools, Wikipedia, statsmodels; example now stated as the tests' (labelled Newcombe's there), not as read in Newcombe.

### standardized-mean-difference.md - yes
- Read: Austin 2009, PMC3472075, sec. 3.2 (equation 1 image: (m_t - m_c)/sqrt((s_t^2+s_c^2)/2); not swayed by n; 0.1 proposed, "no clear consensus"; sec. 4.1.3/6 means can hide spread); Wikipedia "Effect size".
- Checked: formula matches entry.
- Changed: "the 0.1 line is the convention" -> "some take 0.1 as meaningful imbalance; Austin notes no clear consensus"; addresses updated.

### correlation-ratio.md - yes
- Read: Wikipedia "Correlation ratio" (SSB/SST, 0 to 1); Wikipedia "Effect size" (eta squared overstates).
- Checked: eta 0.35 -> eta2 0.1225; interval 0.32-0.38 squares to 0.10-0.14, matching eta squared's.
- Changed: addresses and what each supports; added Effect size for the upward bias.

### pearson-r.md - yes
- Read: Wikipedia "Pearson correlation coefficient" (range, r^2, outliers, Fisher CI); Wikipedia "Fisher transformation" (SE 1/sqrt(N-3), bivariate normal); SciPy pearsonr docs.
- Checked: r 0.42, n 1,200: 0.372 to 0.466 ("0.37 to 0.47"); r^2 0.176 ("0.18").
- Changed: addresses and what each supports.

### point-biserial.md - yes
- Read: Wikipedia "Point-biserial correlation coefficient" (formula with s_n, = Pearson, split narrows range); SciPy pointbiserialr docs.
- Checked: r 0.18, n 2,400: 0.141 to 0.218 ("0.14 to 0.22"); formula matches.
- Changed: addresses and what each supports.

### spearman-rho.md - yes
- Read: Wikipedia "Spearman's rank correlation coefficient" (ranks, ties, z = sqrt((n-3)/1.06) F(r), raw wikitext checked); SciPy spearmanr docs.
- Checked: rho 0.38, n 1,200, variance 1.06/(n-3): 0.329 to 0.429 ("0.33 to 0.43"); code uses 1.06.
- Changed: "approximation made for data without ties" (unsupported) trimmed to "an approximation"; noted Wikipedia gives 1.06 for testing against zero, the Toolbox uses it for the interval.

### ks-statistic.md - yes
- Read: NIST 1.3.5.16 (one-sample only); Wikipedia "Kolmogorov-Smirnov test" (two-sample D, nonparametric, ties); SciPy ks_2samp docs.
- Checked: definitions match.
- Changed: NIST described as the one-sample form; Wikipedia address fixed to the en-dash title; SciPy address added.

### energy-distance.md - yes
- Read: Wikipedia "Energy distance" (D^2 = 2E|X-Y| - E|X-X'| - E|Y-Y'|, D its root, 0 iff F = G, E-statistic 2A-B-C); SciPy cdist docs.
- Checked: code computes 2A - B - C with V-statistic means, as entry says.
- Changed: Szekely-Rizzo 2013 (paywalled) removed, named in prose via Wikipedia; addresses added.

### wasserstein-distance.md - yes
- Read: Wikipedia "Wasserstein metric" (lead, 1-D formulas, metric); Wikipedia "Total variation distance of probability measures" (half L1; transport cost with 1{x != y}); SciPy wasserstein_distance docs.
- Checked: quantile grid (k+0.5)/100 in code; test tolerance 3% on 560-value weeks.
- Changed: category distance claim now sourced to the TV-distance article (Wasserstein article doesn't state it); SciPy address added.

### percentile-contrast.md - yes
- Read: Wikipedia "Standardized coefficient" (criticism, cites Greenland et al. 1986); R rms summary.rms page (inter-quartile-range effects by default).
- Checked: $1.50 x (30 - 10) = $30; interval = slope interval x IQR, as code does.
- Changed: Greenland 1986 (paywalled) -> Wikipedia, rms page; standardized-coefficient sentence trimmed to what Wikipedia supports.

### unit-resampled-interval.md - yes
- Read: Cameron and Miller 2015, eScholarship PDF (sec. II.A-B default SEs too small; II.F pairs cluster bootstrap); Wikipedia "Bootstrapping (statistics)" cluster data; Helwig notes.
- Checked: coverage recomputed with the test's seed: Units 0.92, rows 0.47.
- Changed: "section VI.C" (that is the percentile-t refinement) -> "pairs cluster bootstrap, section II.F"; Efron-Tibshirani -> Wikipedia, Helwig.

### condition-indices.md - yes
- Read: SAS/STAT 14.1 "Collinearity Diagnostics" (scaling with intercept, indices, proportions > ~0.5 for two or more, BKW's 10 and 100); Wicklin 2020 SAS blog (30 "many authors use"); Wikipedia "Multicollinearity".
- Checked: two centred Predictors with VIF 30 give a condition index about 11 (< 30), as the entry says.
- Changed: "(Belsley, Kuh and Welsch's rule)" for 30 -> 0.5 rule from SAS's guide, 30 as the cutoff many use, BKW's 10 noted; SAS page given its address.

### gvif.md - yes
- Read: car vif page (search.r-project.org); car R/vif.R source (CRAN GitHub mirror: det(R11) det(R22)/det(R) on coefficient correlations); glmtoolbox gvif.lm page (df 1 -> VIF).
- Checked: numerically, GVIF from predictor correlations = from coefficient correlations = det(R11) det(P11), and is the same whichever level is left out while the dummies' own VIFs change; 4.4^(1/4) = 1.45, 4.4^(1/2) = 2.10.
- Changed: car reference given an address; source and glmtoolbox added.

### vif.md - yes
- Read: Wikipedia "Variance inflation factor" (1/(1-R^2), sqrt for SE, 10 Kutner, 5 Sheather); Wikipedia "Ordinary least squares" (unbiased, precision falls); Wikipedia "Multicollinearity" (prediction, extrapolation); statsmodels variance_inflation_factor docs.
- Checked: sqrt(35.7) = 5.97 ("about six"); VIF 9 -> 3 times wider.
- Changed: ISLR (James et al. 2021) not read (PDF over the fetch limit) -> Wikipedia VIF; attribution in prose -> "a common rule of thumb".

### vif-pruning.md - yes
- Read: Wikipedia VIF, OLS, "Freedman's paradox", "Stepwise regression" (Criticism), "Multicollinearity" (Misuse).
- Checked: VIFs 35.73, 32.95, 9.09 recomputed from the test's data; the "after" 8.15/8.14 are the code's Proposal text (statsmodels on all remaining gives 8.16/8.16; the code's numbers come after both groups' drops).
- Changed: ISLR -> Wikipedia; unsupported "one of the conditions for those tests to be valid" trimmed; Multicollinearity's contrary view on VIF pruning added to Sources.

## Batch D

### baseline-model.md - yes
- Read: en.wikipedia.org/wiki/Median ("Optimality property");
  scikit-learn.org/stable/modules/model_evaluation.html#dummy-estimators (3.4.8).
- Checked: median minimizes summed absolute misses; code (fit_baseline) uses the Training
  median / class shares, reads no Predictor.
- Changed: "the single value" -> "a value" (median not unique for an even count); addresses and
  sections added.

### calibration-curve.md - yes
- Read: en.wikipedia.org/wiki/Calibration_(statistics) (lead, forecasting, classification);
  scikit-learn.org/stable/modules/calibration.html (1.16.1); calibration_curve API page;
  en.wikipedia.org/wiki/Binomial_proportion_confidence_interval ("Wilson score interval").
- Checked: equal-count bins (calibration_curve_of, calibration_chart's quantile edges); chart
  draws each bin's 95% Wilson interval; calibration measure = share of yes less mean chance.
- Changed: "bins of equal rows" -> "about equal rows"; added the chart's Wilson interval (rows
  treated as independent); added calibration_curve API and Wilson sources.

### combination-predictors.md - yes
- Read: en.wikipedia.org/wiki/Spurious_correlation_of_ratios.
- Checked: Pearson's shared-denominator correlation; code (combination, _check_combination,
  _combination_evidence): ratio/difference of two, product/sum of 2+, missing and 0 rows counted.
- Changed: address added; nothing else.

### currency-and-percentages.md - yes
- Read: docs.python.org/3/tutorial/floatingpoint.html; docs.python.org/3/library/sys.html
  (sys.float_info, dig = 15); en.wikipedia.org/wiki/Double-precision_floating-point_format.
- Checked: cache.measure_values strips $ , % and reads each by float; every value must read
  (needs_every_value).
- Changed: "holds about 15 digits of precision" -> gives back any number of up to 15 digits as
  written; vague "documentation of float" -> the Python tutorial and Wikipedia's binary64 page
  (sys.float_info's address holds a glossary-avoided word, "library"); one line rewrapped.

### day-of-week.md - yes
- Read: pandas Series.dt.day_name and Series.dt.day_of_week pages;
  en.wikipedia.org/wiki/Dummy_variable_(statistics) ("Function and use").
- Checked: code uses dt.day_name with levels Monday..Sunday, unordered; UTC timestamps.
- Changed: dt.dayofweek (deprecated in pandas 3.1) -> dt.day_of_week, plus dt.day_name, which the
  code uses; addresses added.

### days-since-first-date.md - yes
- Read: pandas Series.dt.normalize and Series.dt.days pages.
- Checked: code normalizes then counts whole days from the Proposal's first date; $0.15 x 365 =
  $55.
- Changed: Timedelta.days -> Series.dt.days (what the code uses); addresses added.

### deep-learning.md - yes
- Read: en.wikipedia.org/wiki/Deep_learning (lead, History, Overview);
  scikit-learn.org/stable/modules/neural_networks_supervised.html;
  en.wikipedia.org/wiki/Gradient_boosting (lead); arxiv.org/abs/2207.08815 (Grinsztajn et al.).
- Checked: layers as weighted sums through a non-linear function, gradient descent; the five
  libraries (tools/toolbox_registry.py).
- Changed: scikit-learn does hold a small neural network, so "needs software beyond the five" ->
  "done at scale"; "tree ensembles commonly used in place of" -> matched or beat in a published
  benchmark of medium-sized tables; two sources added.

### elastic-net.md - yes
- Read: en.wikipedia.org/wiki/Elastic_net_regularization; en.wikipedia.org/wiki/Lasso_(statistics);
  en.wikipedia.org/wiki/Stepwise_regression ("Criticism"); scikit-learn ElasticNetCV API page.
- Checked: objective 1/(2n)||y-Xw||^2 + a*r*|w|_1 + 0.5*a*(1-r)*||w||^2 with r = 0.5 (code);
  100 alphas; folds by Unit (GroupKFold) else 5 blocks; 20 terms; OLS HC3 on Validation.
- Changed: added the no-Unit fold case; the ridge part "shrinks groups together" -> keeps a group
  where the lasso keeps one (what the page says); post-selection claim now cites Stepwise
  regression (Lasso page holds no such claim); ElasticNetCV address and objective.

### gamma-regression.md - yes
- Read: en.wikipedia.org/wiki/Gamma_distribution; en.wikipedia.org/wiki/Generalized_linear_model;
  statsmodels Gamma family page and GLM.fit page; en.wikipedia.org/wiki/Smearing_retransformation.
- Checked: variance phi*mu^2 (statsmodels mu_squared); phi = Pearson chi2 / df_resid
  (statsmodels X2, and streamed_fits.glm_fit); log link, HC0, IRLS; 1.18 = 18% higher.
- Changed: "they part where the log-scale misses are lopsided" -> where their spread changes
  along the Predictors (smearing copes with any shape, not with a changing spread); "estimated
  from the Pearson residuals" -> Pearson's chi2 over its df; vague statsmodels page -> the two
  pages that say it; addresses added.

### gradient-boosting.md - yes
- Read: en.wikipedia.org/wiki/Gradient_boosting; scikit-learn ensemble.html (1.11.1, HGB);
  HistGradientBoostingRegressor API page; en.wikipedia.org/wiki/Median.
- Checked: code's losses (absolute_error, poisson, classifier), native categories, 200,000-row
  sample; max_bins 255 + 1 missing; validation_fraction 0.1.
- Changed: "on business data it often predicts better" -> where the data hold such shapes it can;
  early stopping holds out a tenth only above 10,000 rows (said always); "a byte per value"
  restated as 255 + 1 bins fit a byte; API and Median sources added.

### hierarchical-clustering-on-rows.md - yes
- Read: en.wikipedia.org/wiki/Hierarchical_clustering ("Complexity"); SciPy linkage page;
  scikit-learn AgglomerativeClustering page.
- Checked: n(n-1)/2 x 8 bytes: 1e6 rows 4.0 TB, 1e4 rows 400 MB, 400 weeks 638 KB; code uses
  sklearn AgglomerativeClustering(ward, chain connectivity) as Periods' cross-check.
- Changed: the Toolbox's Ward step is scikit-learn's, joining only neighbouring weeks, as a
  cross-check (entry implied SciPy linkage grouped weeks); AgglomerativeClustering source added.

### k-nearest-neighbours.md - yes
- Read: en.wikipedia.org/wiki/K-nearest_neighbors_algorithm; scikit-learn neighbors.html (1.6);
  KNeighborsRegressor and config_context API pages.
- Checked: code k = 25, 20,000-row sample, StandardScaler, working_memory 64 vs default 1024 MiB;
  uniform weights, Euclidean; rare 0/1 column's std smallest so stretched most.
- Changed: "a search tree ... works for a few Predictors only" -> scikit-learn tries one only for
  15 columns or fewer; "Gradient boosting copes far better" (unsourced) -> measures no distances;
  two API sources added.

### kernel-svm.md - yes
- Read: en.wikipedia.org/wiki/Support_vector_machine; scikit-learn svm.html (1.4.1.2, 1.4.4,
  1.4.5).
- Checked: n^2 x 8 bytes at 1e6 rows = 8 TB; solver time between n_features*n^2 and *n^3; Platt
  on five folds, may disagree with predict.
- Changed: "time and memory grow with the square" -> time does; the full table would pass memory,
  and scikit-learn holds part of it in a 200 MB cache; addresses and sections added.

### linear-discriminant-analysis.md - yes
- Read: en.wikipedia.org/wiki/Linear_discriminant_analysis; scikit-learn lda_qda.html (1.2.2.2).
- Checked: code LinearDiscriminantAnalysis on the 200,000-row sample design without constant.
- Changed: "needs fewer rows than the Logit for the same accuracy" -> stronger where its picture
  holds and works on fewer rows (what Wikipedia says); Mahalanobis rule now allows for class
  shares; scikit-learn's page cited for the Mahalanobis reading.

### linear-svm.md - yes
- Read: en.wikipedia.org/wiki/Support_vector_machine; en.wikipedia.org/wiki/Platt_scaling;
  LinearSVC and CalibratedClassifierCV API pages; scikit-learn calibration.html.
- Checked: code StandardScaler + CalibratedClassifierCV(LinearSVC, cv=3), sigmoid default, OvR.
- Changed: formula: the entry gave the hinge loss; LinearSVC (the code's) uses the squared hinge
  by default - entry now says so (code not touched); how the three folds give chances; sources.

### log-ols.md - yes
- Read: en.wikipedia.org/wiki/Ordinary_least_squares; en.wikipedia.org/wiki/Log-normal_distribution;
  en.wikipedia.org/wiki/Smearing_retransformation; CRAN Hmisc transace page (smearingEst).
- Checked: exp(0.5) - 1 = 64.9%, exp(0.05) - 1 = 5.1%; code smeared_means = exp(pred) x
  mean(exp(residuals)), HC3, refused at zeros.
- Changed: "exp of the predicted log estimates the median" now "where e is symmetric", with the
  log-normal's median and mean; "a few thousand at a time" -> a chunk of rows (chunks hold ~1M
  values, often 50,000+ rows); Duan's estimate now cited to the CRAN Hmisc page (the Wikipedia
  page gives only the normal-theory factor).

### logit.md - yes
- Read: en.wikipedia.org/wiki/Logistic_regression (3.5, 3.6, 6);
  en.wikipedia.org/wiki/Separation_(statistics); en.wikipedia.org/wiki/Heteroskedasticity-consistent_standard_errors.
- Checked: odds 1.8 x (7/93) -> 11.9% ~ 12%; statsmodels maps HC1-3 to HC0 for GLM/Logit (ran
  it); code HC0, alternative proposes merging the level or leaving the Predictor out.
- Changed: error: HC0 was said to stay right "as when rows of one site move together" - it
  assumes independent rows (now said, with the Units resampling); "a few thousand at a time" ->
  a chunk of rows; HC page added.

### multinomial-logit.md - yes
- Read: en.wikipedia.org/wiki/Multinomial_logistic_regression; statsmodels MNLogit page.
- Checked: code MNLogit on the sample, classes[1:] against the first, refused past 6 classes.
- Changed: addresses and sections only.

### naive-bayes.md - yes
- Read: en.wikipedia.org/wiki/Naive_Bayes_classifier; scikit-learn naive_bayes.html (1.9).
- Checked: code GaussianNB.partial_fit over _chunks_of (PREDICT_ROWS = 100,000 rows a chunk).
- Changed: "a few thousand rows at a time" -> up to 100,000 rows at a time; addresses added.

### ols-hc3.md - yes
- Read: en.wikipedia.org/wiki/Ordinary_least_squares; Wikipedia HC standard errors page;
  statsmodels RegressionResults.HC3_se page.
- Checked: HC3 = (X'X)^-1 X' diag(e^2/(1-h)^2) X (X'X)^-1 matches streamed_fits (and refusal at
  leverage 1); HC3 best in small samples (Long & Ervin, via Wikipedia).
- Changed: "a few thousand at a time, so a million rows fit in a few megabytes" -> a chunk of
  about 8 MB of values at a time; vague statsmodels page -> HC3_se page with the formula.

### negative-binomial-regression.md - yes
- Read: en.wikipedia.org/wiki/Negative_binomial_distribution ("Alternative formulations",
  "Overdispersed Poisson"); en.wikipedia.org/wiki/Poisson_regression; statsmodels NegativeBinomial
  family page.
- Checked: variance mu + alpha mu^2 (Wikipedia, statsmodels, streamed_fits._variance_of); 4 +
  0.5 x 16 = 12 = 3 x 4; proposed at alpha's interval > 0 and Pearson ratio >= 1.2 (code).
- Changed: "a few thousand at a time" -> a chunk of rows; vague statsmodels GLM page -> the
  NegativeBinomial family page; addresses added.

### ordered-logit.md - yes
- Read: en.wikipedia.org/wiki/Ordered_logit; statsmodels OrderedModel page and its ordinal
  regression notebook; stats.oarc.ucla.edu/r/dae/ordinal-logistic-regression/.
- Checked: P(level <= j) = F(c_j - xb) matches statsmodels; no constant (statsmodels raises on
  one; code drops it).
- Changed: exp(b) as an odds ratio was unsourced on Wikipedia -> UCLA page added; addresses.

### overdispersion-check.md - yes
- Read: en.wikipedia.org/wiki/Overdispersion; Wikipedia Negative binomial and Poisson regression;
  CRAN overdisp README and AER dispersiontest pages; statsmodels GLM.fit (Pearson X2).
- Checked: z = ((y-mu)^2 - y)/mu on mu, no constant (overdisp page) = code; E[z] = alpha mu;
  sqrt(1.8) = 1.34; 5 + 0.42 x 25 = 15.5 ~ 3 x 5; chunks of 100,000 rows (PREDICT_ROWS).
- Changed: "statsmodels ships no such check" is not quite so (statsmodels 0.14 has a private
  test_poisson_dispersion with the same C-T regression, tests only) -> "gives no alpha with an
  interval"; "a few thousand at a time" -> a chunk / up to 100,000; C-T regression sourced.

### poisson-regression.md - yes
- Read: en.wikipedia.org/wiki/Poisson_regression; stats.oarc.ucla.edu/r/dae/poisson-regression/.
- Checked: log link, exp(b) multiple; code HC0, refusal of negative/fractional counts.
- Changed: Wikipedia HC page did not support HC0 for Poisson -> replaced by the UCLA page
  (robust HC0 SEs for overdispersion, after Cameron and Trivedi 2009); "a few thousand" -> a chunk.

### pooled-rare-levels.md - yes
- Read: en.wikipedia.org/wiki/Listwise_deletion; en.wikipedia.org/wiki/Separation_(statistics).
- Checked: code RARE_LEVEL_ROWS 100, MOST_LEVELS 50, "Other" / "Other (pooled)", Lineage entry;
  complete rows over every list and the Unit key; prepare's "was missing" Proposal exists.
- Changed: addresses and sections only.

## Batch E

### quadratic-discriminant-analysis.md - yes
- Read: en.wikipedia.org/wiki/Quadratic_classifier; en.wikipedia.org/wiki/Linear_discriminant_analysis
  (Assumptions); scikit-learn.org/stable/modules/lda_qda.html.
- Checked: own spread per class, quadratic boundary, bell-curve classes; the code's refusal and
  proposed alternative (suite_models qda row).
- Changed: addresses added; "needs many more rows than LDA ... LDA steadier" (no source) trimmed to
  each class's table resting on its own rows, plus LDA page's smallest-class rule; LDA page added.

### quantile-regression.md - yes
- Read: en.wikipedia.org/wiki/Quantile_regression (loss, heteroscedasticity);
  statsmodels QuantReg.fit docs (vcov='robust' default).
- Checked: pinball loss weights q above / 1 − q below; robust standard errors; code fits q=0.5, 0.9
  and scores the share at or below.
- Changed: addresses added; statsmodels source narrowed to QuantReg.fit page.

### random-forest.md - yes
- Read: en.wikipedia.org/wiki/Random_forest; scikit-learn RandomForestRegressor and
  RandomForestClassifier API pages.
- Checked: code's 100 trees, max_leaf_nodes 1,000, max_samples 20,000; max_features defaults (all /
  sqrt); predict_proba is the mean of the trees' chances, not a share of votes.
- Changed: "their share of votes for each class" -> "the mean of the trees' chances of each class";
  growth "best split first, until 1,000 leaves or no split is left"; addresses added.

### robust-regression.md - yes
- Read: en.wikipedia.org/wiki/Robust_regression; en.wikipedia.org/wiki/Huber_loss; statsmodels
  HuberT, HuberT.weights, RLM.fit, robust.scale.mad pages.
- Checked: 1.345, weight 1 then t/|z|, MAD/0.6745 about 0 (code uses center=0), stop on deviance at
  1e-8, H1 default; code's _huber_fit matches.
- Changed: Wikipedia "Huber loss" holds neither 1.345 nor the weight: statsmodels HuberT pages added
  for them; RLM source pointed at RLM.fit and mad pages; addresses added.

### shallow-tree.md - yes
- Read: en.wikipedia.org/wiki/Decision_tree_learning; scikit-learn.org/stable/modules/tree.html;
  web.stanford.edu/class/stats202/notes/Tree/Some-details.html; rpart long intro (CRAN) section 6.2.
- Checked: code's depth 3, leaf max(100, 1%), level ranks by Target mean (most common class's share
  for several classes); CART Gini / squared error.
- Changed: ESL 9.2.4 (book PDF no longer at its address: 404) -> Stanford STATS 202 notes and the
  rpart vignette; scikit-learn tree guide added; addresses added.

### skill-against-baseline.md - yes
- Read: en.wikipedia.org/wiki/Brier_score; en.wikipedia.org/wiki/Forecast_skill; scikit-learn
  d2_absolute_error_score API page.
- Checked: code's 1 − Σ|y − ŷ| / Σ|y − b| and Brier form; each class against the rest
  (_scored_columns_of); D² set against the median.
- Changed: "D² score" user-guide section -> its API page (readable); addresses added.

### smearing.md - yes
- Read: en.wikipedia.org/wiki/Smearing_retransformation; en.wikipedia.org/wiki/Log-normal_distribution;
  arXiv 2611.01485 appendix F.2.2; pmc.ncbi.nlm.nih.gov/articles/PMC3470917.
- Checked: code's exp(pred) × mean(exp(residuals)); Wikipedia gives only the bell-curve correction.
- Changed: Duan's formula and the steady-spread rule now cited to arXiv 2611.01485 and the PMC
  review; "a Gamma model is better there" (unsupported) -> "needs no such correction".

### uncapped-random-forest.md - yes
- Read: en.wikipedia.org/wiki/Random_forest; scikit-learn.org/stable/modules/ensemble.html
  (Parameters: size O(M N log N)).
- Checked: pickled a 100-tree, 1,000-leaf forest on 20,000-row draws: 14 to 16 MB; 1M rows ->
  about 1.3 million nodes a tree, 100 trees about 130 million.
- Changed: "a few megabytes" -> "about 15 megabytes"; "hundreds of millions of nodes" -> "over a
  hundred million nodes"; addresses added.

### segment-clusters.md - yes
- Read: en.wikipedia.org/wiki/K-means_clustering; scikit-learn clustering guide (K-means, Mini Batch);
  scikit-learn MiniBatchKMeans API (n_init); arxiv.org/abs/2012.02936 abstract.
- Checked: code's 5 clusters, MiniBatchKMeans n_init=3, 100,000-row sample, median/IQR scaling.
- Changed: "keeps memory low" (docs say less computation) -> "takes less work"; "keeps the best of
  3 starts" -> "runs from the best of 3 starting placements" (MiniBatchKMeans runs once from the
  best init); MiniBatchKMeans API page added; source format.

### segment-error-measures.md - yes
- Read: scikit-learn model_evaluation ("Which scoring function should I use?"); d2_absolute_error_score
  API; arXiv 0912.0902 section 1; Wikipedia ROC; scikit-learn calibration guide; Cameron and Miller's
  free copy (abstract, finite-cluster correction text); Wikipedia Clustered standard errors;
  Wikipedia Regression toward the mean.
- Checked: code's measures, floors (100 rows, 5 Units), cluster-robust share variance
  G/(G−1) Σ(m_g − p n_g)² / n² = Wikipedia's CR form with one term.
- Changed: Gneiting cited for "MSE follows the mean" only, not for robustness of the median;
  Wikipedia Clustered standard errors and the D² API page added; journal names, source format.

### tree-on-errors-and-scan.md - yes
- Read: Wikipedia Decision tree learning; scikit-learn tree guide (missing values); Stanford STATS 202
  notes; rpart vignette 6.2; arXiv 1807.06068 (conclusion: tree non-overlapping, lattice
  overlapping); arXiv 1809.07424 (decision trees on failures); Atzmueller 2015 author copy
  (uni-kassel), "Quality functions"; Wikipedia Regression toward the mean.
- Checked: code's 0/1 regression tree, ranks by share, 5 bins, sqrt(n)(p − p0) score, top 10,
  pair rule; quarter-rows arithmetic; C(20,2) = 190.
- Changed: ESL 9.2.4 (unreachable) -> STATS 202 notes and rpart vignette (prose cite too); Slice
  Finder retitled to its arXiv title; Atzmueller 2015 added for the scan score (was uncited).

### the-split.md - yes
- Read: Roberts et al. 2017 via a coauthor's copy at biometrie.uni-freiburg.de (Wiley refuses
  fetches); arXiv 2207.07048 (L3.1, L3.2; cell.com refuses fetches); arXiv 1207.5625 abstract;
  scikit-learn cross_validation guide; Wikipedia Stratified sampling.
- Checked: claims on random splits flattering, leakage by time and by Units, rule fixed beforehand.
- Changed: Roberts and Kapoor addresses replaced with readable copies; Cochran 1977 (book) ->
  Wikipedia Stratified sampling.

### stratum-weights.md - yes
- Read: en.wikipedia.org/wiki/Stratified_sampling. Penn State STAT 506 lesson 6 could not be read
  (certificate error on every fetch), so it was removed.
- Checked: code's weight = stratum share of all kept rows / share of the part; 2.0 / 6.0 = 0.33.
- Changed: Cochran 1977 and STAT 506 removed; "same as post-stratification" (no readable source)
  -> the stratified mean, each stratum weighted by its share of the whole.

### periods.md - yes
- Read: arXiv 1801.00718 sections 5.1.1 and 6.3; Wikipedia Change detection; Wikipedia Seasonality.
- Checked: claims match; formula detail lives in the dynamic-programming entry.
- Changed: Truong's support stated with its sections; source notes tightened.

### dynamic-programming-periods.md - yes
- Read: arXiv 1801.00718 5.1.1 (Opt, O(K T²)) and 6.3 (pen_mBIC = 3|T| log T + Σ log((t_{k+1}−t_k)/T),
  for mean shift with c_L2); Wikipedia Energy distance, Elbow method (Criticism), BIC (Gaussian
  special case); scikit-learn AgglomerativeClustering API.
- Checked: code's modified BIC and cost (sum over ordered pairs / 2n) match the entry and source.
- Changed: AgglomerativeClustering given its address; source format; penalty written out.

### block-bootstrap.md - yes
- Read: Wikipedia Bootstrapping (Block bootstrap); arch optimal_block_length docs, arch source
  (base.html), arch MovingBlockBootstrap docs; CRAN blocklength refman (pwsd); Patton's own copy of
  the 2009 correction (text only, formulas not extractable).
- Checked: code = arch's circular length: band 2√(log10 n / n), 5 in a row, M = 2m̂, flat-top
  min(1, 2(1−|x|)), (1.5 (G/g)²)^(1/3) n^(1/3), cap min(3√n, n/3); AR(1) 0.5, n = 20,000:
  theory 37.6, code mean 35.8; coverage at n = 300: 0.90 (block) vs 0.77 (plain), 300 series.
- Changed: four paywalled papers -> Wikipedia, arch docs and source, CRAN blocklength; entry now
  says the constant is the circular bootstrap's and states the flat-top weights.

### block-permutation-test.md - yes
- Read: Wikipedia Permutation test (Method, Limitations); arxiv.org/html/1306.4933v2 section 2.4;
  arxiv.org/html/1603.05766v1 sections 5, 6.1, 6.2; Wikipedia Bootstrapping (Block bootstrap).
- Checked: code's 199 shuffles, (1 + b)/(1 + 199), roll-then-block shuffle.
- Changed: Wikipedia's p-value is "greater than", noted; Phipson and Smyth's with-replacement
  case (valid, a little conservative) noted; source format.

### held-out-year-test.md - yes
- Read: Wikipedia Cross-validation (Holdout method); Wikipedia Permutation test; arXiv 1603.05766
  sections 5 and 6.2; Wikipedia Multiple comparisons problem; Wikipedia Testing hypotheses
  suggested by the data.
- Checked: code's 2-week rule, earlier half (n + 1) // 2.
- Changed: "the oldest remedy" (unsupported) -> "the plain remedy", with Wikipedia "Testing
  hypotheses suggested by the data" added; source format.

## Batch M

### e-value.md - yes
- Read: pmc.ncbi.nlm.nih.gov/articles/PMC6066405 (Mathur et al. 2018). VanderWeele and Ding (2017) itself: Annals paywalled; Harvard's DASH copy refused (429, then 403).
- Checked: RR + sqrt(RR (RR - 1)), ratio below 1 inverted, the CI limit nearer the null; `effects_models.e_value_of` and `interval_e_value_of` match. Recomputed 3.9 -> 7.263, 1.8 -> 3.0, 1.33 -> 1.99 (Mathur's 2).
- Changed: VanderWeele and Ding dropped from Sources (named in the prose); the example no longer called theirs; "not yet checked" paragraph removed; "E-value 1 where the interval holds 1" given its reason.

### robustness-value.md - yes
- Read: sensemakr vignette (cran.r-project.org/web/packages/sensemakr/vignettes/sensemakr.html); sensemakr source R/sensitivity_stats.R (raw on GitHub).
- Checked: RV = 2 / (1 + sqrt(1 + 4/f^2)); f.crit = |qt(alpha/2, df - 1)| / sqrt(df - 1); 0 below; extreme value (f^2 - f*^2) / (1 + f^2) when f > 1/f*: the code matches line for line. Darfur t = 4.18 on 783 df -> 13.86% and 7.61% (vignette: 13.9%, 7.6%).
- Changed: Cinelli and Hazlett's JRSS B paper (Wiley, refused) dropped from Sources, named in the prose; "not yet checked" paragraph removed; addresses made exact.

### if-the-drawn-graph-is-right.md - yes
- Read: Wikipedia "Correlation does not imply causation", "Causal graph", "Bayesian network"; Mathur et al. (PMC6066405); sensemakr vignette.
- Checked: each claim against those pages.
- Changed: the overclaim build 30 flagged, "1 means anything unmeasured could explain the estimate away", now "near 1 means something only weakly tied to both could"; the robustness value is a share of the variation left unexplained, not of the spread; "move the estimate to zero" now "explain the estimate away". Hernán and Robins dropped: the cited address is dead (redirects to a profile) and the book's PDF is over the fetch limit. VanderWeele and Ding, Cinelli and Hazlett replaced by the two free pages above.

### adjustment-sets.md - yes
- Read: arXiv 1907.02435 (Henckel et al.; Definition 3.12, Theorem 3.13, section 2 on errors); PMC3626058 (Westreich and Greenland 2013); Wikipedia "Confounding", "Bayesian network".
- Checked: the O-set definition matches pa(cn) less forb; the backdoor rule and d-separation as stated.
- Changed: the overclaim build 30 flagged: "gives, for a linear model, the narrowest interval" now states the theorem's conditions (each Node a straight-line sum of its parents plus independent noise, least squares, large samples) and that a Logit or curved relations are outside it. Hernán and Robins dropped (dead address, PDF too large).

### total-effect-model.md - yes
- Read: PMC3105284 (Snowden, Rose and Mortimer 2011, g-computation); PMC3626058; Cameron and Miller's free copy (sections II and VI); Wikipedia "Clustered standard errors", "Delta method".
- Checked: g-computation steps; CR1 correction and t on G - 1 (the code, `streamed_fits.py`, uses both); "few" clusters from under 20 to under 50.
- Changed: the O-set's "narrowest interval" given its condition; "with fewer than 30 days ... run too small" now says Cameron and Miller's range and that 30 is where the Report warns; Hernán and Robins' g-formula replaced by Snowden et al.

### leads.md - yes (Kind and Runs as left as an Idea)
- Read: arXiv 1504.01132 (Athey and Imbens; PNAS refused), arXiv 2012.02936 (Gao, Bien and Witten), arXiv 1910.09457 (Hüllermeier and Waegeman, section 2, Figure 5; Springer redirected to a sign-in), Wikipedia "Regression toward the mean", "False discovery rate".
- Checked: the entry against `leads.py` and `segments.py`.
- Changed: build 36's hand-on: the rule for measurably worse (ranked, gap above 0, BH-adjusted p-value under 0.05 for the share of large misses, Unit-clustered); the column check (boosted trees out of fold by Unit, half the gap after the Segment's median miss); the two data checks and the 5-point margin; "four checks" now one condition plus three checks; "clusters of Units" now rows; "Read the gap's interval" no longer implies the interval decides. Efron (2011) replaced by "Regression toward the mean"; "finds one every time" (Gao) now "far too often". NOT done: Kind Method / Runs as `leads.leads_of`, since `tests/repo/test_build_guide.py`'s IDEAS list holds leads as an Idea.

### anderson-darling.md - yes
- Read: NIST 1.3.5.14; Wikipedia "Anderson-Darling test"; Arnold and Emerson (2011), R Journal RJ-2011-016 (equation 4: the same integral for discrete nulls).
- Checked: the continuous formula against NIST and `_continuous_anderson_darling`; the count A^2 = n sum (S_j - F_j)^2 p_j / (F_j (1 - F_j)) is exactly the integral with dF over a count distribution. The code stops the sum at the largest value seen; the full sum adds about n q^2 / 2 (q the fitted chance above it): 0.3103 vs 0.3103 and 5694.07 vs 5694.19 on 200,000 rows, 0.322 vs 0.327 on 50 values. Not a formula error; the entry now says so.
- Changed: Minitab sentence removed (no source read); "about one unit of A^2" and "about 1/n per row" (no source) now rest on Wikipedia's 5% critical value of about 2.5; Wikipedia address uses the en dash.

### games-howell.md - yes
- Read: SciPy `tukey_hsd` page, SciPy 1.16.0 release notes, SciPy source `_hypotests.py`; Wikipedia "Tukey's range test"; NIST 7.4.7.
- Checked: the code (`suite_tests.py`) and the entry match SciPy's Games-Howell: SE sqrt(s1^2/n1 + s2^2/n2) / sqrt 2, Welch df, studentized range p and interval.
- Changed: the example's p = 0.0002 -> 0.0001 (three sites: SE 3.45, p 0.00012); Wikipedia no longer credited with Games-Howell (it doesn't cover it), SciPy's source is.

### cramers-v.md - yes
- Read: Wikipedia "Cramér's V" (Bias correction). Bergsma (2013) is paywalled; LSE's record holds no PDF.
- Checked: the four formulas; recomputed the example: chi^2 20, V 0.447, corrected 0.426.
- Changed: the "not checked" note removed; Bergsma's full reference given as Wikipedia gives it.

### graph-check.md - yes
- Read: ggm's `basiSet` and `shipley.test` pages (search.r-project.org); Wikipedia "Bayesian network", "Fisher's method"; dagitty `localTests` (rdrr.io).
- Checked: basis set = union of both Nodes' parents; tests independent; C on 2k df.
- Changed: Shipley now cited through ggm's manual (read); "would reject almost any graph anyone could draw" softened; dagitty's line trimmed to what its page says.

### binned-partial-correlation.md - yes
- Read: Wikipedia "Partial correlation", "Fisher transformation", "Van der Waerden test", "Canonical correlation", "Marchenko-Pastur distribution"; JMLR abstracts of Harris and Drton (2013) and Kalisch and Bühlmann (2007), and Kalisch and Bühlmann's assumption (A4) and section 4.5 in the paper.
- Checked: SE 1/sqrt(n - |Z| - 3); rank/(n+1) scores; the MP edge.
- Changed: the "hence Source checked: no" note replaced by what the MP page gives and that the floor is the Toolbox's own approximation (already said in the text); Harris and Drton, Kalisch and Bühlmann lines made exact.

### pc-stable-search.md - yes
- Read: arXiv 1211.3295 (Colombo and Maathuis, Algorithm 4.1, Theorem 3); Kalisch and Bühlmann (A4, 4.5); PMLR v108 Andrews et al. abstract; Wikipedia "Bayesian network"; CMU tech report page for Robins et al. (2003), abstract.
- Checked: PC-stable's stored neighbour sets; order-independent skeleton.
- Changed: "named for its authors, Peter Spirtes and Clark Glymour" (no source) now "(Spirtes, Glymour and Scheines)"; "unmeasured ... is common in business data" softened; "No amount of data guarantees" now Robins et al.'s finite-sample statement; Wikipedia "Causal graph" (which doesn't discuss equivalent graphs) replaced by "Bayesian network".

### paired-t.md, welch-t.md, welch-anova.md, correlation-test.md (batch B entries)
- Added the Qing and Valliant (2024) slides for Cochran's rule, as batch C cited them in the effect-size entries.
