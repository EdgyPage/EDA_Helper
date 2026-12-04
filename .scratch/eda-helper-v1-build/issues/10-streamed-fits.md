# Streamed fits

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/streamed_fits.py`: fits that read every row in chunks and hold only a k×k state,
since statsmodels has no streaming fit and its own fits peak at +336 MiB to +1,783 MiB on a
168 MiB design.

- OLS by incremental QR, with classical, HC3 and clustered standard errors (the sandwich's
  middle accumulated in a second pass), clustered by a column such as the day.
- GLMs by IRLS with one pass over the rows per iteration: Logit, Poisson, negative binomial and
  Gamma, with their standard errors.
- A fit that can't stream (multinomial, ordered, quantile, HistGradientBoosting) is handed a
  seeded 200,000-row sample by `cache.py`'s sampler; this module returns the N, n, method and
  seed every fit states.
- Each result carries what statsmodels' summary would give for explanation: coefficients,
  95% intervals, standard errors, exact p, df, n.

## Files

- `eda_helper/streamed_fits.py`
- `tests/toolbox/test_streamed_fits.py`

## Implements

v1-07 (incremental-QR OLS and one-pass-per-IRLS-iteration GLM matched statsmodels to ~1e-14
with a k×k state; statsmodels' fit peaks); v1-17 Accept B (fits stream through all rows where
they can, else a seeded 200,000-row sample stated in the Report); v1-09 (statsmodels explains,
HC3 for OLS); v1-22 and v1-21 Q71 (robust SEs; clustered by day for keyless Nodes).

## Done when

- Tests hold, on synthetic data: each fit matches statsmodels' full-data fit to 1e-8 in
  coefficients and standard errors (HC3 and clustered included); results are the same for any
  chunk size; memory stays flat as rows grow (a bounded-peak test).
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Statistics guide entries:
  none here (the models' entries come with their table rows, tickets 27 and 35).

## Answer

Done, 2026-12-03, with `tdd`: each slice went red, then green. Two tests passed on their first
run (the negative binomial, chunk-size invariance); the first was shown red by turning off its
alpha step.

- **`eda_helper/streamed_fits.py`:**
  - **`ols_fit`** works by incremental QR. Each chunk's rows are merged into a (k+1)×(k+1)
    triangle of [design, Target]. The residual and total sums of squares are read off the
    triangle. It gives classical, HC3 or clustered standard errors; the robust ones take a
    second pass that builds the sandwich's middle.
  - **`glm_fit`** fits Logit, Poisson, negative binomial and Gamma by IRLS, one pass per
    iteration, also through the incremental triangle. One final pass at the settled
    coefficients gives the expected information, Gamma's Pearson scale and, for HC0 or
    clustered errors, the observed information and the scores, as statsmodels' GLM works them.
  - **The negative binomial's alpha** is estimated with the coefficients by maximum likelihood:
    one Newton step in log alpha per pass, so N and n stay the same.
  - **`sample_for_fit(population, seed)`** gives a fit that can't stream its 200,000 rows,
    through `cache.stated_sample`, as a `Sample` carrying N, n, method and seed.
  - **`StreamedFit`** holds terms, coefficients, standard errors, statistics, exact p-values,
    95% intervals, `t_df`, residual df, clusters, N, n, method, seed, rows used and left out,
    dispersion, alpha, R² and passes.
  - Missing values are left out by complete cases, as the cache marks them: NaN, NaT or a
    negative code. The left-out rows are counted.
  - A category named in `levels` becomes one 0/1 term per level, built a chunk at a time.
- **How it was shown** (49 tests in `tests/toolbox/test_streamed_fits.py`, on floor pins):
  - Every fit matches statsmodels' fit of all the rows at once to 1e-8 in coefficients and
    standard errors. That covers OLS classical, HC3 and clustered by day; each GLM classical;
    every GLM family with HC0 and clustered errors; the negative binomial's coefficients and
    alpha against `sm.NegativeBinomial`; and complete cases with a yes/no Target coded as the
    cache codes it. p-values and intervals match too.
  - The same fit comes out for chunks of 7, 250, all and more rows.
  - Memory stays flat. On memmapped columns, a tenfold rise in rows left the tracemalloc peak at
    4.4 MB for OLS and 6.5 MB for Logit. statsmodels' OLS grew from 17 MB to 168 MB on the same
    data.
  - Refusals cover a bad request, a combination of terms, an empty level, a row with leverage
    1, one cluster, a Target outside its family's values, and a Logit that never settles.

### Readings this ticket took (confirm or correct)

- **Gamma uses the log link**, not statsmodels' default inverse link, so its coefficients read
  as multiplicative effects and a mean can't go negative. The negative binomial uses the log
  link, as statsmodels does.
- **Which distribution each p-value uses.** OLS uses t on the residual df. GLMs use the normal
  distribution, as statsmodels' summary does. Clustered errors, OLS or GLM, use t on clusters
  minus 1, as Cameron and Miller (2015) advise.
- **The negative binomial's standard errors treat alpha as known**, as statsmodels' GLM does.
  The coefficients are the full maximum likelihood.
- **GLMs get HC0 and clustered errors**, beyond the ticket's "with their standard errors": v1-22
  asks for a Logit with robust errors, clustered by day for a keyless Node (ticket 30).
- **A sampled fit isn't a `StreamedFit`.** Tickets 27 and 28 fit their non-streaming models on
  `sample_for_fit`'s rows themselves, and the `Sample` holds the N, n, method and seed they
  state. A streamed fit states "every row" with no seed.

## Comments

**Code review** (2026-12-03, `code-review`, fixed point `05b4a11`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Standards axis (no hard violation). Fixed:
- names: `_irls_pass` became `_iteration_sums`, `_glm_final_pass` became `_final_sums_of`,
  `SETTLED` became `SETTLED_SHARE`, `_fit_record` became `_fit_of`, "meat" became "middle", and
  rows per chunk is now one name, `rows_per_chunk`;
- the QR merge, done in three places, is now one function, `_merged_triangle`;
- the test helper `_predictors` has a docstring, and one test name was reworded.

Answered and left:
- "cluster" is on the glossary's avoid list, for a group of Units. Here it is the statistical
  sense, clustered standard errors, which the ticket and v1-21 Q71 use. The module docstring
  says so. **For the user:** a glossary line for the statistical sense ("clustered standard
  errors: rows of one cluster, such as a day, that may move together") would settle it.
  `CONTEXT.md` is not this ticket's file.
- Data Clumps (target, predictors, levels, clusters, rows per chunk travel together) and
  Repeated Switches on `family`: kept as plain arguments and `if`s, as "No abstraction to study
  first" asks.

Spec axis. Fixed:
- a row with leverage 1 under HC3 is refused rather than dividing by zero;
- a Predictor named "clusters" was skipped in the length check; the clusters are now checked
  apart from the Predictors;
- the module docstring now says clustered errors hold k values per cluster beside the k×k
  state;
- a GLM complete-case test against statsmodels was added.

Answered and left:
- a sampled fit's statement: see "Readings" above;
- GLM HC0 and clustered errors, alpha's estimation, R² and passes: what v1-22 needs and the
  negative binomial requires; R² and passes are one line each from state already held;
- the bounded-peak test: tracemalloc counts numpy's allocations and not a memmap's file-backed
  pages, which the column cache keeps off private memory (v1-07). The peak was the same at ten
  times the rows.

**Beginner reader** (2026-12-03, Opus, on the refusal messages and `StreamedFit`'s docstring).
Seven stops. Fixed:
- HC3 and HC0 are now glossed in their refusals ("allow the spread to change from row to row");
- "pool" became "merge that level into another";
- "cluster" is glossed in each refusal ("a group such as one day's rows");
- the code-beyond-levels refusal now says what to do ("Export the Clean dataset again from its
  Raw data").

Left: `StreamedFit`'s docstring terms (`t_df`, dispersion, alpha) are read by Toolbox code. The
Report's words for them belong to tickets 27, 35 and 45.

**For the build:**
- `sample_for_fit` and its two tests call ticket 04's `cache.stated_sample`, which is
  uncommitted in the checkout as this lands (a stub at `05b4a11`). They pass on the working
  tree. They fail on this commit alone until 04 commits.
- No recurring-task row is needed: `_chunks_of` and `_merged_triangle` are used only in this
  file.

- **From build 30 (Node effects, `d59d315`):**
  expose a public `covariance` (and the cluster count) on `StreamedFit`,
  so `effects_models.py` can drop its imports of the private helpers.

- **Done in cleanup sweep 2 (`d922640`):** `StreamedFit.covariance` and `streamed_fits.design_chunks`; `effects_models` imports no private helper.
