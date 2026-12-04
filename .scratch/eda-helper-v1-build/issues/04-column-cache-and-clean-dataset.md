# The column cache, the Clean dataset and Derived sets

Type: task
Status: open
Blocked by: 01

Gap G3 (how a notebook reaches a Clean dataset) decides how `to_csv` is reached; build the
Clean dataset's reading and `to_csv` either way, and wire the public route once G3 is answered.

## What to build

`eda_helper/cache.py`, the convert-and-cache pass: given each column's decided type, write one
`.npy` memmap per column (float64 for every measure, money included; integers; booleans;
dates and timestamps at one-second resolution; categoricals as integer codes with their
levels), merging per-chunk one-pass statistics (Chan–Golub–LeVeque mean and spread, centred
cross-products, counts per level) so no sum-of-squares goes negative. Exact quantiles from the
memmap; fixed-edge histograms summed across chunks, bins by Freedman–Diaconis capped at 100;
a seeded, budget-sized sample of rows that returns N, n, the method and the seed with it. The
cache lives in the Study and is kept between runs.

`eda_helper/clean_dataset.py`, the folder a Clean dataset and a Derived set are kept in, never
changed once written: `clean-<dataset>-<n>/` holds one `.npy` per column (cast and transformed
both), `levels.json` per categorical, a `part` column for the Split, `lineage.json`,
`profile.json` and a copy of the Run file that made it; a Derived set, such as
`periods-weekly-2/`, holds row-aligned columns beside it. Opening one maps its columns without
reading them. `to_csv()` writes a Clean dataset out for use elsewhere. No Parquet.

## Files

- `eda_helper/cache.py`, `eda_helper/clean_dataset.py`
- `tests/toolbox/test_cache.py`, `tests/toolbox/test_clean_dataset.py`

## Implements

v1-07 (convert-and-cache, one `.npy` memmap per column, merged one-pass statistics, exact
quantiles, float64 for money, seeded disclosed samples); v1-14 Accept B (cache kept in the
Study, exact quantiles, dates at one-second resolution) and Q100 (prepare's export: the
folder's contents, no Parquet, `to_csv()`); v1-18 Accept B (Freedman–Diaconis capped at 100);
v1-23 Q46, Q47 (versions in names, never rewritten; Derived sets row-aligned); v1-16 Q101
(`to_csv`).

## Done when

- Tests hold: merged statistics on offset data match numpy's to 1e-9 where naive sums go
  negative; 19999.99 survives the round trip; quantiles are exact; a written folder refuses to
  be written again under the same name; `to_csv` reproduces the typed values; a Derived set
  that isn't row-aligned with its Clean dataset is refused.
- A test bounds memory when caching a synthetic table larger than the chunk size.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. `to_csv`'s docstring and
  the refusals are what a user sees: the beginner reader reads them.
