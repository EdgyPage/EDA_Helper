# Units across Nodes

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/units.py`: one row per Unit for an effects run, from each Node's dataset.

- Collapse each Node's events to one row per Unit first, as Proposals: count and whether it
  happened, always; last value for each measured column; duration where start and end
  timestamps exist.
- Time order: drop events after the last Node's outcome-time column from that Unit's
  Predictors, counted for the Lineage; with no time column, say order couldn't be checked; use a
  follow-up window when the Run file gives one; warn on Units that return to an earlier Node.
- Per edge, the share of Units whose times run against it, with a tolerance; warn, never refuse.
- Keyless Nodes join by time: the Unit takes the keyless Node's value on the day it passed the
  Node the edge points into, with the Run file's lag (0 days by default).
- Units that never reach the end: the second Target, "reached the end" (yes or no), proposed
  automatically, and the share that dropped out.
- Joining in 2 GB: Unit keys mapped to integer codes, joined one column at a time.

## Files

- `eda_helper/units.py`
- `tests/toolbox/test_units.py`

## Implements

v1-21 Q69-Q73 (all of it), Q39 comment (follow-up window; warn on rework loops), and the
pre-ticket answers (Units share the Unit key, no crosswalk; keyless Nodes; warn when
timestamps contradict an edge); v1-22 (one vectorized subtraction per edge; keyless Nodes by
time bucket).

## Done when

- Tests hold, on synthetic three-Node data with a keyless staffing Node: the collapsed
  Predictors; events after the outcome dropped and counted; the lagged day join; the edge
  contradiction share; the reached-the-end Target and drop-out share; memory flat as Units grow.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. Warnings and Proposal wording
  are what a user sees: the beginner reader reads them.

## Answer

Done, 2026-12-03, with `tdd` (27 tests in `tests/toolbox/test_units.py`, each slice red, then
green), from commit `54b0abc`.

- **The call:** `units.unit_table_of(nodes, edges, *, target_node, targets,
  outcome_time_column, follow_up_days=None, keyless_lag_days=0, tolerance=1 hour)` takes one
  `NodeEvents` per Node (its events table, Unit key or None, time column, measured columns,
  optional start and end columns), the graph's edges as (from, to) names and the Run file's
  `effects` values, and returns a `UnitTable`: the table indexed by the Unit key, its
  Predictors and Targets, the day columns to cluster on, events left out per Node, each edge's
  `EdgeOrder`, the drop-out share, the Units left out by the follow-up days, plain-sentence
  warnings, and a `StepResult` with a Proposal and change record per new column and two
  Artifacts (`table:units-by-node`, `table:units-edge-order`). No public name added; the module
  imports nothing new and does not import `graph.py` (14, built alongside), so ticket 43 maps a
  `CausalGraph`'s Nodes and attached datasets onto `NodeEvents`.
- **Collapsed Predictors** (Q69): "<Node>: count" and "<Node>: happened", always; "<Node>: last
  <column>" by time order; "<Node>: duration in hours" (first start to last end) where both
  columns are named. The Node holding the Target gives Targets (its last event's values,
  missing for Units that didn't reach it), not Predictors.
- **Time order** (Q70): an event whose end (its time, with no end column) is after its Unit's
  outcome time is left out and counted in `events_left_out` and in each Predictor's change
  record reason, which `lineage.lineage_entry_of` turns into its Lineage once accepted (a test
  goes through it). No outcome time: a warning, and nothing left out. A Node with no time
  column: a warning. Follow-up days: an outcome counts only within that many days of the
  Unit's first event; a Unit with none by then counts nothing after it; a Unit starting fewer
  days than that before the data's last time is left out and counted. A Unit back at an earlier
  Node after reaching a later one is warned about per edge.
- **Edges** (v1-22): per edge one subtraction over every Unit's first times; the share first at
  the second Node by more than the tolerance; a warning above 1% (research v1-22 section 8);
  edges touching a keyless Node or a Node with no times say why they aren't checked.
- **Keyless Nodes** (Q71): the value on the day each Unit was first (among its counted events)
  at the Node the edge points into, less the lag, the last value that day where there are
  several; the day kept as "<Node>: day read for <Node>"; Units with no value that day counted
  in a warning.
- **Reached the end** (Q72): a second Target proposed automatically, with the share that hadn't
  reached the end in its evidence and in `dropped_out_share`.
- **2 GB** (Q73): Unit keys factorized once over every keyed Node; each column is built by
  placing values at integer codes, one column at a time, with no merge. Measured peak about 380
  bytes per Unit at both 20,000 and 80,000 Units (five events per Unit); a test holds it flat
  and under 1,000.

Shown by: `.venv/Scripts/python -m pytest tests/toolbox/test_units.py tests/repo` (all pass;
earlier runs saw failures only in other tickets' files: `graph_data.py`, `period_search.py`,
`associations.py`, `docs/guide/gamma-distribution.md`).

## Comments

**Code review** (2026-12-03, `code-review`, fixed point `54b0abc`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Standards, fixed:
- Lineage entries were appended directly: the step now returns change records only, and the
  runner makes Lineage entries with `lineage.lineage_entry_of` (the table's row for this is
  `add_lineage_entry`, which the runner calls); the test checks the entry built that way.
- Names: `_kept_events`/`kept`/`dropped` became `_counted_events`/`counted`/`left_out`;
  `_placed` became `_values_by_unit`; `_KeyedNode.events` became `node_events`; `limits`
  became `last_counted_times`; `_Built` became `_UnitTableParts`; `EdgeOrder.source/target`
  became `from_node/into_node` ("target" is the glossary's Target); `events_dropped` became
  `events_left_out`.
- The outcome time column is its own argument of `_check_columns`, not a list's last item.
- "window" (the glossary's Avoid for Period) and "settings" replaced by "follow-up days" and
  "the Run file's `effects` section"; the test helper's `**settings` became `**changes`.
- The first/last-time wrappers dropped; the three `EdgeOrder(...)` "not checked" returns
  share `_why_edge_unchecked`; the NaT double negation commented; the private records'
  docstrings list one field per line; the test column `value` renamed `amount`.

Standards, answered and left:
- `reached the end` has a change record but no Lineage entry: Lineage is a Predictor's
  record (CONTEXT.md); a Target isn't one.
- `_add_predictor`'s keyword arguments and the parameters `_add_node_predictors` passes on:
  plain arguments, as "No abstraction to study first" prefers.

Spec, fixed:
- A day present in the keyless data with a missing value wasn't counted in the warning: now
  counted per column, with a test.
- Tests added: an edge no Unit has both times for; the drop-out share under follow-up days.
- (Found by the beginner reader's run) a Unit against an edge was also counted as having come
  back: a Unit now counts as come back only if it wasn't against the edge, with a test.

Spec, answered and left:
- The 1% warning share is research v1-22 section 8's "for example 1%", kept as
  `SHARE_AGAINST_WARNED`; the come-back warning fires on one Unit because any loop breaks
  "one pass per Node". The Run file has no key for either, nor for the tolerance (1 hour,
  same section): adding one is ticket 05's file, so it is left to the user (see below).
- A keyless Node with several rows a day gives the day's last value: said in the docstring.
- An event that starts before the outcome and ends after it is left out: it didn't wholly
  precede the outcome (Q70), and a test holds it.
- Units that never reach the end have no limit without follow-up days: Q72 handles them with
  "reached the end", and the Report says the drop-out share.
- Come-back and against-the-edge use all events, before any is left out: the loop is in the
  data either way.
- The memory test is a proxy (fixed events per Unit, not a skewed Unit): the work is linear in
  events by construction, and ticket 54 measures the full budget.
- A Node with two datasets is refused: ticket 43 joins a Node's datasets into one events table
  first (or a later ticket lets `NodeEvents` take several).

**Beginner reader** (2026-12-03, Opus, on the Proposal evidence, change record reasons,
warnings, refusals, Artifact text and column names, run on the test's small data). Nine
stops, five overclaims. Done:
- costliest: the lagged column was still named "on the day": now "staffing: staff 1 day before
  the day at pick";
- "staffing: day at pick" with no evidence: renamed "staffing: day read for pick", and the
  docstring says it isn't a Predictor but the day to cluster standard errors on (ticket 47's
  Report says so to the user);
- "before its outcome", where the outcome is a value: now names the outcome time's column
  ("before its shipped_at");
- "more than 1 hour against the edge" reworded "were first at pick more than 1 hour before they
  were first at order"; table headings say "beyond the leeway"; "Units there" became "Units
  with an event counted"; shares rounded to three places; "0 pick events ... are left out"
  became "No pick event ended after ...";
- overclaims: "to show what keeps Units from getting there" became "so what goes with Units
  getting there, or not, is studied too"; "never reached" became "hadn't reached ship by the
  data's last time" (or "within N days of their first event"); the left-out column is blank,
  not 0, where no outcome time was named; "the time order couldn't be checked" now says
  events couldn't be checked against each Unit's outcome (edges are still checked).
Left: "came back to order" reads oddly for an order Node, but the sentence is general to any
Node; "33.3% (1 of 3)" precision on tiny counts is left to ticket 47's Report, which shows n
beside every share.

**For the user:** the edge tolerance (1 hour) and the warning share (1%) are module constants
from research v1-22; the Run file has no key for them. Say if either should be a Run file
setting (a change to `run_file.py`, ticket 05's file).

- **From build 43 (effects steps, `94a0a35`):**
  export the change kinds ("last value", "value on the day") as constants.

- **Done in cleanup sweep 2 (`d922640`):** `units.MADE_AS_*` constants, used by `steps_effects.GRAPH_COLUMN_KINDS`.

- **From end to end and memory:**
  a keyless Node is joined by day alone. A join by day and a shared column,
  such as site, is a new feature.
