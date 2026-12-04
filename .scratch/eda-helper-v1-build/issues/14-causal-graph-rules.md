# Causal graph rules

Type: task
Status: open
Blocked by: 01

## What to build

`eda_helper/graph.py`, in pure Python: a Causal graph as Nodes (each a named business quantity
with its attached datasets, the columns that measure it and its Unit key if any, the last Node
holding the Target) and edges; reading and writing `causal-graph-<n>.json`; refusing a cycle;
d-separation; Pearl's backdoor check; Henckel et al.'s O-set as the adjustment set, cross-
checked by a minimal set; the independences a graph implies (one per unjoined pair, given both
Nodes' parents) for ticket 15 to test; matching a Node across graphs by name. Columns from the
same Node are left out of adjustment unless marked as recorded before the exposure. A Node for
a cause that can't be measured is drawable; when it blocks every valid adjustment set, the
result says the effect can't be estimated and why. A Calendar Node is proposed, never added.

## Files

- `eda_helper/graph.py`
- `tests/toolbox/test_graph.py`
- `docs/guide/` the adjustment-set Idea is ticket 25's; none here

## Implements

v1-22 (backdoor, O-set, minimal set, d-separation in ~70 lines of pure Python; collider and
M-bias cases); v1-19 Q60 (a Node; a cycle refused as drawn); v1-21 Q39 comment (unmeasurable
Nodes and when an effect can't be estimated), Accept B (same-Node columns, a Calendar Node
proposed), Q68 (graphs matched by name, never composed), Q79 (implied independences); v1-23
Q46 (versioned graph files).

## Done when

- Tests hold on the textbook graphs (confounder, mediator, collider, M-bias, a chain of five
  Nodes): the adjustment sets, d-separation answers, a refused cycle, the implied independences,
  and an effect blocked by an unmeasured Node.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Its refusal and "can't be
  estimated" messages are what a user sees: the beginner reader reads them.
