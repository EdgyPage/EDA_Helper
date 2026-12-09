# Aliasing

Level: Black Belt
Kind: Method
Runs as: `designs.design_of`
Source checked: no

## What it is

In a fractional factorial design, which runs only some of the combinations of its Factors'
levels, some terms can't be told apart: across the runs made, their columns of -1s and +1s are
the same, or one is the other's opposite. Such terms are aliased, and the design measures them
only together. In a half fraction of four Factors (temperature, pressure, speed and catalyst,
with catalyst set to the product of the other three), the temperature-by-pressure interaction
is aliased with the speed-by-catalyst one.

## When the Toolbox runs or proposes it

Whenever it reads a design of 2-level Factors. Each Factor and pair of Factors is a column over
the combinations run; a column that adds nothing to the rank of the columns before it is
aliased, and the Toolbox names the term it repeats: "temperature x pressure is aliased with
speed x catalyst: the design ran no combination that tells them apart, so their effects are
read as one". Of each aliased pair only the first is fitted, in the order main effects, then pairs in the
order the Factors were named.

## What it assumes, and how the Toolbox checks

That the runs are the ones the design planned. A fraction missing one of its runs no longer
reads as a fraction: its missing combinations are named as empty cells instead.

## Its effect size, and how to read it

An aliased pair has one effect between them, shown under the first term's name. "Temperature x
pressure: 2.0 (95% interval 1.5 to 2.5)" in a design where it is aliased with speed x catalyst
means the two interactions together add 2.0; it doesn't say which.

## What it can't tell you

Which of the aliased terms is at work. Knowledge of the process may say one is unlikely; a
second fraction that separates them (a fold-over) can settle it with data.

## Going further

A regular fraction is defined by its generators, such as catalyst = temperature x pressure x
speed, which give the defining relation I = temperature x pressure x speed x catalyst.
Multiplying any term by it gives the term it is aliased with. The design's resolution is the
length of the shortest word in the relation: at resolution IV, as here, main effects are aliased
only with three-way interactions, and two-way interactions with each other. The Toolbox finds
the aliasing from the model matrix's rank rather than from generators, so it reads any fraction
the rows hold.

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 5.3.3.4 Fractional factorial designs,
  www.itl.nist.gov/div898/handbook/pri/section3/pri334.htm. Aliasing (confounding), the defining
  relation and resolution.
- Box, G. E. P., Hunter, J. S. and Hunter, W. G., Statistics for Experimenters. Fractional
  factorials, their alias structure and fold-overs.
