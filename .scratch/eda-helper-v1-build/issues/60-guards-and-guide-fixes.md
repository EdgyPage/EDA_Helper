# Guards and guide fixes (fix wave 3)

Type: task
Status: open
Blocked by: -

## What to build

From 0.2 ticket 19's Answer (`.scratch/eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md`), which the user decided on 2026-12-05:

- Q23: the memory test runs each Workflow in a fresh Python, so the 2 GB whole-process peak is
  held as well as each step's 1 GiB. The user approved the two `ALLOWED` entries for
  `subprocess` this needs, in the test only (listed in ticket 54); add them to
  `tools/offline_policy.py` with that reason.
- Q25: `.eval-local/` in the top `.gitignore`.
- Q30: Statistics guide entries for Freedman-Diaconis bins, Tukey whiskers, the hexbin and the
  Wilson interval, sourced per the user's rule (Wikipedia or another large trusted site),
  "Source checked: yes" only once read first-hand; linked from where a Report uses each.
- The glossary's Period (`d8da024`, `56cca06`): Periods are optional, found in the data, named by
  the person or left out, and need not be seasonal. `docs/guide/periods.md` and
  `period_search.py`'s docstring still say "never imposed" with a seasonal example; reword
  them to the glossary, briefly (the user: don't invest much in Periods).

## Files

- `tests/toolbox/test_memory_budget.py`, `tools/offline_policy.py`, `.gitignore`
- `eda_helper/period_search.py` (its docstring only), `docs/guide/periods.md`
- new entries in `docs/guide/`, `eda_helper/guide.html` (regenerated), the guide's tests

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
