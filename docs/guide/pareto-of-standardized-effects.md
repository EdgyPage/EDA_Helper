# The Pareto of standardized effects

Level: Green Belt
Kind: Method
Runs as: `charts_experiment.effects_pareto_chart`
Source checked: no

## What it is

A bar chart of a designed experiment's effects, largest first, each standardized so effects
measured on one scale can be compared, with a vertical line an effect must pass to stand out
from the noise. It answers: which of the Factors and their interactions matter most?

## When the Toolbox runs or proposes it

experiment's Report draws it on its Hypothesis tests page, one for each Target named by a
declared hypothesis (a claim written into an Objective before the run), so a declared term's
size is read against every other term's. A Target no hypothesis names has no Pareto: its
effects are in the effects table on the Report's Effect estimation page.

## What it assumes, and how the Toolbox checks

- **What the bars are divided by.** In an unreplicated design whose Factors all have two
  levels, with a number Target, each effect is divided by Lenth's pseudo standard error, and
  the line is Lenth's margin over it (the lenth-pse entry). That rests on most effects being
  noise. In any other design, each effect is divided by its interval's half-width, so the line
  is at 1 and an effect past it has an interval at the run's confidence level that leaves out 0.
- **Many effects at once.** Every effect is held to the line at once, and the line isn't
  adjusted for how many there are, so with many effects one may pass it by chance. In the
  unreplicated case the "Method:" line under the graph says so. In any other design, a bar
  passes the line when that effect's own interval leaves out 0, with no adjustment for the
  other effects. Its p-value is adjusted for the many tests made (see the entries Holm's
  adjustment and The Benjamini-Hochberg adjustment): the page gives a declared term's (one
  declared hypothesis alone is left as it is), and the Test ledger gives every other term's.
  Read a bar just past the line beside its adjusted p-value.
- **A Target in percent.** An effect is a difference of two of the Target's values, so for a
  Target in percent it is in percentage points.

## Its effect size, and how to read it

A bar's length is its effect's size over its yardstick, with no units; its sign and its size in
the Target's units, with its interval, are in the data table and the tooltip: "temperature,
effect 4.017 (3.84 to 4.193); size of standardized effect: 22.78", where the bracket is the
effect's interval at the run's confidence level. A Factor's levels are taken in sorted order,
and a 2-level Factor's effect is its second level less its first: for levels "hi" and "lo" the
effect is "lo" less "hi", so a positive one means the Target is higher at "lo". A Factor of
more than two levels has a bar for each of its other levels, each the difference from its first
level, named "supplier: y less x", so its sign can be read. Read the bars past the line first.

## What it can't tell you

That a bar short of the line is 0: it wasn't shown to stand out. Nor, for two Factors whose
effects the design can't tell apart (aliased), which one the bar belongs to: the Report names
each aliased pair.

## Sources

- Montgomery, D. C., Design and Analysis of Experiments, 8th ed. (2013), chapter 6: the
  Pareto chart of standardized effects in a 2-level factorial design.
- Lenth, R. V. (1989), "Quick and Easy Analysis of Unreplicated Factorials", Technometrics
  31(4), pages 469 to 473: the pseudo standard error the unreplicated case divides by.
