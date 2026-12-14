# The memory and scaling jobs

Type: grilling
Status: resolved
Blocked by: -

## Question

When do the memory test and the scaling tests run: on every push, nightly, on request, before
an export, or a mix? What each one guards, what a missed regression costs before it is caught,
and how the export's rule that a commit's CI passed reads them.

## Answer

Settled with the user, 2026-12-13.

- **The memory test runs nightly when dev has changed since its last run, and on request**, in
  a workflow file of its own with a 60-minute limit, never inside a push's shard. It runs the
  test whole: every Workflow at about 100,000 rows by 40 columns, each step under 1 GiB by
  tracemalloc and each run under 2 GiB of Linux peak memory.
- **No memory check on each push.** A limit scaled down to a small fixture says little about a
  million rows; the scaling tests' flat-peak checks already catch memory growing with a count.
- **The scaling tests stay on every push**, on the one configuration that runs them, split
  across that configuration's shards so no job carries all 157. They guard the growth rule, so
  a regression fails the push that caused it.
- **The export reads a CI record.** A step the maintainer runs before the export (`gh`, the one
  network call, outside the export tool) writes the commit's push CI and latest nightly results
  to a file; the export refuses without a passing record for the exact commit, or a later one
  that touches no `eda_helper/` file. Windows can't read a process's peak memory, so the export
  can't run the memory test itself.
- **A failed nightly** is reported by the next session's start check, and the export refuses;
  it doesn't block pushes of unrelated work.
