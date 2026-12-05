# The tests that hold the standards

Type: grilling
Status: open
Release: 0.2
Blocked by: 02, 03

## Question

Which standards does a test hold, and how does each test tell? Settle: the colour test (what counts as a colour, where the one table lives, the stray ones 02 found); the `style=` test; the layer rule in `tools/toolbox_registry.py` (the layers, and what each may import); the row-loop rule (which forms a test can see, such as `iterrows`, `itertuples`, `apply(axis=1)` and loops over a column's values, and which stay the reviewer's); the graph-completeness test of Q15 (a title, axis titles with units, a legend at two series, a Source line). Each rule not a test stays in `standards.md` for the reviewer, marked so.
