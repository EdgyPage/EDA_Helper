# Working rules

The user's standing rules for working on EDA Helper, gathered from their answers across the
build maps. Every agent follows them, whatever its model. AGENTS.md points here; a build map's
decisions add to them for that map.

## What the Toolbox is for

- **An exhaustive EDA on correct leads.** No cleaning or Predictor-screening technique is assumed
  to work on real data. Research shows a technique is sound (its false keeps bounded); sound
  techniques become search options, each measured on the Study's own Validation rows, with
  Confirmation untouched and choosing nothing. Predictive performance comes first.
- **Iterative searches only shrink.** A round of a search may remove Targets, Predictors or
  models, never add them, and the rounds stop when one removes nothing or at their cap.
- **Ruling something out is a finding.** A Target with no relation, or a Predictor that is noise,
  is reported with its evidence. Removing a Predictor from a prediction list never removes it
  from the record (0.5's D27).
- **Read models by their size.** A model's score is shown beside the best model with fewer
  Predictors.
- **No hard cap on run times,** except strictly to iterate on tests. A runtime figure is a
  benchmark the Runtime profile reports against, not a limit the Toolbox enforces.
- **A fit stops by converging.** An iteration limit exists only for the fit that doesn't
  converge, and its Model card says it stopped at the limit.
- **Periods are optional.** They are found in the data, named by the user, or ignored. Give a
  Periods question the smallest honest answer (wording, or stop offering a feature); don't
  rework data or invent tickets for them. Don't drop Periods work the user has kept without
  asking.

## How to build

- **Process over speed.** Let the phased build run every phase. Don't take a ticket over
  mid-build, skip its checks or shortcut it to land sooner, even near a deadline. Speed things
  up through the codebase (faster fixtures, fixing inherited failures), not by cutting steps.
- **Efficiency over timings.** Don't chase wall-clock flakes in tests; treat a timing-only
  failure as noise. Judge code by how it scales and executes: complexity, vectorized numpy over
  Python loops, no repeated work. Timings differ on the work computer anyway.
- **Runs are mechanically sufficient.** Checks use the example Study or the tests' small
  fixtures (about 10,000 rows, not a million). A scaling rerun runs only the test of the step
  that changed. Ask the user before any run that needs more rows than the example Study.
- **Schedule explore tickets 2 or 3 at a time.** Tickets that touch explore (models, the
  Report, features, Segments) rebuild and walk the example in every test run, so they run at
  most 2 or 3 at once, the other slots filled by tickets that don't. Start an explore ticket
  only from a dev whose nearby tests pass: merge fixes first. Two builders never change the
  same file at once; a ticket that shares a file with one being built waits for it to merge.
- **Research tickets 2 or 3 at a time** too, on throwaway `research/<ticket>` branches that are
  never merged; their findings and tickets come to dev by `git checkout <commit> -- <paths>`.
- **The shared checkout stays clean.** While another session builds on dev, keep your own work,
  even a planning edit or an untracked `.scratch/` folder, in a worktree of your own on its own
  branch, never uncommitted in the shared checkout: its builds and checks read that working
  tree.
- **Copilot files split, never cut.** The 9,000-character limit on each `copilot/` file is for
  editing, not a budget. When content doesn't fit, split along a topic seam or add a file (and
  add it to 00's routing, its task set and the evaluation's counts). Leaving content out for
  room is a defect.

## The work computer

- Its libraries are near the newest releases by default, so CI's newest-version jobs matter
  most, but the minimums in `requirements.txt` stay supported. A library outside
  `tools/toolbox_registry.py` needs the user's OK.

## Commits and pushes

- Every commit is by the GitHub no-reply address the repo's git config sets. Before a push,
  check the author and committer of every commit it sends, with its files and messages, for
  any path or personal detail. A commit with another email is rewritten only if it hasn't been
  pushed.
- Pushing dev, raising the version, exporting to `main` and adding an offline `ALLOWED` site are
  the user's.
