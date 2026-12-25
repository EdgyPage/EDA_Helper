# The check of a drawn Causal graph (Shipley's test)

Level: Beyond
Kind: Method
Runs as: `graph_data.graph_check`
Source checked: yes

## What it is

A drawn Causal graph makes claims you can test, not only through the links it draws but
through the ones it leaves out. Where no link joins two Nodes, the graph says they should be
unrelated once the Nodes drawn as pointing into each are known. If the data shows them still
related, the drawing is missing something: a link, or a Node nobody drew.

The check lists every such claim (one for each pair of Nodes with no link between them, given the
Nodes drawn as pointing into either: Shipley's basis set) and measures each with the partial
correlation with binned adjustment. A graph none of whose claims reaches its threshold is "not
contradicted by the data". That is the most the data can say: it is never "confirmed".

## When the Toolbox runs or proposes it

effects runs it on every drawn Causal graph in the run's list, every time: it costs
milliseconds once the table of sums is built. It reads the Validation part. It isn't proposed
and needs no Decision; its results sit beside each graph's effects in the Report.

## What it assumes, and how the Toolbox checks

- **The claims come from the drawing.** Each pair of Nodes with no link, given the Nodes drawn
  as pointing into either of them. A claim that needs a Node that can't be measured (such as
  market conditions) can't be tested, and the Report says so.
- **The test can see the relationship.** Each claim is measured as the partial correlation with
  binned adjustment, whose entry says what it can and can't see. Each Node held fixed is held as
  a straight line in its normal scores and in 10 bins, so even in a chain of strong links the
  two ends show as unrelated once the middle is held steady: in simulated chains x → m → y with
  links of correlation 0.7 and 0.8 at 400,000 rows, bins alone left about 0.05 between x and y
  given m, so a true graph failed its own check, and the straight line beside them brings it
  below the noise floor (0.0006 to 0.0025). A claim that fails may mean a link is missing, or
  that the test's shape left something behind; the strength shows how far above the threshold
  it is.
- **Units and days.** A claim that involves a Node with no Unit key is measured on one row per
  day, the calendar held steady; one that involves a later Node, among the Units that reached
  it, and says how many.

## Its effect size, and how to read it

Each claim is shown as its strength with its interval at the run's confidence level, its noise floor
and its threshold (0.02, or twice the noise floor where that is higher). For example: "Pack and
Deliver stay related given Pick, Ship: strength 0.081 (95% interval 0.071 to 0.091), on 40,000 Units
of the Validation part, at or above the threshold 0.02, which the drawn graph says they shouldn't."
And for the whole graph: "The data contradicts 1 of the 7 independences the drawn graph implies", or
"The drawn graph is not contradicted by the data", followed by what was looked for: straight-line
links only, and in the Report how many pairs of columns were tried for an effect that depends on
another column, and how many were found. That is a separate check, so a graph this one doesn't
contradict can still be asked about.

No p-value is given, and none is combined across the claims. Shipley combines them as Fisher's
C, C = -2 times the sum of the logs of the claims' p-values, compared with a chi-square of twice
as many degrees of freedom as claims. At a million rows even a dependence too slight to matter
gives a tiny p-value, so that combination would reject a graph for departures no one would act
on.

**Where the data and the graph disagree**, effects asks one plain question of each disagreement
that bears on an estimate, and never changes the graph:

- An exposure (the column whose effect is estimated) or another column stays related to the Target
  with no arrow between their Nodes: "Is an arrow missing?"
- A column whose value was settled before the exposure's (by the times, or by the graph) stays
  related to the exposure with no arrow between their Nodes: "Is an arrow missing?" again.
- A column that may have come after the exposure stays related to it with no path drawn from the
  exposure: "Did the exposure change it?"
- The exposure's effect differs by a column with no path to the Target: "Does it act on the Target,
  or go with something that does?"
- Times run against an arrow: "Is the arrow drawn the wrong way round, are rows matched to
  the wrong Unit by their key, or is a dataset attached to the wrong Node?" The key is the Unit key,
  the column that says which Unit a row belongs to.

A link between two Nodes that are neither the Target's nor an estimated exposure's gets no question.
The Report lists it and says why.

The graph's own estimate comes first. Where the column was settled before the exposure, a second
estimate beside it holds that column fixed too. Until you answer, use the graph's estimate, and give
the second beside it. If the second is outside the first's interval, the result depends on the
answer. Where no second estimate can be made, use the graph's and give the question beside it.

There is one exception. The times can run against an arrow, or put a column that the graph's estimate
holds fixed after the exposure. Then neither the graph's estimate nor a second one can be relied on
until you answer, and the question says for how many Units.

Don't hold a column fixed only because the data relates it to the Target. If the exposure changed
the column, or if two other things both changed it, holding it fixed can create bias. For example,
rush orders raise the oven's temperature and get more rechecks, and poor material gets more rechecks
and more scrap. Among orders with the same number of rechecks, those that weren't rushed more often
had poor material. So temperature and scrap look linked there, even if neither acts on the other.

What you know of the process answers the question. If the answer changes the graph, draw its next
version yourself.

## What it can't tell you

- **Not a link of every shape.** The check looks for straight-line links. One that rises and then
  falls could be there and not show.
- **Not that the graph is right.** Many graphs make the same claims (they imply the same
  independences), and the data can't tell them apart. A passing graph is one the data doesn't
  contradict, among others it wouldn't either.
- **Not which link is missing.** A failed claim names the pair, not the path: the missing link
  may run between them, or through a Node nobody drew.
- **Not the size of any effect.** The strength measures how related the pair stays, not how
  much one changes the other; effects in business units come from the effects Workflow's
  models, worded "if the drawn graph is right".

## Going further

Shipley's test rests on d-separation, the rule that reads a graph's claims: two Nodes with no link
between them are d-separated by the Nodes drawn as pointing into either, so if the graph is right,
they are independent given those Nodes. Shipley's basis set is the list of such claims, one per
unjoined pair; in his test the claims' p-values are independent of each other, which is what lets
Fisher's C combine them. The Toolbox keeps the list and replaces the combination by one strength per
claim against its threshold, which still means something at this many rows. It reads the claims at
Node level: each claim tests every column of one Node against every column of the other, given every
column of those Nodes (the largest canonical correlation, in the partial correlation's entry).

## Sources

- The R package ggm's reference manual, freely readable at
  search.r-project.org/CRAN/refmans/ggm/html/basiSet.html and
  search.r-project.org/CRAN/refmans/ggm/html/shipley.test.html: Shipley's (2000) basis set,
  each pair of Nodes with no link given the union of the parents of both, whose tests are
  independent of each other; and his Fisher's C, -2 times the sum of the logs of their
  p-values, chi-square on twice as many degrees of freedom as claims.
- Wikipedia, "Bayesian network", section "d-separation"
  (en.wikipedia.org/wiki/Bayesian_network): what a graph claims about which variables are
  independent given which, and graphs (a chain and a fork) that make the same claims.
- Wikipedia, "Fisher's method" (en.wikipedia.org/wiki/Fisher%27s_method): combining
  independent p-values as -2 times the sum of their logs, chi-square with 2k degrees of
  freedom.
- dagitty, `localTests` documentation (rdrr.io/cran/dagitty/man/localTests.html): the same
  kind of check, deriving each claim a graph makes and testing it against the data, with
  intervals for the statistics.
