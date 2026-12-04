# "If the drawn graph is right"

Level: Black Belt
Kind: Idea
Runs as: an Idea
Source checked: no

## What it is

Data alone can show that two things go together, never which one moves the other: busier days
and longer deliveries go together whether the crowding slows the trucks, slow trucks pile up
the orders, or something unmeasured, such as the time of year, lifts both. Only knowledge from
outside the data can tell these apart. In an effects run that knowledge is your Causal graph:
the drawing of which business quantities you believe affect which.

So every estimate an effects run makes of how much the Target moves with a Node opens with the
same clause: "If the drawn graph is right and complete, ...". The estimate is only as good as
the drawing. A link you left out, or something you didn't draw that affects both a Node and the
Target, changes the answer, and no amount of data repairs it.

The same reason keeps words such as "causes", "drives", "impact" and "the effect of" out of
every other Report, and out of an effects Report outside that clause: elsewhere the Report says
two things "go together", are "related", or that one "may affect" the other.

## When the Toolbox runs or proposes it

In every effects run, on every estimate it makes for a Node. Each estimate comes from one model
per Node, holding fixed the Node's adjustment set, the Nodes the graph says to hold fixed (see
the adjustment sets entry). Explore and periods Reports make no such estimate, and never use the
clause.

## What it assumes, and how the Toolbox checks

That the graph is right and complete: every link drawn where one exists, and every quantity
that affects two drawn Nodes drawn too, even one no dataset measures. The Toolbox checks what it
can:

- the check of a drawn Causal graph tests each claim the drawing makes about Nodes it leaves
  unlinked, and says whether the data contradict it. A passing graph is "not contradicted",
  which is the most data can say;
- where a dataset's times run against a drawn link, the Report warns;
- each estimate carries a measure of how strong something undrawn would have to be to explain
  it away (the E-value for a yes-or-no Target, the robustness value for a measured one).

## Its effect size, and how to read it

The estimate is in the Target's units per unit of the Node's column, with its interval, read
inside the clause: "If the drawn graph is right and complete, each extra courier on shift
shortens delivery by 0.3 days (95% interval 0.2 to 0.4 days, n = 180,000 orders on 400 days)."
Read the robustness measure beside it. The E-value is 1 or more: 1 means anything unmeasured
could explain the estimate away, and 2 means it would have to go with both the Node and the
Target at least twice as strongly. The robustness value is a share from 0% to 100%: the share of
the Node's and the Target's spread something unmeasured would have to account for. The smaller
either is, the less it would take.

## What it can't tell you

Whether the graph is right. The check can find a graph wrong, never show it right, and many
different graphs fit the same data equally well. Comparing several graphs, each a version in
the effects run's list, shows how much the answer depends on the drawing.

## Going further

The clause is the honest reading of an adjustment: a regression coefficient measures how much
the Target moves with one column while the others are held fixed, and it reads as the change
one would see by moving that column only when the columns held fixed close every other route
between the two. Which routes exist is what the graph says. The E-value (VanderWeele and Ding)
and the robustness value (Cinelli and Hazlett) put a number on how far the graph may be wrong,
in one direction: how strongly something left out would have to go with both the Node and the
Target to move the estimate to zero.

## Sources

- Hernán, M. A., & Robins, J. M. (2020). Causal Inference: What If. Chapman & Hall/CRC. Freely
  readable from the authors' site, hsph.harvard.edu/miguel-hernan/causal-inference-book. Why
  an estimate from data that weren't randomized rests on what the analyst assumes, drawn as a
  graph.
- VanderWeele, T. J., & Ding, P. (2017). Sensitivity analysis in observational research:
  introducing the E-value. Annals of Internal Medicine, 167(4), 268-274. The E-value.
- Cinelli, C., & Hazlett, C. (2020). Making sense of sensitivity: extending omitted variable
  bias. Journal of the Royal Statistical Society, Series B, 82(1), 39-67. The robustness value.
- Wikipedia, "Correlation does not imply causation",
  en.wikipedia.org/wiki/Correlation_does_not_imply_causation: why going together doesn't show
  which one moves the other.
