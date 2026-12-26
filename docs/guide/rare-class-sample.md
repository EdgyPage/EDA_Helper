# The rare-class sample

Level: Black Belt
Kind: Method
Runs as: `augmentation.training_fit_of`
Source checked: yes

## What it is

A way to keep more evidence about rare classes within a Training sample. It keeps every
row of each class that makes up less than 20% of Training. It draws the rest of the sample
from the other classes without replacement.

## When the Toolbox runs or proposes it

No run fits a model on this sample yet. The Run file can name it for a model
(`"weights": "rare_class_sample"` in `suite.pin`), but the search has no fit that reads its
weights. The run then warns you and keeps the plain fit's choice. The sample is for Training
rows past the 200,000-row cap, where a class is rare.

## What it assumes, and how the Toolbox checks

The cap needs room for all rare rows and at least one row from each other class. Where
those rows cannot fit in Training, the search leaves this candidate out of its choices.
If an attempted fit hits the same limit, it returns a warning with the reason. Where
there is room, the Toolbox divides the places among the other classes in proportion to
the rows each still has available. Within each class, the seeded draw gives every row
the same chance to enter the fit. Each sampled row receives a weight of the class's
size divided by the number of rows drawn from that class. If the fit uses stratum
weights, it multiplies the two weights.

## Its effect size, and how to read it

Read how many real Training rows were used and how many were available. For example, with
10,000 rare rows and 240,000 other Training rows, the fit uses all 10,000 rare rows and
190,000 of the other rows. Each of the sampled other rows counts as 240,000 divided by
190,000 in the fit. The fit still used 200,000 real rows.

## What it can't tell you

How well the model works on Validation. The extra evidence for a rare class may help, and
the held-out scores show whether this fit improved on the plain one.

## Going further

A sampled fit is scored on real rows. When the full Training fit uses the cap, each
fold uses the same sampling fraction. The Toolbox divides 200,000 by the full Training
row count, multiplies by the number of fitting rows in that fold, and rounds down.
Each fold still needs room for all its rare rows and at least one row from every other
class. For the repair learned from the resulting out-of-fold Training scores, see
Platt's sigmoid. The Toolbox checks the repaired chances on Validation.

## Sources

- Fithian, W. and Hastie, T. (2014), “Local case-control sampling”, Annals of Statistics,
  arxiv.org/abs/1306.3706. Explains sampling that depends on class and how to account for it
  in a fit.
