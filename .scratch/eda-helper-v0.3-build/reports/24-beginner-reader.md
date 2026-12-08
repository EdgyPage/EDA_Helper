# Beginner-reader report for dimensionality reduction

I read the reduction entry-point docstrings first, then the five new Statistics guide entries
and the refusal messages. I checked the cluster-mean wording against the recorded decision
in `6b9aef8`. This ticket supplies the fitting functions and Guide text. The Explore wiring
is still pending, so this reading covers source text and direct-call messages. I made no edits
or test runs.

## Wording I would fix

1. **The Guide reads as though I can already see a reduction in Explore.**
   The cluster means entry says “Explore’s guided search can try cluster means for any model.”
   The other entries make parallel statements. I expected to find one of these variants in a
   current Workflow example or Report. I was stuck until I checked the callers. Phrase these
   passages as rules for the upcoming guided search, or publish the present-tense wording when
   Explore starts using the functions. [Cluster means](../../../docs/guide/cluster-means.md)
2. **A group with two numbers and one category takes a reread.** The Guide says that groups
   with two or more number Predictors become means and then says groups containing a category
   keep their columns. The docstring uses the first wording without the second rule. I initially
   thought a group of temperature, pressure and site might average temperature and pressure and
   carry site through. Say “groups of two or more Predictors, all numeric.” A worked example can
   show all three original columns coming through together, and a separate all-numeric pair
   becoming `mean(temperature, pressure)`. The Guide’s current second sentence reflects the
   decision. [Cluster means](../../../docs/guide/cluster-means.md),
   [Reduction](../../../eda_helper/reduction.py)
3. **A nominal level sounds like a number that can rise.** The PLS entry introduces “each
   standardized number or weighted category level” and follows with “A positive weight adds to
   the score as its Predictor value rises.” I expected to see what a positive weight means for
   a site or route. A reread left me guessing. Explain the numeric contribution using the
   standardized value and the category contribution using the row’s weighted level indicators.
   [PLS](../../../docs/guide/partial-least-squares.md)
4. **“Validation scores” has two readings.** The LDA entry says “Validation scores show
   whether the separation helps on new rows.” After two paragraphs about projection scores, I
   read this as inspecting the new coordinates. A reread resolved it through the earlier
   plain-fit comparison. Say to compare the model’s predictive performance on Validation with
   the plain fit. [LDA projection](../../../docs/guide/lda-projection.md)
5. **The width refusal leaves me guessing what to reduce.** The message says “too much space
   for the expanded Predictor terms or Target classes” and “Use fewer Predictors or levels.”
   I paused over whether this meant disk space, then had to look at the FAMD entry to learn that
   each observed Predictor level adds an expanded term. Say “fit memory” and specify “Predictor
   category levels” so the recovery is clear even when class centers contribute to the estimate.
   The PCA, FAMD, PLS and LDA Guide entries already give a recovery path.
   [Reduction](../../../eda_helper/reduction.py), [FAMD](../../../docs/guide/famd.md)

## Optional clarity improvements

- **Why a Unit stays together.** PLS gave me a usable customer example. LDA made me look up
  Unit in the glossary. That took a moment. Briefly repeat the example and the reason in both
  entries. The fit scoring one customer’s Training rows learned its directions from other
  customers and left that customer’s Target values out.
  [PLS](../../../docs/guide/partial-least-squares.md),
  [LDA projection](../../../docs/guide/lda-projection.md), [Glossary](../../../CONTEXT.md)
- **Which category dtype to supply.** I paused over what to do with a `string` column that I
  think of as categorical. In the dtype refusal or direct-call docstring, show
  `astype("category")` for a column that represents categories. The existing text correctly
  distinguishes PCA’s numeric input and the methods accepting pandas categories.
  [Reduction](../../../eda_helper/reduction.py)
- **What the VIF gate measures.** The cluster means and PCA entries expand VIF and give its
  cutoff. I paused over what over 10 means for my Predictors. A short description of VIF as a
  measure of overlap with other Predictors would let me continue without searching.
  [Cluster means](../../../docs/guide/cluster-means.md),
  [PCA](../../../docs/guide/principal-component-analysis.md)
- **What can be read from a plain model.** I had to guess what estimate would be available for
  a tree or k-nearest neighbours. Qualify this advice to models that report individual
  Predictor estimates. [Cluster means](../../../docs/guide/cluster-means.md)

## Claims and costliest stops

The present-tense guided-search claims lead ahead of the current Workflow. The PLS loading and
LDA Validation phrases can imply more than those numbers show. The five entries’ causal limits
otherwise read clearly. The PCA 92% example makes the retained-variance rule easy to apply,
and the FAMD example makes the category weighting calculable.

My costliest stops were finding the variants in Explore, working out the fate of a group
with two numeric Predictors and a category, and recovering from the fit-memory refusal.
