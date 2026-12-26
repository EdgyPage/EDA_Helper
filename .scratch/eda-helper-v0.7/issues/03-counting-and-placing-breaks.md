# 03: Counting and placing breaks

Type: research
Status: open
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
- Whether boosting, which every run fits, can say where to look.

## Done when

One procedure is written down with its figures on 01's set against D23's marks, its cost in time and memory, and where it fails.

## Comments
