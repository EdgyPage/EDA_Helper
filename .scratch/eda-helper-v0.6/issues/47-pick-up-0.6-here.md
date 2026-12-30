# 47: Pick up 0.6 here

Type: task
Status: resolved
Blocked by: nothing. **Read this first; close it last.**

## Why this ticket exists

On 2026-12-27 the user stopped the build to get the work onto GitHub, "for safety in case anything happens to my
machine". They said to pick up the drift review with the remaining tickets later, and not to worry about the growth tests
"at this stage". So some steps that `AGENTS.md` asks for were skipped, on their word. This ticket lists each one, so that
none is taken for done.

## Where it stands

Of the 33 tickets, 14 to 46, 29 are resolved and merged. Four are open: 30, 37, 38 and 41. This ticket isn't one of the 33.

Everything built is on `dev` and pushed. The version is still 0.5.0, and nothing is exported to `main`: both are the
user's.

## The first hour

1. Read `AGENTS.md`, `docs/agents/working-rules.md`, [the map](../map.md) and [the decisions](../decisions.md), D01 to D35.
2. **CI is red, and known to be.** Start with "What GitHub's tests caught", below. Read the run of the last push for more:
   `gh run list -b dev -L 3` and `gh run list -w nightly.yml -L 1`.
3. Check whether the user has changed the order. Else go on by "What is left".

## What was skipped, and has to be done

Tick each with the commit or the result.

- [x] **The growth tests,** whole, on 2026-12-29 at `bd418ef8`: 12 failures. Eight were timing alone, and each passed in the two last of
  three runs on their own. Four had fallen behind the search, mended in `c0962b55`, and pass. Nothing in the Toolbox grows faster than it did.
- [x] **A drift review of what came after the review,** up to `6ae83ff3`: D90 and D91, mended in `49438765`. What comes after goes before the next push.
- [x] **A closer drift review.** Every changed module's words, the Dashboard's form, the Copilot tasks' answers, the changed Copilot files and the
  Statistics guide's entries were read on 2026-12-29: D82 to D104, all mended but D94, a false alarm.
- [x] **The standard tests, whole,** on Linux on 2026-12-29, on the newest libraries and on the oldest: they pass but for five that read the host's name.
- [ ] **The nightly's tests on 0.6.0:** GitHub runs them on the morning of 2026-12-30. No nightly has yet passed on 0.6's code, and only it runs the full-size walks.
  Reading it is the next session's first step, as `AGENTS.md` says, and comes before any export.
- [x] **The usage and CI records,** in `2e06d4c7`. Run from a worktree, `claude_usage.py` needs `--transcripts` with the main folder's transcripts.
  Once more at the end.
- [x] **The README walk:** [the beginner reader's report](../reports/30-beginner-reader.md), each stop answered in 30's Comments.
- [x] **The small speed miss** in the `mutual_information` screen: it passed in three runs on its own.

## What is left, in this order

1. **[30](30-the-guides-and-copilot-files-for-0.6.md), the guides and Copilot files.** Its finished parts are on dev: 41
   Copilot files, 353 tasks, `CHANGES.md` rewritten, and [every changed sentence](../reports/30-changed-sentences.md), which the
   user was sent on 2026-12-27, before 35's lines were added. Left:
   - **The dev rounds.** None was asked: a usage limit stopped the agent before it began. Follow `docs/copilot-eval.md`. Work
     from a copy of the main folder's `.eval-local/copilot`. Arm C asks files 31 to 40, then 00, 08, 12, 13, 16, 20, 24, 26,
     27 and 28; arm R asks every dev task. Estimated at about 1.3 million Haiku tokens for all of arm C and 0.6 million for
     arm R.
   - **Tasks for what no task measures:** 03's UTF-8, chunk and seed lines; 04's `grouping:`; 07's P3, P6 and R10; 14's
     `parameters`; 17's new words; 13's R17 and 34's lines on forecast, periods and describe.
   - **The held-out sweep,** last, once no Copilot file will change again, in the main folder, since the export reads its memo.
   - **The persona readers** on fresh Reports, as 0.5's 89 did, asking also why something was left out of explore.
   - 35's list "For ticket 30": check that files 28 to 30, 34 and 13 say all of it. Files 13 and 34 are nearly full (9,000
     characters, counted with CRLF): move a part, never cut teaching.
   - **44's shared function for the Targets' names:** a refactor over several modules, noted and not done.
