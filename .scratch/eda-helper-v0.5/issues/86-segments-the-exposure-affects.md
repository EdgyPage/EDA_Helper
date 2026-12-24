# 86: No effect is estimated within a Segment the exposure itself changes

Type: task
Status: open
Blocked by: -

## What to build

The user, 2026-12-23 ([D39](../decisions.md#d39---five-faults-found-while-planning-06-are-mended-in-05)).
Effects estimates each exposure again within every level of each Grouping or Period column a Node holds
(`steps_effects._segments_of`). The graph is never asked whether that is allowed. If the exposure affects the
column, looking within its levels can make an effect that isn't there.

**Before a Segment's estimate, ask the graph.** Where the Nodes held fixed pass
`graph.is_valid_adjustment` and no longer do with the Segment column's Node added, make no estimate for that
exposure, column and graph. In its place say why, naming the column and the exposure: the exposure comes
before the column in the drawn graph and may change it.

- Decide it for each exposure and graph. The same column can be allowed for one exposure and not another.
- Where the Nodes held fixed don't pass on their own (stand-ins for something not measured), refuse only a
  column whose Node the exposure's Node leads to, or the Target's own Node.
- A column at the exposure's own Node: the graph doesn't say which came first. Keep the estimate and add one
  sentence saying so.
- A refused estimate isn't a test, so it leaves the Benjamini-Hochberg family. The others' adjusted p-values
  can move.
- The confirmation step follows the same rule, and the Run plan says which Segments won't be estimated.
- A **result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): such estimates go.

## What was measured

At `8b59d26`, 8,000 planted orders. Oven temperature had no effect on scrap. It and humidity, which isn't
measured, both caused rework, and humidity caused scrap:

| Rows | Temperature's estimated effect on scrap | 95% interval |
|---|---|---|
| Every Unit | 0.007 | -0.035 to 0.049 |
| rework = no | -0.41 | -0.47 to -0.36 |
| rework = yes | -0.62 | -0.69 to -0.54 |

Both false effects had p < 0.001 and no warning. `is_valid_adjustment` answers that rework may not be held,
and only tests call it today. It is in `04-effects-that-depend-on-another-node.md` under
`.scratch/eda-helper-v0.6/research/`, on branch `plan/v0.6`.

## Files

- `eda_helper/steps_effects.py`, `effects_models.py`, `graph.py`, `run_plan.py`, `report_effects.py` and
  `report_effects_targets.py`; their tests; `docs/guide/adjustment-sets.md` and `total-effect-model.md`;
  `CHANGES.md`.

## Done when

- Tests: the planted case above gives no Segment estimate and the reason; a column before the exposure is
  estimated as now; one column allowed for one exposure and refused for another; two graphs that disagree;
  a column at the exposure's Node; the Target's Node; the confirmation step.
- The byte check's differences are each a refused Segment, or an adjusted p-value its family moved.
- The beginner reader has read the reason, and its report is linked here.

`CHANGES.md` line:

- **Effects no longer splits an effect by something the cause changes.** Doing so can show an effect that
  isn't there. The Report now says why there is no estimate, such as for temperature within reworked orders
  when temperature can lead to rework.

## Comments

- 2026-12-23, maintainer. The user said to build 82 to 86 in 0.5. Built beside 83: leave `units.py`, the
  Nodes' table and the sentence on Units that hadn't reached the last Node alone.
- A graph the search found gives its effects on Confirmation only: the rule applies there too. Where a
  refused Segment leaves none, the Report says so once and shows no empty table.
- 74's made columns (count, happened, duration) can't be Segments' columns unless a Node names them as
  one: hold that with a test.
