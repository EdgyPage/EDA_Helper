# Asking for a graph on screen

Type: prototype
Status: open
Release: 0.2
Blocked by: 15

## Question

What does asking for a graph look like in the Dashboard? A rough picker to react to: choose columns or a run table, see only the kinds that fit, choose a group, and see the request written to the Run file.

## Comments

- Round 4 (`.scratch/eda-helper-v0.2/round-4.md`), 2026-12-05: the user took every recommendation ("all else as you said"). The design below is settled; the ticket resolves once the user has reacted to its throwaway prototype.

### Q5 - The picker's shape

A "Graphs you asked for" panel in explore, effects and periods. Workflows list the Report's
sections they read beside their steps', so `graphs` shows like any other panel.
- **Picking:** choose "From columns" or "From a run table"; then Y, X and a group (categories
  only).
- **Kinds:** as each choice is made, only the Graph menu kinds that fit stay offered, each with
  a small fixed sketch of its look, not drawn from data. Groups over 8 levels show "top 7 plus
  Other" (13).
- **Parts:** Training and Validation by default, or one of them. Confirmation isn't offered.
- **Saving:** "Add" writes the request into `graphs` and lists it with its Artifact id. At
  50 requests, "Add" turns off with the reason.

### Q6 - The Artifact id and duplicates on the page

The page computes each request's id with 15's rule, from rule data in the shared JSON file.
The existing Python-to-JavaScript parity test holds the rule. A duplicate is refused as it is
added, naming the request already there. Removing a request leaves a line saying that any
Analyst note under its id in `notes.md` stays, but no longer shows.

### Q7 - Run tables offered

Only the Data packet tables the Graph menu draws from (model scores, calibration bins, effect
estimates, Segment gaps, the Run summary), listed by title. Only tables the run has already
written are offered, and the page names a table only once the packet holds it. A first packet,
made before `go()`, offers columns only.
