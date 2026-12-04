# The Run file

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/run_file.py`, the one reader and writer of `run.json` and `run.edit.json`.

- **Format:** JSON, indented, a fixed key order, a `notes` field wherever a comment would go,
  readable and writable by Python's standard library and plain JavaScript with nothing added.
- **Sections**, each a list wherever it is an input: the Workflow; the Objective (the question
  in one sentence, the Targets each with the Predictors offered for it, optional declared
  hypotheses, notes); the inputs by exact version (Clean datasets, Raw data sources, Split
  folders, Derived sets, Causal graphs, never "latest"); the Grouping columns and column roles;
  `split`, taking research v1-26's option table (§13) less twinning, which waits until after
  v1, with `cluster_strata` only when named; `suite`, which only adds methods by name; the
  combination Predictors (ratio, product, difference, sum); `hold_out_units`; effects' settings
  (the outcome-time column, a follow-up window, a lag for keyless Nodes, 0 days by default, the
  graph search's time limit, 10 minutes by default); periods' grain (weeks starting Monday, days
  when asked); the Cleaning scripts; `proposals` (written by the Toolbox) and `decisions`
  (keyed by Proposal id).
- **Check:** one function that says whether a Run file is valid and, if not, every reason in
  plain words. Copilot's evaluation scores a Run file edit by this check (v1-28 Q115), so it is
  public-facing text.
- **Hash** of a Run file's content, and the edit file: the whole proposed Run file plus the
  hash of the version it started from. Reading an edit returns what would change, section by
  section, for `apply_edit` (ticket 37) to show; it refuses an edit whose base hash no longer
  matches. The old Run file is kept in the run's history, never overwritten.
- **Stale Decisions:** given the new Proposals, mark a Decision stale where its Proposal's
  evidence changed enough to change the Proposal.

## Files

- `eda_helper/run_file.py`
- `tests/toolbox/test_run_file.py`

## Implements

v1-19 Q57 (JSON, key order, `notes`), Q58 (edit with base hash, refuse if changed, show the
change, keep history), Q59 (everything but code); v1-14 Q93 (the `split` option table;
twinning after v1), Q96 (`proposals` and `decisions`, stale Decisions); v1-23 Q45, Q46 (the
Objective, exact versions); v1-16 Q106 (every input a list); v1-17 Q85, Q87; v1-20 Q63;
v1-21 Q70, Q71, Q108; v1-31 Q126, Q127 (column names and roles only, never snippet rows).

## Done when

- Tests hold: a round trip keeps the key order byte for byte; the check names every invalid
  section; an edit on a changed base is refused; the change listing names each changed section;
  a Decision goes stale exactly when its Proposal's change differs.
- A test holds that every section an Answer names is in the schema and every input is a list.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The check's messages are what
  a user sees: the beginner reader reads them.
