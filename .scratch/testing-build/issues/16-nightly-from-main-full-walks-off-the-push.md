# Nightly from main, the full walks off the push

Type: task
Status: open
Blocked by: 06

## What to build

The user, 2026-12-14: "Let's do the route 2 option for nightly CI with main pointing to dev. That
way we can take CI pressure off of our pushes." GitHub runs a scheduled workflow only from the
default branch, `main`, which holds no workflow; and every push walks the full-size example on
all four configurations, which is what the walk groups, the shard guard and 14 work around.

- **The export ships `.github/workflows/nightly.yml` to main**, one file, the same bytes as
  dev's (one source, kept on dev): the schedule fires from main and the job checks out dev, as
  it does today. main's tree checks (local paths, offline, code audit) read it like every shipped
  file; README and AGENTS.md's "main holds" lists name it.
- **A push runs `run_tests.py standard`** (every test but the full-size walks) on all four
  configurations, sharded as today; the scaling tests stay on the push.
- **The nightly runs the full-size walks on all four configurations** (`--full`, the tests
  `standard` leaves out, sharded if one job can't hold them in its limit), and the memory test
  on 3.12 at the floors as now, with no walk cache. A failure there is a red nightly the export
  already refuses (04).
- **The shard guard** reads the push's plan (the `standard` level) against 15 minutes; the
  nightly's jobs keep their 60-minute limit.
- `run_tests.py`'s docstring and dev.yml's and nightly.yml's headers say which tests run where.

## Files

- `.github/workflows/dev.yml`, `.github/workflows/nightly.yml`
- `tools/export_main.py`, `tests/repo/test_export_main.py`
- `tools/run_tests.py`, `tests/repo/test_run_tests.py`, `tests/repo/test_requirements.py`
- `docs/main-readme.md` only if it lists main's files

## Done when

- An export to a scratch folder holds `.github/workflows/nightly.yml`, byte for byte dev's, and
  main's tree checks pass on it.
- The push's plan holds no full-size walk, and each push shard fits the 15-minute guard (its
  xfail lifted, if so).
- Every test still runs somewhere: the push's tests and the nightly's together are `full`'s,
  shown by a test.
- The `code-review` skill has run with this ticket as its spec.
