# 21: Raw data is hashed, and every packet file traced

Type: task
Status: open
Blocked by: 20

## What to build

[D05](../decisions.md#d05---the-data-stays-in-the-study-and-is-hashed) and
[13](13-tracing-every-number.md).

- SHA-256 of each Raw data file's bytes, with its name and size, taken when it is read.
- The packet gains the cleaning scripts and, for each row, its number in the source, its Split part and whether the
  models read it. No business data.
- `trace.json`, one a run: for each packet file its hash, the step that made it, and what that step read, back to the
  Raw data. Column hashes stay in the Study.
- **A cleaning script gives the same result whatever memory is free.** `read.rows_per_chunk` sets a chunk by free
  memory, so a script that uses a chunk's mean can change its answer. Fix the size for cleaning, or record it.

## Files

`read.py`, `cleaning.py`, `split.py`, `report_publish.py`, `records.py`, tests, `CONTEXT.md` for trace, `CHANGES.md`.

## Done when

- Tests: every packet file is in the trace, and following any one leads to a Raw data file; one changed byte changes
  the hash; the packet holds no cell of the data; cleaning gives the same bytes at two amounts of free memory.
- The hash's cost on the example Study is measured.

## Comments
