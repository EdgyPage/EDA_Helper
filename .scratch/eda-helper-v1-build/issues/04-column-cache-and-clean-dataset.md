# The column cache, the Clean dataset and Derived sets

Type: task
Status: resolved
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

## Answer

Done, 2026-12-03, with `tdd` (each slice red, then green), 27 tests in
`tests/toolbox/test_cache.py` and `tests/toolbox/test_clean_dataset.py`.

- **`cache.py`, the convert-and-cache pass.** `write_column_cache(chunks, column_types,
  cache_folder) -> CacheStatistics` converts each chunk of Raw data strings by its decided type
  and appends each column to its own file, holding one chunk at a time; it then writes one
  `.npy` per column, `<file>.levels.json` per coded column, `columns.json` (the columns in order,
  each with its file and type) and `statistics.json`. It writes beside the folder and renames only
  once whole, and a pass refused part way leaves nothing. Storage: numeric and integer float64
  (NaN missing); date and timestamp datetime64[s] (NaT); boolean, categorical, ordinal,
  identifier and free text as codes (-1 missing) in the smallest int type for their level count,
  so pandas wraps them without a copy. One-pass statistics: pairwise counts, means and centred
  cross-products for every pair of measures (the diagonal is each one's mean and spread), merged
  across chunks by Chan–Golub–LeVeque on values shifted near each measure's mean; missing and
  failed counts per column; counts per level. Shown: on data offset by 1e9 where the naive sum of
  squares goes negative, variance and covariance match numpy to 1e-9 relative.
  `read_cache_statistics` reads them back in a later run.
- **Reading:** `cached_column` (memmap, read-only), `read_levels`, `read_column_index`,
  `read_column_entry`; `exact_quantiles` (every value, numpy's linear rule; shown as order
  statistics on 0..1000); `histogram_of` (fixed edges from min to max, Freedman–Diaconis bins
  capped at 100, counted 100,000 rows at a time and summed; `rule` says which, for the caption);
  `stated_sample(population, size, seed)` (sorted rows drawn without replacement by
  `default_rng(seed)`, with N, n, method and seed; every row when size reaches N).
- **Exactness.** 19999.99 and "$19,999.99" survive the round trip. pandas 2.2's `to_numeric`
  reads some long numbers a last digit off ("1000000000.1234567"), so it only finds which
  values are numbers and Python's float reads each; a test holds it.
- **Memory.** A test caches 30,000 and 120,000 rows in 3,000-row chunks generated on the fly
  and holds Python's peak (tracemalloc) for four times the rows under 1.25 times the smaller
  peak, and under the typed table's size. pandas' `.str` and `.dt` accessors leave reference
  cycles that hold each chunk until a full garbage collection, so the pass uses neither.
- **`clean_dataset.py`.** `write_clean_dataset(folder, *, cache_folder, cached_columns,
  new_columns, part, lineage, profile, run_file)` writes `clean-<dataset>-<n>/` once: the kept
  cached columns copied file by file, the new columns typed by dtype, `part` (training,
  validation, confirmation), `lineage.json`, `profile.json`, `run.json`. `write_derived_set`
  writes `<kind>-<name>-<n>/` with its Clean dataset's name and rows. Both refuse a name without
  its version, a folder already written, and a column not row for row (a Derived set also on
  opening, if its Clean dataset beside it has other rows). `open_clean_dataset` maps every
  column into a read-only Series (float64, datetime64, or Categorical over the codes), no copy.
- **`to_csv(clean_folder, csv_path)`**, G3's top-level name, already wired in `__init__.py` by
  ticket 01 (no change there): every column in order and `part` last, a slice at a time, through a
  `.partial` file; refuses an existing file, a path inside the Clean dataset, and a folder that
  isn't a Clean dataset. Shown line by line against the typed values. No Parquet.

### Readings this ticket took (confirm or correct)

- **Integers are float64**, not int64: a missing value needs NaN, and every module then opens
  a column as one plain array with no mask. Whole numbers up to 2**53 - 1 are exact; an
  integer column's value beyond that counts as failed. `columns.json` keeps the type, so
  `to_csv` writes integers without a decimal point.
- **Booleans are int8 codes** with levels "false" and "true" (a two-level category; 1 byte a
  row); a boolean reads true/yes/y/t/1 and false/no/n/f/0, in any case.
- **The decided type's shape** (keys this reads, for tickets 03, 05 and 40 to match): `type`
  (the nine), `missing` (markers), `strip` (strings removed before a number), `format` (a
  date's, default ISO 8601), `order` (an ordinal's, required). A timestamp written with a zone
  is kept in UTC. A categorical's levels are in the order first seen.
- **Kept between runs:** the cache folder and its `statistics.json` stay in the Study; whether
  a kept cache is still good is the fingerprint's question (07, 32); `write_column_cache`
  replaces a cache whole, and refuses to replace a folder that isn't one.
- **Budget-sized sample:** the caller picks the size from its budget (ticket 10's 200,000).
- **A new datetime column** is a date when every value is a whole day, else a timestamp.

## Comments

**For the next ticket blocked by this one (R5), recurring-task rows the table lacks:**
"A fixed-edge histogram | `cache.histogram_of` (04)" (23 and 18 draw from it); "Reading a column
folder's index or a column's entry | `cache.read_column_index`, `cache.read_column_entry` (04)".

**For the user:** "column cache" (the ticket's and the registry's word) isn't in `CONTEXT.md`,
and the glossary lists "cache" as a word to avoid for a Checkpoint. No message a user sees uses
it now; docstrings and names do. Add it to the glossary, or rename? Not decided here.

**The offline hook** refused `pd.read_csv` in a test (every `pd.read_*` is a library fetcher);
the test checks the CSV's text instead, and no `ALLOWED` entry was asked for.

**Code review** (2026-12-03, fixed point `648803c`, the change uncommitted; `review-standards`
and `review-spec` on Sonnet).

Standards, fixed: `cache_statistics` read a file, now `read_cache_statistics`; the tally's
level-to-code dicts shared the name `levels` with the level lists, now `level_codes`; a
redundant `part` test in `_series_of` dropped; `to_csv`'s mode and header now one `if`; the
duplicate entry lookup in `clean_dataset.py` now `cache.read_column_entry`.
Standards, answered: the new module-level functions aren't public names (`__all__` is
unchanged); `write_clean_dataset` and `write_derived_set` share a shape but not a whole job, so
they repeat it ("Simple over short"); plain dicts and `if` cascades on types, as "Type hints"
and "No abstraction to study first" ask; "column cache", see above.

Spec, fixed: a whole number past 2**53 rounded silently, now counted as failed; every new
datetime column was a timestamp, now a date where every value is a whole day.
Spec, answered: integers as float64 and the decided type's keys, see Readings; reusing a kept
cache is 07's and 32's; `exact_quantiles` holds one copy of the present values, stated in its
docstring; tracemalloc leaves out mapped pages on purpose, since they're the page cache, not
the process's own memory; `to_csv`'s refusals keep "never changed" and never overwrite a file;
a boolean's levels file says "false"/"true" and opens as False/True.

**Beginner reader** (2026-12-03, Opus, on `to_csv`'s docstring and every refusal). Ten stops;
done: a wrong folder no longer names "column cache" or asks to check a name, it says to give a
Clean dataset's folder (stop 1); a column not row for row says what's needed and where to look
(2); "nothing to cache" is "nothing to prepare" (3); an ordinal's missing order says where it
goes, with an example (4); the part message no longer reads "missing" as a fourth part (5); the
`part` name clash no longer assumes a Cleaning script (6); types are quoted and the Decision's
place named (7); two missing Raw data columns read grammatically (8); `to_csv` says "at full
precision" and has an example (9); a bad name gives an example (10).
