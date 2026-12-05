# End to end, and the memory budget

Type: task
Status: resolved
Blocked by: 22, 44, 45, 46, 47

## What to build

- End-to-end tests over `eh.example_study()`: prepare to a Clean dataset with `accept_all`, then
  explore, periods and effects (as far as gap G4's data allows), each Report passing
  `report_checks.py`; a run stopped mid-step and resumed gives the same Report; a Dashboard edit
  applied with `apply_edit` changes the next `go()` as expected.
- The memory budget: a slow test, marked so CI runs it, on a synthetic table of a million rows
  that holds each Workflow's peak memory under 2 GB and its steady use near 1 GB, in a fresh
  process; each Report's per-step time and memory listing checked present.
- Rebuild `eda_helper/guide.html` from every entry the build added (R2), and the size of each
  example Report recorded (with gap G9's number, if the user gives one, held by the test).

## Files

- `tests/toolbox/test_end_to_end.py`, `tests/toolbox/test_memory_budget.py`
- `eda_helper/guide.html` (regenerated)

## Implements

v1-17 Q80 (every method fits in about 1 GB in use, 2 GB at peak); v1-30 Q123 (each Report lists
every step's run time and memory peak); v1-14 Q97 (resume); v1-19 Q58; v1-18 comment (Reports a
modest size); v1-29 Q117; the v1 map's standing preferences (memory first; checkpoints).

## Done when

- The end-to-end and memory tests pass locally and in CI at the floor and newest pins; any step
  over budget is reported back to its ticket's file as a fix, not loosened here.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`.

## Answer

Done, 2026-12-04, with `tdd` (each fix red, then green).

- **`tests/toolbox/test_end_to_end.py`** (31 tests): on one `eh.example_study`, prepare on
  `orders.zip` (its Run file written through a Dashboard edit, `apply_edit`) and on the two
  staffing files; explore on `clean-orders-1` (order_value and late, a hypothesis, site);
  periods on `clean-orders-1` along `order_date` by site; effects on both Clean datasets under
  the README's graph, staffing → orders. Every Report passes `report_checks.py` (whose
  resolver opens every Citation and packet link), stays under G9's 5 MB, lists every step's
  run time and memory, and no step passes 500 MiB. A second effects run stopped inside
  `node_effects` at its second Target carries on ("late: done before, kept from its
  Checkpoint") and writes the same Report, its run name and times aside. A Dashboard edit
  changing the Grouping column stops the next `go` at the Run plan and changes the Report.
- **`tests/toolbox/test_memory_budget.py`** (11 tests): the example with 20 times its orders,
  1,000,899 rows, the same five runs; each piece's `memory_peak_mib` under 1 GiB. A fresh Python
  per run needs a `subprocess` entry in `ALLOWED` (below, for the user), so it runs in the
  pytest worker; the record counts from each piece's start, so earlier tests don't count.
- **`eda_helper/guide.html`** rebuilt (126 entries).

**Each Workflow on the million-row Study** (step times summed, the largest piece's peak;
resamples 20, at -n 2 beside the rest of the suite):

| Run | Time | Peak | Where |
|---|---|---|---|
| prepare, orders | 147 s | 263 MiB | export |
| prepare, staffing | 0.3 s | 1.5 MiB | profile |
| explore, two Targets | 423 s | 497 MiB | test grid, order_value |
| periods | 44 s | 217 MiB | weekly distances |
| effects | 19 s | 389 MiB | graphs and Units |

On the example (50,183 orders): prepare 12 s and 13 MiB, explore 126 s and 27 MiB, periods
71 s and 30 MiB, effects 3 s and 19 MiB. **Report sizes on the example:** prepare 352 KB
(staffing 113 KB), explore 1.35 MB, periods 2.42 MB, effects 204 KB.

**Fixed (bugs, each with a test):**
- `steps_periods._misses_of`: periods' Leads fitted and scored on the rows the Split left out
  (`split_left_out`, 8,456 of the example's rows); now left out as explore leaves them.
- `units._add_keyless_predictors`: a keyless Node with several rows a day (the example's
  staffing, one per site) silently gave each Unit the day's last row; now warned in the
  Report.
- `report_checks._without_names`: about 100 s per prepare Report (375 names over every
  block); now 1.3 s, the same result.
- `docs/guide/calibration-curve.md` claimed a calibration chart with Wilson intervals that no
  Report draws; it now describes the weighted table the Report shows. The block-permutation
  and held-out-year examples are read out part by part; ols-hc3, logit and
  benjamini-hochberg now name periods and effects (47's note).
- `pyproject.toml`: `--dist loadscope`. `xdist_group` with `--dist loadgroup` does nothing
  here: pytest-xdist 3.8 sets `item._nodeid`, which pytest 9.2 no longer reads. With loadscope
  each module's runs are built once: the explore runs of `test_report_explore` and
  `test_steps_explore` were each built four times. The example periods tests of
  `test_report_periods` and `test_steps_periods` moved here. Full suite at -n 2: about 25
  minutes, 11 of them the memory file on one worker.

**Answered, not changed:**
- **Periods' Leads and the stratum weights:** nothing in periods reads them. Its Leads use
  only Segment tables, whose overall row is unweighted by design (`segment_table_of`), as in
  explore. Weights are exactly 0 only on left-out rows, which no model reads (fix wave's
  intervals/segments question).
- **The calibration chart against the table:** no Report draws the chart
  (`charts_findings.calibration_chart` is unused; drawing it is 41's listed feature). Only the
  table shows, weighted, so nothing disagrees. When the chart is wired it should take the
  weights (hand-on 24).
- **`MAKES["grouping and period"]`:** the Run plan's counts do cross (`_section_groups`
  crosses each group with each Period), but explore never reads `columns.period_columns`. Its
  naive Segments cross each Grouping column with the date's calendar months. So for explore,
  a "period" or "grouping and period" section promises Segments by Period that aren't made.
  Not a small fix (Segments, their Confirmation re-forming, a test run with a Derived set):
  listed for the user and 41.
- **Build 28** (several statistics per resample): cleanup sweep 2 vectorized the Segment
  intervals. **Build 35** (kNN, SVM at a million rows): named models run only when named, and
  no run here names them; not measured.

**Reviews:** Standards and Spec, on Sonnet; the beginner reader on Opus,
[here](../reports/54-beginner-reader.md). Findings and answers are in Comments.

## Comments

- **From build 28 (Segments, `b70409c`):** five measures × 2,000 Unit resamples take about 4 s per 20,000 Validation rows per model, linear in rows, so the Segments step grows with models × partitions. `intervals.unit_resampled_interval` taking several statistics per resample would cut it about fivefold: measure it here.

- **From build 27 (always-run models, `fbe8a6a`):**
  about 7 s and 45 MB to fit a million-row number Target's six models. Validation
  scoring is ticket 28's cost: about 4 s per 20,000 rows per model.

- **From build 38 (the Report shell, `fef9fa3`):** hold G9's 5 MB budget for the example Study's Reports; the shell only warns over 10 MiB.

- **From build 26 (the test grid, `6f7b1d7`):**
  19 new entries; rebuild `guide.html`.

- **From build 26 (the test grid, `6f7b1d7`):**
  at 20,000 rows a Target over three Predictors takes about 11 s, most of it
  bootstrap intervals (Kruskal-Wallis's epsilon squared about 3.5 s, Mood's median's V about
  1.4 s, Games-Howell about 1.3 s through the studentized range).

- **From build 35 (proposed and named models, `0281743`):**
  the proposed tier peaks at 61 MB at a million rows (the test takes about
  13 s); the forest takes about 7 s on 200,000 rows. The named rows have no million-row figure
  yet: kNN's prediction and the SVM's 3-fold calibration are the ones to measure.

- **From build 43 (effects steps, `94a0a35`):**
  the keyless staffing has a row per site per day. Either key it by
  site or keep one row a day, so an effects run can read it.

- **From build 42 (periods steps, `95910ab`):**
  periods on the example with site as Grouping column takes
  about 4 minutes, most in the Leads' segment tables (Unit-resampled intervals for six models).

- **From build 47 (effects Report, `84de1ae`):**
  rebuild `guide.html` (total-effect-model, e-value, robustness-value
  missing; the test builds the page afresh); the OLS, Logit and Benjamini-Hochberg entries'
  "When" cover only explore.

**Review findings and answers.**
- *Standards.*
  - Fixed: `dashboard_edit` is now `apply_dashboard_edit`, `ran` is `run_named` and
    `comparable` is `comparable_text_of`.
  - Answered: `staffing_graph` is named for what it returns. The lambdas are `test_standard.py`'s
    to hold, and it passes. Helpers like `printed_by` are repeated per test file, as every
    step test file does, since each file reads alone. The memory file's listing test mirrors
    the end-to-end one on its own runs. The three `left_out` lines in `steps_periods` repeat
    explore's plain code ("Simple over short"). `run._folder` is read as the other runner
    tests read it. `RUNS` stays a dict of tuples.
- *Spec.*
  - Answered: "in a fresh process" needs an `ALLOWED` entry (for the user, below); the record
    held counts from each piece's start. "Marked so CI runs it": CI runs `python -m pytest`
    whole (held by `test_requirements.py`), so no mark is needed. Report sizes are recorded in
    the Answer. Builds 28 and 35 are answered there. The periods `left_out` fix has its test
    (`test_the_leads_models_leave_out_the_rows_the_split_left_out`). `MAKES`, the calibration
    chart and the weights are answered there.
  - Answered: the Dashboard-edit test's "opened 2 times" warning is the runner's behaviour,
    not a coupling: the edit re-runs the Confirmation. effects' graph is written with
    `write_causal_graph`, the file the Dashboard saves.
  - Answered: 20 resamples keep the memory because a batch is capped at
    `intervals.WEIGHT_CELLS` (2^20) cells, about 5 resamples at 200,000 Validation rows.

**For other tickets.**
- **41 (explore steps):** explore never reads `columns.period_columns`, though its Run plan
  promises models ranked in each Period and each group within each Period. Form naive
  Segments by each Period column, and by Grouping column × Period, in the Segments step and
  in the Confirmation's re-forming. Drawing the calibration chart is still your listed
  feature.
- **24 (findings graphs):** `calibration_chart` counts each row once. Give it the stratum
  weights before a Report draws it, so it agrees with the weighted table.
- **22 (example data):** the staffing has a row per site per day, so effects gives each order
  some site's staff (now warned). The staffing plan's Periods are seen as recurring in both
  years but never kept, since the timeline test's blocks run to 16 weeks over 104 weeks.
  Periods on the example proposes no Period column and writes no Derived set.
- **52 (README):** its effects paragraph walks staffing → orders on the example. The estimate
  rests on some site's staff (the warning now says so). Its periods paragraph promises a
  Derived set the example never offers.
- **17 (units):** a keyless Node is joined by day alone. A join by day and a shared column,
  such as site, is a new feature.
- **55 (the v1 release):** the full suite takes about 25 minutes at -n 2, 11 of them the
  memory file. The user decides the fresh-process `ALLOWED` entry (below). The million-row
  numbers are in the Answer.

**For the user.**
- A fresh Python per memory run would hold the 2 GB peak too. It needs two `ALLOWED` entries
  in `tools/offline_policy.py`, as `test_threads.py` has:
  `Allowed("tests/toolbox/test_memory_budget.py", "<module>", "process", "subprocess",
  IMPORTS_PYTHON)` and `Allowed("tests/toolbox/test_memory_budget.py", "in_a_fresh_python",
  "process", "subprocess.run", "runs this same Python on one run, so its whole memory peak is
  its own")`.
- Should explore form Segments by Period (41's hand-on) before v1? Or should the Run plan stop
  offering Period columns to explore?
- Should the example's staffing be one row a day, or effects join a keyless Node by day and
  site?
