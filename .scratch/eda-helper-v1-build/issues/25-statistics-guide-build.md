# The Statistics guide's build

Type: task
Status: open
Blocked by: 08, v1-05

Gap G5 (Methods entries with no suite-table row) must be answered before the coverage test is
written.

## What to build

- `tools/build_guide.py`: builds `eda_helper/guide.html`, one offline page, from the Markdown
  entries in `docs/guide/` (one file per entry, `_template.md`'s seven parts and level badge:
  Green Belt, Black Belt or Beyond), through `page.py`, each entry under an anchor such as
  `#guide-ols`. Only the Markdown the template uses is supported, written here with the
  standard library.
- `eda_helper/guide.py`: `eh.guide()` prints the guide's path; a function returns the entries a
  Report uses, for its collapsed Methods appendix, copied in when the Report is written so they
  match the version that ran.
- The Ideas entries: the Split, Leads, Periods, adjustment sets, why no "significant", why no
  stepwise, why no mean for skewed data, "if the drawn graph is right".
- The coverage test: every suite row has an entry; every entry names its row or sits in Ideas
  (or as G5 answers); glossary words and the banned list hold in every entry; each entry records
  "source checked: yes or no".
- In `tools/export_main.py`: refuse a `main` whose guide holds a "source checked: no", and
  refuse a `guide.html` older than its Markdown sources (R2).

## Files

- `tools/build_guide.py`, `tools/export_main.py` (the two refusals only)
- `eda_helper/guide.py`, `eda_helper/guide.html` (generated)
- `docs/guide/` the eight Ideas entries
- `tests/toolbox/test_guide.py`, `tests/repo/test_build_guide.py`

## Implements

v1-29 Q117 (Methods appendix copied in; one offline HTML page in `eda_helper/`; `eh.guide()`
prints its path; one Markdown file per entry on dev), Q118 (the seven parts and the level
badge), Q119 (Methods and Ideas; the coverage test), Q120 (the source-checked line; the export
refuses a "no"); the standards' "Every method has a Statistics guide entry"; the v1 map's
standing preference on the guide.

## Done when

- Tests hold: the built page passes `page.py`'s offline, token and escape checks; every anchor
  resolves; the coverage test fails on a planted row with no entry and on an entry naming no
  row; the export refuses a planted "no" and a stale page.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Ideas entries and
  `eh.guide()`'s docstring are what a user sees: the beginner reader reads every new entry
  (v1-29 Q120).

## Comments

- **From build 12 (the Split, `2b9f09c`):** SMD, the KS statistic, energy distance and stratum weights each need a Statistics guide entry naming `split.split_of`.

- **From build 18 (the distributions table, `4df7e31`):** AIC and the Q–Q plot have no guide entry of their own; both are explained inside `docs/guide/anderson-darling.md`. If the coverage test wants one entry per measure, add entries for them here (naming `suite_distributions.fits_of`).
