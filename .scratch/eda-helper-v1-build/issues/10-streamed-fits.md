# Streamed fits

Type: task
Status: open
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
