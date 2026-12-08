# Weak heredity for interactions

Level: Black Belt
Kind: Method
Runs as: `interactions.screen_of`
Source checked: yes

## What it is

Weak heredity lets a pair go forward for interaction testing when at least one of its
Predictors has a main effect. The main effect describes how a Predictor relates to the
Target before adding that pair's interaction to the model.

For example, the number of items in an order may relate to packing time across all sites.
That main effect makes the number of items and site eligible as a pair even when the
sites' own main effects are uncertain.

## When the Toolbox runs or proposes it

Weak heredity filters which pairs from the FAST screen can go forward in Explore. A
Predictor passes when at least one of its main-effect intervals is entirely above or
below zero. A pair whose two Predictors both miss the check stays in the screen table
with an empty rank, even if its FAST score is high. The check limits later testing to
pairs with some evidence about at least one Predictor on its own.

## What it assumes, and how the Toolbox checks

- **The main-effect intervals reflect the model used to estimate them.** A wide interval
  can leave a Predictor without a qualifying main effect.
- **Zero must be outside the interval.** An interval that touches zero leaves the direction
  of the effect uncertain for this screen.

## Its effect size, and how to read it

The check uses the main-effect interval already estimated for each Predictor. It supplies
no size for the interaction. A qualifying pair can move forward to a separate Validation
test, where the Toolbox measures its gain.

## What it can't tell you

A pair can matter together even when both main effects are close to zero across the whole
sample. Weak heredity can put such a pair below the eligibility threshold.

## Going further

Strong heredity requires a main effect for both Predictors. Weak heredity requires one, so
it leaves more pairs open for testing.

## Sources

- Bien, J., Taylor, J., and Tibshirani, R. (2013). A lasso for hierarchical interactions.
  Annals of Statistics, 41(3), 1111–1141. DOI 10.1214/13-AOS1096. Section 1 defines
  weak and strong hierarchy.
