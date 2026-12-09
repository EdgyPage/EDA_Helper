# Lenth's pseudo standard error

Level: Beyond
Kind: Method
Runs as: `designs.lenth_pse`
Source checked: no

## What it is

A way to judge which of an unreplicated factorial design's effects (each combination of
levels run once) stand out from the noise. With no repeated runs there is little or no leftover
spread to measure the noise with, so Lenth's method estimates it from the effects themselves:
most effects in a design are small, so the typical size of the small ones measures the noise.
That estimate is the pseudo standard error (PSE).

## When the Toolbox runs or proposes it

On every unreplicated factorial design whose Factors all have two levels, with a number
Target, beside the effects' intervals.

## What it assumes, and how the Toolbox checks

That only a few effects are real (effect sparsity), so the many small ones are noise. Not
checked: when many effects are real, the PSE is too large and real effects are missed.

## Its effect size, and how to read it

The PSE is in the Target's units, and its margin is the size an effect must pass to stand
out at 95%. "PSE 0.48 and margin 1.5: temperature's effect (10.2) and speed's (6.1) pass it;
the other effects don't." An effect inside the margin isn't shown to be zero.

## What it can't tell you

Whether an effect inside the margin is absent. With few effects (fewer than about eight) the
PSE itself is unsure, and the margin wide.

## Going further

Take the absolute effects. A first estimate of the noise, s0, is 1.5 times their median. Leave out
the effects larger than 2.5 times s0, which are likely real; the PSE is 1.5 times the median of
the rest. The margin is the PSE times the 97.5th percentile of a t distribution with a third as
many degrees of freedom as there are effects. The 1.5 makes the median of normal noise's
absolute sizes into its standard deviation.

## Sources

- Lenth, R. V., Quick and Easy Analysis of Unreplicated Factorials, Technometrics 31 (1989).
  The pseudo standard error, its 1.5 and 2.5 constants, and the margin on a t distribution with
  a third as many degrees of freedom as effects.
- NIST/SEMATECH e-Handbook of Statistical Methods, 5.5.9,
  www.itl.nist.gov/div898/handbook/pri/section5/pri59.htm. Judging an unreplicated design's
  effects.
