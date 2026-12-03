# A Target tracked across Nodes

Type: grilling
Status: resolved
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

2026-12-03, the user (Q68): "can we generalize this to a list of graphs to test different
relationships as a group? I would like the idea of preserving graphs so long as the version
is explicitly defined". All else good (Q69-Q73).

2026-12-03, the user (Q79): yes to checking each graph in the list against the
independences it implies, shown as effect sizes, a passing graph worded only "not
contradicted". "I like the idea of inferring graph structures from disparate datasets... If
this is computationally too expensive, then just write in the relationships are unsupported
or not significantly predictive." Inferring a graph from the data is researched in ticket
27; where it can't run, the Report says which relationships the data doesn't support (never
"significant", ticket 13).

2026-12-03, the user (Q108-Q110, on research 27): accept all. The graph search
runs on every effects run within a time limit (10 minutes by default, set in the Run file);
the check of each drawn graph always runs. A link is kept at a weakest partial correlation of
at least 0.02, proposed at Node level only (links inside a Node shown undirected, as
information), adjusting each control column in 10 bins (fewer when it has fewer values). The
search reads the Training part and re-checks strengths on the Validation part; effects under
an accepted searched graph read only the Confirmation part; tests with a keyless Node run on
day-level rows adjusted for trend, season and weekday; tests on later Nodes use only Units
that reached them, and say so. The search's result is proposed as a new Causal graph
version. FCI waits until after v1.

## Answer

Settled with the user, 2026-12-03 (Q68-Q73), with the defaults accepted earlier.

- **A list of graphs** (Q68): an effects run takes a list of Causal graphs, each named by an
  explicit version (`causal-graph-2`, never "latest"), to test different relationships as
  one group. Every version is kept. Graphs are never composed into one: each is analysed as
  drawn, a Node is matched across graphs by name, and the Report sets each Node's effect
  under each graph side by side. The graphs share one Objective, so one multiplicity family.
  Whether each graph is also checked against the independences it implies is asked in
  round 3 (research 22, open question 8).
- **A Node's events as Predictors** (Q69): count and whether it happened, always; last value
  for each measured column; duration where start and end timestamps exist. Each a Proposal.
- **Time order** (Q70): the last Node names its outcome-time column; events after it are
  dropped from that Unit's Predictors, counted in the Lineage. No time column: the Report
  warns that order couldn't be checked. A follow-up window is used when the Run file gives
  one; Units that return to an earlier Node are warned about.
- **Keyless Nodes** (Q71) join by time: the Unit takes the keyless Node's value on the day it
  passed the Node the edge points into, with a lag the Run file may set (0 days by default);
  standard errors clustered by day.
- **Units that never reach the end** (Q72): effects on the Target use the Units that reached
  it; a second Target, "reached the end" (yes/no), is proposed automatically; the Report
  states the share that dropped out. Weighting and bounds after v1.
- **Joining in 2 GB** (Q73): collapse each Node's dataset to one row per Unit first (the Q69
  Predictors), map Unit keys to integer codes, join on the codes one column at a time.
