# 27: Every run writes its scripts

Type: task
Status: open
Blocked by: 25, 26, 44

## What to build

[D26](../decisions.md#d26---a-script-is-built-from-a-recipe-and-checked-here), which replaced the run's own proof of its
scripts. The Toolbox starts no process.

- explore writes a recipe for every model that 25 names, and builds both scripts from each: the one that rebuilds the
  model, and the one that predicts new rows.
- Recipes and scripts go in the packet, with a line each in the trace (21).
- One call builds a script again from a recipe, for any model by name, with no run and no Study at hand.
- The Report links each model's scripts and says how to run one. It says that the script is how to check the number, and
  never that it matched.
- A step the builder doesn't know stops that model's script alone. The Report names the step and says that the model has
  no script. The numbers stay, marked as having none.

## Files

`report_publish.py`, `report_explore_cards.py`, `steps_explore_models.py`, `run_summary.py`, tests, the guide,
`CHANGES.md`.

## Done when

- Tests: a finished run's scripts equal those built later from its recipes, byte for byte; a run stopped and carried on
  writes the same ones; an unknown step costs one model its script and nothing else.
- The offline policy finds no process started in `eda_helper/`.
- The time and disk space the scripts take on the example Study are here.

## Comments
