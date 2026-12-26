# Class weights and the prior shift

Level: Black Belt
Kind: Method
Runs as: `augmentation.training_fit_of`
Source checked: yes

## What it is

When a class is rare, the Toolbox can give each of its Training rows more influence on the
fit. Balanced class weights make the total weight the same in every class. This changes the
class shares the model sees. The prior shift adjusts the model's chances using the class
shares before and after balancing. If the fit uses the Split's stratum weights, the share
before balancing is each class's share of the total stratum weight. Otherwise, it is each
class's share of the Training rows.

## When the Toolbox runs or proposes it

No run fits a model with balanced weights yet. The Run file can name them for a model
(`"weights": "balanced"` in `suite.pin`), but the search has no fit that reads them. The run
then warns you and keeps the plain fit's choice. To give a rare class more rows today, name
random oversampling or SMOTE in `suite.add`: see SMOTE.

## What it assumes, and how the Toolbox checks

Reweighting a class changes how often the model sees it while keeping the relative weights
of rows in that class. The correction uses the class shares before balancing and checks
the resulting chances on Validation. The correction may leave errors in the chances when
the model misses how the Predictors relate to the Target.

## Its effect size, and how to read it

Read the change in Validation scores beside the change in the reported chances. In a
two-class fit, suppose yes accounts for 10% of the total fitting weight before
balancing. Balanced weights give the two classes equal total fitting weight. A predicted
chance of 50% from the balanced fit becomes 10% after the prior shift.

## What it can't tell you

Whether the model is more useful at the threshold you need. Read the scores and the cost
of errors for your decision beside the calibration check.

## Going further

For a yes/no Target, the correction adds the difference between the original and balanced
class log odds to the predicted log odds. For several classes, it multiplies each predicted
chance by the ratio of its original share to its balanced share, then scales the chances
to sum to one. See Platt's sigmoid for the repair after resampling. It learns its curve
from real out-of-fold Training scores.

## Sources

- Elkan, C. (2001), “The foundations of cost-sensitive learning”, IJCAI,
  ijcai.org/proceedings/2001/133. Derives the adjustment for changed class priors.
- van den Goorbergh et al. (2022), “The harm of class imbalance corrections for risk prediction
  models”, JAMIA, pmc.ncbi.nlm.nih.gov/articles/PMC9382395/. Compares discrimination and
  calibration after changing the class balance.
