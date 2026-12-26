# 34: Effects and experiments get Replay scripts

Type: task
Status: open
Blocked by: 27, 32, 44

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

Explore's models can be made again without the Toolbox. The numbers of effects and experiment can't.

- One self-contained script a Target, on 24's parts: from the Raw data it cleans, builds the Unit table or the
  experiment's rows, fits each published estimate, and gives its interval beside the published one. 28's tests of whether
  an effect depends on another Node are among them.
- What the graph says to hold is written in the script as a plain list with its reason. The script doesn't choose it.
- Each Target gets a recipe, and the builder makes its script ([D26](../decisions.md#d26---a-script-is-built-from-a-recipe-and-checked-here)). D19, D21 and
  D22 hold: it reports and never refuses, and starts from the Clean dataset where the Raw data is lost.
- Say first, in this ticket, which published numbers it covers and which it can't, and name those in the script.

## Files

24's modules and functions, `steps_effects.py`, `steps_experiment.py`, `report_effects.py`, `report_experiment.py`,
tests, a guide entry, `CHANGES.md`.

## Done when

- Tests run each script without `eda_helper`, on the example Study and a planted experiment: every number covered
  matches.
- An estimate added later with no part of the script fails a test.
- The same on synthetic Studies that vary what 25's do. The beginner reader has read one script.

## Comments

- 2026-12-25, maintainer. A script is two files, a short one to read and its functions beside it:
  [D30](../decisions.md#d30---a-replay-script-is-two-files).
- 2026-12-26, from 44, by the maintainer's answer. **The run log waits for this ticket's choices.** Today the logs of effects and experiment hold
  Proposals, answers, changed columns, Cleaning scripts and the opening of Confirmation, and not the choices
  inside their steps, such as an effect's adjustment set or how each Factor's effects were fitted.
  Record each with `run_log.record_action(result.log_rows, "<action>", ...)` in the step that makes it, with a new action in
  `run_log/actions.py` where none fits. A script's recipe is then made from those rows. Take what is logged out of `_NOT_LOGGED`
  there, which the packet's README prints, and out of **Run log** in `CONTEXT.md` and "A log of decisions" in `CHANGES.md`.
