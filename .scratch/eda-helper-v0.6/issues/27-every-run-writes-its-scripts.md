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

- 2026-12-27, maintainer. **What is left, now that 25, 26 and 34 are merged.** Their Comments under "For ticket 27" / "Left for ticket 27" say what is
  done: both scripts for every model, in the packet, with a line each in the trace and a link on each card and life.
  - **One script never stops the Report.** A refusal inside `write_script`, `write_predict_script` or a script of effects, experiment or a
    later Workflow, or a log that lacks a value, costs that model or Target its script alone. The Report, the card, the packet's
    README and the run's print say which and why. Catch the Toolbox's own refusals only: a fault in the code still stops, so that
    it is found.
  - **The Leaderboard marks each model that has no script,** and the Model card says why.
  - **One public call builds a script again,** by the model's name and the run, from the packet's recipe: for a Replay script and a predicting
    script alike, with a docstring, a name in `test_public_names.py`, and one way to do each thing. If a public call exists that can
    take this on, extend it.
  - **Tests:** a run stopped and carried on writes the same scripts byte for byte; a step the builder doesn't know costs one model its
    script and nothing else; the trace's line for a predicting recipe.
  - **Cost on the small example,** told as growth for twice the models and rows, and as a share of the packet.
  - 35 is adding scripts for forecast, periods and describe beside this: keep the catching in one place that its scripts pass through too,
    and leave its modules alone.
