# The Run summary

Type: task
Status: resolved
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

## Answer

Built. `eda_helper/run_summary.py` (new, L2) makes each piece's `records.RunSummaryRow`: start
and end in UTC to the second, seconds, Python's memory peak in MiB, the sitting, rows by
columns, the step's stated big O with each size filled in, and its operations
(`operations_text`: millions or billions). The runner records a line per piece; each piece
entry of a Checkpoint, and each finished Checkpoint, holds its lines (`checkpoints.piece_lines`
reads them back, so a kept piece keeps its sitting's line); `table:run-summary` (replacing
`table:step-run-times`) holds them all; the Report shell's Run summary section shows every line
collapsed, never trimmed, then each size the stated costs name with its meaning, then the
software. Nothing held names the host, user, paths, CPU, RAM, OS or time zone.

## Comments

**From 09** (2026-12-05): `tests/repo/test_one_way.py` counts two breaks left for this ticket
in its shrink-only `LEFT_FOR_THEIR_TICKETS`: the Study overview's hand-built `<table` in
`run.py` (about line 909) and, unless 10 has converted it, the Test ledger's in `report.py`
(about line 910). Build each with `page.data_table` (10 gives it HTML cells and row, column and
table classes) and remove their entries.

**Built (2026-12-05).** Seams tested: `run_summary`'s public functions (the line, the sizes,
the Artifact, `operations_text`, `sizes_named`, `software_versions`); `checkpoints`' piece
lines; `run.go` (each line matches its Checkpoint, a resumed run's sittings 1 and 2 and a third
`go` keeping them, the never-held test with planted host, user, path and time zone refused, and
memory flat at 8 and 16 Targets with `scaling.check_peak_flat`); the Report's section. The
never-held test takes the user's name from pytest's `pytest-of-<user>` folder rather than
`getpass` or the home folder, which `tools/code_audit.py` flags and whose `AUDITED` entry would
be the user's to approve.

**The sizes (agreed with the coordinator).** `StepResult` has no field for a step's sizes and
`records.py` was read-only here, so the runner reads the sizes it can find itself: the Clean
datasets' rows (each part of the Split, and `n_tv`) and columns, once a step; and per piece the
Targets, `p`, `p_m`, `g` and `graphs`. Every other size the stated cost reads (each model's
fits, `q`, the Segments found ...) is NaN and named "not known", so the operations come out NaN
("not counted") and never undercount; a `<model>_fits` default of 0 is never taken as 0. The
follow-up (a `StepResult` field for the sizes a step saw) is in 18's Comments. Prepare reads
Raw data, not a Clean dataset, so its lines show "no Clean dataset read".

**Files changed outside Files (each approved by the coordinator).**
`tests/toolbox/test_end_to_end.py` line 71: `STEP_TIMES_FILE` is now
`packet/table/run-summary.csv` (noted in 23's Comments). `tests/repo/test_one_way.py`:
`LEFT_FOR_THEIR_TICKETS` is now empty, since the Study overview is built with
`page.data_table` and the Test ledger's table was converted by 10.

**For the one-function table** (standards' "one way to do each thing"): a time in UTC to the
second, `run_summary.utc_text`; a count of operations in words, `run_summary.operations_text`;
a piece's Run summary line, `run_summary.run_summary_row_of`; a run's Clean dataset sizes and a
piece's sizes, `run_summary.dataset_sizes_of` and `run_summary.sizes_of`; the sizes a big O
names with their meanings, `run_summary.sizes_named`; the software that ran,
`run_summary.software_versions` (moved from `report`).

**Code review** (against 6cbe49e, `review-standards` and `review-spec` on Sonnet). Fixed:
`sizes_of` re-read the Split's column for each piece, now split into `dataset_sizes_of` (once a
step) and `sizes_of`; `_this_sitting` renamed `_sitting_of`; the seven-parameter piece function
split into `_take_piece_result` and `_record_piece`; a dense comprehension in `_write_report`
extracted as `_line_of`; a memory-only size (`raw_chunk_rows`) no longer shown beside the big
O. Answered: `dict[str, object]` is the repo's hint for a JSON section; the name match over the
big O text is kept, since 12 holds every size the time reads to appear in its big O; the
record's `step_times` key is kept, as the slow tests read `memory_peak_mib` there; the optional
`lines` of `write_checkpoint` is kept, as `test_cleaning` and `test_study` write a Checkpoint
without lines; `c` summed over the Clean datasets is documented; the versions are in the Report
only, where the spec puts them, not on each line.

**Beginner reader:** [report](../reports/14-beginner-reader.md). Fixed: each size a shown big O
names is now listed under the table with its meaning (`sizes_named`); the Artifact's caption is
rewritten to describe the table on the page, and says why cached columns aren't in the memory
peak (they are mapped from the disk); the intro no longer claims "the memory it used and the
work it did": it says Python's memory peak, that the operations are the stated cost's rough
count, not measured, and why to read them beside the seconds; the docstrings' wording stops
(`run_summary_row_of`, `DatasetSizes`, `dataset_sizes_of`, `sizes_of`, and `run.py`'s sitting,
now "one call of `go` that runs steps"). Kept: "196,400 × 0" and the matching start times were
the hand-made sample's; a real Clean dataset always has columns beside the Split's. The
memory's decimals are as measured (rounded to 0.1 MiB). "Stated cost" and "piece" have no
glossary entry: left for whoever next keeps `CONTEXT.md`.

**For CHANGES.md:** each Report's "Run times and versions" section is now **Run summary**: one
line per piece of each step, collapsed and never trimmed, with its sitting, start and end in
UTC, seconds, memory peak, rows by columns, stated cost and operations, then the sizes named
and the software. Its Artifact is `table:run-summary`, replacing `table:step-run-times`.
