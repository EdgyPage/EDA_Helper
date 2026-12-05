# Explore's memory at forty columns, and periods' Report size

Type: task
Status: resolved
Blocked by: 62

## What to build

0.2's profiling (ticket 08, `research/08-profiling-at-size`, file
`.scratch/eda-helper-v0.2/research/08-profiling-at-size.md`) ran every Workflow on 1,000,899
rows by 40 columns. v1 promises about 1 GB working and 2 GB at peak, and two things break it:

- **explore's memory.** `predictors_against_targets` peaks at 2,308 MiB on its own (2,721 MiB
  for the whole process); `models`, `segments_and_leads` and `confirmation` each reach
  1,142 MiB. `suite_tests.py` (about line 1127) builds every Pair before testing any and keeps
  them all, and each Pair carries its own copy of the Unit key (903 MiB of it for the
  million-level `order_id`). Build each Pair as it is tested and let it go after, sharing one
  Unit key array (codes, not strings) across Pairs; find why the next three steps hold
  1,142 MiB and bring each under 1 GB. The findings file names each step's largest holders.
- **periods' Report at 6.88 MB**, over the 5 MB a Report may weigh. Find what grows with the
  rows or columns and bound it, as explore's Report is bounded.

Profile with the findings file's method (its "How it was measured" section) on the same widened
Study, made by the repo's own generator, before and after.

## Files

- `eda_helper/suite_tests.py`, `eda_helper/steps_explore.py`, and whatever holds memory in
  `models`, `segments_and_leads` and `confirmation`
- `eda_helper/report_periods.py` and what it draws
- `tests/toolbox/test_memory_budget.py`: widen its Study to 40 columns so the test would have
  caught this, keeping CI's time in bounds (it runs only on CI's Linux jobs today)

## Implements

v1's memory promise (CLAUDE.md, "about 1 GB of RAM (2 GB at peak)") and the 5 MB Report bound,
against 0.2 ticket 08's measurements.

## Done when

- At 1,000,000 rows by 40 columns, every step of every Workflow peaks under 1 GB by
  `tracemalloc`, and each whole run under 2 GB; periods' Report is under 5 MB. Numbers before and
  after are in the Answer.
- The widened memory test holds it.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- Nothing that ships names a ticket or "the work computer" (ticket 63's rule).

## Comments

**Seams tested (tdd).** `suite_tests.grid_of`: a Target's tracemalloc peak with 8 Predictors
stays within 1.5 times its peak with 1 (it was 56.3 MiB against 19.5, now 19.9 against 15.9).
`suite_models` through `fitted_models_of`: a quantile model holds under a tenth of its sample's
design once fitted (red: 2.93 MB held against a 2.39 MB design). `report_periods`: a Segment's
bands are cited from their Data packet file, the every-row search's table stays on the page.
`test_memory_budget.py`: its Study is widened to 40 columns (`wider_raw_orders`, 26 more
columns of the kinds the findings file's Study had: text numbers, missing cells, text dates,
seven categories, thirteen numbers, ten Node columns for effects), and a new test holds every
Report under 5 MB.

**What held the memory.**
- `predictors_against_targets`: every Pair was built before any was tested, each with its own
  copy of the Unit key (a string Categorical of about a million levels, plus pandas' engine).
  Now each Pair is built, tested and has its rows let go before the next (`_tested_pair_of`),
  and the Unit key is shared as the category codes pandas already holds
  (`_unit_key_numbers_of`), never copied as text. `Pair.n` keeps the row count once the rows
  are gone.
- `models`, `segments_and_leads`, `confirmation`: one cause for the three, as the last two
  refit through `_rows_and_fits_again_of`, which calls `fitted_models_of`. Each fitted
  QuantReg kept `model.exog`, its sample's design (200,000 rows by 114 terms, 174 MiB), and
  two quantile models were kept. `results.remove_data()` drops it once the coefficients table
  is read; a prediction reads only `.params`. What is left of the peak is statsmodels' own
  transient inside one fit (about three times the design).
- periods' Report: of its 6.88 MB, 3.45 MB was seven bands tables (one per search: every row
  and six site Segments, 105 rows by 179 columns, about 490 KB each), 2.0 MB the 25 control
  charts, 0.99 MB the seven distance heatmaps. Following the control charts, which are drawn
  only for the every-row search, a Segment's bands are now cited from their Data packet file
  with one sentence saying where they are and why; the file keeps every row.

**Measured** with the findings file's method, rebuilt in the scratchpad: the repo's generator
made the Study, widened to 40 columns by `wider_raw_orders` from the widened memory test, at
1,000,899 rows; each Workflow ran in its own process at 3d1580b (before) and at this commit
(after), each step's peak read by the runner's tracemalloc, the whole run's peak working set
read from Windows. Same Study, same seeds.

| Workflow | Step | Before MiB | After MiB |
|---|---|---|---|
| explore | distributions (order_value / late) | 663 / 643 | 663 / 643 |
| explore | predictors_against_targets (order_value / late) | 2,158 / 2,308 | 513 / 510 |
| explore | collinearity_and_pruning | 254 | 254 |
| explore | models | 1,151 | 625 |
| explore | segments_and_leads (order_value / late) | 1,151 / 261 | 625 / 261 |
| explore | confirmation (order_value / late) | 1,151 / 261 | 625 / 261 |
| explore | whole run, peak working set | 2,720 | 1,222 |
| periods | dated_clean_dataset | 746 | 584 |
| periods | every other step | at most 220 | at most 220 |
| periods | whole run, peak working set | 1,181 | 1,021 |
| periods | Report | 6.88 MB | 3.93 MB |
| effects | each step | at most 807 | at most 807 |
| effects | whole run, peak working set | 1,199 | 1,198 |
| prepare (orders, staffing) | each step | at most 380 | unchanged code |

explore's Report weighs 5,133,011 bytes after and 5,133,020 before: the same Report, 9 bytes
apart, and under the 5 MiB bound (5,242,880 bytes) by 2%. Every estimate is unchanged: no seed
or resample count moved, and the suite's expected values all hold.

**Suites.** Baseline at 3d1580b with `-n 2`: 2982 passed, 6 skipped. After: 2991 passed, 6 skipped
(nine tests more). The first run after the fix had one failure, the new `grid_of` test at
19.93 MiB against a bound of 1.25 times 15.84 (the same 4 MiB every run, so a bound set too
tight, not noise); the bound is now 1.5 times, which the old code's 56 MiB against 20 still
fails by far. The widened memory test run against 3d1580b's code fails, as it should:
explore's `predictors_against_targets` at 1,460 MiB (1 failed, 15 passed, 5 skipped, the
whole-run peaks skipped on Windows). Its periods Report stays under 5 MiB even on the old code,
as the trimmed Study gives periods fewer Predictors' bands; `report_periods`' own test holds
the Segment-bands change. On this machine the widened test
takes about 35 minutes against 19.5 for the old one (both run alongside other work, so about
1.8 times); it runs only on CI's Linux jobs.

