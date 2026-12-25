# 34: Effects and experiments get Replay scripts

Type: task
Status: open
Blocked by: 27, 32

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

Explore's models can be made again without the Toolbox. The numbers of effects and experiment can't.

- One self-contained script a Target, on 24's parts: from the Raw data it cleans, builds the Unit table or the
  experiment's rows, fits each published estimate, and gives its interval beside the published one. 28's tests of whether
  an effect depends on another Node are among them.
- What the graph says to hold is written in the script as a plain list with its reason. The script doesn't choose it.
- D19 to D22 hold: it reports and never refuses, starts from the Clean dataset where the Raw data is lost, and the run
  proves it before publishing, as 27 does.
- Say first, in this ticket, which published numbers it covers and which it can't, and name those in the script.

## Files

24's module and templates, `steps_effects.py`, `steps_experiment.py`, `report_effects.py`, `report_experiment.py`,
`run.py` where 27 left the proving, tests, a guide entry, `CHANGES.md`.

## Done when

- Tests run each script without `eda_helper`, on the example Study and a planted experiment: every number covered
  matches.
- An estimate added later with no part of the script fails a test.
- The proving's cost is in this ticket. The beginner reader has read one script.

## Comments
