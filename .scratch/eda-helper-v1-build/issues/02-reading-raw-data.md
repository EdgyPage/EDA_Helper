# Reading Raw data in chunks

Type: task
Status: open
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
