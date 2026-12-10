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

experiment draws it for every factorial design it reads, beside the effects' table.

## What it assumes, and how the Toolbox checks

- **What the bars are divided by.** In an unreplicated design whose Factors all have two
  levels, with a number Target, each effect is divided by Lenth's pseudo standard error, and
  the line is Lenth's margin over it (the lenth-pse entry). That rests on most effects being
  noise. In any other design, each effect is divided by its interval's half-width, so the line
  is at 1 and an effect past it has an interval at the run's confidence level that leaves out 0.
- **Many effects at once.** Every effect is held to the line at once, so with many effects one
  may pass it by chance. The chart says so beside the line.
- **A Target in percent.** An effect is a difference of two of the Target's values, so for a
  Target in percent it is in percentage points.

## Its effect size, and how to read it

A bar's length is its effect's size over its yardstick, with no units; its sign and its size in
the Target's units, with its interval, are in the data table and the tooltip. Each effect's row
names the level subtracted, so its sign can be read: "temperature, less its level hi: 4.1
percentage points (95% interval 2.3 to 5.9)". Read the bars past the line first.

## What it can't tell you

That a bar short of the line is 0: it wasn't shown to stand out. Nor, for two Factors whose
effects the design can't tell apart (aliased), which one the bar belongs to: the Report names
each aliased pair.

## Sources

- Montgomery, D. C., Design and Analysis of Experiments, 8th ed. (2013), chapter 6: the
  Pareto chart of standardized effects in a 2-level factorial design.
- Lenth, R. V. (1989), "Quick and Easy Analysis of Unreplicated Factorials", Technometrics
  31(4), pages 469 to 473: the pseudo standard error the unreplicated case divides by.
