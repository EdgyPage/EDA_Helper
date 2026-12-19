# 01: The byte check, and random draws that don't depend on chunks

Type: task
Status: open
Blocked by: -

## What to build

The gate every later ticket passes ([D08](../decisions.md#d08---the-byte-check-is-the-gate),
[D09](../decisions.md#d09---random-draws-dont-depend-on-chunks)).

- **A dev tool**, beside `tools/review_output.py`: given two commits, build the same set of
  small runs at each, in worktrees of their own, and compare their Report folders and Data
  packets file by file. The set covers the seven Workflows on the example Study's small walks
  (`tests/toolbox/explore_walks.py`), as the Report consolidation's check did by hand
  (`.scratch/report-consolidation/issues/03-one-place.md`, its Comments of 2026-12-17: 902
  files, 867 byte-identical, 35 once per-run noise was normalized).
- **Per-run noise** is named once in the tool, each with its reason: the Report folder's
  random name, start and end times, seconds, memory, and the hashes and fingerprints that hold
  them. Nothing else is normalized.
- **Its result** says pass, or lists each file that differs with its first differing line,
  sorted by Workflow, and is written where a ticket can cite it.
- **The seed rule** in `docs/agents/standards.md`: chunked work draws random numbers by row
  or Unit, never by chunk, so a different chunk size gives the same draws. Find the places
  that draw by chunk today (the readers through `read.raw_chunks` and any `CHUNK_ROWS` loop
  that draws) and list them in the Answer; changing them is a result change and goes to the
  ticket that owns the step.
- The Model card pickle that hashes differently each run is 13's; until then the tool may
  name it as a known difference.

## Files

- `tools/byte_check.py` (new): the tool.
- `tests/repo/test_byte_check.py` (new): its tests, on small fixtures.
- `docs/agents/standards.md`: the seed rule, and the tool's row in the table of where each
  thing is done.
- `AGENTS.md`'s Checks section: one line naming the byte check as the gate for speed-ups.
- This ticket.

## Done when

- The tool run on `HEAD` against itself passes, and against a commit with a deliberate change
  to one number reports that file.
- Its tests (`tests/repo/`) cover the noise list and the report of a difference, on small
  fixtures.
- The seed rule is in the standards, with the list of chunk-drawing places.

## Comments
