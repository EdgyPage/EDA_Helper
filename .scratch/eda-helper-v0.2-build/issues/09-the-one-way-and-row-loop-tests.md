# The tests that hold the one-way rows and the row-loop rule

Type: task
Status: open
Blocked by: 02, 03, 04, 05, 06, 07, 08, G2

## What to build

The tests for the rows a test can hold, once every file follows them.

- **The one-way test** (`tests/repo/test_one_way.py`): each row G2 gives a test, read from the
  Toolbox's source with `ast`: the record spelling; `raise` only through `refuse` or
  `ValueError`; the Toolbox folder and fixed file names only in `paths.py`; an HTML `<table`
  only in `page.py`; an Artifact id only through `artifacts.artifact_id_of`.
- **The row-loop test** (D04 Q3, `tests/repo/test_row_loops.py`): refuses anywhere in the
  Toolbox `.iterrows()`, `apply(axis=1)`, `applymap` and `DataFrame.map`, `np.vectorize`,
  `np.frompyfunc`, `Series.map` with a callable, and a comprehension directly over a Series
  or a column; `.itertuples()` only in `page.py` and the two chart modules, which step over
  summary tables.
- **`standards.md`** marks each row the tests now hold.

## Files

- `tests/repo/test_one_way.py`, `tests/repo/test_row_loops.py` (new)
- `docs/agents/standards.md` (the "held by a test" marks)

## Implements

D04 Q3 (the row-loop test); D03 Q9, Q10 as G2 answers which rows a test holds.

## Done when

- Both tests pass on the Toolbox, and each form each refuses fails on a planted example.
- A finding a sweep missed is fixed here only if it is one line; otherwise it is written in
  the Comments for the file's next ticket.
- The Definition of done.

## Comments
