# 03: Tracing a Unit between datasets, and joining Nodes for prediction

Type: research
Label: wayfinder:research
Status: claimed
Blocked by: -
Findings: branch `research/v06-03-joining-nodes`, file `research/03-joining-nodes.md` beside this map.

## Question

How should data recorded at several Nodes become rows explore can learn from, when timestamps are true
but the way the data was collated may not match the process drawn (D03)?

- **Keys.** How to measure whether a key really traces a Unit between two datasets: coverage, repeats,
  one-to-many links, reused or reformatted ids, and links that contradict the timestamps. Cover several
  keys at once (staffing by site and day) and crosswalks between ids. What evidence should a Report
  show of the tracing?
- **Time.** Joins as of a point in time, and what stops a later value from leaking in.
- **Several events per Unit.** What is lost by keeping the last value, and what the practice in
  relational AutoML and process mining offers instead (event logs, objects, generated aggregates).
- **Mismatch.** Signs that a dataset attached to one Node mixes several processes, or that one process
  is spread over several datasets.
- Compare joining first against learning on each dataset. Say how one Node with one dataset stays the
  simple case. Give the memory each option needs at the work computer's size.
