# "If the drawn graph is right"

Level: Black Belt
Kind: Idea
Runs as: an Idea
Source checked: yes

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

The estimate is the Target's change, in its own units, as the Node's column moves from its 25th
to its 75th percentile, with its interval, read inside the clause: "If the drawn graph is right
and complete, moving pick hours from 4.331 to 6.222 (its 25th to 75th percentile), with
distance and site held fixed, changes delivery days by 0.96 (95% interval 0.90 to 1.02;
n = 4,000 Units)."
Read the robustness measure beside it. The E-value is 1 or more: near 1 means something
unmeasured only weakly tied to both the Node and the Target could explain the estimate away,
and 2 means it would have to go with each at least twice as strongly. The robustness value is a
share from 0% to 100%: the share of the variation left unexplained in the Node's column and in
the Target that something unmeasured would have to account for. The smaller either is, the less
it would take.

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
Target to explain the estimate away (see their entries).

## Sources

- Wikipedia, "Correlation does not imply causation",
  en.wikipedia.org/wiki/Correlation_does_not_imply_causation: why going together doesn't show
  which one moves the other, or rule out a third thing behind both, and that assumptions are
  always needed to draw a causal conclusion.
- Wikipedia, "Causal graph", en.wikipedia.org/wiki/Causal_graph: a causal graph as a drawing of
  the assumptions about how the data came about, and the independences it implies as its
  testable claims.
- Wikipedia, "Bayesian network", en.wikipedia.org/wiki/Bayesian_network: different graphs (a
  chain and a fork) that imply the same independences, so data can't tell them apart.
- Mathur, M. B., Ding, P., Riddell, C. A., & VanderWeele, T. J. (2018). Website and R package
  for computing E-values. Epidemiology, 29(5), e45-e47. Freely readable at
  pmc.ncbi.nlm.nih.gov/articles/PMC6066405. The E-value (VanderWeele and Ding, 2017).
- The sensemakr package for R's vignette, freely readable at
  cran.r-project.org/web/packages/sensemakr/vignettes/sensemakr.html. The robustness value
  (Cinelli and Hazlett, 2020).
