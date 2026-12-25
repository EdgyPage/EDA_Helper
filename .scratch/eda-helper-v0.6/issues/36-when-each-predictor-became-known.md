# 36: The Run plan asks when each Predictor became known

Type: task
Status: open
Blocked by: 17, 31

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

0.5's [67](../../eda-helper-v0.5/research/67-leakage.md) showed that no rule on the values alone can tell a strong early
reading from the same reading made after the outcome. Only its time can. 0.5's D32 left acting on that for later.

- For each Target, the Run plan lists every Predictor by what is known of its time: read before the cutoff by a link
  (16), marked as fixed, or **not known**, as for every column of the Target's own dataset.
- The Run file can name, for a column, the date it was known, or that it was known before the outcome.
- It says which checks ran for each Target and which couldn't, such as the one-column score for a Target of several
  classes. A column that drew no warning isn't called safe.
- A flagged column's question asks when the value was first available, and says that a good score can't answer it.
- Nothing is left out without the user, and no threshold changes. A column shown by its dates to be later than the
  outcome is refused, as effects does today.
- Adding a one-column score for several classes is measured first, for how often it warns on early readings.

## Files

`leakage.py`, `run_plan.py`, `run_file.py`, `steps_explore_dataset.py`, the Run plan's page, tests,
`docs/guide/leakage-audit.md`, `CHANGES.md`.

## Done when

- Tests: a late column with a named date is refused; the same values named as early are kept; a column with no time is
  listed as not known, whatever its score.
- A Study that names nothing runs as before, with the list added. The beginner reader can say what a missing warning
  means.

## Comments

- 2026-12-25, maintainer, from 17's and 31's close.
  - The Run plan names the Predictors read from other datasets and says that the leakage check didn't measure them, and
    that the search for Predictors the Target may change is skipped for such a Target. This ticket measures them: read
    onto the Target's rows as `links.py` reads them, before the plan's checks, on a sample if the rows are many. Then
    the plan drops both sentences where the check ran.
  - A linked column's time is known by `links.py`'s rule, and its warning where another date is later stays as it is.
  - 32 is being built beside this one and changes only `run_file.py`'s text on who reads `links`.
  - The measuring of a score for several classes comes first, as the ticket says. Use the small made Studies of the
    tests, never the full example.
