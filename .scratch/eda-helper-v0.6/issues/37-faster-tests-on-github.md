# 37: Two leftover trials of GitHub's test times

Type: task
Status: open
Blocked by: -

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

From the [testing build's map](../../testing-build/map.md), never run:

- `--dist worksteal` against today's slowest-first order, on two CI runs of the same code. It needs a push of its own
  on a branch, which is the user's.
- `job_minutes` leaves out the time files wait for a walk to be built, so it planned the nightly's explore shard at 17.5
  minutes where CI took 23.9. Count the wait.

The 30-minute limit that once cancelled jobs isn't a problem now: 0.5's last push took about 15 minutes.

## Files

`tools/run_tests.py`, `tests/conftest.py`, `.github/workflows/`, their tests in `tests/repo/`.

## Done when

- `job_minutes` is within 2 minutes of CI's own time on the last nightly recorded in `ci-history/`.
- The trial's two times are here with the choice, or the ticket says that the user didn't want the push.

## Comments
