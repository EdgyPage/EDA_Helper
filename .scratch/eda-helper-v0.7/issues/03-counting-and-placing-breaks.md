# 03: Counting and placing breaks

Type: research
Status: claimed
Blocked by: 01

## Question

What procedure finds the right number of breaks, in the right places, in a real search?

[D04](../decisions.md#d04---any-number-of-breaks) and [D17](../decisions.md#d17---candidate-split-points-come-from-the-residuals). Start from the probe: the running sum of residuals notices, all breaks are placed
together, and a bootstrap that repeats the search tests one more. Open:

- **It over-counts with much data** and a strong signal (15 of 60 right at 3 breaks). Try placing breaks exactly after the grid.
- Bends against jumps: the probe placed only bends. Which is chosen, and how, when both are offered?
- The raw or the straightened scale, and when a smooth curve is the better answer than breaks.
- Yes/no Targets, other Predictors in the model, several rows a Unit, and errors that spread. The bootstrap must respect Units.
- Many Predictors searched at once: how false finds are held at 5% over a whole run.
- The fewest rows a stretch may have. A load averaged over a varying number of rows can fake a break: how is that noticed?
- **The limit** ([D28](../decisions.md#d28---a-limit-on-breaks-and-breaks-count-towards-a-models-size)): `"unrestricted"`, 50, 3 and 2 on the same tables. What each finds, invents and costs, and
  whether many breaks that are each proven still predict fresh rows worse than few.
- **Breaks before transforms** ([D29](../decisions.md#d29---breaks-first-then-transforms-between-them-and-no-naive-grid)), with one whole curve as the rival, against every transform with its own breaks: on 01's set,
  with skewed columns and jumps, which the probe left out. The cheapest check that a line misses nothing, and what it lets slip.
- **A curve with a break in it over-counts** at 5,000 rows: 14 of 40 right, 24 with each break rechecked once transforms are in, and 39 by
  trying everything ([figures](../research/02-routing-and-several-breaks.md#breaks-or-transforms-first)). Try placing the breaks left again beside the chosen curve, and trying
  the few best curves with their own breaks.
- **The takeoff point** ([D30](../decisions.md#d30---the-takeoff-point-is-what-a-person-is-told)), read from the chosen fit: its interval, relations that fall instead of rise, more than one, yes/no
  Targets (on the chance, or on the log odds?), and how far it moves when the data covers less of the range.
- **Derivatives as the scout,** the user's idea: the second derivative of a smoothed relation says where the slope changes most, in one
  pass over the rows ([figures](../research/02-routing-and-several-breaks.md#by-derivatives)). Can its peaks replace the grid of places tried? It needs a test of whether
  anything is there, since a straight line has a largest value too, and it can't see near the ends of the range.
- Whether boosting, which every run fits, can say where to look.

**Most worth testing,** from [the methods read](../research/03-methods-for-breaks-and-segments.md#most-worth-testing):

1. Breaks placed exactly, then a bootstrap that repeats the search with one random weight a Unit. The largest statistic over all
   Predictors gates the first break. Compare a 5% level with one that falls as rows grow.
2. The same placing, counted by BIC, plain and heavier. It needs no repeats, so it is far cheaper.
3. A test of jump against bend on each break kept, with a bend as the default.

No proof was found for a searched break with rows that share a Unit, so its false finds must be measured here. The lowest
cross-validated error alone is not a rule to use: it bent 22 to 42% of straight lines in one study.

## Done when

One procedure is written down with its figures on 01's set against D23's marks, its cost in time and memory, and where it fails.

## Comments
