# The Split: three parts, never cut at plain random

Level: Black Belt
Kind: Idea
Runs as: an Idea
Source checked: yes

## What it is

Before any run studies it, a Clean dataset is divided into three parts, once, and the same Split
serves every Target of every later run:

- the **Training part**, about 60% of the rows, which models are fitted on;
- the **Validation part**, about 20%, which models, Segments and every other choice are judged
  on;
- the **Confirmation part**, about 20%, held back for an independent check.
  The Report records when Confirmation findings became available.
  It cannot tell whether anyone read them.

Describe uses Training by default. If you choose the whole population, its Report can
expose findings from Validation and Confirmation. A later warning about potential exposure
means those findings were available. If they guided your choices, use fresh data to confirm
them independently.

A model judged on the rows it was fitted on, or chosen on, looks better than it is. Holding rows
out is the plainest way to keep a score honest, and it also covers the choices made by eye while
exploring, as long as those choices never looked at the held-out rows. How the rows are held out
decides what the score means, so the Split is never cut at plain random: neighbouring days are
alike, so a model scored on random days scores well on days much like the ones it was fitted on,
and worse on next year's (by about 30% on the one made-up business in the research below).

## When the Toolbox runs or proposes it

prepare proposes the Split as its last step before the Clean dataset is exported, and your
Decision accepts it or changes it in the Run file. With no choice of yours, it picks its shape
from the data:

- with three or more whole years, **forward by whole years**: the earliest years train, the
  next validates, the latest confirms, with the 7 days before each cut left out. The
  Confirmation score then answers "how will this do next year?";
- with fewer years, usually two, **whole weeks held out within each month**, so every part sees
  every month; a week is never cut, and the 2 days either side of a held-out week are left out
  of the Training part, which costs about a quarter of its rows. The score answers "how does
  this do on weeks it hasn't seen, in times of year it has", a kinder test than a true forecast,
  so the score flatters the model a little;
- with no date, **whole Units shuffled within each stratum**; with no Unit key either, rows
  shuffled within each stratum.

You may also name your own partition of one column's values.

## What it assumes, and how the Toolbox checks

- **Units stay whole.** A Unit (an order, a shipment, a customer: whatever the Unit key names)
  sits in one part, placed by its first date, so no Unit is scored on rows it was fitted on.
  The one exception: a Unit seen across at least half the data's dates, such as a customer who
  orders all year, is seen in every part, and the Report says the score is for "known Units, later time".
- **Each large enough stratum is in every part.** The strata are your Grouping columns crossed,
  such as each site with each channel. A Segment cut any other way, such as a site in one month,
  may be missing from a part. A stratum too small for its own share is merged into "other", and
  each merge is listed. Each held-out part gets at least 100 rows and 5 Units of each stratum that
  has at least 300 rows and 15 Units.
- **The parts match.** Never reading a Target, the Toolbox measures how far apart the parts
  lie on each check column: the standardized mean difference and the KS statistic for numbers,
  the largest gap in a level's share for categories, and one energy distance for all number
  columns at once. A Split drawn at random is drawn again only under a rule written in the Run
  file beforehand, at most 20 times, and the count is kept. In a forward Split a difference is
  drift over time, a finding, not a failed match.

## Its effect size, and how to read it

None of its own. The Report gives a coverage table (rows and Units in each part, per stratum),
the match checks, each row's stratum weight, and one plain sentence on what the Confirmation
score means. In the research behind the Split, on one synthetic seasonal business, random
splits scored about 30% better on their held-out part than on the next year; whole weeks held
out within each month about 12% better; the latest 20% of time within 5%. That is one made-up
business, not many, so read the sizes as a rough guide to the order of the gaps, not as rates.

## What it can't tell you

How a model will do on a kind of day the data never saw. With two years of data, no Split can
show next year: the Report says how far its score stretches, and no further.

## Going further

Each row carries its stratum's weight, its stratum's share of all kept rows over its share of its
part, so an overall score weighted by it estimates the real mix even where the floors gave small
strata more than their share (see the stratum weights entry). The rule for drawing again (until
every floor is met, every standardized mean difference is at most 0.1 and every stratum's share is
within 0.01 of the whole's) is written before any draw is seen, so redrawing can't be steered
toward a split that flatters a model. Methods that pick "the most representative" rows took hours
to days at a million rows in the research, handled neither Units nor time, and on the research's
one made-up business scored about 30% better on their held-out part than on the next year, as
random splits did.

## Sources

- Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial,
  hierarchical, or phylogenetic structure. Ecography, 40(8), 913-929. A coauthor's free copy at
  www.biometrie.uni-freiburg.de/mitarbeiter/dormann/roberts-et-al-2017-ecography.pdf. Random
  splits underestimate a model's error when neighbouring rows are alike; block by time or group
  wherever the data have such structure.
- Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-
  learning-based science. Patterns, 4(9). Freely readable at arxiv.org/abs/2207.07048. Leakage
  inflates scores, including temporal leakage (held-out rows dated before training rows) and
  held-out rows from the same Units as training rows.
- Morgan, K. L., & Rubin, D. B. (2012). Rerandomization to improve covariate balance in
  experiments. The Annals of Statistics, 40(2), 1263-1282. Freely readable at
  arxiv.org/abs/1207.5625. Drawing again only under a rule fixed beforehand.
- scikit-learn's user guide, "Cross-validation: evaluating estimator performance",
  scikit-learn.org/stable/modules/cross_validation.html: group and time-series splits, and why
  random folds give poor estimates on rows near in time.
- Wikipedia, "Stratified sampling", en.wikipedia.org/wiki/Stratified_sampling: stratum weights,
  each stratum weighted by its share of the whole.
