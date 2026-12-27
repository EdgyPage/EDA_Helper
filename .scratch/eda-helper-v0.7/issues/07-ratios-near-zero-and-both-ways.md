# 07: Ratios near zero, and both ways round

Type: task
Status: open
Blocked by: 02, 06, 28

## What to build

What 02 and 28 settled of [D11](../decisions.md#d11---ratios-provisional).

- Ratios both ways round, the share `a / (a + b)`, and the log ratio if 02 keeps it. All from raw columns, before any scaling.
- The floor below the line, learned on Training and saved with the feature. A smaller size is raised to it, keeping its sign, and 0 over
  0 is 0. No pair is left out for a zero or a negative value, so `positive_training` goes.
- A column relative to its own site's usual peak, by 02's rule.
- A ratio is offered beside its two columns, never in their place.
- 02's rule for the places and the proof.

- The Report says "ratio" only where its slope also passes beside bent columns (02): a listed ratio often stands for a curve in one column.
- Explore's whole search is run before and after on 01's Studies, which 02 didn't do.

- **28's rule replaces 02's short list** for every Target type. 03's shapes decide whether the Report may call a feature a ratio, and never whether it may predict.
- Lines alone listed a ratio in 4 of 40 number tables, too few to say whether it is over 5%. Measure that here on more.

## Files

`interactions.py`, `suite_transforms.py`, `rules.json`, `run_file.py`, `replay_functions.py`, `replay_recipe.py`, `dashboard.py`, tests,
the guide, `CHANGES.md`.

## Done when

- Tests: each kind of low column in 0.6's ticket 43; the same answer in other units; new rows floored by Training's floor; a
  site never seen; an older saved ratio replays as it did.
- Each form's script matches in a Python without the Toolbox.

## Comments