2. **[41](41-two-reports-on-the-same-data-for-the-user.md), the two Reports for the user,** explore and describe on the same
   data, with the overlay on. Read every page before handing it over. Ask them to try the browser's own save window for notes.
3. **[38](38-speeds-measured-on-an-idle-computer.md), the speeds.** Ask the user for the time first. The 0.7 session and Codex
   must be idle too: both used the processor all through this build.
4. **[37](37-faster-tests-on-github.md)** is built and merged. It waits for one word from the user: skip the worksteal trial,
   as recommended, or make its push. They have passed the question over, so mention it and don't press.
5. Everything unticked above, then close this ticket, and ask the user about the version and the export.

## What GitHub's tests caught

These are from run 52200228220 on the first push, `e91f25db`. The user, 2026-12-27: "just get it all pushed for safety now and note
these issues in your handoff". The second push, `dceb30c8`, added 35 and 30's parts and has a run of its own:
read it too, since it can show more. Each passed here on Windows, with the libraries of `requirements.txt`.

**Mended on 2026-12-29,** in `b7103fe5`, `c342ccbb` and `dda9cacb`. On Linux the standard tests then passed on the newest libraries and on the
oldest, but for five that read the host's name, which is the plain word "page" there.

- [x] Explore stopped on pandas 3 where a linked dataset has several rows for one of the Target's (`links.summaries_of`).
- [x] `dayofweek`, `dayofyear`, and what `kpss` returns: said the newer way, or its warning left out.
- [x] **Robust regression was there on one processor and missing on another,** where two terms repeat each other, such as two
  columns missing on the same rows: `np.linalg.inv` of a matrix with no inverse stops or not by rounding. It was behind
  `test_replay_joined.py`'s failure. Those terms now have no standard error, and every other term its own.
- [x] The Run summary named the matrix libraries in an order that changed from call to call.
- [x] Tests that turned on one computer or on pandas 2: times with no zone, a date plus a bare number, kNN's ties, the run log's rows
  that a second pass withdrew, and two of the nightly's (the log's page after a Dashboard edit, OLS dropped for the baseline).
  The second of those two reads a full-size walk, so only the nightly can show it passes.

One memory-growth test reads 423 bytes a row on pandas 3 where its bound, set on pandas 2, is a little less. Memory still
doubles with the rows. CI runs no such test, and the bound stands for the version it was set on.

**To try them here:** WSL has the newest libraries offline: `uv venv --offline --python 3.13`, then
`uv pip install --offline -r requirements-dev.txt` and the same for `requirements-newest.txt`. Do that before any push that
changes how data is read.

## Worth knowing

- **Tests that expect old words.** Two tickets built side by side can each pass and fail together: 35's tests expected
  reasons that 27 had reworded, and an ARIMA helper that 46 had changed. Run the standard tests on the merged code.
- **Never give a long test run a time limit** while the computer is shared. Two runs were cut off that way in one day.
- **A quiet pytest prints no "passed" line here.** Wait for an exit code that you echo yourself.
- **ARIMA got steadier, not better.** On the example, West's misses went from 442 to 601. It is in
  [0.7's notes](../../eda-helper-v0.7/handoff-notes.md), with ratios, the order of a Unit's rows, row weights that no fit reads,
  and the blocks of an experiment.
- **Nothing of the finished tickets was deleted.** The user said to leave the worktrees (`.claude/worktrees/v06-*`) and
  test results. Every `build/v06-*` branch is merged. The `research/v06-*` branches are never merged, and aren't on
  GitHub.
- The standing answers of the user are in the decision log. The ones most asked about: the Toolbox never checks its own
  scripts (D26); rows of the outcome's own day are read with a warning (D33); costs are told as growth with size.

## Done when

- Every box above is ticked with its commit or result, 30, 37, 38 and 41 are resolved, CI is green on dev, and the user has been
  asked about the version and the export.

## Comments

- 2026-12-30, maintainer. **0.6 is closed.** Of the 33 tickets, all are resolved: 38 moved to 0.7 at the user's word, as 33 and 43 had. CI passed all 16 jobs on `c5ef8efd`,
  at version 0.6.0, which the user asked for. The user isn't exporting yet. One box above stays open on purpose: the nightly.
