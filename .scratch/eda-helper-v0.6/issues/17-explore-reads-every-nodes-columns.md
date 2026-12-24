# 17: Explore reads every Node's columns

Type: task
Status: open
Blocked by: 16

## What to build

[D16](../decisions.md#d16---models-read-every-nodes-raw-columns). The largest gain 06 measured: 14 points.

- Where no one Clean dataset holds the Target and every Predictor offered, explore no longer refuses
  (`steps_explore_dataset._profile_of_target`). It adds each linked dataset's columns to the Target's own rows, as a
  Derived set: the last value known before the row's cutoff. Rows, their order and their Split parts don't change.
- A column's name and Lineage say its dataset, link and rule. A pair across Nodes is then an ordinary pair.
- A row with no match keeps its place. The Report says how many had no key, no match, or a match only after the cutoff.
- Where many Target rows share one upstream row, the Report gives the number of distinct ones and says that the
  intervals may be too narrow.
- The Report says that columns in the Target's own dataset have no time of their own to check.
- **One dataset stays as it is:** no question, no new file, the same bytes.

## Files

`steps_explore_dataset.py`, 16's module, `lineage.py`, `run_plan.py`, `report_explore_opening.py`, `example.py` if the
example needs a Target that reads two Nodes, tests, a guide entry, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a pair planted across two datasets is found from the Raw data on; nothing recorded after the outcome is read;
  Confirmation chooses nothing.
- The byte check passes for every Study whose Target has one dataset.
- The step stays within the scaling tests' memory bound, and the Runtime profile is measured again.
- The beginner reader has read the Report's account of the links.

## Comments
