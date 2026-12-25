# 28: Effects tests whether an effect depends on another Node

Type: task
Status: open
Blocked by: -

## What to build

[D18](../decisions.md#d18---effects-tests-every-pair-the-timing-allows-and-leads-with-the-users-graph). The design and its
evidence are [04's](../research/04-effects-that-depend-on-another-node.md).

- For each exposure, test every allowed modifier in one model that holds what the graph says to hold, with each
  number column's own effect free to bend. Test the change in effect steadily and by thirds of the modifier.
- **Allowed:** settled before the exposure, by 04's table. Never a column the exposure may change. Where the later
  column was offered as the modifier, swap the two.
- Every pair tried counts, in a family of its own for each Target, corrected by Benjamini-Hochberg. The Report gives the
  number tried and what could be detected.
- Finds are estimated again on Confirmation, and that figure leads.
- **Said:** the difference between groups' effects, with its interval. **Never said:** that changing the modifier would
  change the effect, or that no find means no dependence.
- Modifiers that go together are listed as one find.

## Files

`effects_models.py`, `steps_effects.py`, `graph.py` for what is allowed, `report_effects_targets.py`, tests, a guide
entry, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a planted dependence is found and none is claimed on additive data; a column the exposure affects is refused.
- On 100 or more synthetic Studies with none planted, false claims are counted with their interval.
- Its cost by pairs tried is bounded by a scaling test. The beginner reader has read the change.

## Comments
