# Copilot file 05 teaches the views

Type: task
Status: resolved
Blocked by: 05, 06

## What to build

`copilot/05-reading-a-report.md` teaches the three views and switching between them, the
pointers to the detail, and that a link keeps its view (D42). If it outgrows the editing
limit, it is split, never cut.

## Files

- copilot/05-reading-a-report.md (and a new file if it splits)
- tools/copilot_eval.py's tasks for it, if it has them

## Implements

D42 ([the decision log](../../report-readability/decisions.md), ADR 0003).

## Done when

- `tools/copilot_eval.py` passes on it, with the Haiku proxy.
- The beginner reader reads it; its report is linked here.
- The Definition of done.

## Comments
- Tests phase: `tests/repo/test_copilot_file_05_views.py` pins, through the text of `copilot/05-reading-a-report.md` (and any file it names, for a split) and its tasks read by `copilot_eval.tasks_from_text`, that 05 names Brief, Decide and Evidence and the glossary's Report view, teaches each by `page.VIEW_SHOWS`, switching from the view bar (`View:`), the same Principal findings in each, D37's pointers (`Where to look`, `See the`, Data packet), a link's `?view=`, keeps its routes to 06, 08, 09, 15 and 18, and that Report explanation tasks read a named view and a pointer in dev and held-out, and one a `?view=` link.
- Implement phase: file 05 now teaches the views in "Reading the overview" (each Report view by `page.VIEW_SHOWS`, switching from the `View:` bar, the same Principal findings, D37's pointer and Decide's "Where to look", a link's `?view=`), with Patterns row P11 and rule R15 (quote a pointer as where the detail is, never its contents); tasks T0524 to T0526 (two dev, one held-out). Choice left open: kept in one file, no split, since a split needs edits outside Files (00's index and count, `tools/test_registry.py`'s `COPILOT_FILES`). Room came from tightening, not cutting: Steps in file 15's compact form, the overview's first paragraph reworded, and the four file-18 routes (old P10 to P13, R14 to R17) merged into P10 and R14, so old P11 to P13 and R15 to R17 are gone and the new row and rule take P11 and R15. 8,984 characters as Windows saves it.
- Outside Files: `docs/copilot-eval.md`'s task counts set to 210 in all and 25 for `05-reading-a-report`.
- Review fixes: Standards 1 fixed: each Step again has its goal ("Goal:"), its action and its "Done when" transition, as before this ticket; step 1's R9 stop stays in its transition, as it was. Room came from R11's file-18 route joining R14 (P8 now does R11, R14), R14 naming "what P10 names" beside the two parts P10 lacks, and a tighter overview paragraph; nothing taught is gone, 8,998 characters as Windows saves it.
- Review fixes: Standards 3 fixed: the views are now one sentence each ("Brief shows the findings, with their warnings." ...), with the pointer and `?view=` in plain sentences after them.
- Declined, Standards 2: a worked pattern for a view answer doesn't fit under 9,000 characters beside the restored Steps, and a split needs 00's index and count and `tools/test_registry.py`'s `COPILOT_FILES`, outside Files; each term is defined where it's used, and R15 says how to quote a pointer. If the user wants the example, that is a split for them to approve.
- Review fixes: test smells: `family()` and `teaching()` renamed `family_paths()` and `teaching_text()`; the repeated dev-and-held-out assertion is one `splits_of`. Declined: importing "View:", "Where to look", "See the" from `eda_helper/page.py`, which holds them only inside f-strings, so naming them there is an edit outside Files; the split support stays, since the ticket allows a split and `family_paths()` already reads the files 05 names.
- Checked, Standards shotgun surgery: no task, test, tool, doc or Copilot file cites 05's old P11 to P13 or R15 to R17.
- Left for the finish phase (Spec): the Haiku-proxy `tools/copilot_eval.py` run and the beginner reader's report, which this phase doesn't run.
- Wording phase: the beginner reader's report is [reports/11-beginner-reader.md](../reports/11-beginner-reader.md), saved word for word except its absolute worktree paths, written relative to the repo or with `<user folder>` as no tracked file may hold one. Fixed in 05, kept at 9,000 characters: stop 1 (one sentence per idea: every view holds the same Principal findings, each ending where its detail is; Decide repeats that pointer after "Where to look"), stop 2 (P11 now does "Reading the overview, R15"), stops 4 and 5 (P10 lists unusual rows, a level's reading and time-to-event shares, and R14 is "P10's parts and a model's scores"), stop 8 ("A link opens in its view"), stops 9 and 10 (`report.topics` (generated), `report.export_topics` (shared); Topics "on pages that link to"), stop 12 (P8 lists R11's parts before R14's). Answered: stop 11, the Steps keep file 15's compact form (Goal, action, Done when), as the Standards fix restored; stop 14, W1 and T0524 compare against different groups, each true to its own Report. Left for the user: stops 3, 6 and 7, and the T0524 and T0526 overclaims, which change what a sentence claims or need room only a split gives; stop 13 is copilot/00, outside Files.
- Finish phase: every review finding is answered above (Standards 1 and 3 and the test smells fixed, Standards 2 declined, shotgun surgery checked, the reader's stops fixed, answered or left for the user). Not run in this build: the Haiku-proxy `tools/copilot_eval.py` round on T0524 to T0526, which needs a Claude Code session to spawn the proxy; left for the maintainer before export.
