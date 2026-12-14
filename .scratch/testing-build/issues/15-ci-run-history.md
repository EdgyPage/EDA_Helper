# CI run history, kept and drawn

Type: task
Status: resolved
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

## Comments

- Tests phase: 11 tests in `tests/repo/test_run_tests.py`'s "CI's run history" section pin the seam `run_tests.write_history(folder, out)` (and `main(["history", folder])` writing to `run_tests.HISTORY`, read at call time), `RUNS_NAME`/`REPORT_NAME`, `history_page(rows)` (the page drawn from runs.csv's rows alone, so kept rows are drawn), and the download folder's layout: `<folder>/<run id>/run.json` (`gh run view <id> --json databaseId,headSha,createdAt,jobs`, since `jobs` alone lacks the commit and date) and `<folder>/<run id>/<job id>.log`. Columns pinned: run, commit, date, configuration ("Python 3.12, requirements.txt"), shard, wall_minutes, conclusion ("cancelled at the limit" where the log says the job exceeded its maximum execution time), planned_minutes (blank at a commit the repo doesn't hold), slowest_file, walk_wait (both blank with no durations lines). The seeded-repo test needs ci-history/ to hold at least 43 runs and its page to equal `history_page` of runs.csv.
- Implement phase: `tools/run_tests.py` gains a "CI's run history" section (`history <folder>`, `write_history`, `runs_in`, `job_row`, `planned_at`, `history_page`) and the download loop in its docstring; `ci-history/` is seeded from all 43 dev runs `gh run list -b dev` returns today (2026-12-05 to 12-11; none since), 428 jobs, 65 of them "cancelled at the limit" as research 01 counted. Choices left open: real logs never say "exceeded the maximum execution time" (that is only the check run's annotation), so a job is also "cancelled at the limit" where it was cancelled after `LIMIT_MINUTES` (30, dev.yml's timeout); planned minutes re-plan the commit's `tests/file_seconds.json` (its early flat form too) over its dev.yml shard count with today's walks, a file gone since reading a walk of its own, blank before that file existed; the walk wait is the job's longest set-up line; the page is `page.page` with an article of four sections (slowest-job trend, each run's bars with planned ticks against 15 and 30 minutes, the slowest files by shard, every row collapsed).
- Review fixes: the page's tables are `page.data_table` (numbers through `number_text`), bar labels `text.duration_text`; every `value or default` and the nested conditionals are `if`s; text joins are f-strings; names say what they hold (`fresh_rows`, `kept_rows`, `waits_by_shard_and_file`, `chart_key`, `_csv_number`, `_number_or_none`, `_job_minutes_of`, `_shard_number`); both charts share `_svg` and a `MinuteScale` (start, end, minutes; its grid, target and limit lines), and the layout numbers are named. `ci-history/report.html` redrawn from runs.csv.
- Declined (Standards 7, Toolbox imports at the top): `tests/conftest.py` imports `run_tests`, so a top-level `eda_helper.page` import would load the Toolbox and pandas into every pytest session before its tests; the history drawing keeps its imports local.
- Declined (Divergent Change, drawing in its own module): a new `tools/` module is outside this ticket's Files; left for the maintainer.
- Declined (Primitive Obsession, a frozen record per row): the tests phase pins `history_page(rows)` over runs.csv's `csv.DictReader` rows, so a row stays a dict; `_number_or_none` reads each cell once where it is drawn.
- Spec partials answered: the walk wait is per job (its longest set-up), shown beside the file that held the shard; the seed is all 43 runs `gh run list -b dev` returned (2026-12-05 to 12-11), none since. The cancelled-after-`LIMIT_MINUTES` reading stays, as the Implement comment says.
