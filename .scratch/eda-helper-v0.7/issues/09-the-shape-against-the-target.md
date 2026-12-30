# 09: The shape of each Predictor against the Target

Type: task
Status: open
Blocked by: 01, 06, 10, 32

Design decisions · [D37](../decisions.md#d37---q2), [D41](../decisions.md#d41---q6), [D43](../decisions.md#d43---q8)

## What to build

**In the one search:** the curve move, offered only in a stretch where the breaks leave something over.

**Revise local transform selection.** Extend 10 with local candidates and chains of up to three transforms. Compare the simplest equivalent curve, exact powers including 0.22, and the old straightening stage. Keep one path only after the comparison. Preserve the fitted chain, active range and scale, plus the simpler name for display. Test a sign reversal across Segments and a log that overshoots.

Built after 10 ([D29](../decisions.md#d29---breaks-first-then-transforms-between-them-and-no-naive-grid)): transforms are tried between the breaks, and only in a stretch where a line still misses something. One curve
over the whole range, with no break, is always tried as the rival, and the simpler wins unless the other is shown better.

Each is the simplest curve that straightens the relation to the Target, found on Training and proven on Validation
([D03](../decisions.md#d03---what-counts-as-found-provisional)).

- Asked in order: is there any relation, is it more than a line, is it more than one power. Each step must earn its place.
- Chains of up to three steps. Those that draw the same curve count as one, and the shortest is named. The base of a log is never
  searched, as it only multiplies by a constant.
- **The overshooting log** (the handoff's first item): at a best power of 0.22 the log was too strong. Compare the exact power, a
  square root and a power that resists extreme values.
- The finding names the kind of shape: a line, a smooth curve, a bend or a jump. Bends and jumps are 10's. The name goes in the
  Run log and the register ([D31](../decisions.md#d31---everything-todays-toolbox-cant-say-gets-a-way-to-be-said)), and "can't tell" names the shapes still possible.
- Measure whether this replaces 0.6's straightened preparation, which never reads the Target. One way stays, not two.

## Files

10's module for shapes, `steps_explore_features.py`, `suite_transforms.py`, `search.py`, `steps_explore_search_lists.py`,
`replay_functions.py`, `replay_recipe.py`, `tools/toolbox_registry.py`, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Recompute every intermediate value for a permitted row, including any domain guard and learned scale. Preserve the exact chain even when its display name is simpler.
- On 01's transform tables it at least matches the naive grid with fewer fits and slower growth in cost ([D35](../decisions.md#d35---search-cost-is-judged-by-how-it-scales)) ([D34](../decisions.md#d34---judged-against-a-naive-grid-search-not-against-a-fixed-number)), or the shortfall goes to the user with its
  figures.
- A smooth curve isn't read as breaks, and a sweep that was skipped is in the Run log with why. The setting that runs every sweep finds
  no more, by 01's marks, or the shortfall is here.
- The fits made, beside sweeping every transform with its own breaks.
- Every step and chain has a script that matches. The scaling tests for the new step pass.

## Comments
