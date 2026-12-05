# Asking for a graph on screen

Type: task
Status: open
Blocked by: 36, 37, G8

## What to build

D16 Q5 to Q7 with its Comments (the prototype on `prototype/12-16-dashboard-panels`, found
usable by the user): a "Graphs you asked for" panel in the Workflows G8 names.

- **Picking** (D16 Q5): "From columns" or "From a run table"; then Y, X and a group (categories
  only); only the Graph menu kinds that fit stay offered, each with a small fixed sketch, not
  drawn from data; groups over 8 levels show "top 7 plus Other"; Training and Validation by
  default, or one of them; Confirmation isn't offered.
- **Saving** (D16 Q5, Comments): "Add" writes the request into `graphs` and lists it with its
  id; past 50 it still adds, with a warning that the run shows the first 50 and lists the rest.
- **Ids and duplicates** (D16 Q6, Comments): the page computes each id from the rule data in
  `rules.json` (ticket 33), held to Python by the parity test; a duplicate is a warning and the
  page keeps one; removing a request leaves a line saying any note under its id stays in
  `notes.md` but no longer shows.
- **Run tables offered** (D16 Q7): only the Data packet tables the Graph menu draws from (model
  scores, calibration bins, effect estimates, Segment gaps, the Run summary), by title, and only
  those the packet already holds; a first page, made before `go()`, offers columns only.

## Files

- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_dashboard.py`

## Implements

D16 Q5, Q6, Q7 and Comments.

## Done when

- Every request the page writes passes the Python check, and its id equals Python's (parity).
- Only fitting kinds are offered for each column pair on the example.
- The page never refuses; the page checks pass and it loads nothing from outside its file.
- The panel: the beginner reader reads it.
- The Definition of done; nothing that ships names a planning record.

## Comments
