# Relative contrast

Level: Black Belt
Kind: Method
Runs as: `reduction.fit_neighbour_space`
Source checked: yes

## What it is

How much farther a row's farthest row is than its nearest, as a multiple of the nearest distance.
It asks whether "the nearest rows" means anything in this data. Near 0, every row is about as far
away as any other, so the nearest are hardly more alike than the rest.

## When the Toolbox runs or proposes it

The explore Workflow measures it each time it fits k-nearest neighbours (kNN), on the scaled
columns that model reads. Where kNN reads principal components in place of the columns, it is
measured again on those. The Model card gives both.

## What it assumes, and how the Toolbox checks

It is the median over 200 Training rows, each compared with every row of a seeded sample of at most
5,000 of the Training rows the model keeps, with any that class balancing added. Repeated rows are
counted once. Where all the rows are alike there is no distance to compare, and the card shows no
contrast.

## Its effect size, and how to read it

The multiple itself. A relative contrast of 4 says a row's farthest row is five times as far away
as its nearest: the nearest distance, and four times that again. A larger contrast on the
components than on the columns says the components make the nearest rows stand out more.

## What it can't tell you

Whether kNN predicts well. No limit on it refuses the model, and the Validation scores decide. It
grows with the number of rows, so don't compare it between samples of different sizes.

## Going further

As columns that vary on their own are added, every distance grows and the differences between them
matter less, so the contrast shrinks toward 0. Columns that only repeat or mix a few others don't
do this: what counts is the intrinsic dimension, how many directions the rows really spread in,
not the number of columns. Columns that are merely correlated, each still adding something of its
own, do shrink it.

## Sources

- Aggarwal, C. C., Hinneburg, A., & Keim, D. A. (2001). On the Surprising Behavior of Distance
  Metrics in High Dimensional Space. ICDT, LNCS 1973. Freely readable at
  bib.dbvis.de/uploadedFiles/155.pdf. The relative contrast, the farthest distance less the
  nearest over the nearest, that it shrinks as columns are added, and that it is larger with more
  rows (Figure 2).
- Beyer, K., Goldstein, J., Ramakrishnan, R., & Shaft, U. (1999). When Is "Nearest Neighbor"
  Meaningful? ICDT, LNCS 1540, 217-235, doi:10.1007/3-540-49257-7_15. Freely readable at
  members.loria.fr/MOBerger/Enseignement/AVR/Exposes/beyer.pdf. The nearest distance approaching
  the farthest as columns are added, even where the columns are correlated, and that it doesn't
  where the rows spread in only a few directions (sections 4.2 and 5).
