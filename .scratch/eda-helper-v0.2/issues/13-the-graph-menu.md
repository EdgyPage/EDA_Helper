# The Graph menu

Type: grilling
Status: resolved
Release: 0.2
Blocked by: -

## Question

What does the Graph menu hold? Settle each graph kind, the column types it takes (and the run tables it can draw from), its optional group and the 8-level rule, the mark it uses at size (binned, never a raw scatter of a million points), which of v1's chart functions draws it and which kinds need a new one, and the refusal that names the kinds that fit.

## Answer

Resolved 2026-12-05 by grilling: the user took every recommendation ("all else as you said").

- **Kinds (Q13):** histogram, box, bar, weekly line; binned scatter or hexbin, never raw points
  at size; a heatmap for two categories; Q-Q, calibration and the effects dot plot.
- **Groups:** up to 8 levels; beyond that the top 7 plus "other".
- **Refusal:** a request for a graph that doesn't fit the columns is refused, naming the kinds
  that do fit.
