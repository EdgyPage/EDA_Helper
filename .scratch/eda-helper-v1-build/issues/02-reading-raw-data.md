# Reading Raw data in chunks

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/read.py`: stream every Raw data source, CSV files and zips of CSVs that the
user's script wrote in chunks, as strings, without holding a whole file. Open each zip member
with `ZipFile.open()` and read it with `read_csv(dtype=str, chunksize=N)`, never the pyarrow
engine and never `read_csv` on a zip of several members. Read the available memory at start
and size the chunks from it, so the user never sets one. Treat `NULL`, empty and
whitespace-only values as missing from the start. Return chunks in a stable order (file, then
member, then row), each tagged with its source, so a later pass and a Cleaning script read the
same rows. Count rows per source. A source that isn't a CSV or a zip of CSVs is refused, naming
the file.

## Files

- `eda_helper/read.py`
- `tests/toolbox/test_read.py`

## Implements

v1-07 (reading: per-member zip streaming as strings, 25-83 MiB peak set by the chunk size; the
pyarrow engine can't chunk); v1-14 Accept B (two passes over the CSVs; available memory read at
start sizes the chunks); v1-15 Q54 (`NULL`, empty and whitespace-only always missing); the v1
map's Domain note (CSV files or zips of CSVs written in chunks).

## Done when

- Tests on synthetic Raw data (from `tests/toolbox/synthetic.py`) hold: a zip of two members
  and a folder of CSVs read in the same row order every time; no chunk exceeds the size chosen;
  missing markers come back as missing; a non-CSV source is refused with its name.
- A test bounds the peak memory of reading a synthetic file several times the chunk size, so
  a whole-file read would fail it.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Its refusal message is what
  a user sees: the beginner reader reads it.

## Answer

Done, 2026-12-03, with `tdd` (30 tests in `tests/toolbox/test_read.py`, red on the stub, then
green).

- **`read.raw_chunks(sources)`** keeps ticket 01's signature and yields `(source name,
  chunk)`. A source is a CSV file, a folder of CSV files or a zip of CSV files. Each file or
  member is opened on its own (`ZipFile.open()`) and read by
  `read_csv(engine="c", dtype=str, keep_default_na=False, na_filter=False, chunksize=N)` in
  `_chunks_of_one_csv`, the Toolbox's one `read_csv`, under the user's `ALLOWED` entry. It
  never uses pyarrow and never calls `read_csv` on a zip.
- **Order:** sources come in the order given. A folder's or zip's files come in name order,
  with numbers counted as numbers (`orders-10.csv` after `orders-9.csv`), and rows come as
  written. Each chunk's index is the row's number in its source, from 0. A zip's `__MACOSX/`
  folder is left out.
- **Missing:** `NULL`, empty and whitespace-only values become missing in every chunk. `N/A`
  and every other value stay as written.
- **Chunk size:** `free_memory_bytes()` is read once at the start. It takes Linux's
  `MemAvailable` from `/proc/meminfo`, or the room under a cgroup v2 or v1 limit where that is
  smaller. Where neither file exists (Windows), it assumes 1 GiB. `rows_per_chunk(line_bytes,
  free_bytes)` fits each chunk's text to 4 MiB, or a 256th of the free memory where that is
  less, and clamps the rows from 1,000 to 200,000. Line length is measured from each file's
  first MiB. This is research v1-07's §1.4 rule, scaled so the peak sits inside its 25-83 MiB.
- **Counting:** `rows_per_source(sources)`.
- **Refusals,** each naming the file:
  - a source that isn't a CSV, a zip or a folder of CSVs;
  - a non-CSV file inside a zip or folder;
  - an empty folder or zip;
  - a missing path;
  - a broken zip;
  - an empty file;
  - a file that isn't UTF-8;
  - a ragged row, including pandas' silent shift of a long first row into the index;
  - files of one source with different header rows;
  - two sources of one name.
  
  Every source is checked before any is read.
- **Shown by tests:**
  - an 11-member zip and an 11-file folder each read in the same row order twice;
  - no chunk exceeds the size `rows_per_chunk` chose;
  - the free memory is read once;
  - the meminfo and cgroup cases, and the assumed budget;
  - the missing markers;
  - every refusal.
  
  The memory test reads a 700,000-row file (about 8 chunks) at the work computer's 1 GiB
  free. It measures with `tracemalloc` after a warm-up read. The peak was about 33 MiB, under
  the 83 MiB the test allows. Holding all the chunks at once would take about 118 MiB, more
  than that limit and more than twice the peak, so a whole-file read would fail the test.

## Comments

**Blocked on the offline policy** (2026-12-03, before any code). The ticket asks for
`read_csv(dtype=str, chunksize=N)`, but `tools/offline_policy.py` reads every `pandas.read_*`
in `eda_helper/` as a "library fetcher" (it downloads when given a URL), and `ALLOWED` has no
entry for the Toolbox, so the offline hook would refuse the file and `tests/repo/` would fail
it. Not worked around. The user decides one of:

1. **An `ALLOWED` entry** (needs the user's OK), matching the one call site:
   `Allowed("eda_helper/read.py", "_chunks_of_one_csv", "library fetcher", "pandas.read_csv",
   "reads one CSV file or one zip member that read.py has already opened from a path on this
   computer, as a file handle; never a URL")`. The Finding it covers was checked:
   `function='_chunks_of_one_csv', name='pandas.read_csv', address=None`.
2. **The standard library's `csv` reader** instead, building each chunk's DataFrame of strings
   itself: no finding, but a change to the ticket and to v1-07's measured basis (its 25-83 MiB
   peak was `read_csv`'s), so the memory test would have to show it again.

**Resolved** (2026-12-03): the user approved option 1 ("Add them all"), and the entry is
committed with this ticket's code, in its wording.

**Code review** (2026-12-03, `code-review`, fixed point `3b935bb`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Standards axis: no hard violations; judgement calls:
- `_line_bytes` didn't say it averages: renamed `_average_line_bytes`; the test's `as_read`
  renamed `as_the_reader_gives_it`; test helpers moved above the list that uses them. Fixed.
- Repeated switch (`_check_source` and `_opened_csv_files` both branch on the source's kind):
  kept. The first refuses before any source is read and the second opens; one shared
  `_kind_of` would be machinery for two plain `if`s.
- `_csv_files_in_folder` and `_csv_members` share a shape: kept, as "Simple over short"
  asks; their objects and messages differ.
- "New public names" `rows_per_source`, `rows_per_chunk`, `free_memory_bytes` and the
  constants: these are module functions, not the Toolbox's eleven public names
  (`eda_helper.__all__` and the Study's and Run's methods), as other files' (`checkpoints.
  steps_to_run`) are. The tests patch two of them. `rows_per_source` is the ticket's "Count
  rows per source".

Spec axis:
- "missing from the start" read as partial: it is applied to every chunk before it leaves
  the reader, so no pass ever sees a marker. Kept.
- The tag gives the source, not the member (G2: a Cleaning script takes "one chunk of one Raw
  data source"). The member names appear in refusals. Kept.
- The memory test's whole-file figure is the sum of each held chunk's traced bytes, which is
  what a whole read holds at once. Kept.
- Scope beyond the ticket: the chunk-size constants are v1-07 §1.4's rule (clamped rows,
  a text target), scaled to its measured peak; the cgroup reading is how "available memory"
  is read on a managed Linux workspace; folders follow from "Done when" and the Domain note;
  the extra refusals replace pandas tracebacks with plain words ("nothing dropped
  silently"). Kept.
- `tools/claude_usage.py` entries in `offline_policy.py`: not this ticket's; committed by
  `633d635`, so not in this commit.
- pandas 3: the long-first-row check relies on pandas making the first column the index, which
  pandas has long done and 3.x keeps. dev has only pandas 2.2.3, so CI's newest-pins job is the
  first run on pandas 3.

**Beginner reader** (2026-12-03, Opus, on the thirteen refusals; findings noted here, not in a
report file, which this ticket's Files doesn't list). Done:
- stop 1 (two sources of one name, "chunks"): now "Two files or folders given as Raw data are
  both called ..., Rename one".
- stop 2 (different columns, no action): it now lists both header rows and asks for "the same
  column names, in the same order".
- stop 4 ("first row"): now "first row after the header".
- stop 5 (UTF-8): adds Excel's "CSV UTF-8" and "run the step again".
- stop 6: "Make the zip again".
- stop 7 (empty folder, empty zip, empty file): each now says what to do.
- stop 8: "(a folder or a hidden file counts too)".
- The `__MACOSX/` member, which would have been refused as not UTF-8, is now left out, with a
  test.

Left as it is: stop 3, pandas' parser message. It is kept whole as "pandas says: ...", since
rewording it would mean parsing pandas' text, which changes between versions.
