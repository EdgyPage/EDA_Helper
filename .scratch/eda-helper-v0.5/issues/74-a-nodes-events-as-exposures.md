# 74: A Node's events can be read in an effects run

Type: task
Status: open
Blocked by: none

## What to build

[D37](../decisions.md#d37---effects-keeps-the-event-counts-and-a-run-can-read-them), from v1-21's
Q69. `units.unit_table_of` builds, for each Node with a Unit key, `count` (how many events the Unit
had there) and `happened` (whether it had any), and can work out a duration from start and end
times. No effects step reads the first two, and nothing passes the start and end columns. Connect
them, so a person can ask "does passing this step more often, or for longer, change the Target?".

- **Where they are offered.** In an effects run the drawn graph is the Decision, naming each Node's
  columns. So the offer is made there: a Node with a Unit key can name its event count, whether an
  event happened, and, where its dataset has a start and an end time, the hours between them, the
  same way it names a measured column. The Dashboard's graph page offers them, and a graph written
  by hand can name them.
- **What stays the same.** A run whose graphs name none of them gives the same output, byte for
  byte. Nothing is read that no graph names: don't build a column nobody asked for.
- **What they mean.** Only events before the Unit's outcome count, as for every other column. A Unit
  with no event at the Node has a count of 0 and "no" for happened. It has no duration, which is
  missing and not 0. Several events: say which one the duration reads, or how they are combined, in
  the Lineage, following how the Node's other columns are reduced to one row a Unit.
- **What the Report says.** The claims name them in plain words ("each further visit to Inspection",
  "having been to Rework"), with their Lineage, and warn where happened is the same for nearly every
  Unit, so there is little to compare. A count and whether it happened are one exposure told two
  ways: naming both on one Node is refused or explained, never estimated as if independent.

If the graph file's format can't name a made column without a new version of it, say so in the
Comments with the smallest change that can, and build that.

## Files

- `eda_helper/units.py`, `graph.py`, `steps_effects.py`, `effects_models.py` and the effects Report
  writers, as needed.
- The Dashboard's graph page (`dashboard.py`) and its generated file.
- `tests/toolbox/test_units.py`, `test_graph.py`, `test_steps_effects.py`, the effects Report's
  tests and the Dashboard's graph tests.
- The Statistics guide's or docs' page on drawing a graph, the Copilot file that explains graphs,
  `CONTEXT.md` if a word is new, `CHANGES.md`, and this ticket.

## Done when

- On a small planted Study, a graph that names a Node's count recovers the planted effect of one
  more event, one naming happened its effect, and one naming the duration the effect of an hour.
- Events after the outcome never count. The Unit table's memory stays within its scaling test.
- The byte check is the same for every Workflow.
- No code that makes these columns is left unread.
- The beginner reader has read the offer and a claim, and its report is linked here.

## Comments

- 2026-12-23, maintainer. Built beside 73, which edits `run_file.py`, `rules.json` and the
  Dashboard's Run file pages: change only the Dashboard's graph page.
