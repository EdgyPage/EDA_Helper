# Each method's stated cost

Type: research
Status: open
Blocked by: -

## Question

What does each method the Toolbox runs cost, as a formula in its sizes? For every `MODELS` row and every other heavy method (the test grid, bootstraps and block bootstraps, distribution fits, association matrices, VIFs and condition indices, Segments by tree, scan and cluster, the Periods search and gate, the effects models), give its time and memory in big O, in the Toolbox's own sizes (rows n, Predictors p, levels k, resamples B, trees, weeks), as the floor libraries implement it, each with a source by the user's rule. Note where the Toolbox's sample caps (200,000 rows for most models) bound n.
