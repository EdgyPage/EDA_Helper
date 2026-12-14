# Walks and shared fixtures

Type: grilling
Status: resolved
Blocked by: 02, 04, 06

## Question

Which walks remain (one per Workflow), which existing walk-reading tests move to small shared
fixtures running the same code paths, what those fixtures are, and whether walks are built once
per CI run and shared across its jobs.

## Answer

Settled with the user, 2026-12-13. At charting, the example Study was walked through explore at
full size three ways (the explore walks with the search off, `test_end_to_end`'s own runs, and
`test_readme`'s tutorial), and four variants reran the full walk from its models step: searched
(1,150 s, 1 test), at 0.99 (627 s, 2), narrowed (384 s, 5), fills (334 s, 6).

- **One full walk per Workflow, shared by every reader.** The full walks are the seven Workflows
  `test_end_to_end` runs on the example Study, as a person runs them, built once through
  `copied_build` and cached. `test_end_to_end`, the full Report and steps tests and `test_readme`
  read them. The explore full walk runs with the search at the Run file's default, so the searched
  variant folds into it.
- **The README tutorial builds prepare's and explore's full walks**: the walk runs the README's
  blocks, so the tutorial can't drift from what is tested. Where `test_end_to_end`'s explore run
  differs (two Targets, a declared hypothesis, site as the Grouping column), the README is brought
  in line; the beginner reader runs on that change.
- **The 0.99, narrowed and fills variants move to the small example**, each a registered variant
  rerun from the small walk's models step (the same code paths, fewer fits), with its reason: the
  level's wording and the claim's interval; `suite.only`; planted missing values, their lineage and
  wording. `test_steps_explore_full`'s fill tests move with them.
- **At full size stay** `test_steps_explore_full`'s tests of what only the full example plants:
  Period levels as Segments, calibration by site, confirmation of each family's best, read from the
  one shared walk.
- **Resume and edit runs move to the small example**: effects resuming inside a step, explore
  stopped mid-search and resumed, effects taking a Dashboard edit.
- **Planted Studies are their own kind in the registry**, small, each with its reason: the planted
  Markov blankets and the compared runs.
- **The nightly workflow also builds every walk with no cache**, against a stale walk.

## Comments

- From [The memory and scaling jobs](05-the-memory-and-scaling-jobs.md) and
  [Sharing walks across CI jobs](02-sharing-walks-across-ci-jobs.md): if walks are cached
  across runs, the nightly workflow is a natural place for a cacheless build, the check the
  research names against stale walk `sources`.
- From [Which tests go](08-which-tests-go.md): the inventory's costly low-yield walks (searched,
  1 test; at 0.99, 2; narrowed, 5; fills, 6) and whether `test_readme` (711 s) and
  `test_end_to_end` (1,082 s) run the example Study twice are decided here.
