# Example Study and README fixes (fix wave 3)

Type: task
Status: open
Blocked by: -

## What to build

From 0.2 ticket 19's Answer (`.scratch/eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md`), which the user decided on 2026-12-05:

- Q2: every printed hint works: the `billing_date` accept hint, the hint that leads to
  applying an edit twice, and the notebook self-check that contradicts README step 21. If a
  hint's text lives in a file ticket 56 owns, write the exact change in this ticket's Comments
  for ticket 56 instead of editing it.
- Q6 (trimmed by the user, Periods are optional): the example Study's staffing is keyed by
  site, so an effects run on it gives each order its own site's staff and the keyless warning
  no longer fires there. Its Periods stay as they are.
- Q6 and Q7 in the README (`docs/main-readme.md`): the periods paragraph says a periods run
  writes a Period set only when it keeps a Period, which the example may not; where it shows
  Leads, one sentence says every Lead in two years of data is partial, since persistence needs
  three. The README's effects walk follows the re-keyed staffing.

## Files

- `eda_helper/example.py`, `eda_helper/notebooks.py`, `docs/main-readme.md`
- their tests in `tests/toolbox/` (`test_example.py`, the README walk test, the notebooks
  test, `test_end_to_end.py` where it reads the example's staffing)

`eda_helper/guide.html` is generated: whichever ticket changes a guide entry rebuilds it just
before committing and commits it, so the last commit holds every entry.

## Implements

The user's whiteboard review (0.2 ticket 19), and everything `CLAUDE.md` and the v1 map's Notes
hold.

## Done when

- Each decision above holds, with a test written first (the `tdd` skill) wherever behaviour
  changes.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, and its findings are fixed or
  answered here.
- Anything a user sees that changed has had the beginner reader, its report linked here.

## Comments
