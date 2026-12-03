# The suite is plain tables, one per kind

The Toolbox's models, tests, transforms, distributions and control charts are each listed in
one plain table: a row per method, giving its name, its function, the Target and Predictor
types it applies to, and its tier (always run, proposed, run when named, or out). Every
function of a kind has the same shape. Adding a method is one function, one row, one
Statistics guide entry and one test.

The standards forbid machinery a user must study first, and allow it inside the Toolbox only
with an ADR. A table is machinery, but the user never sees it: they name a method in the Run
file and the table finds it. The alternatives were worse for a reader: a decorator registry
hides where a method is listed, base classes make a reader learn a hierarchy, and an
if-cascade per Workflow repeats the same switch in every step that picks a method.

Decided with the user on ticket 16 of the EDA Helper v1 map, 2026-12-03.