**Code review** (fixed point 3d1580b, `review-standards` and `review-spec` on sonnet).
- Standards, fixed: `_unit_codes_of` renamed `_unit_key_numbers_of`, its docstring saying why
  `intervals.unit_codes_of` isn't used (it would sort and copy the key for every Pair);
  `Pair.n` made required, so no caller can leave it at a default; `_tested_pair_of` says it
  empties every field of `Pair` that holds rows, and that a new such field must be emptied
  there too; the remove_data comment and the bands docstring clarified.
- Standards, answered: `import dataclasses` beside `from dataclasses import ...` was already in
  `suite_tests.py`; "Data packet" is a `CONTEXT.md` word, so the new sentence uses it.
- Spec, answered: the test's Predictor offering is trimmed (20, 17 and 16 Predictors rather
  than every column) to keep CI's time in bounds; the per-Pair fix makes memory flat in the
  number of Predictors (the new `grid_of` test holds that), the full width was measured here,
  and the existing `test_each_step_keeps_within_a_gigabyte_in_use` holds each step under 1 GB.
  `segments_and_leads` and `confirmation` share `models`' cause, as above. `Pair.n` is needed
  because the rows are let go before the ranking, artifacts, ledger and claim read the count.
  remove_data is safe: only `predict_quantile` reads the fitted results, and only `.params`.
  The "work computer" at `suite_models.py`'s Hyperparameters note was already there; ticket 63
  sweeps it.

**Beginner reader** (Report sentences changed):
[64-beginner-reader.md](../reports/64-beginner-reader.md). Its stops on the new bands sentence
were answered in the wording; stop 4 (whether "bands" reads plainly to a Green Belt) is left
for the user, as the word is used across periods' Report already.

**Left for the user.** A Segment's bands now live only in their Data packet file, not on the
page: a design choice, made on the control charts' precedent. The widened test's CI time.
`models` still peaks near 625 MiB, mostly statsmodels' transient in one QuantReg fit.
explore's Report at 40 columns is within 2% of the 5 MiB bound, untouched here. The whole run's
peak on CI's Linux runners is read by the memory test there, not checked on this Windows
machine.

## Answer

At 1,000,899 rows by 40 columns every step of every Workflow now peaks under 1 GB by
tracemalloc (the highest is explore's distributions at 663 MiB), each whole run under 2 GB
(explore's working set 1,222 MiB, from 2,720), and periods' Report weighs 3.93 MB (from
6.88). `grid_of` builds, tests and lets go of one Pair at a time with the Unit key shared as
codes; each quantile model drops its design after fitting; a Segment's bands are cited from
their Data packet file. Results are unchanged. Table and method in Comments.
