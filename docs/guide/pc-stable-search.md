# The search for a graph in the data (tiered PC-stable)

Level: Beyond
Kind: Method
Runs as: `graph_data.graph_search`
Source checked: yes

## What it is

A search that proposes a Causal graph from the data alone, to set beside the graphs you draw.
It starts with every pair of columns linked, then removes each link the data doesn't need: a
pair whose strength falls below the threshold once some set of other columns is held steady.
What stays is the data's own graph of which columns stay related to which, read at Node level.

## When the Toolbox runs or proposes it

effects runs it on every run, within a time limit (10 minutes unless the Run file sets
another). It searches the Training part and measures each link it keeps again on the
Validation part. Its result is a Proposal: a new version of the Causal graph, which your
Decision accepts, changes or rejects. Accepted, it joins the run's list of graphs beside the
drawn ones, compared side by side, never merged with them.

## What it assumes, and how the Toolbox checks

- **Time order.** The Nodes are drawn in time order, so a link between two Nodes can only run
  from the earlier, and a set held steady never holds a column of a later Node than the pair
  (the Nodes are tiers). Links inside one Node have no time order: they are shown undirected,
  as information, and never proposed.
- **Rounds.** Sets of 0 columns are tried first, then 1, up to 4. Each round tries only the
  links the round before left, and builds each pair's sets from the columns still linked to it
  as the round starts (PC-stable), so the order the pairs are tried in changes nothing.
- **A threshold, not a p-value.** A link is kept while its weakest strength over every set
  tried is at least 0.02 (or twice the noise floor, where that is higher). At this many rows a
  p-value rule would keep almost everything.
- **Time.** Before each round the search counts the tests it needs and times one of them, to
  estimate how long the round will take; it stops if the round would pass the time limit,
  saying how far it got. A round it starts runs to its end. If even the first round would, it
  doesn't run: each drawn link is tested instead, given the other Nodes drawn as pointing into
  the Node it points into.
- **Units and days.** Tests with a Node that has no Unit key run on one row per day, the
  calendar held steady; tests with a later Node read only the Units that reached it, and say
  so.

## Its effect size, and how to read it

Each link carries its strength: the smallest partial correlation it showed over every set
tried, with the set that gave it, and the same test again on the Validation part. A Node link
is shown by the strongest of the column links between its two Nodes. For example: "Pick → Pack:
Pick comes first, and pick_time and pack_weight stay related given every set tried. The weakest
was strength 0.210 (95% interval 0.204 to 0.216) given order_size, on 120,000 Units of the
Training part; measured again, strength 0.205 (95% interval 0.195 to 0.215), on 40,000 Units of
the Validation part. Pick may affect Pack, or something unmeasured may affect both."

Each drawn link the search removed is listed, by the column pair that came nearest to being
kept: "Ship → Deliver is not supported by the data: strength 0.006 (95% interval 0.000 to
0.012) given ship_carrier, below the threshold 0.02, on 120,000 Units of the Training part."

## What it can't tell you

- **Not which one affects the other.** A link from an earlier Node to a later one means the
  earlier may affect the later, or something unmeasured affects both, and the data can't
  rule the second out.
- **Not "no relationship".** A removed link was below the threshold given one set, by this
  test; a real but weak relationship is missed by design.
- **Not the last word on a kept link.** A link is kept only for the sets tried: a set the search
  doesn't try (more than 4 columns, or one holding a later Node's columns) might still remove
  it. Where the search stopped early, kept links weren't tried against larger sets at all.
- **No guarantee from the row count.** No finite amount of data can be guaranteed to bring
  the search near its large-sample promise (Robins and others, 2003).
- **Not an honest interval for effects found under it.** Effects estimated on the same rows
  that chose the graph look more precise than they are, so effects under an accepted searched
  graph read only the Confirmation part.

## Going further

The PC algorithm (Spirtes, Glymour and Scheines) learns which pairs are
linked by removing a link as soon as some set of the pair's other neighbours makes them
independent. Its order-independent version, PC-stable, fixes each round's neighbours before
the round starts. Tiers add what the time order knows: if two columns are unlinked and the
later doesn't affect the earlier, what affects the earlier separates them, and what affects
the earlier never sits in a later tier, so sets from later tiers are never needed. Its tests here are the partial
correlation with binned adjustment, all read off one table of sums: in the measurements the
Toolbox was designed on, 30 columns took about 14 seconds for the table at 800,000 rows and
under half a second for the search.

The search can't tell apart graphs that imply the same independences, which is why links
inside a Node, with no time order, stay undirected; between Nodes, the tiers set every
direction.

## Sources

- Colombo, D., & Maathuis, M. H. (2014). Order-independent constraint-based causal structure
  learning. Journal of Machine Learning Research, 15, 3921-3962. Freely readable at
  jmlr.org/papers/v15/colombo14a.html and arxiv.org/abs/1211.3295. PC-stable: each round's
  neighbour sets stored before the round, so a link removed in it doesn't change which tests
  the other pairs get, and the result doesn't depend on the order of the columns (section 4.1,
  Theorem 3).
- Kalisch, M., & Bühlmann, P. (2007). Estimating high-dimensional directed acyclic graphs with
  the PC-algorithm. Journal of Machine Learning Research, 8, 613-636. Freely readable at
  jmlr.org/papers/v8/kalisch07a.html. The PC algorithm's skeleton step, its cost (section
  4.5), and the floor its results assume every partial correlation that isn't zero stays
  above (assumption A4).
- Andrews, B., Spirtes, P., & Cooper, G. F. (2020). On the completeness of causal discovery in
  the presence of latent confounding with tiered background knowledge. AISTATS, PMLR 108,
  4002-4011. Freely readable at proceedings.mlr.press/v108/andrews20a.html. Tiers as
  background knowledge a search can use.
- Wikipedia, "Bayesian network" (en.wikipedia.org/wiki/Bayesian_network): graphs that imply
  the same independences (a chain and a fork) can't be told apart from data.
- Robins, J. M., Scheines, R., Spirtes, P., & Wasserman, L. (2003). Uniform consistency in
  causal inference. Biometrika, 90(3), 491-515. Its abstract freely readable at
  www.stat.cmu.edu/tr/tr725/tr725.html: such searches are consistent only pointwise, so no
  finite sample size can be guaranteed to come near their large-sample results.
