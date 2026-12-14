# Walks and shared fixtures

Type: grilling
Status: open
Blocked by: 02, 04, 06

## Question

Which walks remain (one per Workflow), which existing walk-reading tests move to small shared
fixtures running the same code paths, what those fixtures are, and whether walks are built once
per CI run and shared across its jobs.

## Comments

- From [The memory and scaling jobs](05-the-memory-and-scaling-jobs.md) and
  [Sharing walks across CI jobs](02-sharing-walks-across-ci-jobs.md): if walks are cached
  across runs, the nightly workflow is a natural place for a cacheless build, the check the
  research names against stale walk `sources`.
- From [Which tests go](08-which-tests-go.md): the inventory's costly low-yield walks (searched,
  1 test; at 0.99, 2; narrowed, 5; fills, 6) and whether `test_readme` (711 s) and
  `test_end_to_end` (1,082 s) run the example Study twice are decided here.
