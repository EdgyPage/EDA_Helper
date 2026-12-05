# Dimensionality reduction for tabular models

Type: research
Status: resolved
Release: 0.3
Blocked by: -
Findings: branch `research/24-dimensionality-reduction`, file `.scratch/eda-helper-v0.2/research/24-dimensionality-reduction-for-tabular-models.md`

## Question

Which dimensionality reduction techniques make a tabular model better as its input, for which
models and Targets, and at what cost? Survey the suite the user asked for: PCA (and incremental
PCA for a million rows read in chunks), truncated SVD on one-hot columns, factor analysis, ICA,
NMF (non-negative columns only), random projection, multiple correspondence analysis and FAMD
for category and mixed columns (built on numpy's SVD, since no library for them is among the
five), kernel PCA through a Nyström approximation, and the supervised ones, PLS for a number
Target and LDA's projection for a class Target; and say why the non-parametric manifold methods
(t-SNE, UMAP, Isomap, MDS, spectral embedding) can't be a model's input (they can't place new
rows, or cost rows squared, or need a library beyond the five). For each: when it helps a strong
learner against a weak one, how the number of components is chosen (inside Training's folds, on
Validation), its cost and memory at 1,000,000 rows by 40 columns, the leakage traps, what a
model on components can still claim about a named Predictor (through its loadings), and whether
scikit-learn 1.5.2 or numpy can do it. End with a recommended default set, the rest named or in
the overnight sweep. Sources by the user's rule.

Widened the same day, with the user's yes: sparse PCA; variable clustering and feature
agglomeration (the model still speaks in named columns); sufficient dimension reduction (sliced
inverse regression, SAVE); reduced-rank regression and CCA across several Targets; target
encoding inside folds, entity-embedding-style encodings and the hashing trick for category
columns; random trees embedding and random Fourier features; and singular spectrum analysis and
functional PCA for a time series (perhaps the periods Workflow's, not the model search's). Out,
with reasons: autoencoders, LLE and Laplacian eigenmaps.

## Answer

Resolved 2026-12-04 by research (commit `926fa91` on `research/24-dimensionality-reduction`, with
the widened scope; never merged). No large study tests reduction before each kind of model on
tabular data, so the verdicts rest on narrower evidence and some algebra, marked so in the file.
Recommended defaults, each kept only where it beats the plain fit on Validation:

- **Cluster means:** where a VIF is over 10, each collinear group becomes the mean of its
  standardized members, so names survive; the only default for the trees.
- **PCA, or FAMD for mixed columns, at 90% of variance:** always tried for kNN, naive Bayes, the
  linear SVM, LDA and QDA; for the GLMs only at a VIF over 10 or past about 100 terms (a judgement
  for ticket 23).
- **A supervised projection, cross-fitted in Unit-grouped folds:** PLS for a number or count
  Target, LDA's projection for three classes or more.
- **Target encoding in the Toolbox's own Unit-grouped folds** (scikit-learn's `TargetEncoder`
  cross-fits without Unit groups): categories of over about 10 levels, for kNN, the linear SVM and
  naive Bayes.

The rest are named, in the overnight sweep, or out. Singular spectrum analysis and functional PCA
belong to the periods Workflow, not the model search. What surprised: rotating the data takes away
the trees' lead (Grinsztajn and others, 2022); random projection needs 11,841 dimensions at a
million rows; nearly every linear technique can be built from the cross-product pass
`collinearity.py` already makes; Isomap and LLE can place new rows, and it is their cost that
rules them out.
