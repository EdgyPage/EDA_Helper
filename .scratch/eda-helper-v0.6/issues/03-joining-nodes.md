# 03: Tracing a Unit between datasets, and joining Nodes for prediction

Type: research
Label: wayfinder:research
Status: resolved
Blocked by: -
Findings: [03-joining-nodes](../research/03-joining-nodes.md), from `research/v06-03-joining-nodes` at `d77f6c0`.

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

## Answer

Join first, on the Target's own rows. From each other dataset take summaries of the rows that match
on a stated link and were known before that row's cutoff, and save them as a Derived set, which
explore already reads. The graph orders what is tried and never decides what matches.

- Coverage can't prove a key. In the trial an off-by-one key had full coverage and perfect time order,
  and only a shared column exposed it. A Report says at most "consistent with tracing".
- Keeping only the last value can lose most of a relation: in a case built to show it, held-out R
  squared was 0.08, against 0.74 with summaries. How often that happens on real data is not known.
- A Study with one dataset that holds everything stays as it is.
- The signs that a dataset mixes processes are inferred, and 06 plants them.

**Three faults in effects today**, read in `units.py` and rerun by the maintainer at `8b59d26`:

1. Keys written two ways are read as two Units with no warning, and count as "never visited".
2. A Node with no Unit key is matched by day and never checked against the outcome time.
3. An event with no time, or a Unit with no outcome time, passes the outcome check unmentioned.

The user decides when they are fixed. The findings' five questions for the user go to
[08](08-how-nodes-are-joined.md).
