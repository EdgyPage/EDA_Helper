# Dimensionality reduction for tabular models

Type: research
Status: open
Blocked by: -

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
