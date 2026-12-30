# Lenth's pseudo standard error

Level: Beyond
Kind: Method
Runs as: `designs.lenth_pse`
Source checked: yes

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

Whether an effect inside the margin is absent. With few effects the PSE itself is unsure and the
margin wide: at 95%, the margin is 3.8 times the PSE with 7 effects and 2.6 times it with 15. The
margin also tends to be a little too wide, so a real effect just inside it can be missed.

## Going further

Take the absolute effects. A first estimate of the noise, s0, is 1.5 times their median. Leave out
the effects larger than 2.5 times s0, which are likely real; the PSE is 1.5 times the median of
the rest. The margin is the PSE times the 97.5th percentile of a t distribution with a third as
many degrees of freedom as there are effects. Normal noise has a median
absolute size of about 0.67 of its standard deviation, so 1.5 times that median is close to the
standard deviation itself.

## Sources

- Grömping, U. (2015), "Augmented Half Normal Effects Plots in the Presence of a Few Error Degrees
  of Freedom", Quality and Reliability Engineering International 31(7), 1185-1196. Freely readable
  at prof.bht-berlin.de/fileadmin/prof/groemp/downloads/Groemping2015_QREI_AcceptedManuscript.pdf,
  section 2.3. Lenth's (1989) first estimate, PSE and margin with their constants, a third as many
  degrees of freedom as effects, the need for few real effects, and that the margin tends to be too
  wide.
- Xampeny, R., Grima, P. and Tort-Martorell, X. (2018), a comparison of Lenth's method
  with using negligible interactions, Communications in Statistics - Simulation and Computation
  47(5), 1343-1352, doi:10.1080/03610918.2017.1311917. Freely readable at
  www.stat.purdue.edu/~xbw/courses/stat514/notes/lenth-method.pdf. Why the constant is 1.5, and the
  same formulas.
