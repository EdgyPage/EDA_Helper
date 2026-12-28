# 47: Pick up 0.6 here

Type: task
Status: open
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

- [ ] **The growth tests** (`tools/run_tests.py scaling`), over the whole of 0.6. They last ran whole on 2026-12-25 at about
  22:13: 303 of 308 passed, four timing misses passed alone, and one was mended by 32. Not run whole since 25, 26, 27, 30, 34,
  35, 42, 44, 45 and 46 changed the code. On a busy computer a timing-only failure is noise: run it again alone.
- [ ] **A drift review of what came after the review.** One reviewer read 152 commits up to `e9f872cb` and opened D80 and
  D81, both mended in `108cc0a`. The pushes went with `DRIFT_REVIEW=skip`, at the user's word. Not reviewed: every
  commit after `e9f872cb` that touches a watched path. The pushed commits no longer hold back a push, so nothing will remind
  you: take the list from `git log e9f872cb..` yourself.
- [ ] **A closer drift review of the parts it only searched:** the Copilot files but 34, the Statistics guide's entries but
  `replay-script.md`, the Copilot tasks, and the docstrings, refusals and Report sentences of the changed modules. The
  Dashboard's page script wasn't looked at. Do it after 30's readers, who change words.
- [ ] **The standard tests, whole, on the last merge.** They ran whole on 35 merged with dev, before 30's parts: 22 failures, all
  in tests that expected old words or an old helper, since mended in `1a00c651`. On the code that was pushed, `dceb30c8`,
  these ran and passed: the script tests in full, `tests/repo`, and the tests nearest 30's changes to the code.
- [ ] **The nightly's tests** (`tools/run_tests.py nightly`), but for the full-size walks, which need the user's OK here.
  GitHub's nightly runs them from `main`'s workflow: read its first run on the pushed code.
- [ ] **The usage and CI records** of `AGENTS.md` ("Claude usage"): `tools/claude_usage.py`, and
  `tools/run_tests.py history`. Neither was run before the pushes of 2026-12-27.
- [ ] **The README walk** by the beginner reader, once 30's words are settled.
- [ ] **The small speed miss** seen once under load in the untouched `mutual_information` screen: 2.51 times where the
  bound is 2.5. Run it alone on a quiet computer.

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
these issues in your handoff". None is mended on dev. The second push, `dceb30c8`, added 35 and 30's parts and has a run of its own:
read it too, since it can show more. Each passed here on Windows, with the libraries of `requirements.txt`.

**In the Toolbox.** The first one matters to the user, whose work computer runs near-latest libraries.

- [ ] **Explore stops with an error on pandas 3 where a linked dataset has several rows for one of the Target's.**
  `ValueError: assignment destination is read-only`, at `links.summaries_of`, `count[count == 0] = np.nan` (over 100 failures and errors, shards
  3 and 4). pandas 3 gives an array that can't be written to. `to_numpy(copy=True)` mends it. Look for the same shape
  elsewhere: `to_numpy()` and then a change in place.
- [ ] **`Series.dt.dayofweek` is going** (pandas 3.1 warns): `replay_functions.add_date_part`, and so every script that reads a date's
  day (over 200 errors in each job of shard 1). `day_of_week` and `day_of_year` are in every version supported.
- [ ] **statsmodels 0.15 warns of what `kpss` returns:** `forecasting._differences_of` (70, shards 2 and 4). Leave out its `FutureWarning`
  where `InterpolationWarning` is. `_, p_value, *_ =` reads the old tuple and the new result alike, checked on 0.15.
- [ ] **statsmodels 0.15 warns of a design that can't be told apart** (`SingularMatrixWarning`): `designs._least_squares_effects`, in
  `test_a_term_too_few_combinations_can_test_is_named`. The step already names such a term, so leave the warning out by its words:
  0.14 has no such class.

**In the tests.**

- [ ] `test_steps_effects_links.py`, `staffed_run`: a date plus a bare 150. NumPy 2.5 wants its unit.
- [ ] `test_replay_prepared.py`, two tests of times with no zone: their own check wants pandas to carry a zone from one row to the next, as
  pandas 2 does. The newest doesn't.
- [ ] `test_replay_joined.py::test_the_run_read_every_link_and_every_summary`: on Linux no model reads the `count` list. It is pinned to
  `robust_regression`, which most likely gets no card there. Find out why first: it may be a fault. Else pin another model.
- [ ] `test_model_weights.py::test_knn_s_files_alone_break_ties_as_its_search_of_every_row_does`, on Python 3.12: 7 of 2,423 predictions
  differ, by up to 0.25 in 10.7. `model_weights.nearest_of_all` says that another processor can pick another of the rows equally
  near. Let the test ask that only such rows differ. A user can see it too, so say it in the kNN script's opening if it isn't there.

**Unfinished mends** are on the branch `build/v06-newest-libraries`, pushed: the first, the second and the tests' two first. None was
run. The other four of the list have no code yet.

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
