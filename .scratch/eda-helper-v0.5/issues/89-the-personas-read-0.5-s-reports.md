# 89: The personas read 0.5's Reports

Type: task
Status: open
Blocked by: 66

## What to build

The user, 2026-12-23 (see [87](87-the-copilot-files-for-0.5.md)). The persona sweep of the
[report readability](../../report-readability/issues/02-persona-sweep.md) work last ran before 0.5 added
to the Report: what explore ruled out, the lists the search tried, the leaderboard's sizes, how the run
ran, and effects' new columns and warnings. Run it again on the Reports the current Toolbox makes, with
the `report-reader` agent on Haiku and `tools/review_output.py`, page by page as its
[08](../../report-readability/issues/08-page-by-page.md) settled.

- The Reports: the example Study's full explore run at the default rounds, an effects run and an
  experiment run.
- Compare with the last round's answers where a question is the same. Write new questions, before any
  reading, for each new section: what was ruled out and why, which model to use when a shorter one is
  about as good, and what a warning asks for.
- Read every wrong or missing answer. Mend a sentence, a heading or an order where the page is at
  fault, and read that page once more. A change to what the Report shows is the user's call.

## Done when

- The rates by persona and question, beside the last round's, are in `../reports/89-persona-sweep.md`.
- Each fault mended is listed, before and after, and joins 66's table for the user's review.

## Comments

- 2026-12-23, maintainer. The earlier rounds' replies, 0 to 4, are in the main checkout's
  `.eval-local/report-readability-rounds/`, untracked, one folder for each worktree they were run in
  (`rr04`, `rr05`, `rr12`), copied there before those worktrees were removed.
