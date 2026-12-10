# The half-normal plot of effects

Level: Black Belt
Kind: Method
Runs as: `charts_experiment.half_normal_chart`
Source checked: no

## What it is

A graph of an unreplicated factorial design's effects (each combination of levels run once),
each effect's size against where it would fall if every effect were noise. Effects that are
noise lie along a straight line from the origin; an effect that stands out sits above it, past
Lenth's margin.

## When the Toolbox runs or proposes it

experiment draws it for an unreplicated design whose Factors all have two levels, with a
number Target. It refuses a replicated design, a yes/no Target or a Factor of more levels, and
says to read the Pareto of standardized effects instead.

## What it assumes, and how the Toolbox checks

- **Most effects are noise.** Lenth's method estimates the noise from the small effects (the
  lenth-pse entry), so it needs most effects to be small. Where many effects are real, the
  noise is overstated and fewer stand out.
- **Many effects at once.** Every effect is held to the margin at once, so with many effects
  one may pass it by chance. The graph says so beside the margin.
- **A Target in percent.** An effect is a difference of two of the Target's values, so for a
  Target in percent it is in percentage points.

## Its effect size, and how to read it

Each effect's size, in the Target's units, is in the data table, with Lenth's pseudo standard
error and margin in the method line. Read the named effects above the margin first: "Only
temperature stands out: its effect is 4.1 percentage points, past Lenth's margin of 2.3."

## What it can't tell you

Which way an effect runs: the plot shows sizes, so read the sign from the data table. Nor that
an effect below the margin is 0: it wasn't shown to stand out.

## Going further

The k-th smallest of m effects is placed at the half-normal quantile of (k less one half)
over m. The line noise lies along has slope Lenth's PSE, and the margin is the PSE times a t
value on m over 3 degrees of freedom.

## Sources

- Daniel, C. (1959), "Use of Half-Normal Plots in Interpreting Factorial Two-Level
  Experiments", Technometrics 1(4), pages 311 to 341: the half-normal plot of effects.
- Lenth, R. V. (1989), "Quick and Easy Analysis of Unreplicated Factorials", Technometrics
  31(4), pages 469 to 473: the pseudo standard error and its margin.
