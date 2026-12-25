# EDA Helper 0.5 handoff · 24 December 2026

**Every ticket of the [map](map.md) is resolved and merged into `dev`.** What is left is any fix that
CI asks for after the push, and speed measurements on an idle machine. The user isn't exporting 0.5 to
`main` (2026-12-24: "I'm not exporting to main. Just keep trying to push to dev").
Nothing here is waiting on a decision: the user makes no changes to the changed sentences or the
Reports (D41).

Read the [decisions](decisions.md) and the [working rules](../../docs/agents/working-rules.md) before any
work. The version is 0.5.0 (D30).

## What is left, in order

1. **`dev` is pushed**, by the user's word on 2026-12-24. The drift gate reads `.scratch/drift.md`: every
   commit that touches a reviewed path has its line, and no item is open. Commits made after that need a
   review of their own.
2. **Read CI** (`gh run list -b dev -L 1`) and fix a red job before anything else. The push before this
   one, `019785c`, failed on GitHub's account name, on pandas 3 and on two Describe tests. All are fixed.
   Then `9ce222c` and `946ffa5` failed on two tests that turned on the computer: a Split seed comes from
   the data file's bytes, and Linux writes other line endings. Run `standard` on Linux, at both library
   sets, before a push: Ubuntu under WSL does, from a folder outside the home folder.
3. **0.5 is done once CI passes on `dev`.** An export, if the user asks for one later, is by
   `tools/export_main.py` from a commit whose jobs passed, with the CI record written first (AGENTS.md,
   Checks). It would keep the Copilot rates, which no export has kept yet, so its check has nothing to
   compare with the first time ([88](issues/88-the-copilot-testing-session.md)).

An edit to a Copilot file, a task of `tools/copilot_tasks/`, a public name or the Run file's shape makes
the Copilot sweep stale, and an export would refuse until it is run again.

## Sharing dev with 0.6

The user, 2026-12-24: 0.6 holds off until 0.5 is done. That was first read as until 0.5's export, which
isn't happening, so 0.5 is done when CI passes on `dev`. Message the 0.6 session before a Runtime profile
starts and when it ends.

## What 0.5 holds

`CHANGES.md` has it for the user. For the maintainer, where things went:

- **The guided search** is `steps_explore_search_*` and `steps_explore_model_*` ([80](issues/80-the-models-step-split.md)),
  over `target_gate`, `screens`, `halving`, `search` and `predictor_record`. `suite.rounds` is off, gate,
  one (the default) or shrink. A Family shares one Predictor list, and keeps the full one unless another
  is shown better (D40).
- **Effects** makes counts, whether any happened and hours from a Node's events, and says which Units it
  left out and why ([74](issues/74-a-nodes-events-as-exposures.md), 83 to 86,
  [90](issues/90-what-effects-cannot-count.md)).
- **The Copilot files** are 00 to 27. The final test passed 106 of 110 using them and 104 of 110 choosing
  one, on Haiku.
- **The Reports** were read by 20 stand-in readers twice ([89's report](reports/89-persona-sweep.md)):
  194 and then 185 of 205 right. One reader who stopped early accounts for 11 of the second round's 20
  misses. The rounds don't show that the mends raised the rate.

## Left as they are, on purpose

- The 10 choices at the end of [89's report](reports/89-persona-sweep.md), an experiment's effect read at
  the other Factors' first level among them (D41).
- The Search plan reads the budget at the Study's measured speed after a first finished run, while the
  search always reads 20 minutes as 60 fits. The guide's "The search budget" says so. Making them agree
  would change what the search does.
- A prediction interval's quantile fit can use all 100,000 of its solver's steps and still not converge:
  one did on 1,285 rows, on Linux with the newest libraries, where the others took under 300. The Toolbox
  then gives the plainer interval and says so. A solver that doesn't wander would save the time.
- No reader has been asked why something was left out of explore: a question for a next sweep.
- Two of the Copilot rules may reach too far (T0115 and T1911 in 88's table), and the scorer reads no
  number's sign.
- Research branches stay unmerged: `research/67-leakage`, `research/35-draw`,
  `research/81-family-list-rule`, `research/27-*`.

## Checks at the end of the build

| Check | Result |
|---|---|
| Standard suite, `35c38d5` | 11,437 passed, 5 skipped |
| Every slow test but scaling, `ee9ccd6` | Passed |
| Three slow files after 89, `faa0e08` | 19 passed |
| Standard suite on the newest libraries, `ee9ccd6` | 4 failed, all in the tests; fixed in `01868ef`, and those pass on both sets |
| Scaling tests, `b6918cf` | 269 passed; 5 failed under load and passed three times alone; 1 expected failure (the linear SVR's rows) |
| Drift review | 124 commits, D77 to D79, and a closer read of what it had sampled, 11 sentences; all fixed |

`tests/repo/test_review_output.py::test_one_overlay_marks_up_reports_and_passes_the_offline_and_code_audits`
fails in the main checkout alone, because the user's ignored `Prototype/feedback` is there. Leave it.
`tests/toolbox/test_units.py::test_finding_keys_written_two_ways_scales_with_the_keys` has twice passed its
memory bound in a parallel run and passed alone. Its cause isn't known.

## Runtime measurements

The last profile kept is [35's, 88104c7, 21 December](../../runtime-history/2026-12-21-88104c7.md), and the
shipped rates come from it, so an estimate for explore runs short: 0.5's search does more since. The
user, 2026-12-24: measure again later, on a machine doing nothing else. Until then these are the only
figures for the finished code, from one run at `69f621f` with other work keeping the computer 15% to 45%
busy. They are not in `runtime-history/`.

| Workflow | 2,504 orders, seconds | 5,010 | 9,941 | Growth over 4 times the rows | The same, 21 December |
|---|---:|---:|---:|---:|---:|
| prepare | 17 | 24 | 28 | 1.6 times | 1.3 times |
| explore | 1,046 | 1,020 | 1,729 | 1.7 times | 2.1 times |
| effects | 5.4 | 4.9 | 5.7 | 1.1 times | 1.0 times |
| periods | 177 | 67 | 54 | 0.3 times | 0.6 times |
| describe | 59 | 67 | 51 | 0.9 times | 0.9 times |
| experiment | 4.4 | 4.5 | 4.8 | 1.1 times | 1.0 times |
| forecast | 80 | 69 | 36 | 0.5 times | 0.6 times |

No Workflow's time grew faster than its rows. The load fell mostly on the smaller sizes, which makes the
growth look lower than it is: the scaling tests, which pass, are the firmer evidence. The largest size's
1,729 seconds for explore, against 1,182, is part load and part the search's own new work.

Use [the serial procedure](../../docs/runtime-growth.md). `test_runtime_growth.py` reads the last profile
in the folder's sort order, and `eda_helper/rates.json` comes from it.

## Working notes

- Work in a worktree on current `dev`. Run Python as the main checkout's `.venv`, and import `eda_helper`
  before numpy in any script, or numpy's threads take every core.
- A pytest command that names a missing file runs nothing: look for its pass line.
- Run timing tests with nothing else running.
- The main checkout's `Prototype/report-readability/baseline` holds round 9's Study since 2026-12-24. The
  one before is beside it, `baseline-2026-12-17`.

## Credits

The project owner set the priorities and made the decisions. Codex and Claude Code built it, as each
ticket and its commits record. [Claude usage](../../usage/report.html)
counts Claude Code's sessions only, and the [CI history](../../ci-history/report.html) tracks the builds.
