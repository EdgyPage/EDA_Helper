# Adjustment sets: which Nodes an estimate holds fixed

Level: Beyond
Kind: Idea
Runs as: an Idea
Source checked: yes

## What it is

An effects run estimates, for each Node you name, how much the Target moves when one column of
that Node (an exposure, as the Causal graph names it) moves; a Node may be measured by
several columns. To read that from data, the model must
hold fixed the right other columns: the Node's adjustment set. Hold too few fixed and something
that affects both the exposure and the Target, such as the time of year, mixes into the estimate.
Hold the wrong ones fixed and the estimate goes wrong another way: holding fixed a Node that
comes after the exposure takes away part of the very change being measured, and holding fixed a
Node both affect (a collider) links them where they weren't linked.

The Toolbox reads the adjustment set from your Causal graph, not from the data, and fits one
model per Node with it. It never fits one regression with every Node in it and reads each
coefficient as that Node's estimate: in such a model each coefficient holds fixed a different,
mostly wrong, set of Nodes for it (the "Table 2 fallacy").

## When the Toolbox runs or proposes it

effects' adjustment-sets step, for each exposure of each Node in each Causal graph of the run's
list, before the Node's model is fitted. It always runs; the set it finds is shown with the
estimate, and the Report says which Nodes were held fixed and why.

## What it assumes, and how the Toolbox checks

That the drawn graph is right and complete (see the entry on that clause). Given the graph, the
Toolbox checks each set by the backdoor rule:

- no Node in the set comes after the exposure's Node, along the arrows;
- holding the set fixed closes every route between the exposure's Node and the Target that
  starts with an arrow into the exposure's Node (a back route).

Columns of the exposure's own Node are left out of the set, unless marked as recorded before the
exposure, since the graph doesn't say which came first within a Node. Where the best set needs a
Node no dataset measures, such as market conditions, the Toolbox uses measured Nodes that close
the same routes; where none can, it says the Node's estimate can't be made, and why.

Looking within one level of a Grouping or Period column, such as only the reworked orders, holds
that column fixed too. So before it estimates an exposure within a column's levels, the Toolbox
adds the column's Node to the set and checks again. If the exposure leads to the column along the
arrows, the column is at the Target's own Node, or adding that Node opens a route, it makes no
estimate there and says why.

For example, say a hot oven and humid air each make rework more likely, and only humidity raises
scrap. Among reworked orders, a cool oven suggests that the air was humid, since something led to
the rework. Scrap then looks higher where the oven was cool, though temperature does nothing to
it. Over every order, that pattern isn't there.

## Its effect size, and how to read it

None of its own: it decides what the Node's model holds fixed. Read the set beside the estimate:
"If the drawn graph is right and complete, moving pick hours from 4.331 to 6.222 (its 25th to
75th percentile), with distance and site held fixed, changes delivery days by 0.96 (95%
interval 0.90 to 1.02; n = 4,000 Units)." A Node you
expected in the set and don't see is a sign the graph doesn't draw it as you think.

## What it can't tell you

Whether the graph is right. A set is only as good as the drawing it was read from; the check of
a drawn Causal graph can find the drawing wrong, never show it right.

## Going further

Of all the sets that pass the backdoor rule, the Toolbox takes the O-set of Henckel, Perković
and Maathuis (2022): the Nodes drawn as pointing into the Target, or into a Node on a route
from the exposure to the Target, leaving out the exposure's Node and every Node after it. Their
theorem holds where every Node is a straight-line sum of the Nodes pointing into it plus its own
independent noise: there, of all valid sets, it gives the least-squares estimate with the
smallest variance in large samples. Where relations curve, or the model is a Logit, it is a
sound choice but not one their theorem covers. It is cross-checked by a minimal set, pruned
from it one Node at a time while it still passes. Whether a route is closed is read by d-separation (Pearl): a route is closed by holding
fixed a Node along it that passes the change on, and opened by holding fixed a collider on it or
anything a collider leads to. The Toolbox reads all of this from the graph in pure Python, and its
tests check it against textbook graphs.

## Sources

- Henckel, L., Perković, E., & Maathuis, M. H. (2022). Graphical criteria for efficient total
  effect estimation via adjustment in causal linear models. Journal of the Royal Statistical
  Society, Series B, 84(2), 579-599. Freely readable at arxiv.org/abs/1907.02435. The O-set
  (Definition 3.12 there: the parents of the Nodes on causal routes to the Target, less the
  forbidden Nodes, the exposure and those after the routes' Nodes), and its smallest
  large-sample variance among valid sets in a causal linear model, errors not required to
  follow a normal distribution (Theorem 3.13).
- Westreich, D., & Greenland, S. (2013). The Table 2 fallacy: presenting and interpreting
  confounder and modifier coefficients. American Journal of Epidemiology, 177(4), 292-298.
  Freely readable at pmc.ncbi.nlm.nih.gov/articles/PMC3626058. Why one regression's other
  coefficients are not each column's estimate: each is adjusted for a different set, and one
  held fixed downstream gives only the part that bypasses it.
- Wikipedia, "Confounding", en.wikipedia.org/wiki/Confounding: holding fixed a shared
  influence, the back-door rule (blocking every route with an arrow into the exposure), and
  the bias from holding fixed a common result of the two (collider bias).
- Wikipedia, "Bayesian network", en.wikipedia.org/wiki/Bayesian_network: d-separation (a route
  closed by holding fixed the middle of a chain or fork, opened by holding fixed a collider or
  anything after it), and the back-door criterion.
