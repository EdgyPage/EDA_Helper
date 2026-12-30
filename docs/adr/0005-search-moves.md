# Give every move of the guided search one shape

Each way the search may change what a model reads is a subclass of `moves.Move`, and
`steps_explore_search.MOVES` lists them: missing values, rote features, interactions, Predictor
lists, class balance and straightening today, and ratios, breaks, curves and splits next. A new
move is a class and its place in that list.

Before, each was spread over `run_search`'s 24 arguments, the stages' table, the Run log and
Replay, so a new one meant a change in each.

## What was chosen

- **A base class, over a record of functions.** Most moves need only two or three of the answers,
  and the base gives the rest.
- **One level only.** No move is a subclass of another.
- **The search knows no move by name** but the Predictor lists, since two steps of its own, the
  nearest neighbours' and the Families', choose among lists.
- **One record** (`moves.Record`) of what was offered, fitted and chosen, and why. The stages'
  table, the search's path, the saved setup and the Run log are read from it.

A person using the Toolbox never meets it.
