# Reading and fitting millions of rows in 2 GB

Type: research
Status: resolved
Blocked by: -
Findings: branch `research/07-memory-bounded-reading-and-fitting` (d614933), file `.scratch/eda-helper-v1/research/07-memory-bounded-reading-and-fitting.md`

## Question

AFK. With pandas, numpy, scipy, statsmodels and scikit-learn only (pyarrow if ticket 01 finds it): how to read CSVs and zips of CSVs in chunks with `zipfile` and `pd.read_csv(chunksize=...)`; infer types from strings without holding all of it; the memory each dtype costs (category, nullable Int, float32, datetime64) and downcasting; one-pass statistics (Welford mean and variance, histograms, quantile sketches, counts for categoricals, correlation via accumulated cross-products); an on-disk cache between loop iterations using only those libraries (`.npy` memmaps, parquet if pyarrow, pickle); fitting without all the rows in memory (OLS and GLM from sufficient statistics, statsmodels' memory behaviour and `remove_data()`, scikit-learn's `partial_fit` estimators); and sampling for fits that can't stream, with how the sample is reported honestly. Give measured or documented memory figures where they exist. Cite the libraries' docs and source.

## Answer

Resolved by research, 2026-12-03. Measured on a Windows desktop (Win32 counters, fresh
processes, synthetic 1 M-row CSV and a 2 M-row two-member zip), with Python 3.11 + pandas
3.0.2 + statsmodels 0.14.6 and Python 3.9 + pandas 2.2.3. Not checked on 3.12/3.13 or Linux.

- **Reading:** a whole-file `read_csv` peaks at 1.5–10× the final frame. `ZipFile.open()` per
  member with `read_csv(dtype=str, chunksize=N)` peaked at 25–83 MiB, set by the chunk size.
  The pyarrow engine can't chunk; `read_csv` reads only single-file zips.
- **Types:** the Toolbox infers types itself in a string-only first pass and converts in a
  second. pandas infers per chunk (mixed types) and its versions change the answer (3.0's
  `str` dtype and microsecond dates, 3.1's category inference).
- **Dtype costs (measured):** a 10-character string is 67 B as `object`, 18 B as pandas 3's
  `str`; category 1–2 B; nullable `Int64` 9 B. `memory_usage(deep=True)` overstated
  object strings ~6×. float32 silently changes money (19999.99 → 19999.990234375): measures
  stay float64.
- **One pass:** naive sum of squares gave a negative variance on offset data; merged per-chunk
  mean and spread (Chan–Golub–LeVeque) and centred cross-products were exact to ~5e-11. Exact
  quantiles are cheap from one `.npy` memmap per column (no private memory on read);
  log-spaced histograms were within 0.02%.
- **statsmodels:** on a 168 MiB design, fit peaks of +336 MiB (OLS `pinv`), +489 MiB (`qr`),
  +1,783 MiB (Binomial GLM). In 0.14.6 `remove_data()` leaves the n×k `exog_Q` after
  `method="qr"`.
- **Streamed fits:** incremental-QR OLS and one-pass-per-IRLS-iteration GLM matched
  statsmodels to ~1e-14 with a k×k state. `SGDRegressor.partial_fit` was off by up to 0.03
  with no standard errors.
- **BLAS:** importing numpy, scipy and sklearn committed ~1.6 GB on a 24-thread machine,
  136 MiB with `OPENBLAS_NUM_THREADS=1` set before import. The Toolbox sets thread variables
  before importing numpy.
- **Recommended default:** string profile pass → convert-and-cache pass with one-pass
  statistics → exact column-at-a-time work on the memmaps, streamed OLS/GLM, and seeded,
  budget-sized samples only for fits that can't stream; the Report states N, n, method, seed.
- **Unconfirmed:** biglm's incremental-QR basis (PDF unreadable); the cause of the GLM peak
  (inferred); statsmodels < 0.15 with pandas 3 on pandas or formula inputs.
