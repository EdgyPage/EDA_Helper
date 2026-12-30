# Factorial designs

Level: Black Belt
Kind: Method
Runs as: `designs.design_of`, `designs.effects_of`
Source checked: yes

## What it is

An experiment that sets one or more Factors on purpose and measures a Target, such as yield
at two temperatures and two pressures. With one Factor of two groups it is an A/B design, and of
more groups an A/B/n design. With several Factors and every combination of their levels run, it
is a full factorial: 2-level when each Factor has two levels, general when any has more. When
only a balanced half, quarter or smaller share of the combinations of 2-level Factors is run,
it is a fractional factorial. The Toolbox reads which design the rows hold, then measures how
much each Factor moves the Target, and each pair of Factors' interaction: whether one Factor's
effect changes with the other's setting.

## When the Toolbox runs or proposes it

When an experiment's Factors and Target are named. The design is read from the rows: which
combinations were run and how often. A block, such as the day a run was made, is fitted as a
fixed term, so the day-to-day spread is taken out of the comparison. Every two-way interaction
is fitted; a three-way interaction only when it is named. These designs aren't read:
split-plot, repeated measures, curved-surface (searching for the best setting), mixture and
Taguchi designs, sequential tests
that stop early, and choosing the runs of a new design.

## What it assumes, and how the Toolbox checks

- **Rows assigned at random**: a sample ratio check tests the groups' sizes against the planned
  shares, and a balance check compares the groups on columns measured before treatment. Either
  failing is a warning.
- **Independent rows**: where whole units (stores, customers) were assigned rather than rows,
  name the unit, and the standard errors are clustered by it, which widens the intervals to
  match.
- **Every cell run**: a combination of levels with no rows is named in a warning.
- **Factors that move apart**: the run stops before any fit where the rows can't tell the Factors'
  levels apart. That is so of centre points, runs with every Factor midway at once, and of a
  central composite design. The message says which runs to leave out. The rest can be read, but
  don't show whether the Target curves between the levels.
- **The Target's leftover spread** about alike in every cell and close to a normal
  distribution: the fitted values and residuals are kept so the residual checks can read them.
- **Rows got their assignment**: when a column says some didn't, each effect is of being
  assigned (intent to treat), which the result says.

## Its effect size, and how to read it

Each 2-level Factor is coded -1 for its first level and +1 for its second, so its effect is the
second level's mean less the first's, in the Target's units, with its 95% interval. A Factor of more
levels is read level by level against its first. "Yield is 4.1 higher at 180 degrees than at 150
(95% interval 3.6 to 4.6, n = 64)." Where every other Factor has two levels, the effect is read
midway between them. Where another Factor has more than two, the effect is the one at that Factor's
first level, not a mean over its levels: the result names it, as in "with channel at phone". Whether
the effect differs by channel is in the interactions. An interaction's effect is half of how much
one Factor's effect changes between the other's two levels: a Factor whose effect is 4 at one level
of the other and 6 at the other has an interaction of 1. Some books give the whole change, 2, so
check which one a figure from elsewhere uses. For a yes/no Target the effect is in
percentage points: "Conversion is 3.0 points higher with the new page (95% interval 2.4 to 3.6, n =
40,000)." The ANOVA table beside it tests each term.

## What it can't tell you

How the Target behaves between or beyond the levels tried. In a fractional factorial, which
of two aliased terms made an effect. An effect read when the sample ratio or balance check
failed may come from how rows were assigned, not from the Factor.

## Going further

A number Target is fitted by least squares on the coded Factors, and each term is tested by
a Type II ANOVA (statsmodels' `anova_lm`): each term's sum of squares is the drop in the
leftover sum of squares when it is added to a model holding every other term except the
interactions it is part of. In a balanced design with -1/+1 coding the terms are uncorrelated, so each effect is
twice its coefficient and is the same whichever other terms are fitted. A yes/no Target is
fitted by a Logit; each effect is the chance at the Factor's high setting less at its low one,
at the design's centre, with its interval by the delta method (the Logit's interval carried
over to the chance through the curve's slope there).

## Sources

- NIST/SEMATECH e-Handbook of Statistical Methods, 5.3.3.3.1 Two-level full factorial designs,
  www.itl.nist.gov/div898/handbook/pri/section3/pri3331.htm. The -1/+1 coding, and that it leaves
  the estimates uncorrelated.
- NIST/SEMATECH e-Handbook, 5.3.3.4 Fractional factorial designs,
  www.itl.nist.gov/div898/handbook/pri/section3/pri334.htm. Running a balanced half or quarter of
  the combinations.
- NIST/SEMATECH e-Handbook, 5.3.3.2 Randomized block designs,
  www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm. A block takes a nuisance condition's
  spread out of the comparison.
- NIST/SEMATECH e-Handbook, 5.5.9.4 Interaction effects matrix plot,
  www.itl.nist.gov/div898/handbook/pri/section5/pri594.htm. An effect, an interaction's too, as the
  mean at +1 less the mean at -1, and as twice its coefficient.
- statsmodels' code of `anova_lm`, version 0.15.0,
  raw.githubusercontent.com/statsmodels/statsmodels/v0.15.0/statsmodels/stats/anova.py. Type II:
  each term tested after every other term except the interactions that contain it.
- Cameron, A. C. and Miller, D. L. (2015), "A Practitioner's Guide to Cluster-Robust Inference",
  Journal of Human Resources 50(2), 317-372. Freely readable at
  cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf. Clustering the standard
  errors where rows of one unit move together, since plain ones are then too small.
- Wikipedia, "Delta method", en.wikipedia.org/wiki/Delta_method. Carrying an estimate's spread
  through a curve by its slope.
