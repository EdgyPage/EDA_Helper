# Designed experiments

Type: grilling
Status: resolved
Release: 0.4
Blocked by: -

## Question

How does the Toolbox analyse data from a designed experiment or an A/B test, where the person randomized? Settle whether it is a fifth Workflow, the designs it reads (two-group tests, factorial and fractional factorial designs, blocks), the models (ANOVA and regression on the factors, interactions, main effects plots), the checks (randomization balance, sample ratio mismatch), and how its claims differ from effects' "if the drawn graph is right".

## Answer

Resolved 2026-12-05 by grilling (round 6, `.scratch/eda-helper-v0.2/round-6.md`, Q8 to Q12): the user answered "all as you said", so every recommendation is the decision.

### Q8 - Where it lives

A fifth Workflow, `experiment`, built from explore's and effects' functions, as `describe` was
made: no public name added, and nothing written twice. Its Objective names the randomized factor
columns and the response Targets, and needs at least one declared hypothesis. The glossary gains
"experiment" (Workflow) and "Factor" (a column the person assigned at random).

### Q9 - The Split in an experiment run

No Split: every row answers the declared hypotheses, once. The randomization and the hypotheses
written beforehand do the Split's job, and the usual three parts would throw away 80% of the
rows. Everything not declared (other interactions, Segments, covariates) is marked exploratory.
The glossary's Split entry gains "except in an experiment run".

### Q10 - The designs it reads, and the models

**Read:**
- A/B and A/B/n;
- full factorials, 2-level and general;
- 2-level fractional factorials, with the aliased terms found from the model matrix's rank and
  named ("A x B is aliased with C x D: read as one");
- randomized blocks, the block as a fixed term.

**Out**, with reasons: split-plot and repeated measures (mixed models past a Green Belt's
reading), response surfaces, mixtures, Taguchi designs, sequential or peeking tests, and making a
design (the person designs in their usual tool; the Toolbox analyses).

**Models:**
- a number response gets OLS on the factors coded -1/+1, a Type II ANOVA table (`two_way_anova`
  generalized through `statsmodels.stats.anova_lm`), and two-way interactions by default, with
  three-way only when named;
- a yes/no response gets a Logit, with differences in percentage points.

**Graphs** (new Graph menu kinds): the main effects plot, the interaction plot, a Pareto of
standardized effects, and, for an unreplicated design, a half-normal plot with Lenth's PSE. Each
effect is shown in the response's units with its 95% interval.

### Q11 - The checks

Each one warns, never stops the run:
- **Sample ratio mismatch:** the planned shares are stated in the Objective (default equal). A
  chi-square goodness-of-fit test warns at p under 0.001, the usual SRM convention, and the
  section reads "the groups' sizes differ from the plan more than chance allows: check how rows
  were assigned before reading any effect".
- **Balance:** the standardized mean difference of each pre-assignment column the person names,
  reusing the Split's function, with a warning past 0.1.
- **Cell counts:** for each factor combination, with empty cells named.
- **Unit of randomization:** where it differs from the row (stores assigned, orders measured),
  standard errors are clustered by it.
- **Residuals:** a Q-Q plot and residuals against fitted values.

### Q12 - How its claims differ from effects'

A claim about a Factor opens with a second permitted clause: "Since <factor> was assigned at
random, setting it to high rather than low changed late_rate by -2.1 points (-3.0 to -1.2)."
`wording.py` allows causal words inside that clause only, and only for a Factor; anything about a
column that wasn't randomized stays an association. Where a compliance column shows rows didn't
get their assignment, the claim is the effect of being assigned (intent to treat), and it says
so. Holm's adjustment runs across the declared hypotheses, as in explore.
