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

- 2026-12-26, maintainer. **Built in two parts, each through every phase.**
  - **Part 1, the log, is the build now under way.** It needs nothing of 25's last part, 26 or 27, which are being built beside it.
    - Every choice inside effects' and experiment's steps gets a row, by the entry above from 44: for effects, the graph read, the Nodes
      used and left out, each link and same-day warning, each Node's adjustment set with the reason for each column, the model
      and its standard errors, the contrast compared, 28's and 29's tests, the graph search's Proposal, Confirmation's re-check and
      every "no estimate" with its reason; for experiment, the design read, each Factor's model, the terms kept, the randomization
      checks and what was refused.
    - A row holds what a script needs to do the same again. `by` is the person where the Run file or their answer settled it, as the
      docstring of `run_log/actions.py` says.
    - 45's page, the packet's `README.md`, the glossary and `copilot/28` say what those logs now hold. You may edit `copilot/28`;
      teaching is never cut to fit its 9,000 characters.
    - **Then say in the Comments, as a table, which published numbers of effects and experiment a script can cover from the log,** which
      it can't and why. That table is part 2's plan.
    - No number, Report sentence or Artifact of either Workflow changes but for the page of the log.
  - **Part 1 finishes with the Status still `open`.** Part 2, the scripts, waits for 27.
- Keep out of `replay_recipe.py`, `replay_script.py` and `replay_functions.py`, and make edits to `run_log/actions.py` additions only: 25 and 26 are at work
  there.
