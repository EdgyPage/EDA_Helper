# The FAST interaction screen

Level: Beyond
Kind: Method
Runs as: `interactions.screen_of`
Source checked: yes

## What it is

FAST looks for pairs of Predictors that may relate to the Target differently when they
work together. For example, larger orders may take more time to pack at one site than
at another. The screen first estimates how each Predictor relates to the Target on its
own. It subtracts those estimates, then looks for a pattern in the misses left over for
each pair.

## When the Toolbox runs or proposes it

FAST ranks pairs for later testing on Validation in Explore. It reads up to 200,000
Training rows with a Target after the Split's exclusions and scores every pair in the
screen. Every pair can be ranked, even if neither Predictor relates to the Target on its
own. The highest-ranked candidates then go on to Validation, up to a limit. The candidate
table also names pairs found in fitted trees, such as a branch that splits on order size and
later on site. A pair can appear in several sources that use the same rows or trees, so the
sources describe how it was found.

## What it assumes, and how the Toolbox checks

- **The bins must give a useful view of each Predictor.** Number bins usually hold similar
  numbers of rows. Tied values stay together. The screen keeps up to 15 category levels
  separately and pools the less common levels. Missing Predictor values get their own bin.
  When both pooled levels and missing values need bins, 14 individual levels fit under
  the 16-bin limit.
- **The first fit accounts for the main patterns.** The screen updates each Predictor's bin
  means in turn while holding the other Predictors' current means steady. It makes four
  passes. For a yes/no Target, it keeps the fitted chance between zero and one and subtracts
  it from the row's zero or one.

## Its effect size, and how to read it

FAST tries one cut on each Predictor's bins, making four groups. Its score is the largest
drop in the sum of squared misses when the four groups get their own mean instead of
sharing one. Candidates with a FAST score rank first, by score. A score of 0 means that no
cut lowered the misses. Such a pair is still ranked, after those with a higher score.
Tree or rule weight breaks ties and orders candidates that have no FAST score. Only the
highest-ranked candidates within the limit go on to Validation: 10 by default, set by the Run
file's `suite.interactions`. The later fit estimates the interaction, and Validation measures
whether adding it improves predictions.

## What it can't tell you

- A high Training score can come from chance, or from a pattern the first fit left behind.
- A pattern that needs finer bins or more than one cut on either Predictor may rank low.
  For a category, a cut splits the bins in their stored order, so some groups of levels
  may never be tried.

## Going further

The screen counts rows and sums misses in a grid of at most 16 by 16 for one pair at a
time. Cumulative totals give the count and sum on each side of every possible cut. Those
totals give the drop in squared misses without rereading the rows for each cut.

## Sources

- Lou, Y., Caruana, R., Gehrke, J., and Hooker, G. (2013). Accurate intelligible models with
  pairwise interactions. Proceedings of KDD, 623–631. DOI 10.1145/2487575.2487579.
  Section 4.1 gives the four-group fit, cumulative tables, and size of the computation.
