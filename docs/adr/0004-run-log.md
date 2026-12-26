# Keep one log of what a run decided, and make each Replay script from it

Every run writes `packet/run-log.csv`: one row for each thing decided, in the order it happened,
by the person or by the Toolbox. A Replay script's recipe is made from those rows and nothing
else. What the recipe needs and the log doesn't hold is refused by name, so a log that leaves
something out can't go unnoticed.

Before, a person's answers were in `run.json`, how a column was made in `lineage.json`, and
what the search chose was spread over its tables, its profiles and the Model cards. A recipe was
put together from all of them, and from constants of the Toolbox read when the Report was
published, so a later version could give an old run another recipe.

## What was chosen

- **Steps return rows, and the runner writes them.** A step returns its rows in its result
  (`StepResult.log_rows`), so its Checkpoint keeps them, and a run that stops and goes on writes
  the log one sitting would have written.
- **The log only grows.** A step that runs again adds a row for each choice that changed, which
  names the row it replaces, and one for each choice it no longer makes. An answer taken out of
  the Run file is withdrawn the same way. A choice made again the same adds nothing. So a run
  whose Run file was changed keeps a longer log than a new run of the same Run file, and every
  other result of the two is the same.
- **A closed dictionary.** Each action, who can take it and what it must fill are in
  `run_log/actions.py`, and in the packet as `run-log-actions.csv`. A row that doesn't fit is
  refused when it is written.
- **No row of the data, and only the levels a script needs.** A row for a Proposal names the
  Proposal and not its change or evidence, which can hold a value of the data, such as the edge
  of a bin. The Run file holds both. A category's levels are in the log where a choice names
  them: the order of an ordinal's levels, the level a threshold indicator is cut at, and the
  new value a person gave. A script can't be made from the log without them. Times are in the
  run's record, so the same run gives the same log.
- **A run begun before the log has none.** A log that began part way would leave out what came
  before. Its Report says so.

## Where it is

`eda_helper/run_log/` holds the log, the dictionary, the Lineage and the trace. It is the first
folder inside the Toolbox's folder. The registry lists its files by their paths and counts the
folder as one module in the layers.
