# The Run summary

Type: task
Status: open
Blocked by: 03, 07, 10, 12

## What to build

The Run summary (D05, D01 Q8): the record of each step's and piece's times, memory and work.

- **Per piece of each step** (a Target or a model, as Checkpoints count pieces): start and end
  in UTC to the second, seconds, memory peak in MiB, rows by columns, and the stated big O
  with its numbers filled in, with its count of work from `costs.py` (G11's word) in millions
  or billions (D07 Q5), as `records`' Run summary row.
- **Versions**: Python's and the five libraries'.
- **Never held**: the host, user, paths, CPU, RAM, OS or time zone (D05; a test reads the
  Artifact and the Checkpoint for each).
- **A resumed run**: each piece keeps its own sitting's times, marked "sitting 1",
  "sitting 2".
- **Where it lives**: the runner records it; each Checkpoint holds its piece's lines; the
  `table:run-summary` Artifact holds them all; a Run summary section in the Report shell, so
  every Workflow's Report shows it (collapsed, never trimmed, per "Nothing hidden").

## Files

- `eda_helper/run_summary.py`, `eda_helper/run.py`, `eda_helper/checkpoints.py`,
  `eda_helper/report.py`
- `tests/toolbox/test_run_summary.py` (new), `test_run.py`, `test_checkpoints.py`,
  `test_report.py`

## Implements

D05 Q11 (each piece, versions, what is never held, sittings); D01 Q8; D07 Q5 (units shown).

## Done when

- Every Workflow's Report on the example shows the Run summary, each piece's line matching its
  Checkpoint.
- A resumed run shows two sittings.
- The test refuses a planted hostname, user, path or time zone in the Artifact.
- What the runner keeps grows only by one small line per piece: a test holds a step's memory
  peak nearly flat as its count of pieces doubles ("Memory at size").
- The beginner reader reads the Report's section.
- The Definition of done; nothing that ships names a planning record.

## Comments

**From 09** (2026-12-05): `tests/repo/test_one_way.py` counts two breaks left for this ticket
in its shrink-only `LEFT_FOR_THEIR_TICKETS`: the Study overview's hand-built `<table` in
`run.py` (about line 909) and, unless 10 has converted it, the Test ledger's in `report.py`
(about line 910). Build each with `page.data_table` (10 gives it HTML cells and row, column and
table classes) and remove their entries.
