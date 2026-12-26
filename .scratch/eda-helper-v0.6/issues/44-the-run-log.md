# 44: One log of every decision a run makes

Type: task
Status: open
Blocked by: 19, 36, and the first part of 25

## What to build

Added 2026-12-25 by [D31](../decisions.md#d31---one-log-of-every-decision-in-a-submodule-of-its-own).

**Today** (read on `dev` at `8564af0d`): a person's Decisions are in `run.json`, how a column was made in `lineage.json`, where
a file came from in `packet/trace.json`, and what the search itself chose is spread over `profile/search-*`,
`profile/ruled-out-*`, the Model cards and each Replay script's recipe. No file says, in order, what was decided, by whom
and why.

**1. The run log,** `packet/run-log.csv`: one row for each thing decided, in the order it happened. Its columns:

- `number`, and `step`, `target`, `model` (one identifier for a model everywhere: the log, its Model card, the Leaderboard,
  its weights and its script), `column` or `dataset`, each empty where it doesn't apply;
- `action`, from the dictionary below; `by`, the person or the Toolbox; `answer`;
- `parameters`, as JSON: what a script needs to do the same again;
- `reason`, one plain sentence; `evidence`, the Artifact's id; `replaces`, the number of an earlier row this one overrules.

A person's Decision and the Toolbox's own choices stand side by side. A run that stops and goes on adds rows and never
rewrites one. No row of the data is in it, and times are in the run's record, so that the same run gives the same log.

**2. The dictionary of actions,** one module and one file in the packet, `run-log-actions.csv`: each action's name, what it
means in a sentence, who can take it, and which columns and parameters it must fill. Such as: a Proposal made, accepted,
changed or rejected; a dataset, column or row left out; a link used; a feature made; a fill, scaling, Predictor list or
setting chosen, with what it was compared with; a model fitted, refused, dropped, kept, picked; a warning given;
Confirmation opened. Writing an action that isn't in it, or without what it must fill, is refused.

**3. A submodule of its own.** The Toolbox's folder is flat today. The log, the dictionary, the Lineage and the trace move
into `eda_helper/run_log/`, with one small interface: record an action, read the log, follow a model, follow a column,
follow a file. The registry, the export and the tests that read the folder learn of a folder in it. `run.json` stays
where a person's answers are written; the log records each when a run reads it, and says so if the two differ.

**4. The recipe is read from the log.** The Replay script's builder takes a model's identifier, follows it through the log,
and makes the recipe from those rows. What it needs and can't find there is a fault in the log. So the log can't drift
from what was done: a script made from it has to match.

## Files

`eda_helper/run_log/`, `lineage.py`, `report_publish.py`, `records.py`, `run.py`, the steps that choose something,
`replay_recipe.py`, `tools/toolbox_registry.py`, `tools/export_main.py`, tests, `docs/adr/`, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: every choice the search, the gate and the rounds make has a row, checked against the Report's own tables; every
  action in the code is in the dictionary, and every one in the dictionary is used; a stopped run's log is what one
  sitting writes; no cell of the data is in it.
- Every script 25 makes is made again from the log alone, byte for byte.
- A Study from before 0.6 still opens, and its Report says that it has no log.
- Its size and time on the example Study are here.

## Comments

- 2026-12-25, maintainer. **What dev holds now, for the builder.** 19, 36 and 25's first part are merged.
  - 25's Comments, under "For ticket 44", list what a recipe holds and where each value comes from. No step saves which rows
    a model read, or the Toolbox constants a recipe uses: the log must.
  - 19 orders the Nodes and compares a model with and without each, 36 records what is known of each Predictor's time and
    which leakage checks ran, and 31 plans the search's budget. Each of those is a choice or a check with a row.
  - 32 is being finished on its own branch and changes `links.py`, `units.py` and effects' modules. Touch those only where
    a row can't be written otherwise, and move no code out of them.
- 2026-12-25, maintainer. **Kept small.** Do the move into `eda_helper/run_log/` first, with no change in what a run writes, and
  the log on top of it. The page and the Copilot file are 45's. A row says what was decided, never how long it took. Where a
  search tries hundreds of settings, one row holds the choice and names the table that holds the tries.
- The reasons a person reads are plain sentences that claim no more than their numbers show.
