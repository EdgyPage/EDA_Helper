# Profiling at size

Type: task
Status: resolved
Release: 0.2
Blocked by: -
Findings: branch `research/08-profiling-at-size`, file `.scratch/eda-helper-v0.2/research/08-profiling-at-size.md`

## Question

AFK. On a synthetic Study of 1,000,000 rows by 40 columns, made by the repo's own generator, run each Workflow end to end with a profiler and the memory tracer, and record: the slowest functions per step, every row loop on a hot path, each step's memory peak against the 1 GB working and 2 GB peak limits, and anything that fails at that size. Write the numbers to the ticket; no fixes.

## Answer

Resolved 2026-12-05 by the profiling task (commit `dc613b2` on `research/08-profiling-at-size`;
never merged). The example Study scaled ×20 to 1,000,899 orders and widened to 40 columns, the
Run files ticket 54's widened, bootstraps at 20 resamples. Every run finished, nothing refused,
and no step ran past an hour, on a computer faster than the one the Toolbox plans for and shared
with other work.

| Run | Seconds, profiled / plain | Largest step peak | Whole-process peak |
|---|---|---|---|
| prepare (orders) | 629 / 584 | 380 MiB | 769 MiB |
| explore | 6,708 / 4,754 | **2,308 MiB** | **2,721 MiB** |
| periods | 667 / 494 | 746 MiB | 1,184 MiB |
| effects | 39 / 30 | 670 MiB | 958 MiB |

- **explore breaks both memory limits.** `predictors_against_targets` passes 2 GB alone;
  `models`, `segments_and_leads` and `confirmation` each pass 1 GB (1,142 MiB). The cause is
  `suite_tests.py` building every Pair before testing any and keeping them all, 903 MiB of it
  the million-level `order_id` Unit key copied once per Pair. This breaks a v1 promise, so it is
  fixed in v1 (build ticket 64), not left to 0.2.
- **periods' Report is 6.88 MB**, over the 5 MB the end-to-end test holds at the example's size;
  also a v1 fix (64).
- **Hot spots** (for ticket 09): quantile regression's `QuantReg.fit`, refitted in three of
  explore's steps (about 3,000 s); Games-Howell calling `studentized_range.ppf` once per pair of
  levels (about 1,770 s); the exact conditional odds-ratio interval (about 580 s for three yes/no
  Predictors); prepare's Raw-data profiling, about 40 million Python calls per string method
  (`column_types.py`, `read.py:299`, 412 s), the only row loops on a hot path.
- **Also:** explore's `distributions` step writes a 91 MB JSON Checkpoint; at the default 2,000
  resamples explore would take about 4,300 s more.
