# 09: The shape of each Predictor against the Target

Type: task
Status: open
Blocked by: 01, 06

## What to build

For each number Predictor, the simplest curve that straightens its relation to the Target, found on Training and proven on Validation
([D03](../decisions.md#d03---what-counts-as-found-provisional)).

- Asked in order: is there any relation, is it more than a line, is it more than one power. Each step must earn its place.
- Chains of up to three steps. Those that draw the same curve count as one, and the shortest is named. The base of a log is never
  searched, as it only multiplies by a constant.
- **The overshooting log** (the handoff's first item): at a best power of 0.22 the log was too strong. Compare the exact power, a
  square root and a power that resists extreme values.
- The finding names the kind of shape: a line, a smooth curve, a bend or a jump. Bends and jumps are 10's.
- Measure whether this replaces 0.6's straightened preparation, which never reads the Target. One way stays, not two.

## Files

A new module for shapes, `steps_explore_features.py`, `suite_transforms.py`, `search.py`, `steps_explore_search_lists.py`,
`replay_functions.py`, `replay_recipe.py`, `tools/toolbox_registry.py`, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- 01's transform tables meet D23's marks at 5,000 rows and a 20% signal, or the shortfall goes to the user with its figures.
- Every step and chain has a script that matches. The scaling tests for the new step pass.

## Comments
