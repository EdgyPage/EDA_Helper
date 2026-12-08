# SMOTE and SMOTE-NC

Level: Black Belt
Kind: Method
Runs as: `augmentation.training_fit_of`
Source checked: yes

## What it is

SMOTE adds Training rows to a class by picking a row and one of its nearest neighbours from
the same class. Each numeric value on the new row falls at the same fraction of the way
between the two originals. SMOTE-NC also handles category Predictors. It accounts for category
mismatches when finding neighbours and chooses each new category by a vote among neighbours.

## When the Toolbox runs or proposes it

The Toolbox can try SMOTE or SMOTE-NC when named in the Run file or when the search budget
allows it, for the shallow tree, naive Bayes, kNN and linear SVM with a yes/no or category
Target. Random oversampling is another option. It adds copies of existing Training rows.

## What it assumes, and how the Toolbox checks

Each class being enlarged needs enough Training rows for the chosen number of neighbours.
The oversampling ratio gives the target row count for an enlarged class as a fraction of
the largest class's row count.
Nearby rows should be reasonable ends of a line for making a new row. The search looks for
an improvement on the real Validation rows. During cross-validation, each fit builds its
own extra rows after keeping out the Units it will score.

## Its effect size, and how to read it

Compare the candidate's Validation scores with the plain fit, including the calibration
check. Every inserted row is marked. Real Training rows and added rows contribute to the
fit, and every reported n, test and interval counts real rows.

## What it can't tell you

Whether the added rows could have occurred in the process. They are made from parts of known
Training rows, so they may describe a combination the process rarely produces.

## Going further

SMOTE uses distances between scaled numeric Predictors. For SMOTE-NC, a category mismatch
adds a distance based on the median spread of the scaled numeric Predictors in that class.
When fitting with stratum weights, a copy carries its original row's weight. An interpolated
row carries the same mixture of its source rows' weights as it uses for the numeric values.

## Sources

- Chawla et al. (2002), “SMOTE”, Journal of Artificial Intelligence Research, arxiv.org/abs/1106.1813.
  Describes numeric interpolation and the mixed numeric and categorical method in section 6.1.
- Elor, Y. and Averbuch-Elor, H. (2022), “To SMOTE, or not to SMOTE?”, arxiv.org/abs/2201.08528.
  Compares oversampling methods across datasets and models.
