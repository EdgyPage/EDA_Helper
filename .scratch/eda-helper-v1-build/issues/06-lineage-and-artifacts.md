# Lineage and Artifacts

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/lineage.py`: every final Predictor's Lineage, back to its Raw data columns. Add an
entry from a `records.ChangeRecord` (a cast, a cleaning, a transform, a combination, a pruning)
or a "left as it was" entry where a Proposal offered a change and the Decision declined it;
mark "accepted in bulk" entries; record a Cleaning script's hash. The check the runner uses:
refuse a step result that adds or changes a column without a change record. Read and write
`lineage.json` in the Clean dataset's folder, and read it back in later runs.

`eda_helper/artifacts.py`: the one writer of the Data packet. Each Artifact is a file under a
stable id: CSV for tables, JSON for test results, the standalone SVG of each graph beside its
CSV or JSON data. A Citation is an Artifact's id; the module resolves an id to its packet path
and says when one doesn't resolve.

## Files

- `eda_helper/lineage.py`, `eda_helper/artifacts.py`
- `tests/toolbox/test_lineage.py`, `tests/toolbox/test_artifacts.py`

## Implements

v1-16 Q104 (change records; the runner refuses a new column without one, and a test holds it),
Q105 (one writer, stable ids, CSV, JSON, SVG; a Citation is the id); v1-14 Q98 (bulk-accept
marks), Q100 (`lineage.json`: every column's steps back to its Raw data columns with reason,
Artifact, Decision id and each Cleaning script's hash); v1-13 user comment (every Predictor
links its Lineage; transformed and untransformed say which and why); v1-18 Accept B
(standalone SVG of each graph in the Data packet).

## Done when

- Tests hold: a step result adding a column without a change record is refused; a Predictor's
  Lineage runs back to Raw data columns through casts, transforms and a combination; "left as
  it was" is recorded; ids are stable across a re-run; an unresolvable Citation is reported.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The refusal is what a user
  sees: the beginner reader reads it.
