# Adjustment sets: which Nodes an estimate holds fixed

Level: Beyond
Kind: Idea
Runs as: an Idea
Source checked: no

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

## Its effect size, and how to read it

None of its own: it decides what the Node's model holds fixed. Read the set beside the estimate:
"If the drawn graph is right and complete, each extra courier on shift shortens delivery by
0.3 days (95% interval 0.2 to 0.4 days), holding fixed Calendar and Order volume." A Node you
expected in the set and don't see is a sign the graph doesn't draw it as you think.

## What it can't tell you

Whether the graph is right. A set is only as good as the drawing it was read from; the check of
a drawn Causal graph can find the drawing wrong, never show it right.

## Going further

Of all the sets that pass the backdoor rule, the Toolbox takes the O-set of Henckel, Perković
and Maathuis (2022): the Nodes drawn as pointing into the Target, or into a Node on a route
from the exposure to the Target, leaving out the exposure's Node and every Node after it. It
gives, for a linear model, the narrowest interval any valid set allows. It is cross-checked by a minimal set, pruned
from it one Node at a time while it still passes. Whether a route is closed is read by d-separation (Pearl): a route is closed by holding
fixed a Node along it that passes the change on, and opened by holding fixed a collider on it or
anything a collider leads to. The Toolbox reads all of this from the graph in pure Python, and its
tests check it against textbook graphs.

## Sources

- Hernán, M. A., & Robins, J. M. (2020). Causal Inference: What If. Chapman & Hall/CRC. Freely
  readable from the authors' site, hsph.harvard.edu/miguel-hernan/causal-inference-book.
  Chapters 6 and 7: graphs, the backdoor rule and choosing what to hold fixed.
- Henckel, L., Perković, E., & Maathuis, M. H. (2022). Graphical criteria for efficient total
  effect estimation via adjustment in causal linear models. Journal of the Royal Statistical
  Society, Series B, 84(2), 579-599. Freely readable at arxiv.org/abs/1907.02435. The O-set.
- Westreich, D., & Greenland, S. (2013). The Table 2 fallacy: presenting and interpreting
  confounder and modifier coefficients. American Journal of Epidemiology, 177(4), 292-298. Why
  one regression's coefficients are not each Node's estimate.
- Wikipedia, "Confounding", en.wikipedia.org/wiki/Confounding: what holding fixed a shared
  influence does, and the backdoor rule.
