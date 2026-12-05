# The Source line and a graph's own text

Type: grilling
Status: resolved
Release: 0.2
Blocked by: -

## Question

What does every graph say about itself? Settle the automatic title's form, axis titles with units, the legend rule, the Source line's fields and wording, how the standalone SVG carries it in `<desc>`, how each of v1's graphs gains it, and what the completeness test reads.

## Answer

Resolved 2026-12-05 by grilling: the user took every recommendation ("all else as you said").

- **Title (Q14):** automatic, "Y by X" or "Y by X, by G".
- **Axes:** titles with units, from each Target's `units`.
- **Legend:** whenever there are two or more series.
- **The Source line:** the run, the data and its version, the columns, rows drawn and left out,
  and the step or Graph request that made it, also stored in the SVG's `<desc>`.
