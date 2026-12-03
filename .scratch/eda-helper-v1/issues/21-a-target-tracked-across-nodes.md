# A Target tracked across Nodes

Type: grilling
Status: open
Blocked by: 19, 22

## Question

HITL. The base case is one Node, one Target, one dataset. The hard case: one thing (an order,
a shipment, a person) is tracked through several Nodes, each with its own dataset, possibly
drawn in several Causal graphs, and its outcome is a Target at the last Node; the user wants
each upstream Node's impact on that final Target. Settle, from ticket 22's findings: what the
tracked thing is called and how each dataset names it (a key column, a crosswalk when keys
differ); how datasets that share no key join instead (by time, such as staffing per day);
how several graphs compose into one (shared Node identity); how many events per thing at a
Node become Predictors (count, duration, last value, whether it happened: each a Proposal);
the time-order guard (only what happened before the outcome counts); things that never reach
the last Node; joining millions of rows in 2 GB (ticket 07); and how the Report shows each
Node's effect, worded as conditional on the graph being right.

## Comments

Settled with the user, 2026-12-03, before this ticket opens (Q22–Q24):

- **Words:** the tracked thing is a **Unit**, named in each dataset by its **Unit key**
  (`CONTEXT.md`).
- **Keys:** assume datasets share the Unit key; the user aligns identifiers before the data
  reaches the Toolbox, so no crosswalk is needed in v1.
- **Not every Node tracks the Unit:** some Nodes, such as an upstream, otherwise unrelated
  system, carry no Unit key and still affect the Unit's success. This ticket settles how such
  a Node joins (by time, or as a background condition).
- **Time order:** the user draws the graph's edges in time order (it is a DAG almost always).
  Where a dataset's timestamps contradict an edge's direction, the Toolbox warns rather than
  refusing.

2026-12-03, the user (round of Q32–Q42): (Q39) several exposures per Node, each estimated separately; Nodes for causes that can't be measured (such as market conditions) are drawable, and the Report says when an effect can't be estimated because of them. The user said "sure" to the follow-up-window and rework-loop questions without specifics: support a follow-up window when one is given, and warn on Units that return to an earlier Node.

2026-12-03, defaults the user accepted ("Accept B"), from the research tickets' open questions. The grilling session confirms them and settles what's left.

Effects:
- A continuous exposure's effect is measured from its 25th to its 75th percentile.
- Columns from the same Node are excluded from adjustment unless marked as recorded before
  the exposure.
- A Calendar Node is proposed, never added automatically.
- A warning below 30 time clusters.
- No direct/indirect split in v1.
- E-values and robustness values, once their formulas are checked against the original
  papers.
