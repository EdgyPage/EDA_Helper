# CI run history, kept and drawn

Type: task
Status: open
Blocked by: 13

## What to build

The user, 2026-12-13: a tool "to track CI runs to infer their structure and performance", "so it
can be visualized and studied". Before this ticket, only one run's logs fed `file_seconds.json`;
research 01's study of 43 runs was done with throwaway scripts.

- **A download step outside the repo's code**: a command the maintainer runs with `gh` writes
  each run's job list (`gh run view <id> --json jobs`) and each job's log into a folder it names,
  outside the repo (the scratchpad). That step makes the one network call; the repo's code reads
  only files, as the offline rule asks.
- **`run_tests.py history <folder>`** reads every run in the folder and rewrites, whole and
  deterministically, two files in `ci-history/` (dev-only, never exported, like `usage/`):
  - `runs.csv`: one row per run and job: commit, date, configuration, shard, wall minutes,
    conclusion (cancelled at the limit said as such), the planned minutes for that shard at that
    commit's seconds, and the job's slowest file and walk wait from its `--durations=0` lines;
  - `report.html`: one offline page drawing it: each run's jobs against the 30-minute limit and the
    15-minute target, planned beside actual, the trend of the slowest job across runs, and the
    files and walks that hold each shard longest. It loads nothing from outside its file and uses
    the repo's palette and page rules, as every page does.
- Rows for runs no longer downloadable are kept, as `usage/` keeps pruned sessions; nothing
  identifying a runner beyond the configuration is stored.
- Seed it with dev's runs since the 0.4 build began (the 43 research 01 read, and those since).

## Files

- `tools/run_tests.py`, `tests/repo/test_run_tests.py`
- `ci-history/runs.csv`, `ci-history/report.html` (new)

## Done when

- `history` over the same folder twice writes the same bytes, with a test on a small planted log
  folder.
- The page passes the page rules and the offline check, and shows the seeded runs.
- The `code-review` skill has run with this ticket as its spec.
