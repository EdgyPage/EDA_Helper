# Naive Bayes

Level: Black Belt
Kind: Method
Runs as: `suite_models: naive_bayes`
Source checked: yes

## What it is

A model of a Target of classes (yes/no, or categories) that learns, for each class, how each
Predictor spreads among its rows, as a bell curve, and then gives a row each class's chance by
Bayes' rule. It is called naive because it reads the Predictors as unrelated to each other within
a class, which business Predictors rarely are. It ranks rows by class fairly well; its chances
themselves are often too close to 0 and 1.

## When the Toolbox runs or proposes it

explore runs it only when the Run file's suite names it (`"add": ["naive_bayes"]`), for a yes/no,
category or ordered-category Target, beside the always-run models, never in place of one. It reads
every complete row of the Training part up to 100,000 rows at a time, so it needs no sample. A
category Predictor is read as one 0/1 column for each level after the first.

## What it assumes, and how the Toolbox checks

- Predictors unrelated within each class: not checked, and seldom true. Its calibration curve on
  the Validation part shows how far its chances stray.
- Each Predictor a bell curve within each class: a 0/1 column is not, which is one reason its
  chances stray.
- Rows independent of each other; the scores' intervals resample whole Units.

## Its effect size, and how to read it

No coefficients. Read its Validation scores beside the explanatory model's and gradient
boosting's: its AUC (how well it ranks yes rows above no rows), its calibration curve (whether a
20% chance comes true about 20% of the time) and its skill against the baseline.

## What it can't tell you

How much a Predictor moves the chance of a class, the others held fixed: the Logit says that. Read
its chances with care even where it ranks rows well.

## Going further

For a row x, the chance of class c is proportional to the class's share times the product, over
the design's columns, of the bell-curve density of that column's value within class c (Gaussian
naive Bayes). Treating the columns as unrelated makes the product easy to learn from running sums,
which is why it can read a million rows a chunk at a time.

## Sources

- Wikipedia, "Naive Bayes classifier", en.wikipedia.org/wiki/Naive_Bayes_classifier: lead and
  "Introduction", the Predictors read as unrelated within a class, an unrealistic assumption,
  and chances often wildly overconfident; "Discussion", it can still pick the right class;
  "Gaussian naive Bayes", each column a bell curve within each class.
- scikit-learn's user guide, "Naive Bayes" (section 1.9),
  scikit-learn.org/stable/modules/naive_bayes.html: the rule, the class's share times the
  product of each column's density (1.9.1, GaussianNB); a decent classifier but a bad
  estimator of chances; and `partial_fit` for rows read a chunk at a time (1.9.6).
